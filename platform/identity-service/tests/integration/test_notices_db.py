"""Samaj Notices between Samajs against the real database (migration 009).

Every test runs inside one transaction that is rolled back, so nothing it sends is
left in the shared development database. Needs the development seed
(seed_dev_members.py + seed_dev_governance.py): the Hyderabad, Telangana, Warangal and
Visakhapatnam Samajs and their office bearers are the real actors.

Skipped unless IDENTITY_DB_TESTS=1:
    $env:IDENTITY_DB_TESTS = "1"; .venv\\Scripts\\python -m pytest tests/integration/test_notices_db.py
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.components.governance import interface as gov
from app.components.notices import interface as notices
from app.config.settings import Settings
from app.errors import DomainError

pytestmark = pytest.mark.skipif(os.environ.get("IDENTITY_DB_TESTS") != "1", reason="IDENTITY_DB_TESTS is not 1")

PRESIDENT = UUID("a0000000-0000-4000-8000-000000000011")
RAVI = UUID("a0000000-0000-4000-8000-000000000031")  # head, Hyderabad
SUNITA = UUID("a0000000-0000-4000-8000-000000000032")  # secretary, Hyderabad
PRAKASH = UUID("a0000000-0000-4000-8000-000000000033")  # head, Telangana
KAVITHA = UUID("a0000000-0000-4000-8000-000000000034")  # head, Warangal
VENKATESH = UUID("a0000000-0000-4000-8000-000000000035")  # head, Visakhapatnam
IP = "127.0.0.1"
HYD = "telangana-hyderabad"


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


@pytest.fixture
def settings() -> Settings:
    return Settings(notices_outbound_sender="disabled", notices_daily_limit_per_samaj=3)


async def admin(db: AsyncSession, member_id: UUID) -> gov.Admin:
    return await gov.load_admin(db, member_id, "test")


async def send_from_hyderabad(db: AsyncSession, settings: Settings, title: str = "Annual Samaj meet on 12 January", **kw):
    return await notices.send(
        db, settings, await admin(db, RAVI), as_samaj=HYD, title=title,
        body="All Samajs are invited to the annual meet at Kachiguda. Please confirm how many will come.",
        link=None, chapters=kw.get("chapters"), roles=None, ip=IP,
    )


async def test_a_samaj_sends_to_every_other_samaj_but_not_itself(db: AsyncSession, settings: Settings) -> None:
    sent = await send_from_hyderabad(db, settings)
    got = {
        r.member_id
        for r in await db.execute(text("SELECT member_id FROM governance.notice_recipient WHERE notice_id = :n"), {"n": sent["notice_id"]})
    }
    assert {PRAKASH, KAVITHA, VENKATESH} <= got
    assert RAVI not in got and SUNITA not in got  # the sending Samaj doesn't receive its own notice
    assert sent["outbound"] == {"not_configured": len(got)}  # no WhatsApp vendor yet, recorded honestly

    inbox = await notices.inbox(db, VENKATESH)
    item = next(i for i in inbox["items"] if i["id"] == sent["notice_id"])
    assert item["from_samaj"] == "Hyderabad" and item["sender_name"] == "Ravi Kumar Khatri"
    assert inbox["can_share"] is True
    actions = [e["action"] for e in (await gov.audit_log(db, actor=RAVI))["events"]]
    assert "notice.sent" in actions


async def test_choose_samajs_limits_the_audience(db: AsyncSession, settings: Settings) -> None:
    sent = await send_from_hyderabad(db, settings, chapters=["andhra-pradesh-visakhapatnam"])
    got = [r.member_id for r in await db.execute(text("SELECT member_id FROM governance.notice_recipient WHERE notice_id = :n"), {"n": sent["notice_id"]})]
    assert got == [VENKATESH]


async def test_only_office_bearers_send_and_only_for_their_own_samaj(db: AsyncSession, settings: Settings) -> None:
    ravi = await admin(db, RAVI)
    with pytest.raises(DomainError) as other_samaj:
        await notices.send(db, settings, ravi, as_samaj="telangana-warangal", title="Not mine", body="Sending for Warangal.", link=None, chapters=None, roles=None, ip=IP)
    assert other_samaj.value.code == "admin_forbidden"
    with pytest.raises(DomainError):
        await notices.send(db, settings, ravi, as_samaj=notices.CENTRAL, title="Central?", body="Not central office.", link=None, chapters=None, roles=None, ip=IP)
    ordinary = await admin(db, uuid4())
    with pytest.raises(DomainError) as member:
        await notices.send(db, settings, ordinary, as_samaj=HYD, title="Hello all", body="An ordinary member.", link=None, chapters=None, roles=None, ip=IP)
    assert member.value.code == "admin_forbidden"
    # The central committee can send too.
    central = await notices.send(
        db, settings, await admin(db, PRESIDENT), as_samaj=notices.CENTRAL, title="Census of Samaj members",
        body="Every Samaj, please share your member count by the end of the month.", link=None, chapters=None, roles=None, ip=IP,
    )
    assert central["recipients"] >= 5


async def test_limit_is_per_samaj_and_duplicate_text_is_refused(db: AsyncSession) -> None:
    # Three a day on top of whatever the shared development database already holds today.
    already = await notices._sent_today(db, HYD)
    settings = Settings(notices_outbound_sender="disabled", notices_daily_limit_per_samaj=already + 3)
    await send_from_hyderabad(db, settings)
    with pytest.raises(DomainError) as duplicate:
        # The secretary of the same Samaj sends the same text: refused.
        await notices.send(
            db, settings, await admin(db, SUNITA), as_samaj=HYD, title="Annual Samaj meet on 12 January",
            body="All Samajs are invited to the annual meet at Kachiguda. Please confirm how many will come.",
            link=None, chapters=None, roles=None, ip=IP,
        )
    assert duplicate.value.code == "notice_duplicate"
    await send_from_hyderabad(db, settings, title="Blood donation camp")
    await send_from_hyderabad(db, settings, title="Scholarships for students")
    with pytest.raises(DomainError) as limit:
        await send_from_hyderabad(db, settings, title="One more notice today")
    assert limit.value.code == "notice_daily_limit"
    # Another Samaj has its own allowance.
    other = await notices.send(
        db, settings, await admin(db, VENKATESH), as_samaj="andhra-pradesh-visakhapatnam", title="Thank you Hyderabad",
        body="Visakhapatnam Samaj will attend the annual meet with 40 members.", link=None, chapters=None, roles=None, ip=IP,
    )
    assert other["recipients"] > 0


async def test_read_share_and_remind(db: AsyncSession, settings: Settings) -> None:
    sent = await send_from_hyderabad(db, settings)
    notice_id = UUID(sent["notice_id"])
    await notices.mark_read(db, KAVITHA, notice_id)
    await notices.share(db, VENKATESH, notice_id, ip=IP)
    detail = await notices.sent_detail(db, await admin(db, SUNITA), notice_id)  # same Samaj sees it
    by_id = {r["member_id"]: r for r in detail["recipients"]}
    assert by_id[str(KAVITHA)]["read_at"] and by_id[str(VENKATESH)]["shared_at"]
    assert "phone" not in str(detail).lower()

    reminded = await notices.remind(db, settings, await admin(db, RAVI), notice_id, ip=IP)
    assert reminded["reminded"] == sum(1 for r in detail["recipients"] if not r["read_at"])
    with pytest.raises(DomainError) as again:
        await notices.remind(db, settings, await admin(db, RAVI), notice_id, ip=IP)
    assert again.value.code == "notice_reminded_recently"

    with pytest.raises(DomainError):
        await notices.sent_detail(db, await admin(db, VENKATESH), notice_id)  # another Samaj can't see who read it
    with pytest.raises(DomainError):
        await notices.share(db, uuid4(), notice_id, ip=IP)


async def test_whatsapp_nudge_goes_through_the_shared_messaging_utility(db: AsyncSession) -> None:
    # The development console adapter stands in for a vendor: every recipient with a phone is "sent".
    console = Settings(notices_outbound_sender="console")
    sent = await send_from_hyderabad(db, console)
    assert sent["outbound"].get("sent", 0) == sent["recipients"]
