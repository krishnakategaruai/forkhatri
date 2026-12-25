"""Classes near the member, and starting one (see components/activity/classes.py).

GET  /classes                        near me, in nearby cities, and online; batches of one class shown as one
GET  /classes/{occurrence_id}/batches the other times the same class is offered
POST /classes                         start a class: set days over some weeks, up to four batches
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.deps import AppSettings, CurrentMember, DbSession, IdempotencyKeyHeader, Locale
from app.api.schemas import CardOut
from app import media_files
from app.components.activity import classes, events, intro
from app.components.authorization import interface as authz
from app.components.activity import interface as activity
from app.components.discovery import interface as discovery
from app.i18n import translate
from app.idempotency import idempotent
from app.rate_limiting import RateLimitScope, enforce

router = APIRouter(prefix="/classes", tags=["classes"])
intro_router = APIRouter(prefix="/occurrences/{occurrence_id}/intro", tags=["classes"])


def _running_or_ahead(o, now: datetime) -> bool:  # noqa: ANN001
    return (o.time_end or o.time_start + timedelta(hours=3)) > now


async def _upcoming(session, **filters) -> list:  # noqa: ANN001
    """Classes not yet over: a course that began weeks ago is still on."""
    now = datetime.now(UTC)
    occs = await activity.list_visible(
        session, city=None, start=now - timedelta(days=93), end=now + timedelta(days=120), limit=2000, **filters
    )
    return [o for o in occs if o.event_format in classes.CLASS_FORMATS and _running_or_ahead(o, now)]


def _group(cards: list) -> list[dict]:
    """One entry per class; its batches ride along, earliest time of day first."""
    groups: dict[tuple, list] = {}
    for c in sorted(cards, key=lambda c: c.time_start):
        groups.setdefault(classes.batch_key(c.host_member_id, c.title, c.location_label), []).append(c)
    out = []
    for same in groups.values():
        clock = lambda c: c.time_start.astimezone(classes.IST).strftime("%H:%M")  # noqa: E731
        first = same[0]
        out.append({
            **CardOut.from_card(first).model_dump(mode="json"),
            "intro": next((c.intro for c in same if c.intro), None),
            "batches": [{"slug": c.slug, "time_start": c.time_start.isoformat(), "from": clock(c), "spots_left": c.spots_left} for c in sorted(same, key=clock)],
        })
    return out


@router.get("")
async def near_me(session: DbSession, member: CurrentMember, lang: Locale) -> dict:
    viewer = await discovery.viewer_profile(session, member.member_id)
    if viewer is None:
        raise HTTPException(status_code=409, detail={"code": "profile_required", "message": translate("profile.notFound", lang)})
    occs = await _upcoming(session)
    home = (viewer.city or "").lower()
    near = [o for o in occs if (o.locality_city or "").lower() == home]
    nearby, online = discovery.pick_wider(occs, viewer, exclude_ids={o.id for o in near}, limit=40)
    build = lambda xs: discovery.build_cards(session, xs, viewer, rank=False, lang=lang, exclude_hidden=True)  # noqa: E731
    return {
        "place": viewer.locality or viewer.city,
        "near": _group(await build(near)),
        "nearby": _group(await build([o for o, _ in nearby])),
        "online": _group(await build(online)),
    }


@router.get("/{occurrence_id}/batches")
async def batches(occurrence_id: UUID, session: DbSession, member: CurrentMember, lang: Locale) -> list[dict]:
    try:
        this = await activity.get(session, occurrence_id=occurrence_id)
    except activity.OccurrenceNotFound as exc:
        raise HTTPException(status_code=404, detail=translate("common.notFound", lang)) from exc
    if this.event_format not in classes.CLASS_FORMATS:
        return []
    viewer = await discovery.viewer_profile(session, member.member_id)
    occs = await _upcoming(session, creator_member_id=this.creator_member_id)
    key = classes.batch_key(this.creator_member_id, this.title, this.locality_locality or this.locality_city)
    same = [o for o in occs if classes.batch_key(o.creator_member_id, o.title, o.locality_locality or o.locality_city) == key]
    if len(same) < 2:
        return []
    cards = await discovery.build_cards(session, same, viewer, rank=False, lang=lang)
    return [CardOut.from_card(c).model_dump(mode="json") for c in sorted(cards, key=lambda c: c.time_start.astimezone(classes.IST).time())]


class Batch(BaseModel):
    start: time
    end: time


class NewClass(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    intent_category: str
    first_date: date
    weekdays: list[int] = Field(default_factory=list, max_length=7)  # 0 = Monday; empty = only the first date
    weeks: int = Field(default=1, ge=1, le=classes.MAX_WEEKS)
    batches: list[Batch] = Field(min_length=1, max_length=classes.MAX_BATCHES)
    locality_city: str
    locality_zone: str | None = None
    locality_locality: str | None = None
    locality_state: str | None = None
    locality_lat: float | None = None
    locality_lng: float | None = None
    attendance_mode: str = "in_person"
    venue_address: str | None = Field(default=None, max_length=400)
    join_link: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=2000)
    capacity: int | None = None
    price_paise: int | None = None
    cover_image_media_id: UUID | None = None


@router.post("", status_code=201)
async def start_a_class(
    body: NewClass, session: DbSession, member: CurrentMember, lang: Locale, settings: AppSettings, idem: IdempotencyKeyHeader
) -> JSONResponse:
    await enforce(
        session, scope=RateLimitScope.OCCURRENCE_CREATE, subject=str(member.member_id),
        limit_max=settings.rate_limit_create_max, window_seconds=settings.rate_limit_create_window_seconds,
    )
    if any(not 0 <= d <= 6 for d in body.weekdays):
        raise HTTPException(status_code=422, detail={"fields": ["weekdays"]})
    if any(b.end <= b.start for b in body.batches) or len({b.start for b in body.batches}) != len(body.batches):
        raise HTTPException(status_code=422, detail={"fields": ["batches"]})
    days = classes.class_dates(body.first_date, body.weekdays, body.weeks) if body.weekdays else [body.first_date]
    if not days or len(days) > classes.MAX_CLASS_DAYS:
        raise HTTPException(status_code=422, detail={"fields": ["weekdays"]})
    if any(classes.at(days[0], b.start) <= datetime.now(UTC) for b in body.batches):
        raise HTTPException(status_code=422, detail={"fields": ["first_date"]})
    course = len(days) > 1
    async with idempotent(
        session, actor_member_id=member.member_id, idempotency_key=idem, endpoint="POST /classes", request_payload=body.model_dump(mode="json")
    ) as outcome:
        if not outcome.replayed:
            mine = {
                (classes.batch_key(o.creator_member_id, o.title, o.locality_locality or o.locality_city), o.time_start.astimezone(classes.IST).time())
                for o in await _upcoming(session, creator_member_id=member.member_id)
            }
            key = classes.batch_key(member.member_id, body.title, body.locality_locality or body.locality_city)
            if any((key, b.start) in mine for b in body.batches):
                raise HTTPException(status_code=409, detail=translate("classes.already", lang))
            made = []
            place = body.model_dump(include={
                "locality_city", "locality_zone", "locality_locality", "locality_state", "locality_lat", "locality_lng",
                "attendance_mode", "venue_address", "join_link", "description", "capacity", "price_paise", "cover_image_media_id",
            })
            # One transaction: a refusal on any batch leaves nothing behind.
            for b in sorted(body.batches, key=lambda b: b.start):
                try:
                    occ = await activity.create(
                        session, creator_member_id=member.member_id, creator_identity_level=member.identity_level,
                        title=body.title, intent_category=body.intent_category,
                        time_start=classes.at(days[0], b.start), time_end=classes.at(days[-1], b.end),
                        event_format=classes.COURSE_FORMAT if course else "workshop", **place,
                    )
                except activity.InvalidInput as exc:
                    raise HTTPException(status_code=422, detail={"fields": exc.fields}) from exc
                if course:
                    for n, day in enumerate(days, 1):
                        await events.add_session(
                            session, occurrence_id=occ.id, starts_at=classes.at(day, b.start), ends_at=classes.at(day, b.end),
                            title=f"Class {n}", details=None, speaker_ids=[],
                        )
                made.append({"id": str(occ.id), "slug": occ.canonical_url_slug})
            outcome.set_result(201, {"batches": made, "classes": len(days)})
    return JSONResponse(outcome.response, status_code=outcome.status_code)


# --- photos, voice note and short video --------------------------------------------------------------------------------
async def _visible(session, occurrence_id: UUID, lang: str):  # noqa: ANN001, ANN202
    try:
        return await activity.get(session, occurrence_id=occurrence_id)
    except activity.OccurrenceNotFound as exc:
        raise HTTPException(status_code=404, detail=translate("common.notFound", lang)) from exc


async def _can_edit(session, occurrence_id: UUID, member_id: UUID) -> bool:  # noqa: ANN001
    role = await authz.occurrence_role(session, occurrence_id=occurrence_id, member_id=member_id)
    return role in (authz.OccurrenceRole.ORGANIZER, authz.OccurrenceRole.CO_ORGANIZER)


@intro_router.get("")
async def show_intro(occurrence_id: UUID, session: DbSession, member: CurrentMember, lang: Locale) -> dict:
    this = await _visible(session, occurrence_id, lang)
    found, source = intro.listing(occurrence_id), occurrence_id
    if intro.is_empty(found) and this.event_format in classes.CLASS_FORMATS:
        # Batches of one class share its introduction.
        key = classes.batch_key(this.creator_member_id, this.title, this.locality_locality or this.locality_city)
        for o in await _upcoming(session, creator_member_id=this.creator_member_id):
            if o.id != occurrence_id and classes.batch_key(o.creator_member_id, o.title, o.locality_locality or o.locality_city) == key:
                other = intro.listing(o.id)
                if not intro.is_empty(other):
                    found, source = other, o.id
                    break
    return {**found, "source": str(source), "can_edit": await _can_edit(session, occurrence_id, member.member_id)}


@intro_router.post("", status_code=201)
async def add_intro(
    occurrence_id: UUID, session: DbSession, member: CurrentMember, lang: Locale, kind: str = Form(), upload: UploadFile = File()  # noqa: B008
) -> dict:
    await _visible(session, occurrence_id, lang)
    if not await _can_edit(session, occurrence_id, member.member_id):
        raise HTTPException(status_code=403, detail=translate("occurrence.notOrganizer", lang))
    try:
        name = intro.add(occurrence_id, kind, upload)
    except intro.NotAccepted as exc:
        raise HTTPException(status_code=415, detail=translate("classes.intro.type", lang)) from exc
    except intro.TooMany as exc:
        raise HTTPException(status_code=409, detail=translate("classes.intro.photos", lang)) from exc
    except media_files.TooLarge as exc:
        raise HTTPException(status_code=413, detail=translate("media.tooLarge", lang, mb=exc.limit_mb)) from exc
    return {"name": name}


@intro_router.delete("/{name}", status_code=204)
async def remove_intro(occurrence_id: UUID, name: str, session: DbSession, member: CurrentMember, lang: Locale) -> None:
    await _visible(session, occurrence_id, lang)
    if not await _can_edit(session, occurrence_id, member.member_id):
        raise HTTPException(status_code=403, detail=translate("occurrence.notOrganizer", lang))
    if not name.startswith(tuple(f"{k}-" for k in intro.KINDS)) or "/" in name or "\\" in name:
        raise HTTPException(status_code=404, detail=translate("common.notFound", lang))
    intro.remove(occurrence_id, name)
