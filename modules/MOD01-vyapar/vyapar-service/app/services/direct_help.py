# [FR74/FR75, owner 2026-12-09] "An urgent electrician for my house can't wait
# for posting and booking." Find a worker nearby and call at once.
#
# One list, two allowances:
#   * every member, free: DIRECT_HELP_FREE_PER_DAY different workers a day;
#   * a member of a business with an active Workspace plan (the hire
#     subscription): DIRECT_HELP_PLAN_PER_DAY.
# The plan buys a larger allowance only. It never changes who is listed or the
# order (FR33: a plan grants no ranking or eligibility).
#
# The worker decides. Only profiles with `direct_calls` on are listed; the
# number is the profile's verified one; call hours, days, the daily cap, the
# call/WhatsApp switches and blocks (app/services/contact.py) all apply.
# `calls_from = matching_only` is about people answering a post, so it does not
# apply here: a customer never shares an electrician's skills.
#
# The list never carries a phone number. A number leaves the server for one
# worker, in the answer to a recorded tap, so the list cannot be scraped.
# Traces to: BR25, FR02, FR15, FR24, FR33, FR74, FR75
from __future__ import annotations

from datetime import datetime
from typing import Literal
from urllib.parse import quote

import asyncpg
from pydantic import BaseModel, Field

from app.config import get_settings
from app.errors import ApiError
from app.geo import resolve_place
from app.i18n import translate
from app.identity import AuthzContext
from app.notifications import notify_interaction_party
from app.place_label import distance_label
from app.reputation import reputation_for_listings
from app.services import contact
from app.services.listings import _row_to_out
from app.services.privacy import require_accepted
from app.services.profession_rules import verdict_for_row as profession_verdict
from app.taxonomy_cache import label_for, term_for
from app.trade_match import trade_matcher

RADIUS_STEPS = (5, 10, 25)
LIST_LIMIT = 20
_ACTIVE = "('active_unverified','active_verified')"


class NearbyWorker(BaseModel):
    listing_id: str
    name: str
    business_name: str | None = None
    skills: list[str] = []
    locality: str
    distance_km: float
    distance_label: str | None = None
    experience_years: int | None = None
    rates: str | None = None
    verified: bool = False
    reputation: dict | None = None
    channels: list[Literal["call", "whatsapp"]] = Field(default_factory=list, description="What can be used right now")
    opens_label: str | None = Field(default=None, description="Localized reason a call can't be made now, with the next window")


class NearbyWorkersOut(BaseModel):
    skill: str
    skill_label: str
    place: str | None
    radius_km: int
    widened: bool = Field(description="True when nobody was found closer, so the distance was increased")
    workers: list[NearbyWorker]
    allowance: "AllowanceOut"


class AllowanceOut(BaseModel):
    used: int
    limit: int
    plan_active: bool


class DirectContactIn(BaseModel):
    channel: contact.Channel
    skill: str = Field(max_length=80)


class DirectContactOut(BaseModel):
    href: str
    phone: str
    enquiry_id: str | None = None
    allowance: AllowanceOut


class DirectCallsOut(BaseModel):
    on: bool
    can_turn_on: bool
    reason: Literal["no_profile", "phone_not_verified", "profile_not_live", "profession"] | None = None


class DirectCallsIn(BaseModel):
    on: bool


# --- the worker's switch ------------------------------------------------------
async def _own_profile(conn: asyncpg.Connection, member_id: str) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """SELECT * FROM vyapar_listings.listings WHERE owner_id = $1 AND state <> 'archived'
           ORDER BY published_at DESC NULLS LAST, created_at LIMIT 1""", member_id)


def _switch_out(row: asyncpg.Record | None) -> DirectCallsOut:
    reason = None
    if row is None:
        reason = "no_profile"
    elif not (row["primary_phone"] and row["contact_verified"]):
        reason = "phone_not_verified"
    elif row["state"] not in ("active_unverified", "active_verified") or not row["discoverable"]:
        reason = "profile_not_live"
    elif not profession_verdict(row).allow_ranking_boost:
        reason = "profession"
    return DirectCallsOut(on=bool(row and row["direct_calls"]), can_turn_on=reason is None, reason=reason)


async def get_direct_calls(conn: asyncpg.Connection, ctx: AuthzContext) -> DirectCallsOut:
    return _switch_out(await _own_profile(conn, ctx.member_id))


async def set_direct_calls(conn: asyncpg.Connection, ctx: AuthzContext, lang: str, body: DirectCallsIn) -> DirectCallsOut:
    row = await _own_profile(conn, ctx.member_id)
    current = _switch_out(row)
    if body.on and not current.can_turn_on:
        raise ApiError(409, f"contact.direct.cannot.{current.reason}", lang, error_code=current.reason)
    if row is None:
        return current
    return _switch_out(await conn.fetchrow(
        "UPDATE vyapar_listings.listings SET direct_calls = $2, updated_at = now() WHERE id = $1 AND owner_id = $3 RETURNING *",
        row["id"], body.on, ctx.member_id))


# --- the caller's allowance ---------------------------------------------------
async def _allowance(conn: asyncpg.Connection, member_id: str) -> AllowanceOut:
    s = get_settings()
    # RLS shows a member the plans they own or work under, and nothing else;
    # an operator's wider view must not count, hence the explicit check.
    plan = await conn.fetchval(
        """SELECT EXISTS (SELECT 1 FROM vyapar_commercial.entitlements e
            WHERE e.state = 'active' AND (e.owner_id = $1 OR vyapar_commercial.is_workspace_collaborator(e.listing_id)))""", member_id)
    used = await conn.fetchval(
        """SELECT count(DISTINCT a.listing_id) FROM vyapar_enquiries.contact_attempts a
            WHERE a.caller_id = $1 AND a.listing_id IS NOT NULL
              AND (a.at + make_interval(mins => $2))::date = (now() + make_interval(mins => $2))::date""",
        member_id, s.contact_timezone_offset_minutes)
    return AllowanceOut(used=int(used or 0), plan_active=bool(plan),
                        limit=s.direct_help_plan_per_day if plan else s.direct_help_free_per_day)


# --- can this worker be reached now? --------------------------------------------
async def _reach(conn: asyncpg.Connection, row: asyncpg.Record, lang: str) -> tuple[list[str], str | None]:
    """(channels usable now, why a call can't be made)."""
    member = await conn.fetchrow("SELECT * FROM vyapar_identity.contact_preferences_for($1)", row["owner_id"])
    if member is None:
        return [], None
    prefs = contact._effective(dict(member), dict(row))
    offset = get_settings().contact_timezone_offset_minutes
    calls = int(await conn.fetchval("SELECT vyapar_enquiries.contact_attempts_today($1, 'call', $2)", row["owner_id"], offset) or 0)
    open_now, reason, next_at = contact.window_state(prefs, datetime.now(contact._tz()), calls)
    channels: list[str] = []
    label = None
    if prefs.get("call_ok") is not False:
        if open_now:
            channels.append("call")
        else:
            when = contact.format_local(next_at, lang, weekday=True, year=False) if next_at else ""
            label = translate(f"contact.reason.{reason}", lang, when=when)
    if prefs.get("whatsapp_ok") is not False:
        channels.append("whatsapp")
    return channels, label


def _eligible(row: asyncpg.Record) -> bool:
    return bool(contact._e164(row["primary_phone"] or "")) and profession_verdict(row).allow_ranking_boost


# --- the list -------------------------------------------------------------------
async def nearby_workers(
    conn: asyncpg.Connection, ctx: AuthzContext, lang: str, *,
    skill: str, locality: str | None = None, lat: float | None = None, lng: float | None = None,
) -> NearbyWorkersOut:
    if term_for("capability", skill) is None:
        raise ApiError(422, "contact.direct.error.unknownSkill", lang, error_code="unknown_skill")
    if not await conn.fetchval("SELECT vyapar_platform.check_and_increment($1, 60, 30)", f"direct_help:{ctx.member_id}:minute"):
        raise ApiError(429, "contact.direct.error.tooFast", lang, error_code="rate_limited")

    # Where: the exact position if given, else the place typed, else the member's own area.
    place = (locality or "").strip() or None
    if lat is None or lng is None:
        if place:
            known = resolve_place(place)
            hit = known or await conn.fetchrow(
                f"""SELECT avg(lat) AS lat, avg(lng) AS lng FROM vyapar_listings.listings
                     WHERE lower(locality) = lower($1) AND lat IS NOT NULL AND state IN {_ACTIVE}""", place)
            lat, lng = (known.lat, known.lng) if known else (hit["lat"], hit["lng"])
        else:
            me = await conn.fetchrow("SELECT lat, lng, locality FROM vyapar_identity.members WHERE id = $1", ctx.member_id)
            if me is not None:
                lat, lng, place = me["lat"], me["lng"], me["locality"]
    if lat is None or lng is None:
        raise ApiError(422, "contact.direct.error.placeNeeded", lang, error_code="place_needed")

    rows = await conn.fetch(
        f"""SELECT * FROM (
              SELECT l.*, vyapar_platform.distance_km($1::double precision, $2::double precision, l.lat, l.lng) AS distance_km
                FROM vyapar_listings.listings l
               WHERE l.direct_calls AND l.state IN {_ACTIVE} AND l.discoverable AND NOT l.distribution_limited
                 AND l.contact_verified AND l.service_mode <> 'remote' AND l.availability IS DISTINCT FROM 'later'
                 AND l.owner_id <> $3 AND l.lat IS NOT NULL
                 AND NOT vyapar_enquiries.is_blocked(l.owner_id, $3) AND NOT vyapar_enquiries.is_blocked($3, l.owner_id)
            ) x
            WHERE x.distance_km <= LEAST($4::int, x.service_radius_km)  -- only as far as the worker says they travel
            ORDER BY x.distance_km, x.id""",
        lat, lng, ctx.member_id, RADIUS_STEPS[-1])
    matcher = trade_matcher([skill])
    rows = [r for r in rows if _eligible(r) and matcher.matches(list(r["capabilities"]) + list(r["unmapped_labels"]), r["headline"])]

    reach: dict[str, tuple[list[str], str | None]] = {}
    chosen: list[asyncpg.Record] = []
    radius = RADIUS_STEPS[-1]
    # Widen only until somebody can be called now; someone closed nearby is no help in an emergency.
    for step in RADIUS_STEPS:
        chosen = [r for r in rows if r["distance_km"] <= step][:LIST_LIMIT * 2]
        for r in chosen:
            if str(r["id"]) not in reach:
                reach[str(r["id"])] = await _reach(conn, r, lang)
        radius = step
        if any("call" in reach[str(r["id"])][0] for r in chosen):
            break
    # Reachable by phone first, then nearest. No paid or popularity signal.
    chosen = [r for r in chosen if reach[str(r["id"])] != ([], None)]
    chosen.sort(key=lambda r: ("call" not in reach[str(r["id"])][0], r["distance_km"], r["name"].lower()))
    chosen = chosen[:LIST_LIMIT]
    reps = await reputation_for_listings(conn, chosen) if chosen else {}

    workers = []
    for r in chosen:
        card = _row_to_out(r, [], ctx.member_id, lang=lang)
        channels, label = reach[str(r["id"])]
        workers.append(NearbyWorker(
            listing_id=card.id, name=card.name, business_name=card.business_name, skills=card.capability_labels, locality=card.locality,
            distance_km=round(r["distance_km"], 1), distance_label=distance_label(r["distance_km"], lang),
            experience_years=card.experience_years, rates=card.rates, verified=card.credential_verified or card.business_verified,
            reputation=reps.get(card.id), channels=channels, opens_label=label))
    return NearbyWorkersOut(
        skill=skill, skill_label=label_for(skill, lang), place=place, radius_km=radius,
        widened=radius > RADIUS_STEPS[0] and bool(workers), workers=workers, allowance=await _allowance(conn, ctx.member_id))


# --- the tap --------------------------------------------------------------------
async def contact_worker(conn: asyncpg.Connection, ctx: AuthzContext, lang: str, listing_id: str, body: DirectContactIn) -> DirectContactOut:
    from app.services import enquiries as enquiries_svc  # local: enquiries imports listings

    if term_for("capability", body.skill) is None:
        raise ApiError(422, "contact.direct.error.unknownSkill", lang, error_code="unknown_skill")
    await require_accepted(conn, ctx.member_id, "privacy", lang)
    await require_accepted(conn, ctx.member_id, "terms", lang)
    try:
        row = await conn.fetchrow(
            f"""SELECT * FROM vyapar_listings.listings
                 WHERE id = $1 AND direct_calls AND contact_verified AND discoverable AND NOT distribution_limited AND state IN {_ACTIVE}
                   AND NOT vyapar_enquiries.is_blocked(owner_id, $2) AND NOT vyapar_enquiries.is_blocked($2, owner_id)""",
            listing_id, ctx.member_id)
    except asyncpg.DataError:
        row = None
    # Switched off, blocked or gone all read the same, so a block is never revealed.
    if row is None or not _eligible(row):
        raise ApiError(404, "contact.direct.error.notTaking", lang, error_code="not_taking_calls")
    if row["owner_id"] == ctx.member_id:
        raise ApiError(400, "contact.direct.error.ownProfile", lang, error_code="own_profile")

    # One tap at a time per caller and per worker, so neither limit can be raced past.
    for key in sorted((f"direct:{ctx.member_id}", f"direct:{row['owner_id']}")):
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", key)
    channels, label = await _reach(conn, row, lang)
    if body.channel not in channels:
        if body.channel == "call" and label:
            raise ApiError(409, "contact.direct.error.closedNow", lang, error_code="closed_now", reason=label)
        raise ApiError(400, "contact.error.channelOff", lang)

    s = get_settings()
    mine = await conn.fetchval(
        """SELECT count(*) FROM vyapar_enquiries.contact_attempts a WHERE a.caller_id = $1 AND a.listing_id = $2
              AND (a.at + make_interval(mins => $3))::date = (now() + make_interval(mins => $3))::date""",
        ctx.member_id, row["id"], s.contact_timezone_offset_minutes)
    if mine >= s.precall_caller_taps_per_day:
        raise ApiError(429, "contact.direct.error.sameWorker", lang, error_code="caller_limit_reached", limit=s.precall_caller_taps_per_day)
    allowance = await _allowance(conn, ctx.member_id)
    if not mine and allowance.used >= allowance.limit:
        raise ApiError(429, "contact.direct.error.planLimit" if allowance.plan_active else "contact.direct.error.freeLimit", lang,
                       error_code="allowance_used", limit=allowance.limit, plan=s.direct_help_plan_per_day)

    # The worker keeps a record of who called and why, and both can review later.
    # A refused record (daily request cap, no profile) must not stop an urgent call.
    trade = label_for(body.skill, lang)
    enquiry_id = await conn.fetchval(
        """SELECT id FROM vyapar_enquiries.enquiries WHERE sender_id = $1 AND listing_id = $2
              AND state NOT IN ('resolved','closed','withdrawn') LIMIT 1""", ctx.member_id, row["id"])
    created = False
    if enquiry_id is None:
        try:
            async with conn.transaction():
                enquiry = await enquiries_svc.create_enquiry(conn, ctx, lang, body=enquiries_svc.EnquiryCreate(
                    listing_id=str(row["id"]), applied_via="call",
                    message=translate("contact.direct.requestNote", lang, trade=trade, channel=translate(f"contact.channel.{body.channel}", lang))))
            enquiry_id, created = enquiry.id, True
        except ApiError:
            pass
    await conn.execute(
        "INSERT INTO vyapar_enquiries.contact_attempts (enquiry_id, listing_id, caller_id, callee_id, channel) VALUES ($1, $2, $3, $4, $5)",
        enquiry_id, row["id"], ctx.member_id, row["owner_id"], body.channel)
    me = await conn.fetchval("SELECT display_name FROM vyapar_identity.members WHERE id = $1", ctx.member_id) or ""
    if created:
        await notify_interaction_party(
            conn, interaction_kind="enquiry", interaction_id=enquiry_id, recipient=row["owner_id"], template="directContact",
            link=f"/enquiries/{enquiry_id}", idempotency_key=f"direct:{enquiry_id}", params={"name": me.split(" ")[0]})

    phone = contact._e164(row["primary_phone"])
    href = f"tel:{phone}"
    if body.channel == "whatsapp":
        text = translate("contact.direct.whatsapp", lang, name=row["name"], trade=trade, me=me)
        href = f"https://wa.me/{phone.lstrip('+')}?text={quote(text)}"
    return DirectContactOut(href=href, phone=phone, enquiry_id=str(enquiry_id) if enquiry_id else None,
                            allowance=await _allowance(conn, ctx.member_id))


NearbyWorkersOut.model_rebuild()
