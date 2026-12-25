"""Profile & Completeness — public interface.

`/MODULE-ARCHITECTURE-STANDARD.md` §3: this is the only way other components
reach profile state.

Implements:
  * FR001 / TR001 — existence-tier profile creation.

Security findings this module implements as code:
  * SP001 — `account_id` is resolved server-side from the caller's already-
    authenticated session (`api/deps.py`'s `AuthenticatedAccount`), never
    accepted as a client-supplied field.
  * TR041/DEC-V1-005 — marriageable-age gate, read from
    `config/thresholds.py`'s versioned setting, never a literal here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy import delete, event, func, insert, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.components.profile import horoscope_fields, storage
from app.components.profile.models import (
    FieldState,
    MediaType,
    MediaUploadStatus,
    Profile,
    ProfileAttribute,
    ProfileMedia,
)
from app.config.profile_schema import CATEGORY_KEYS, PRIVATE_KEYS
from app.config.profile_tiers import (
    DISCOVERABILITY_TIER_ATTRIBUTES,
    DISCOVERABILITY_TIER_PARTNER_PREFERENCE_ANY_OF,
    ENHANCED_MATCHING_CATEGORIES,
)
from app.config.thresholds import MARRIAGEABLE_AGE_DEFAULT_YEARS, MARRIAGEABLE_AGE_YEARS
from app.events import bus

__all__ = [
    "MAX_PHOTOS",
    "AlreadyExists",
    "HandledBy",
    "handled_by",
    "CompletenessReport",
    "LastPhotoRequired",
    "MissingRequiredFields",
    "PhotoLimitReached",
    "PhotoNotFound",
    "PhotoOrderMismatch",
    "PhotoSummary",
    "ProfileView",
    "ProfileNotFound",
    "TooYoung",
    "UnknownAttributes",
    "ProfileLensData",
    "lens_data",
    "resolve_account_id",
    "add_photo",
    "completeness",
    "create_profile",
    "delete_photo",
    "get_all_attribute_values",
    "get_all_attributes",
    "list_own_photos",
    "MemberProfile",
    "get_member_profile",
    "save_member_profile",
    "set_member_photo",
    "member_photo_refs",
    "reorder_photos",
    "resolve_photo_url",
    "set_primary_photo",
    "get_category",
    "get_own_profile",
    "is_discoverable",
    "lookup_account_by_profile_id",
    "lookup_profile_id_by_account",
    "media_path_for_viewer",
    "update_category",
    "delete_voice_intro",
    "public_biodata",
    "save_voice_intro",
    "voice_intro_url",
    "view_profile",
    "view_profile_full",
]


class MissingRequiredFields(Exception):
    """[FR001 failure outcome] Raised with the exact missing fields, never a
    generic failure — TR001/SP001 both require field-level errors."""

    def __init__(self, fields: list[str]) -> None:
        super().__init__(f"missing required fields: {fields}")
        self.fields = fields


class TooYoung(Exception):
    """[TR041/DEC-V1-005] The candidate is below the gender-specific
    marriageable-age threshold. Carries the threshold actually applied, so the
    caller can render FR041's "plain language, not a raw date-range error"
    requirement without re-deriving the number."""

    def __init__(self, required_years: int) -> None:
        super().__init__(f"below the {required_years}-year marriageable-age threshold")
        self.required_years = required_years


class AlreadyExists(Exception):
    """One profile per account (the DB's own UNIQUE constraint) — surfaced as
    a named exception rather than a raw integrity error reaching the caller."""


class ProfileNotFound(Exception):
    """[FR002/FR005] Raised by every non-creation profile operation when the
    caller has no saved profile yet — FR001 must run first."""


class UnknownAttributes(Exception):
    """[Contract §3] A PATCH named a category, or keys within it, that the
    profile vocabulary (`config/profile_schema.CATEGORY_KEYS`) does not know.
    Carries them so the caller can render exactly which."""

    def __init__(self, category: str, keys: list[str]) -> None:
        super().__init__(f"unknown attributes in {category}: {keys}")
        self.category = category
        self.keys = keys


@dataclass(frozen=True, slots=True)
class ProfileSummary:
    id: UUID
    name: str
    date_of_birth: date
    gender: str
    city_locality: str
    photo_url: str | None


def _age_years(dob: date, today: date) -> int:
    years = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


def _required_age(gender: str) -> int:
    return MARRIAGEABLE_AGE_YEARS.get(gender, MARRIAGEABLE_AGE_DEFAULT_YEARS)


async def create_profile(
    session: AsyncSession,
    *,
    account_id: UUID,
    name: str,
    date_of_birth: date,
    gender: str,
    city_locality: str,
    photo: UploadFile,
    looking_for: str,
    first_details: dict[tuple[str, str], str] | None = None,
) -> ProfileSummary:
    """[FR001/TR001] Create the existence-tier profile row plus its one
    required photo, in one transaction, publishing `ProfileCreated`.

    `first_details` are the discoverability-tier answers the wizard collects
    (education, occupation, marital status, relocation): a profile made with
    them is searchable from the first minute instead of silently invisible.

    Raises `MissingRequiredFields`, `TooYoung`, or `AlreadyExists` — never a
    generic failure (SP001's own validation-failure-rate threshold).
    """
    missing = [
        field_name
        for field_name, value in (
            ("name", name),
            ("date_of_birth", date_of_birth),
            ("gender", gender),
            ("city_locality", city_locality),
        )
        if not value
    ]
    if looking_for not in LOOKING_FOR_OPTIONS:
        missing.append("looking_for")
    if missing:
        raise MissingRequiredFields(missing)

    required_years = _required_age(gender)
    if _age_years(date_of_birth, date.today()) < required_years:
        raise TooYoung(required_years)

    existing = (
        await session.execute(select(Profile.id).where(Profile.account_id == account_id))
    ).scalar_one_or_none()
    if existing is not None:
        raise AlreadyExists

    profile_id = uuid4()
    try:
        # No RETURNING — same RLS-under-INSERT reasoning as Identity Bridge's
        # account creation (`MODULE-ARCHITECTURE-STANDARD.md` §4's third RLS
        # failure mode): `profile_owner_or_granted`'s SELECT half depends on
        # `mangaly.authz_context`, which for a brand-new row resolves through
        # `is_self(account_id)` — already bindable here since the caller is
        # authenticated, but there is no reason to depend on RETURNING's extra
        # round trip when the id is already known application-side.
        await session.execute(
            insert(Profile).values(
                id=profile_id,
                account_id=account_id,
                name=name,
                date_of_birth=date_of_birth,
                gender=gender,
                city_locality=city_locality,
            )
        )
    except IntegrityError as exc:
        raise AlreadyExists from exc

    storage_ref = await storage.save_photo(profile_id, photo)
    await session.execute(
        insert(ProfileMedia).values(
            id=uuid4(),
            profile_id=profile_id,
            media_type=MediaType.PHOTO,
            storage_ref=storage_ref,
            is_primary=True,
            upload_status=MediaUploadStatus.COMPLETE,
        )
    )

    # Who the member is looking for is asked while creating the profile;
    # Discovery matches only people who are looking for each other.
    await session.execute(
        insert(ProfileAttribute).values(
            id=uuid4(),
            profile_id=profile_id,
            category="partner_preference",
            attribute_key="looking_for",
            state=FieldState.VALUE,
            value=looking_for,
        )
    )

    # A starting partner preference (age range around their own age, and
    # their own city) so a finished wizard is searchable at once; the
    # matchmaker screen shows these as "we started from your profile".
    own_age = _age_years(date_of_birth, date.today())
    seeded: dict[tuple[str, str], object] = {
        ("partner_preference", "age_range"): (
            {"min": own_age, "max": own_age + 5}
            if looking_for == "groom"
            else {"min": max(MARRIAGEABLE_AGE_DEFAULT_YEARS, own_age - 5), "max": own_age}
        ),
        ("partner_preference", "locality"): city_locality.split(",")[-1].strip() or city_locality,
    }
    for (category, key), value in {**seeded, **(first_details or {})}.items():
        await session.execute(
            insert(ProfileAttribute).values(
                id=uuid4(),
                profile_id=profile_id,
                category=category,
                attribute_key=key,
                state=FieldState.VALUE,
                value=value,
            )
        )

    # [TR001] "publishes a ProfileCreated domain event ... consumed by the
    # Audit Bridge for BR15" — same transaction as the insert (TR069's outbox rule).
    await bus.publish(
        session,
        schema="mangaly_profile",
        aggregate_id=profile_id,
        event_type="ProfileCreated",
        payload={"account_id": str(account_id), "profile_id": str(profile_id)},
    )

    # [FR021/FR026/FR027] Interim synchronous call — see
    # `discovery.interface.refresh_index()`'s own docstring for why this is
    # not an event-consumer yet (TR069's dispatcher does not exist).
    await _refresh_discovery_index(session, account_id=account_id)

    return ProfileSummary(
        id=profile_id,
        name=name,
        date_of_birth=date_of_birth,
        gender=gender,
        city_locality=city_locality,
        photo_url=storage.resolve_url(storage_ref),
    )


async def _refresh_discovery_index(session: AsyncSession, *, account_id: UUID) -> None:
    """Deferred import, not module-scope: `discovery.interface` itself calls
    back into this module's own public functions to build its snapshot, so a
    top-level `from app.components.discovery import interface` here would be
    a real circular import, not just a style preference."""
    from app.components.discovery import interface as discovery_module

    await discovery_module.refresh_index(session, account_id=account_id)


async def get_own_profile(session: AsyncSession, *, account_id: UUID) -> ProfileSummary | None:
    """The caller's own profile, or None if they have not created one yet."""
    row = (
        await session.execute(select(Profile).where(Profile.account_id == account_id))
    ).scalar_one_or_none()
    if row is None:
        return None

    media = (
        await session.execute(
            select(ProfileMedia.storage_ref)
            .where(ProfileMedia.profile_id == row.id, ProfileMedia.is_primary.is_(True))
            .limit(1)
        )
    ).scalar_one_or_none()

    return ProfileSummary(
        id=row.id,
        name=row.name,
        date_of_birth=row.date_of_birth,
        gender=row.gender,
        city_locality=row.city_locality,
        photo_url=storage.resolve_url(media) if media else None,
    )


MAX_PHOTOS = 6

# A voice introduction is one clip, replaced rather than collected.
VOICE_INTRO_MAX_SECONDS = 60

# "Looking for" answers, collected at profile creation.
LOOKING_FOR_OPTIONS = ("bride", "groom")


class PhotoLimitReached(Exception):
    """Already at `MAX_PHOTOS` — the same six-photo cap Hinge and Bumble use."""


class LastPhotoRequired(Exception):
    """DEC-V1-001's existence tier requires at least one photo, so the last
    remaining photo can be replaced but never removed outright."""


class PhotoNotFound(Exception):
    """No such photo on the caller's own profile."""


class PhotoOrderMismatch(Exception):
    """A reorder request did not list exactly the caller's current photos,
    once each."""


@dataclass(frozen=True, slots=True)
class PhotoSummary:
    id: UUID
    url: str
    is_primary: bool


async def _own_photo_rows(session: AsyncSession, profile_id: UUID) -> list:
    return list(
        (
            await session.execute(
                select(ProfileMedia.id, ProfileMedia.storage_ref, ProfileMedia.is_primary)
                .where(
                    ProfileMedia.profile_id == profile_id,
                    ProfileMedia.media_type == MediaType.PHOTO,
                    ProfileMedia.upload_status == MediaUploadStatus.COMPLETE,
                )
                .order_by(ProfileMedia.sort_order, text("created_at"))
            )
        ).all()
    )


async def list_own_photos(session: AsyncSession, *, account_id: UUID) -> list[PhotoSummary] | None:
    """The caller's own photos, main photo first, then oldest first. Self-only
    (`_own_profile_id`); other viewers keep reading only the primary photo
    through `get_own_profile()`/`view_profile()` under the same RLS."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        return None
    return [
        PhotoSummary(id=row.id, url=storage.resolve_url(row.storage_ref), is_primary=row.is_primary)
        for row in await _own_photo_rows(session, profile_id)
        if row.storage_ref
    ]


async def add_photo(session: AsyncSession, *, account_id: UUID, photo: UploadFile) -> PhotoSummary:
    """Add one photo. The first photo on a profile becomes the main one."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound
    count = (
        await session.execute(
            select(func.count())
            .select_from(ProfileMedia)
            .where(
                ProfileMedia.profile_id == profile_id,
                ProfileMedia.media_type == MediaType.PHOTO,
            )
        )
    ).scalar_one()
    if count >= MAX_PHOTOS:
        raise PhotoLimitReached

    storage_ref = await storage.save_photo(profile_id, photo)
    media_id = uuid4()
    is_primary = count == 0
    await session.execute(
        insert(ProfileMedia).values(
            id=media_id,
            profile_id=profile_id,
            media_type=MediaType.PHOTO,
            storage_ref=storage_ref,
            is_primary=is_primary,
            sort_order=count,
            upload_status=MediaUploadStatus.COMPLETE,
        )
    )
    await bus.publish(
        session,
        schema="mangaly_profile",
        aggregate_id=profile_id,
        event_type="ProfilePhotoAdded",
        payload={"profile_id": str(profile_id), "media_id": str(media_id)},
    )
    return PhotoSummary(id=media_id, url=storage.resolve_url(storage_ref), is_primary=is_primary)


def _delete_file_after_commit(session: AsyncSession, storage_ref: str | None) -> None:
    """[D17, 2026-10-06] Delete a removed or replaced photo's stored file, but
    only once the transaction that dropped its row has committed: a rolled-back
    removal keeps its file. Every upload gets its own uuid ref and no row copies
    another's ref, so the file belongs to that one row alone."""
    if not storage_ref:
        return
    sync = session.sync_session
    settled = False

    def on_commit(_session: object) -> None:
        nonlocal settled
        if not settled:
            settled = True
            storage.delete_stored_file(storage_ref)

    def on_rollback(_session: object) -> None:
        nonlocal settled
        settled = True

    event.listen(sync, "after_commit", on_commit, once=True)
    event.listen(sync, "after_rollback", on_rollback, once=True)


async def delete_photo(session: AsyncSession, *, account_id: UUID, media_id: UUID) -> None:
    """Remove a photo; if it was the main one, the oldest remaining photo is
    promoted. [D17] Its stored file is deleted once the removal commits."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound
    rows = await _own_photo_rows(session, profile_id)
    target = next((r for r in rows if r.id == media_id), None)
    if target is None:
        raise PhotoNotFound
    if len(rows) <= 1:
        raise LastPhotoRequired

    await session.execute(
        delete(ProfileMedia).where(
            ProfileMedia.id == media_id, ProfileMedia.profile_id == profile_id
        )
    )
    await _apply_photo_order(session, profile_id, [r.id for r in rows if r.id != media_id])
    await bus.publish(
        session,
        schema="mangaly_profile",
        aggregate_id=profile_id,
        event_type="ProfilePhotoRemoved",
        payload={"profile_id": str(profile_id), "media_id": str(media_id)},
    )
    _delete_file_after_commit(session, target.storage_ref)


async def set_primary_photo(session: AsyncSession, *, account_id: UUID, media_id: UUID) -> None:
    """Make one photo the main one — exactly one primary per profile."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound
    rows = await _own_photo_rows(session, profile_id)
    if not any(r.id == media_id for r in rows):
        raise PhotoNotFound

    await _apply_photo_order(
        session, profile_id, [media_id, *(r.id for r in rows if r.id != media_id)]
    )


async def _apply_photo_order(
    session: AsyncSession, profile_id: UUID, ordered_ids: list[UUID]
) -> None:
    """Write a full order; position 0 becomes the one primary photo, so
    "make main", "move to first" and "delete the main photo" all share one rule
    (the same one Hinge and Bumble use: the first photo is the main one)."""
    for position, media_id in enumerate(ordered_ids):
        await session.execute(
            update(ProfileMedia)
            .where(ProfileMedia.id == media_id, ProfileMedia.profile_id == profile_id)
            .values(sort_order=position, is_primary=position == 0)
        )


async def reorder_photos(
    session: AsyncSession, *, account_id: UUID, ordered_ids: list[UUID]
) -> None:
    """Person-chosen photo order from the grid's long-press drag."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound
    current = {r.id for r in await _own_photo_rows(session, profile_id)}
    if len(ordered_ids) != len(set(ordered_ids)) or set(ordered_ids) != current:
        raise PhotoOrderMismatch
    await _apply_photo_order(session, profile_id, ordered_ids)
    await bus.publish(
        session,
        schema="mangaly_profile",
        aggregate_id=profile_id,
        event_type="ProfilePhotosReordered",
        payload={"profile_id": str(profile_id), "order": [str(i) for i in ordered_ids]},
    )


async def view_profile(
    session: AsyncSession, *, viewer_account_id: UUID, target_account_id: UUID
) -> ProfileSummary | None:
    """[FR021] View any account's profile — `viewer_account_id` may differ
    from `target_account_id`, unlike `get_own_profile()`. RLS
    (`profile_owner_or_granted`) is the only real gate, but its
    `has_scope()` half reads `mangaly.authz_context`, a variable only
    `authorization.interface.resolve()` ever sets — found live, 2026-09-14,
    the exact same missing-chokepoint-call bug already found and fixed in
    Home Circle's `suggest()`/`write_note()`. Binding it here, once, keeps
    `get_own_profile()` itself a plain self-scoped read with no audit
    side effect for its many existing self-only call sites, while this
    function is the one used wherever the viewer and target can genuinely
    differ.
    """
    await _bind_viewer(session, viewer_account_id)
    return await get_own_profile(session, account_id=target_account_id)


async def _bind_viewer(session: AsyncSession, viewer_account_id: UUID) -> None:
    from app.components.authorization import interface as authz
    from app.components.authorization.context import Action

    await authz.resolve(
        session,
        subject_id=viewer_account_id,
        account_id=viewer_account_id,
        target_profile_id=None,
        action=Action.READ,
    )


@dataclass(frozen=True, slots=True)
class ProfileView:
    profile: ProfileSummary
    photos: list[PhotoSummary]
    attributes: dict[str, dict[str, object]]


# Partner preferences are private matching filters, never shown to anyone else.
# [DEC-V1-031] So are a member's own 1–10 matchmaker scales: the engine reads
# them, no other member ever does.
_PRIVATE_CATEGORIES = ("partner_preference", "self_scales")


async def public_biodata(session: AsyncSession, *, account_id: UUID) -> dict[str, dict]:
    """[DEC-V1-020, migration 027] The matrimonial facts a searchable candidate
    has filled in — what an Indian matrimony biodata leads with — readable by
    any signed-in member. Never the name, never phone or email, never a
    non-primary photo: identity still moves only when a connection is accepted
    (FR021). A declined or unset field is simply absent.

    Returns `{category: {attribute_key: value}}`; `{}` when the subject is not
    searchable, which a caller should treat as "nothing to show".
    """
    rows = await session.execute(
        text("SELECT * FROM mangaly_profile.public_biodata(:account_id)"),
        {"account_id": account_id},
    )
    biodata: dict[str, dict] = {}
    for row in rows:
        # [FR020] A person's partner preferences are their own matching
        # filters, never shown to anyone they are shown to — the same rule
        # `view_profile_full` applies.
        if row.category in _PRIVATE_CATEGORIES:
            continue
        biodata.setdefault(row.category, {})[row.attribute_key] = row.value
    return biodata


async def view_profile_full(
    session: AsyncSession, *, viewer_account_id: UUID, target_account_id: UUID
) -> ProfileView | None:
    """[FR020/FR021] Everything an authorized viewer may see, in one response,
    with no teaser shape or second unlock step. RLS decides who is authorized
    (self, or a `candidate_info` grantee); anyone else gets None."""
    await _bind_viewer(session, viewer_account_id)
    summary = await get_own_profile(session, account_id=target_account_id)
    if summary is None:
        return None

    photos = [
        PhotoSummary(id=row.id, url=storage.resolve_url(row.storage_ref), is_primary=row.is_primary)
        for row in await _own_photo_rows(session, summary.id)
    ]
    if viewer_account_id != target_account_id and len(photos) > 1:
        from app.components.connection import interface as connection

        # [FR046] Acceptance unlocks the main photo; the rest are "additional
        # photos", visible only while their owner shares them.
        if not await connection.has_active_share(
            session,
            owner_account_id=target_account_id,
            viewer_account_id=viewer_account_id,
            category="additional_photos",
        ):
            photos = photos[:1]
    rows = (
        await session.execute(
            select(
                ProfileAttribute.category, ProfileAttribute.attribute_key, ProfileAttribute.value
            ).where(
                ProfileAttribute.profile_id == summary.id,
                ProfileAttribute.state == FieldState.VALUE,
                ProfileAttribute.category.not_in(_PRIVATE_CATEGORIES),
            )
        )
    ).all()
    attributes: dict[str, dict[str, object]] = {}
    for category, key, value in rows:
        attributes.setdefault(category, {})[key] = value
    return ProfileView(profile=summary, photos=photos, attributes=attributes)


async def save_voice_intro(session: AsyncSession, *, account_id: UUID, clip: UploadFile) -> str:
    """[Product owner 2026-09-17] Record or replace the profile's spoken
    introduction. One clip per profile: a new recording replaces the old row,
    so there is never a list of takes to manage."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound

    storage_ref = await storage.save_voice(profile_id, clip)
    await session.execute(
        delete(ProfileMedia).where(
            ProfileMedia.profile_id == profile_id,
            ProfileMedia.media_type == MediaType.AUDIO,
        )
    )
    media_id = uuid4()
    await session.execute(
        insert(ProfileMedia).values(
            id=media_id,
            profile_id=profile_id,
            media_type=MediaType.AUDIO,
            storage_ref=storage_ref,
            is_primary=False,
            sort_order=0,
            upload_status=MediaUploadStatus.COMPLETE,
        )
    )
    await bus.publish(
        session,
        schema="mangaly_profile",
        aggregate_id=profile_id,
        event_type="ProfileVoiceIntroRecorded",
        payload={"profile_id": str(profile_id), "media_id": str(media_id)},
    )
    return storage.resolve_url(storage_ref)


async def voice_intro_url(session: AsyncSession, *, profile_id: UUID) -> str | None:
    """The profile's voice introduction, or None. RLS decides whether the
    caller may see the row at all — the owner, or an accepted connection."""
    ref = (
        await session.execute(
            select(ProfileMedia.storage_ref).where(
                ProfileMedia.profile_id == profile_id,
                ProfileMedia.media_type == MediaType.AUDIO,
            )
        )
    ).scalar_one_or_none()
    return storage.resolve_url(ref) if ref else None


async def delete_voice_intro(session: AsyncSession, *, account_id: UUID) -> None:
    """Remove the profile's voice introduction. The file itself is left on the
    local-disk stand-in, the same as a deleted photo (TR006's lifecycle)."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound
    await session.execute(
        delete(ProfileMedia).where(
            ProfileMedia.profile_id == profile_id,
            ProfileMedia.media_type == MediaType.AUDIO,
        )
    )


async def media_path_for_viewer(
    session: AsyncSession, *, viewer_account_id: UUID, storage_ref: str
) -> Path | None:
    """[FR006] A photo file only for viewers RLS lets read its media row: the
    owner or a `candidate_info` grantee. Everyone else gets None, the same
    answer as a file that does not exist."""
    await _bind_viewer(session, viewer_account_id)
    row = (
        await session.execute(
            select(ProfileMedia.is_primary, ProfileMedia.media_type, Profile.account_id)
            .join(Profile, Profile.id == ProfileMedia.profile_id)
            .where(ProfileMedia.storage_ref == storage_ref)
            .limit(1)
        )
    ).first()
    if row is None:
        # [DEC-V1-016] A searchable candidate's main photo is shown on Discover.
        # [Migrations 030/035] A circle member may load their own candidate's
        # main photo (context switcher), and a participant of a conversation
        # may load either candidate's main photo (conversation list).
        allowed = (
            await session.execute(
                text(
                    "SELECT mangaly_profile.is_discoverable_primary_photo(:ref) "
                    "OR mangaly_profile.is_openly_shared_photo(:ref) "
                    "OR mangaly_profile.is_member_photo_visible(:ref) "
                    "OR mangaly_home_circle.is_candidate_primary_photo_for_member(:ref) "
                    "OR mangaly_communication.is_conversation_photo(:ref) "
                    # [Migration 061] The RM or agent a family chose sees that
                    # family's photos while the assignment is active.
                    "OR mangaly_operations.is_client_photo(:ref)"
                ),
                {"ref": storage_ref},
            )
        ).scalar_one()
        return storage.local_path(storage_ref) if allowed else None
    if row.media_type is MediaType.AUDIO:
        # Hearing someone speak is identity-revealing, so a voice introduction
        # is never part of the pre-connection card: RLS admitting this row
        # already means the viewer is the owner or an accepted connection.
        return storage.local_path(storage_ref)
    if not row.is_primary and row.account_id != viewer_account_id:
        from app.components.connection import interface as connection

        if not await connection.has_active_share(
            session,
            owner_account_id=row.account_id,
            viewer_account_id=viewer_account_id,
            category="additional_photos",
        ):
            # [Migration 043] A photo its owner shows openly to everyone must
            # not be hidden from the one person they are connected with.
            openly = (
                await session.execute(
                    text("SELECT mangaly_profile.is_openly_shared_photo(:ref)"),
                    {"ref": storage_ref},
                )
            ).scalar_one()
            if not openly:
                return None
    return storage.local_path(storage_ref)


@dataclass(frozen=True, slots=True)
class HandledBy:
    """[DEC-V1-038] Who runs a profile, worked out from the facts and never chosen
    by a person: `self`, `self_family` (a parent, guardian or allowed relative
    helps) or `family` (made for them and not taken over yet). `relation` is how
    the maker is related to the candidate; no name travels."""

    kind: str
    role: str | None
    relation: str | None
    gender: str | None


async def handled_by(session: AsyncSession, *, account_ids: list[UUID]) -> dict[UUID, HandledBy]:
    if not account_ids:
        return {}
    rows = await session.execute(
        text("SELECT * FROM mangaly_profile.handled_by(CAST(:ids AS uuid[]))"),
        {"ids": [str(a) for a in account_ids]},
    )
    return {
        r["account_id"]: HandledBy(
            kind=r["kind"], role=r["role"], relation=r["relation"], gender=r["gender"]
        )
        for r in rows.mappings()
    }


async def lookup_profile_id_by_account(session: AsyncSession, *, account_id: UUID) -> UUID | None:
    """[Fourth instance of the third RLS failure mode, found live 2026-09-14]
    Resolve ANY account's real `profile.id` — used by `connection.interface
    .accept()` to grant `candidate_info` scope for the OTHER party in a
    connection, whose profile row the caller cannot yet read via
    `get_own_profile()` under `profile_owner_or_granted` (that grant is
    exactly what accepting is about to create). Goes through
    `mangaly_profile.lookup_profile_id_by_account()`, a SECURITY DEFINER
    function held to the same four constraints as every other instance of
    this pattern (exact-match only, minimal projection — the id column
    alone, no liveness state to enforce here since a profile has no
    active/inactive distinction at this level, at most one row).
    """
    row = (
        await session.execute(
            text("SELECT mangaly_profile.lookup_profile_id_by_account(:account_id)"),
            {"account_id": account_id},
        )
    ).scalar_one_or_none()
    return row


async def lookup_account_by_profile_id(session: AsyncSession, *, profile_id: UUID) -> UUID | None:
    """[Fifth instance of the third RLS failure mode, found live 2026-09-14]
    The reverse of `lookup_profile_id_by_account()` — used by
    `connection.interface.send_request()` to check whether a caller sending
    an on-behalf-of request is an authorized Home Circle member of the
    candidate BEFORE any `profile_attribute`/`profile` row for that
    candidate is otherwise reachable (FR042's own "unauthorized on-behalf-of
    requests are blocked" acceptance criterion). Goes through
    `mangaly_profile.lookup_account_by_profile_id()`, held to the same
    SECURITY DEFINER constraints as every other instance of this pattern.
    """
    row = (
        await session.execute(
            text("SELECT mangaly_profile.lookup_account_by_profile_id(:profile_id)"),
            {"profile_id": profile_id},
        )
    ).scalar_one_or_none()
    return row


async def _own_profile_id(session: AsyncSession, *, account_id: UUID) -> UUID | None:
    return (
        await session.execute(select(Profile.id).where(Profile.account_id == account_id))
    ).scalar_one_or_none()


async def _attribute_states(
    session: AsyncSession, *, profile_id: UUID
) -> dict[tuple[str, str], FieldState]:
    rows = (
        await session.execute(
            select(
                ProfileAttribute.category, ProfileAttribute.attribute_key, ProfileAttribute.state
            ).where(ProfileAttribute.profile_id == profile_id)
        )
    ).all()
    return {(category, key): state for category, key, state in rows}


async def update_category(
    session: AsyncSession,
    *,
    account_id: UUID,
    category: str,
    attributes: dict[str, tuple[FieldState, dict | list | str | int | float | bool | None]],
) -> None:
    """[FR002/TR002] Set or decline any number of `attribute_key`s within one
    category, in one transaction. `declined` always clears any stored value —
    a candidate who declines a field is not merely leaving old data in place,
    they are actively withdrawing it (the same tri-state reasoning `models.py`
    documents on `FieldState`).

    One `INSERT ... ON CONFLICT DO UPDATE` per key rather than a read-then-
    write: `profile_attribute`'s own UNIQUE(profile_id, category,
    attribute_key) constraint is the concurrency control, not an
    application-level check-then-act.
    """
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        raise ProfileNotFound

    allowed = CATEGORY_KEYS.get(category)
    if allowed is None:
        raise UnknownAttributes(category, sorted(attributes))
    unknown = sorted(k for k in attributes if k not in allowed)
    if unknown:
        raise UnknownAttributes(category, unknown)
    if category == "horoscope":
        # The one category whose values feed a calculation (kundli matching).
        attributes = horoscope_fields.normalize(attributes, FieldState.VALUE, FieldState.DECLINED)

    for attribute_key, (state, value) in attributes.items():
        stored_value = value if state is FieldState.VALUE else None
        stmt = pg_insert(ProfileAttribute).values(
            id=uuid4(),
            profile_id=profile_id,
            category=category,
            attribute_key=attribute_key,
            state=state,
            value=stored_value,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[
                ProfileAttribute.profile_id,
                ProfileAttribute.category,
                ProfileAttribute.attribute_key,
            ],
            set_={
                "state": stmt.excluded.state,
                "value": stmt.excluded.value,
                "updated_at": text("now()"),
            },
        )
        await session.execute(stmt)

    # [TR069] Same transaction as the upserts above — the outbox rule applies
    # here exactly as it does to `ProfileCreated`.
    await bus.publish(
        session,
        schema="mangaly_profile",
        aggregate_id=profile_id,
        event_type="ProfileAttributesUpdated",
        payload={
            "account_id": str(account_id),
            "profile_id": str(profile_id),
            "category": category,
            "attribute_keys": list(attributes.keys()),
        },
    )

    # [FR021/FR026/FR027] Any category can feed the Discovery snapshot or
    # flip the discoverability gate — refresh unconditionally rather than
    # maintaining a fragile "which categories matter" allow-list that could
    # silently go stale as new categories are added.
    await _refresh_discovery_index(session, account_id=account_id)


async def get_category(
    session: AsyncSession, *, account_id: UUID, category: str
) -> dict[str, tuple[FieldState, dict | list | str | int | float | bool | None]] | None:
    """[FR002] The caller's own saved attribute rows for one category —
    lets the editor pre-fill with what was actually saved rather than
    re-prompting an already-answered question. Returns `None` (not an empty
    dict) when the caller has no profile at all, so callers can tell "no
    profile yet" apart from "profile exists, category untouched"."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        return None

    rows = (
        await session.execute(
            select(ProfileAttribute.attribute_key, ProfileAttribute.state, ProfileAttribute.value)
            .where(ProfileAttribute.profile_id == profile_id)
            .where(ProfileAttribute.category == category)
        )
    ).all()
    return {key: (state, value) for key, state, value in rows}


async def get_all_attributes(
    session: AsyncSession, *, account_id: UUID
) -> dict[str, dict[str, FieldState]] | None:
    """[FR002] Every saved attribute's state, grouped by category — powers the
    Profile edit hub's per-category filled/declined/empty cards in one query
    rather than one request per category (13 categories × a round trip each
    would be the chatty alternative). Values are deliberately omitted: the hub
    only needs state, not content, and this keeps the payload small."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        return None

    rows = (
        await session.execute(
            select(
                ProfileAttribute.category, ProfileAttribute.attribute_key, ProfileAttribute.state
            ).where(ProfileAttribute.profile_id == profile_id)
        )
    ).all()
    grouped: dict[str, dict[str, FieldState]] = {}
    for category, key, state in rows:
        grouped.setdefault(category, {})[key] = state
    return grouped


async def get_all_attribute_values(
    session: AsyncSession, *, account_id: UUID
) -> dict[str, dict[str, tuple[FieldState, dict | list | str | int | float | bool | None]]] | None:
    """[FR002] The caller's OWN attributes with values, grouped by category —
    the Profile hub renders actual answers ("Vegetarian", "Master's degree")
    as value badges instead of bare filled/empty ticks. Self-only by
    construction (`_own_profile_id`), so this is never a disclosure path for
    anyone else's data; `get_all_attributes()` stays the lean state-only
    read for callers that only need completeness."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        return None

    rows = (
        await session.execute(
            select(
                ProfileAttribute.category,
                ProfileAttribute.attribute_key,
                ProfileAttribute.state,
                ProfileAttribute.value,
            ).where(ProfileAttribute.profile_id == profile_id)
        )
    ).all()
    grouped: dict[str, dict[str, tuple[FieldState, object]]] = {}
    for category, key, state, value in rows:
        grouped.setdefault(category, {})[key] = (state, value)
    return grouped  # type: ignore[return-value]


async def is_discoverable(session: AsyncSession, *, profile_id: UUID) -> bool:
    """[FR003/TR003] The single shared discoverability gate — Discovery's own
    future search/matching code must call this rather than re-deriving it, so
    the two can never diverge (TR003/TR027's non-divergence contract)."""
    states = await _attribute_states(session, profile_id=profile_id)
    for category, key in DISCOVERABILITY_TIER_ATTRIBUTES:
        if states.get((category, key)) is not FieldState.VALUE:
            return False
    return any(
        states.get((category, key)) is FieldState.VALUE
        for category, key in DISCOVERABILITY_TIER_PARTNER_PREFERENCE_ANY_OF
    )


@dataclass(frozen=True, slots=True)
class CompletenessReport:
    """[FR005/TR005] Three physically separate tiers — UX11/UI11 both require
    these never be blended into one combined percentage."""

    existence_complete: bool
    discoverability_complete: bool
    discoverability_missing: list[str] = field(default_factory=list)
    enhanced_filled_categories: int = 0
    enhanced_total_categories: int = 0


async def completeness(session: AsyncSession, *, account_id: UUID) -> CompletenessReport | None:
    """[FR005/TR005] A pure read composed from the same `profile_attribute`
    rows `is_discoverable()` reads — no independent business logic and no
    cached/derived column, exactly as TR005 requires, so this can never drift
    out of sync with the gate it is describing."""
    profile_id = await _own_profile_id(session, account_id=account_id)
    if profile_id is None:
        return None

    states = await _attribute_states(session, profile_id=profile_id)

    missing: list[str] = [
        f"{category}.{key}"
        for category, key in DISCOVERABILITY_TIER_ATTRIBUTES
        if states.get((category, key)) is not FieldState.VALUE
    ]
    if not any(
        states.get((category, key)) is FieldState.VALUE
        for category, key in DISCOVERABILITY_TIER_PARTNER_PREFERENCE_ANY_OF
    ):
        missing.append("partner_preference.age_range_or_locality")

    touched_enhanced = {
        category
        for (category, _key), state in states.items()
        if state is FieldState.VALUE and category in ENHANCED_MATCHING_CATEGORIES
    }

    return CompletenessReport(
        # [FR001] Reaching this point at all means the existence tier is
        # already satisfied — FR001's own required-field gate runs at profile
        # creation, so there is no "existing but existence-incomplete" state.
        existence_complete=True,
        discoverability_complete=not missing,
        discoverability_missing=missing,
        enhanced_filled_categories=len(touched_enhanced),
        enhanced_total_categories=len(ENHANCED_MATCHING_CATEGORIES),
    )


def resolve_photo_url(storage_ref: str) -> str:
    """The client-loadable URL for a stored photo (served by the authorized media route)."""
    return storage.resolve_url(storage_ref)


async def resolve_account_id(session: AsyncSession, person_id: UUID) -> UUID:
    """[Contract §1] Accept a real `profile.id` OR an account id for "a
    person": the identity payload carries profile ids, every people column in
    this module carries account ids, and the older screens pass the latter."""
    account_id = await lookup_account_by_profile_id(session, profile_id=person_id)
    return account_id if account_id is not None else person_id


@dataclass(frozen=True, slots=True)
class ProfileLensData:
    """[DEC-V1-023] Everything a lens is built from, after disclosure rules.

    `disclosed` is true for the owner and for an accepted connection: then
    `name`, every photo the owner shares, and the voice introduction are
    present. Otherwise only the main photo, age, locality and the public
    biodata (`public_biodata()`, migration 027) — never the name or contact.
    `attributes` is `{category: {key: value}}`, value-state rows only, with
    matching-only keys removed."""

    account_id: UUID
    profile_id: UUID | None
    disclosed: bool
    name: str | None
    age: int | None
    gender: str | None
    locality: str | None
    photos: list[PhotoSummary]
    voice_intro_url: str | None
    attributes: dict[str, dict[str, object]]
    searchable: bool


def _strip_private(attributes: dict[str, dict[str, object]]) -> dict[str, dict[str, object]]:
    cleaned: dict[str, dict[str, object]] = {}
    for category, values in attributes.items():
        kept = {k: v for k, v in values.items() if (category, k) not in PRIVATE_KEYS}
        if kept:
            cleaned[category] = kept
    return cleaned


async def lens_data(
    session: AsyncSession, *, viewer_account_id: UUID, target_account_id: UUID
) -> ProfileLensData | None:
    """[Contract §2] The disclosed-or-public facts of one candidate for either
    lens. `None` when the viewer may see nothing at all (not searchable and
    not connected), indistinguishable from "no such profile"."""
    from app.components.discovery import interface as discovery

    full = await view_profile_full(
        session, viewer_account_id=viewer_account_id, target_account_id=target_account_id
    )
    searchable_row = await session.execute(
        text(
            "SELECT searchable FROM mangaly_discovery.discovery_profile_index "
            "WHERE profile_id = :id"
        ),
        {"id": target_account_id},
    )
    searchable = bool(searchable_row.scalar_one_or_none())

    if full is not None:
        rows = (
            await session.execute(
                select(
                    ProfileAttribute.category, ProfileAttribute.attribute_key, ProfileAttribute.value
                ).where(
                    ProfileAttribute.profile_id == full.profile.id,
                    ProfileAttribute.state == FieldState.VALUE,
                )
            )
        ).all()
        attributes: dict[str, dict[str, object]] = {}
        for category, key, value in rows:
            attributes.setdefault(category, {})[key] = value
        return ProfileLensData(
            account_id=target_account_id,
            profile_id=full.profile.id,
            disclosed=True,
            name=full.profile.name,
            age=_age_years(full.profile.date_of_birth, date.today()),
            gender=full.profile.gender,
            locality=full.profile.city_locality,
            photos=full.photos,
            voice_intro_url=await voice_intro_url(session, profile_id=full.profile.id),
            attributes=_strip_private(attributes),
            searchable=searchable,
        )

    snippet = await discovery.get_snippet(session, account_id=target_account_id)
    if snippet is None:
        return None
    card = (await discovery.cards_for(session, account_ids=[target_account_id])).get(
        target_account_id
    )
    biodata = await public_biodata(session, account_id=target_account_id)
    gender = None
    snapshot = await discovery.get_snapshot(session, account_id=target_account_id) or {}
    gender = snapshot.get("gender")
    photos = (
        [PhotoSummary(id=target_account_id, url=card.photo_url, is_primary=True)]
        if card and card.photo_url
        else []
    )
    return ProfileLensData(
        account_id=target_account_id,
        profile_id=await lookup_profile_id_by_account(session, account_id=target_account_id),
        disclosed=False,
        name=None,
        age=card.age if card else None,
        gender=str(gender) if gender else None,
        locality=snippet.locality,
        photos=photos,
        voice_intro_url=None,
        attributes=_strip_private({c: dict(v) for c, v in biodata.items()}),
        searchable=searchable,
    )



# ---------------------------------------------------------------------------
# [Migration 047 / DEC-V1-027] The Mangalya profile of an account that is not a
# candidate: a parent, sibling or relative. Owner: "basic authentication of
# login happens in ForKhatri and each module has its own way of my profile."
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MemberProfile:
    account_id: UUID
    photo_url: str | None
    photo_ref: str | None
    about: str | None
    city: str | None
    occupation: str | None


async def get_member_profile(session: AsyncSession, *, account_id: UUID) -> MemberProfile | None:
    await _bind_viewer(session, account_id)
    row = (
        await session.execute(
            text(
                "SELECT account_id, photo_ref, about, city, occupation "
                "FROM mangaly_profile.member_profile WHERE account_id = :a"
            ),
            {"a": account_id},
        )
    ).mappings().first()
    if row is None:
        return None
    return MemberProfile(
        account_id=row["account_id"],
        photo_ref=row["photo_ref"],
        photo_url=storage.resolve_url(row["photo_ref"]) if row["photo_ref"] else None,
        about=row["about"],
        city=row["city"],
        occupation=row["occupation"],
    )


def _clean(value: str | None, limit: int) -> str | None:
    value = (value or "").strip()
    return value[:limit] or None


async def save_member_profile(
    session: AsyncSession,
    *,
    account_id: UUID,
    about: str | None,
    city: str | None,
    occupation: str | None,
) -> MemberProfile:
    await _bind_viewer(session, account_id)
    await session.execute(
        text(
            "INSERT INTO mangaly_profile.member_profile (account_id, about, city, occupation) "
            "VALUES (:a, :about, :city, :occ) "
            "ON CONFLICT (account_id) DO UPDATE SET about = EXCLUDED.about, "
            "city = EXCLUDED.city, occupation = EXCLUDED.occupation, updated_at = now()"
        ),
        {
            "a": account_id,
            "about": _clean(about, 500),
            "city": _clean(city, 200),
            "occ": _clean(occupation, 200),
        },
    )
    result = await get_member_profile(session, account_id=account_id)
    assert result is not None
    return result


async def set_member_photo(
    session: AsyncSession, *, account_id: UUID, photo: UploadFile
) -> MemberProfile:
    """Store the member's own photo (one; a new one replaces the old, and a
    new photo removes a face-check confirmation, migration 047's trigger)."""
    await _bind_viewer(session, account_id)
    # [D17] The photo being replaced, so its file can go once the swap commits.
    previous = (
        await session.execute(
            text("SELECT photo_ref FROM mangaly_profile.member_profile WHERE account_id = :a"),
            {"a": account_id},
        )
    ).scalar_one_or_none()
    ref = await storage.save_photo(account_id, photo)
    await session.execute(
        text(
            "INSERT INTO mangaly_profile.member_profile (account_id, photo_ref) VALUES (:a, :r) "
            "ON CONFLICT (account_id) DO UPDATE SET photo_ref = EXCLUDED.photo_ref, updated_at = now()"
        ),
        {"a": account_id, "r": ref},
    )
    if previous and previous != ref:
        _delete_file_after_commit(session, previous)
    result = await get_member_profile(session, account_id=account_id)
    assert result is not None
    return result


async def member_photo_refs(session: AsyncSession, *, account_ids: list[UUID]) -> dict[UUID, str]:
    """Member photos the caller may see, for putting faces on lists."""
    if not account_ids:
        return {}
    rows = await session.execute(
        text("SELECT account_id, photo_ref FROM mangaly_profile.member_photos(CAST(:ids AS uuid[]))"),
        {"ids": [str(a) for a in account_ids]},
    )
    return {r["account_id"]: r["photo_ref"] for r in rows.mappings()}
