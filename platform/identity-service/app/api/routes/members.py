"""Signed-in member endpoints (07-tech-reqs.md TR13)."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict, Field

from app.api.deps import DbSession, RequiredSession
from app.components.identity import interface as identity
from app.components.identity import photos
from app.errors import DomainError

router = APIRouter(prefix="/v1", tags=["member"])


class MemberPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, max_length=80)
    preferred_language: Literal["en", "hi", "te", "mr", "kn"] | None = None


@router.get("/session")
async def current_session(session: RequiredSession) -> dict[str, Any]:
    return {"member": session.member.public(), "expires_at": session.expires_at.isoformat()}


@router.patch("/me")
async def update_me(body: MemberPatch, session: RequiredSession, db: DbSession) -> dict[str, Any]:
    changes: dict[str, str | None] = {}
    for name in body.model_fields_set:
        value = getattr(body, name)
        if isinstance(value, str):
            value = value.strip()
        if name in ("display_name", "preferred_language") and not value:
            raise DomainError("validation_failed", f"{name} cannot be empty.", 422)
        changes[name] = value or None
    member = await identity.update_member(db, session.member.member_id, changes)
    await db.commit()
    return member.public()


@router.get("/me/photo", response_class=Response)
async def my_photo(session: RequiredSession, db: DbSession) -> Response:
    """The member's own account photo, for them alone; 204 when there is none."""
    photo = await photos.read(db, session.member.member_id)
    if photo is None:
        return Response(status_code=204)
    return Response(photo[1], media_type=photo[0], headers={"X-Content-Type-Options": "nosniff"})


@router.delete("/me/photo", status_code=204)
async def remove_my_photo(session: RequiredSession, db: DbSession) -> None:
    await photos.remove(db, session.member.member_id)
