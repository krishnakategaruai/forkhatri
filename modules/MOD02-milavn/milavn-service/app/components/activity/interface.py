"""Activity & Occurrence — public interface (`milavn_activity`).

# [FR010-FR019, FR056-FR059, TR07-TR15, TR38, TR39] The concrete, dated,
# participable Occurrence is the unit everything resolves to; an Activity is
# an optional recurring-series umbrella (TR08 non-forced wrapper). One-tap
# Interested/Going with a full status lifecycle, organizer edit/cancel/
# announce, co-organizer delegation, capacity + concurrency-safe waitlist
# promotion, QR/manual check-in, and non-punitive no-show marking.
# Approach: every write goes through the Authorization Engine's resolved
# role, publishes a domain event in the same transaction (outbox) for
# Notification Dispatch / Audit, and the participation toggle takes a
# `FOR UPDATE` lock on the occurrence row before any capacity arithmetic so
# two concurrent withdrawals cannot double-promote (TR39).
# Traces to: TR07, TR08, TR09, TR10, TR11, TR12, TR13, TR14, TR15, TR38, TR39.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.interests import InvalidInterests, normalise_topic
from app.components.authorization import interface as authz
from app.components.places.interface import approximate_centre
from app.components.trust import interface as trust
from app.db.session import set_internal_service_context
from app.events import bus

INTENT_CATEGORIES = ("play", "meet", "eat", "learn", "work", "explore", "celebrate", "help", "professional")
VISIBILITY_SCOPES = ("public", "community", "circle", "organization", "personal")
ACTIVE_STATUSES = ("interested", "going", "waitlisted", "checked_in", "attended")


class OccurrenceNotFound(Exception):
    pass


class OccurrenceCancelled(Exception):
    pass


class OccurrenceEnded(Exception):
    """The activity is over: nobody can join, withdraw or change their answer any more."""


class AlreadyAttended(Exception):
    """A member who was there (checked in / attended) cannot withdraw; the attendance record stays."""


class InvalidInput(Exception):
    def __init__(self, fields: list[str]) -> None:
        super().__init__(str(fields))
        self.fields = fields


class NoRoomForGuests(Exception):
    """[FR114] Already going, but there is not enough room for that many extra people."""


class PaymentRequired(Exception):
    """[FR102] A paid activity is joined by paying (ticketing), never by the free Going toggle."""


class DuplicateAnnouncement(Exception):
    """[FR057, thesis §84 "need over noise"] The same update was already sent to everyone going within the last hour."""


@dataclass(slots=True)
class Occurrence:
    id: UUID
    activity_id: UUID | None
    creator_member_id: UUID
    title: str
    description: str | None
    intent_category: str
    time_start: datetime
    time_end: datetime | None
    locality_city: str
    locality_zone: str | None
    locality_locality: str | None
    capacity: int | None
    cover_image_ref: str | None
    high_risk: bool
    visibility_scope: str
    circle_id: UUID | None
    organization_scope_id: UUID | None
    canonical_url_slug: str
    status: str
    cancelled_at: datetime | None
    created_at: datetime
    recurrence_rule: dict | None
    price_paise: int | None = None  # [FR102] None = free (the default and the norm)
    refund_cutoff_hours: int = 24
    audience_tags: tuple[str, ...] = ()  # [FR110]
    food_tags: tuple[str, ...] = ()  # [FR110]
    max_guests_per_member: int = 0  # [FR114] how many extra people each person may bring (0 = none)
    locality_state: str | None = None  # approximate place: the state, and the centre of the chosen area (never an address)
    locality_lat: float | None = None
    locality_lng: float | None = None
    attendance_mode: str = "in_person"  # in_person | online | hybrid
    event_format: str | None = None  # [054] workshop | webinar | tournament ... (separate from the category)
    team_size_max: int | None = None  # [054] tournaments: most people in one team, captain included; None = no teams
    topic: str | None = None  # [057] shared interest tag, or 'other:<words>'


_OCC_COLS = """
    o.id, o.activity_id, o.creator_member_id, o.title, o.description, o.intent_category::text,
    o.time_start, o.time_end, o.locality_city, o.locality_zone, o.locality_locality, o.capacity,
    o.cover_image_media_id, o.high_risk, o.visibility_scope::text, o.circle_id, o.organization_scope_id,
    o.canonical_url_slug, o.status::text, o.cancelled_at, o.created_at, a.recurrence_rule,
    o.price_paise, o.refund_cutoff_hours, o.audience_tags, o.food_tags, o.max_guests_per_member,
    o.locality_state, o.locality_lat, o.locality_lng, o.attendance_mode, o.event_format, o.team_size_max, o.topic
"""
AUDIENCE_TAGS = ("family_friendly", "elder_friendly", "beginner_friendly")
FOOD_TAGS = ("veg", "jain_options", "non_veg", "alcohol_free")


def invalid_tags(audience_tags: list[str] | None, food_tags: list[str] | None) -> list[str]:
    """[FR110] Who it's for, and food: known values only; vegetarian and non-vegetarian cannot both be claimed."""
    bad: list[str] = []
    if audience_tags is not None and any(t not in AUDIENCE_TAGS for t in audience_tags):
        bad.append("audience_tags")
    if food_tags is not None and (any(t not in FOOD_TAGS for t in food_tags) or {"veg", "non_veg"} <= set(food_tags)):
        bad.append("food_tags")
    return bad


ATTENDANCE_MODES = ("in_person", "online", "hybrid")
# [054] What kind of event it is. Separate from the category (what it is about): a "learn" event can be a workshop,
# a talk or a bootcamp. Bootcamps, conferences, expos, festivals, tournaments and trips often run over several days.
EVENT_FORMATS = (
    "workshop", "webinar", "talk", "panel", "masterclass", "book_club", "skill_share", "office_hours", "bootcamp", "conference",
    "expo", "cultural_night", "tournament", "festival", "satsang", "darshan_stream", "town_hall", "volunteering", "trip", "meetup",
)
MAX_EVENT_DAYS = 31  # a multi-day event (one booking covers every day) lasts at most this long
MAX_COURSE_DAYS = 92  # a course or camp ("bootcamp") may run a whole term


def max_days(event_format: str | None) -> int:
    return MAX_COURSE_DAYS if event_format == "bootcamp" else MAX_EVENT_DAYS
TEAM_SIZE_RANGE = (2, 50)


def invalid_format(event_format: str | None, team_size_max: int | None, time_start: datetime | None, time_end: datetime | None) -> list[str]:
    """[054] Format from the list; team size only for a tournament; an end after the start and within a month."""
    bad: list[str] = []
    if event_format is not None and event_format not in EVENT_FORMATS:
        bad.append("event_format")
    if team_size_max is not None and (event_format != "tournament" or not TEAM_SIZE_RANGE[0] <= team_size_max <= TEAM_SIZE_RANGE[1]):
        bad.append("team_size_max")
    if time_start is not None and time_end is not None and not (time_start < time_end <= time_start + timedelta(days=max_days(event_format))):
        bad.append("time_end")
    return bad
VENUE_FIELDS = ("venue_address", "venue_notes", "join_link")


def invalid_venue(mode: str, address: str | None, notes: str | None, link: str | None) -> list[str]:
    """The exact venue and the join link: sizes, https only, and a link only where people can join online."""
    bad: list[str] = []
    if mode not in ATTENDANCE_MODES:
        bad.append("attendance_mode")
    if address and len(address.strip()) > 400:
        bad.append("venue_address")
    if notes and len(notes.strip()) > 400:
        bad.append("venue_notes")
    if link and link.strip():
        if len(link.strip()) > 500 or not link.strip().lower().startswith("https://") or " " in link.strip():
            bad.append("join_link")
        elif mode == "in_person":
            bad.append("join_link")
    return bad


PRICE_MIN_PAISE = 100  # ₹1
PRICE_MAX_PAISE = 10_000_000  # ₹1,00,000
REFUND_CUTOFF_MAX_HOURS = 168
_FROM = "FROM milavn_activity.occurrence o LEFT JOIN milavn_activity.activity a ON a.id = o.activity_id"


def _row_to_occurrence(r) -> Occurrence:  # noqa: ANN001
    return Occurrence(
        id=r[0],
        activity_id=r[1],
        creator_member_id=r[2],
        title=r[3],
        description=r[4],
        intent_category=r[5],
        time_start=r[6],
        time_end=r[7],
        locality_city=r[8],
        locality_zone=r[9],
        locality_locality=r[10],
        capacity=r[11],
        cover_image_ref=_cover_ref(r[12]),
        high_risk=r[13],
        visibility_scope=r[14],
        circle_id=r[15],
        organization_scope_id=r[16],
        canonical_url_slug=r[17],
        status=r[18],
        cancelled_at=r[19],
        created_at=r[20],
        recurrence_rule=r[21],
        price_paise=r[22],
        refund_cutoff_hours=r[23],
        audience_tags=tuple(r[24] or ()),
        food_tags=tuple(r[25] or ()),
        max_guests_per_member=int(r[26] or 0),
        locality_state=r[27],
        locality_lat=r[28],
        locality_lng=r[29],
        attendance_mode=r[30],
        event_format=r[31],
        team_size_max=r[32],
        topic=r[33],
    )


def _cover_ref(media_id: UUID | None) -> str | None:
    # Cover images are stored under .local-media/covers/<media_id>.<ext>; the
    # API resolves the actual file name at read time (see get_cover_url).
    return str(media_id) if media_id else None


async def get(session: AsyncSession, *, occurrence_id: UUID) -> Occurrence:
    row = (await session.execute(text(f"SELECT {_OCC_COLS} {_FROM} WHERE o.id = :id"), {"id": str(occurrence_id)})).first()
    if row is None:
        raise OccurrenceNotFound
    return _row_to_occurrence(row)


async def get_by_slug(session: AsyncSession, *, slug: str) -> Occurrence:
    row = (await session.execute(text(f"SELECT {_OCC_COLS} {_FROM} WHERE o.canonical_url_slug = :slug"), {"slug": slug})).first()
    if row is None:
        raise OccurrenceNotFound
    return _row_to_occurrence(row)


async def list_visible(
    session: AsyncSession,
    *,
    city: str | None,
    start: datetime | None,
    end: datetime | None,
    category: str | None = None,
    scope: str | None = None,
    query: str | None = None,
    circle_id: UUID | None = None,
    organization_scope_id: UUID | None = None,
    creator_member_id: UUID | None = None,
    include_cancelled: bool = False,
    limit: int = 200,
) -> list[Occurrence]:
    clauses = ["1=1"]
    params: dict = {"limit": limit}
    if not include_cancelled:
        clauses.append("o.status = 'active'")
    if city:
        clauses.append("lower(o.locality_city) = lower(:city)")
        params["city"] = city
    if start:
        clauses.append("o.time_start >= :start")
        params["start"] = start
    if end:
        clauses.append("o.time_start < :end")
        params["end"] = end
    if category:
        clauses.append("o.intent_category = CAST(:cat AS milavn_activity.intent_category)")
        params["cat"] = category
    if scope:
        clauses.append("o.visibility_scope = CAST(:scope AS milavn_activity.visibility_scope)")
        params["scope"] = scope
    if circle_id:
        clauses.append("o.circle_id = :circle")
        params["circle"] = str(circle_id)
    if organization_scope_id:
        clauses.append("o.organization_scope_id = :org")
        params["org"] = str(organization_scope_id)
    if creator_member_id:
        clauses.append("o.creator_member_id = :creator")
        params["creator"] = str(creator_member_id)
    # Every word must appear somewhere in the title, description or place, in any order ("cooking diwali" finds "Diwali cooking").
    for i, word in enumerate((query or "").split()[:6]):
        clauses.append(f"(o.title ILIKE '%' || :q{i} || '%' OR coalesce(o.description,'') ILIKE '%' || :q{i} || '%' OR coalesce(o.locality_locality,'') ILIKE '%' || :q{i} || '%')")
        params[f"q{i}"] = word
    sql = f"SELECT {_OCC_COLS} {_FROM} WHERE {' AND '.join(clauses)} ORDER BY o.time_start ASC LIMIT :limit"
    rows = (await session.execute(text(sql), params)).all()
    return [_row_to_occurrence(r) for r in rows]


# --- Counts (definer-owned aggregate helpers, migration 002) -----------------


MAX_GUESTS = 4  # [FR114] the most a host may allow; most will allow one or two


async def follow_host(session: AsyncSession, *, member_id: UUID, host_member_id: UUID, follow: bool) -> bool:
    """[FR122] Follow a host so their public activities land in your calendar (and in the feed you
    can subscribe to from a phone calendar app). Following is private: the host is not told."""
    if member_id == host_member_id:
        return False
    if follow:
        await session.execute(
            text("INSERT INTO milavn_activity.calendar_follow (member_id, host_member_id) VALUES (:m, :h) ON CONFLICT DO NOTHING"),
            {"m": str(member_id), "h": str(host_member_id)},
        )
    else:
        await session.execute(
            text("DELETE FROM milavn_activity.calendar_follow WHERE member_id = :m AND host_member_id = :h"),
            {"m": str(member_id), "h": str(host_member_id)},
        )
    return follow


async def followed_host_ids(session: AsyncSession, *, member_id: UUID) -> list[UUID]:
    ids = (await session.execute(text("SELECT milavn_activity.followed_host_ids(:m)"), {"m": str(member_id)})).scalar_one()
    return list(ids or [])


async def is_following(session: AsyncSession, *, member_id: UUID, host_member_id: UUID) -> bool:
    return host_member_id in await followed_host_ids(session, member_id=member_id)


async def public_activities_of(session: AsyncSession, *, host_member_id: UUID) -> list[dict]:
    """[FR122] What goes into the .ics feed: this host's PUBLIC activities only, from a month back."""
    rows = (
        await session.execute(
            text("SELECT id, title, description, time_start, time_end, locality, slug FROM milavn_activity.public_activities_of(:h)"),
            {"h": str(host_member_id)},
        )
    ).all()
    return [
        {
            "id": str(r[0]),
            "title": r[1],
            "description": r[2],
            "time_start": r[3],
            "time_end": r[4],
            "locality": r[5],
            "slug": r[6],
        }
        for r in rows
    ]


async def spots_taken(session: AsyncSession, occurrence_id: UUID) -> int:
    """[FR114] What capacity is judged against: the people going plus the people they bring."""
    return int((await session.execute(text("SELECT milavn_activity.spots_taken(:o)"), {"o": str(occurrence_id)})).scalar_one())


async def my_guest_count(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID) -> int:
    """[FR114] How many people the member themselves is bringing (their own row only)."""
    row = (
        await session.execute(
            text("SELECT guest_count FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    return int(row[0]) if row else 0


async def guest_total(session: AsyncSession, occurrence_id: UUID) -> int:
    """[FR114] How many guests altogether — shown next to the going count, never per person."""
    return int((await session.execute(text("SELECT milavn_activity.guest_total(:o)"), {"o": str(occurrence_id)})).scalar_one())


async def going_count(session: AsyncSession, occurrence_id: UUID) -> int:
    return int((await session.execute(text("SELECT milavn_activity.going_count(:o)"), {"o": str(occurrence_id)})).scalar_one())


async def held_spot_count(session: AsyncSession, occurrence_id: UUID) -> int:
    """[FR102] Spots held for people paying right now; they count against capacity (migration 017)."""
    return int((await session.execute(text("SELECT milavn_activity.held_spot_count(:o)"), {"o": str(occurrence_id)})).scalar_one())


async def interested_count(session: AsyncSession, occurrence_id: UUID) -> int:
    return int((await session.execute(text("SELECT milavn_activity.interested_count(:o)"), {"o": str(occurrence_id)})).scalar_one())


async def circle_peers_going(session: AsyncSession, occurrence_id: UUID, member_id: UUID) -> int:
    return int((await session.execute(text("SELECT milavn_activity.circle_peers_going(:o, :m)"), {"o": str(occurrence_id), "m": str(member_id)})).scalar_one())


@dataclass(frozen=True)
class CardCounts:
    going: int
    taken: int
    held: int
    interested: int
    peers: int


async def card_counts(session: AsyncSession, occurrence_ids: list[UUID], viewer_id: UUID | None) -> dict[UUID, CardCounts]:
    """Every number a card shows, for a whole list in one trip to the database."""
    if not occurrence_ids:
        return {}
    rows = await session.execute(
        text(
            "SELECT o, milavn_activity.going_count(o), milavn_activity.spots_taken(o), milavn_activity.held_spot_count(o), milavn_activity.interested_count(o), "
            "CASE WHEN CAST(:m AS uuid) IS NULL THEN 0 ELSE milavn_activity.circle_peers_going(o, CAST(:m AS uuid)) END "
            "FROM unnest(CAST(:ids AS uuid[])) AS o"
        ),
        {"ids": [str(i) for i in occurrence_ids], "m": str(viewer_id) if viewer_id else None},
    )
    return {r[0]: CardCounts(*(int(n or 0) for n in r[1:])) for r in rows}


async def get_many(session: AsyncSession, *, occurrence_ids: list[UUID]) -> list[Occurrence]:
    """Those the viewer may see, soonest first."""
    if not occurrence_ids:
        return []
    rows = await session.execute(
        text(f"SELECT {_OCC_COLS} {_FROM} WHERE o.id = ANY(CAST(:ids AS uuid[])) ORDER BY o.time_start"), {"ids": [str(i) for i in occurrence_ids]}
    )
    return [_row_to_occurrence(r) for r in rows]


async def viewer_status(session: AsyncSession, occurrence_id: UUID, member_id: UUID) -> str | None:
    row = (
        await session.execute(
            text("SELECT status::text FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    return row[0] if row else None


async def viewer_statuses(session: AsyncSession, occurrence_ids: list[UUID], member_id: UUID) -> dict[UUID, str]:
    if not occurrence_ids:
        return {}
    rows = (
        await session.execute(
            text("SELECT occurrence_id, status::text FROM milavn_activity.participation WHERE member_id = :m AND occurrence_id = ANY(:ids)"),
            {"m": str(member_id), "ids": [str(i) for i in occurrence_ids]},
        )
    ).all()
    return {r[0]: r[1] for r in rows}


# --- Create / edit / cancel (FR010-FR014, FR017) -----------------------------


def _slug(occurrence_id: UUID) -> str:
    return f"occ-{occurrence_id.hex[:12]}"


async def create(
    session: AsyncSession,
    *,
    creator_member_id: UUID,
    creator_identity_level: int,
    title: str,
    intent_category: str,
    time_start: datetime,
    time_end: datetime | None,
    locality_city: str,
    locality_zone: str | None,
    locality_locality: str | None,
    description: str | None = None,
    capacity: int | None = None,
    visibility_scope: str = "public",
    circle_id: UUID | None = None,
    organization_scope_id: UUID | None = None,
    high_risk: bool = False,
    cover_image_media_id: UUID | None = None,
    recurrence_rule: dict | None = None,
    activity_id: UUID | None = None,
    price_paise: int | None = None,
    refund_cutoff_hours: int = 24,
    audience_tags: list[str] | None = None,
    food_tags: list[str] | None = None,
    max_guests_per_member: int = 0,
    locality_state: str | None = None,
    locality_lat: float | None = None,
    locality_lng: float | None = None,
    attendance_mode: str = "in_person",
    venue_address: str | None = None,
    venue_notes: str | None = None,
    join_link: str | None = None,
    event_format: str | None = None,
    team_size_max: int | None = None,
    topic: str | None = None,
) -> Occurrence:
    missing = [
        f
        for f, v in (("title", title.strip() if title else ""), ("intent_category", intent_category), ("time_start", time_start), ("locality_city", locality_city))
        if not v
    ]
    if intent_category and intent_category not in INTENT_CATEGORIES:
        missing.append("intent_category")
    if visibility_scope not in VISIBILITY_SCOPES:
        missing.append("visibility_scope")
    if visibility_scope == "circle" and circle_id is None:
        missing.append("circle_id")
    if capacity is not None and capacity < 1:
        missing.append("capacity")
    if price_paise is not None and not PRICE_MIN_PAISE <= price_paise <= PRICE_MAX_PAISE:
        missing.append("price_paise")
    if not 0 <= refund_cutoff_hours <= REFUND_CUTOFF_MAX_HOURS:
        missing.append("refund_cutoff_hours")
    missing += invalid_tags(audience_tags, food_tags)
    missing += invalid_venue(attendance_mode, venue_address, venue_notes, join_link)
    missing += invalid_format(event_format, team_size_max, time_start, time_end)
    # [FR114] Guests are for free activities: a paid spot is bought per person.
    if not 0 <= max_guests_per_member <= MAX_GUESTS or (max_guests_per_member and price_paise is not None):
        missing.append("max_guests_per_member")
    try:
        topic = normalise_topic(topic)
    except InvalidInterests:
        missing.append("topic")
    if missing:
        raise InvalidInput(sorted(set(missing)))

    # [TR08] Only create the umbrella when the creator marked it recurring.
    if recurrence_rule and activity_id is None:
        activity_id = uuid4()
        await session.execute(
            text(
                """
                INSERT INTO milavn_activity.activity (id, creator_member_id, title, intent_category, recurrence_rule)
                VALUES (:id, :creator, :title, CAST(:cat AS milavn_activity.intent_category), CAST(:rule AS jsonb))
                """
            ),
            {
                "id": str(activity_id),
                "creator": str(creator_member_id),
                "title": title.strip(),
                "cat": intent_category,
                "rule": __import__("json").dumps(recurrence_rule),
            },
        )

    occurrence_id = uuid4()
    lat, lng = approximate_centre(locality_lat, locality_lng)
    await session.execute(
        text(
            """
            INSERT INTO milavn_activity.occurrence
              (id, activity_id, creator_member_id, title, description, intent_category, time_start, time_end,
               locality_city, locality_zone, locality_locality, capacity, cover_image_media_id, high_risk,
               visibility_scope, circle_id, organization_scope_id, canonical_url_slug, price_paise, refund_cutoff_hours, audience_tags, food_tags,
               max_guests_per_member, locality_state, locality_lat, locality_lng, attendance_mode, event_format, team_size_max, topic)
            VALUES
              (:id, :activity_id, :creator, :title, NULLIF(:description, ''), CAST(:cat AS milavn_activity.intent_category),
               :time_start, :time_end, :city, :zone, :locality, :capacity, :cover, :high_risk,
               CAST(:scope AS milavn_activity.visibility_scope), :circle_id, :org_id, :slug, :price, :cutoff, :audience, :food,
               :max_guests, :state, :lat, :lng, :mode, :event_format, :team_size_max, :topic)
            """
        ),
        {
            "id": str(occurrence_id),
            "activity_id": str(activity_id) if activity_id else None,
            "creator": str(creator_member_id),
            "title": title.strip(),
            "description": (description or "").strip(),
            "cat": intent_category,
            "time_start": time_start,
            "time_end": time_end,
            "city": locality_city.strip(),
            "zone": locality_zone,
            "locality": locality_locality,
            "capacity": capacity,
            "cover": str(cover_image_media_id) if cover_image_media_id else None,
            "high_risk": high_risk,
            "scope": visibility_scope,
            "circle_id": str(circle_id) if circle_id else None,
            "org_id": str(organization_scope_id) if organization_scope_id else None,
            "slug": _slug(occurrence_id),
            "price": price_paise,
            "cutoff": refund_cutoff_hours,
            "audience": sorted(set(audience_tags or [])),
            "food": sorted(set(food_tags or [])),
            "max_guests": max_guests_per_member,
            "state": locality_state or None,
            "lat": lat,
            "lng": lng,
            "mode": attendance_mode,
            "event_format": event_format,
            "team_size_max": team_size_max,
            "topic": topic,
        },
    )
    if venue_address or venue_notes or join_link:
        await set_venue(session, occurrence_id=occurrence_id, actor_member_id=creator_member_id, venue_address=venue_address, venue_notes=venue_notes, join_link=join_link)
        if venue_address and attendance_mode != "online":
            await pin_venue(session, occurrence_id=occurrence_id, actor_member_id=creator_member_id, address=venue_address, near=(lat, lng))
    # [FR030] Every item resolves to exactly one trust level from the moment it exists.
    level = await trust.resolve_organizer_level(session, member_id=creator_member_id, identity_level=creator_identity_level)
    await trust.ensure_trust(session, subject_type="occurrence", subject_id=occurrence_id, level=level)
    await trust.ensure_trust(session, subject_type="organizer", subject_id=creator_member_id, level=level)
    await bus.publish(
        session,
        schema="milavn_activity",
        event_type="occurrence.created",
        aggregate_id=occurrence_id,
        payload={"occurrence_id": occurrence_id, "creator_member_id": creator_member_id, "circle_id": circle_id, "activity_id": activity_id},
    )
    return await get(session, occurrence_id=occurrence_id)


async def update(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, changes: dict) -> tuple[Occurrence, bool]:
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    before = await get(session, occurrence_id=occurrence_id)
    if before.status == "cancelled":
        raise OccurrenceCancelled
    allowed = {
        "title",
        "description",
        "intent_category",
        "time_start",
        "time_end",
        "locality_city",
        "locality_zone",
        "locality_locality",
        "locality_state",
        "locality_lat",
        "locality_lng",
        "attendance_mode",
        "capacity",
        "high_risk",
        "visibility_scope",
        "circle_id",
        "cover_image_media_id",
        "price_paise",
        "refund_cutoff_hours",
        "audience_tags",
        "food_tags",
        "max_guests_per_member",
        "event_format",
        "team_size_max",
        "topic",
    }
    if "topic" in changes:
        try:
            changes["topic"] = normalise_topic(changes["topic"])
        except InvalidInterests as exc:
            raise InvalidInput(["topic"]) from exc
    # [054] Format and team size are judged together with what is already there; a format other than tournament
    # has no teams, and the team size never drops below the biggest team already formed.
    if {"event_format", "team_size_max", "time_end", "time_start"} & changes.keys():
        fmt = changes.get("event_format", before.event_format)
        if "event_format" in changes and fmt != "tournament":
            changes["team_size_max"] = None
        size = changes.get("team_size_max", before.team_size_max)
        start = changes.get("time_start") or before.time_start
        end = changes["time_end"] if "time_end" in changes else before.time_end
        bad_fmt = invalid_format(fmt, size, start, end)
        if not bad_fmt and before.team_size_max is not None and size != before.team_size_max:
            biggest = (
                await session.execute(
                    text("SELECT coalesce(max(size), 0) FROM milavn_activity.teams_for(:o, :a)"), {"o": str(occurrence_id), "a": str(actor_member_id)}
                )
            ).scalar_one()
            if biggest and (size is None or size < biggest):
                bad_fmt.append("team_size_max")
        if bad_fmt:
            raise InvalidInput(bad_fmt)
    bad_tags = invalid_tags(changes.get("audience_tags"), changes.get("food_tags"))
    if bad_tags:
        raise InvalidInput(bad_tags)
    guests_allowed = changes.get("max_guests_per_member")
    if guests_allowed is not None and not 0 <= int(guests_allowed) <= MAX_GUESTS:
        raise InvalidInput(["max_guests_per_member"])
    for key in ("audience_tags", "food_tags"):
        if changes.get(key) is not None:
            changes[key] = sorted(set(changes[key]))
    mode = changes.get("attendance_mode")
    if mode is not None and mode not in ATTENDANCE_MODES:
        raise InvalidInput(["attendance_mode"])
    if "locality_lat" in changes or "locality_lng" in changes:
        changes["locality_lat"], changes["locality_lng"] = approximate_centre(changes.get("locality_lat"), changes.get("locality_lng"))
    price = changes.get("price_paise")
    if price is not None and not PRICE_MIN_PAISE <= price <= PRICE_MAX_PAISE:
        raise InvalidInput(["price_paise"])
    cutoff = changes.get("refund_cutoff_hours")
    if cutoff is not None and not 0 <= cutoff <= REFUND_CUTOFF_MAX_HOURS:
        raise InvalidInput(["refund_cutoff_hours"])
    sets: list[str] = []
    params: dict = {"id": str(occurrence_id)}
    for key, value in changes.items():
        if key in VENUE_FIELDS:
            continue
        if key not in allowed or value is None and key in ("title", "time_start", "locality_city", "refund_cutoff_hours", "audience_tags", "food_tags"):
            continue
        enum_type = {"intent_category": "milavn_activity.intent_category", "visibility_scope": "milavn_activity.visibility_scope"}.get(key)
        if key in ("circle_id", "cover_image_media_id") and value is not None:
            value = str(value)
        # CAST(), never `:p::type` — SQLAlchemy does not parse a bind followed by `::`.
        sets.append(f"{key} = CAST(:{key} AS {enum_type})" if enum_type else f"{key} = :{key}")
        params[key] = value
    if mode == "in_person":
        changes.setdefault("join_link", "")  # an in-person event has no join link
    venue_changes = {k: changes[k] for k in VENUE_FIELDS if k in changes}
    venue_moved = False
    if venue_changes:
        cur = await get_venue(session, occurrence_id=occurrence_id, member_id=actor_member_id) or {}
        merged = {k: venue_changes.get(k, cur.get(k)) for k in VENUE_FIELDS}  # (the pin is not a venue field)
        new_mode = changes.get("attendance_mode") or before.attendance_mode
        if invalid_venue(new_mode, merged["venue_address"], merged["venue_notes"], merged["join_link"]):
            raise InvalidInput(invalid_venue(new_mode, merged["venue_address"], merged["venue_notes"], merged["join_link"]))
        address_moved = (merged["venue_address"] or "").strip() != (cur.get("venue_address") or "").strip()
        venue_moved = address_moved or (merged["join_link"] or "").strip() != (cur.get("join_link") or "").strip()
        await set_venue(session, occurrence_id=occurrence_id, actor_member_id=actor_member_id, **merged)
        if merged["venue_address"] and new_mode != "online" and (address_moved or cur.get("lat") is None):
            near_lat = changes.get("locality_lat", before.locality_lat)
            near_lng = changes.get("locality_lng", before.locality_lng)
            await pin_venue(session, occurrence_id=occurrence_id, actor_member_id=actor_member_id, address=merged["venue_address"], near=(near_lat, near_lng))
    if not sets and not venue_changes:
        return before, False
    sets.append("updated_at = now()")
    if len(sets) > 1:
        await session.execute(text(f"UPDATE milavn_activity.occurrence SET {', '.join(sets)} WHERE id = :id"), params)
    after = await get(session, occurrence_id=occurrence_id)
    material = before.time_start != after.time_start or venue_moved or before.locality_locality != after.locality_locality or before.locality_city != after.locality_city
    await bus.publish(
        session,
        schema="milavn_activity",
        event_type="occurrence.updated",
        aggregate_id=occurrence_id,
        payload={"occurrence_id": occurrence_id, "actor_member_id": actor_member_id, "material": material},
    )
    return after, material


async def cancel(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, reason: str | None) -> Occurrence:
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    await session.execute(
        text("UPDATE milavn_activity.occurrence SET status = 'cancelled', cancelled_at = now(), updated_at = now() WHERE id = :id AND status = 'active'"),
        {"id": str(occurrence_id)},
    )
    # [FR034] Cancellation is a named behaviour for the organizer — a signal, not a penalty.
    await trust.record_signal(session, member_id=actor_member_id, signal="cancellation", occurrence_id=occurrence_id, weight=-0.5)
    await bus.publish(
        session,
        schema="milavn_activity",
        event_type="occurrence.cancelled",
        aggregate_id=occurrence_id,
        payload={"occurrence_id": occurrence_id, "actor_member_id": actor_member_id, "reason": reason or ""},
    )
    return await get(session, occurrence_id=occurrence_id)


async def announce(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, message: str) -> UUID:
    """[FR057] Organizer update reaches every current participant."""
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    if not message.strip():
        raise InvalidInput(["message"])
    # Need over noise: an identical message inside an hour is almost always a double tap or a retry.
    dup = await session.scalar(
        text("SELECT 1 FROM milavn_activity.occurrence_update WHERE occurrence_id = :o AND message = :msg AND created_at > now() - interval '1 hour' LIMIT 1"),
        {"o": str(occurrence_id), "msg": message.strip()},
    )
    if dup:
        raise DuplicateAnnouncement()
    update_id = uuid4()
    await session.execute(
        text("INSERT INTO milavn_activity.occurrence_update (id, occurrence_id, organizer_member_id, message) VALUES (:id, :o, :m, :msg)"),
        {"id": str(update_id), "o": str(occurrence_id), "m": str(actor_member_id), "msg": message.strip()},
    )
    await bus.publish(
        session,
        schema="milavn_activity",
        event_type="occurrence.announcement",
        aggregate_id=occurrence_id,
        payload={"occurrence_id": occurrence_id, "update_id": update_id, "actor_member_id": actor_member_id},
    )
    return update_id


async def list_announcements(session: AsyncSession, *, occurrence_id: UUID) -> list[dict]:
    rows = (
        await session.execute(
            text("SELECT id, organizer_member_id, message, created_at FROM milavn_activity.occurrence_update WHERE occurrence_id = :o ORDER BY created_at DESC"),
            {"o": str(occurrence_id)},
        )
    ).all()
    return [dict(r._mapping) for r in rows]


# --- Participation (FR015, FR016, FR058) ------------------------------------


@dataclass(frozen=True, slots=True)
class ParticipationResult:
    status: str
    waitlist_position: int | None
    going_count: int
    spots_left: int | None
    promoted_member_id: UUID | None
    guests: int = 0  # [FR114] how many people this member is bringing


async def _history(session: AsyncSession, participation_id: UUID, old: str | None, new: str, actor: UUID) -> None:
    await session.execute(
        text(
            """
            INSERT INTO milavn_activity.participation_status_history
              (participation_id, old_status, new_status, changed_by_member_id)
            VALUES (:p, CAST(:old AS milavn_activity.participation_status), CAST(:new AS milavn_activity.participation_status), :actor)
            """
        ),
        {"p": str(participation_id), "old": old, "new": new, "actor": str(actor)},
    )


async def set_participation(
    session: AsyncSession,
    *,
    occurrence_id: UUID,
    member_id: UUID,
    desired: str,
    via_ticket: bool = False,
    checking_in: bool = False,
    guests: int | None = None,
) -> ParticipationResult:
    """[FR015/FR016/FR058] One-tap toggle with a concurrency-safe capacity path.

    [FR102] On a paid activity the free Going toggle is refused (PaymentRequired); ticketing calls in with
    `via_ticket=True` to release a paid spot, and a freed paid spot is offered to the waitlist by ticketing
    (the next person must pay) instead of being assigned outright."""
    if desired not in ("interested", "going", "cancelled"):
        raise InvalidInput(["status"])
    # [TR39] Serialise the whole capacity decision per occurrence. A row lock
    # (`FOR UPDATE`) would have to pass the UPDATE policy, which a participant
    # correctly cannot — so the transaction-scoped advisory lock keyed on the
    # occurrence id gives the same one-writer-at-a-time guarantee (migration 003).
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtext(:id))"), {"id": str(occurrence_id)})
    occ_row = (
        await session.execute(
            text(
                "SELECT id, capacity, status::text, creator_member_id, price_paise, "
                "COALESCE(time_end, time_start + interval '3 hours') <= now() AS ended, max_guests_per_member "
                "FROM milavn_activity.occurrence WHERE id = :id"
            ),
            {"id": str(occurrence_id)},
        )
    ).first()
    if occ_row is None:
        raise OccurrenceNotFound
    if occ_row[2] == "cancelled" and desired != "cancelled":
        raise OccurrenceCancelled
    capacity: int | None = occ_row[1]
    paid = occ_row[4] is not None
    if paid and desired == "going" and not via_ticket:
        raise PaymentRequired

    existing = (
        await session.execute(
            text("SELECT id, status::text, waitlist_position, guest_count FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    old_status = existing[1] if existing else None
    # [FR114] Who this answer is for: the member, plus anyone they are bringing.
    allowed_guests = int(occ_row[6] or 0)
    guest_count = int(existing[3]) if existing else 0
    if guests is not None:
        if not 0 <= guests <= allowed_guests or (guests and paid):
            raise InvalidInput(["guests"])
        guest_count = guests
    if desired == "cancelled":
        guest_count = 0
    party = 1 + guest_count
    # You can't step back from something you were at, or change your answer once it is over.
    # Ticketing settles its own refunds (it checks time itself), so it is not bound by these rules.
    if not via_ticket:
        if old_status in ("checked_in", "attended") and desired != "going":
            raise AlreadyAttended
        # A walk-in scanning a still-valid check-in code is being there, not joining late.
        if occ_row[5] and desired != old_status and not checking_in:
            raise OccurrenceEnded
    promoted: UUID | None = None

    new_status = desired
    waitlist_position: int | None = None
    if desired == "going":
        if old_status in ("going", "checked_in", "attended"):
            new_status = old_status
        elif capacity is not None:
            # [FR114] The whole party has to fit, or the whole party waits together.
            going = await spots_taken(session, occurrence_id) + await held_spot_count(session, occurrence_id)
            if going + party > capacity:
                new_status = "waitlisted"
                waitlist_position = int(
                    (
                        await session.execute(
                            text("SELECT coalesce(max(waitlist_position), 0) + 1 FROM milavn_activity.participation WHERE occurrence_id = :o AND status = 'waitlisted'"),
                            {"o": str(occurrence_id)},
                        )
                    ).scalar_one()
                )

    # [FR114] Already in, and now bringing more people: that has to fit — and someone who is
    # already going is never pushed onto the waitlist because of it.
    if new_status in ("going", "checked_in", "attended") and existing is not None and capacity is not None:
        extra = guest_count - int(existing[3])
        if extra > 0 and (await spots_taken(session, occurrence_id) + await held_spot_count(session, occurrence_id)) + extra > capacity:
            raise NoRoomForGuests

    if existing is None:
        participation_id = uuid4()
        await session.execute(
            text(
                """
                INSERT INTO milavn_activity.participation (id, occurrence_id, member_id, status, waitlist_position, guest_count)
                VALUES (:id, :o, :m, CAST(:s AS milavn_activity.participation_status), :wp, :g)
                """
            ),
            {"id": str(participation_id), "o": str(occurrence_id), "m": str(member_id), "s": new_status, "wp": waitlist_position, "g": guest_count},
        )
    else:
        participation_id = existing[0]
        if old_status != new_status:
            await session.execute(
                text(
                    "UPDATE milavn_activity.participation SET status = CAST(:s AS milavn_activity.participation_status), "
                    "waitlist_position = :wp, guest_count = :g, updated_at = now() WHERE id = :id"
                ),
                {"s": new_status, "wp": waitlist_position, "g": guest_count, "id": str(participation_id)},
            )
        elif guest_count != int(existing[3]):
            # Same answer, a different party size: no status history, but the room changes.
            await session.execute(
                text("UPDATE milavn_activity.participation SET guest_count = :g, updated_at = now() WHERE id = :id"),
                {"g": guest_count, "id": str(participation_id)},
            )
    if old_status != new_status:
        await _history(session, participation_id, old_status, new_status, member_id)

    # [TR39] A freed Going slot promotes the lowest waitlist position, under the lock held above.
    if old_status == "going" and new_status in ("cancelled", "interested") and capacity is not None and not paid:
        promoted = await _promote_next(session, occurrence_id, member_id)
    elif new_status == "going" and existing is not None and guest_count < int(existing[3]) and capacity is not None and not paid:
        # [FR114] Bringing fewer people frees room, so someone who was waiting may now fit.
        promoted = await _promote_next(session, occurrence_id, member_id)

    if old_status != new_status:
        await bus.publish(
            session,
            schema="milavn_activity",
            event_type="participation.changed",
            aggregate_id=occurrence_id,
            payload={
                "occurrence_id": occurrence_id,
                "member_id": member_id,
                "old_status": old_status or "",
                "new_status": new_status,
                "promoted_member_id": promoted,
                "organizer_member_id": occ_row[3],
            },
        )
    going_now = await going_count(session, occurrence_id)
    taken = await spots_taken(session, occurrence_id)
    spots_left = (capacity - taken - await held_spot_count(session, occurrence_id)) if capacity is not None else None
    return ParticipationResult(new_status, waitlist_position, going_now, spots_left, promoted, guest_count)


PLAN_TRAVEL = ("walk", "two_wheeler", "car", "cab_auto", "metro_bus")
PLAN_COMPANY = ("alone", "friend", "family")


class NotParticipating(Exception):
    """The member is not going (or waitlisted) for this activity."""


@dataclass(frozen=True, slots=True)
class AttendancePlan:
    travel: str | None
    company: str | None
    confirmed_at: datetime | None


async def my_plan(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID) -> AttendancePlan | None:
    row = (
        await session.execute(
            text("SELECT plan_travel, plan_with, confirmed_at, status::text FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    if row is None or row[3] not in ("going", "waitlisted", "checked_in"):
        return None
    return AttendancePlan(row[0], row[1], row[2])


async def set_plan(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID, travel: str | None, company: str | None) -> AttendancePlan:
    """[FR105] One tap each: how the member is getting there and who with. Optional, private to them and the host.
    `updated_at` is deliberately left alone so answering does not postpone the "still coming?" check."""
    if travel is not None and travel not in PLAN_TRAVEL:
        raise InvalidInput(["travel"])
    if company is not None and company not in PLAN_COMPANY:
        raise InvalidInput(["company"])
    row = (
        await session.execute(
            text(
                "UPDATE milavn_activity.participation SET plan_travel = :t, plan_with = :c "
                "WHERE occurrence_id = :o AND member_id = :m AND status IN ('going', 'waitlisted') RETURNING plan_travel, plan_with, confirmed_at"
            ),
            {"t": travel, "c": company, "o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    if row is None:
        raise NotParticipating
    return AttendancePlan(*row)


async def confirm_attendance(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID) -> datetime:
    """[FR103] "Still coming": recorded once; asking again changes nothing."""
    row = (
        await session.execute(
            text(
                "UPDATE milavn_activity.participation SET confirmed_at = coalesce(confirmed_at, now()) "
                "WHERE occurrence_id = :o AND member_id = :m AND status = 'going' RETURNING confirmed_at"
            ),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    if row is None:
        raise NotParticipating
    return row[0]


async def join_waitlist(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID) -> int:
    """[FR102] A full paid activity: take a waitlist place without paying. The caller holds the per-activity lock;
    when a spot frees up, ticketing offers it (with a payment window) in waitlist order."""
    existing = (
        await session.execute(
            text("SELECT id, status::text, waitlist_position FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    if existing is not None and existing[1] == "waitlisted":
        return int(existing[2])
    position = int(
        (
            await session.execute(
                text("SELECT coalesce(max(waitlist_position), 0) + 1 FROM milavn_activity.participation WHERE occurrence_id = :o AND status = 'waitlisted'"),
                {"o": str(occurrence_id)},
            )
        ).scalar_one()
    )
    if existing is None:
        participation_id = uuid4()
        await session.execute(
            text("INSERT INTO milavn_activity.participation (id, occurrence_id, member_id, status, waitlist_position) VALUES (:id, :o, :m, 'waitlisted', :wp)"),
            {"id": str(participation_id), "o": str(occurrence_id), "m": str(member_id), "wp": position},
        )
    else:
        participation_id = existing[0]
        await session.execute(
            text("UPDATE milavn_activity.participation SET status = 'waitlisted', waitlist_position = :wp, updated_at = now() WHERE id = :id"),
            {"wp": position, "id": str(participation_id)},
        )
    await _history(session, participation_id, existing[1] if existing else None, "waitlisted", member_id)
    return position


async def _promote_next(session: AsyncSession, occurrence_id: UUID, actor_member_id: UUID) -> UUID | None:
    # The waitlisted row belongs to another member, whom RLS correctly hides
    # from the withdrawing member — promotion runs through the definer-owned
    # `promote_next_waitlisted` (migration 003), which also writes the history row.
    row = (
        await session.execute(
            text("SELECT participation_id, member_id FROM milavn_activity.promote_next_waitlisted(:o, :a)"),
            {"o": str(occurrence_id), "a": str(actor_member_id)},
        )
    ).first()
    return row[1] if row else None


# --- Organizer tools (FR056, FR059, FR018, FR019) ----------------------------


@dataclass(frozen=True, slots=True)
class Attendee:
    member_id: UUID
    status: str
    waitlist_position: int | None
    checked_in_at: datetime | None
    updated_at: datetime
    company: str | None = None  # [FR105/FR108] "alone" lets the host welcome them
    first_time: bool = False  # [FR108] never checked in to an earlier activity
    guests: int = 0  # [FR114] extra people this member is bringing


async def is_first_timer(session: AsyncSession, *, member_id: UUID, before: datetime) -> bool:
    return bool((await session.execute(text("SELECT milavn_activity.is_first_timer(:m, :b)"), {"m": str(member_id), "b": before})).scalar_one())


async def after_summary(session: AsyncSession, *, occurrence_id: UUID) -> dict:
    """[FR107] Counts for the host after the activity (never who answered what)."""
    row = (
        await session.execute(text("SELECT came, first_timers, come_again_yes, answered, thanks_count FROM milavn_activity.after_summary(:o)"), {"o": str(occurrence_id)})
    ).one()
    return {"came": row[0], "first_timers": row[1], "come_again_yes": row[2], "answered": row[3], "thanks_count": row[4]}


async def attendees(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID) -> list[Attendee]:
    """[FR056] Organizer/co-organizer only — enforced here and by RLS."""
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    rows = (
        await session.execute(
            text(
                "SELECT member_id, status::text, waitlist_position, checked_in_at, updated_at, plan_with, "
                "milavn_activity.is_first_timer(member_id, (SELECT time_start FROM milavn_activity.occurrence WHERE id = :o)), guest_count "
                "FROM milavn_activity.participation WHERE occurrence_id = :o "
                "ORDER BY CASE status WHEN 'going' THEN 0 WHEN 'checked_in' THEN 0 WHEN 'attended' THEN 0 WHEN 'waitlisted' THEN 1 WHEN 'interested' THEN 2 ELSE 3 END, waitlist_position NULLS FIRST, updated_at"
            ),
            {"o": str(occurrence_id)},
        )
    ).all()
    return [Attendee(r[0], r[1], r[2], r[3], r[4], r[5], bool(r[6]), int(r[7] or 0)) for r in rows]


async def co_organizers(session: AsyncSession, *, occurrence_id: UUID) -> list[UUID]:
    rows = (
        await session.execute(
            text("SELECT member_id FROM milavn_activity.occurrence_co_organizer WHERE occurrence_id = :o AND revoked_at IS NULL"),
            {"o": str(occurrence_id)},
        )
    ).all()
    return [r[0] for r in rows]


async def grant_co_organizer(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, member_id: UUID) -> None:
    """[FR059] Creator delegates; revocable."""
    await authz.require_creator(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    await session.execute(
        text(
            """
            INSERT INTO milavn_activity.occurrence_co_organizer (occurrence_id, member_id, granted_by_member_id)
            VALUES (:o, :m, :g)
            ON CONFLICT (occurrence_id, member_id) DO UPDATE SET revoked_at = NULL, granted_at = now(), granted_by_member_id = EXCLUDED.granted_by_member_id
            """
        ),
        {"o": str(occurrence_id), "m": str(member_id), "g": str(actor_member_id)},
    )


async def revoke_co_organizer(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, member_id: UUID) -> None:
    await authz.require_creator(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    await session.execute(
        text("UPDATE milavn_activity.occurrence_co_organizer SET revoked_at = now() WHERE occurrence_id = :o AND member_id = :m AND revoked_at IS NULL"),
        {"o": str(occurrence_id), "m": str(member_id)},
    )


async def mark_attendance(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, member_id: UUID, outcome: str) -> str:
    """[FR018 manual check-in, FR019 non-punitive no-show] Organizer marks a participant."""
    if outcome not in ("checked_in", "attended", "no_show"):
        raise InvalidInput(["outcome"])
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    # The participant's row is theirs (RLS WITH CHECK member_id = self); the
    # organizer-side write goes through the definer-owned `organizer_set_status`
    # (migration 003), which re-checks the organizer relationship itself.
    previous = (
        await session.execute(
            text("SELECT milavn_activity.organizer_set_status(:o, :m, :s, :a)"),
            {"o": str(occurrence_id), "m": str(member_id), "s": outcome, "a": str(actor_member_id)},
        )
    ).scalar_one()
    if previous is None:
        raise OccurrenceNotFound
    # [FR034/FR019] Named behaviours only; a single no-show is a small signal, never a penalty.
    if outcome in ("checked_in", "attended"):
        await trust.record_signal(session, member_id=member_id, signal="attendance_reliable", occurrence_id=occurrence_id, weight=1.0)
    else:
        await trust.record_signal(session, member_id=member_id, signal="no_show", occurrence_id=occurrence_id, weight=-0.25)
    return outcome


async def complete(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID) -> None:
    """[FR034] Organizer closes a held occurrence: event_completed signal for the organizer."""
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    occ = await get(session, occurrence_id=occurrence_id)
    await trust.record_signal(session, member_id=occ.creator_member_id, signal="event_completed", occurrence_id=occurrence_id, weight=1.0)
    level = await trust.resolve_organizer_level(session, member_id=occ.creator_member_id, identity_level=0)
    current = await trust.trust_for(session, subject_type="organizer", subject_id=occ.creator_member_id)
    if current.level == "community_submitted" and level == "community_verified":
        await trust.set_trust(session, subject_type="organizer", subject_id=occ.creator_member_id, level=level)
    await bus.publish(
        session,
        schema="milavn_activity",
        event_type="occurrence.completed",
        aggregate_id=occurrence_id,
        payload={"occurrence_id": occurrence_id, "organizer_member_id": occ.creator_member_id},
    )


async def issue_checkin_token(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID) -> tuple[str, datetime]:
    """[FR018] Scale-gated optional QR token, short-lived."""
    await authz.require_organizer(session, occurrence_id=occurrence_id, member_id=actor_member_id)
    token = secrets.token_urlsafe(16)
    expires = datetime.now(UTC) + timedelta(hours=12)
    await session.execute(
        text("INSERT INTO milavn_activity.qr_checkin_token (occurrence_id, token, expires_at) VALUES (:o, :t, :e)"),
        {"o": str(occurrence_id), "t": token, "e": expires},
    )
    return token, expires


async def redeem_checkin_token(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID, token: str) -> str:
    """[FR018] Participant scans; validated on the internal scan path."""
    await set_internal_service_context(session)
    row = (
        await session.execute(
            text("SELECT id FROM milavn_activity.qr_checkin_token WHERE occurrence_id = :o AND token = :t AND expires_at > now()"),
            {"o": str(occurrence_id), "t": token},
        )
    ).first()
    if row is None:
        raise InvalidInput(["token"])
    p = (
        await session.execute(
            text("SELECT id, status::text FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
            {"o": str(occurrence_id), "m": str(member_id)},
        )
    ).first()
    if p is None:
        await set_participation(session, occurrence_id=occurrence_id, member_id=member_id, desired="going", checking_in=True)
        p = (
            await session.execute(
                text("SELECT id, status::text FROM milavn_activity.participation WHERE occurrence_id = :o AND member_id = :m"),
                {"o": str(occurrence_id), "m": str(member_id)},
            )
        ).first()
    await session.execute(
        text(
            "UPDATE milavn_activity.participation SET status = 'checked_in', waitlist_position = NULL, "
            "checked_in_at = coalesce(checked_in_at, now()), updated_at = now() WHERE id = :id"
        ),
        {"id": str(p[0])},
    )
    await _history(session, p[0], p[1], "checked_in", member_id)
    await trust.record_signal(session, member_id=member_id, signal="attendance_reliable", occurrence_id=occurrence_id, weight=1.0)
    return "checked_in"


async def my_participations(session: AsyncSession, *, member_id: UUID) -> dict[UUID, str]:
    rows = (
        await session.execute(
            text("SELECT occurrence_id, status::text FROM milavn_activity.participation WHERE member_id = :m"),
            {"m": str(member_id)},
        )
    ).all()
    return {r[0]: r[1] for r in rows}


async def participant_member_ids(session: AsyncSession, occurrence_id: UUID) -> list[UUID]:
    row = (await session.execute(text("SELECT milavn_activity.participant_member_ids(:o)"), {"o": str(occurrence_id)})).scalar_one()
    return list(row or [])


async def series_summary(session: AsyncSession, *, activity_id: UUID) -> dict:
    """[FR011] Activity-level history is a read-time aggregate over its occurrences."""
    row = (
        await session.execute(
            text(
                """
                SELECT count(*) FILTER (WHERE status='active' AND time_start < now()) AS held,
                       count(*) FILTER (WHERE status='active' AND time_start >= now()) AS upcoming,
                       min(time_start) AS first_at
                FROM milavn_activity.occurrence WHERE activity_id = :a
                """
            ),
            {"a": str(activity_id)},
        )
    ).first()
    return {"held": int(row[0] or 0), "upcoming": int(row[1] or 0), "first_at": row[2]}


async def is_regular(session: AsyncSession, *, member_id: UUID, activity_id: UUID) -> bool:
    row = (
        await session.execute(
            text("SELECT 1 FROM milavn_activity.series_regular WHERE member_id = :m AND activity_id = :a"), {"m": str(member_id), "a": str(activity_id)}
        )
    ).first()
    return row is not None


async def set_regular(session: AsyncSession, *, member_id: UUID, activity_id: UUID, keep: bool) -> int:
    """[FR112] Opt in to keep a spot in every date of a free series (and in the dates already planned), or opt out.
    Returns how many upcoming dates now hold a spot (or waitlist place) for the member."""
    if not keep:
        await session.execute(text("DELETE FROM milavn_activity.series_regular WHERE member_id = :m AND activity_id = :a"), {"m": str(member_id), "a": str(activity_id)})
        return 0
    await session.execute(
        text("INSERT INTO milavn_activity.series_regular (member_id, activity_id) VALUES (:m, :a) ON CONFLICT DO NOTHING"), {"m": str(member_id), "a": str(activity_id)}
    )
    kept = 0
    for occ in await upcoming_in_series(session, activity_id=activity_id, exclude=UUID(int=0)):
        rows = (await session.execute(text("SELECT kept_member_id FROM milavn_activity.keep_regular_spots(:o)"), {"o": str(occ.id)})).all()
        kept += sum(1 for r in rows if r[0] == member_id)
    return kept


async def recent_attendance(session: AsyncSession, *, member_id: UUID, activity_id: UUID) -> tuple[int, int]:
    """[FR112] "You've been to X of the last Y" for the member themselves — a count, never a streak."""
    row = (
        await session.execute(text("SELECT attended, total FROM milavn_activity.series_recent_attendance(:m, :a)"), {"m": str(member_id), "a": str(activity_id)})
    ).first()
    return (int(row[0]), int(row[1])) if row else (0, 0)


async def upcoming_in_series(session: AsyncSession, *, activity_id: UUID, exclude: UUID) -> list[Occurrence]:
    rows = (
        await session.execute(
            text(f"SELECT {_OCC_COLS} {_FROM} WHERE o.activity_id = :a AND o.id <> :x AND o.status = 'active' AND o.time_start >= now() ORDER BY o.time_start LIMIT 6"),
            {"a": str(activity_id), "x": str(exclude)},
        )
    ).all()
    return [_row_to_occurrence(r) for r in rows]


async def set_venue(
    session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, venue_address: str | None, venue_notes: str | None, join_link: str | None
) -> None:
    """Exact address, arrival notes and join link. The database function refuses anyone who is not the organizer or a co-organizer."""
    res = (
        await session.execute(
            text("SELECT milavn_activity.set_event_venue(:occ, :actor, :addr, :notes, :link)"),
            {"occ": str(occurrence_id), "actor": str(actor_member_id), "addr": venue_address, "notes": venue_notes, "link": join_link},
        )
    ).scalar_one()
    if res == "not_found":
        raise OccurrenceNotFound
    if res != "ok":
        raise authz.NotAuthorized


async def get_venue(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID) -> dict | None:
    """The private venue, or None. Row-level security allows the organizer, co-organizers and confirmed attendees only
    (going, checked in, attended); the explicit check below repeats the rule so a policy change cannot silently open it."""
    row = (
        await session.execute(
            text(
                "SELECT venue_address, venue_notes, join_link, venue_lat, venue_lng FROM milavn_activity.occurrence_venue "
                "WHERE occurrence_id = :occ AND milavn_activity.can_see_venue(occurrence_id, :member)"
            ),
            {"occ": str(occurrence_id), "member": str(member_id)},
        )
    ).first()
    if row is None:
        return None
    return {"venue_address": row[0], "venue_notes": row[1], "join_link": row[2], "lat": row[3], "lng": row[4]}


async def pin_venue(session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, address: str, near: tuple[float | None, float | None]) -> None:
    """[054] Look the exact venue address up on the map (shared places utility) and keep the point beside the address,
    under the same protection. A miss leaves no pin; directions then open on the address text."""
    from app.components.places.interface import geocode_venue

    point = await geocode_venue(address, near[0], near[1])
    if point is None:
        return
    await session.execute(
        text("SELECT milavn_activity.set_venue_point(:o, :a, :addr, :lat, :lng)"),
        {"o": str(occurrence_id), "a": str(actor_member_id), "addr": address, "lat": point[0], "lng": point[1]},
    )


async def set_contact(
    session: AsyncSession, *, occurrence_id: UUID, actor_member_id: UUID, phone: str | None, email: str | None, visibility: str, offer_counsel: bool
) -> None:
    """Organizer phone / email and who may see them. Refused by the database for anyone who is not an organizer."""
    if visibility not in ("confirmed", "public"):
        raise InvalidInput(["visibility"])
    res = (
        await session.execute(
            text("SELECT milavn_activity.set_event_contact(:occ, :actor, :phone, :email, :vis, :counsel)"),
            {"occ": str(occurrence_id), "actor": str(actor_member_id), "phone": phone, "email": email, "vis": visibility, "counsel": offer_counsel},
        )
    ).scalar_one()
    if res == "not_found":
        raise OccurrenceNotFound
    if res == "invalid":
        raise InvalidInput([f for f, v in (("phone", phone), ("email", email)) if v])
    if res != "ok":
        raise authz.NotAuthorized


async def get_contact(session: AsyncSession, *, occurrence_id: UUID, member_id: UUID) -> dict | None:
    """The organizer's contact as this member may see it (row-level security applies the organizer's choice), or None."""
    row = (
        await session.execute(
            text("SELECT phone, email, visibility FROM milavn_activity.occurrence_contact WHERE occurrence_id = :occ"),
            {"occ": str(occurrence_id)},
        )
    ).first()
    if row is None or not (row[0] or row[1]):
        return None
    return {"phone": row[0], "email": row[1], "visibility": row[2]}


async def offers_counsel(session: AsyncSession, occurrence_id: UUID) -> bool:
    return bool((await session.execute(text("SELECT milavn_activity.offers_counsel(:o)"), {"o": str(occurrence_id)})).scalar_one())


async def contact_visibility(session: AsyncSession, occurrence_id: UUID) -> str | None:
    """'confirmed' | 'public' when the organizer shared contact details, else None. Says nothing about the details themselves."""
    return (await session.execute(text("SELECT milavn_activity.contact_visibility(:o)"), {"o": str(occurrence_id)})).scalar_one()
