"""Samaj Notices — public interface (docs/ParentApp/SAMAJ-NOTICES.md, migration 009).

Notices go BETWEEN Samajs. A Samaj is a chapter in governance.chapter. Whoever holds an
office-bearer role in a chapter (chapter_head, chapter_secretary: permission
`notices.send`) can send a notice on behalf of that Samaj to the office bearers of the
other Samajs. The national office (president, secretary, owner) sends on behalf of the
central committee. Ordinary members never send; a Samaj head shares a notice with the
Samaj's own members outside the app (WhatsApp), and that share is recorded.

Rules enforced here, not in the screens:
  * a person sends only on behalf of a Samaj they hold an office in;
  * the default audience is every Samaj's office bearers; the sending Samaj and the
    sender never receive their own notice;
  * a few notices per Samaj per day (settings), and never the same text twice from the
    same Samaj within the duplicate window;
  * every send, reminder and share is written to the audit log in the same transaction;
  * nobody's phone number or email is ever returned.
"""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.components.governance import interface as gov
from app.components.governance import roles as R
from app.config.settings import Settings
from app.errors import DomainError

log = logging.getLogger("identity.notices")

# Roles that make someone an office bearer of a Samaj (chapter scope).
SAMAJ_ROLES = tuple(k for k, r in R.ROLES.items() if r.scope_kind == "chapter")
_LIVE = "a.revoked_at IS NULL AND a.starts_at <= now() AND (a.ends_at IS NULL OR a.ends_at > now())"
CENTRAL = "central"  # how the API names "on behalf of the central committee"
_IST = timedelta(hours=5, minutes=30)


# --------------------------------------------------------------------------- who may send for whom


async def sender_options(db: AsyncSession, admin: gov.Admin) -> list[dict[str, Any]]:
    """The Samajs this person may send on behalf of: each chapter they hold an office in,
    and the central committee for national office."""
    options: list[dict[str, Any]] = []
    if not admin.can(R.NOTICES_SEND):
        return options
    if any(r["scope_kind"] == "platform" and R.NOTICES_SEND in R.ROLES[r["role"]].permissions for r in admin.roles if r["role"] in R.ROLES):
        options.append({"key": CENTRAL, "name": None})
    keys = sorted({r["scope_key"] for r in admin.roles if r["scope_kind"] == "chapter" and r["role"] in SAMAJ_ROLES})
    if keys:
        rows = await db.execute(
            text("SELECT key, name FROM governance.chapter WHERE key = ANY(:k) AND archived_at IS NULL ORDER BY name"), {"k": keys}
        )
        options.extend({"key": r.key, "name": r.name} for r in rows)
    return options


async def _require_sender(db: AsyncSession, admin: gov.Admin, as_samaj: str) -> str | None:
    """The chapter key the notice is sent for (None = central committee), or 403."""
    admin.require(R.NOTICES_SEND)
    allowed = {o["key"] for o in await sender_options(db, admin)}
    if as_samaj not in allowed:
        raise DomainError("admin_forbidden", "You can send notices only for a Samaj you hold an office in.", 403)
    return None if as_samaj == CENTRAL else as_samaj


# --------------------------------------------------------------------------- audience


def _clean_audience(chapters: list[str] | None, roles: list[str] | None) -> dict[str, list[str]]:
    chapters = sorted({c.strip() for c in (chapters or []) if c and c.strip()})[:200]
    roles = sorted({r for r in (roles or []) if r in SAMAJ_ROLES})
    return {"chapters": chapters, "roles": roles}


async def _resolve(db: AsyncSession, *, sender_id: UUID, sender_chapter: str | None, audience: dict[str, list[str]]) -> list[UUID]:
    """Active office bearers of the chosen Samajs (every Samaj when none is chosen), without
    the sending Samaj and without the sender."""
    where = [_LIVE, "a.scope_kind = 'chapter'", "a.role = ANY(:roles)", "m.status = 'active'", "a.member_id <> :sender",
             "c.archived_at IS NULL"]
    params: dict[str, Any] = {"roles": audience["roles"] or list(SAMAJ_ROLES), "sender": sender_id}
    if audience["chapters"]:
        where.append("a.scope_key = ANY(:chapters)")
        params["chapters"] = audience["chapters"]
    if sender_chapter:
        where.append("a.scope_key <> :own")
        params["own"] = sender_chapter
    rows = await db.execute(
        text(
            "SELECT DISTINCT a.member_id FROM governance.role_assignment a "
            "JOIN identity.member m ON m.id = a.member_id JOIN governance.chapter c ON c.key = a.scope_key "
            f"WHERE {' AND '.join(where)}"
        ),
        params,
    )
    return [r.member_id for r in rows]


async def audience_size(db: AsyncSession, admin: gov.Admin, *, as_samaj: str, chapters: list[str] | None, roles: list[str] | None) -> dict[str, Any]:
    sender_chapter = await _require_sender(db, admin, as_samaj)
    audience = _clean_audience(chapters, roles)
    people = await _resolve(db, sender_id=admin.member_id, sender_chapter=sender_chapter, audience=audience)
    samajs = await db.scalar(
        text(
            "SELECT count(DISTINCT a.scope_key) FROM governance.role_assignment a JOIN identity.member m ON m.id = a.member_id "
            f"WHERE {_LIVE} AND a.scope_kind = 'chapter' AND a.member_id = ANY(:people)"
        ),
        {"people": people},
    )
    return {"people": len(people), "samajs": int(samajs or 0)}


async def compose_context(db: AsyncSession, settings: Settings, admin: gov.Admin) -> dict[str, Any]:
    """What the compose screen needs: who you can send for, today's allowance per Samaj,
    and every Samaj with how many office bearers it has (names, never contact details)."""
    options = await sender_options(db, admin)
    for option in options:
        option["sent_today"] = await _sent_today(db, None if option["key"] == CENTRAL else option["key"])
    chapters = await db.execute(
        text(
            "SELECT c.key, c.name, c.kind, c.parent_key, "
            f"(SELECT count(DISTINCT a.member_id) FROM governance.role_assignment a WHERE {_LIVE} "
            "AND a.scope_kind = 'chapter' AND a.scope_key = c.key) AS bearers "
            "FROM governance.chapter c WHERE c.archived_at IS NULL ORDER BY c.name"
        )
    )
    return {
        "send_as": options,
        "daily_limit": settings.notices_daily_limit_per_samaj,
        "roles": list(SAMAJ_ROLES),
        "samajs": [
            {"key": c.key, "name": c.name, "kind": c.kind, "parent_key": c.parent_key, "office_bearers": int(c.bearers)}
            for c in chapters
        ],
    }


# --------------------------------------------------------------------------- send


def _norm(value: str | None, lo: int, hi: int, what: str) -> str:
    value = re.sub(r"[ \t]+", " ", (value or "").strip())
    if not lo <= len(value) <= hi:
        raise DomainError("validation_failed", f"The {what} must be {lo} to {hi} characters.", 422)
    return value


def _link(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    if len(value) > 300 or not (value.startswith("https://") or value.startswith("/")):
        raise DomainError("validation_failed", "A link must start with https://", 422)
    return value


def _text_hash(title: str, body: str) -> str:
    canonical = re.sub(r"\s+", " ", f"{title}\n{body}".lower()).strip()
    return hashlib.sha256(canonical.encode()).hexdigest()


def _today_start_utc() -> datetime:
    now_ist = datetime.now(UTC) + _IST
    return datetime(now_ist.year, now_ist.month, now_ist.day, tzinfo=UTC) - _IST


async def _sent_today(db: AsyncSession, sender_chapter: str | None) -> int:
    return int(
        await db.scalar(
            text("SELECT count(*) FROM governance.notice WHERE sender_chapter IS NOT DISTINCT FROM :c AND created_at >= :since"),
            {"c": sender_chapter, "since": _today_start_utc()},
        )
        or 0
    )


async def send(
    db: AsyncSession,
    settings: Settings,
    admin: gov.Admin,
    *,
    as_samaj: str,
    title: str,
    body: str,
    link: str | None,
    chapters: list[str] | None,
    roles: list[str] | None,
    ip: str,
) -> dict[str, Any]:
    sender_chapter = await _require_sender(db, admin, as_samaj)
    title = _norm(title, 3, 120, "title")
    body = _norm(body, 3, 2000, "message")
    link = _link(link)
    audience = _clean_audience(chapters, roles)

    # Serialise sends per Samaj so two people of one Samaj can't both slip under the limit.
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"notice:{sender_chapter or CENTRAL}"})
    if await _sent_today(db, sender_chapter) >= settings.notices_daily_limit_per_samaj:
        raise DomainError(
            "notice_daily_limit",
            f"Your Samaj has sent {settings.notices_daily_limit_per_samaj} notices today. Send again tomorrow.",
            429,
        )
    digest = _text_hash(title, body)
    window = datetime.now(UTC) - timedelta(minutes=settings.notices_duplicate_window_minutes)
    if await db.scalar(
        text(
            "SELECT 1 FROM governance.notice WHERE sender_chapter IS NOT DISTINCT FROM :c AND text_hash = :h AND created_at >= :since"
        ),
        {"c": sender_chapter, "h": digest, "since": window},
    ):
        raise DomainError("notice_duplicate", "Your Samaj sent this same notice a short while ago.", 409)

    people = await _resolve(db, sender_id=admin.member_id, sender_chapter=sender_chapter, audience=audience)
    if not people:
        raise DomainError("notice_no_audience", "No office bearers to send this to yet.", 422)

    import json

    notice_id = await db.scalar(
        text(
            "INSERT INTO governance.notice (sender_id, sender_chapter, title, body, link, audience, text_hash) "
            "VALUES (:s, :c, :t, :b, :l, CAST(:a AS jsonb), :h) RETURNING id"
        ),
        {"s": admin.member_id, "c": sender_chapter, "t": title, "b": body, "l": link, "a": json.dumps(audience), "h": digest},
    )
    await db.execute(
        text("INSERT INTO governance.notice_recipient (notice_id, member_id) SELECT :n, unnest(CAST(:people AS uuid[]))"),
        {"n": notice_id, "people": people},
    )
    await gov.audit(
        db,
        actor=admin.member_id,
        action="notice.sent",
        subject=str(notice_id),
        details={"sender_chapter": sender_chapter, "audience": audience, "recipients": len(people), "title": title},
        ip=ip,
    )
    outbound = await _deliver(db, settings, notice_id, people, kind="sent")
    return {"notice_id": str(notice_id), "recipients": len(people), "outbound": outbound}


# --------------------------------------------------------------------------- the message outside the app

_MESSAGE = {
    "sent": {
        "en": "{samaj} sent a Samaj notice on ForKhatri: \"{title}\". Open ForKhatri to read it: {url}",
        "hi": "{samaj} ने ForKhatri पर एक समाज सूचना भेजी है: \"{title}\"। पढ़ने के लिए ForKhatri खोलें: {url}",
        "te": "{samaj} ForKhatriలో సమాజ సమాచారం పంపింది: \"{title}\". చదవడానికి ForKhatri తెరవండి: {url}",
        "mr": "{samaj} यांनी ForKhatri वर समाज सूचना पाठवली आहे: \"{title}\". वाचण्यासाठी ForKhatri उघडा: {url}",
        "kn": "{samaj} ForKhatri ನಲ್ಲಿ ಸಮಾಜ ಸೂಚನೆ ಕಳುಹಿಸಿದೆ: \"{title}\". ಓದಲು ForKhatri ತೆರೆಯಿರಿ: {url}",
    },
    "reminder": {
        "en": "Reminder: {samaj} sent a Samaj notice you haven't read yet: \"{title}\". {url}",
        "hi": "याद दिलाना: {samaj} की समाज सूचना आपने अभी तक नहीं पढ़ी है: \"{title}\"। {url}",
        "te": "గుర్తుచేత: {samaj} పంపిన సమాజ సమాచారం మీరు ఇంకా చదవలేదు: \"{title}\". {url}",
        "mr": "आठवण: {samaj} यांची समाज सूचना तुम्ही अजून वाचलेली नाही: \"{title}\". {url}",
        "kn": "ನೆನಪು: {samaj} ಕಳುಹಿಸಿದ ಸಮಾಜ ಸೂಚನೆಯನ್ನು ನೀವು ಇನ್ನೂ ಓದಿಲ್ಲ: \"{title}\". {url}",
    },
}
_CENTRAL_NAME = {
    "en": "The ForKhatri central committee",
    "hi": "ForKhatri केंद्रीय समिति",
    "te": "ForKhatri కేంద్ర కమిటీ",
    "mr": "ForKhatri केंद्रीय समिती",
    "kn": "ForKhatri ಕೇಂದ್ರ ಸಮಿತಿ",
}


async def _deliver(db: AsyncSession, settings: Settings, notice_id: UUID, people: list[UUID], *, kind: str) -> dict[str, int]:
    """Sends the WhatsApp/SMS nudge through the shared messaging utility and records the
    outcome per person. The notice itself is always in the app (the bell); this only
    tells people it is there. Until a vendor is chosen the adapter is "disabled" and each
    row says not_configured."""
    from forkhatri_integrations import messaging

    sender = messaging.get_sender(
        settings.notices_outbound_channel, settings.notices_outbound_sender, allow_console=settings.environment != "production"
    )
    counts: dict[str, int] = {}
    if not people:
        return counts
    head = (
        await db.execute(
            text("SELECT n.title, c.name AS samaj FROM governance.notice n LEFT JOIN governance.chapter c ON c.key = n.sender_chapter WHERE n.id = :n"),
            {"n": notice_id},
        )
    ).one()
    rows = await db.execute(
        text("SELECT id, phone_e164, preferred_language FROM identity.member WHERE id = ANY(:people)"), {"people": people}
    )
    for row in rows:
        if not sender.available:
            status = "not_configured"
        elif not row.phone_e164:
            status = "no_phone"
        else:
            lang = row.preferred_language or "en"
            samaj = head.samaj or _CENTRAL_NAME.get(lang, _CENTRAL_NAME["en"])
            body = messaging.render(_MESSAGE, kind, lang, {"samaj": samaj, "title": head.title, "url": settings.entrance_url})
            result = await sender.send(
                messaging.OutboundMessage(
                    channel=settings.notices_outbound_channel,
                    to=row.phone_e164,
                    body=body,
                    language=lang,
                    link=settings.entrance_url,
                    idempotency_key=f"notice:{notice_id}:{row.id}:{kind}:{datetime.now(UTC):%Y%m%d%H}",
                )
            )
            status = "sent" if result.ok else "failed"
            if not result.ok:
                log.warning("notice %s nudge failed via %s: %s", notice_id, result.provider, result.error[:80])
        counts[status] = counts.get(status, 0) + 1
        await db.execute(
            text("UPDATE governance.notice_recipient SET outbound = :s WHERE notice_id = :n AND member_id = :m"),
            {"s": status, "n": notice_id, "m": row.id},
        )
    return counts


# --------------------------------------------------------------------------- sender's view


async def _visible_senders(db: AsyncSession, admin: gov.Admin) -> tuple[bool, list[str]]:
    options = await sender_options(db, admin)
    return any(o["key"] == CENTRAL for o in options), [o["key"] for o in options if o["key"] != CENTRAL]


async def sent_list(db: AsyncSession, admin: gov.Admin, *, limit: int = 30) -> list[dict[str, Any]]:
    """Notices sent on behalf of the Samajs this person sends for, with read counts."""
    central, chapters = await _visible_senders(db, admin)
    if not central and not chapters:
        return []
    rows = await db.execute(
        text(
            "SELECT n.id, n.title, n.created_at, n.sender_chapter, c.name AS samaj, m.display_name AS sender_name, "
            "count(r.member_id) AS recipients, count(r.read_at) AS read, count(r.forwarded_at) AS shared "
            "FROM governance.notice n JOIN identity.member m ON m.id = n.sender_id "
            "LEFT JOIN governance.chapter c ON c.key = n.sender_chapter "
            "LEFT JOIN governance.notice_recipient r ON r.notice_id = n.id "
            "WHERE (n.sender_chapter = ANY(:chapters) OR (:central AND n.sender_chapter IS NULL)) "
            "GROUP BY n.id, c.name, m.display_name ORDER BY n.created_at DESC LIMIT :limit"
        ),
        {"chapters": chapters, "central": central, "limit": min(max(limit, 1), 100)},
    )
    return [
        {
            "id": str(r.id),
            "title": r.title,
            "sent_at": gov._iso(r.created_at),
            "from_samaj": r.samaj,
            "sender_name": r.sender_name,
            "recipients": r.recipients,
            "read": r.read,
            "shared": r.shared,
        }
        for r in rows
    ]


async def _own_notice(db: AsyncSession, admin: gov.Admin, notice_id: UUID) -> Any:
    central, chapters = await _visible_senders(db, admin)
    row = (
        await db.execute(
            text(
                "SELECT n.*, c.name AS samaj, m.display_name AS sender_name FROM governance.notice n "
                "JOIN identity.member m ON m.id = n.sender_id LEFT JOIN governance.chapter c ON c.key = n.sender_chapter "
                "WHERE n.id = :n"
            ),
            {"n": notice_id},
        )
    ).first()
    if row is None or not ((row.sender_chapter is None and central) or row.sender_chapter in chapters):
        raise DomainError("notice_not_found", "No such notice.", 404)
    return row


async def sent_detail(db: AsyncSession, admin: gov.Admin, notice_id: UUID) -> dict[str, Any]:
    row = await _own_notice(db, admin, notice_id)
    people = await db.execute(
        text(
            "SELECT r.member_id, m.display_name, r.read_at, r.forwarded_at, r.reminded_at, r.outbound, "
            "(SELECT string_agg(DISTINCT c.name, ', ') FROM governance.role_assignment a JOIN governance.chapter c ON c.key = a.scope_key "
            f" WHERE a.member_id = r.member_id AND a.scope_kind = 'chapter' AND {_LIVE}) AS samaj "
            "FROM governance.notice_recipient r JOIN identity.member m ON m.id = r.member_id "
            "WHERE r.notice_id = :n ORDER BY (r.read_at IS NOT NULL), samaj NULLS LAST, m.display_name"
        ),
        {"n": notice_id},
    )
    recipients = [
        {
            "member_id": str(p.member_id),
            "name": p.display_name,
            "samaj": p.samaj,
            "read_at": gov._iso(p.read_at),
            "shared_at": gov._iso(p.forwarded_at),
            "reminded_at": gov._iso(p.reminded_at),
            "outbound": p.outbound,
        }
        for p in people
    ]
    return {
        "id": str(row.id),
        "title": row.title,
        "body": row.body,
        "link": row.link,
        "from_samaj": row.samaj,
        "sender_name": row.sender_name,
        "sent_at": gov._iso(row.created_at),
        "audience": row.audience,
        "recipients": recipients,
        "read": sum(1 for p in recipients if p["read_at"]),
        "last_reminded_at": max((p["reminded_at"] for p in recipients if p["reminded_at"]), default=None),
    }


async def remind(db: AsyncSession, settings: Settings, admin: gov.Admin, notice_id: UUID, *, ip: str) -> dict[str, Any]:
    await _own_notice(db, admin, notice_id)
    last = await db.scalar(text("SELECT max(reminded_at) FROM governance.notice_recipient WHERE notice_id = :n"), {"n": notice_id})
    if last and last > datetime.now(UTC) - timedelta(hours=settings.notices_remind_gap_hours):
        raise DomainError(
            "notice_reminded_recently", f"A reminder went out less than {settings.notices_remind_gap_hours} hours ago.", 429
        )
    unread = [
        r.member_id
        for r in await db.execute(
            text("SELECT member_id FROM governance.notice_recipient WHERE notice_id = :n AND read_at IS NULL"), {"n": notice_id}
        )
    ]
    if not unread:
        return {"reminded": 0, "outbound": {}}
    await db.execute(
        text("UPDATE governance.notice_recipient SET reminded_at = now() WHERE notice_id = :n AND read_at IS NULL"),
        {"n": notice_id},
    )
    await gov.audit(db, actor=admin.member_id, action="notice.reminded", subject=str(notice_id), details={"unread": len(unread)}, ip=ip)
    outbound = await _deliver(db, settings, notice_id, unread, kind="reminder")
    return {"reminded": len(unread), "outbound": outbound}


# --------------------------------------------------------------------------- recipient's view (the bell)


async def _heads_of(db: AsyncSession, member_id: UUID) -> list[str]:
    rows = await db.execute(
        text(
            "SELECT c.name FROM governance.role_assignment a JOIN governance.chapter c ON c.key = a.scope_key "
            f"WHERE a.member_id = :m AND a.scope_kind = 'chapter' AND a.role = 'chapter_head' AND {_LIVE} AND c.archived_at IS NULL"
        ),
        {"m": member_id},
    )
    return [r.name for r in rows]


async def inbox(db: AsyncSession, member_id: UUID, *, limit: int = 30) -> dict[str, Any]:
    rows = await db.execute(
        text(
            "SELECT n.id, n.title, n.body, n.link, n.created_at, c.name AS samaj, m.display_name AS sender_name, "
            "r.read_at, r.forwarded_at FROM governance.notice_recipient r "
            "JOIN governance.notice n ON n.id = r.notice_id JOIN identity.member m ON m.id = n.sender_id "
            "LEFT JOIN governance.chapter c ON c.key = n.sender_chapter "
            "WHERE r.member_id = :m ORDER BY n.created_at DESC LIMIT :limit"
        ),
        {"m": member_id, "limit": min(max(limit, 1), 100)},
    )
    heads = await _heads_of(db, member_id)
    items = [
        {
            "id": str(r.id),
            "title": r.title,
            "body": r.body,
            "link": r.link,
            "from_samaj": r.samaj,
            "sender_name": r.sender_name,
            "sent_at": gov._iso(r.created_at),
            "read_at": gov._iso(r.read_at),
            "shared_at": gov._iso(r.forwarded_at),
        }
        for r in rows
    ]
    return {"items": items, "unread": sum(1 for i in items if not i["read_at"]), "can_share": bool(heads), "my_samajs": heads}


async def unread_count(db: AsyncSession, member_id: UUID) -> int:
    return int(
        await db.scalar(
            text("SELECT count(*) FROM governance.notice_recipient WHERE member_id = :m AND read_at IS NULL"), {"m": member_id}
        )
        or 0
    )


async def mark_read(db: AsyncSession, member_id: UUID, notice_id: UUID) -> dict[str, Any]:
    result = await db.execute(
        text(
            "UPDATE governance.notice_recipient SET read_at = coalesce(read_at, now()) WHERE notice_id = :n AND member_id = :m"
        ),
        {"n": notice_id, "m": member_id},
    )
    if not result.rowcount:
        raise DomainError("notice_not_found", "No such notice.", 404)
    return {"status": "read"}


async def share(db: AsyncSession, member_id: UUID, notice_id: UUID, *, ip: str) -> dict[str, Any]:
    """A Samaj head passes a notice on to their own members (outside the app, by WhatsApp).
    Records that they did; the screen opens the share sheet with the notice text."""
    heads = await _heads_of(db, member_id)
    if not heads:
        raise DomainError("admin_forbidden", "Only a Samaj head can share notices with their members.", 403)
    result = await db.execute(
        text(
            "UPDATE governance.notice_recipient SET forwarded_at = coalesce(forwarded_at, now()), read_at = coalesce(read_at, now()) "
            "WHERE notice_id = :n AND member_id = :m"
        ),
        {"n": notice_id, "m": member_id},
    )
    if not result.rowcount:
        raise DomainError("notice_not_found", "No such notice.", 404)
    await gov.audit(db, actor=member_id, action="notice.shared", subject=str(notice_id), details={"samajs": heads}, ip=ip)
    return {"status": "shared"}
