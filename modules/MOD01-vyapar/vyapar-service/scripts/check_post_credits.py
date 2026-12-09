"""[FR78] Post credits: 2 free a month, then plan, then bought; what costs and what
does not; payment results for credits, plans and campaigns. In-process against the
dev database in one transaction that is always rolled back.

    .venv/Scripts/python -X utf8 scripts/check_post_credits.py
"""
import asyncio
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import get_settings  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.identity import AuthzContext  # noqa: E402
from app.services import opportunities as opp, post_credits as pc  # noqa: E402

ME = "m_meena"
failures = 0


def ok(name, cond, extra="") -> None:
    global failures
    failures += not cond
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")


async def main() -> None:
    s = get_settings()
    conn = await asyncpg.connect(s.database_url)
    tx = conn.transaction()
    await tx.start()
    ctx = AuthzContext(member_id=ME)
    await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", ME)

    async def draft() -> str:
        return str(await conn.fetchval(
            """INSERT INTO vyapar_opportunities.opportunities (poster_id, title, type, compensation, location, source_segment, state)
               VALUES ($1, 'Helper for cake orders', 'local_service', '₹500 a day', 'Himayatnagar', 'community', 'draft') RETURNING id""", ME))

    async def attempt(coro):
        sp = conn.transaction()
        await sp.start()
        try:
            r = await coro
            await sp.commit()
            return r
        except ApiError as e:
            await sp.rollback()
            return e

    async def left(src=None) -> int:
        b = await pc.get_post_credits(conn)
        return b.left if src is None else next((x.left for x in b.sources if x.source == src), 0)

    async def paid(kind, ref, outcome="succeeded"):
        await conn.execute("SELECT set_config('vyapar.service_role', 'payment_webhook', true)")
        r = await conn.fetch("SELECT * FROM vyapar_commercial.apply_payment_result($1, $2, gen_random_uuid(), $3)", kind, ref, outcome)
        await conn.execute("SELECT set_config('vyapar.service_role', '', true)")
        return r

    publish = lambda i: attempt(opp.publish_opportunity(conn, ctx, "en", i))  # noqa: E731
    try:
        for kind in ("privacy", "terms"):
            e = await attempt(opp.require_accepted(conn, ME, kind, "en"))
            if isinstance(e, ApiError):
                v = await conn.fetchval("SELECT max(version) FROM vyapar_privacy.legal_documents WHERE kind=$1", kind)
                await conn.execute("INSERT INTO vyapar_privacy.acceptances (member_id, kind, version) VALUES ($1,$2,$3)", ME, kind, v)
        ok("everyone starts the month with 2", await left() == 2, await left())
        a, b, c = await draft(), await draft(), await draft()
        ok("the first two posts publish free", (await publish(a)).state == "active" and (await publish(b)).state == "active" and await left() == 0)
        e = await publish(c)
        ok("the third is refused and stays a draft", isinstance(e, ApiError) and e.code == "post_credits_needed" and e.status_code == 402
           and await conn.fetchval("SELECT state FROM vyapar_opportunities.opportunities WHERE id=$1", c) == "draft", e)
        print("     ", e.message)
        ok("pausing, resuming and extending a live post are free", all(not isinstance(x, ApiError) for x in (
            await attempt(opp.pause_opportunity(conn, ctx, "en", a)), await attempt(opp.resume_opportunity(conn, ctx, "en", a)),
            await attempt(opp.renew_opportunity(conn, ctx, "en", a)))) and await left() == 0)
        ok("a draft cannot be made live by renewing it", isinstance(await attempt(opp.renew_opportunity(conn, ctx, "en", c)), ApiError))
        await conn.execute("UPDATE vyapar_opportunities.opportunities SET state='removed' WHERE id=$1", b)
        ok("nor can a removed post", isinstance(await attempt(opp.renew_opportunity(conn, ctx, "en", b)), ApiError))
        await conn.execute("UPDATE vyapar_opportunities.opportunities SET state='draft' WHERE id=$1", a)
        ok("a post sent back for changes publishes again for free", (await publish(a)).state == "active" and await left() == 0)

        buy = await attempt(pc.buy_pack(conn, ctx, "en", pc.PackPurchaseIn(product_id="post_credits_5", confirmed=True)))
        ok("buying starts a payment and gives nothing yet", bool(buy.checkout_url) and await left() == 0, buy)
        await paid("post_credits", buy.id, "failed")
        ok("a failed payment gives nothing", await left() == 0)
        await paid("post_credits", buy.id)
        await paid("post_credits", buy.id)
        ok("a paid pack gives its credits once, even if told twice", await left("bought") == 5, await left("bought"))
        ok("now the draft publishes", (await publish(c)).state == "active" and await left() == 4)
        await conn.execute("UPDATE vyapar_opportunities.opportunities SET state='expired' WHERE id=$1", c)
        ok("bringing back an expired post uses a credit", (await attempt(opp.renew_opportunity(conn, ctx, "en", c))).state == "active" and await left() == 3)

        lid = await conn.fetchval("SELECT id::text FROM vyapar_listings.listings WHERE owner_id=$1 AND state LIKE 'active%'", ME)
        ent = await conn.fetchval(
            """INSERT INTO vyapar_commercial.entitlements (listing_id, owner_id, product_id, product_version, price_paise, tax_paise, state)
               VALUES ($1,$2,'workspace_monthly',1,79900,14382,'awaiting_payment') RETURNING id""", lid, ME)
        await paid("entitlement", ent)
        ok("a paid plan becomes active (repaired)", await conn.fetchval("SELECT state FROM vyapar_commercial.entitlements WHERE id=$1", ent) == "active")
        ok("the plan adds 10 a month", await left("plan") == 10, await left("plan"))
        d = await draft()
        await publish(d)
        ok("the plan's credits go before bought ones", await left("plan") == 9 and await left("bought") == 3)
        # Started 13 months ago less a day: this month's credits began in the 13th month and return tomorrow.
        await conn.execute("UPDATE vyapar_commercial.entitlements SET starts_at = now() - interval '13 months' + interval '1 day' WHERE id=$1", ent)
        hours = await conn.fetchval("SELECT extract(epoch FROM resets_at - now()) / 3600 FROM vyapar_commercial.post_credit_sources(2, 330) WHERE source='plan'")
        ok("a plan's credits return monthly, counted from its start day", 23 <= hours <= 25 + 72, hours)
        # Seen from next month (the plan started in the future's past), this month's use no longer counts.
        await conn.execute("UPDATE vyapar_commercial.entitlements SET starts_at = now() + interval '1 second' WHERE id=$1", ent)
        ok("a use before the plan's current month is not counted", await left("plan") == 10, await left("plan"))
        await conn.execute("UPDATE vyapar_commercial.entitlements SET starts_at = now() WHERE id=$1", ent)
        # [V-1] One answer says the plan and the free promotion too.
        full = await pc.get_post_credits(conn)
        ok("the answer names the plan the person holds", full.plan is not None and "Workspace" in full.plan.name, full.plan)
        ok("...and the free promotion it includes", full.included_boost is not None and full.included_boost.granted == 1 and full.included_boost.left == 1, full.included_boost)
        camp = await conn.fetchval(
            """INSERT INTO vyapar_commercial.campaigns (listing_id, owner_id, name, product_id, product_version, budget_paise, tax_paise, starts_at, ends_at, state)
               VALUES ($1,$2,'Festival orders','campaign_s',1,199000,35820,now(),now()+interval '14 days','awaiting_payment') RETURNING id""", lid, ME)
        await paid("campaign", camp)
        ok("a paid campaign becomes active (repaired)", await conn.fetchval("SELECT state FROM vyapar_commercial.campaigns WHERE id=$1", camp) == "active")
        await paid("post_credits", buy.id, "refunded")
        ok("a refunded pack takes back what is left", await left("bought") == 0)

        # [V-6] A published post keeps its kind of work: skills may change, but one must stay.
        first = await attempt(opp.update_opportunity(conn, ctx, "en", a, opp.OpportunityPatch(required_capabilities=["electrical_work"])))
        ok("a live post that named no skill may name one", not isinstance(first, ApiError), first)
        same = await attempt(opp.update_opportunity(conn, ctx, "en", a, opp.OpportunityPatch(required_capabilities=["electrical_work", "plumbing"])))
        ok("a live post may add a skill and keep its kind of work", not isinstance(same, ApiError), same)
        other = await attempt(opp.update_opportunity(conn, ctx, "en", a, opp.OpportunityPatch(required_capabilities=["beautician"])))
        ok("a live post cannot become a different kind of work", isinstance(other, ApiError) and "kindOfWork" in repr(vars(other)), other)
        d2 = await draft()
        await attempt(opp.update_opportunity(conn, ctx, "en", d2, opp.OpportunityPatch(required_capabilities=["electrical_work"])))
        free = await attempt(opp.update_opportunity(conn, ctx, "en", d2, opp.OpportunityPatch(required_capabilities=["beautician"])))
        ok("a draft can change its skills freely", not isinstance(free, ApiError), free)
        await conn.execute("SELECT set_config('vyapar.authz_context', 'm_rahul', true)")
        ok("another member's credits are untouched", await left() == 2)
        sp = conn.transaction()
        await sp.start()
        try:
            await conn.fetchval("SELECT vyapar_commercial.use_post_credit($1, true, 2, 330)", a)
            blocked = False
        except asyncpg.PostgresError:
            blocked = True
        await sp.rollback()
        ok("nobody can spend credits on someone else's post", blocked)
        s.post_credits_enabled = False
        ok("the switch turns the limit off", (await pc.charge_post(conn, "en", a)) is None)
        s.post_credits_enabled = True
    finally:
        await tx.rollback()
        await conn.close()
    print("failures:", failures)
    sys.exit(1 if failures else 0)


asyncio.run(main())
