# LetsConnect accounts: the HTTP front door (rules in app/services/accounts.py).
from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from app.config import get_settings
from app.db import get_conn, get_pool
from app.deps import Locale
from app.errors import ERROR_RESPONSES, ApiError
from app.identity import AuthzContext, require_member_session, resolve_authz_context
from app.integrations.identity.account_session import SESSION_COOKIE
from app.money import COUNTRY_CURRENCY, CURRENCIES
from app.services import accounts as svc

router = APIRouter(prefix="/v1/account", tags=["account"], responses=ERROR_RESPONSES)


class OkOut(BaseModel):
    ok: bool = True


class CurrencyOut(BaseModel):
    code: str
    symbol: str


class RegionsOut(BaseModel):
    countries: dict[str, str]
    currencies: list[CurrencyOut]


def _same_origin(request: Request, lang: str) -> None:
    """Sign-in, sign-up and sign-out are refused from any other website."""
    origin = request.headers.get("origin")
    if origin is not None and origin != get_settings().web_origin:
        raise ApiError(403, "accounts.error.wrongOrigin", lang)


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(SESSION_COOKIE, token, max_age=svc.SESSION_DAYS * 86400, httponly=True, samesite="lax",
                        secure=get_settings().session_cookie_secure, path="/")


def _ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/regions", response_model=RegionsOut, operation_id="listRegions", summary="Countries and currencies sign-up offers")
async def regions() -> RegionsOut:
    return RegionsOut(countries=COUNTRY_CURRENCY, currencies=[CurrencyOut(code=c.code, symbol=c.symbol.strip()) for c in CURRENCIES.values()])


@router.post("/sign-up", response_model=OkOut, status_code=201, operation_id="signUp", summary="Create an account and sign in")
async def sign_up(body: svc.SignUpIn, request: Request, response: Response, lang: Locale) -> OkOut:
    _same_origin(request, lang)
    async with get_pool().acquire() as conn:
        _set_cookie(response, await svc.sign_up(conn, body, _ip(request), lang))
    return OkOut()


@router.post("/sign-in", response_model=OkOut, operation_id="signIn", summary="Sign in with email and password")
async def sign_in(body: svc.SignInIn, request: Request, response: Response, lang: Locale) -> OkOut:
    _same_origin(request, lang)
    async with get_pool().acquire() as conn:
        _set_cookie(response, await svc.sign_in(conn, body, _ip(request), lang))
    return OkOut()


@router.post("/sign-out", response_model=OkOut, operation_id="signOut", summary="End this session")
async def sign_out(request: Request, response: Response, lang: Locale) -> OkOut:
    _same_origin(request, lang)
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        async with get_pool().acquire() as conn:
            await svc.sign_out(conn, token)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return OkOut()


@router.get("", response_model=svc.AccountOut, operation_id="getAccount", summary="The signed-in member's account")
async def get_account(ctx: AuthzContext = Depends(resolve_authz_context), conn: asyncpg.Connection = Depends(get_conn)) -> svc.AccountOut:
    return await svc.get_account(conn, ctx.member_id)


@router.patch("", response_model=svc.AccountOut, operation_id="updateAccount", summary="Change name, country, currency or time zone")
async def update_account(body: svc.AccountPatch, request: Request, lang: Locale, ctx: AuthzContext = Depends(resolve_authz_context),
                         conn: asyncpg.Connection = Depends(get_conn)) -> svc.AccountOut:
    require_member_session(request, ctx)
    return await svc.update_account(conn, ctx.member_id, body, lang)
