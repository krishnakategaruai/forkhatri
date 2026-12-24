"""Simple rate limits, so one person (or script) cannot flood consultants, reviewers or the
AI provider. A sliding window per member, or per network address when signed out. Kept in
this process: with several copies of the API each counts on its own, which still stops
floods. A shared store can replace `_hits` without touching callers."""

from __future__ import annotations

import time
from collections import deque

from fastapi import Depends, Request

from app.errors import DomainError
from app.identity import Actor, current_actor, optional_actor

_hits: dict[tuple[str, str], deque[float]] = {}
_MAX_KEYS = 20_000


def hit(name: str, who: str, limit: int, seconds: int) -> None:
    now = time.monotonic()
    if len(_hits) > _MAX_KEYS:
        for k in [k for k, v in _hits.items() if not v or v[-1] < now - 3600]:
            _hits.pop(k, None)
    q = _hits.setdefault((name, who), deque())
    while q and q[0] <= now - seconds:
        q.popleft()
    if len(q) >= limit:
        raise DomainError("rate_limited", "Too many tries. Please wait a little and try again.", 429)
    q.append(now)


def member(name: str, limit: int, seconds: int):
    """Dependency: at most `limit` calls per member in `seconds`."""
    async def check(actor: Actor = Depends(current_actor)) -> None:
        hit(name, actor.id, limit, seconds)
    return Depends(check)


def anyone(name: str, limit: int, seconds: int):
    async def check(request: Request, actor: Actor | None = Depends(optional_actor)) -> None:
        hit(name, actor.id if actor else (request.client.host if request.client else "unknown"), limit, seconds)
    return Depends(check)
