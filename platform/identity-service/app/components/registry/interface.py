"""Module registry component — public interface (07-tech-reqs.md TR18).

Every member may enter every available module; `member_module_entry` is an
index for ordering and "continue" affordances, not an access-control list.
Module tiers and roles belong to the modules themselves (TR11).
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import LANGUAGES
from app.errors import DomainError

# What members read (owner, 26 Dec 2026: an outsider must understand each part, and feel one app, not several). The
# registry's own `name` keeps the old product names; this is applied wherever a name is shown, so no SQL is needed.
PLAIN_NAMES = {"mangaly": "Matrimony", "milavn": "Community", "vyapar": "Work", "counsel": "Advice"}


def shown_name(key: str, name: str) -> str:
    return PLAIN_NAMES.get(key, name)


async def list_modules(
    db: AsyncSession, *, language: str, member_id: UUID | None, entry_urls: dict[str, str]
) -> list[dict[str, Any]]:
    lang = language if language in LANGUAGES else "en"
    rows = await db.execute(
        text(
            # tagline_mr / tagline_kn (007) are nullable; English stands in until translated.
            f"SELECT m.key, m.name, COALESCE(m.tagline_{lang}, m.tagline_en) AS tagline, "
            "m.availability, m.accent, e.last_entered_at "
            "FROM registry.module m "
            "LEFT JOIN registry.member_module_entry e "
            "  ON e.module_key = m.key AND e.member_id = CAST(:member_id AS uuid) "
            "ORDER BY m.sort_order"
        ),
        {"member_id": member_id},
    )
    return [
        {
            "key": r.key,
            "name": shown_name(r.key, r.name),
            "tagline": r.tagline,
            "availability": r.availability,
            "entry_url": entry_urls.get(r.key) if r.availability == "available" else None,
            "accent": r.accent,
            "last_entered_at": r.last_entered_at.isoformat() if r.last_entered_at else None,
        }
        for r in rows
    ]


async def enter_module(db: AsyncSession, *, member_id: UUID, key: str, entry_urls: dict[str, str]) -> str:
    availability = await db.scalar(text("SELECT availability FROM registry.module WHERE key = :key"), {"key": key})
    if availability is None:
        raise DomainError("module_unknown", "That module does not exist.", 404)
    entry_url = entry_urls.get(key)
    if availability != "available" or not entry_url:
        raise DomainError("module_unavailable", "That module is not open yet.", 409)
    await db.execute(
        text(
            "INSERT INTO registry.member_module_entry (member_id, module_key) VALUES (:member_id, :key) "
            "ON CONFLICT (member_id, module_key) DO UPDATE "
            "SET last_entered_at = now(), entry_count = registry.member_module_entry.entry_count + 1"
        ),
        {"member_id": member_id, "key": key},
    )
    return entry_url
