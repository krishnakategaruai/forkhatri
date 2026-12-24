# The member's own photo on their one profile. The browser crops and shrinks it
# (which also drops the camera's location data) before sending; here only size and
# real file type are checked, from the bytes, never from the name. Kept in the
# database (migration 038). Seeded listings carry stock pictures in image_url:
# those are not members' photos, so only a /v1/photos/ address is ever shown.
from __future__ import annotations

import asyncpg

from app.errors import ApiError
from app.identity import AuthzContext

PREFIX = "/v1/photos/"
MAX_BYTES = 400 * 1024


def photo_url(image_url: str | None) -> str | None:
    return image_url if image_url and image_url.startswith(PREFIX) else None


def image_type(data: bytes) -> str | None:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


async def _point_profile(conn: asyncpg.Connection, member_id: str, url: str | None) -> bool:
    return bool(await conn.fetchval(
        "UPDATE vyapar_listings.listings SET image_url = $2, updated_at = now() WHERE owner_id = $1 AND state <> 'archived' RETURNING true",
        member_id, url,
    ))


async def set_photo(conn: asyncpg.Connection, ctx: AuthzContext, lang: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ApiError(413, "listings.error.photoTooLarge", lang)
    mime = image_type(data)
    if mime is None or len(data) < 100:
        raise ApiError(422, "listings.error.photoType", lang)
    photo_id = await conn.fetchval(
        """INSERT INTO vyapar_identity.member_photos (member_id, mime, bytes) VALUES ($1, $2, $3)
           ON CONFLICT (member_id) DO UPDATE SET id = gen_random_uuid(), mime = $2, bytes = $3, created_at = now()
           RETURNING id""",
        ctx.member_id, mime, data,
    )
    url = f"{PREFIX}{photo_id}"
    if not await _point_profile(conn, ctx.member_id, url):
        raise ApiError(404, "common.error.listingNotFound", lang)
    return url


async def remove_photo(conn: asyncpg.Connection, ctx: AuthzContext) -> None:
    await conn.execute("DELETE FROM vyapar_identity.member_photos WHERE member_id = $1", ctx.member_id)
    await _point_profile(conn, ctx.member_id, None)
