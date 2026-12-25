"""Public authentication endpoints (07-tech-reqs.md TR13).

Write paths commit before returning so the session row exists before the browser
can make its next request with the new cookie.
"""

from __future__ import annotations

import secrets
import time
from datetime import datetime, timezone
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel, Field, StringConstraints

from app.api.deps import AppSettings, DbSession, OptionalSession, RequiredSession, SessionFactory, client_ip
from app.components.agreement import interface as agreement
from app.components.identity import interface as identity
from app.config.settings import Settings
from app.errors import DomainError

router = APIRouter(prefix="/v1/auth", tags=["auth"])

DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class CodeRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)


class CodeResponse(BaseModel):
    challenge_id: UUID
    channel: str
    destination_hint: str
    expires_in: int
    resend_in: int
    dev_code: str | None = None


class VerifyRequest(BaseModel):
    challenge_id: UUID
    code: str = Field(pattern=r"^\d{6}$")


class WelcomeRequest(VerifyRequest):
    display_name: DisplayName
    preferred_language: Literal["en", "hi", "te", "mr", "kn"] = "en"
    # The policy version the member read and ticked, and that they are 18 or older.
    agreed_policy: str | None = Field(default=None, max_length=40)
    adult: bool = False


class PasswordRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class SignOutRequest(BaseModel):
    everywhere: bool = False


class HandoffRedeemRequest(BaseModel):
    code: str = Field(min_length=16, max_length=128)


def _cookie_host_kwargs(settings: Settings) -> dict[str, Any]:
    """Host-binding options shared by set and delete, decoupled from any one deployment.

    Domain is omitted entirely (not passed as "") when unset, so the cookie stays
    host-only by default — identical to today's behaviour. A deployment that
    tunnels every module under its own real domain can opt into cross-host
    sharing purely through SESSION_COOKIE_DOMAIN / SESSION_COOKIE_SAMESITE, with
    no change to this code.
    """
    kwargs: dict[str, Any] = {"path": "/", "secure": settings.session_cookie_secure, "samesite": settings.session_cookie_samesite}
    if settings.session_cookie_domain:
        kwargs["domain"] = settings.session_cookie_domain
    return kwargs


def _set_session_cookie(response: Response, settings: Settings, signed_in: identity.SignedIn) -> None:
    response.set_cookie(
        settings.session_cookie_name,
        signed_in.session_token,
        max_age=settings.session_ttl_days * 86400,
        httponly=True,
        **_cookie_host_kwargs(settings),
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        settings.session_cookie_name,
        httponly=True,
        **_cookie_host_kwargs(settings),
    )


async def _signed_in_body(db: DbSession, signed_in: identity.SignedIn) -> dict[str, Any]:
    return {
        "outcome": "signed_in",
        "member": signed_in.member.public(),
        "agreement_needed": await agreement.needed(db, signed_in.member.member_id),
    }


@router.post("/code", status_code=status.HTTP_202_ACCEPTED, response_model=CodeResponse, response_model_exclude_none=True)
async def request_code(
    body: CodeRequest, request: Request, db: DbSession, factory: SessionFactory, settings: AppSettings
) -> CodeResponse:
    challenge = await identity.start_code_challenge(db, factory, settings, body.identifier, client_ip(request))
    return CodeResponse(
        challenge_id=challenge.challenge_id,
        channel=challenge.channel,
        destination_hint=challenge.destination_hint,
        expires_in=challenge.expires_in,
        resend_in=challenge.resend_in,
        dev_code=challenge.dev_code,
    )


@router.post("/code/verify")
async def verify_code(
    body: VerifyRequest,
    request: Request,
    response: Response,
    db: DbSession,
    factory: SessionFactory,
    settings: AppSettings,
) -> dict[str, Any]:
    signed_in = await identity.verify_code(
        db, factory, settings, body.challenge_id, body.code, request.headers.get("user-agent")
    )
    await db.commit()
    if signed_in is None:
        return {"outcome": "name_required"}
    _set_session_cookie(response, settings, signed_in)
    return await _signed_in_body(db, signed_in)


@router.post("/welcome", status_code=status.HTTP_201_CREATED)
async def welcome(
    body: WelcomeRequest,
    request: Request,
    response: Response,
    db: DbSession,
    factory: SessionFactory,
    settings: AppSettings,
) -> dict[str, Any]:
    agreement.require(body.agreed_policy, body.adult)
    signed_in = await identity.complete_welcome(
        db,
        factory,
        settings,
        challenge_id=body.challenge_id,
        code=body.code,
        display_name=body.display_name,
        preferred_language=body.preferred_language,
        user_agent=request.headers.get("user-agent"),
    )
    await agreement.record(db, signed_in.member.member_id)
    await db.commit()
    _set_session_cookie(response, settings, signed_in)
    return await _signed_in_body(db, signed_in)


@router.post("/password")
async def password_sign_in(
    body: PasswordRequest,
    request: Request,
    response: Response,
    db: DbSession,
    factory: SessionFactory,
    settings: AppSettings,
) -> dict[str, Any]:
    signed_in = await identity.password_sign_in(
        db,
        factory,
        settings,
        raw_identifier=body.identifier,
        password=body.password,
        client_ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    await db.commit()
    _set_session_cookie(response, settings, signed_in)
    return await _signed_in_body(db, signed_in)


@router.post("/sign-out", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def sign_out(
    response: Response,
    db: DbSession,
    settings: AppSettings,
    session: OptionalSession,
    body: SignOutRequest | None = None,
) -> None:
    if session is not None:
        await identity.sign_out(db, session.token, everywhere=bool(body and body.everywhere))
        await db.commit()
    _clear_session_cookie(response, settings)


# ---------------------------------------------------------------------------
# Sign-in handoff between origins. When the hub and a module live on unrelated
# hosts (e.g. two Cloudflare Quick Tunnel hostnames), the hub's host-only cookie
# never reaches the module. The hub asks for a single-use code for its current
# session, sends the member to the module with it, and the module redeems it
# through its own same-origin identity proxy, which sets the same session cookie
# on the module's host. Codes live in memory for HANDOFF_TTL_SECONDS and are
# consumed on first use; the session token itself never appears in a URL.
# ---------------------------------------------------------------------------

HANDOFF_TTL_SECONDS = 60
_handoffs: dict[str, tuple[str, float]] = {}


def _prune_handoffs(now: float) -> None:
    for code in [c for c, (_, exp) in _handoffs.items() if exp <= now]:
        _handoffs.pop(code, None)


@router.post("/handoff")
async def create_handoff(session: RequiredSession) -> dict[str, Any]:
    now = time.monotonic()
    _prune_handoffs(now)
    code = secrets.token_urlsafe(32)
    _handoffs[code] = (session.token, now + HANDOFF_TTL_SECONDS)
    return {"code": code, "expires_in": HANDOFF_TTL_SECONDS}


@router.post("/handoff/redeem")
async def redeem_handoff(body: HandoffRedeemRequest, response: Response, db: DbSession, settings: AppSettings) -> dict[str, Any]:
    now = time.monotonic()
    _prune_handoffs(now)
    entry = _handoffs.pop(body.code, None)
    resolved = await identity.resolve_session(db, entry[0]) if entry else None
    if entry is None or resolved is None:
        raise DomainError("handoff_invalid", "This sign-in link has expired. Please try again.", 401)
    member, expires_at = resolved
    remaining = int((expires_at - datetime.now(timezone.utc)).total_seconds())
    response.set_cookie(
        settings.session_cookie_name,
        entry[0],
        max_age=max(remaining, 0),
        httponly=True,
        **_cookie_host_kwargs(settings),
    )
    return {"outcome": "signed_in", "member": member.public()}
