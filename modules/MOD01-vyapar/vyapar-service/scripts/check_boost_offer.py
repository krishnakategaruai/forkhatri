"""[FR79] When promotion is offered, and the plan's included promotion. In-process
against the dev database in one transaction that is always rolled back.

    .venv/Scripts/python -X utf8 scripts/check_boost_offer.py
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
from app.services import commercial as com  # noqa: E402
from app.services.boost_offer import boost_offer  # noqa: E402

ME = "m_meena"  # has a verified business, as a promotion needs
failures = 0


def ok(name, cond, extra="") -> None:
    global failures
    failures += not cond
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")


async def main() -> None:
    s = get_settings()
    async with asyncpg.create_pool(s.database_url, min_size=1, max_size=1) as pool:
        await taxonomy_cache.refresh_taxonomy_cache(pool)
    conn = await asyncpg.connect(s.database_url)
    tx = conn.transaction()
    await tx.start()
    ctx = AuthzContext(member_id=ME)
    await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", ME)

    async def post(days=3, caps=("electrical",), title="Electrician for shop wiring") -> str:
        return str(await conn.fetchval(
            """INSERT INTO vyapar_opportunities.opportunities (poster_id, title, type, compensation, location, lat, lng, source_segment, state, required_capabilities, published_at)
               VALUES ($1, $2, 'local_service', '₹800 a visit', 'Himayatnagar', 17.4020, 78.4840, 'community', 'active', $3, now() - make_interval(days => $4)) RETURNING id""",
            ME, title, list(caps), days))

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

    async def draft(target, product="boost_3d"):
        return (await com.create_promotion(conn, ctx, "en", com.PromotionIn(target_kind="opportunity", target_id=target, product_id=product))).id

    confirm = lambda i, inc: attempt(com.confirm_promotion_purchase(conn, ctx, "en", i, com.ConfirmIn(confirmed=True, use_included=inc)))  # noqa: E731
    try:
        p = await post()
        o = await boost_offer(conn, ME, p)
        ok("offered on a 3-day-old post with no replies", o.offer and o.replies == 0 and o.days_live == 3 and not o.included, o)
        ok("not offered on a new post", not (await boost_offer(conn, ME, await post(days=1))).offer)
        ok("not offered when too few people do this work", not (await boost_offer(conn, ME, await post(caps=("printing",), title="Print 200 flyers"))).offer)
        ok("not offered on someone else's post", not (await boost_offer(conn, "m_rahul", p)).offer)
        s.boost_offer_max_replies = -1
        ok("not offered once there are enough replies", not (await boost_offer(conn, ME, p)).offer)
        s.boost_offer_max_replies = 2

        e = await confirm(await draft(p), True)
        ok("no plan, no included promotion", isinstance(e, ApiError) and e.code == "no_included_left", e)
        lid = await conn.fetchval("SELECT id::text FROM vyapar_listings.listings WHERE owner_id=$1 AND state LIKE 'active%'", ME)
        await conn.execute(
            """INSERT INTO vyapar_commercial.entitlements (listing_id, owner_id, product_id, product_version, price_paise, tax_paise, state, starts_at)
               VALUES ($1,$2,'workspace_monthly',1,79900,14382,'active', now() - interval '10 days')""", lid, ME)
        ok("with a plan the offer says it is included", (await boost_offer(conn, ME, p)).included)
        e = await confirm(await draft(p, "boost_14d"), True)
        ok("the included one is the 3-day promotion only", isinstance(e, ApiError), e)
        used = await draft(p)
        r = await confirm(used, True)
        d = await com.get_promotion(conn, ctx, "en", used)
        ok("it starts at once, for 3 days, with nothing charged", r.state == "active" and d.price_paise == 0 and d.charged_paise == 0 and r.checkout_url is None, d)
        ok("the offer goes away while it runs", not (await boost_offer(conn, ME, p)).offer)
        q = await post()
        ok("only one a month", isinstance(await confirm(await draft(q), True), ApiError))
        c = await com.cancel_promotion(conn, ctx, "en", used)
        ok("cancelling it gives no money back", c.credit_paise == 0, c)
        ok("nor another one", isinstance(await confirm(await draft(q), True), ApiError))
        ok("a normal purchase still asks for payment", (await confirm(await draft(q), False)).state == "awaiting_payment")
    finally:
        await tx.rollback()
        await conn.close()
    print("failures:", failures)
    sys.exit(1 if failures else 0)


asyncio.run(main())
