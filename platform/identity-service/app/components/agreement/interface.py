"""Agreement to the privacy policy, and being 18 or older.

Each agreement is one row in the append-only audit log (`member.agreed`), with the policy version
in `reason_code`: nobody can change it, and it is the proof the law asks for. When a member deletes
their account the row stays with a one-way tombstone in place of their id.

A new POLICY_VERSION asks every member again. Change it together with
platform/forkhatri-web/lib/policy.ts (tests/test_agreement.py compares the two).
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.components.governance import interface as governance
from app.errors import DomainError

POLICY_VERSION = "2026-12-25"
_ACTION = "member.agreed"


def require(version: str | None, adult: bool) -> None:
    if not adult:
        raise DomainError("adult_required", "ForKhatri is for people who are 18 or older.", 422)
    if version != POLICY_VERSION:
        raise DomainError("agreement_required", "Please read and agree to the current privacy policy.", 422)


async def needed(db: AsyncSession, member_id: UUID) -> bool:
    found = await db.scalar(
        text(
            "SELECT 1 FROM governance.audit_event WHERE target_member_id = :m AND action = :a "
            "AND reason_code = :v LIMIT 1"
        ),
        {"m": member_id, "a": _ACTION, "v": POLICY_VERSION},
    )
    return found is None


async def record(db: AsyncSession, member_id: UUID) -> None:
    if await needed(db, member_id):
        await governance.audit(
            db, actor=member_id, action=_ACTION, target=member_id, reason_code=POLICY_VERSION, details={"adult": True}
        )
