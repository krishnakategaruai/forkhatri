""""List your event" (owner, 2026-12-19; migration 060).

POST /public/listings          — anyone, no sign-in: an outside organiser submits an event (multipart, optional poster)
GET  /milavn/admin/listings           — Samaj reviewers: listings waiting (or by status), each with similar plans already in Milavn
POST /milavn/admin/listings/{id}/decision — reviewers: approve (becomes a public plan), send back with a note, or reject; feature an expo
GET  /discovery/main-events    — members: reviewer-picked highlights on over the next week (top of Home)
GET  /discovery/expos          — members: approved expos over the next month
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from pydantic import BaseModel

from app.api.deps import CurrentMember, DbSession, Locale, Moderator
from app.api.schemas import CardOut
from app.components.activity import listing
from app.components.discovery import interface as discovery
from app.i18n import translate
from app.rate_limiting import RateLimitExceeded, RateLimitScope, enforce

public_router = APIRouter(prefix="/public/listings", tags=["listings"])
router = APIRouter(prefix="/milavn/admin/listings", tags=["listings"])
discovery_router = APIRouter(prefix="/discovery", tags=["listings"])


def _when(v: str | None) -> datetime | None:
    if not v:
        return None
    d = datetime.fromisoformat(v)
    return d if d.tzinfo else d.replace(tzinfo=UTC)


@public_router.post("", status_code=status.HTTP_201_CREATED)
async def submit(
    request: Request,
    session: DbSession,
    lang: Locale,
    title: Annotated[str, Form()],
    event_format: Annotated[str, Form()],
    time_start: Annotated[str, Form()],
    venue_name: Annotated[str, Form()],
    locality_city: Annotated[str, Form()],
    organiser_name: Annotated[str, Form()],
    organiser_phone: Annotated[str, Form()],
    time_end: Annotated[str | None, Form()] = None,
    daily_hours: Annotated[str | None, Form()] = None,
    venue_address: Annotated[str | None, Form()] = None,
    locality_zone: Annotated[str | None, Form()] = None,
    locality_locality: Annotated[str | None, Form()] = None,
    locality_state: Annotated[str | None, Form()] = None,
    locality_lat: Annotated[float | None, Form()] = None,
    locality_lng: Annotated[float | None, Form()] = None,
    is_free: Annotated[bool, Form()] = True,
    price_note: Annotated[str | None, Form()] = None,
    ticket_url: Annotated[str | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
    organiser_email: Annotated[str | None, Form()] = None,
    poster: Annotated[UploadFile | None, File()] = None,
) -> dict:
    """[060] No account needed. Limited per device address (10 a day) and per phone (3 a day); reviewed before anyone sees it."""
    from app import media_files

    client = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    try:
        await enforce(session, scope=RateLimitScope.LISTING_SUBMIT, subject=client, limit_max=10, window_seconds=86400)
    except RateLimitExceeded as exc:
        raise HTTPException(status_code=429, detail=translate("listing.tooMany", lang)) from exc
    try:
        start = _when(time_start)
        end = _when(time_end)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=translate("listing.invalid", lang, fields="time_start")) from exc
    cover_id = None
    if poster is not None and poster.filename:
        try:
            media_files.sniff_image(poster)
            media_files.check_size(poster, media_files.MAX_COVER_BYTES)
            cover_id = uuid4()
            media_files.store(poster, "covers", "", ".jpg", media_files.MAX_COVER_BYTES, name=f"{cover_id}.jpg")
        except media_files.NotAnImage as exc:
            raise HTTPException(status_code=415, detail=translate("moments.unsupported", lang)) from exc
        except media_files.TooLarge as exc:
            raise HTTPException(status_code=413, detail=translate("media.tooLarge", lang, mb=exc.limit_mb)) from exc
    data = listing.ListingInput(
        title=title, event_format=event_format, time_start=start, time_end=end, daily_hours=daily_hours, venue_name=venue_name,
        venue_address=venue_address, locality_city=locality_city, locality_zone=locality_zone, locality_locality=locality_locality,
        locality_state=locality_state, locality_lat=locality_lat, locality_lng=locality_lng, is_free=is_free, price_note=price_note,
        ticket_url=ticket_url, description=description, organiser_name=organiser_name, organiser_phone=organiser_phone,
        organiser_email=organiser_email, cover_image_media_id=cover_id,
    )
    try:
        listing_id = await listing.submit(session, data)
    except listing.ListingInvalid as exc:
        if cover_id:
            media_files.remove(f"covers/{cover_id}.jpg")
        raise HTTPException(status_code=422, detail={"message": translate("listing.invalid", lang, fields=", ".join(exc.fields)), "fields": exc.fields}) from exc
    except listing.TooManyListings as exc:
        raise HTTPException(status_code=429, detail=translate("listing.tooMany", lang)) from exc
    return {"id": str(listing_id), "status": "pending"}


@public_router.get("/places")
async def search_places(request: Request, session: DbSession, lang: Locale, q: str = "") -> list[dict]:
    """The place search for the public form (the member one needs sign-in). Limited per device address."""
    from app.components.places import interface as places

    client = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    try:
        await enforce(session, scope=RateLimitScope.LISTING_SUBMIT, subject=f"places:{client}", limit_max=300, window_seconds=3600)
    except RateLimitExceeded as exc:
        raise HTTPException(status_code=429, detail=translate("listing.tooMany", lang)) from exc
    try:
        return await places.search(q, lang)
    except (places.PlacesNotConfigured, places.PlacesUnavailable) as exc:
        raise HTTPException(status_code=503, detail={"code": "places_unavailable", "message": translate("place.unavailable", lang)}) from exc


@router.get("")
async def queue(session: DbSession, moderator: Moderator, status_filter: str | None = "pending") -> list[dict]:
    items = await listing.for_review(session, status=status_filter or None)
    for item in items:
        item["similar"] = await listing.similar(session, item) if item["status"] == "pending" else []
        item["cover_image_url"] = f"/media/covers/{item['cover_image_media_id']}.jpg" if item["cover_image_media_id"] else None
    return items


class Decision(BaseModel):
    decision: str
    note: str | None = None
    featured: bool = False


@router.post("/{listing_id}/decision")
async def decide(listing_id: UUID, body: Decision, session: DbSession, moderator: Moderator, lang: Locale) -> dict:
    try:
        return await listing.decide(
            session, listing_id=listing_id, reviewer_member_id=moderator.member_id, reviewer_identity_level=moderator.identity_level,
            decision=body.decision, note=body.note, featured=body.featured,
        )
    except listing.ListingNotFound as exc:
        raise HTTPException(status_code=404, detail=translate("common.notFound", lang)) from exc
    except listing.ListingInvalid as exc:
        raise HTTPException(status_code=422, detail={"message": translate("listing.invalid", lang, fields=", ".join(exc.fields)), "fields": exc.fields}) from exc


async def _cards_for(session, member, ids: list[UUID]) -> list[CardOut]:  # noqa: ANN001
    from app.components.activity import interface as activity

    if not ids:
        return []
    occs = []
    for i in ids:
        try:
            o = await activity.get(session, occurrence_id=i)
        except activity.OccurrenceNotFound:
            continue
        if o.status != "cancelled":
            occs.append(o)
    viewer = await discovery.viewer_profile(session, member.member_id)
    cards = await discovery.build_cards(session, occs, viewer, rank=False)
    order = {i: n for n, i in enumerate(ids)}
    return [CardOut.from_card(c) for c in sorted(cards, key=lambda c: order.get(c.id, 0))]


@discovery_router.get("/main-events", response_model=list[CardOut])
async def main_events(session: DbSession, member: CurrentMember) -> list[CardOut]:
    """Highlights the Samaj reviewers picked, on at some point from now to a week ahead, soonest first (top of Home)."""
    now = datetime.now(UTC)
    return await _cards_for(session, member, await listing.featured_between(session, now, now + timedelta(days=7)))


@discovery_router.get("/expos", response_model=list[CardOut])
async def expos(session: DbSession, member: CurrentMember) -> list[CardOut]:
    """Approved expos on from now to a month ahead, highlighted ones first (Home's "Expos to explore")."""
    now = datetime.now(UTC)
    return await _cards_for(session, member, await listing.expos_between(session, now, now + timedelta(days=30)))
