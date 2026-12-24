"""Bookings from either side, the conversation attached to each booking,
reviews, disputes and reports."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app import db, identity
from app.components import audit, availability, bookings, limits, notifications, workspace
from app.components.timezones import TimeZone
from app.errors import DomainError, forbidden, not_found
from app.identity import Actor, current_actor

router = APIRouter(tags=["bookings"])


class BookingIn(BaseModel):
    service_id: UUID
    starts_at: datetime
    brief: str = Field(default="", max_length=1500)
    timezone: TimeZone = "Asia/Kolkata"


def _serialise(b: dict, names: dict[str, str], viewer: UUID) -> dict:
    d = {k: v for k, v in b.items() if k != "checkout"}
    d["provider_name"] = names.get(str(b["provider_id"]), "")
    d["seeker_name"] = names.get(str(b["seeker_id"]), "")
    d["role"] = "seeker" if b["seeker_id"] == viewer else "provider"
    if "checkout" in b:
        d["checkout"] = b["checkout"]
    return d


@router.post("/bookings", status_code=201, dependencies=[limits.member("book", 12, 600)])
async def create(body: BookingIn, actor: Actor = Depends(current_actor)):
    async with db.tx() as conn:
        svc = await conn.fetchrow("SELECT * FROM service WHERE id=$1 AND status='active'", body.service_id)
        if not svc:
            raise not_found("service")
        await bookings.ensure_bookable(conn, dict(svc), actor.member_id)
        starts = body.starts_at
        if starts.tzinfo is None:
            raise DomainError("timezone_required", "Send the start time with a time zone.", 422)
        if not await availability.is_free(conn, svc["provider_id"], dict(svc), starts):
            raise DomainError("slot_unavailable", "That time is not available.", 409)
        b = await bookings.create(conn, seeker_id=actor.member_id, service=dict(svc), starts_at=starts, brief=body.brief, seeker_tz=body.timezone)
    names = await identity.display_names([b["provider_id"], b["seeker_id"]])
    return _serialise(b, names, actor.member_id)


class PayIn(BaseModel):
    proof: dict = {}


@router.post("/bookings/{booking_id}/pay")
async def pay(booking_id: UUID, body: PayIn, actor: Actor = Depends(current_actor)):
    async with db.tx() as conn:
        b = await bookings.confirm_payment(conn, booking_id=booking_id, actor_id=actor.member_id, proof=body.proof)
    if b["status"] == "expired":   # said only after the refund above is saved
        raise DomainError("hold_expired", "That time was released before the payment arrived. Anything you paid is refunded.", 409)
    names = await identity.display_names([b["provider_id"], b["seeker_id"]])
    return _serialise(b, names, actor.member_id)


@router.get("/bookings")
async def list_mine(scope: Literal["upcoming", "past", "all"] = "all", role: Literal["any", "seeker", "provider"] = "any",
                    actor: Actor = Depends(current_actor)):
    where = {"upcoming": "AND (b.status IN ('confirmed','in_progress') OR (b.status='pending_payment' AND b.pay_by IS NOT NULL)) AND b.ends_at > now()",
             "past": "AND NOT (b.status IN ('pending_payment','confirmed','in_progress') AND b.ends_at > now())", "all": ""}[scope]
    who = {"any": "(b.seeker_id=$1 OR b.provider_id=$1)", "seeker": "b.seeker_id=$1", "provider": "b.provider_id=$1"}[role]
    rows = db.rows(await db.fetch(
        f"SELECT b.*, p.photo_url AS provider_photo, (b.recap IS NOT NULL AND b.recap <> '') AS has_recap FROM booking b "
        f"LEFT JOIN provider p ON p.member_id=b.provider_id WHERE {who} AND b.status <> 'expired' {where} "
        f"ORDER BY b.starts_at {'ASC' if scope == 'upcoming' else 'DESC'} LIMIT 100",
        actor.member_id))
    ids = {r["provider_id"] for r in rows} | {r["seeker_id"] for r in rows}
    names = await identity.display_names(list(ids))
    reviewed = {r["booking_id"] for r in await db.fetch("SELECT booking_id FROM review WHERE reviewer_id=$1", actor.member_id)}
    unread = {r["booking_id"]: r["n"] for r in await db.fetch(
        "SELECT m.booking_id, count(*) AS n FROM message m LEFT JOIN message_read mr ON mr.booking_id=m.booking_id AND mr.member_id=$1 "
        "WHERE m.booking_id = ANY($2::uuid[]) AND m.kind <> 'system' AND m.sender_id <> $1 AND m.id > coalesce(mr.last_message_id, 0) GROUP BY m.booking_id",
        actor.member_id, [r["id"] for r in rows])}
    out = []
    for r in rows:
        r.pop("recap", None)  # the list only needs to know a recap exists
        d = _serialise(r, names, actor.member_id)
        d["reviewed"] = r["id"] in reviewed
        d["unread"] = unread.get(r["id"], 0)
        out.append(d)
    return out


@router.get("/bookings/{booking_id}/timeline")
async def timeline(booking_id: UUID, actor: Actor = Depends(current_actor)):
    """What has happened on this booking, oldest first, from the rows that record it:
    the booking, payment and refund ledger, reminders, room joins, completion, recap,
    cancellation, no-show, review, dispute and payout. Nothing is inferred."""
    b = await bookings.get(db, booking_id)
    role = bookings.participant(b, actor.member_id)
    me = actor.member_id
    ev: list[dict] = []

    def add(kind: str, at, who: str | None = None, **params):
        if at:
            ev.append({"kind": kind, "at": at, "who": who, "params": params})

    def side(member_id) -> str | None:
        if member_id is None:
            return None
        return "you" if member_id == me else "other"

    tr = await db.fetchrow("SELECT created_at, decided_at FROM time_request WHERE booking_id=$1", booking_id)
    if tr:
        add("time_requested", tr["created_at"], side(b["seeker_id"]))
        add("time_accepted", tr["decided_at"], side(b["provider_id"]))
    elif b["created_at"] <= b["starts_at"]:  # sample rows loaded after the fact carry no booking moment
        add("booked_package" if b["purchase_id"] else "booked", b["created_at"], side(b["seeker_id"]))
    for a in await db.fetch("SELECT actor_id, action, detail, at FROM audit_log WHERE target_kind='booking' AND target_id=$1 "
                            "AND action IN ('payment.succeeded','booking.no_show','booking.rescheduled') ORDER BY at", str(booking_id)):
        if a["action"] == "payment.succeeded":
            add("paid", a["at"], side(a["actor_id"]), amount_minor=b["gross_minor"])
        elif a["action"] == "booking.rescheduled":
            add("rescheduled", a["at"], side(a["actor_id"]))
        else:
            add(b["status"] if b["status"].startswith("no_show") else "no_show", a["at"], side(a["actor_id"]))
    add("reminder_day", b.get("reminded_24h_at"))
    add("reminder_now", b.get("reminded_15m_at"))
    for j in await db.fetch("SELECT member_id, min(at) AS at FROM session_event WHERE booking_id=$1 AND kind='joined' GROUP BY member_id", booking_id):
        add("joined", j["at"], side(j["member_id"]))
    if b["status"] == "completed":
        add("completed", b["completed_at"])
    add("recap", b.get("recap_at"))
    if b["cancelled_at"]:
        add(b["status"] if b["status"].startswith("cancelled") else "cancelled", b["cancelled_at"], side(b["cancelled_by"]))
    for r in await db.fetch("SELECT amount_minor, created_at FROM ledger_entry WHERE booking_id=$1 AND kind='refund' ORDER BY created_at", booking_id):
        add("refunded", r["created_at"], amount_minor=-r["amount_minor"])
    rv = await db.fetchrow("SELECT overall, created_at FROM review WHERE booking_id=$1", booking_id)
    if rv:
        add("reviewed", rv["created_at"], side(b["seeker_id"]), overall=rv["overall"])
    for d in await db.fetch("SELECT opened_by, status, created_at, decided_at, refund_minor FROM dispute WHERE booking_id=$1 ORDER BY created_at", booking_id):
        add("dispute_opened" if d["opened_by"] else "attendance_review", d["created_at"], side(d["opened_by"]))
        if d["status"] != "open":
            add("dispute_decided", d["decided_at"], status=d["status"], amount_minor=d["refund_minor"])
    if role == "provider" and b["payout_id"]:
        paid = await db.fetchval("SELECT paid_at FROM payout WHERE id=$1 AND status='paid'", b["payout_id"])
        add("payout", paid, amount_minor=b["provider_payable_minor"] - b["refund_minor"])
    ev.sort(key=lambda e: e["at"])
    return {"events": ev, "currency": b["currency"]}


@router.get("/bookings/{booking_id}")
async def get_one(booking_id: UUID, actor: Actor = Depends(current_actor)):
    b = await bookings.get(db, booking_id)
    bookings.participant(b, actor.member_id)
    names = await identity.display_names([b["provider_id"], b["seeker_id"]])
    d = _serialise(b, names, actor.member_id)
    d["reviewed"] = bool(await db.fetchval("SELECT 1 FROM review WHERE booking_id=$1", booking_id))
    d["review"] = dict(r) if (r := await db.fetchrow("SELECT overall, expertise, communication, professionalism, punctuality, body FROM review WHERE booking_id=$1", booking_id)) else None
    d["dispute"] = dict(r) if (r := await db.fetchrow("SELECT id, status, reason, resolution, refund_minor, created_at, (opened_by IS NULL) AS by_counsel FROM dispute WHERE booking_id=$1 ORDER BY created_at DESC LIMIT 1", booking_id)) else None
    d["provider_photo"] = await db.fetchval("SELECT photo_url FROM provider WHERE member_id=$1", b["provider_id"])
    d["follow_ups"] = db.rows(await db.fetch(
        "SELECT id, sessions, price_minor, valid_days FROM package WHERE service_id=$1 AND active ORDER BY sessions", b["service_id"])) if b["status"] == "completed" and b["seeker_id"] == actor.member_id else []
    d["service_price_minor"] = await db.fetchval("SELECT price_minor FROM service WHERE id=$1", b["service_id"])
    return d


class Reason(BaseModel):
    reason: str = Field(default="", max_length=500)


@router.post("/bookings/{booking_id}/cancel")
async def cancel(booking_id: UUID, body: Reason, actor: Actor = Depends(current_actor)):
    async with db.tx() as conn:
        b = await bookings.cancel(conn, booking_id=booking_id, actor_id=actor.member_id, reason=body.reason)
    await workspace.broadcast(booking_id, {"type": "booking", "status": b["status"]})
    return {"status": b["status"], "refund_minor": b["refund_minor"]}


@router.get("/bookings/{booking_id}/slots")
async def move_slots(booking_id: UUID, actor: Actor = Depends(current_actor)):
    """The times this booking can be moved to in the next 30 days."""
    b = await bookings.get(db, booking_id)
    async with db.tx() as conn:
        service = await bookings.movable_service(conn, b, actor.member_id)
        found = await availability.slots(conn, b["provider_id"], service, datetime.now(timezone.utc).date(), 30, moving=booking_id)
    return {"slots": [s for s in found if s != b["starts_at"]]}


class MoveIn(BaseModel):
    starts_at: datetime


@router.post("/bookings/{booking_id}/reschedule", dependencies=[limits.member("book", 12, 600)])
async def reschedule(booking_id: UUID, body: MoveIn, actor: Actor = Depends(current_actor)):
    if body.starts_at.tzinfo is None:
        raise DomainError("timezone_required", "Send the start time with a time zone.", 422)
    async with db.tx() as conn:
        b = await bookings.reschedule(conn, booking_id=booking_id, actor_id=actor.member_id, starts_at=body.starts_at)
    await workspace.broadcast(booking_id, {"type": "booking", "status": b["status"]})
    return {"status": b["status"], "starts_at": b["starts_at"]}


@router.post("/bookings/{booking_id}/complete")
async def complete(booking_id: UUID, actor: Actor = Depends(current_actor)):
    async with db.tx() as conn:
        b = await bookings.complete(conn, booking_id=booking_id, actor_id=actor.member_id)
    await workspace.broadcast(booking_id, {"type": "booking", "status": b["status"]})
    return {"status": b["status"]}


@router.post("/bookings/{booking_id}/no-show")
async def no_show(booking_id: UUID, actor: Actor = Depends(current_actor)):
    async with db.tx() as conn:
        b = await bookings.no_show(conn, booking_id=booking_id, actor_id=actor.member_id)
    await workspace.broadcast(booking_id, {"type": "booking", "status": b["status"]})
    return {"status": b["status"], "refund_minor": b["refund_minor"]}


# --- Conversation (pre- and post-booking, same thread) ----------------------------------

@router.get("/bookings/{booking_id}/messages")
async def messages(booking_id: UUID, after: int = 0, actor: Actor = Depends(current_actor)):
    """The newest 200 messages, oldest first (with `after`, only those that came later).
    Reading the conversation marks it read."""
    b = await bookings.get(db, booking_id)
    bookings.participant(b, actor.member_id)
    rows = db.rows(await db.fetch(
        "SELECT * FROM (SELECT id, sender_id, kind, body, file_id, created_at FROM message WHERE booking_id=$1 AND id > $2 ORDER BY id DESC LIMIT 200) m ORDER BY id", booking_id, after))
    if rows:
        await db.execute("INSERT INTO message_read (booking_id, member_id, last_message_id) VALUES ($1,$2,$3) ON CONFLICT (booking_id, member_id) "
                         "DO UPDATE SET last_message_id = greatest(message_read.last_message_id, EXCLUDED.last_message_id)", booking_id, actor.member_id, rows[-1]["id"])
    return rows


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


@router.post("/bookings/{booking_id}/messages", status_code=201, dependencies=[limits.member("message", 40, 60)])
async def send_message(booking_id: UUID, body: MessageIn, actor: Actor = Depends(current_actor)):
    b = await bookings.get(db, booking_id)
    role = bookings.participant(b, actor.member_id)
    if b["status"] in ("expired",):
        raise DomainError("closed", "This conversation is closed.", 409)
    async with db.tx() as conn:
        row = await conn.fetchrow("INSERT INTO message (booking_id, sender_id, kind, body) VALUES ($1,$2,'chat',$3) RETURNING id, sender_id, kind, body, file_id, created_at", booking_id, actor.member_id, body.body)
        other = b["provider_id"] if role == "seeker" else b["seeker_id"]
        if not workspace.peek(booking_id).sockets.get(str(other)):
            await notifications.notify(conn, other, "message.new", {"title": b["service_title"], "from": actor.display_name}, booking_id)
    msg = dict(row)
    await workspace.broadcast(booking_id, {"type": "chat", "message": msg})
    return msg


# --- Review ----------------------------------------------------------------------------

class ReviewIn(BaseModel):
    overall: int = Field(ge=1, le=5)
    expertise: int = Field(ge=1, le=5)
    communication: int = Field(ge=1, le=5)
    professionalism: int = Field(ge=1, le=5)
    punctuality: int = Field(ge=1, le=5)
    body: str = Field(default="", max_length=1500)


@router.post("/bookings/{booking_id}/review", status_code=201)
async def review(booking_id: UUID, body: ReviewIn, actor: Actor = Depends(current_actor)):
    b = await bookings.get(db, booking_id)
    if b["seeker_id"] != actor.member_id:
        raise forbidden("Only the person who booked can review.")
    if b["status"] != "completed":
        raise DomainError("not_completed", "Reviews open after the consultation is completed.", 409)
    async with db.tx() as conn:
        try:
            await conn.execute(
                "INSERT INTO review (booking_id, provider_id, reviewer_id, overall, expertise, communication, professionalism, punctuality, body) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
                booking_id, b["provider_id"], actor.member_id, body.overall, body.expertise, body.communication, body.professionalism, body.punctuality, body.body)
        except asyncpg.UniqueViolationError:
            raise DomainError("already_reviewed", "You already reviewed this consultation.", 409) from None
        await notifications.notify(conn, b["provider_id"], "review.received", {"overall": body.overall, "title": b["service_title"]}, booking_id)
        from app.components import badges
        await badges.refresh(conn, b["provider_id"])
    return {"ok": True}


# --- Dispute & report ----------------------------------------------------------------------

@router.post("/bookings/{booking_id}/dispute", status_code=201, dependencies=[limits.member("dispute", 6, 3600)])
async def dispute(booking_id: UUID, body: Reason, actor: Actor = Depends(current_actor)):
    async with db.tx() as conn:
        b = await bookings.get(conn, booking_id, lock=True)
        bookings.participant(b, actor.member_id)
        if b["status"] in ("pending_payment", "expired"):
            raise DomainError("not_disputable", "Nothing to dispute yet.", 409)
        # Counsel's own attendance review becomes this person's dispute, with their words.
        taken = await conn.fetchval("UPDATE dispute SET opened_by=$2, reason=$3 WHERE booking_id=$1 AND status='open' AND opened_by IS NULL RETURNING id",
                                    booking_id, actor.member_id, body.reason or "unspecified")
        if taken:
            await audit.record(conn, actor.member_id, "dispute.opened", "booking", booking_id)
            return {"id": str(taken)}
        if await conn.fetchval("SELECT 1 FROM dispute WHERE booking_id=$1 AND status='open'", booking_id):
            raise DomainError("dispute_open", "A dispute is already open.", 409)
        row = await conn.fetchrow("INSERT INTO dispute (booking_id, opened_by, reason) VALUES ($1,$2,$3) RETURNING id", booking_id, actor.member_id, body.reason or "unspecified")
        await audit.record(conn, actor.member_id, "dispute.opened", "booking", booking_id)
    return {"id": str(row["id"])}


class ReportIn(BaseModel):
    target_kind: Literal["provider", "service", "booking", "message", "member"]
    target_id: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=80)
    detail: str = Field(default="", max_length=1000)


@router.post("/reports", status_code=201, dependencies=[limits.member("report", 10, 3600)])
async def report(body: ReportIn, actor: Actor = Depends(current_actor)):
    row = await db.fetchrow("INSERT INTO report (reporter_id, target_kind, target_id, reason, detail) VALUES ($1,$2,$3,$4,$5) RETURNING id",
                            actor.member_id, body.target_kind, body.target_id, body.reason, body.detail)
    return {"id": str(row["id"])}
