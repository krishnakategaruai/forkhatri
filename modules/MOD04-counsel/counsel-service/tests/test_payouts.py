"""Consultants are paid once, to where they asked, and a failed payout is not lost."""

import asyncio
from datetime import timedelta
from uuid import UUID

import pytest

from app import db
from app.components import bookings, money
from conftest import ASHA, MEERA, make_booking, row

H = timedelta(hours=1)


@pytest.fixture
async def meera(as_member):
    await db.execute("UPDATE booking SET payout_status='none' WHERE provider_id=$1", UUID(MEERA))
    c = as_member(MEERA)
    await c("PUT", "/provide/payout-method", {"kind": "upi", "holder_name": "Meera Iyer", "upi_id": "meera.iyer@okbank"})
    return c


async def owed(hours_ago=60) -> str:
    b = await make_booking(starts=-hours_ago * H, status="completed")
    await db.execute("UPDATE booking SET payout_status='eligible', completed_at=now() - $2::interval WHERE id=$1", UUID(b), (hours_ago - 1) * H)
    return b


async def test_ready_and_held_are_told_apart(meera, as_member):
    a, recent, disputed = await owed(), await owed(10), await owed()
    await as_member(ASHA)("POST", f"/bookings/{disputed}/dispute", {"reason": "Not as described"})
    amt = (await row(a))["provider_payable_minor"]
    e = await meera("GET", "/provide/earnings")
    assert (e["ready_minor"], e["held_minor"]) == (amt, 2 * amt)
    assert (await meera("POST", "/provide/payouts"))["amount_minor"] == amt
    assert [(await row(x))["payout_status"] for x in (a, recent, disputed)] == ["paid", "eligible", "eligible"]


async def test_absent_client_still_pays_the_consultant(meera):
    b = await make_booking(starts=-60 * H, status="in_progress")
    await db.execute("UPDATE booking SET status='no_show_seeker', payout_status='eligible' WHERE id=$1", UUID(b))
    await meera("POST", "/provide/payouts")
    assert (await row(b))["payout_status"] == "paid"


async def test_two_requests_at_once_pay_once(meera):
    await owed()
    rs = await asyncio.gather(*(meera.http.post("/provide/payouts") for _ in range(4)))
    assert sorted(r.status_code for r in rs) == [200, 409, 409, 409]


async def test_payout_is_paid_only_when_the_gateway_says_so(meera, monkeypatch):
    sent = []

    async def create(self, provider_id, amount, currency, key, destination):
        sent.append((key, destination))
        return money.PayoutResult(f"po_{key}", False)

    monkeypatch.setattr(money.MockPaymentProvider, "create_payout", create)
    b = await owed()
    assert (await meera("POST", "/provide/payouts"))["status"] == "requested"
    assert sent[0][1] == {"method": "upi", "upi_id": "meera.iyer@okbank", "name": "Meera Iyer"}
    assert (await row(b))["payout_status"] == "processing"
    await meera("POST", "/provide/payouts", code="nothing_to_pay")

    async def tell(key, ok):
        async with db.tx() as conn:
            return await bookings.payout_result(conn, f"po_{key}", ok)

    assert await tell(sent[0][0], False) is True and await tell(sent[0][0], False) is False
    assert (await row(b))["payout_status"] == "eligible"
    await meera("POST", "/provide/payouts")
    assert sent[1][0] != sent[0][0]              # a new attempt, not the failed one again
    await tell(sent[1][0], True)
    assert (await row(b))["payout_status"] == "paid"
    total = await db.fetchval("SELECT sum(amount_minor) FROM ledger_entry WHERE booking_id=$1 AND kind IN ('payout','adjustment')", UUID(b))
    assert -total == (await row(b))["provider_payable_minor"]


async def test_a_retry_after_a_crash_sends_the_same_key(meera, monkeypatch):
    keys = []

    async def crash(self, provider_id, amount, currency, key, destination):
        keys.append(key)
        raise RuntimeError("connection lost after sending")

    monkeypatch.setattr(money.MockPaymentProvider, "create_payout", crash)
    await owed()
    for _ in range(2):
        assert (await meera.http.post("/provide/payouts")).status_code == 500
    assert len(keys) == 2 and keys[0] == keys[1]


async def test_signed_events_from_the_sandbox(as_member, monkeypatch):
    from forkhatri_integrations.payments import SandboxGateway
    gw = SandboxGateway("test-secret")
    monkeypatch.setattr(money, "shared_gateway", lambda: gw)
    monkeypatch.setattr(money, "provider", lambda: money.SharedPaymentProvider(gw))
    b = await make_booking(starts=48 * H, status="expired")
    body, headers = gw.signed_event("payment.succeeded", f"ref_{b}")
    nobody = as_member(None).http
    assert (await nobody.post("/payments/events", content=body, headers={**headers, "X-ForKhatri-Signature": "bad"})).status_code == 400
    r = await nobody.post("/payments/events", content=body, headers=headers)
    assert r.status_code == 200 and (await row(b))["refund_minor"] == (await row(b))["gross_minor"]
    assert (await nobody.post("/payments/events", content=body, headers=headers)).status_code == 200
    assert await db.fetchval("SELECT count(*) FROM ledger_entry WHERE booking_id=$1 AND kind='refund'", UUID(b)) == 1
