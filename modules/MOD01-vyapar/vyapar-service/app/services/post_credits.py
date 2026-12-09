# [FR78, owner 2026-12-09] Post credits: one credit is one post. Everyone has a
# few free each month; after that they recharge or wait for next month's. A
# Workspace plan adds its own monthly credits, shared by the team.
#
#  - A credit is used when a draft is published, and when an expired or closed
#    post is brought back. Editing, pausing, resuming, extending a live post and
#    re-publishing one an operator sent back for changes cost nothing.
#  - Free first, then the plan, then bought: what runs out first goes first.
#    Bought credits do not expire.
#  - Counting and locking live in migration 035. The app cannot write a use or
#    activate a pack itself, and there is no stored balance to drift.
#  - POST_CREDITS_ENABLED=false turns the limit off, for launching before real
#    payments are live: nobody should be stopped by a limit they cannot lift.
# Traces to: BR26, FR33, FR51, FR78
from __future__ import annotations

from typing import Literal

import asyncpg
from pydantic import BaseModel, Field

from app.audit import audit
from app.config import get_settings
from app.errors import ApiError
from app.identity import AuthzContext
from app.services import contact
from app.services.commercial import _tax
from app.services.payments import GatewayUnavailable, create_payment_order


class CreditSourceOut(BaseModel):
    source: Literal["free", "plan", "bought"]
    granted: int
    left: int
    resets_at: str | None = Field(default=None, description="When the next monthly credits arrive; null for bought ones")


class CreditPackOut(BaseModel):
    id: str
    credits: int
    price_paise: int
    tax_paise: int
    total_paise: int


class PlanOut(BaseModel):
    name: str
    listing_id: str
    renews_at: str | None = None
    cancel_at_period_end: bool = False


class IncludedBoostOut(BaseModel):
    granted: int
    left: int
    resets_at: str | None = None


class PostCreditsOut(BaseModel):
    enabled: bool
    left: int
    sources: list[CreditSourceOut]
    packs: list[CreditPackOut]
    plan_credits: int | None = Field(default=None, description="Posts a month the Workspace plan includes")
    # [V-1, owner 2026-12-09] One page says everything a person has: the plan they
    # hold and the free promotion it includes, beside the posts they have left.
    plan: PlanOut | None = None
    included_boost: IncludedBoostOut | None = None


class PackPurchaseIn(BaseModel):
    product_id: str
    confirmed: Literal[True]  # [TR054] the price, tax and terms were shown


class PackPurchaseOut(BaseModel):
    id: str
    checkout_url: str | None = None
    notice: str | None = None


async def _sources(conn: asyncpg.Connection) -> list[asyncpg.Record]:
    s = get_settings()
    return await conn.fetch("SELECT * FROM vyapar_commercial.post_credit_sources($1, $2)", s.post_credits_free_per_month, s.contact_timezone_offset_minutes)


async def _packs(conn: asyncpg.Connection) -> list[asyncpg.Record]:
    return await conn.fetch(
        """SELECT * FROM (SELECT DISTINCT ON (id) * FROM vyapar_commercial.products WHERE kind = 'post_credits' AND active AND credits IS NOT NULL
             ORDER BY id, version DESC) p ORDER BY credits""")


async def get_post_credits(conn: asyncpg.Connection) -> PostCreditsOut:
    merged: dict[str, CreditSourceOut] = {}
    for r in await _sources(conn):
        left = max(0, r["granted"] - r["used"])
        resets = r["resets_at"].isoformat() if r["resets_at"] else None
        if (m := merged.get(r["source"])) is None:
            merged[r["source"]] = CreditSourceOut(source=r["source"], granted=r["granted"], left=left, resets_at=resets)
        else:
            m.granted, m.left = m.granted + r["granted"], m.left + left
            m.resets_at = min(filter(None, (m.resets_at, resets)), default=None)
    plan_row = await conn.fetchrow(
        """SELECT e.listing_id::text AS listing_id, p.name, e.renews_at, e.cancel_at_period_end
             FROM vyapar_commercial.entitlements e
             JOIN vyapar_commercial.products p ON p.id = e.product_id AND p.version = e.product_version
            WHERE e.state = 'active' ORDER BY e.starts_at DESC NULLS LAST LIMIT 1"""
    )
    boosts = await conn.fetch("SELECT granted, used, resets_at FROM vyapar_commercial.included_boosts()")
    included = (
        IncludedBoostOut(
            granted=sum(b["granted"] for b in boosts),
            left=sum(max(0, b["granted"] - b["used"]) for b in boosts),
            resets_at=min((b["resets_at"] for b in boosts if b["resets_at"]), default=None).isoformat() if any(b["resets_at"] for b in boosts) else None,
        )
        if boosts
        else None
    )
    return PostCreditsOut(
        plan=(
            PlanOut(name=plan_row["name"], listing_id=plan_row["listing_id"], renews_at=plan_row["renews_at"].isoformat() if plan_row["renews_at"] else None,
                    cancel_at_period_end=bool(plan_row["cancel_at_period_end"]))
            if plan_row
            else None
        ),
        included_boost=included,
        enabled=get_settings().post_credits_enabled, left=sum(m.left for m in merged.values()), sources=list(merged.values()),
        packs=[CreditPackOut(id=p["id"], credits=p["credits"], price_paise=p["price_paise"], tax_paise=_tax(p["price_paise"], p["tax_rate_bp"]),
                             total_paise=p["price_paise"] + _tax(p["price_paise"], p["tax_rate_bp"])) for p in await _packs(conn)],
        plan_credits=await conn.fetchval("SELECT credits FROM vyapar_commercial.products WHERE kind = 'workspace' AND active ORDER BY version DESC LIMIT 1"),
    )


async def charge_post(conn: asyncpg.Connection, lang: str, opportunity_id, *, again: bool = False) -> None:
    """Uses one credit or refuses. Call it last, after every other check, in the
    same transaction as the publish, so a refused publish never costs a credit."""
    s = get_settings()
    if not s.post_credits_enabled:
        return
    source = await conn.fetchval("SELECT vyapar_commercial.use_post_credit($1, $2, $3, $4)",
                                 opportunity_id, again, s.post_credits_free_per_month, s.contact_timezone_offset_minutes)
    if source is None:
        resets = min((r["resets_at"] for r in await _sources(conn) if r["resets_at"]), default=None)
        raise ApiError(402, "commercial.error.postCreditsNeeded", lang, error_code="post_credits_needed",
                       when=contact.format_local(resets, lang, year=False) if resets else "")


async def buy_pack(conn: asyncpg.Connection, ctx: AuthzContext, lang: str, body: PackPurchaseIn) -> PackPurchaseOut:
    pack = next((p for p in await _packs(conn) if p["id"] == body.product_id), None)
    if pack is None:
        raise ApiError(422, "commercial.error.productNotFound", lang)
    tax = _tax(pack["price_paise"], pack["tax_rate_bp"])
    order_id = await conn.fetchval(
        """INSERT INTO vyapar_commercial.post_credit_orders (owner_id, product_id, product_version, credits, price_paise, tax_paise)
           VALUES ($1, $2, $3, $4, $5, $6) RETURNING id""",
        ctx.member_id, pack["id"], pack["version"], pack["credits"], pack["price_paise"], tax)
    try:
        order = await create_payment_order(
            conn, kind="post_credits", ref_id=order_id, member_id=ctx.member_id, amount_paise=pack["price_paise"], tax_paise=tax,
            description=f"Vyapar {pack['name']} v{pack['version']}", return_path="/credits")
    except GatewayUnavailable:
        return PackPurchaseOut(id=str(order_id), notice="gatewayUnavailable")
    await audit(conn, actor_id=ctx.member_id, action="post_credits_purchase_confirmed", object_kind="post_credits",
                object_id=order_id, details={"payment_order_id": order["id"], "credits": pack["credits"]})
    return PackPurchaseOut(id=str(order_id), checkout_url=order["checkout_url"])
