""""List your event" — outside events submitted by anyone, decided by Samaj reviewers (owner, 2026-12-19; migration 060).

An outside organiser (no Milavn account) submits an event. It waits as 'pending'. A reviewer
(`milavn.moderate`) approves it, sends it back with a note, or rejects it. Approval turns it into an
ordinary public plan (so it shows in Home, Discover, the map and search like any other), created in the
reviewer's name; members see "Listed by <organiser>", the ticket link and the price note, never the
organiser's phone or email. A reviewer can also feature an approved expo or festival as a "main event".
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.components.activity import interface as activity

# The kinds of event an outsider may list. Everyday plans (walks, chai) are for members to make themselves.
LISTING_FORMATS = ("expo", "festival", "cultural_night", "conference", "workshop", "talk", "tournament", "satsang", "volunteering", "meetup", "bootcamp", "masterclass")
# A listing's kind decides the category it is filed under in Milavn.
FORMAT_CATEGORY = {
    "expo": "explore", "festival": "celebrate", "cultural_night": "celebrate", "conference": "professional", "workshop": "learn",
    "talk": "learn", "tournament": "play", "satsang": "celebrate", "volunteering": "help", "meetup": "meet", "bootcamp": "learn", "masterclass": "learn",
}
FEATURABLE = LISTING_FORMATS  # any approved listing can be a highlight at the top of Home
MAX_PER_PHONE_PER_DAY = 3
DECISIONS = ("approve", "return", "reject")


class ListingInvalid(ValueError):
    def __init__(self, fields: list[str]) -> None:
        super().__init__(", ".join(fields))
        self.fields = fields


class ListingNotFound(LookupError):
    pass


class TooManyListings(Exception):
    pass


@dataclass(frozen=True, slots=True)
class ListingInput:
    title: str
    event_format: str
    time_start: datetime
    time_end: datetime | None
    daily_hours: str | None
    venue_name: str
    venue_address: str | None
    locality_city: str
    locality_zone: str | None
    locality_locality: str | None
    locality_state: str | None
    locality_lat: float | None
    locality_lng: float | None
    is_free: bool
    price_note: str | None
    ticket_url: str | None
    description: str | None
    organiser_name: str
    organiser_phone: str
    organiser_email: str | None
    cover_image_media_id: UUID | None


def _clean(v: str | None) -> str | None:
    v = (v or "").strip()
    return v or None


def normalise_phone(raw: str) -> str:
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits


def validate(i: ListingInput, now: datetime | None = None) -> list[str]:
    now = now or datetime.now(UTC)
    bad: list[str] = []
    if not 3 <= len(i.title.strip()) <= 120:
        bad.append("title")
    if i.event_format not in LISTING_FORMATS:
        bad.append("event_format")
    # An expo already running can still be listed; one that is over cannot.
    if (i.time_end or i.time_start) < now:
        bad.append("time_end" if i.time_end else "time_start")
    if i.time_end is not None and not (i.time_start < i.time_end <= i.time_start + timedelta(days=activity.max_days(i.event_format))):
        bad.append("time_end")
    if not 2 <= len(i.venue_name.strip()) <= 160:
        bad.append("venue_name")
    if not i.locality_city.strip():
        bad.append("locality_city")
    if i.ticket_url and (not i.ticket_url.lower().startswith("https://") or " " in i.ticket_url or len(i.ticket_url) > 500):
        bad.append("ticket_url")
    if not 2 <= len(i.organiser_name.strip()) <= 120:
        bad.append("organiser_name")
    if not 10 <= len(normalise_phone(i.organiser_phone)) <= 13:
        bad.append("organiser_phone")
    if i.organiser_email and ("@" not in i.organiser_email or len(i.organiser_email) > 254):
        bad.append("organiser_email")
    if i.description and len(i.description) > 2000:
        bad.append("description")
    return bad


async def submit(session: AsyncSession, i: ListingInput) -> UUID:
    """Anyone may call this: no member context. Validates, applies the per-phone daily limit, stores 'pending'."""
    bad = validate(i)
    if bad:
        raise ListingInvalid(bad)
    phone = normalise_phone(i.organiser_phone)
    since = datetime.now(UTC) - timedelta(days=1)
    count = (await session.execute(text("SELECT milavn_activity.listing_count_for_phone(:p, :s)"), {"p": phone, "s": since})).scalar_one()
    if count >= MAX_PER_PHONE_PER_DAY:
        raise TooManyListings()
    listing_id = uuid4()
    await session.execute(
        text(
            """
            INSERT INTO milavn_activity.event_listing (
              id, title, event_format, intent_category, description, time_start, time_end, daily_hours, venue_name, venue_address,
              locality_city, locality_zone, locality_locality, locality_state, locality_lat, locality_lng,
              is_free, price_note, ticket_url, cover_image_media_id, organiser_name, organiser_phone, organiser_email)
            VALUES (:id, :title, :fmt, :cat, :desc, :ts, :te, :hours, :venue, :addr, :city, :zone, :loc, :state, :lat, :lng,
                    :free, :price, :ticket, :cover, :oname, :ophone, :oemail)
            """
        ),
        {
            "id": listing_id, "title": i.title.strip(), "fmt": i.event_format, "cat": FORMAT_CATEGORY[i.event_format], "desc": _clean(i.description),
            "ts": i.time_start, "te": i.time_end, "hours": _clean(i.daily_hours), "venue": i.venue_name.strip(), "addr": _clean(i.venue_address),
            "city": i.locality_city.strip(), "zone": _clean(i.locality_zone), "loc": _clean(i.locality_locality), "state": _clean(i.locality_state),
            "lat": i.locality_lat, "lng": i.locality_lng, "free": i.is_free, "price": None if i.is_free else _clean(i.price_note),
            "ticket": _clean(i.ticket_url), "cover": i.cover_image_media_id, "oname": i.organiser_name.strip(), "ophone": phone,
            "oemail": _clean(i.organiser_email),
        },
    )
    return listing_id


_COLS = """id, status, title, event_format, intent_category, description, time_start, time_end, daily_hours, venue_name, venue_address,
           locality_city, locality_zone, locality_locality, locality_state, locality_lat, locality_lng, is_free, price_note, ticket_url,
           cover_image_media_id, organiser_name, organiser_phone, organiser_email, featured, review_note, reviewed_by, reviewed_at,
           occurrence_id, created_at"""


def _row(r) -> dict:  # noqa: ANN001
    keys = [k.strip() for k in _COLS.replace("\n", " ").split(",")]
    out = dict(zip(keys, r, strict=True))
    for k in ("id", "cover_image_media_id", "reviewed_by", "occurrence_id"):
        out[k] = str(out[k]) if out[k] else None
    return out


async def for_review(session: AsyncSession, *, status: str | None = "pending") -> list[dict]:
    """Reviewer only (RLS: milavn.moderate). Newest first; similar titles are flagged by the caller."""
    where = "WHERE status = :st" if status else ""
    rows = (await session.execute(text(f"SELECT {_COLS} FROM milavn_activity.event_listing {where} ORDER BY created_at DESC LIMIT 200"), {"st": status})).all()
    return [_row(r) for r in rows]


async def get(session: AsyncSession, listing_id: UUID) -> dict:
    r = (await session.execute(text(f"SELECT {_COLS} FROM milavn_activity.event_listing WHERE id = :id"), {"id": listing_id})).first()
    if r is None:
        raise ListingNotFound(str(listing_id))
    return _row(r)


async def similar(session: AsyncSession, listing: dict) -> list[dict]:
    """Plans already in Milavn with a similar title around the same dates, so one expo is not listed twice."""
    words = [w for w in listing["title"].lower().split() if len(w) > 3][:4]
    if not words:
        return []
    rows = (
        await session.execute(
            text(
                """
                SELECT o.id, o.title, o.time_start, o.canonical_url_slug
                  FROM milavn_activity.occurrence o
                 WHERE o.status <> 'cancelled' AND o.visibility_scope = 'public'
                   AND o.time_start BETWEEN :a AND :b
                   AND (SELECT count(*) FROM unnest(CAST(:w AS text[])) w WHERE lower(o.title) LIKE '%' || w || '%') >= 1
                 ORDER BY o.time_start LIMIT 5
                """
            ),
            {"a": listing["time_start"] - timedelta(days=3), "b": listing["time_start"] + timedelta(days=3), "w": words},
        )
    ).all()
    return [{"id": str(r[0]), "title": r[1], "time_start": r[2].isoformat(), "slug": r[3]} for r in rows]


async def decide(
    session: AsyncSession, *, listing_id: UUID, reviewer_member_id: UUID, reviewer_identity_level: int, decision: str, note: str | None, featured: bool
) -> dict:
    """Approve (creates the public plan), send back with a note, or reject. Approving twice changes only `featured`."""
    if decision not in DECISIONS:
        raise ListingInvalid(["decision"])
    listing = await get(session, listing_id)
    note = _clean(note)
    if decision in ("return", "reject") and not note:
        raise ListingInvalid(["note"])
    if featured and listing["event_format"] not in FEATURABLE:
        raise ListingInvalid(["featured"])
    occurrence_id = listing["occurrence_id"]
    if listing["status"] == "approved" and decision != "approve":
        # An approved listing is a live plan now: it is taken down by cancelling the plan from its own page.
        raise ListingInvalid(["decision"])
    if decision == "approve" and not occurrence_id:
        occ = await activity.create(
            session,
            creator_member_id=reviewer_member_id,
            creator_identity_level=reviewer_identity_level,
            title=listing["title"],
            intent_category=listing["intent_category"],
            time_start=listing["time_start"],
            time_end=listing["time_end"],
            locality_city=listing["locality_city"],
            locality_zone=listing["locality_zone"],
            locality_locality=listing["locality_locality"],
            locality_state=listing["locality_state"],
            locality_lat=listing["locality_lat"],
            locality_lng=listing["locality_lng"],
            description=listing["description"],
            visibility_scope="public",
            cover_image_media_id=UUID(listing["cover_image_media_id"]) if listing["cover_image_media_id"] else None,
            venue_address=", ".join(v for v in (listing["venue_name"], listing["venue_address"]) if v),
            event_format=listing["event_format"],
        )
        occurrence_id = str(occ.id)
    await session.execute(
        text(
            """
            UPDATE milavn_activity.event_listing
               SET status = :st, review_note = :note, reviewed_by = :by, reviewed_at = now(), updated_at = now(),
                   featured = :feat, occurrence_id = coalesce(CAST(:occ AS uuid), occurrence_id)
             WHERE id = :id
            """
        ),
        {
            "st": {"approve": "approved", "return": "returned", "reject": "rejected"}[decision], "note": note, "by": reviewer_member_id,
            "feat": featured and decision == "approve", "occ": occurrence_id, "id": listing_id,
        },
    )
    return await get(session, listing_id)


@dataclass(frozen=True, slots=True)
class PublicInfo:
    organiser_name: str
    ticket_url: str | None
    price_note: str | None
    daily_hours: str | None
    featured: bool


async def public_info(session: AsyncSession, occurrence_ids: list[UUID]) -> dict[UUID, PublicInfo]:
    """What any member may see of approved listings, keyed by plan."""
    if not occurrence_ids:
        return {}
    rows = (await session.execute(text("SELECT * FROM milavn_activity.listing_public_info(:ids)"), {"ids": occurrence_ids})).all()
    return {r[0]: PublicInfo(r[1], r[2], r[3], r[4], r[5]) for r in rows}


async def expos_between(session: AsyncSession, start: datetime, end: datetime) -> list[UUID]:
    rows = (await session.execute(text("SELECT occurrence_id FROM milavn_activity.expo_listing_occurrences(:a, :b)"), {"a": start, "b": end})).all()
    return [r[0] for r in rows]


async def featured_between(session: AsyncSession, start: datetime, end: datetime) -> list[UUID]:
    rows = (await session.execute(text("SELECT occurrence_id FROM milavn_activity.featured_listing_occurrences(:a, :b)"), {"a": start, "b": end})).all()
    return [r[0] for r in rows]
