# [TR033] Business Workspace entitlement, renewal and grace (FR33).
# [TR034] Multi-user workspace roles (FR34).
# Approach:
#  - Every route begins with the Authorization Engine (`app/authz.py`), which
#    is the single place that reads role + entitlement state (TR033/SP033). No
#    route re-checks `entitlements.state` itself, and the database enforces the
#    same rule underneath through `is_workspace_collaborator()`.
#  - Purchase follows FR54's two steps exactly as boosts do: creating the
#    entitlement charges nothing, and `confirm-purchase` (with an explicit
#    `confirmed: true`) is the only route that can start a payment. The plan's
#    own disclosure — price, tax, renewal date, what is included and the
#    explicit "never included" list — is returned for the one screen to show.
#  - The plan NEVER grants verification, reputation, ranking, eligibility or
#    private member data: it unlocks exactly `team` and `campaigns` in
#    `ENTITLEMENT_REQUIRED`, and nothing in this module reads entitlement state
#    when ranking, verifying or moderating.
#  - Renewal (FR33/FR54): the scheduled pass reminds 3 days ahead and will not
#    let a renewal proceed unless that reminder was actually delivered; then a
#    7-day grace, then Paused with all data retained (no delete anywhere).
#  - Roles (FR34): invite by phone resolves a member id through the Identity
#    Bridge's own lookup, the invitee must accept, an invite expires after 30
#    days, and revocation takes effect on the very next request because nothing
#    is cached. Revoking a LetsConnect role never touches the platform session —
#    this module owns no sessions at all.
#  - Every team action is audited against the acting individual (FR34/FR49).
# Reference (Upwork + WorkIndia lens): Upwork's Agency/company model and
# WorkIndia's employer accounts both let several people act for one business
# with distinct roles, and both make the invited person accept before they can
# act — followed here. Neither sells verification with the plan, and neither
# does LetsConnect.
# Traces to: FR33, FR34, FR54, TR033, TR034, SP033, SP034
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

import asyncpg
from pydantic import BaseModel, Field

from app import authz
from app.audit import audit
from app.errors import ApiError
from app.i18n import LAUNCH_LANGUAGES, translate
from app.identity import AuthzContext
from app.services.commercial import _history, products_for_kind
from app.services.payments import GatewayUnavailable, create_payment_order


INVITE_ROLES = ("admin", "operator")


class WorkspaceSummaryOut(BaseModel):
    listing_id: str
    listing_name: str | None
    role: str


class WorkspacePlanOut(BaseModel):
    id: str
    version: int
    billing: str | None
    duration_days: int | None
    price_paise: int
    tax_paise: int
    total_paise: int
    capabilities: list[str]


class WorkspaceEntitlementOut(BaseModel):
    id: str
    state: str | None
    active: bool
    renews_at: str | None
    grace_until: str | None
    cancel_at_period_end: bool
    product_id: str | None
    product_version: int | None


class WorkspaceMemberOut(BaseModel):
    id: str
    member_id: str | None
    display_name: str | None
    phone_masked: str | None
    role: str
    state: str
    invited_at: str
    expires_at: str | None


class WorkspaceCampaignOut(BaseModel):
    id: str
    name: str
    state: str
    starts_at: str | None
    ends_at: str | None


class WorkspaceOut(BaseModel):
    listing_id: str
    listing_name: str | None
    role: str
    is_owner: bool
    entitlement: WorkspaceEntitlementOut | None
    capabilities: list[str]
    plans: list[WorkspacePlanOut]
    members: list[WorkspaceMemberOut]
    campaigns: list[WorkspaceCampaignOut]


class EntitlementCreatedOut(BaseModel):
    id: str
    state: str
    plan: WorkspacePlanOut


class EntitlementPurchaseOut(BaseModel):
    """`payment_order_id` is present only when a gateway order was created."""

    state: str
    checkout_url: str | None
    notice: str | None
    payment_order_id: str | None = None


class RenewalOut(BaseModel):
    cancel_at_period_end: bool
    renews_at: str | None


class EntitlementOut(BaseModel):
    id: str
    listing_id: str
    listing_name: str | None
    state: str
    product_id: str
    product_version: int
    price_paise: int
    tax_paise: int
    renews_at: str | None
    grace_until: str | None
    cancel_at_period_end: bool


class InviteCreatedOut(BaseModel):
    id: str
    state: str
    role: str
    member_known: bool
    expires_at: str


class WorkspaceInviteOut(BaseModel):
    id: str
    listing_id: str
    listing_name: str | None
    role: str
    invited_at: str
    expires_at: str


class InviteAnswerOut(BaseModel):
    state: str


class RoleChangeOut(BaseModel):
    state: str
    role: str


async def _notify_workspace(
    conn: asyncpg.Connection,
    *,
    listing_id: str,
    recipient: str,
    template: str,
    link: str,
    idempotency_key: str,
    params: dict[str, str] | None = None,
    key_params: dict[str, str] | None = None,
) -> bool:
    import json

    texts = {}
    for lang in LAUNCH_LANGUAGES:
        values = dict(params or {})
        for name, key in (key_params or {}).items():
            values[name] = translate(key, lang)
        texts[lang] = {
            "title": translate(f"notifications.{template}.title", lang, **values),
            "body": translate(f"notifications.{template}.body", lang, **values),
        }
    return await conn.fetchval(
        "SELECT letsconnect_commercial.notify_workspace_member($1, $2, $3, $4::jsonb, $5, $6)",
        listing_id, recipient, template, json.dumps(texts, ensure_ascii=False), link, idempotency_key,
    )


def _plan_out(product: dict) -> dict:
    return {
        "id": product["id"], "version": product["version"], "billing": product["billing"],
        "duration_days": product["duration_days"], "price_paise": product["price_paise"],
        "tax_paise": product["tax_paise"], "total_paise": product["total_paise"],
        "capabilities": product["capabilities"],
    }


async def list_my_workspaces(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
) -> list[WorkspaceSummaryOut]:
    """Listings the member can open a workspace for: their own, plus any where
    they hold an active role.
    [Backend A, 2026-09-30 — one profile per member] A member owns at most one
    workspace: the one on their profile (the live listing; a suspended one
    only when no live one exists). Archived listings, including listings
    merged into the profile, are never a workspace, and a workspace is named
    after the business when the profile has one."""
    rows = await conn.fetch(
        """(SELECT l.id, COALESCE(l.business_name, l.name) AS name, 'owner' AS role FROM letsconnect_listings.listings l
             WHERE l.owner_id = $1 AND l.state <> 'archived'
             ORDER BY (l.state IN ('draft','submitted','active_unverified','active_verified')) DESC, l.updated_at DESC
             LIMIT 1)
           UNION
           SELECT l.id, COALESCE(l.business_name, l.name), wm.role FROM letsconnect_commercial.workspace_members wm
             JOIN letsconnect_listings.listings l ON l.id = wm.listing_id::uuid
            WHERE wm.member_id = $1 AND wm.state = 'active' AND l.state <> 'archived' AND l.owner_id <> $1""",
        ctx.member_id,
    )
    return [WorkspaceSummaryOut(listing_id=str(r["id"]), listing_name=r["name"], role=r["role"]) for r in rows]


# [Real bug found via curl sweep, fixed here] this fixed-path route MUST be
# registered before the /v1/workspace/{listing_id} route below — otherwise
# Starlette matches "/v1/workspace/mine" against {listing_id}="mine" first
# and profile.tsx's "my workspaces" call always 404s. Same class of bug as
# any other static-vs-dynamic route ordering issue; the "mine" route now
# comes first, exactly once, and was deleted from its old spot further down.
async def get_workspace(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    listing_id: str,
) -> WorkspaceOut:
    wctx = await authz.workspace_context(conn, listing_id)
    if wctx is None or wctx.role == "none":
        raise ApiError(404, "workspace.error.notFound", lang)
    # [Backend A, 2026-09-30] a listing merged into a profile has no workspace
    # of its own any more; point the caller at the profile's instead.
    listing = await conn.fetchrow(
        "SELECT state, state_reason, COALESCE(business_name, name) AS label FROM letsconnect_listings.listings WHERE id = $1::uuid", listing_id)
    if listing is not None and listing["state"] == "archived":
        reason = listing["state_reason"] or ""
        raise ApiError(404, "workspace.error.notFound", lang,
                       extra={"merged_into": reason.split(":", 1)[1] if reason.startswith("merged_into:") else None})
    if listing is not None:
        wctx.listing_name = listing["label"]
    members: list[dict] = []
    if wctx.can("team"):
        rows = await conn.fetch("SELECT * FROM letsconnect_commercial.workspace_members_for($1)", listing_id)
        members = [
            {
                "id": str(r["id"]), "member_id": r["member_id"], "display_name": r["display_name"],
                "phone_masked": r["phone_masked"], "role": r["role"], "state": r["state"],
                "invited_at": r["invited_at"].isoformat(), "expires_at": r["expires_at"].isoformat() if r["expires_at"] else None,
            }
            for r in rows
        ]
    campaigns = await conn.fetch(
        "SELECT id, name, state, starts_at, ends_at FROM letsconnect_commercial.campaigns WHERE listing_id = $1 ORDER BY created_at DESC",
        listing_id,
    )
    return WorkspaceOut(**{
        "listing_id": listing_id, "listing_name": wctx.listing_name, "role": wctx.role,
        "is_owner": wctx.role == "owner",
        "entitlement": None if wctx.entitlement_id is None else {
            "id": wctx.entitlement_id, "state": wctx.entitlement_state, "active": wctx.entitlement_active,
            "renews_at": wctx.renews_at, "grace_until": wctx.grace_until,
            "cancel_at_period_end": wctx.cancel_at_period_end,
            "product_id": wctx.product_id, "product_version": wctx.product_version,
        },
        "capabilities": sorted(c for c in authz.ROLE_CAPABILITIES[wctx.role] if wctx.can(c)),
        "plans": [_plan_out(p) for p in await products_for_kind(conn, "workspace")],
        "members": members,
        "campaigns": [
            {"id": str(c["id"]), "name": c["name"], "state": c["state"],
             "starts_at": c["starts_at"].isoformat() if c["starts_at"] else None,
             "ends_at": c["ends_at"].isoformat() if c["ends_at"] else None}
            for c in campaigns
        ],
    })


class EntitlementIn(BaseModel):
    listing_id: str
    product_id: str


async def create_entitlement(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    body: EntitlementIn,
) -> EntitlementCreatedOut:
    wctx = await authz.require(conn, body.listing_id, "billing", lang)
    # [Declared RLS constraint] `entitlements` WITH CHECK admits only
    # `owner_id = self`, so buying the plan is the listing owner's action even
    # though FR34 gives an Admin "everything except delete/transfer". Recorded
    # as a gap for Step 7a rather than worked around.
    if wctx.role != "owner":
        raise ApiError(403, "workspace.error.ownerOnly", lang)
    if wctx.entitlement_state in ("active", "awaiting_payment"):
        raise ApiError(409, "workspace.error.planExists", lang)
    product = next((p for p in await products_for_kind(conn, "workspace") if p["id"] == body.product_id), None)
    if product is None:
        raise ApiError(422, "workspace.error.productNotFound", lang)
    row = await conn.fetchrow(
        """INSERT INTO letsconnect_commercial.entitlements
             (listing_id, owner_id, product_id, product_version, price_paise, tax_paise, state)
           VALUES ($1, $2, $3, $4, $5, $6, 'awaiting_payment') RETURNING id""",
        body.listing_id, ctx.member_id, product["id"], product["version"], product["price_paise"], product["tax_paise"],
    )
    await conn.execute(
        "INSERT INTO letsconnect_commercial.commercial_order_history (order_kind, order_id, from_state, to_state, reason) VALUES ('entitlement', $1, NULL, 'awaiting_payment', 'created')",
        row["id"],
    )
    await audit(conn, actor_id=ctx.member_id, action="entitlement_created", object_kind="entitlement", object_id=row["id"],
                details={"listing_id": body.listing_id, "product_id": product["id"], "product_version": product["version"]})
    return EntitlementCreatedOut(id=str(row["id"]), state="awaiting_payment", plan=_plan_out(product))


class ConfirmIn(BaseModel):
    confirmed: Literal[True]  # [TR054] explicit confirmation of the disclosure screen


async def _own_entitlement(conn: asyncpg.Connection, entitlement_id: str, member_id: str, lang: str) -> asyncpg.Record:
    try:
        row = await conn.fetchrow(
            "SELECT * FROM letsconnect_commercial.entitlements WHERE id = $1 AND owner_id = $2", entitlement_id, member_id
        )
    except asyncpg.DataError:
        row = None
    if row is None:
        raise ApiError(404, "workspace.error.entitlementNotFound", lang)
    return row


async def confirm_entitlement_purchase(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    entitlement_id: str,
    body: ConfirmIn,
) -> EntitlementPurchaseOut:
    ent = await _own_entitlement(conn, entitlement_id, ctx.member_id, lang)
    if ent["state"] not in ("awaiting_payment", "paused"):
        raise ApiError(400, "workspace.error.invalidTransition", lang)
    try:
        order = await create_payment_order(
            conn, kind="entitlement", ref_id=ent["id"], member_id=ctx.member_id,
            amount_paise=ent["price_paise"], tax_paise=ent["tax_paise"],
            description=f"LetsConnect Business Workspace {ent['product_id']} v{ent['product_version']}",
            return_path=f"/workspace/{ent['listing_id']}",
        )
    except GatewayUnavailable:
        return EntitlementPurchaseOut(state=ent["state"], checkout_url=None, notice="gatewayUnavailable")
    await audit(conn, actor_id=ctx.member_id, action="entitlement_purchase_confirmed", object_kind="entitlement",
                object_id=ent["id"], details={"payment_order_id": order["id"]})
    return EntitlementPurchaseOut(state=ent["state"], checkout_url=order["checkout_url"], payment_order_id=order["id"], notice=None)


class RenewalIn(BaseModel):
    cancel_at_period_end: bool


async def set_entitlement_renewal(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    entitlement_id: str,
    body: RenewalIn,
) -> RenewalOut:
    """[FR33] Cancelling stops the renewal at period end — access continues to
    the paid-through date and nothing is deleted. There is no hidden
    auto-renewal: the member can turn it back on from the same control."""
    ent = await _own_entitlement(conn, entitlement_id, ctx.member_id, lang)
    await conn.execute(
        "UPDATE letsconnect_commercial.entitlements SET cancel_at_period_end = $2, updated_at = now() WHERE id = $1",
        ent["id"], body.cancel_at_period_end,
    )
    await _history(conn, ent["id"], ent["state"], ent["state"],
                   "renewal_cancelled" if body.cancel_at_period_end else "renewal_resumed", order_kind="entitlement")
    await audit(conn, actor_id=ctx.member_id, action="entitlement_renewal_set", object_kind="entitlement",
                object_id=ent["id"], details={"cancel_at_period_end": body.cancel_at_period_end})
    return RenewalOut(cancel_at_period_end=body.cancel_at_period_end, renews_at=ent["renews_at"].isoformat() if ent["renews_at"] else None)


async def list_my_entitlements(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
) -> list[EntitlementOut]:
    rows = await conn.fetch(
        """SELECT e.*, COALESCE(l.business_name, l.name) AS listing_name FROM letsconnect_commercial.entitlements e
           LEFT JOIN letsconnect_listings.listings l ON l.id = e.listing_id::uuid
           WHERE e.owner_id = $1 ORDER BY e.created_at DESC""",
        ctx.member_id,
    )
    return [
        EntitlementOut(
            id=str(r["id"]), listing_id=r["listing_id"], listing_name=r["listing_name"], state=r["state"],
            product_id=r["product_id"], product_version=r["product_version"],
            price_paise=r["price_paise"], tax_paise=r["tax_paise"],
            renews_at=r["renews_at"].isoformat() if r["renews_at"] else None,
            grace_until=r["grace_until"].isoformat() if r["grace_until"] else None,
            cancel_at_period_end=r["cancel_at_period_end"],
        )
        for r in rows
    ]


class InviteIn(BaseModel):
    phone: str = Field(min_length=8, max_length=20)
    role: Literal["admin", "operator"]


async def invite_workspace_member(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    listing_id: str,
    body: InviteIn,
) -> InviteCreatedOut:
    await authz.require(conn, listing_id, "team", lang)
    phone = body.phone.strip()
    # [TR034/SP034] resolved through the Identity Bridge's own lookup, never a
    # locally guessed mapping. An unknown phone still gets an invite, held for
    # 30 days until that person joins ForKhatri (FR34).
    member_id = await conn.fetchval("SELECT letsconnect_identity.member_id_for_phone($1)", phone)
    if member_id == ctx.member_id:
        raise ApiError(400, "workspace.error.cannotInviteSelf", lang)
    owner_id = await conn.fetchval("SELECT owner_id FROM letsconnect_listings.listings WHERE id = $1", listing_id)
    if member_id and member_id == owner_id:
        raise ApiError(400, "workspace.error.cannotInviteOwner", lang)
    existing = await conn.fetchval(
        """SELECT count(*) FROM letsconnect_commercial.workspace_members
           WHERE listing_id = $1 AND state IN ('pending','active') AND (phone = $2 OR ($3::text IS NOT NULL AND member_id = $3))""",
        listing_id, phone, member_id,
    )
    if existing:
        raise ApiError(409, "workspace.error.alreadyInvited", lang)
    row = await conn.fetchrow(
        """INSERT INTO letsconnect_commercial.workspace_members (listing_id, member_id, phone, role, state, invited_by)
           VALUES ($1, $2, $3, $4, 'pending', $5) RETURNING id, expires_at""",
        listing_id, member_id, phone, body.role, ctx.member_id,
    )
    if member_id:
        await _notify_workspace(
            conn, listing_id=listing_id, recipient=member_id, template="workspaceInvite",
            link="/profile", idempotency_key=f"workspace_invite:{row['id']}",
            params={"business": await conn.fetchval("SELECT name FROM letsconnect_listings.listings WHERE id = $1", listing_id) or ""},
            key_params={"role": f"workspace.role.{body.role}"},
        )
    await audit(conn, actor_id=ctx.member_id, action="workspace_invited", object_kind="workspace_member", object_id=row["id"],
                details={"listing_id": listing_id, "role": body.role, "member_id": member_id, "pending_join": member_id is None})
    return InviteCreatedOut(
        id=str(row["id"]), state="pending", role=body.role,
        member_known=member_id is not None, expires_at=row["expires_at"].isoformat(),
    )


async def list_my_workspace_invites(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
) -> list[WorkspaceInviteOut]:
    rows = await conn.fetch("SELECT * FROM letsconnect_commercial.pending_invites_for_me()")
    return [
        WorkspaceInviteOut(
            id=str(r["id"]), listing_id=r["listing_id"], listing_name=r["listing_name"], role=r["role"],
            invited_at=r["invited_at"].isoformat(), expires_at=r["expires_at"].isoformat(),
        )
        for r in rows
    ]


class AnswerIn(BaseModel):
    accept: bool


async def answer_workspace_invite(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    invite_id: str,
    body: AnswerIn,
) -> InviteAnswerOut:
    try:
        async with conn.transaction():
            state = await conn.fetchval("SELECT letsconnect_commercial.answer_invite($1, $2)", invite_id, body.accept)
    except asyncpg.DataError:
        raise ApiError(404, "workspace.error.inviteNotFound", lang)
    except asyncpg.RaiseError as exc:
        if "invite_expired" in str(exc):
            raise ApiError(400, "workspace.error.inviteExpired", lang)
        raise ApiError(404, "workspace.error.inviteNotFound", lang)
    await audit(conn, actor_id=ctx.member_id, action="workspace_invite_answered", object_kind="workspace_member",
                object_id=invite_id, details={"accepted": body.accept, "state": state})
    return InviteAnswerOut(state=state)


class RoleChangeIn(BaseModel):
    state: Literal["active", "revoked"]
    role: Literal["admin", "operator"] | None = None


async def change_workspace_member_role(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    member_row_id: str,
    body: RoleChangeIn,
) -> RoleChangeOut:
    """[FR34] Revocation is effective immediately: nothing caches the role, so
    the member's very next request is denied. The member's ForKhatri platform
    session is untouched — LetsConnect owns no sessions."""
    try:
        async with conn.transaction():
            row = await conn.fetchrow(
                "SELECT * FROM letsconnect_commercial.set_member_role_state($1, $2, $3)", member_row_id, body.state, body.role
            )
    except asyncpg.DataError:
        raise ApiError(404, "workspace.error.memberNotFound", lang)
    except asyncpg.RaiseError as exc:
        message = str(exc)
        if "plan_required" in message:
            raise ApiError(403, "workspace.error.planRequired", lang)
        if "role_not_allowed" in message:
            raise ApiError(403, "workspace.error.roleNotAllowed", lang)
        raise ApiError(404, "workspace.error.memberNotFound", lang)
    if row["member_id"]:
        await _notify_workspace(
            conn, listing_id=row["listing_id"], recipient=row["member_id"],
            template="workspaceRoleRevoked" if body.state == "revoked" else "workspaceRoleChanged",
            link="/profile", idempotency_key=f"workspace_role:{member_row_id}:{body.state}:{body.role or ''}",
            params={"business": await conn.fetchval("SELECT name FROM letsconnect_listings.listings WHERE id = $1::uuid", row["listing_id"]) or ""},
            key_params={"role": f"workspace.role.{row['role']}"},
        )
    await audit(conn, actor_id=ctx.member_id, action="workspace_role_changed", object_kind="workspace_member",
                object_id=member_row_id, details={"state": body.state, "role": row["role"], "listing_id": row["listing_id"]})
    return RoleChangeOut(state=row["state"], role=row["role"])

