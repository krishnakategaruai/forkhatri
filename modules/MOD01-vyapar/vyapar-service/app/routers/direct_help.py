# [FR74/FR75] Find a worker nearby and call now — HTTP front door only. Rules
# live in app/services/direct_help.py. "/v1/listings/direct-calls" is static and
# must be registered before listings.router (main.py).
from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends, Query

from app.db import get_conn
from app.deps import Locale
from app.errors import ERROR_RESPONSES
from app.identity import AuthzContext, resolve_authz_context
from app.services import direct_help as svc

router = APIRouter(tags=["direct-help"], responses=ERROR_RESPONSES)


@router.get("/v1/workers/nearby", response_model=svc.NearbyWorkersOut, operation_id="listNearbyWorkers", summary="Workers nearby who take direct calls for a trade")
async def nearby_workers(
    lang: Locale,
    skill: str = Query(max_length=80),
    locality: str | None = Query(default=None, max_length=120),
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    ctx: AuthzContext = Depends(resolve_authz_context),
    conn: asyncpg.Connection = Depends(get_conn, scope="function"),
) -> svc.NearbyWorkersOut:
    return await svc.nearby_workers(conn, ctx, lang, skill=skill, locality=locality, lat=lat, lng=lng)


@router.post("/v1/workers/{listing_id}/contact", response_model=svc.DirectContactOut, status_code=201, operation_id="contactWorkerNow", summary="Record a direct call or WhatsApp and get the number")
async def contact_worker(
    listing_id: str,
    body: svc.DirectContactIn,
    lang: Locale,
    ctx: AuthzContext = Depends(resolve_authz_context),
    conn: asyncpg.Connection = Depends(get_conn, scope="function"),
) -> svc.DirectContactOut:
    return await svc.contact_worker(conn, ctx, lang, listing_id=listing_id, body=body)


@router.get("/v1/listings/direct-calls", response_model=svc.DirectCallsOut, operation_id="getDirectCalls", summary="Whether people nearby may call the member without a request first")
async def get_direct_calls(
    ctx: AuthzContext = Depends(resolve_authz_context),
    conn: asyncpg.Connection = Depends(get_conn, scope="function"),
) -> svc.DirectCallsOut:
    return await svc.get_direct_calls(conn, ctx)


@router.put("/v1/listings/direct-calls", response_model=svc.DirectCallsOut, operation_id="setDirectCalls", summary="Turn direct calls on or off")
async def set_direct_calls(
    body: svc.DirectCallsIn,
    lang: Locale,
    ctx: AuthzContext = Depends(resolve_authz_context),
    conn: asyncpg.Connection = Depends(get_conn, scope="function"),
) -> svc.DirectCallsOut:
    return await svc.set_direct_calls(conn, ctx, lang, body=body)
