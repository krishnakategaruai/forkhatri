# [FR78] Post credits — HTTP front door only. Rules live in app/services/post_credits.py.
from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import Locale
from app.errors import ERROR_RESPONSES
from app.identity import AuthzContext, resolve_authz_context
from app.services import post_credits as svc

router = APIRouter(prefix="/v1/post-credits", tags=["post-credits"], responses=ERROR_RESPONSES)


@router.get("", response_model=svc.PostCreditsOut, operation_id="getPostCredits", summary="Posts the member has left, where they come from, and packs to buy")
async def get_post_credits(conn: asyncpg.Connection = Depends(get_conn, scope="function")) -> svc.PostCreditsOut:
    return await svc.get_post_credits(conn)


@router.post("/orders", response_model=svc.PackPurchaseOut, status_code=201, operation_id="buyPostCredits", summary="Confirm a pack of post credits and start the payment")
async def buy_post_credits(
    body: svc.PackPurchaseIn,
    lang: Locale,
    ctx: AuthzContext = Depends(resolve_authz_context),
    conn: asyncpg.Connection = Depends(get_conn, scope="function"),
) -> svc.PackPurchaseOut:
    return await svc.buy_pack(conn, ctx, lang, body=body)
