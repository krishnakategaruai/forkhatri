"""The account photo against the real database (migration 010), rolled back at the end.

Skipped unless IDENTITY_DB_TESTS=1. Needs seed_dev_members.py.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.components.identity import photos
from app.config.settings import Settings
from app.errors import DomainError

pytestmark = pytest.mark.skipif(os.environ.get("IDENTITY_DB_TESTS") != "1", reason="IDENTITY_DB_TESTS is not 1")
JPEG = b"\xff\xd8\xff" + b"a" * 500
WEBP = b"RIFF0000WEBP" + b"b" * 500


@pytest.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(Settings().sqlalchemy_url)
    async with engine.connect() as conn:
        outer = await conn.begin()
        session = AsyncSession(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False)
        try:
            yield session
        finally:
            await session.close()
            await outer.rollback()
    await engine.dispose()


async def new_member(db: AsyncSession) -> UUID:
    return (
        await db.execute(
            text("INSERT INTO identity.member (display_name, email) VALUES ('Photo test', 'photo-test@example.com') RETURNING id")
        )
    ).scalar_one()


async def test_save_replace_and_remove(db: AsyncSession) -> None:
    member = await new_member(db)
    assert await photos.read(db, member) is None
    await photos.save(db, member, JPEG, "vyapar")
    assert await photos.read(db, member) == ("image/jpeg", JPEG)
    await photos.save(db, member, WEBP, "vyapar")
    assert await photos.read(db, member) == ("image/webp", WEBP)
    await photos.remove(db, member)
    assert await photos.read(db, member) is None


@pytest.mark.parametrize("data", [b"%PDF-1.7" + b"x" * 500, b"<svg onload=alert(1)>" + b" " * 500, JPEG + b"a" * photos.MAX_BYTES])
async def test_what_is_not_a_small_picture_is_refused(db: AsyncSession, data: bytes) -> None:
    with pytest.raises(DomainError):
        await photos.save(db, await new_member(db), data, "vyapar")


async def test_deleting_the_account_deletes_the_photo(db: AsyncSession) -> None:
    member = await new_member(db)
    await photos.save(db, member, JPEG, "vyapar")
    await db.execute(text("SELECT identity.finalize_member_deletion(:m, 'photo-test-tombstone')"), {"m": member})
    assert await photos.read(db, member) is None
