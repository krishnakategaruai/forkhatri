"""Samaj Notices for the person receiving them (docs/ParentApp/SAMAJ-NOTICES.md).

    GET  /v1/notices                 my notices (shown under the bell), newest first
    GET  /v1/notices/unread-count    the bell's badge
    POST /v1/notices/{id}/read       opening a notice marks it read
    POST /v1/notices/{id}/share      a Samaj head passes it on to their members (recorded, audited)

Sending lives in the admin console (/v1/admin/notices), because only a Samaj's office
bearers send.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Request

from app.api.deps import DbSession, RequiredSession, client_ip
from app.components.notices import interface as notices

router = APIRouter(prefix="/v1/notices", tags=["notices"])


@router.get("")
async def my_notices(session: RequiredSession, db: DbSession) -> dict[str, Any]:
    return await notices.inbox(db, session.member.member_id)


@router.get("/unread-count")
async def unread(session: RequiredSession, db: DbSession) -> dict[str, int]:
    return {"unread": await notices.unread_count(db, session.member.member_id)}


@router.post("/{notice_id}/read")
async def read(notice_id: UUID, session: RequiredSession, db: DbSession) -> dict[str, Any]:
    return await notices.mark_read(db, session.member.member_id, notice_id)


@router.post("/{notice_id}/share")
async def share(notice_id: UUID, request: Request, session: RequiredSession, db: DbSession) -> dict[str, Any]:
    return await notices.share(db, session.member.member_id, notice_id, ip=client_ip(request))
