"""Classes: coaching, camps, workshops and courses (owner, 25 Dec 2026).

A class is an ordinary plan with a class format, so booking, seats, waiting list, tickets, check-in and visibility
all work as they already do. A course on set days is one plan (`bootcamp`, "Course or camp") from the first class to
the last, with one agenda row per class day, so one booking covers the whole course. Each batch (morning, evening)
is its own plan with its own seats; batches are the upcoming classes with the same host, name and area.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

IST = ZoneInfo("Asia/Kolkata")
CLASS_FORMATS = ("bootcamp", "workshop", "masterclass", "skill_share")
COURSE_FORMAT = "bootcamp"
MAX_WEEKS = 12
MAX_BATCHES = 4
MAX_CLASS_DAYS = 80  # the agenda holds at most this many rows


def class_dates(first: date, weekdays: Iterable[int], weeks: int) -> list[date]:
    """Every chosen weekday (0 = Monday) in the `weeks` weeks that begin on `first`."""
    chosen = set(weekdays)
    return [d for d in (first + timedelta(days=i) for i in range(weeks * 7)) if d.weekday() in chosen]


def at(day: date, clock: time) -> datetime:
    return datetime.combine(day, clock, tzinfo=IST)


def summarise(rows: list[tuple[datetime, datetime | None]], now: datetime) -> dict | None:
    """What a card says about a course: which days, what time, how many classes, the next one."""
    if len(rows) < 2:
        return None
    local = [(s.astimezone(IST), e.astimezone(IST) if e else None) for s, e in sorted(rows, key=lambda r: r[0])]
    start, end = local[0]
    return {
        "weekdays": sorted({s.weekday() for s, _ in local}),
        "from": start.strftime("%H:%M"),
        "to": end.strftime("%H:%M") if end else None,
        "classes": len(local),
        "next_at": next((s.isoformat() for s, e in local if (e or s) > now), None),
        "times": [[s.isoformat(), e.isoformat() if e else None] for s, e in local],
    }


async def schedules(session: AsyncSession, occurrence_ids: list[UUID], now: datetime) -> dict[UUID, dict]:
    if not occurrence_ids:
        return {}
    rows = (
        await session.execute(
            text("SELECT occurrence_id, starts_at, ends_at FROM milavn_activity.event_session WHERE occurrence_id = ANY (:ids)"),
            {"ids": occurrence_ids},
        )
    ).all()
    grouped: dict[UUID, list] = {}
    for occ_id, s, e in rows:
        grouped.setdefault(occ_id, []).append((s, e))
    return {k: v for k, v in ((k, summarise(r, now)) for k, r in grouped.items()) if v}


def batch_key(host_id: object, title: str, area: str) -> tuple[str, str, str]:
    return str(host_id), " ".join(title.lower().split()), area.lower()
