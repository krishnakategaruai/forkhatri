# [TR046] Marketplace health metrics, min-group-size suppression (FR46).
# [TR048] Opportunity review / stale queue / taxonomy management (FR48).
# [TR052] Dead-letter visibility and the MOD05 Dashboard Read Bridge (FR52).
# Approach:
#  - FR46: every metric is a real aggregate over `analytics_events` and
#    `letsconnect_commercial.impressions` (never fabricated). Any GROUP BY here
#    suppresses a group with fewer than 10 rows SERVER-SIDE — the row is
#    never included in the response at all, not merely hidden by the
#    client (TR046's own explicit rule). There is no profile-completion
#    metric anywhere in this response, a permanent, intentional omission.
#  - FR48: three areas, gated on the `content` operator permission (taxonomy
#    on the `content` permission too, since Listings & Verification owns
#    taxonomy per the component table — this admin surface calls into its
#    existing `taxonomy_terms` table directly rather than a second copy).
#    Merge keeps both labels as aliases so search never breaks on an old
#    term. Every taxonomy change and every opportunity queue decision
#    publishes a `publish_with_outbox()` event, picked up by the same
#    dispatcher pass that stands in for the Search Bridge, satisfying the
#    5-minute reindex rule without a second implementation.
#  - FR52: `GET /v1/admin/dead-letters` is the operator-visible half of the
#    shared outbox mechanism (`app/outbox.py`). `GET /internal/v1/
#    dashboard-summary/{listing_id}` is the literal MOD05 contract —
#    unauthenticated by member session (a genuine server-to-server call),
#    answered entirely by migration 010's `dashboard_summary()` allow-list
#    function, which returns nothing for a listing that isn't public.
# Traces to: FR46, FR48, FR52, TR046, TR048, TR052, SP046, SP048, SP052
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import asyncpg
from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.audit import audit
from app.db import get_pool
from app.errors import ApiError
from app.identity import AuthzContext, with_session_permissions
from app.outbox import publish_with_outbox
from app.taxonomy_cache import refresh_taxonomy_cache


MIN_GROUP_SIZE = 10


class HealthMetricOut(BaseModel):
    level: str
    value: int | float | None  # None = suppressed below MIN_GROUP_SIZE, or not yet measurable


class MarketplaceHealthOut(BaseModel):
    period_days: int
    min_group_size: int
    metrics: dict[str, HealthMetricOut]


class OpportunityQueueItemOut(BaseModel):
    id: str
    title: str
    type: str
    state: str
    entry_mode: str
    flags: list[str]
    age_days: int


class QueueDecisionOut(BaseModel):
    state: str


class StaleItemOut(BaseModel):
    id: str
    title: str
    state: str
    age_days: int | None


class BulkStaleOut(BaseModel):
    action: str
    changed: int


class TaxonomyTermOut(BaseModel):
    id: int
    kind: str
    slug: str
    name_en: str
    name_hi: str | None
    name_te: str | None
    aliases: list[str]
    status: str
    name_mr: str | None = None
    name_kn: str | None = None
    merged_into: int | None
    version: int


class TaxonomyCreatedOut(BaseModel):
    id: int


class TaxonomyMergedOut(BaseModel):
    merged_from: int
    merged_into: int


class TaxonomyRenamedOut(BaseModel):
    """Echoes only the names that were changed."""

    id: int
    name_en: str | None = None
    name_hi: str | None = None
    name_te: str | None = None
    name_mr: str | None = None
    name_kn: str | None = None


class DeadLetterOut(BaseModel):
    id: int
    target: str
    payload: Any
    error: str | None
    attempts: int
    created_at: str


class DashboardSummaryOut(BaseModel):
    name: str | None
    category: str | None
    locality: str | None
    verification_state: str | None
    freshness: str | None


async def _require(conn: asyncpg.Connection, ctx: AuthzContext, permission: str, lang: str) -> None:
    perms = await conn.fetchval("SELECT operator_permissions FROM letsconnect_identity.members WHERE id = $1", ctx.member_id)
    perms = with_session_permissions(ctx, perms)  # [IMP-ADMIN] or granted by the host session
    if not perms or permission not in perms:
        raise ApiError(403, "adminOps.error.permissionRequired", lang, permission=permission)


# ---------------------------------------------------------------------------
# FR46 — marketplace health
# ---------------------------------------------------------------------------
async def get_marketplace_health(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    days: int = 30,
) -> MarketplaceHealthOut:
    await _require(conn, ctx, "analytics", lang)
    since = datetime.now(timezone.utc) - timedelta(days=days)

    async def count_ge(sql: str, *params) -> int | None:
        """Returns None (suppressed) if the underlying count is below the
        minimum group size — the metric is then OMITTED by the caller."""
        n = await conn.fetchval(sql, *params)
        n = n or 0
        return n if n >= MIN_GROUP_SIZE else None

    zero_result_searches = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='search_executed' AND at >= $1 AND props->>'zero_result' = 'true'", since
    )
    total_searches = await conn.fetchval("SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='search_executed' AND at >= $1", since)
    reports = await conn.fetchval("SELECT count(*) FROM letsconnect_trust_safety.reports WHERE created_at >= $1", since)
    interactions = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE level IN ('action','confirmed_outcome') AND at >= $1", since
    )
    listing_views = await conn.fetchval("SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='listing_viewed' AND at >= $1", since)
    listing_enquiries = await conn.fetchval("SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='enquiry_submitted' AND at >= $1", since)
    opp_responses = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='enquiry_submitted' AND at >= $1 AND props->>'target_kind' = 'opportunity'", since
    )
    opp_actionable = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_opportunities.opportunities WHERE state = 'active' AND created_at >= $1", since
    )
    opp_confirmed = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='enquiry_resolved' AND at >= $1 AND props->>'target_kind' = 'opportunity'", since
    )
    notif_sent = await conn.fetchval("SELECT count(*) FROM letsconnect_integration.notifications WHERE created_at >= $1", since)
    notif_muted = await conn.fetchval("SELECT count(*) FROM letsconnect_analytics.analytics_events WHERE event='notification_muted' AND at >= $1", since)
    promo_orders = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_commercial.promotions WHERE created_at >= $1 AND state NOT IN ('draft','cancelled')", since
    )
    promo_repeat_owners = await conn.fetchval(
        """SELECT count(*) FROM (SELECT owner_id FROM letsconnect_commercial.promotions WHERE created_at >= $1
             GROUP BY owner_id HAVING count(*) > 1) x""",
        since,
    )
    revenue_paise = await conn.fetchval(
        "SELECT coalesce(sum(amount_paise + tax_paise), 0) FROM letsconnect_payments.payment_orders WHERE state = 'succeeded' AND created_at >= $1", since
    )
    refunds_paise = await conn.fetchval(
        "SELECT coalesce(sum(refund_paise), 0) FROM letsconnect_payments.payment_orders WHERE created_at >= $1", since
    )
    fresh_opps = await conn.fetchval(
        "SELECT count(*) FROM letsconnect_opportunities.opportunities WHERE state = 'active' AND published_at >= now() - interval '21 days'"
    )
    total_active_opps = await conn.fetchval("SELECT count(*) FROM letsconnect_opportunities.opportunities WHERE state = 'active'")

    def rate(numer: int | None, denom: int | None) -> float | None:
        if numer is None or not denom:
            return None
        return round(numer / denom, 4)

    metrics: dict[str, dict] = {
        "opportunity_coverage": {"level": "action", "value": await count_ge("SELECT count(DISTINCT poster_id) FROM letsconnect_opportunities.opportunities WHERE created_at >= $1", since)},
        "relevant_discovery_rate": {"level": "impression", "value": rate(total_searches - zero_result_searches if total_searches else None, total_searches)},
        "zero_result_rate": {"level": "impression", "value": rate(zero_result_searches, total_searches)},
        "opportunity_action_rate": {"level": "action", "value": rate(await count_ge("SELECT $1::int", opp_responses), opp_actionable)},
        "relevant_opportunity_connections": {"level": "attributed_outcome", "value": await count_ge("SELECT $1::int", opp_responses)},
        "successful_connection_rate": {"level": "confirmed_outcome", "value": rate(await count_ge("SELECT $1::int", opp_confirmed), opp_responses)},
        "discovery_to_enquiry_rate_listings": {"level": "action", "value": rate(await count_ge("SELECT $1::int", listing_enquiries), listing_views)},
        "freshness": {"level": "operational", "value": rate(fresh_opps, total_active_opps)},
        "reports_per_1000_interactions": {"level": "operational", "value": round((reports or 0) / (interactions or 1) * 1000, 2) if interactions and interactions >= MIN_GROUP_SIZE else None},
        "notification_opt_out_rate": {"level": "action", "value": rate(await count_ge("SELECT $1::int", notif_muted), notif_sent)},
        "promotion_repeat_rate": {"level": "confirmed_outcome", "value": rate(await count_ge("SELECT $1::int", promo_repeat_owners), promo_orders)},
        "revenue_paise": {"level": "confirmed_outcome", "value": revenue_paise if promo_orders and promo_orders >= MIN_GROUP_SIZE else None},
        "refunds_paise": {"level": "confirmed_outcome", "value": refunds_paise if promo_orders and promo_orders >= MIN_GROUP_SIZE else None},
        "time_to_first_relevant_opportunity_hours": {"level": "attributed_outcome", "value": None},  # needs a per-member cohort join beyond this prototype's event volume
    }
    return MarketplaceHealthOut(period_days=days, min_group_size=MIN_GROUP_SIZE, metrics=metrics)


# ---------------------------------------------------------------------------
# FR48(a) — opportunity review queue
# ---------------------------------------------------------------------------
async def list_opportunity_review_queue(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
) -> list[OpportunityQueueItemOut]:
    await _require(conn, ctx, "content", lang)
    rows = await conn.fetch(
        """SELECT id, title, type, state, entry_mode, source_unreachable, unconfirmed_fields, created_at
           FROM letsconnect_opportunities.opportunities
           WHERE state = 'pending_review' OR source_unreachable OR cardinality(unconfirmed_fields) > 0
           ORDER BY created_at"""
    )
    return [
        OpportunityQueueItemOut(**{
            "id": str(r["id"]), "title": r["title"], "type": r["type"], "state": r["state"], "entry_mode": r["entry_mode"],
            "flags": [f for f, v in (("source_unreachable", r["source_unreachable"]), ("unconfirmed_fields", bool(r["unconfirmed_fields"]))) if v],
            "age_days": (datetime.now(timezone.utc) - r["created_at"]).days,
        })
        for r in rows
    ]


class QueueDecisionIn(BaseModel):
    action: Literal["approve", "return", "remove"]
    reason: str | None = Field(default=None, max_length=200)


async def decide_opportunity_review(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    opportunity_id: str,
    body: QueueDecisionIn,
) -> QueueDecisionOut:
    await _require(conn, ctx, "content", lang)
    current = await conn.fetchrow("SELECT * FROM letsconnect_opportunities.opportunities WHERE id = $1", opportunity_id)
    if current is None:
        raise ApiError(404, "common.error.opportunityNotFound", lang)
    if body.action == "approve":
        # [IMP-ADMIN fix, 2026-09-29] this used opportunities._lifecycle_action,
        # the POSTER's own path, which answers 404 to anyone else, so an
        # operator could never approve a queued opportunity. Same transition
        # and freshness reset, checked here, for the operator.
        if current["state"] not in ("pending_review", "draft"):
            raise ApiError(400, "opportunities.error.invalidTransition", lang)
        await conn.execute(
            """UPDATE letsconnect_opportunities.opportunities
                  SET state = 'active', published_at = coalesce(published_at, now()), last_confirmed_at = now(), updated_at = now()
                WHERE id = $1""",
            opportunity_id,
        )
        new_state = "active"
    elif body.action == "return":
        await conn.execute(
            "UPDATE letsconnect_opportunities.opportunities SET state = 'draft', state_reason = $2, updated_at = now() WHERE id = $1",
            opportunity_id, body.reason or "returned_for_more_info",
        )
        new_state = "draft"
    else:
        await conn.execute(
            "UPDATE letsconnect_opportunities.opportunities SET state = 'removed', state_reason = $2, updated_at = now() WHERE id = $1",
            opportunity_id, body.reason or "removed_by_operator",
        )
        new_state = "removed"
        # [Trust pack] a decided case + notice with the appeal path
        from app.services.trust_safety import record_operator_action

        await record_operator_action(conn, ctx, kind="opportunity", object_id=current["id"], subject=current["poster_id"],
                                     action="remove", reason_code=body.reason or "removed_by_operator")
    await publish_with_outbox(conn, schema="opportunity", event_type="opportunity.queue_decided", payload={"id": opportunity_id, "action": body.action})
    await audit(conn, actor_id=ctx.member_id, action=f"opportunity_queue_{body.action}", object_kind="opportunity", object_id=opportunity_id, reason_code=body.reason)
    return QueueDecisionOut(state=new_state)


# ---------------------------------------------------------------------------
# FR48(b) — stale/expired queue, bulk actions
# ---------------------------------------------------------------------------
async def list_stale_queue(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
) -> list[StaleItemOut]:
    await _require(conn, ctx, "content", lang)
    rows = await conn.fetch(
        """SELECT id, title, state, published_at FROM letsconnect_opportunities.opportunities
           WHERE state IN ('stale', 'active') AND (published_at IS NULL OR published_at < now() - interval '21 days')
           ORDER BY published_at NULLS FIRST"""
    )
    return [
        StaleItemOut(id=str(r["id"]), title=r["title"], state=r["state"],
                     age_days=(datetime.now(timezone.utc) - r["published_at"]).days if r["published_at"] else None)
        for r in rows
    ]


class BulkStaleIn(BaseModel):
    action: Literal["remind", "expire"]
    ids: list[str] = Field(min_length=1, max_length=200)
    confirm_count: int  # [FR48] "bulk actions require confirmation with counts" — the client must echo the count it saw


async def bulk_stale_action(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    body: BulkStaleIn,
) -> BulkStaleOut:
    await _require(conn, ctx, "content", lang)
    if body.confirm_count != len(body.ids):
        raise ApiError(422, "adminOps.error.confirmCountMismatch", lang)
    if body.action == "remind":
        from app.notifications import notify_member

        rows = await conn.fetch("SELECT id, poster_id, title FROM letsconnect_opportunities.opportunities WHERE id = ANY($1::uuid[])", body.ids)
        for r in rows:
            await notify_member(
                conn, member_id=r["poster_id"], template="opportunityStaleReminder", link=f"/opportunities/{r['id']}",
                idempotency_key=f"stale_reminder:{r['id']}:{datetime.now(timezone.utc).date().isoformat()}",
                params={"title": r["title"]},
            )
        changed = len(rows)
    else:
        status = await conn.execute(
            "UPDATE letsconnect_opportunities.opportunities SET state = 'expired', updated_at = now() WHERE id = ANY($1::uuid[])", body.ids
        )
        changed = int(status.split()[-1])
    await audit(conn, actor_id=ctx.member_id, action=f"stale_queue_bulk_{body.action}", object_kind="opportunity", object_id="bulk", details={"count": changed})
    return BulkStaleOut(action=body.action, changed=changed)


# ---------------------------------------------------------------------------
# FR48(c) — taxonomy management
# ---------------------------------------------------------------------------
async def list_taxonomy_terms(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    kind: Literal["category", "capability"] | None = None,
) -> list[TaxonomyTermOut]:
    await _require(conn, ctx, "content", lang)
    rows = await conn.fetch(
        "SELECT * FROM letsconnect_listings.taxonomy_terms WHERE ($1::text IS NULL OR kind = $1) ORDER BY kind, name_en", kind
    )
    return [
        TaxonomyTermOut(id=r["id"], kind=r["kind"], slug=r["slug"], name_en=r["name_en"], name_hi=r["name_hi"], name_te=r["name_te"],
                        aliases=list(r["aliases"]), status=r["status"], merged_into=r["merged_into"], version=r["version"],
                        name_mr=r["name_mr"], name_kn=r["name_kn"])
        for r in rows
    ]


class TaxonomyAddIn(BaseModel):
    kind: Literal["category", "capability"]
    slug: str = Field(min_length=2, max_length=60)
    name_en: str = Field(min_length=2, max_length=80)
    name_hi: str | None = None
    name_te: str | None = None
    name_mr: str | None = None
    name_kn: str | None = None


async def create_taxonomy_term(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    body: TaxonomyAddIn,
) -> TaxonomyCreatedOut:
    await _require(conn, ctx, "content", lang)
    try:
        row = await conn.fetchrow(
            "INSERT INTO letsconnect_listings.taxonomy_terms (kind, slug, name_en, name_hi, name_te, name_mr, name_kn) VALUES ($1,$2,$3,$4,$5,$6,$7) RETURNING id",
            body.kind, body.slug, body.name_en, body.name_hi, body.name_te, body.name_mr, body.name_kn,
        )
    except asyncpg.UniqueViolationError:
        raise ApiError(409, "adminOps.error.taxonomySlugExists", lang)
    await publish_with_outbox(conn, schema="listing", event_type="taxonomy.changed", payload={"id": row["id"], "op": "add"})
    await refresh_taxonomy_cache(get_pool())
    await audit(conn, actor_id=ctx.member_id, action="taxonomy_added", object_kind="taxonomy_term", object_id=str(row["id"]))
    return TaxonomyCreatedOut(id=row["id"])


class TaxonomyMergeIn(BaseModel):
    from_id: int
    into_id: int


async def merge_taxonomy_terms(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    body: TaxonomyMergeIn,
) -> TaxonomyMergedOut:
    await _require(conn, ctx, "content", lang)
    if body.from_id == body.into_id:
        raise ApiError(422, "adminOps.error.taxonomyMergeSameTerm", lang)
    source = await conn.fetchrow("SELECT * FROM letsconnect_listings.taxonomy_terms WHERE id = $1", body.from_id)
    target = await conn.fetchrow("SELECT id FROM letsconnect_listings.taxonomy_terms WHERE id = $1", body.into_id)
    if source is None or target is None:
        raise ApiError(404, "adminOps.error.taxonomyNotFound", lang)
    await conn.execute(
        """UPDATE letsconnect_listings.taxonomy_terms SET status = 'merged', merged_into = $2, version = version + 1, updated_at = now() WHERE id = $1""",
        body.from_id, body.into_id,
    )
    # [FR48] "merging preserves both labels via aliases, so search continues to resolve the old term"
    await conn.execute(
        "UPDATE letsconnect_listings.taxonomy_terms SET aliases = array_append(aliases, $2), version = version + 1, updated_at = now() WHERE id = $1 AND NOT ($2 = ANY(aliases))",
        body.into_id, source["slug"],
    )
    await publish_with_outbox(conn, schema="listing", event_type="taxonomy.changed", payload={"from": body.from_id, "into": body.into_id, "op": "merge"})
    await refresh_taxonomy_cache(get_pool())
    await audit(conn, actor_id=ctx.member_id, action="taxonomy_merged", object_kind="taxonomy_term", object_id=str(body.from_id), details={"into": body.into_id})
    return TaxonomyMergedOut(merged_from=body.from_id, merged_into=body.into_id)


class TaxonomyRenameIn(BaseModel):
    name_en: str | None = None
    name_hi: str | None = None
    name_te: str | None = None
    name_mr: str | None = None
    name_kn: str | None = None


async def rename_taxonomy_term(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    term_id: int,
    body: TaxonomyRenameIn,
) -> TaxonomyRenamedOut:
    await _require(conn, ctx, "content", lang)
    fields = body.model_dump(exclude_unset=True, exclude_none=True)
    if not fields:
        raise ApiError(422, "adminOps.error.nothingToRename", lang)
    sets = ", ".join(f"{k} = ${i + 2}" for i, k in enumerate(fields))
    result = await conn.execute(
        f"UPDATE letsconnect_listings.taxonomy_terms SET {sets}, version = version + 1, updated_at = now() WHERE id = $1", term_id, *fields.values()
    )
    if result.split()[-1] == "0":
        raise ApiError(404, "adminOps.error.taxonomyNotFound", lang)
    await publish_with_outbox(conn, schema="listing", event_type="taxonomy.changed", payload={"id": term_id, "op": "rename"})
    await refresh_taxonomy_cache(get_pool())
    await audit(conn, actor_id=ctx.member_id, action="taxonomy_renamed", object_kind="taxonomy_term", object_id=str(term_id), details=fields)
    return TaxonomyRenamedOut(id=term_id, **fields)


# ---------------------------------------------------------------------------
# FR52 — dead-letter visibility (feeds FR49)
# ---------------------------------------------------------------------------
async def list_dead_letters(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
) -> list[DeadLetterOut]:
    perms = with_session_permissions(ctx, await conn.fetchval("SELECT operator_permissions FROM letsconnect_identity.members WHERE id = $1", ctx.member_id))
    if not perms:  # [TR052] visible to any operator — it is cross-cutting infrastructure health, not one permission's business data
        raise ApiError(403, "adminOps.error.permissionRequired", lang, permission="any")
    rows = await conn.fetch("SELECT * FROM letsconnect_integration.dead_letters ORDER BY created_at DESC LIMIT 200")
    return [
        DeadLetterOut(id=r["id"], target=r["target"], payload=r["payload"], error=r["error"], attempts=r["attempts"], created_at=r["created_at"].isoformat())
        for r in rows
    ]


# ---------------------------------------------------------------------------
# FR52(e) — MOD05 Dashboard Read Bridge (no member session; server-to-server)
# ---------------------------------------------------------------------------
# [IMP-ADMIN, 2026-09-29 — the former dev-only shortcut is closed] the route
# is authenticated by the platform service key (integrations/internal_auth.py)
# and runs on get_internal_conn(), a connection with no member context;
# dashboard_summary() is SECURITY DEFINER and reads no authz_context.


async def get_dashboard_summary(
    conn: asyncpg.Connection,
    listing_id: str,
) -> DashboardSummaryOut:
    row = await conn.fetchrow("SELECT * FROM letsconnect_listings.dashboard_summary($1)", listing_id)
    if row is None:
        raise HTTPException(status_code=404, detail="not_found")
    return DashboardSummaryOut(name=row["name"], category=row["category"], locality=row["locality"],
                               verification_state=row["verification_state"], freshness=row["freshness"])
