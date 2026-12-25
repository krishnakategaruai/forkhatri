# [TR027] Submit a Review tied to a qualifying interaction (FR27).
# [TR028] Reputation display (FR28) — review rows for a listing.
# [TR029] Review dispute, hide, and removal via Trust & Safety only (FR29).
# Approach:
#  - Invites are issued by migration 005's `issue_invites()` the moment an
#    enquiry becomes Resolved/Closed with a message from both sides, or a
#    partnership goes Accepted -> Closed; qualification is re-derived from the
#    source rows in the DB, never trusted from the caller. Each party is
#    invited once (UNIQUE) and notified in their own language.
#  - POST /v1/reviews is rejected unless the caller holds an unused,
#    unexpired invite for that exact interaction (SP027: a foreign-row check,
#    not a flag). One review per party per interaction is the DB's UNIQUE,
#    caught in a savepoint so a double submit is a clean 409.
#  - TR003's wordlist check (`listings._content_flags`, reused — not copied)
#    runs before insert; a flagged comment is stored Hidden and raised as an
#    automated moderation case instead of publishing.
#  - A review's subject may answer once in public, or dispute (SP029): there is
#    no edit/hide operation for subjects at all. The
#    decision is made in the moderation queue (trust_safety.py).
#  - Anti-retaliation: Upwork's double-blind feedback, adapted — a review is
#    revealed to its subject (and counted publicly) only once the subject has
#    reviewed back or their own 30-day window has closed (`is_revealed()`).
# Reference (Upwork + WorkIndia lens): Upwork invites both parties when a
# contract ends, keeps feedback hidden until both submit or 14 days pass, so
# neither side can retaliate; WorkIndia has no interaction review for
# employers/candidates to copy. Vyapar keeps FR27's recommend + tags (no
# stars, DEC-001) and its 30-day window, adopting only the blind reveal.
# Traces to: FR27, FR28, FR29, TR027, TR028, TR029, SP027, SP028, SP029
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Literal

import asyncpg
from pydantic import BaseModel, Field

from app.config import get_settings
from app.errors import ApiError
from app.identity import AuthzContext
from app.notifications import notify_interaction_party, notify_member
from app.services.listings import _content_flags
from app.services.pagination import DEFAULT_LIMIT, MAX_LIMIT, Page, paginate
from app.services.profession_rules import verdict_for_listing


InteractionKind = Literal["enquiry", "partnership"]
DisputeReason = Literal["retaliation", "manipulation", "not_the_interaction", "abusive"]
THREAD_PATH = {"enquiry": "/enquiries/", "partnership": "/partnerships/"}


class ReviewContentOut(BaseModel):
    recommend: bool
    tags: list[str]
    comment: str | None


class ReviewInviteStatusOut(BaseModel):
    can_review: bool
    expires_at: str | None
    already_reviewed: bool
    review_state: str | None
    blocked_reason: str | None = None  # [Trust pack] "profession_rules": the council forbids public reviews
    tags_positive: list[str]
    tags_negative: list[str]
    # [After the work, 25 Dec 2026] Which side the other person was on decides the
    # words to choose from; `they_reviewed` is only a yes/no until both are open.
    subject_name: str | None = None
    subject_role: str | None = None  # worker | hirer | partner
    they_reviewed: bool = False
    revealed: bool = False
    my_review: ReviewContentOut | None = None
    their_review: ReviewContentOut | None = None


class ReviewCreatedOut(BaseModel):
    id: str
    state: str


class ListingReviewOut(BaseModel):
    id: str
    recommend: bool
    tags: list[str]
    comment: str | None
    created_at: str
    state: str
    author_first_name: str | None
    is_subject: bool
    is_author: bool
    disputed: bool
    subject_role: str | None = None  # worker | hirer | partner
    work_title: str | None = None    # the post it came from, when there was one
    reply: str | None = None
    replied_at: str | None = None
    can_reply: bool = False


class DisputeOut(BaseModel):
    state: str


def tags_for(role: str | None) -> tuple[list[str], list[str]]:
    s = get_settings()
    if role == "hirer":
        return s.review_tags_hirer_positive, s.review_tags_hirer_negative
    return s.review_tags_positive, s.review_tags_negative


async def issue_review_invites(conn: asyncpg.Connection, kind: str, interaction_id) -> int:
    """Called by enquiries.py / partnerships.py on the qualifying transition.
    Returns the number of NEW invites (0 if not qualifying or already issued)."""
    rows = await conn.fetch("SELECT * FROM vyapar_reviews.issue_invites($1, $2)", kind, interaction_id)
    for r in rows:
        await notify_interaction_party(
            conn, interaction_kind=kind, interaction_id=interaction_id, recipient=r["member_id"],
            template="reviewInvite", link=f"{THREAD_PATH[kind]}{interaction_id}",
            idempotency_key=f"review_invite:{kind}:{interaction_id}:{r['member_id']}",
        )
    return len(rows)


async def get_review_invite_status(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    interaction_kind: InteractionKind,
    interaction_id: str,
) -> ReviewInviteStatusOut:
    invite = await conn.fetchrow(
        "SELECT expires_at, used_at, subject_listing_id, subject_role FROM vyapar_reviews.review_invites WHERE interaction_kind = $1 AND interaction_id = $2 AND member_id = $3",
        interaction_kind, interaction_id, ctx.member_id,
    )
    # [Trust pack] an advocate or architect is never reviewed publicly
    blocked = (invite is not None and invite["subject_listing_id"] is not None
               and not (await verdict_for_listing(conn, invite["subject_listing_id"])).allow_public_reviews)
    review = await conn.fetchrow(
        "SELECT state, recommend, tags, comment FROM vyapar_reviews.reviews WHERE interaction_kind = $1 AND interaction_id = $2 AND author_id = $3",
        interaction_kind, interaction_id, ctx.member_id,
    )
    other = await conn.fetchrow("SELECT * FROM vyapar_reviews.review_context($1, $2)", interaction_kind, interaction_id)
    role = invite["subject_role"] if invite else None
    positive, negative = tags_for(role)
    return ReviewInviteStatusOut(
        can_review=invite is not None and invite["used_at"] is None and invite["expires_at"] > datetime.now(timezone.utc) and review is None
        and not blocked,
        blocked_reason="profession_rules" if blocked else None,
        expires_at=invite["expires_at"].isoformat() if invite else None,
        already_reviewed=review is not None,
        review_state=review["state"] if review else None,
        tags_positive=positive,
        tags_negative=negative,
        subject_name=other["subject_name"] if other else None,
        subject_role=role,
        they_reviewed=bool(other and other["they_reviewed"]),
        revealed=bool(other and other["revealed"]),
        my_review=ReviewContentOut(recommend=review["recommend"], tags=list(review["tags"]), comment=review["comment"]) if review else None,
        their_review=ReviewContentOut(recommend=other["their_recommend"], tags=list(other["their_tags"]), comment=other["their_comment"])
        if other and other["revealed"] and other["their_recommend"] is not None else None,
    )


class ReviewIn(BaseModel):
    interaction_kind: InteractionKind
    interaction_id: str
    recommend: bool
    tags: list[str] = Field(default_factory=list, max_length=3)
    comment: str | None = Field(default=None, max_length=500)


async def create_review(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    body: ReviewIn,
    idempotency_key: str | None = None,
) -> ReviewCreatedOut:
    endpoint = "POST /v1/reviews"
    if idempotency_key:
        cached = await conn.fetchval(
            "SELECT response_snapshot FROM vyapar_platform.idempotency_key WHERE member_id = $1 AND idempotency_key = $2 AND endpoint = $3",
            ctx.member_id, idempotency_key, endpoint,
        )
        if cached:
            return ReviewCreatedOut(**(json.loads(cached) if isinstance(cached, str) else cached))

    comment = (body.comment or "").strip() or None
    if comment is not None and len(comment) < 20:
        raise ApiError(422, "reviews.error.commentLength", lang)

    invite = await conn.fetchrow(
        """SELECT * FROM vyapar_reviews.review_invites
           WHERE interaction_kind = $1 AND interaction_id = $2 AND member_id = $3""",
        body.interaction_kind, body.interaction_id, ctx.member_id,
    )
    already = await conn.fetchval(
        "SELECT 1 FROM vyapar_reviews.reviews WHERE interaction_kind = $1 AND interaction_id = $2 AND author_id = $3",
        body.interaction_kind, body.interaction_id, ctx.member_id,
    )
    if already:
        raise ApiError(409, "reviews.error.alreadyReviewed", lang)
    if invite is None or invite["used_at"] is not None or invite["expires_at"] <= datetime.now(timezone.utc):
        raise ApiError(403, "reviews.error.noQualifyingInteraction", lang)
    if invite["subject_listing_id"] is not None and not (await verdict_for_listing(conn, invite["subject_listing_id"])).allow_public_reviews:
        raise ApiError(403, "reviews.error.notPermittedForProfession", lang, error_code="reviews_not_permitted_for_profession")

    positive, negative = tags_for(invite["subject_role"])
    if any(tag not in positive + negative for tag in body.tags) or len(set(body.tags)) != len(body.tags):
        raise ApiError(422, "reviews.error.invalidTag", lang)

    flag = _content_flags(comment or "", None, None) if comment else None
    state = "hidden" if flag else "published"
    try:
        async with conn.transaction():  # savepoint — a concurrent duplicate is a clean 409
            row = await conn.fetchrow(
                """INSERT INTO vyapar_reviews.reviews
                     (interaction_kind, interaction_id, author_id, subject_listing_id, subject_member_id, recommend, tags, comment, content_language, state)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) RETURNING id, state""",
                body.interaction_kind, body.interaction_id, ctx.member_id, invite["subject_listing_id"], invite["subject_member_id"],
                body.recommend, body.tags, comment, lang, state,
            )
    except asyncpg.UniqueViolationError:
        raise ApiError(409, "reviews.error.alreadyReviewed", lang)
    await conn.execute("UPDATE vyapar_reviews.review_invites SET used_at = now() WHERE id = $1", invite["id"])
    if flag:
        await conn.execute(
            "SELECT vyapar_trust_safety.raise_auto_flag('review', $1, $2, $3, 'medium')", row["id"], ctx.member_id, flag
        )

    if state == "published":
        # Knowing the other has written is the best reason to write; what they wrote stays hidden.
        waiting = await conn.fetchval(
            """SELECT NOT EXISTS (SELECT 1 FROM vyapar_reviews.reviews WHERE interaction_kind = $1 AND interaction_id = $2 AND author_id = $3)""",
            body.interaction_kind, body.interaction_id, invite["subject_member_id"])
        await notify_interaction_party(
            conn, interaction_kind=body.interaction_kind, interaction_id=body.interaction_id, recipient=invite["subject_member_id"],
            template="reviewWaiting" if waiting else "reviewsOpen", link=f"{THREAD_PATH[body.interaction_kind]}{body.interaction_id}",
            idempotency_key=f"review_written:{row['id']}",
        )

    result = {"id": str(row["id"]), "state": row["state"]}
    if idempotency_key:
        await conn.execute(
            """INSERT INTO vyapar_platform.idempotency_key (idempotency_key, endpoint, member_id, request_hash, status_code, response_snapshot)
               VALUES ($1, $2, $3, '', 201, $4::jsonb) ON CONFLICT (member_id, idempotency_key, endpoint) DO NOTHING""",
            idempotency_key, endpoint, ctx.member_id, json.dumps(result),
        )
    return ReviewCreatedOut(**result)


async def list_listing_reviews(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    listing_id: str,
) -> list[ListingReviewOut]:
    try:
        rows = await conn.fetch("SELECT * FROM vyapar_reviews.reviews_for_listing($1)", listing_id)
    except asyncpg.DataError:
        return []
    # [Trust pack] no public reviews on a profile whose council forbids them;
    # the two people in the review still see it.
    if rows and not (await verdict_for_listing(conn, listing_id)).allow_public_reviews:
        rows = [r for r in rows if r["is_subject"] or r["is_author"]]
    return [
        ListingReviewOut(
            id=str(r["id"]), recommend=r["recommend"], tags=list(r["tags"]), comment=r["comment"],
            created_at=r["created_at"].isoformat(), state=r["state"], author_first_name=r["author_first_name"],
            is_subject=r["is_subject"], is_author=r["is_author"], disputed=r["disputed"],
            subject_role=r["subject_role"], work_title=r["work_title"], reply=r["reply"],
            replied_at=r["replied_at"].isoformat() if r["replied_at"] else None,
            can_reply=r["is_subject"] and r["state"] == "published" and r["reply"] is None,
        )
        for r in rows
    ]


class ReplyIn(BaseModel):
    reply: str = Field(min_length=2, max_length=500)


class ReplyOut(BaseModel):
    reply: str


async def reply_to_review(conn: asyncpg.Connection, ctx: AuthzContext, lang: str, review_id: str, body: ReplyIn) -> ReplyOut:
    text = body.reply.strip()
    if len(text) < 2:
        raise ApiError(422, "reviews.error.replyLength", lang)
    if _content_flags(text, None, None):
        raise ApiError(422, "reviews.error.replyNotAllowed", lang, error_code="reply_not_allowed")
    try:
        async with conn.transaction():
            row = await conn.fetchrow("SELECT * FROM vyapar_reviews.reply_to_review($1, $2)", review_id, text)
    except asyncpg.DataError:
        raise ApiError(404, "reviews.error.reviewNotFound", lang)
    except asyncpg.RaiseError as exc:
        if "already_replied" in str(exc):
            raise ApiError(409, "reviews.error.alreadyReplied", lang)
        raise ApiError(403, "reviews.error.notSubject", lang)
    listing = await conn.fetchval(
        "SELECT id FROM vyapar_listings.listings WHERE owner_id = $1 AND state IN ('active_unverified','active_verified')", ctx.member_id)
    await notify_interaction_party(
        conn, interaction_kind=row["interaction_kind"], interaction_id=row["interaction_id"], recipient=row["author_id"], template="reviewReply",
        link=f"/listings/{listing}#reviews-title" if listing else f"{THREAD_PATH[row['interaction_kind']]}{row['interaction_id']}",
        idempotency_key=f"review_reply:{review_id}",
    )
    return ReplyOut(reply=text)


async def run_review_reminders(pool: asyncpg.Pool) -> int:
    """One reminder in the last week an invite is open. Taken and sent together, so a failure asks again next hour."""
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT set_config('vyapar.service_role', 'dispatcher', true)")
            await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", get_settings().dispatcher_operator_member_id)
            due = await conn.fetch("SELECT * FROM vyapar_reviews.take_review_reminders(200)")
            for d in due:
                await notify_member(conn, member_id=d["member_id"], template="reviewReminder", link=f"{THREAD_PATH[d['interaction_kind']]}{d['interaction_id']}",
                                    idempotency_key=f"review_reminder:{d['interaction_kind']}:{d['interaction_id']}:{d['member_id']}")
    return len(due)


class DisputeIn(BaseModel):
    reason: DisputeReason


async def dispute_review(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    review_id: str,
    body: DisputeIn,
) -> DisputeOut:
    try:
        async with conn.transaction():
            await conn.fetchval("SELECT vyapar_reviews.open_dispute($1, $2)", review_id, body.reason)
    except asyncpg.DataError:
        raise ApiError(404, "reviews.error.reviewNotFound", lang)
    except asyncpg.RaiseError as exc:
        message = str(exc)
        if "already_disputed" in message:
            raise ApiError(409, "reviews.error.alreadyDisputed", lang)
        if "not_disputable" in message:
            raise ApiError(400, "reviews.error.notDisputable", lang)
        raise ApiError(403, "reviews.error.notSubject", lang)
    return DisputeOut(state="disputed")


async def list_listing_reviews_page(
    conn: asyncpg.Connection,
    ctx: AuthzContext,
    lang: str,
    limit: int = DEFAULT_LIMIT,
    cursor: str | None = None, listing_id: str = "",
) -> Page[ListingReviewOut]:
    """[Refactor A] Cursor-paged `list_listing_reviews` — same rows, same order."""
    return paginate(await list_listing_reviews(conn, ctx, listing_id=listing_id), limit, cursor, lang)
