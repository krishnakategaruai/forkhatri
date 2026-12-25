# The photo on the member's ForKhatri account (platform migration 010): read it to
# offer it here, or put this one there when the member says so. It works only while
# the member's own ForKhatri session is at hand; for a dev header, an access token or
# another host it is simply "not available", never an error. A ForKhatri fault never
# stops a photo being saved in Vyapar.
from __future__ import annotations

import asyncio
import base64
import json
import logging
import urllib.error
import urllib.request

from fastapi import Request

from app.config import get_settings
from app.identity import AuthzContext
from app.integrations.identity.base import AUTH_MEMBER_SESSION

logger = logging.getLogger(__name__)


def session_token(request: Request, ctx: AuthzContext) -> str | None:
    s = get_settings()
    if ctx.auth_method != AUTH_MEMBER_SESSION or "forkhatri" not in s.identity_provider_names:
        return None
    return request.cookies.get(s.identity_session_cookie)


async def _post(path: str, body: dict) -> bytes | None:
    """The answer's bytes, or None when ForKhatri refused or did not answer."""
    s = get_settings()

    def go() -> bytes:
        req = urllib.request.Request(
            f"{s.identity_service_internal_url}/internal/v1/sessions/{path}",
            data=json.dumps(body).encode(),
            headers={"X-ForKhatri-Service": s.identity_service_name, "X-ForKhatri-Service-Key": s.identity_service_key, "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            return resp.read()

    try:
        return await asyncio.to_thread(go)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        logger.warning("ForKhatri account photo (%s) not available: %s", path, e)
        return None


async def read(token: str) -> bytes | None:
    """None: ForKhatri did not answer. b"": the account has no photo."""
    return await _post("photo/read", {"session_token": token})


async def share(token: str, data: bytes) -> bool:
    return await _post("photo", {"session_token": token, "photo": base64.b64encode(data).decode()}) is not None
