# [TR022] Submit an Enquiry or Opportunity Response (FR22). [TR023] Provider
# manages the Enquiry lifecycle (FR23). [TR024] Consent-based contact
# disclosure and blocking (FR24).
# Approach: `action_type` is ALWAYS resolved server-side from the target's
# own type — reusing the opportunities service's TYPE_ACTION_LABEL mapping for
# opportunity targets and a fixed 'enquire' for listing targets — never
# accepted as client input (closes the exact Spoofing risk SP022 names:
# "client-supplied action_type claiming a different action than the target
# actually supports"). The DB's own partial unique index
# (`enquiries_one_open_per_target`) is the actual 1-open-enquiry-per-target
# enforcement — this service's own pre-check is a friendlier error message on
# top of it, not the enforcement itself, closing the race condition an
# application-only check could miss. Idempotency-CC: `Idempotency-Key`
# header via the shared `letsconnect_platform.idempotency_key` table.
# Traces to: FR22, FR23, FR24, TR022, TR023, TR024, SP022, SP023, SP024
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Literal

import asyncpg
from pydantic import BaseModel, Field

from app.services import hooks
from app.services.listings import require_profile
from app.errors import ApiError
from app.i18n import translate
from app.identity import AuthzContext
from app.money import DEFAULT_CURRENCY
from app.services.opportunities import TYPE_ACTION_LABEL, structured_from_row
from app.services.privacy import require_accepted
from app.services.reviews import issue_review_invites
from app.impressions import log_events
from app.services.pagination import DEFAULT_LIMIT, MAX_LIMIT, Page, paginate


RATE_LIMIT_PER_DAY = 20
MESSAGE_MIN_LENGTH = 20  # enquiry_limits.message_min; an `apply` may be sent with no message at all (one tap)
MAX_MILESTONES = 10

AppliedVia = Literal["form", "one_tap", "voice", "agent", "call"]  # call: [IMP-B/L1] auto-created on a pre-accept call tap

# [Backend A, real bug found by the check script] The stored action type
# (enquiries.action_type CHECK: enquire|apply|propose|contact|register) used
# to be read straight from opportunities.TYPE_ACTION_LABEL. Since the i18n
# pass those values are button-label KEYS ("submitProposal", "enquireNow"),
# so every response to a freelance or local-service opportunity violated the
# CHECK and failed; only employment ("apply") happened to match. The stored
# action has its own mapping; TYPE_ACTION_LABEL stays the display label.
ACTION_TYPE_BY_OPPORTUNITY_TYPE: dict[str, str] = {
    "employment": "apply",
    "freelance": "propose",
    "local_service": "enquire",
    "partnership": "contact",
    "training": "register",
    "community": "register",
}
assert set(ACTION_TYPE_BY_OPPORTUNITY_TYPE) == set(TYPE_ACTION_LABEL)


class Milestone(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    amount_paise: int = Field(gt=0)
    due_days: int = Field(gt=0, le=3650, description="Days after the work starts")


class ScreeningAnswer(BaseModel):
    question_id: str = Field(min_length=1, max_length=40)
    answer: str = Field(min_length=1, max_length=1000)


class EnquiryCreate(BaseModel):
    listing_id: str | None = None
    opportunity_id: str | None = None
    # [Backend A] min length is enforced by the service (20 characters) so an
    # `apply` can be one tap with no message; every other action is unchanged.
    message: str = Field(default="", max_length=1000)
    attachment_url: str | None = None
    sub_choice: str | None = None
    # [Backend A] structured proposal (freelance `propose`)
    bid_amount_paise: int | None = Field(default=None, gt=0)
    bid_type: Literal["fixed", "hourly"] | None = None
    timeline_days: int | None = Field(default=None, gt=0, le=3650)
    milestones: list[Milestone] = Field(default_factory=list, max_length=MAX_MILESTONES)
    # answers to the opportunity's screening questions (apply or propose)
    screening_answers: list[ScreeningAnswer] = Field(default_factory=list, max_length=10)
    # how the application was made; derived when omitted (agent token -> agent,
    # empty `apply` message -> one_tap, else form)
    applied_via: AppliedVia | None = None


class ProfileSnapshot(BaseModel):
    """The sender's profile at the moment of applying, so a later profile
    edit never rewrites what the poster saw. Skills are slugs; labels are
    added at read time in the reader's language."""

    name: str | None = None
    headline: str | None = None
    experience_years: int | None = None
    capabilities: list[str] = []
    locality: str | None = None
    languages: list[str] = []
    availability: str | None = None  # now | this_week | later
    listing_id: str | None = None
    listing_kind: str | None = None  # business | professional


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000)
    attachment_url: str | None = None


class EnquiryMessageOut(BaseModel):
    id: str
    sender_id: str
    body: str
    # [critique N5] the language `body` is in. A generated message (one-tap
    # application) is rendered in the READER's language (`templated` true);
    # a person's own text is shown as written, in the language they wrote.
    message_language: str | None = None
    templated: bool = False
    system_note: bool
    created_at: str
    # [Critique agent finding, fixed here] attachment_url was stored on
    # every message insert since the very first slice but never returned —
    # UX12's own wireframe names "attachments as file chips" in the thread,
    # which had no data to render.
    attachment_url: str | None = None


class ContactOut(BaseModel):
    channel: str
    value: str


class EnquiryOut(BaseModel):
    id: str
    sender_id: str
    provider_id: str
    is_sender: bool
    listing_id: str | None
    opportunity_id: str | None
    action_type: str
    state: str
    state_reason: str | None
    delivered: bool
    safety_notice_seen: bool
    last_activity_at: str
    created_at: str
    messages: list[EnquiryMessageOut] = []
    disclosed_contacts: list[ContactOut] = []
    # [Real bug found live — coordinator's two-user test] the mine list
    # rendered as literally "enquire · open" with no target, no counterpart,
    # no readable state — every other list in the app (Discover, Businesses,
    # Activity) shows real names. These two are populated only by the list
    # endpoint (a single extra join per row, cheap at list-page scale) so
    # every other caller of `_row_to_enquiry` is unaffected.
    target_name: str | None = None
    currency: str | None = Field(default=None, description="The currency of every amount in this conversation (single reads)")
    counterpart_name: str | None = None
    # [Trust pack] the post's (or profile's) state now, so a thread about a
    # closed / expired / removed post still names it and can say so.
    target_state: str | None = None
    # [Backend A] structured proposal/application and the poster's pipeline
    stage: str = "new"  # new | shortlisted | hired | declined (separate from the thread `state`)
    stage_changed_at: str | None = None
    bid_amount_paise: int | None = None
    bid_type: str | None = None
    timeline_days: int | None = None
    milestones: list[Milestone] = []
    screening_answers: list[ScreeningAnswer] = []
    applied_via: str = "form"
    profile_snapshot: ProfileSnapshot | None = None
    # [Backend A, workstream B's enricher] set on the thread read only; empty
    # until the enquiry is accepted. Shapes are B's (references/imp-backend-b.md):
    # contact_actions = [{channel, label, href, available_now, next_window,
    # reason, reason_label, window}]; contact_attempts = [{id, enquiry_id,
    # caller_id, callee_id, channel, at, mine, summary}].
    contact_actions: list[dict[str, Any]] = []
    contact_attempts: list[dict[str, Any]] = []
    # [critique L11] Who may reach whom right now, set on the thread read only
    # (null elsewhere). can_contact_counterpart: the VIEWER may call/WhatsApp
    # the other side. counterpart_can_contact: the other side may contact the
    # viewer. Accepted threads: both. Shortlisted applicant: the poster may
    # call the applicant, not the reverse. A post with allow_precall on lets
    # the applicant reach the poster before acceptance.
    can_contact_counterpart: bool | None = None
    counterpart_can_contact: bool | None = None


def _json(value: Any, default: Any) -> Any:
    if value is None:
        return default
    return json.loads(value) if isinstance(value, str) else value


async def _resolve_action_type(conn: asyncpg.Connection, listing_id: str | None, opportunity_id: str | None) -> tuple[str, str | None, str | None]:
    """[SP022] Server-resolved action_type — the ONE place this mapping
    happens, never trusted from client input. Returns (action_type,
    provider_id, target_kind_error_if_any)."""
    if listing_id:
        row = await conn.fetchrow("SELECT owner_id, state, enquiry_pref FROM letsconnect_listings.listings WHERE id = $1", listing_id)
        if row is None or row["state"] not in ("active_unverified", "active_verified"):
            return "", None, "target_not_active"
        if row["enquiry_pref"] == "disabled":
            return "", None, "enquiries_disabled"
        return "enquire", row["owner_id"], None
    if opportunity_id:
        row = await conn.fetchrow("SELECT poster_id, state, type, deadline FROM letsconnect_opportunities.opportunities WHERE id = $1", opportunity_id)
        if row is None or row["state"] != "active":
            return "", None, "target_not_active"
        if row["deadline"] is not None and row["deadline"] < datetime.now(timezone.utc):
            return "", None, "expired"  # [critique N3] past its last date: Expired
        return ACTION_TYPE_BY_OPPORTUNITY_TYPE.get(row["type"], "contact"), row["poster_id"], None
    return "", None, "no_target"


def _row_to_enquiry(row: asyncpg.Record, caller_id: str) -> EnquiryOut:
    snapshot = _json(row["profile_snapshot"], None)
    return EnquiryOut(
        id=str(row["id"]), sender_id=row["sender_id"], provider_id=row["provider_id"],
        is_sender=row["sender_id"] == caller_id,
        listing_id=str(row["listing_id"]) if row["listing_id"] else None,
        opportunity_id=str(row["opportunity_id"]) if row["opportunity_id"] else None,
        action_type=row["action_type"], state=row["state"], state_reason=row["state_reason"],
        delivered=row["delivered"], safety_notice_seen=row["safety_notice_seen"],
        last_activity_at=row["last_activity_at"].isoformat(), created_at=row["created_at"].isoformat(),
        stage=row["stage"],
        stage_changed_at=row["stage_changed_at"].isoformat() if row["stage_changed_at"] else None,
        bid_amount_paise=row["bid_amount_paise"], bid_type=row["bid_type"], timeline_days=row["timeline_days"],
        milestones=[Milestone(**m) for m in _json(row["milestones"], [])],
        screening_answers=[ScreeningAnswer(**a) for a in _json(row["screening_answers"], [])],
        applied_via=row["applied_via"],
        profile_snapshot=ProfileSnapshot(**snapshot) if snapshot else None,
    )


async def build_profile_snapshot(conn: asyncpg.Connection, member_id: str) -> ProfileSnapshot:
    """[Backend A] The sender's own profile, read in the sender's session
    (their own member row and listings are theirs to read under RLS). The
    most recent non-archived listing is used, a professional profile first
    since that is the one describing the person rather than a shop."""
    member = await conn.fetchrow(
        "SELECT display_name, locality, capabilities FROM letsconnect_identity.members WHERE id = $1", member_id
    )
    listing = await conn.fetchrow(
        """SELECT id, kind, name, headline, experience_years, capabilities, locality, languages, availability
             FROM letsconnect_listings.listings
            WHERE owner_id = $1 AND state <> 'archived'
            ORDER BY (kind = 'professional') DESC, updated_at DESC
            LIMIT 1""",
        member_id,
    )
    caps: list[str] = []
    for c in list(listing["capabilities"] if listing else []) + list(member["capabilities"] if member else []):
        if c not in caps:
            caps.append(c)
    return ProfileSnapshot(
        name=(member["display_name"] if member else None) or (listing["name"] if listing else None),
        headline=listing["headline"] if listing else None,
        experience_years=listing["experience_years"] if listing else None,
        capabilities=caps,
        locality=(listing["locality"] if listing else None) or (member["locality"] if member else None),
        languages=list(listing["languages"]) if listing else [],
        availability=listing["availability"] if listing else None,
        listing_id=str(listing["id"]) if listing else None,
        listing_kind=listing["kind"] if listing else None,
    )


def _one_tap_params(snapshot: ProfileSnapshot) -> dict[str, Any]:
    return {"headline": snapshot.headline, "experience_years": snapshot.experience_years, "locality": snapshot.locality}


def _one_tap_message(params: ProfileSnapshot | dict[str, Any], lang: str) -> str:
    """The first thread message of a one-tap application, built from the
    profile so the poster never opens an empty thread. [critique N5] Rendered
    per reader: the stored row keeps the template key and these params."""
    if isinstance(params, ProfileSnapshot):
        params = _one_tap_params(params)
    parts = [translate("enquiries.oneTap.intro", lang)]
    if params.get("headline"):
        parts.append(str(params["headline"]).strip().rstrip(".") + ".")
    if params.get("experience_years"):
        parts.append(translate("enquiries.oneTap.experience", lang, years=params["experience_years"]))
    if params.get("locality"):
        parts.append(translate("enquiries.oneTap.locality", lang, locality=params["locality"]))
    return " ".join(parts)[:1000]


MESSAGE_TEMPLATES = {"oneTap": _one_tap_message}


def render_message(m: asyncpg.Record | dict, lang: str) -> tuple[str, str | None, bool]:
    """(body, message_language, templated) for one stored message, as the
    reader in `lang` should see it."""
    key = m["template_key"] if "template_key" in m.keys() else None
    render = MESSAGE_TEMPLATES.get(key) if key else None
    if render is not None:
        return render(_json(m["template_params"], {}) or {}, lang), lang, True
    return m["body"], (m["content_language"] if "content_language" in m.keys() else None), False


def _message_out(m: asyncpg.Record, lang: str) -> EnquiryMessageOut:
    body, message_language, templated = render_message(m, lang)
    return EnquiryMessageOut(
        id=str(m["id"]), sender_id=m["sender_id"], body=body, system_note=m["system_note"],
        created_at=m["created_at"].isoformat(), attachment_url=m["attachment_url"],
        message_language=message_language, templated=templated,
    )


def _validate_structured_response(body: EnquiryCreate, action_type: str, opp: asyncpg.Record | None, lang: str) -> tuple[str | None, list[dict]]:
    """[Backend A] Rules for the structured part of an application or
    proposal. Returns (bid_type, milestones as plain dicts)."""
    message = body.message.strip()
    if action_type != "apply" and len(message) < MESSAGE_MIN_LENGTH:
        raise ApiError(422, "enquiries.error.messageTooShort", lang, min=MESSAGE_MIN_LENGTH)
    has_bid_fields = body.bid_amount_paise is not None or body.timeline_days is not None or body.milestones or body.bid_type
    if action_type != "propose" and has_bid_fields:
        raise ApiError(422, "enquiries.error.proposalFieldsNotAllowed", lang)
    if body.screening_answers and opp is None:
        raise ApiError(422, "enquiries.error.screeningAnswersNotAllowed", lang)

    bid_type: str | None = None
    milestones: list[dict] = []
    if action_type == "propose":
        if body.bid_amount_paise is None or body.timeline_days is None:
            raise ApiError(422, "enquiries.error.bidRequired", lang)
        structured = structured_from_row(opp) if opp is not None else None
        bid_type = body.bid_type or (structured.budget_type if structured and structured.budget_type else "fixed")
        if body.milestones:
            if bid_type == "hourly":
                raise ApiError(422, "enquiries.error.milestonesHourly", lang)
            total = sum(m.amount_paise for m in body.milestones)
            if total != body.bid_amount_paise:
                raise ApiError(422, "enquiries.error.milestonesTotal", lang)
            milestones = [m.model_dump() for m in body.milestones]

    if opp is not None:
        questions = structured_from_row(opp).screening_questions or []
        asked = {q.id for q in questions}
        answered = {a.question_id for a in body.screening_answers if a.answer.strip()}
        unknown = answered - asked
        if unknown:
            raise ApiError(422, "enquiries.error.unknownScreeningQuestion", lang, extra={"question_ids": sorted(unknown)})
        if action_type == "propose" and asked - answered:
            raise ApiError(422, "enquiries.error.screeningAnswersRequired", lang, extra={"question_ids": sorted(asked - answered)})
    return bid_type, milestones


async def create_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    body: EnquiryCreate,
    idempotency_key: str | None = None,
) -> EnquiryOut:
    if not body.listing_id and not body.opportunity_id:
        raise ApiError(422, "enquiries.error.noTarget", lang)
    # [FR53/TR053] the gate every gated action calls before proceeding.
    await require_accepted(conn, ctx.member_id, "privacy", lang)
    await require_accepted(conn, ctx.member_id, "terms", lang)
    await require_profile(conn, ctx.member_id, lang)

    # [Idempotency-CC] repeated key returns the original response.
    if idempotency_key:
        cached = await conn.fetchrow(
            "SELECT response_snapshot FROM letsconnect_platform.idempotency_key WHERE member_id = $1 AND idempotency_key = $2 AND endpoint = 'POST /v1/enquiries'",
            ctx.member_id, idempotency_key,
        )
        if cached:
            return EnquiryOut(**cached["response_snapshot"])

    action_type, provider_id, err = await _resolve_action_type(conn, body.listing_id, body.opportunity_id)
    if err == "target_not_active":
        raise ApiError(400, "enquiries.error.targetNotActive", lang)
    if err == "expired":
        raise ApiError(400, "enquiries.error.opportunityExpired", lang)
    if err == "enquiries_disabled":
        raise ApiError(400, "enquiries.error.enquiriesDisabled", lang)
    if err or provider_id is None:
        raise ApiError(404, "common.error.listingNotFound", lang)
    if provider_id == ctx.member_id:
        raise ApiError(400, "enquiries.error.cannotEnquireOwn", lang)

    # [Backend A] structured application/proposal rules, checked before the
    # daily cap is spent on a request that would be refused anyway.
    opp = None
    if body.opportunity_id:
        opp = await conn.fetchrow("SELECT * FROM letsconnect_opportunities.opportunities WHERE id = $1", body.opportunity_id)
    bid_type, milestones = _validate_structured_response(body, action_type, opp, lang)
    if body.opportunity_id:
        # A declined application is final: the poster has already answered it.
        declined = await conn.fetchval(
            # [Trust pack] declined only because the post closed is not a
            # decision about them: a renewed post takes their application again.
            """SELECT EXISTS (SELECT 1 FROM letsconnect_enquiries.enquiries
                WHERE sender_id = $1 AND opportunity_id = $2 AND stage = 'declined'
                  AND coalesce(state_reason, '') <> 'post_closed')""",
            ctx.member_id, body.opportunity_id,
        )
        if declined:
            raise ApiError(409, "enquiries.error.alreadyDeclined", lang)
    message = body.message.strip()
    applied_via = body.applied_via or ("agent" if ctx.is_token else ("one_tap" if not message else "form"))
    snapshot = await build_profile_snapshot(conn, ctx.member_id) if body.opportunity_id else None
    template_key: str | None = None
    template_params: dict[str, Any] | None = None
    if not message:
        # only an `apply` gets here (validated above): build the application
        # from the profile; stored as a template so each reader gets their language
        template_key, template_params = "oneTap", _one_tap_params(snapshot or ProfileSnapshot())
        message = _one_tap_message(template_params, lang)

    # [SP022] Rate limit — 20/day.
    allowed = await conn.fetchval(
        "SELECT letsconnect_platform.check_and_increment($1, 86400, $2)", f"enquiry:{ctx.member_id}:day", RATE_LIMIT_PER_DAY
    )
    if not allowed:
        raise ApiError(429, "enquiries.error.dailyCapReached", lang, cap=RATE_LIMIT_PER_DAY)

    # [FR22 — blocked-sender handling: silently not delivered, no
    # disclosure. Real bug found via curl testing: blocks_blocker_only's
    # RLS means the SENDER's own session can't see a row where they are
    # the blocked_id — a plain query here always returned false. Fixed via
    # the narrow SECURITY DEFINER check added in migration 003.]
    blocked = await conn.fetchval("SELECT letsconnect_enquiries.is_blocked($1, $2)", provider_id, ctx.member_id)

    try:
        # [Real bug found and fixed] a plain try/except around this INSERT
        # is not enough — once Postgres raises UniqueViolationError, the
        # whole enclosing transaction is aborted, and the very next query
        # (the existing-row lookup below) failed with
        # InFailedSQLTransactionError instead of returning a clean 409.
        # Wrapping the INSERT in its own nested `conn.transaction()` uses a
        # SAVEPOINT, so only THIS statement rolls back on conflict — the
        # outer request-scoped transaction (get_conn()'s own) stays usable
        # for the lookup query that follows.
        async with conn.transaction():
            # [Real bug found via curl testing, fixed here] content_language
            # lives on letsconnect_enquiries.enquiry_messages (the actual authored
            # text), not on letsconnect_enquiries.enquiries (the thread/state
            # container) — the ER model only put the TR042 column on tables
            # holding authored content. An earlier pass wrongly inserted it
            # into the enquiries INSERT, which raised UndefinedColumnError.
            row = await conn.fetchrow(
                """INSERT INTO letsconnect_enquiries.enquiries
                     (sender_id, provider_id, listing_id, opportunity_id, action_type, sub_choice, delivered,
                      bid_amount_paise, bid_type, timeline_days, milestones, screening_answers, applied_via, profile_snapshot)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11::jsonb,$12::jsonb,$13,$14::jsonb)
                   RETURNING *""",
                ctx.member_id, provider_id, body.listing_id, body.opportunity_id, action_type, body.sub_choice, not blocked,
                body.bid_amount_paise, bid_type, body.timeline_days, json.dumps(milestones),
                json.dumps([a.model_dump() for a in body.screening_answers if a.answer.strip()]), applied_via,
                snapshot.model_dump_json() if snapshot else None,
            )
    except asyncpg.UniqueViolationError:
        existing = await conn.fetchrow(
            """SELECT id FROM letsconnect_enquiries.enquiries WHERE sender_id = $1
               AND COALESCE(listing_id::text, opportunity_id::text) = $2
               AND state NOT IN ('resolved','closed','withdrawn')""",
            ctx.member_id, body.listing_id or body.opportunity_id,
        )
        raise ApiError(409, "enquiries.error.alreadyOpen", lang, extra={"existing_enquiry_id": str(existing["id"]) if existing else None})

    await conn.execute(
        """INSERT INTO letsconnect_enquiries.enquiry_messages
             (enquiry_id, sender_id, body, attachment_url, content_language, template_key, template_params)
           VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb)""",
        row["id"], ctx.member_id, message, body.attachment_url, lang, template_key,
        json.dumps(template_params) if template_params is not None else None,
    )
    # [FR32] enquiry event on the target (sponsored if it is boosted right now)
    if body.listing_id:
        await log_events(conn, "listing", [body.listing_id], "enquiry", "enquiry")
    else:
        await log_events(conn, "opportunity", [body.opportunity_id], "enquiry", "enquiry")
    result = _row_to_enquiry(row, ctx.member_id)

    if idempotency_key:
        await conn.execute(
            """INSERT INTO letsconnect_platform.idempotency_key (idempotency_key, endpoint, member_id, request_hash, status_code, response_snapshot)
               VALUES ($1,'POST /v1/enquiries',$2,'',201,$3::jsonb)
               ON CONFLICT (member_id, idempotency_key, endpoint) DO NOTHING""",
            idempotency_key, ctx.member_id, result.model_dump_json(),
        )
    return result


async def list_my_enquiries(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    role: Literal["sent", "received", "all"] = "all",
) -> list[EnquiryOut]:
    if role == "sent":
        rows = await conn.fetch("SELECT * FROM letsconnect_enquiries.enquiries WHERE sender_id = $1 ORDER BY last_activity_at DESC", ctx.member_id)
    elif role == "received":
        rows = await conn.fetch("SELECT * FROM letsconnect_enquiries.enquiries WHERE provider_id = $1 ORDER BY last_activity_at DESC", ctx.member_id)
    else:
        rows = await conn.fetch(
            "SELECT * FROM letsconnect_enquiries.enquiries WHERE sender_id = $1 OR provider_id = $1 ORDER BY last_activity_at DESC", ctx.member_id
        )
    out = [_row_to_enquiry(r, ctx.member_id) for r in rows]
    if not out:
        return out
    counterpart_ids = {(r.provider_id if r.is_sender else r.sender_id) for r in out}
    member_names: dict[str, str] = {}
    targets = await _targets(conn, [r.id for r in out])
    if counterpart_ids:
        # [Real bug found live, fixed here] a plain SELECT against
        # letsconnect_identity.members is blocked by members_self_or_operator RLS
        # for anyone but the caller — the same gap FR18/feed.py already hit
        # and fixed via this one shared SECURITY DEFINER function; reused
        # here rather than a second, independently-coded lookup.
        for r in await conn.fetch("SELECT id, display_name FROM letsconnect_identity.public_names($1::text[])", list(counterpart_ids)):
            member_names[r["id"]] = r["display_name"]
    for item in out:
        item.target_name, item.target_state = targets.get(item.id, (None, None))
        item.counterpart_name = member_names.get(item.provider_id if item.is_sender else item.sender_id)
    return out


async def _targets(conn: asyncpg.Connection, enquiry_ids: list[str]) -> dict[str, tuple[str | None, str | None]]:
    """[Trust pack] Title and state of each thread's post or profile, read
    through migration 028's participant-only function: RLS hides a closed,
    expired or removed post from the applicant, which made the thread read
    "Untitled" once the post closed."""
    if not enquiry_ids:
        return {}
    rows = await conn.fetch("SELECT * FROM letsconnect_enquiries.enquiry_targets($1::uuid[])", enquiry_ids)
    return {str(r["enquiry_id"]): (r["target_title"], r["target_state"]) for r in rows}


async def _get_enquiry_or_404(conn: asyncpg.Connection, enquiry_id: str, member_id: str, lang: str) -> asyncpg.Record:
    row = await conn.fetchrow("SELECT * FROM letsconnect_enquiries.enquiries WHERE id = $1", enquiry_id)
    if row is None or (row["sender_id"] != member_id and row["provider_id"] != member_id):
        raise ApiError(404, "enquiries.error.notFound", lang)
    return row


async def enquiry_currency(conn: asyncpg.Connection, enq: asyncpg.Record) -> str:
    """The post's currency when the enquiry is about a post, else the provider's own."""
    code = None
    if enq["opportunity_id"]:
        code = await conn.fetchval("SELECT currency FROM letsconnect_opportunities.opportunities WHERE id = $1", enq["opportunity_id"])
    return code or await conn.fetchval("SELECT letsconnect_identity.currency_of($1)", enq["provider_id"]) or DEFAULT_CURRENCY


async def get_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
) -> EnquiryOut:
    row = await _get_enquiry_or_404(conn, enquiry_id, ctx.member_id, lang)
    messages = await conn.fetch("SELECT * FROM letsconnect_enquiries.enquiry_messages WHERE enquiry_id = $1 ORDER BY created_at", enquiry_id)
    out = _row_to_enquiry(row, ctx.member_id)
    out.messages = [_message_out(m, lang) for m in messages]
    out.target_name, out.target_state = (await _targets(conn, [out.id])).get(out.id, (None, None))
    out.currency = await enquiry_currency(conn, row)
    names = await conn.fetch("SELECT id, display_name FROM letsconnect_identity.public_names($1::text[])",
                             [row["provider_id"] if out.is_sender else row["sender_id"]])
    out.counterpart_name = names[0]["display_name"] if names else None
    # [FR24/TR024] Contact disclosure ONLY after In Progress, ONLY for
    # listing-linked enquiries, ONLY via the one shared read function
    # (contacts_for_viewer) — never a second, independently-coded check.
    if row["state"] == "in_progress" and row["listing_id"]:
        disclose = True
        rows = await conn.fetch("SELECT * FROM letsconnect_listings.contacts_for_viewer($1, $2)", row["listing_id"], disclose)
        out.disclosed_contacts = [ContactOut(channel=r["channel"], value=r["value"]) for r in rows]
        if not row["safety_notice_seen"]:
            await conn.execute("UPDATE letsconnect_enquiries.enquiries SET safety_notice_seen = true WHERE id = $1", enquiry_id)
            out.safety_notice_seen = False  # [FR24] shown once — this response is the one time it's false
    # [Backend A] workstream B's enricher: call/WhatsApp actions and the log of attempts.
    extra = await hooks.run_enquiry_enrichers(conn, ctx, lang, out.model_dump(mode="json"))
    out.contact_actions = extra.get("contact_actions") or []
    out.contact_attempts = extra.get("contact_attempts") or []
    if not out.contact_actions:
        # [critique L11] a poster may call an applicant they shortlisted (the
        # rule lives in shortlist_contact.py; the applicant's view is unchanged).
        from app.services.shortlist_contact import shortlist_contact_actions

        out.contact_actions = await shortlist_contact_actions(conn, ctx, lang, row)
    await _set_contact_flags(conn, ctx, row, out)
    return out


async def _set_contact_flags(conn: asyncpg.Connection, ctx: AuthzContext, row: asyncpg.Record, out: EnquiryOut) -> None:
    from app.services.contact import REVEALED_STATES
    from app.services.shortlist_contact import PRE_ACCEPT_STATES, SHORTLIST_REVEAL_STAGE

    viewer_is_sender = ctx.member_id == row["sender_id"]
    accepted = row["state"] in REVEALED_STATES
    shortlisted = (row["opportunity_id"] is not None and row["stage"] == SHORTLIST_REVEAL_STAGE
                   and row["state"] in PRE_ACCEPT_STATES)
    precall = False
    if row["opportunity_id"] is not None and row["state"] in PRE_ACCEPT_STATES:
        precall = bool(await conn.fetchval(
            "SELECT allow_precall FROM letsconnect_opportunities.opportunities WHERE id = $1", row["opportunity_id"]))
    poster_may_call = accepted or shortlisted
    applicant_may_call = accepted or precall
    has_action = any(a.get("href") for a in out.contact_actions)
    if viewer_is_sender:
        out.can_contact_counterpart = has_action or applicant_may_call
        out.counterpart_can_contact = poster_may_call if row["opportunity_id"] is not None else accepted
    else:
        out.can_contact_counterpart = has_action or (poster_may_call if row["opportunity_id"] is not None else accepted)
        out.counterpart_can_contact = applicant_may_call if row["opportunity_id"] is not None else accepted


async def reply_to_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
    body: MessageIn,
) -> EnquiryMessageOut:
    row = await _get_enquiry_or_404(conn, enquiry_id, ctx.member_id, lang)
    if row["state"] == "restricted":
        raise ApiError(400, "enquiries.error.restricted", lang)
    # [Trust pack — scam shield] the person who POSTED a job, project or local
    # service writing to someone who responded: the same "nobody charges the
    # people who apply" rules as the post itself. A business answering a
    # customer's price request (listing thread) is not checked — quoting a
    # price is the point there.
    if row["opportunity_id"] is not None and ctx.member_id == row["provider_id"]:
        from app.services import scam_shield
        from app.services.trust_safety import HIRING_TYPES

        opp_type = await conn.fetchval("SELECT type FROM letsconnect_opportunities.opportunities WHERE id = $1", row["opportunity_id"])
        await scam_shield.guard(
            ctx.member_id, {"message": body.body}, lang, tier="hiring" if opp_type in HIRING_TYPES else "offer",
            surface="enquiry_reply", object_kind="enquiry", object_id=str(row["id"]), opportunity_type=opp_type,
        )
    # [TR042] content_language recorded on every authored message, same as
    # the create-enquiry path — reply text is content too.
    msg = await conn.fetchrow(
        "INSERT INTO letsconnect_enquiries.enquiry_messages (enquiry_id, sender_id, body, attachment_url, content_language) VALUES ($1,$2,$3,$4,$5) RETURNING *",
        enquiry_id, ctx.member_id, body.body, body.attachment_url, lang,
    )
    new_state = row["state"]
    is_provider = ctx.member_id == row["provider_id"]
    if row["state"] == "open" and is_provider:
        new_state = "awaiting_response"
    # [FR28 "Responds in ~X" — real bug fixed in slice 7] first_reply_at is
    # the PROVIDER's first reply; a sender's follow-up used to set it too,
    # which would have made slow providers look fast.
    await conn.execute(
        """UPDATE letsconnect_enquiries.enquiries SET state = $2,
             first_reply_at = CASE WHEN $3 THEN COALESCE(first_reply_at, now()) ELSE first_reply_at END,
             last_activity_at = now(), updated_at = now() WHERE id = $1""",
        enquiry_id, new_state, is_provider,
    )
    return _message_out(msg, lang)


async def _transition(conn: asyncpg.Connection, enquiry_id: str, member_id: str, lang: str, *, from_states: set[str], to_state: str, require_provider: bool = False) -> EnquiryOut:
    row = await _get_enquiry_or_404(conn, enquiry_id, member_id, lang)
    if require_provider and member_id != row["provider_id"]:
        raise ApiError(403, "enquiries.error.providerOnly", lang)
    if row["state"] not in from_states:
        raise ApiError(400, "enquiries.error.invalidTransition", lang)
    updated = await conn.fetchrow(
        "UPDATE letsconnect_enquiries.enquiries SET state = $2, last_activity_at = now(), updated_at = now() WHERE id = $1 RETURNING *",
        enquiry_id, to_state,
    )
    # [FR27] Resolved/Closed is the qualifying moment; issue_invites() itself
    # checks the "a reply from each side" rule and invites each party once.
    if to_state in ("resolved", "closed"):
        await issue_review_invites(conn, "enquiry", enquiry_id)
    if to_state == "resolved":  # [FR32] outcome confirmed by the provider
        if updated["listing_id"]:
            await log_events(conn, "listing", [updated["listing_id"]], "outcome", "enquiry")
        elif updated["opportunity_id"]:
            await log_events(conn, "opportunity", [updated["opportunity_id"]], "outcome", "enquiry")
    return _row_to_enquiry(updated, member_id)


async def accept_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
) -> EnquiryOut:
    return await _transition(conn, enquiry_id, ctx.member_id, lang, from_states={"open", "awaiting_response"}, to_state="in_progress", require_provider=True)


async def resolve_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
) -> EnquiryOut:
    return await _transition(conn, enquiry_id, ctx.member_id, lang, from_states={"in_progress"}, to_state="resolved", require_provider=True)


async def close_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
) -> EnquiryOut:
    return await _transition(conn, enquiry_id, ctx.member_id, lang, from_states={"resolved", "in_progress"}, to_state="closed")


async def withdraw_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
) -> EnquiryOut:
    row = await _get_enquiry_or_404(conn, enquiry_id, ctx.member_id, lang)
    if ctx.member_id != row["sender_id"]:
        raise ApiError(403, "enquiries.error.senderOnly", lang)
    updated = await conn.fetchrow(
        "UPDATE letsconnect_enquiries.enquiries SET state = 'withdrawn', last_activity_at = now(), updated_at = now() WHERE id = $1 RETURNING *", enquiry_id
    )
    return _row_to_enquiry(updated, ctx.member_id)


async def restrict_enquiry(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
) -> EnquiryOut:
    row = await _get_enquiry_or_404(conn, enquiry_id, ctx.member_id, lang)
    updated = await conn.fetchrow(
        "UPDATE letsconnect_enquiries.enquiries SET state = 'restricted', last_activity_at = now(), updated_at = now() WHERE id = $1 RETURNING *", enquiry_id
    )
    return _row_to_enquiry(updated, ctx.member_id)


# ---------------------------------------------------------------------------
# [FR24] Blocking — ends the thread, prevents future enquiries both ways,
# hides the blocked party's future content from the blocker (the "future
# content" half is a search/feed-level concern for a later pass; this
# endpoint owns the block relationship + immediate thread-ending itself).
# Traces to: FR24, TR024
# ---------------------------------------------------------------------------
class BlockIn(BaseModel):
    blocked_id: str
    enquiry_id: str | None = None


class BlockedOut(BaseModel):
    blocked: bool


async def block_member(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    body: BlockIn,
) -> BlockedOut:
    await conn.execute(
        "INSERT INTO letsconnect_enquiries.blocks (blocker_id, blocked_id) VALUES ($1,$2) ON CONFLICT DO NOTHING",
        ctx.member_id, body.blocked_id,
    )
    if body.enquiry_id:
        await conn.execute(
            """UPDATE letsconnect_enquiries.enquiries SET state = 'closed', last_activity_at = now(), updated_at = now()
               WHERE id = $1 AND (sender_id = $2 OR provider_id = $2)""",
            body.enquiry_id, ctx.member_id,
        )
    return BlockedOut(blocked=True)


# ---------------------------------------------------------------------------
# [FR23] "Refer to Counsel" — explicit, consented referral only, per
# FR52(f)'s minimal-payload contract (member_id, problem_summary, consent
# flag only — no appointment/payment state exchanged).
# Traces to: FR23, FR52(f)
# ---------------------------------------------------------------------------
class ReferToCounselIn(BaseModel):
    problem_summary: str = Field(min_length=10, max_length=500)
    consent: Literal[True]


class ReferredOut(BaseModel):
    referred: bool


async def refer_enquiry_to_counsel(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    enquiry_id: str,
    body: ReferToCounselIn,
) -> ReferredOut:
    await _get_enquiry_or_404(conn, enquiry_id, ctx.member_id, lang)
    await conn.execute(
        "INSERT INTO letsconnect_integration.counsel_referrals (member_id, enquiry_id, problem_summary, consent) VALUES ($1,$2,$3,$4)",
        ctx.member_id, enquiry_id, body.problem_summary, body.consent,
    )
    return ReferredOut(referred=True)


async def list_my_enquiries_page(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    limit: int = DEFAULT_LIMIT,
    cursor: str | None = None, role: Literal["sent", "received", "all"] = "all",
) -> Page[EnquiryOut]:
    """[Refactor A] Cursor-paged `list_my_enquiries` — same rows, same order."""
    return paginate(await list_my_enquiries(conn, ctx, role=role), limit, cursor, lang)
