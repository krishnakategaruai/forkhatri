"""The member's one account photo (migration 010). Reached through a live session
only: a module never asks for a photo by member id."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import DomainError

MAX_BYTES = 400 * 1024


def image_type(data: bytes) -> str | None:
    """From the bytes, never from a name or header a caller sent."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def read(db: AsyncSession, member_id: UUID) -> tuple[str, bytes] | None:
    row = (
        await db.execute(text("SELECT mime, bytes FROM identity.member_photo WHERE member_id = :m"), {"m": member_id})
    ).first()
    return (row.mime, row.bytes) if row else None


async def save(db: AsyncSession, member_id: UUID, data: bytes, shared_from: str) -> None:
    mime = image_type(data)
    if mime is None or len(data) < 100:
        raise DomainError("photo_type", "The photo must be a JPEG, PNG or WebP picture.", 422)
    if len(data) > MAX_BYTES:
        raise DomainError("photo_too_large", "The photo is larger than 400 KB.", 413)
    await db.execute(
        text(
            "INSERT INTO identity.member_photo (member_id, mime, bytes, shared_from) VALUES (:m, :t, :b, :s) "
            "ON CONFLICT (member_id) DO UPDATE SET mime = :t, bytes = :b, shared_from = :s, updated_at = now()"
        ),
        {"m": member_id, "t": mime, "b": data, "s": shared_from},
    )


async def remove(db: AsyncSession, member_id: UUID) -> None:
    await db.execute(text("DELETE FROM identity.member_photo WHERE member_id = :m"), {"m": member_id})
