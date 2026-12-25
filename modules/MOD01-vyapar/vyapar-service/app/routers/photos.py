# A member's photo: add or change, remove, and the public picture itself.
# Rules live in app/services/photos.py.
from __future__ import annotations

import base64
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel

from app.db import get_conn, get_internal_conn
from app.deps import Locale
from app.errors import ERROR_RESPONSES
from app.identity import AuthzContext, resolve_authz_context
from app.integrations.identity import account_photo
from app.services import photos as svc

router = APIRouter(tags=["profile"], responses=ERROR_RESPONSES)


class PhotoOut(BaseModel):
    photo_url: str
    # Asked to use it on the ForKhatri account too: did that work? None = not asked.
    shared: bool | None = None


class AccountPhotoOut(BaseModel):
    # False: no ForKhatri account at hand, so nothing about it is offered.
    available: bool
    # The account's photo as a data: address, for this member's eyes only.
    photo: str | None = None


@router.post("/v1/me/profile/photo", response_model=PhotoOut, status_code=201, operation_id="setMyPhoto", summary="Add or change the photo on the member's profile (JPEG, PNG or WebP, up to 400 KB)")
async def set_my_photo(request: Request, lang: Locale, file: UploadFile = File(...), share_with_account: bool = Form(False), ctx: AuthzContext = Depends(resolve_authz_context), conn: asyncpg.Connection = Depends(get_conn, scope="function")) -> PhotoOut:
    data = await file.read(svc.MAX_BYTES + 1)
    url = await svc.set_photo(conn, ctx, lang, data)
    if not share_with_account:
        return PhotoOut(photo_url=url)
    token = account_photo.session_token(request, ctx)
    return PhotoOut(photo_url=url, shared=bool(token) and await account_photo.share(token, data))


@router.get("/v1/me/account-photo", response_model=AccountPhotoOut, operation_id="getMyAccountPhoto", summary="The photo on the member's ForKhatri account, to offer it here")
async def get_account_photo(request: Request, ctx: AuthzContext = Depends(resolve_authz_context)) -> AccountPhotoOut:
    token = account_photo.session_token(request, ctx)
    data = await account_photo.read(token) if token else None
    if data is None:
        return AccountPhotoOut(available=False)
    mime = svc.image_type(data)
    return AccountPhotoOut(available=True, photo=f"data:{mime};base64,{base64.b64encode(data).decode()}" if mime else None)


@router.delete("/v1/me/profile/photo", status_code=204, operation_id="removeMyPhoto", summary="Remove the photo from the member's profile")
async def remove_my_photo(ctx: AuthzContext = Depends(resolve_authz_context), conn: asyncpg.Connection = Depends(get_conn, scope="function")) -> None:
    await svc.remove_photo(conn, ctx)


# No sign-in: an <img> cannot send one, and the address is unguessable.
@router.get("/v1/photos/{photo_id}", operation_id="getPhoto", summary="A member's photo", response_class=Response)
async def get_photo(photo_id: UUID, conn: asyncpg.Connection = Depends(get_internal_conn)) -> Response:
    row = await conn.fetchrow("SELECT mime, bytes FROM vyapar_identity.member_photos WHERE id = $1", photo_id)
    if row is None:
        raise HTTPException(status_code=404, detail="not_found")
    # A day, not for ever: a photo its owner removes must also leave caches.
    return Response(row["bytes"], media_type=row["mime"], headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})
