"""Booking lifecycle — one explicit state machine.

pending_payment -> confirmed -> in_progress -> completed
                 \\-> expired          \\-> cancelled_by_* / no_show_*
Refunds follow the cancellation policy snapshotted on the booking. Payouts
become eligible `payout_hold_hours` after completion, and wait while a dispute
is open.

A consultation counts as held only when the room shows it: both people in it
together (see `attendance`), or the person who paid saying it went ahead.

Every function that changes a booking locks its row first (`get(..., lock=True)`),
so two taps, two tabs or a tap and a webhook cannot refund or pay twice."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

import asyncpg

from app.components import audit, money, notifications
from app.errors import DomainError, forbidden, not_found

LIVE = ("pending_payment", "confirmed", "in_progress")
PENDING_TTL = timedelta(minutes=15)
ROOM_OPENS = timedelta(minutes=15)      # before the start
ROOM_CLOSES = timedelta(hours=2)        # after the end
MIN_TOGETHER = timedelta(minutes=5)     # both in the room this long: the consultation was held
SETTLE_AFTER = timedelta(hours=24)      # after the end, with nobody having closed it

log = logging.getLogger("counsel.bookings")


async def get(conn, booking_id: UUID, lock: bool = False) -> dict:
    b = await conn.fetchrow("SELECT * FROM booking WHERE id=$1" + (" FOR UPDATE" if lock else ""), booking_id)
    if not b:
        raise not_found("booking")
    return dict(b)


def participant(b: dict, member_id: UUID) -> str:
    if b["seeker_id"] == member_id:
        return "seeker"
    if b["provider_id"] == member_id:
        return "provider"
    raise forbidden("This booking is not yours.")


async def ensure_bookable(conn, service: dict, seeker_id: UUID, prepaid: bool = False) -> None:
    """Whether this person may take this consultation at all, whichever way they came
    (a listed time, a proposed time, a follow-up, a written question). The consultant must be
    approved now: a suspended or never-reviewed one cannot be booked through a saved link."""
    if service["provider_id"] == seeker_id:
        raise DomainError("own_service", "You cannot book your own service.")
    if await conn.fetchval("SELECT status FROM provider WHERE member_id=$1", service["provider_id"]) != "approved":
        raise DomainError("consultant_unavailable", "This consultant is not taking bookings right now.", 409)
    if service["status"] != "active" and not prepaid:
        raise DomainError("consultant_unavailable", "This consultation is not offered right now.", 409)
    if await conn.fetchval("SELECT 1 FROM block WHERE (member_id=$1 AND blocked_id=$2) OR (member_id=$2 AND blocked_id=$1)", seeker_id, service["provider_id"]):
        raise forbidden("This consultant is not available to you.")


async def create(conn, *, seeker_id: UUID, service: dict, starts_at: datetime, brief: str, seeker_tz: str, purchase: dict | None = None) -> dict:
    await ensure_bookable(conn, service, seeker_id, prepaid=purchase is not None)
    q = await money.quote(conn, service["price_minor"], service["currency"])
    if purchase:
        from app.components.purchases import session_share
        share = session_share(purchase)
        q = money.Quote(share["gross_minor"], share["platform_fee_minor"], 0, 0, share["provider_payable_minor"], purchase["currency"], q.platform_fee_percent)
    policy = await money.cancellation_policy(conn)
    ends_at = starts_at + timedelta(minutes=service["duration_min"])
    try:
        row = await conn.fetchrow(
            """
            INSERT INTO booking (service_id, provider_id, seeker_id, starts_at, ends_at, seeker_timezone, brief,
                                 service_title, duration_min, currency, gross_minor, platform_fee_minor, processing_fee_minor,
                                 tax_minor, provider_payable_minor, cancellation_policy, recording_allowed, formats, purchase_id)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19) RETURNING *
            """,
            service["id"], service["provider_id"], seeker_id, starts_at, ends_at, seeker_tz, brief,
            service["title"], service["duration_min"], q.currency, q.gross_minor, q.platform_fee_minor,
            q.processing_fee_minor, q.tax_minor, q.provider_payable_minor, policy, service["recording_allowed"], service["formats"],
            purchase["id"] if purchase else None,
        )
    except asyncpg.ExclusionViolationError:
        raise DomainError("slot_taken", "That time was just taken. Pick another slot.", 409) from None
    b = dict(row)
    if purchase:
        # Paid for with the package: confirmed now, no second payment.
        await conn.execute("UPDATE booking SET status='confirmed', updated_at=now() WHERE id=$1", b["id"])
        await money.ledger(conn, b["id"], "provider_payable", q.provider_payable_minor, q.currency, f"package {purchase['id']}")
        await _on_confirmed(conn, await get(conn, b["id"]))
        await audit.record(conn, seeker_id, "booking.created", "booking", b["id"], {"starts_at": starts_at.isoformat(), "package": str(purchase["id"])})
        return await get(conn, b["id"])
    pay = money.provider()
    intent = await pay.create_payment(b["id"], q.gross_minor, q.currency)
    await conn.execute(
        "INSERT INTO payment (booking_id, provider_name, external_ref, amount_minor, currency, status) VALUES ($1,$2,$3,$4,$5,'created')",
        b["id"], pay.name, intent.external_ref, q.gross_minor, q.currency,
    )
    b["checkout"] = {"external_ref": intent.external_ref, **intent.checkout}
    await audit.record(conn, seeker_id, "booking.created", "booking", b["id"], {"starts_at": starts_at.isoformat()})
    return b


async def confirm_payment(conn, *, booking_id: UUID, actor_id: UUID, proof: dict) -> dict:
    """Confirms a paid booking. When the money arrives after the held time was released, it is
    refunded in full and the booking comes back as `expired`: the caller must not say "booked"."""
    b = await get(conn, booking_id, lock=True)
    if b["seeker_id"] != actor_id:
        raise forbidden()
    p = await conn.fetchrow("SELECT * FROM payment WHERE booking_id=$1 ORDER BY created_at DESC LIMIT 1", booking_id)
    now = datetime.now(timezone.utc)
    if b["status"] == "pending_payment" and ((b["pay_by"] and b["pay_by"] < now) or b["starts_at"] < now):
        await conn.execute("UPDATE booking SET status='expired', updated_at=now() WHERE id=$1", booking_id)
        b["status"] = "expired"
    if b["status"] == "expired":
        await _refund_late_payment(conn, b, p, proof)
        return await get(conn, booking_id)
    if b["status"] != "pending_payment":
        return b
    ok = await money.provider().verify_payment(p["external_ref"], proof)
    if not ok:
        raise DomainError("payment_failed", "The payment did not go through.", 402)
    await conn.execute("UPDATE payment SET status='succeeded', updated_at=now() WHERE id=$1", p["id"])
    await conn.execute("UPDATE booking SET status='confirmed', updated_at=now() WHERE id=$1", booking_id)
    cur = b["currency"]
    await money.ledger(conn, booking_id, "gross", b["gross_minor"], cur)
    await money.ledger(conn, booking_id, "platform_fee", -b["platform_fee_minor"], cur)
    if b["processing_fee_minor"]:
        await money.ledger(conn, booking_id, "processing_fee", -b["processing_fee_minor"], cur)
    if b["tax_minor"]:
        await money.ledger(conn, booking_id, "tax", -b["tax_minor"], cur)
    await money.ledger(conn, booking_id, "provider_payable", b["provider_payable_minor"], cur)
    await _on_confirmed(conn, b)
    await audit.record(conn, actor_id, "payment.succeeded", "booking", booking_id, {"amount_minor": b["gross_minor"]})
    return await get(conn, booking_id)


async def _refund_late_payment(conn, b: dict, p, proof: dict) -> None:
    if not p or p["status"] not in ("created", "failed") or not await money.provider().verify_payment(p["external_ref"], proof):
        return
    await conn.execute("UPDATE payment SET status='succeeded', updated_at=now() WHERE id=$1", p["id"])
    await money.ledger(conn, b["id"], "gross", b["gross_minor"], b["currency"], "paid after the held time was released")
    refunded = await _refund(conn, b, 100, "paid after the held time was released")
    await notifications.notify(conn, b["seeker_id"], "payment.late_refunded", {"title": b["service_title"], "refund_minor": refunded}, b["id"])
    await audit.record(conn, b["seeker_id"], "payment.late_refunded", "booking", b["id"], {"amount_minor": refunded})


async def _on_confirmed(conn, b: dict) -> None:
    booking_id = b["id"]
    await conn.execute("INSERT INTO note (booking_id, owner_id, body) VALUES ($1, NULL, '') ON CONFLICT DO NOTHING", booking_id)
    await conn.execute("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1, NULL, 'system', 'booking_confirmed')", booking_id)
    await notifications.notify(conn, b["provider_id"], "booking.new", {"title": b["service_title"], "starts_at": b["starts_at"].isoformat()}, booking_id)
    await notifications.notify(conn, b["seeker_id"], "booking.confirmed", {"title": b["service_title"], "starts_at": b["starts_at"].isoformat()}, booking_id)


async def _refund(conn, b: dict, percent: int, note: str) -> int:
    """Refunds a share of the price, never more than what is left of the payment. The caller
    holds the booking lock. The consultant's payable shrinks by the refund."""
    amount = round(b["gross_minor"] * percent / 100)
    if amount <= 0:
        return 0
    if b["purchase_id"]:
        # A follow-up session was paid for with its package, so the money goes back from there.
        pu = await conn.fetchrow("SELECT * FROM purchase WHERE id=$1 FOR UPDATE", b["purchase_id"])
        amount = min(amount, b["gross_minor"] - b["refund_minor"], pu["gross_minor"] - pu["refund_minor"])
        if amount <= 0:
            return 0
        await money.provider().refund(pu["external_ref"], amount, f"{b['id']}-{b['refund_minor']}")
        await conn.execute("UPDATE purchase SET refund_minor=refund_minor+$2, updated_at=now() WHERE id=$1", pu["id"], amount)
    else:
        p = await conn.fetchrow("SELECT * FROM payment WHERE booking_id=$1 AND status IN ('succeeded','partially_refunded') ORDER BY created_at DESC LIMIT 1 FOR UPDATE", b["id"])
        if not p:
            return 0
        amount = min(amount, p["amount_minor"] - p["refunded_minor"])
        if amount <= 0:
            return 0
        await money.provider().refund(p["external_ref"], amount, f"{b['id']}-{p['refunded_minor']}")
        new_total = p["refunded_minor"] + amount
        await conn.execute("UPDATE payment SET refunded_minor=$2, status=$3, updated_at=now() WHERE id=$1",
                           p["id"], new_total, "refunded" if new_total >= p["amount_minor"] else "partially_refunded")
    await money.ledger(conn, b["id"], "refund", -amount, b["currency"], note)
    await conn.execute("UPDATE booking SET refund_minor = refund_minor + $2 WHERE id=$1", b["id"], amount)
    return amount


def _seeker_refund_percent(b: dict) -> int:
    """What cancelling now returns to the client. A booking that was moved never returns more
    than it would have at the moment of the move."""
    percent = money.refund_percent_for_seeker_cancel(b["cancellation_policy"], b["starts_at"])
    return percent if b["refund_cap_percent"] is None else min(percent, b["refund_cap_percent"])


async def movable_service(conn, b: dict, actor_id: UUID) -> dict:
    """The service to look for a new time in, once this person may move this booking: the client,
    once, until the room opens. The booking keeps the length it was sold with."""
    if participant(b, actor_id) != "seeker":
        raise forbidden("Only the client can move a booking.")
    if b["status"] != "confirmed" or datetime.now(timezone.utc) >= b["starts_at"] - ROOM_OPENS:
        raise DomainError("not_movable", "This booking can no longer be moved.", 409)
    if b["moved_at"]:
        raise DomainError("already_moved", "A booking can be moved once.", 409)
    service = dict(await conn.fetchrow("SELECT * FROM service WHERE id=$1", b["service_id"]))
    await ensure_bookable(conn, service, actor_id, prepaid=True)
    # A move is planned: it never lands on "available now".
    return {**service, "duration_min": b["duration_min"], "instant_allowed": False}


async def reschedule(conn, *, booking_id: UUID, actor_id: UUID, starts_at: datetime) -> dict:
    """Moves a paid booking to another free time. Nothing is charged and nothing is refunded."""
    from app.components import availability
    b = await get(conn, booking_id, lock=True)
    service = await movable_service(conn, b, actor_id)
    if starts_at == b["starts_at"]:
        raise DomainError("same_time", "That is the time you already have.", 422)
    if not await availability.is_free(conn, b["provider_id"], service, starts_at, moving=booking_id):
        raise DomainError("slot_unavailable", "That time is not available.", 409)
    try:
        # Reminders start again for the new time.
        await conn.execute(
            "UPDATE booking SET starts_at=$2, ends_at=$3, moved_at=now(), moved_from=starts_at, refund_cap_percent=$4, "
            "reminded_24h_at=NULL, reminded_15m_at=NULL, updated_at=now() WHERE id=$1",
            booking_id, starts_at, starts_at + timedelta(minutes=b["duration_min"]), _seeker_refund_percent(b))
    except asyncpg.ExclusionViolationError:
        raise DomainError("slot_taken", "That time was just taken. Pick another slot.", 409) from None
    await conn.execute("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1, NULL, 'system', 'rescheduled')", booking_id)
    await notifications.notify(conn, b["provider_id"], "booking.rescheduled",
                               {"title": b["service_title"], "starts_at": starts_at.isoformat(), "from": b["starts_at"].isoformat()}, booking_id)
    await audit.record(conn, actor_id, "booking.rescheduled", "booking", booking_id,
                       {"from": b["starts_at"].isoformat(), "to": starts_at.isoformat(), "refund_cap_percent": _seeker_refund_percent(b)})
    return await get(conn, booking_id)


async def cancel(conn, *, booking_id: UUID, actor_id: UUID, reason: str) -> dict:
    b = await get(conn, booking_id, lock=True)
    role = participant(b, actor_id)
    if b["status"] not in ("pending_payment", "confirmed"):
        raise DomainError("not_cancellable", "This booking can no longer be cancelled.", 409)
    policy = b["cancellation_policy"]
    if b["status"] == "pending_payment":
        percent = 0
        new_status = "expired"
    elif role == "seeker":
        percent = _seeker_refund_percent(b)
        new_status = "cancelled_by_seeker"
    else:
        percent = int(policy.get("provider_cancel_refund_percent", 100))
        new_status = "cancelled_by_provider"
    refunded = 0
    if b["purchase_id"] and b["status"] == "confirmed":
        # A package session: a full-refund cancellation gives the session back.
        if percent >= 100:
            from app.components.purchases import return_session
            await return_session(conn, b["purchase_id"])
    elif b["status"] == "confirmed":
        refunded = await _refund(conn, b, percent, f"{new_status}: {reason}")
    await conn.execute(
        # What a late cancellation keeps back belongs to the consultant who held the time.
        "UPDATE booking SET status=$2, cancel_reason=$3, cancelled_by=$4, cancelled_at=now(), updated_at=now(), "
        "payout_status=CASE WHEN $5 AND provider_payable_minor > refund_minor THEN 'eligible' ELSE payout_status END WHERE id=$1",
        booking_id, new_status, reason, actor_id, new_status == "cancelled_by_seeker" and percent < 100,
    )
    await conn.execute("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1, NULL, 'system', $2)", booking_id, new_status)
    other = b["provider_id"] if role == "seeker" else b["seeker_id"]
    if reason == "member_deleted":
        # The other person is told plainly that the member left, never who they were.
        await notifications.notify(conn, other, "booking.cancelled_deleted", {"title": b["service_title"], "refund_minor": refunded}, booking_id)
    else:
        await notifications.notify(conn, other, "booking.cancelled", {"title": b["service_title"], "by": role, "refund_minor": refunded}, booking_id)
    await audit.record(conn, actor_id, "booking.cancelled", "booking", booking_id, {"role": role, "refund_percent": percent, "refunded_minor": refunded, "reason": reason})
    return await get(conn, booking_id)


async def start(conn, booking_id: UUID) -> None:
    await conn.execute("UPDATE booking SET status='in_progress', updated_at=now() WHERE id=$1 AND status='confirmed'", booking_id)


async def attendance(conn, b: dict) -> dict:
    """Who was in the room, from its own join and leave records, counted only while the room
    is open for this booking. Returns seconds for each side and seconds together. A join
    with no recorded leave (a crash) is taken to last until the booked end."""
    opens, closes = b["starts_at"] - ROOM_OPENS, b["ends_at"] + ROOM_CLOSES
    now = datetime.now(timezone.utc)
    spans: dict[str, list[tuple[datetime, datetime]]] = {"seeker": [], "provider": []}
    depth = {"seeker": 0, "provider": 0}
    since: dict[str, datetime] = {}
    for e in await conn.fetch("SELECT member_id, kind, at FROM session_event WHERE booking_id=$1 AND kind IN ('joined','left') ORDER BY at, id", b["id"]):
        side = "seeker" if e["member_id"] == b["seeker_id"] else "provider"
        if e["kind"] == "joined":
            if depth[side] == 0:
                since[side] = e["at"]
            depth[side] += 1            # a second tab does not end the stay when it closes
        elif depth[side]:
            depth[side] -= 1
            if depth[side] == 0:
                spans[side].append((since[side], e["at"]))
    for side, d in depth.items():
        if d:
            spans[side].append((since[side], max(since[side] + timedelta(seconds=1), min(now, b["ends_at"]))))
    clipped = {side: [(max(x, opens), min(y, closes)) for x, y in v if min(y, closes) > max(x, opens)] for side, v in spans.items()}

    def total(v) -> int:
        return int(sum((y - x).total_seconds() for x, y in v))

    both = [(max(x1, x2), min(y1, y2)) for x1, y1 in clipped["seeker"] for x2, y2 in clipped["provider"] if min(y1, y2) > max(x1, x2)]
    return {"seeker_joined": bool(clipped["seeker"]), "provider_joined": bool(clipped["provider"]),
            "seeker_seconds": total(clipped["seeker"]), "provider_seconds": total(clipped["provider"]), "together_seconds": total(both)}


def was_held(att: dict) -> bool:
    return att["together_seconds"] >= MIN_TOGETHER.total_seconds()


async def _finish(conn, b: dict, actor_id: UUID | None) -> None:
    """Completed: the consultant is owed, both get the recap, the person who paid can review."""
    await conn.execute(
        "UPDATE booking SET status='completed', completed_at=now(), updated_at=now(), "
        "payout_status=CASE WHEN provider_payable_minor > refund_minor THEN 'eligible' ELSE 'none' END WHERE id=$1", b["id"])
    await conn.execute("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1, NULL, 'system', 'completed')", b["id"])
    await notifications.notify(conn, b["seeker_id"], "review.available", {"title": b["service_title"]}, b["id"])
    owed = b["provider_payable_minor"] - b["refund_minor"]
    if owed > 0:
        await notifications.notify(conn, b["provider_id"], "payout.eligible", {"amount_minor": owed}, b["id"])
    await audit.record(conn, actor_id, "booking.completed", "booking", b["id"])
    await build_recap(conn, b["id"])
    from app.components import badges
    await badges.refresh(conn, b["provider_id"])


async def complete(conn, *, booking_id: UUID, actor_id: UUID) -> dict:
    """The person who paid can always say it went ahead (once it has started). The consultant,
    who is paid by this, can close it only when the room shows they were both there."""
    b = await get(conn, booking_id, lock=True)
    role = participant(b, actor_id)
    if b["status"] == "completed":
        return b
    if b["status"] not in ("confirmed", "in_progress"):
        raise DomainError("not_completable", "This booking cannot be marked complete.", 409)
    if datetime.now(timezone.utc) < b["starts_at"]:
        raise DomainError("not_started", "This consultation has not started yet.", 409)
    if role == "provider" and not was_held(await attendance(conn, b)):
        raise DomainError("attendance_missing", "The room does not show you both there. Ask your client to mark it complete, or report a no-show.", 409)
    if role == "seeker":
        # Their word settles a review Counsel opened itself; a dispute a person opened stays open.
        await conn.execute("UPDATE dispute SET status='closed', resolution='confirmed_by_client', decided_at=now() WHERE booking_id=$1 AND status='open' AND opened_by IS NULL", booking_id)
    await _finish(conn, b, actor_id)
    return await get(conn, booking_id)


async def _record_no_show(conn, b: dict, new_status: str, actor_id: UUID | None) -> int:
    policy = b["cancellation_policy"]
    if new_status == "no_show_seeker":
        percent = int(policy.get("seeker_no_show_refund_percent", 0))
    else:
        percent = int(policy.get("provider_no_show_refund_percent", 100))
    refunded = 0
    if b["purchase_id"]:
        if percent >= 100 and not b["refund_minor"]:   # money already sent back: no session as well
            from app.components.purchases import return_session
            await return_session(conn, b["purchase_id"])
    else:
        refunded = await _refund(conn, b, percent, new_status)
    owed = new_status == "no_show_seeker"
    await conn.execute("UPDATE booking SET status=$2, updated_at=now(), "
                       "payout_status=CASE WHEN $3 AND provider_payable_minor > refund_minor THEN 'eligible' ELSE 'none' END WHERE id=$1", b["id"], new_status, owed)
    await conn.execute("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1, NULL, 'system', $2)", b["id"], new_status)
    for m in (b["seeker_id"], b["provider_id"]):
        if m != actor_id:
            await notifications.notify(conn, m, "booking.no_show", {"title": b["service_title"], "status": new_status, "refund_minor": refunded}, b["id"])
    await audit.record(conn, actor_id, "booking.no_show", "booking", b["id"], {"status": new_status, "refunded_minor": refunded})
    return refunded


async def no_show(conn, *, booking_id: UUID, actor_id: UUID) -> dict:
    """The person who waited reports that the other did not turn up. Checked against the room:
    you must have been there yourself, and the other person must not have been."""
    b = await get(conn, booking_id, lock=True)
    role = participant(b, actor_id)
    if b["status"] not in ("confirmed", "in_progress"):
        raise DomainError("not_applicable", "No-show can only be recorded for a confirmed booking.", 409)
    if datetime.now(timezone.utc) < b["starts_at"] + timedelta(minutes=10):
        raise DomainError("too_early", "Wait at least 10 minutes after the start time.", 409)
    other = "seeker" if role == "provider" else "provider"
    att = await attendance(conn, b)
    if att[f"{other}_joined"]:
        raise DomainError("other_attended", "They did join the room. If something went wrong, open a dispute instead.", 409)
    if not att[f"{role}_joined"]:
        raise DomainError("not_in_room", "Join the room first, so there is a record that you were there.", 409)
    await _record_no_show(conn, b, f"no_show_{other}", actor_id)
    return await get(conn, booking_id)


async def expire_stale(conn) -> int:
    """Pending bookings whose checkout was abandoned release the slot."""
    res = await conn.execute(
        "UPDATE booking SET status='expired', updated_at=now() WHERE status='pending_payment' "
        "AND ((pay_by IS NULL AND created_at < $1) OR pay_by < now() OR starts_at < now())", datetime.now(timezone.utc) - PENDING_TTL)
    return int(res.split()[-1])


async def auto_progress(conn) -> None:
    """Confirmed bookings whose time has come become in_progress."""
    await conn.execute("UPDATE booking SET status='in_progress', updated_at=now() WHERE status='confirmed' AND starts_at <= now()")


async def due_for_settling(conn) -> list[UUID]:
    """Ended a day ago, closed by nobody, and not already waiting for a reviewer."""
    return [r["id"] for r in await conn.fetch(
        "SELECT id FROM booking b WHERE status='in_progress' AND ends_at < $1 "
        "AND NOT EXISTS (SELECT 1 FROM dispute d WHERE d.booking_id=b.id AND d.status='open') ORDER BY ends_at LIMIT 100",
        datetime.now(timezone.utc) - SETTLE_AFTER)]


async def settle(conn, booking_id: UUID) -> str | None:
    """Closes a booking nobody closed, by what the room recorded:
    both there -> completed; only one there -> the other did not attend; otherwise a
    reviewer decides, and no money moves until they do."""
    b = await get(conn, booking_id, lock=True)
    if b["status"] != "in_progress" or await conn.fetchval("SELECT 1 FROM dispute WHERE booking_id=$1 AND status='open'", booking_id):
        return None
    att = await attendance(conn, b)
    if was_held(att):
        await _finish(conn, b, None)
        return "completed"
    if att["seeker_joined"] and not att["provider_joined"]:
        await _record_no_show(conn, b, "no_show_provider", None)
        return "no_show_provider"
    if att["provider_seconds"] >= MIN_TOGETHER.total_seconds() and not att["seeker_joined"]:
        await _record_no_show(conn, b, "no_show_seeker", None)
        return "no_show_seeker"
    await conn.execute("INSERT INTO dispute (booking_id, opened_by, reason) VALUES ($1, NULL, 'attendance_unclear')", booking_id)
    for m in (b["seeker_id"], b["provider_id"]):
        await notifications.notify(conn, m, "booking.attendance_review", {"title": b["service_title"]}, booking_id)
    await audit.record(conn, None, "dispute.opened", "booking", booking_id, {"reason": "attendance_unclear", **att})
    return "review"


async def settle_after_dispute(conn, booking_id: UUID, by_counsel: bool) -> None:
    """A reviewer has decided on a booking that was still open: close it to match."""
    b = await get(conn, booking_id, lock=True)
    if b["status"] == "in_progress" and b["ends_at"] < datetime.now(timezone.utc):
        if by_counsel and b["refund_minor"] >= b["gross_minor"]:
            await _record_no_show(conn, b, "no_show_provider", None)   # refunded already: nothing more is returned
        else:
            await _finish(conn, b, None)
    elif b["payout_status"] == "eligible" and b["provider_payable_minor"] <= b["refund_minor"]:
        await conn.execute("UPDATE booking SET payout_status='none', updated_at=now() WHERE id=$1", booking_id)


async def build_recap(conn, booking_id: UUID) -> str:
    """After-call recap (GrowthMentor-style, but private): the shared notes, the
    action items and the files, in one message both people keep. When AI is
    switched on, a short summary of the shared notes is added on top."""
    b = await get(conn, booking_id)
    note = (await conn.fetchval("SELECT body FROM note WHERE booking_id=$1 AND owner_id IS NULL", booking_id) or "").strip()
    actions = await conn.fetch("SELECT text, done FROM action_item WHERE booking_id=$1 ORDER BY created_at", booking_id)
    files = await conn.fetch("SELECT name FROM file WHERE booking_id=$1 AND deleted_at IS NULL ORDER BY created_at", booking_id)
    parts: list[str] = []
    from app.components import ai
    summary = await ai.summarise(note) if note else None
    if summary:
        parts.append("## Summary\n" + summary)
    if note:
        parts.append("## Notes\n" + note)
    if actions:
        parts.append("## Action items\n" + "\n".join(f"- [{'x' if a['done'] else ' '}] {a['text']}" for a in actions))
    if files:
        parts.append("## Files\n" + "\n".join(f"- {f['name']}" for f in files))
    recap = "\n\n".join(parts)
    if not recap:
        return ""
    await conn.execute("UPDATE booking SET recap=$2, recap_at=now() WHERE id=$1", booking_id, recap)
    await conn.execute("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1, NULL, 'system', 'recap_ready')", booking_id)
    for m in (b["seeker_id"], b["provider_id"]):
        await notifications.notify(conn, m, "booking.recap", {"title": b["service_title"]}, booking_id)
    return recap


async def send_reminders(conn) -> int:
    """Two reminders per confirmed booking: the day before and 15 minutes before
    (when the room opens). Marking and picking are one statement, so each is sent once
    even with several copies of the API running. Someone who books for this evening is
    not told "tomorrow"."""
    sent = 0
    for col, window, kind in (("reminded_24h_at", timedelta(hours=24), "booking.reminder_day"), ("reminded_15m_at", timedelta(minutes=15), "booking.reminder_now")):
        rows = await conn.fetch(
            f"UPDATE booking SET {col}=now() WHERE status='confirmed' AND {col} IS NULL AND starts_at > now() AND starts_at <= now() + $1::interval "
            f"AND ($2 OR created_at < starts_at - $1::interval) RETURNING id, seeker_id, provider_id, service_title, starts_at",
            window, kind == "booking.reminder_now")
        for r in rows:
            for m in (r["seeker_id"], r["provider_id"]):
                await notifications.notify(conn, m, kind, {"title": r["service_title"], "starts_at": r["starts_at"].isoformat()}, r["id"])
            sent += 1
    return sent


# --- Paying consultants ------------------------------------------------------------------

async def payable(conn, provider_id: UUID, lock: bool = False) -> list[dict]:
    """Everything owed and not yet paid: consultations (completed, client absent, or cancelled
    late) and answered questions. `ready` is False during the hold and while a dispute is open."""
    hold = timedelta(hours=int(await money.setting(conn, "payout_hold_hours", 24)))
    cutoff = datetime.now(timezone.utc) - hold
    tail = " FOR UPDATE" if lock else ""
    rows = await conn.fetch(
        "SELECT id, 'booking' AS kind, provider_payable_minor - refund_minor AS amt, currency, "
        "coalesce(completed_at, ends_at) < $2 AND NOT EXISTS (SELECT 1 FROM dispute d WHERE d.booking_id=booking.id AND d.status='open') AS ready "
        "FROM booking WHERE provider_id=$1 AND payout_status='eligible' ORDER BY id" + tail, provider_id, cutoff)
    questions = await conn.fetch(
        "SELECT id, 'purchase' AS kind, provider_payable_minor AS amt, currency, updated_at < $2 AS ready "
        "FROM purchase WHERE provider_id=$1 AND kind='question' AND payout_status='eligible' ORDER BY id" + tail, provider_id, cutoff)
    return [dict(r) for r in (*rows, *questions) if r["amt"] > 0]


async def request_payout(conn, provider_id: UUID) -> dict:
    method = await conn.fetchrow("SELECT * FROM payout_method WHERE provider_id=$1 FOR UPDATE", provider_id)
    if not method:
        raise DomainError("payout_method_required", "Add where you want to be paid first.", 409)
    items = [i for i in await payable(conn, provider_id, lock=True) if i["ready"]]
    if not items:
        raise DomainError("nothing_to_pay", "Nothing is ready for payout yet.", 409)
    cur = items[0]["currency"]
    items = [i for i in items if i["currency"] == cur]
    total = sum(i["amt"] for i in items)
    from app.components import privacy
    secret = privacy.decrypt(method["secret"])
    destination = {"method": "upi", "upi_id": secret, "name": method["holder_name"]} if method["kind"] == "upi" else {
        "method": "bank", "account": secret, "ifsc": method["ifsc"] or "", "name": method["holder_name"]}
    # The key names exactly what is being paid, and how many times it has failed before.
    tries = await conn.fetchval("SELECT count(*) FROM payout WHERE provider_id=$1 AND status='failed'", provider_id)
    key = hashlib.sha256("|".join([str(tries), *(f"{i['id']}:{i['amt']}" for i in items)]).encode()).hexdigest()[:32]
    res = await money.provider().create_payout(provider_id, total, cur, key, destination)
    payout_id = await conn.fetchval(
        "INSERT INTO payout (provider_id, amount_minor, currency, status, external_ref, paid_at) VALUES ($1,$2,$3,$4,$5,CASE WHEN $4='paid' THEN now() END) RETURNING id",
        provider_id, total, cur, "paid" if res.settled else "requested", res.external_ref)
    state = "paid" if res.settled else "processing"
    for i in items:
        await conn.execute(f"UPDATE {i['kind']} SET payout_status=$2, payout_id=$3 WHERE id=$1", i["id"], state, payout_id)
        await conn.execute(f"INSERT INTO ledger_entry ({i['kind']}_id, kind, amount_minor, currency, note) VALUES ($1,'payout',$2,$3,$4)", i["id"], -i["amt"], cur, str(payout_id))
    await audit.record(conn, provider_id, "payout.paid" if res.settled else "payout.requested", "payout", payout_id, {"amount_minor": total})
    return {"id": str(payout_id), "amount_minor": total, "currency": cur, "status": "paid" if res.settled else "requested"}


async def payout_result(conn, external_ref: str, succeeded: bool) -> bool:
    """The gateway says how a payout ended. A failed one puts the money back to be paid again."""
    po = await conn.fetchrow("SELECT * FROM payout WHERE external_ref=$1 FOR UPDATE", external_ref)
    if not po or po["status"] in ("failed", "paid" if succeeded else "failed"):
        return False
    await conn.execute("UPDATE payout SET status=$2, paid_at=CASE WHEN $2='paid' THEN now() END WHERE id=$1", po["id"], "paid" if succeeded else "failed")
    for table in ("booking", "purchase"):
        rows = await conn.fetch(f"UPDATE {table} SET payout_status=$2, payout_id=CASE WHEN $2='paid' THEN payout_id END WHERE payout_id=$1 RETURNING id",
                                po["id"], "paid" if succeeded else "eligible")
        if not succeeded:
            for r in rows:
                await conn.execute(f"INSERT INTO ledger_entry ({table}_id, kind, amount_minor, currency, note) "
                                   f"SELECT $1, 'adjustment', -amount_minor, currency, 'payout failed ' || note FROM ledger_entry WHERE {table}_id=$1 AND kind='payout' AND note=$2",
                                   r["id"], str(po["id"]))
    await notifications.notify(conn, po["provider_id"], "payout.paid" if succeeded else "payout.failed", {"amount_minor": po["amount_minor"]})
    await audit.record(conn, None, "payout.paid" if succeeded else "payout.failed", "payout", po["id"], {"amount_minor": po["amount_minor"]})
    return True
