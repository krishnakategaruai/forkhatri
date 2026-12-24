"""The booking lifecycle: who is paid, who is refunded, and never twice."""

import asyncio
from datetime import timedelta
from uuid import UUID

import pytest

from app import db
from app.components import bookings, purchases
from conftest import ADMIN, ASHA, CAREER, GST, MEERA, NEHA, NEWBIE, in_room, make_booking, refunds, row

H, M = timedelta(hours=1), timedelta(minutes=1)


async def settle(b):
    async with db.tx() as conn:
        return await bookings.settle(conn, UUID(b))


# --- Booking and paying ---

async def test_book_and_pay_through_the_api(as_member):
    asha = as_member(ASHA)
    slots = (await asha("GET", f"/services/{GST}/slots?days=30"))["slots"]
    b = await asha("POST", "/bookings", {"service_id": GST, "starts_at": slots[-1], "brief": "Missed returns"})
    assert b["status"] == "pending_payment"
    await as_member(NEWBIE)("POST", "/bookings", {"service_id": GST, "starts_at": slots[-1]}, code="slot_unavailable")
    paid = await asha("POST", f"/bookings/{b['id']}/pay", {"proof": {}})
    assert paid["status"] == "confirmed" and paid["platform_fee_minor"] == paid["gross_minor"] // 10
    await asha("POST", f"/bookings/{b['id']}/pay", {"proof": {}})   # a second tap changes nothing
    assert await db.fetchval("SELECT count(*) FROM ledger_entry WHERE booking_id=$1 AND kind='gross'", UUID(b["id"])) == 1
    await as_member(NEWBIE)("GET", f"/bookings/{b['id']}", code="forbidden")


async def test_paying_twice_at_once_records_one_payment(as_member):
    b = await make_booking(starts=48 * H, status="pending_payment")
    asha = as_member(ASHA)
    await asyncio.gather(*(asha("POST", f"/bookings/{b}/pay", {"proof": {}}) for _ in range(4)))
    assert await db.fetchval("SELECT count(*) FROM ledger_entry WHERE booking_id=$1 AND kind='gross'", UUID(b)) == 1


async def test_money_that_arrives_late_goes_back(as_member):
    b = await make_booking(starts=48 * H, status="expired")
    asha = as_member(ASHA)
    await asha("POST", f"/bookings/{b}/pay", {"proof": {}}, code="hold_expired")
    await asha("POST", f"/bookings/{b}/pay", {"proof": {}}, code="hold_expired")
    after = await row(b)
    assert after["status"] == "expired" and await refunds(b) == [after["gross_minor"]]


@pytest.mark.parametrize("status", ["suspended", "pending_review", "draft"])
async def test_only_an_approved_consultant_can_be_booked(as_member, status):
    asha = as_member(ASHA)
    slot = (await asha("GET", f"/services/{CAREER}/slots?days=30"))["slots"][-1]
    await db.execute("UPDATE provider SET status=$2 WHERE member_id=$1", UUID(NEHA), status)
    try:
        await asha("POST", "/bookings", {"service_id": CAREER, "starts_at": slot}, code="consultant_unavailable")
        await asha("POST", f"/services/{CAREER}/time-requests", {"starts_at": slot}, code="consultant_unavailable")
        await asha("GET", f"/services/{CAREER}", code="not_found")
        await as_member(NEHA)("GET", f"/services/{CAREER}")
    finally:
        await db.execute("UPDATE provider SET status='approved' WHERE member_id=$1", UUID(NEHA))


async def test_a_block_holds_on_every_way_in(as_member):
    neha, asha = as_member(NEHA), as_member(NEWBIE)
    slot = (await asha("GET", f"/services/{CAREER}/slots?days=30"))["slots"][-1]
    await neha("POST", f"/me/blocks/{NEWBIE}")
    try:
        await asha("POST", "/bookings", {"service_id": CAREER, "starts_at": slot}, code="forbidden")
        await asha("POST", f"/services/{CAREER}/time-requests", {"starts_at": slot}, code="forbidden")
    finally:
        await neha("DELETE", f"/me/blocks/{NEWBIE}")


# --- Cancelling ---

@pytest.mark.parametrize("ahead,percent,payout", [(48 * H, 100, "none"), (10 * H, 50, "eligible"), (2 * H, 0, "eligible")])
async def test_seeker_cancellation_follows_the_policy(as_member, ahead, percent, payout):
    b = await make_booking(starts=ahead)
    r = await as_member(ASHA)("POST", f"/bookings/{b}/cancel", {"reason": "x"})
    after = await row(b)
    assert r["refund_minor"] == after["gross_minor"] * percent // 100
    assert after["status"] == "cancelled_by_seeker" and after["payout_status"] == payout


async def test_cancelling_twice_at_once_refunds_once(as_member):
    b = await make_booking(starts=48 * H)
    a, c = as_member(ASHA), as_member(MEERA)
    await asyncio.gather(*(x.http.post(f"/bookings/{b}/cancel", json={}) for x in (a, c, a, c)))
    assert await refunds(b) == [(await row(b))["gross_minor"]]


# --- Moving instead of cancelling ---

async def _slot(client, b, n=-1):
    return (await client("GET", f"/bookings/{b}/slots"))["slots"][n]


async def test_a_late_move_is_free_and_happens_once(as_member):
    b = await make_booking(starts=2 * H)
    asha, before = as_member(ASHA), await row(b)
    await db.execute("UPDATE booking SET reminded_24h_at=now() WHERE id=$1", UUID(b))
    slot = await _slot(asha, b)
    await asha("POST", f"/bookings/{b}/reschedule", {"starts_at": slot})
    after = await row(b)
    assert after["starts_at"].isoformat().replace("+00:00", "Z") == slot.replace("+00:00", "Z")
    assert after["ends_at"] - after["starts_at"] == before["ends_at"] - before["starts_at"]
    assert (after["status"], after["refund_minor"], after["moved_from"], after["reminded_24h_at"]) == ("confirmed", 0, before["starts_at"], None)
    assert await db.fetchval("SELECT count(*) FROM notification WHERE booking_id=$1 AND kind='booking.rescheduled' AND member_id=$2", UUID(b), UUID(MEERA)) == 1
    assert "rescheduled" in [e["kind"] for e in (await asha("GET", f"/bookings/{b}/timeline"))["events"]]
    await asha("GET", f"/bookings/{b}/slots", code="already_moved")
    await asha("POST", f"/bookings/{b}/reschedule", {"starts_at": slot}, code="already_moved")


@pytest.mark.parametrize("ahead,percent", [(48 * H, 100), (10 * H, 50), (2 * H, 0)])
async def test_moving_first_does_not_escape_the_late_charge(as_member, ahead, percent):
    b = await make_booking(starts=ahead)
    asha = as_member(ASHA)
    await asha("POST", f"/bookings/{b}/reschedule", {"starts_at": await _slot(asha, b)})
    r = await asha("POST", f"/bookings/{b}/cancel", {"reason": "x"})
    assert r["refund_minor"] == (await row(b))["gross_minor"] * percent // 100


async def test_consultant_cancelling_a_moved_booking_still_refunds_it_all(as_member):
    b = await make_booking(starts=2 * H)
    asha = as_member(ASHA)
    await asha("POST", f"/bookings/{b}/reschedule", {"starts_at": await _slot(asha, b)})
    assert (await as_member(MEERA)("POST", f"/bookings/{b}/cancel", {"reason": "ill"}))["refund_minor"] == (await row(b))["gross_minor"]


async def test_who_may_move_what_and_when(as_member):
    b = await make_booking(starts=48 * H)
    asha = as_member(ASHA)
    slot = await _slot(asha, b)
    await as_member(MEERA)("POST", f"/bookings/{b}/reschedule", {"starts_at": slot}, code="forbidden")
    await as_member(NEWBIE)("GET", f"/bookings/{b}/slots", code="forbidden")
    now_at = (await row(b))["starts_at"].isoformat()
    await asha("POST", f"/bookings/{b}/reschedule", {"starts_at": now_at}, code="same_time")
    await asha("POST", f"/bookings/{b}/reschedule", {"starts_at": "2020-01-01T10:00:00Z"}, code="slot_unavailable")
    for starts, status in ((10 * M, "confirmed"), (-H, "in_progress"), (48 * H, "pending_payment")):
        x = await make_booking(starts=starts, status=status)
        await asha("POST", f"/bookings/{x}/reschedule", {"starts_at": slot}, code="not_movable")


async def test_two_moves_at_once_leave_one(as_member):
    b = await make_booking(starts=48 * H)
    asha = as_member(ASHA)
    slots = (await asha("GET", f"/bookings/{b}/slots"))["slots"]
    rs = await asyncio.gather(*(asha.http.post(f"/bookings/{b}/reschedule", json={"starts_at": s}) for s in (slots[0], slots[-1])))
    assert sorted(r.status_code for r in rs) == [200, 409]


# --- Did it happen? ---

async def test_consultant_cannot_be_paid_for_a_call_nobody_joined(as_member):
    b = await make_booking(starts=-H, status="in_progress")
    await as_member(MEERA)("POST", f"/bookings/{b}/complete", code="attendance_missing")
    await in_room(b, MEERA, 0, 30)
    await as_member(MEERA)("POST", f"/bookings/{b}/complete", code="attendance_missing")
    await in_room(b, ASHA, 2, 4)      # two minutes is not a consultation
    await as_member(MEERA)("POST", f"/bookings/{b}/complete", code="attendance_missing")
    await in_room(b, ASHA, 5, 25)
    assert (await as_member(MEERA)("POST", f"/bookings/{b}/complete"))["status"] == "completed"
    assert (await row(b))["payout_status"] == "eligible"


async def test_the_person_who_paid_can_always_confirm_but_not_early(as_member):
    b = await make_booking(starts=2 * H)
    await as_member(ASHA)("POST", f"/bookings/{b}/complete", code="not_started")
    await as_member(MEERA)("POST", f"/bookings/{b}/complete", code="not_started")
    b = await make_booking(starts=-H)
    assert (await as_member(ASHA)("POST", f"/bookings/{b}/complete"))["status"] == "completed"


async def test_no_show_claims_are_checked_against_the_room(as_member):
    b = await make_booking(starts=-30 * M, status="in_progress")
    meera, asha = as_member(MEERA), as_member(ASHA)
    await meera("POST", f"/bookings/{b}/no-show", code="not_in_room")
    await in_room(b, ASHA, 1, 20)
    await in_room(b, MEERA, 1, None)
    await meera("POST", f"/bookings/{b}/no-show", code="other_attended")
    b = await make_booking(starts=-30 * M, status="in_progress")
    await in_room(b, ASHA, -5, None)
    r = await asha("POST", f"/bookings/{b}/no-show")
    assert r["status"] == "no_show_provider" and r["refund_minor"] == (await row(b))["gross_minor"]


async def test_only_time_while_the_room_is_open_counts():
    b = await make_booking(starts=-30 * H, status="in_progress")
    await in_room(b, ASHA, -600, -500)
    await in_room(b, MEERA, -600, -500)
    att = await bookings.attendance(db, await row(b))
    assert not att["seeker_joined"] and att["together_seconds"] == 0


async def test_second_tab_does_not_end_the_stay():
    b = await make_booking(starts=-30 * H, status="in_progress")
    await in_room(b, ASHA, 0, 40)
    await in_room(b, ASHA, 5, 6)
    await in_room(b, MEERA, 0, 40)
    assert (await bookings.attendance(db, await row(b)))["together_seconds"] == 40 * 60


@pytest.mark.parametrize("seeker,provider,outcome,refund,payout", [
    ((0, 40), (0, 40), "completed", 0, "eligible"),
    ((0, 15), None, "no_show_provider", 100, "none"),
    (None, (0, 15), "no_show_seeker", 0, "eligible"),
    (None, (0, 1), "review", 0, "none"),
    (None, None, "review", 0, "none"),
])
async def test_a_booking_nobody_closed_is_settled_by_the_room(seeker, provider, outcome, refund, payout):
    b = await make_booking(starts=-30 * H, status="in_progress")
    for who, span in ((ASHA, seeker), (MEERA, provider)):
        if span:
            await in_room(b, who, *span)
    assert await settle(b) == outcome
    after = await row(b)
    assert after["status"] == ("in_progress" if outcome == "review" else outcome)
    assert after["payout_status"] == payout and after["refund_minor"] == after["gross_minor"] * refund // 100
    assert await settle(b) is None    # once


async def test_review_is_closed_by_the_client_or_by_a_reviewer(as_member):
    b = await make_booking(starts=-30 * H, status="in_progress")
    await settle(b)
    await as_member(ASHA)("POST", f"/bookings/{b}/complete")
    assert (await row(b))["payout_status"] == "eligible"
    assert await db.fetchval("SELECT status FROM dispute WHERE booking_id=$1", UUID(b)) == "closed"

    b = await make_booking(starts=-30 * H, status="in_progress")
    await settle(b)
    d = next(x for x in await as_member(ADMIN)("GET", "/admin/disputes") if x["booking_id"] == b)
    assert d["by_counsel"] and d["attendance"]["together_seconds"] == 0
    await as_member(ADMIN)("POST", f"/admin/disputes/{d['id']}/decide", {"refund_percent": 100, "resolution": "Did not happen"})
    after = await row(b)
    assert after["status"] == "no_show_provider" and after["payout_status"] == "none" and after["refund_minor"] == after["gross_minor"]
    assert await refunds(b) == [after["gross_minor"]]


# --- Follow-ups and questions ---

async def _package(as_member, buyer=ASHA):
    await make_booking(service=GST, starts=-90 * H, status="completed", seeker=buyer)
    asha = as_member(buyer)
    p = await asha("POST", "/packages/5a000000-0000-4000-8000-000000000002/buy")
    await asha("POST", f"/purchases/{p['id']}/pay", {"proof": {}})
    return p["id"]


async def test_dispute_on_a_follow_up_session_really_refunds(as_member):
    p = await _package(as_member)
    b = await make_booking(service=GST, starts=-30 * H, status="completed", purchase=UUID(p))
    await db.execute("UPDATE booking SET gross_minor=100000, provider_payable_minor=90000 WHERE id=$1", UUID(b))
    d = await as_member(ASHA)("POST", f"/bookings/{b}/dispute", {"reason": "Not useful"})
    r = await as_member(ADMIN)("POST", f"/admin/disputes/{d['id']}/decide", {"refund_percent": 100, "resolution": "Agreed"})
    assert r["refunded_minor"] == 100000 and await db.fetchval("SELECT refund_minor FROM purchase WHERE id=$1", UUID(p)) == 100000


async def test_unused_follow_ups_refund_every_paisa(as_member):
    p = await _package(as_member)
    await db.execute("UPDATE purchase SET gross_minor=200001 WHERE id=$1", UUID(p))
    assert (await as_member(ASHA)("POST", f"/purchases/{p}/cancel"))["refund_minor"] == 200001


async def test_follow_up_session_needs_a_time_zone_and_its_owner(as_member):
    p = await _package(as_member)
    await as_member(ASHA)("POST", f"/purchases/{p}/book", {"starts_at": "2030-01-01T10:00:00"}, code="timezone_required")
    await as_member(NEWBIE)("POST", f"/purchases/{p}/book", {"starts_at": "2030-01-01T10:00:00Z"}, code="not_found")


async def test_one_refund_that_fails_does_not_stop_the_others(as_member, monkeypatch):
    from app.components import money
    ids = []
    for who in (ASHA, NEWBIE):
        q = await as_member(who)("POST", f"/services/{GST}/questions", {"body": "Which GST scheme fits a small shop?"})
        await as_member(who)("POST", f"/purchases/{q['id']}/pay", {"proof": {}})
        ids.append(UUID(q["id"]))
    await db.execute("UPDATE question SET due_at=now() - interval '1 hour' WHERE purchase_id = ANY($1::uuid[])", ids)
    bad = await db.fetchval("SELECT external_ref FROM purchase WHERE id=$1", ids[0])
    real = money.MockPaymentProvider.refund

    async def refund(self, ref, amount, key):
        if ref == bad:
            raise RuntimeError("gateway refused")
        return await real(self, ref, amount, key)

    monkeypatch.setattr(money.MockPaymentProvider, "refund", refund)
    async with db.tx() as conn:
        await purchases.expire(conn)
    assert [await db.fetchval("SELECT status FROM purchase WHERE id=$1", i) for i in ids] == ["active", "refunded"]
    monkeypatch.setattr(money.MockPaymentProvider, "refund", real)
    async with db.tx() as conn:
        await purchases.expire(conn)
    assert await db.fetchval("SELECT status FROM purchase WHERE id=$1", ids[0]) == "refunded"


# --- Reminders ---

async def test_reminders_once_and_never_the_wrong_day(as_member):
    b = await make_booking(starts=5 * H)                      # booked today for today
    async with db.tx() as conn:
        await bookings.send_reminders(conn)
    assert (await row(b))["reminded_24h_at"] is None
    await db.execute("UPDATE booking SET created_at=now() - interval '5 days' WHERE id=$1", UUID(b))

    async def tick():
        async with db.tx() as conn:
            await bookings.send_reminders(conn)

    await asyncio.gather(tick(), tick(), tick())
    assert await db.fetchval("SELECT count(*) FROM notification WHERE booking_id=$1 AND kind='booking.reminder_day'", UUID(b)) == 2   # one each


# --- Conversation ---

async def test_unread_counts_and_long_conversations(as_member):
    b = await make_booking(starts=48 * H)
    asha, meera = as_member(ASHA), as_member(MEERA)
    await db.execute("INSERT INTO message (booking_id, sender_id, body) SELECT $1, $2, 'm' || n FROM generate_series(1, 250) n", UUID(b), UUID(MEERA))

    async def unread(c):
        return next(x["unread"] for x in await c("GET", "/bookings") if x["id"] == b)

    assert await unread(asha) == 250 and await unread(meera) == 0
    msgs = await asha("GET", f"/bookings/{b}/messages")
    assert msgs[-1]["body"] == "m250" and len(msgs) == 200      # the newest, not the first 200
    assert await unread(asha) == 0
    await meera("POST", f"/bookings/{b}/messages", {"body": "One more"})
    assert await unread(asha) == 1
    assert [m["body"] for m in await asha("GET", f"/bookings/{b}/messages?after={msgs[-1]['id']}")] == ["One more"]


async def test_review_once_only_after_completion(as_member):
    b = await make_booking(starts=-H)
    good = {k: 5 for k in ("overall", "expertise", "communication", "professionalism", "punctuality")}
    asha = as_member(ASHA)
    await asha("POST", f"/bookings/{b}/review", good, code="not_completed")
    await asha("POST", f"/bookings/{b}/complete")
    await asha("POST", f"/bookings/{b}/review", good)
    await asha("POST", f"/bookings/{b}/review", good, code="already_reviewed")
