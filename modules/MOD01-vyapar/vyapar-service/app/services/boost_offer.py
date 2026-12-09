# [FR79, owner 2026-12-09] Offer promotion when it can help: a live post with
# few replies after a couple of days. Never on every post, and never when there
# is nobody to show it to ("do not sell what cannot be delivered").
#
# An offer needs all of: the poster's own active post, live for
# BOOST_OFFER_AFTER_DAYS, at most BOOST_OFFER_MAX_REPLIES replies, no promotion
# running or just finished, the same eligibility a purchase needs (FR30), and at
# least BOOST_OFFER_MIN_PEOPLE profiles that do this work within reach. That
# number only decides whether to offer; it is not shown, because it is not a
# reach estimate. The poster is told once per post.
# Traces to: BR10, FR30, FR79
from __future__ import annotations

import logging

import asyncpg
from pydantic import BaseModel

from app.config import get_settings
from app.identity import AuthzContext
from app.notifications import notify_member
from app.services.commercial import _eligible_target, included_boosts_left
from app.services.feed import _title_skills
from app.trade_match import trade_matcher

logger = logging.getLogger(__name__)
REACH_KM = 25


class BoostOfferOut(BaseModel):
    offer: bool = False
    replies: int = 0
    days_live: int = 0
    included: bool = False  # the member's plan covers it


async def boost_offer(conn: asyncpg.Connection, member_id: str, opportunity_id: str) -> BoostOfferOut:
    s = get_settings()
    try:
        o = await conn.fetchrow(
            """SELECT o.*, extract(day FROM now() - o.published_at)::int AS days_live,
                      (SELECT count(*)::int FROM vyapar_enquiries.enquiries e WHERE e.opportunity_id = o.id AND e.delivered) AS replies
                 FROM vyapar_opportunities.opportunities o
                WHERE o.id = $1 AND o.poster_id = $2 AND o.state = 'active' AND NOT o.distribution_limited
                  AND o.published_at < now() - make_interval(days => $3) AND (o.deadline IS NULL OR o.deadline > now() + interval '1 day')
                  AND NOT EXISTS (SELECT 1 FROM vyapar_commercial.promotions p WHERE p.target_kind = 'opportunity' AND p.target_id = o.id
                                   AND (p.state IN ('active','awaiting_payment','scheduled','paused') OR (p.state = 'completed' AND p.ends_at > now() - interval '7 days')))""",
            opportunity_id, member_id, s.boost_offer_after_days)
    except asyncpg.DataError:
        o = None
    if o is None or o["replies"] > s.boost_offer_max_replies:
        return BoostOfferOut()
    _, reason = await _eligible_target(conn, "opportunity", str(o["id"]), member_id)
    if reason:
        return BoostOfferOut()
    skills = list(o["required_capabilities"] or []) or sorted(_title_skills(o["title"]))
    matcher = trade_matcher(skills)
    if matcher is None:
        return BoostOfferOut()
    near = o["lat"] is not None and o["work_mode"] != "remote"
    people = await conn.fetch(
        """SELECT capabilities, unmapped_labels, headline FROM vyapar_listings.listings
            WHERE state IN ('active_unverified','active_verified') AND discoverable AND owner_id <> $1
              AND (NOT $2::boolean OR vyapar_platform.distance_km($3, $4, lat, lng) <= $5) LIMIT 2000""",
        member_id, near, o["lat"], o["lng"], REACH_KM)
    if sum(matcher.matches(list(p["capabilities"]) + list(p["unmapped_labels"]), p["headline"]) for p in people) < s.boost_offer_min_people:
        return BoostOfferOut()
    return BoostOfferOut(offer=True, replies=o["replies"], days_live=o["days_live"], included=(await included_boosts_left(conn))[0] > 0)


async def get_boost_offer(conn: asyncpg.Connection, ctx: AuthzContext, opportunity_id: str) -> BoostOfferOut:
    return await boost_offer(conn, ctx.member_id, opportunity_id)


async def run_boost_offer_pass(pool: asyncpg.Pool) -> dict:
    """Tells each poster once per post; every check runs again as that poster."""
    s = get_settings()
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT set_config('vyapar.service_role', 'dispatcher', true)")
            await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", s.dispatcher_operator_member_id)
            due = await conn.fetch(
                """SELECT o.id, o.poster_id, o.title FROM vyapar_opportunities.opportunities o
                    WHERE o.state = 'active' AND o.published_at BETWEEN now() - interval '30 days' AND now() - make_interval(days => $1)
                      AND NOT EXISTS (SELECT 1 FROM vyapar_integration.notifications n WHERE n.idempotency_key = 'boost_offer:' || o.id::text)
                    ORDER BY o.published_at LIMIT 500""", s.boost_offer_after_days)
    told = 0
    for d in due:
        try:
            async with pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", d["poster_id"])
                    if (await boost_offer(conn, d["poster_id"], str(d["id"]))).offer and await notify_member(
                        conn, member_id=d["poster_id"], template="boostOffer", link=f"/opportunities/{d['id']}",
                        idempotency_key=f"boost_offer:{d['id']}", params={"title": d["title"]},
                    ):
                        told += 1
        except Exception:
            logger.exception("boost offer failed for %s", d["id"])
    return {"told": told}
