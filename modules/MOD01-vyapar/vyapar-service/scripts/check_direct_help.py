"""[FR74/FR75] Direct calls: the worker's switch, the nearby list, limits, blocks
and what never leaks. Runs in-process against the dev database inside one
transaction that is always rolled back, so nothing is left behind.

    .venv/Scripts/python -X utf8 scripts/check_direct_help.py
"""
import asyncio
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import taxonomy_cache  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.identity import AuthzContext  # noqa: E402
from app.services import contact, direct_help as dh  # noqa: E402

WORKER, CUSTOMER, OTHER = "m_seed_ramesh", "m_rahul", "m_seed_buildwell"  # Kukatpally, Kukatpally, Kondapur
failures = 0


def ok(name: str, cond: bool, extra="") -> None:
    global failures
    failures += not cond
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")


async def main() -> None:
    s = get_settings()
    conn = await asyncpg.connect(s.database_url)
    tx = conn.transaction()
    await tx.start()

    async def as_(m: str) -> AuthzContext:
        await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", m)
        return AuthzContext(member_id=m)

    async def refused(coro) -> str | None:
        sp = conn.transaction()
        await sp.start()
        try:
            await coro
            await sp.commit()
            return None
        except ApiError as e:
            await sp.rollback()
            return e.code

    try:
        async with asyncpg.create_pool(s.database_url, min_size=1, max_size=1) as pool:
            await taxonomy_cache.refresh_taxonomy_cache(pool)
        ctx = await as_(CUSTOMER)
        for kind in ("privacy", "terms"):
            try:
                from app.services.privacy import require_accepted
                await require_accepted(conn, CUSTOMER, kind, "en")
            except ApiError:
                v = await conn.fetchval("SELECT max(version) FROM vyapar_privacy.legal_documents WHERE kind=$1", kind)
                await conn.execute("INSERT INTO vyapar_privacy.acceptances (member_id, kind, version) VALUES ($1,$2,$3)", CUSTOMER, kind, v)

        find = lambda c, **k: dh.nearby_workers(conn, c, "en", skill="electrical", **k)  # noqa: E731
        ids = lambda r: [w.name for w in r.workers]  # noqa: E731
        base = await find(ctx)
        ok("nobody is listed until they opt in", base.workers == [], ids(base))

        lid = str(await conn.fetchval("SELECT id FROM vyapar_listings.listings WHERE owner_id=$1 AND state LIKE 'active%'", WORKER))
        ok("a call to someone not opted in is refused", await refused(dh.contact_worker(conn, ctx, "en", lid, dh.DirectContactIn(channel="call", skill="electrical"))) == "not_taking_calls")

        wctx = await as_(WORKER)
        ok("the worker can turn it on", (await dh.set_direct_calls(conn, wctx, "en", dh.DirectCallsIn(on=True))).on)
        await contact.update_member_contact_preferences(conn, wctx, "en", contact.ContactPreferencesPatch(call_ok=True, whatsapp_ok=True, reset=["call_hours_start", "call_hours_end", "call_days", "max_calls_per_day"]))
        ok("the worker does not see themself", (await find(wctx)).workers == [])

        ctx = await as_(CUSTOMER)
        r = await find(ctx)
        ok("the customer sees the nearby electrician, callable now", len(r.workers) == 1 and r.workers[0].listing_id == lid and "call" in r.workers[0].channels, r)
        ok("the list carries no phone number", (await conn.fetchval("SELECT right(primary_phone,10) FROM vyapar_listings.listings WHERE id=$1", lid)) not in r.model_dump_json())
        ok("another trade does not list them", (await dh.nearby_workers(conn, ctx, "en", skill="cook")).workers == [])
        ok("beyond the distance they travel they are not listed", (await find(ctx, locality="LB Nagar")).workers == [])
        ok("an unknown place is refused, not guessed", await refused(find(ctx, locality="Zzyzx Nowhere")) == "place_needed")
        ok("an unknown trade is refused", await refused(dh.nearby_workers(conn, ctx, "en", skill="nope")) == "unknown_skill")

        c = await dh.contact_worker(conn, ctx, "en", lid, dh.DirectContactIn(channel="call", skill="electrical"))
        ok("the tap returns the number and opens a request", c.href.startswith("tel:+91") and c.enquiry_id and c.allowance.used == 1, c)
        w = await dh.contact_worker(conn, ctx, "te", lid, dh.DirectContactIn(channel="whatsapp", skill="electrical"))
        ok("the same worker again costs no allowance and reuses the request", w.allowance.used == 1 and w.enquiry_id == c.enquiry_id and w.href.startswith("https://wa.me/91"))
        await as_(WORKER)
        n = await conn.fetchrow("SELECT title FROM vyapar_integration.notifications WHERE member_id=$1 AND kind='directContact'", WORKER)
        ok("the worker is told once", n is not None, n)
        ctx = await as_(CUSTOMER)
        await dh.contact_worker(conn, ctx, "en", lid, dh.DirectContactIn(channel="call", skill="electrical"))
        ok("a fourth tap on the same worker is refused", await refused(dh.contact_worker(conn, ctx, "en", lid, dh.DirectContactIn(channel="call", skill="electrical"))) == "caller_limit_reached")

        octx = await as_(OTHER)
        await dh.set_direct_calls(conn, octx, "en", dh.DirectCallsIn(on=True))
        oid = str(await conn.fetchval("SELECT id FROM vyapar_listings.listings WHERE owner_id=$1 AND state LIKE 'active%'", OTHER))
        ctx = await as_(CUSTOMER)
        old = s.direct_help_free_per_day
        s.direct_help_free_per_day = 1
        ok("the free daily limit stops a second worker", await refused(dh.contact_worker(conn, ctx, "en", oid, dh.DirectContactIn(channel="call", skill="electrical"))) == "allowance_used")
        cl = await conn.fetchval("SELECT id::text FROM vyapar_listings.listings WHERE owner_id=$1 LIMIT 1", CUSTOMER)
        await conn.execute("INSERT INTO vyapar_commercial.entitlements (listing_id, owner_id, product_id, product_version, price_paise, tax_paise, state) VALUES ($1,$2,'workspace_monthly',1,79900,0,'active')", cl, CUSTOMER)
        before = ids(await find(ctx))
        p = await dh.contact_worker(conn, ctx, "en", oid, dh.DirectContactIn(channel="call", skill="electrical"))
        ok("an active plan raises the limit", p.allowance.plan_active and p.allowance.limit == s.direct_help_plan_per_day)
        ok("the plan does not change who is listed or the order", before == ["Ramesh Naidu", "Venkat Reddy"][:len(before)], before)
        s.direct_help_free_per_day = old

        wctx = await as_(WORKER)
        await contact.update_member_contact_preferences(conn, wctx, "en", contact.ContactPreferencesPatch(max_calls_per_day=1))
        ctx = await as_(CUSTOMER)
        r = await find(ctx)
        me = next((x for x in r.workers if x.listing_id == lid), None)
        ok("the worker's own daily cap closes calls and says why", me is None or ("call" not in me.channels and me.opens_label), me)

        await as_(WORKER)
        await conn.execute("INSERT INTO vyapar_enquiries.blocks (blocker_id, blocked_id) VALUES ($1,$2)", WORKER, CUSTOMER)
        ctx = await as_(CUSTOMER)
        ok("someone who blocked the customer disappears", lid not in [x.listing_id for x in (await find(ctx)).workers])
        ok("and reads the same as switched off", await refused(dh.contact_worker(conn, ctx, "en", lid, dh.DirectContactIn(channel="call", skill="electrical"))) == "not_taking_calls")
    finally:
        await tx.rollback()
        await conn.close()
    print("failures:", failures)
    sys.exit(1 if failures else 0)


asyncio.run(main())
