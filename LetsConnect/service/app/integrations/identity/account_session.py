# LetsConnect's own sign-in: the `lc_session` cookie, set by
# app/routers/accounts.py. Only a SHA-256 of the cookie is stored.
from __future__ import annotations

import hashlib

from fastapi import Request

from app.integrations.errors import fail, request_language
from app.integrations.identity.base import AUTH_MEMBER_SESSION, ResolvedIdentity

SESSION_COOKIE = "lc_session"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AccountSessionProvider:
    name = "account"

    async def resolve(self, request: Request) -> ResolvedIdentity | None:
        token = request.cookies.get(SESSION_COOKIE)
        if not token:
            return None
        from app.db import get_pool

        async with get_pool().acquire() as conn:
            member_id = await conn.fetchval("SELECT letsconnect_accounts.resolve_session($1)", hash_token(token))
        if member_id is None:
            raise fail(401, "session_invalid", request_language(request))
        return ResolvedIdentity(member_id=member_id, auth_method=AUTH_MEMBER_SESSION)
