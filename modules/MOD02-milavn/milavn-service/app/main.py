"""Milavn service entrypoint.

# [architecture.md §2, MODULE-ARCHITECTURE-STANDARD §3/§4] One FastAPI
# process, one package per component; routers registered here and nowhere
# else. Boot refuses to serve if the runtime DB role owns any milavn table,
# because every RLS policy would then be a silent no-op.
# Traces to: TR16, TR-CROSSCUT-03, architecture.md §3.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

from app.components.circle.interface import WomenOnly

from app.api.routes import identity, profile
from app.config.settings import get_settings
from app.db.engine import (
    assert_non_owning_role,
    create_engine,
    create_session_factory,
    get_process_session_factory,
    set_process_session_factory,
)
from app.idempotency import IdempotencyConflict
from app.rate_limiting import RateLimitExceeded

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    engine = create_engine(settings)
    await assert_non_owning_role(engine)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    set_process_session_factory(app.state.session_factory)
    from app.components.notification import interface as notification  # subscribers

    notification.register_subscribers()
    from app.components.ticketing import interface as ticketing  # refunds when an organizer cancels (FR102)

    ticketing.register_subscribers()
    # [TR17/TR52] The two scheduled jobs this module owns (24h reminders,
    # co-participation circle suggestions). No platform scheduler is named
    # yet, so they run as an in-process loop; a platform job runner can call
    # the same functions later.
    jobs = asyncio.create_task(_scheduled_jobs())
    holds = asyncio.create_task(_hold_expiry_loop())
    logger.info("Milavn service started against %s:%s/%s", settings.db_host, settings.db_port, settings.db_name)
    try:
        yield
    finally:
        jobs.cancel()
        holds.cancel()
        from app.components.identity_bridge import interface as identity_bridge

        await identity_bridge.aclose()
        await engine.dispose()


async def _scheduled_jobs() -> None:
    from app.components.circle import interface as circle
    from app.components.notification import interface as notification

    tick = 0
    while True:
        try:
            await asyncio.sleep(600)
            sent = await notification.send_reminders()
            if sent:
                logger.info("reminders sent: %s", sent)
            tick += 1
            if tick % 6 == 0:  # hourly
                factory = get_process_session_factory()
                async with factory() as s, s.begin():
                    from app.db.session import set_internal_service_context

                    await set_internal_service_context(s)
                    created = await circle.run_suggestion_job(s)
                    if created:
                        logger.info("circle suggestions created: %s", created)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 — a failed run retries next interval (TR17)
            logger.exception("scheduled job failed")


async def _hold_expiry_loop() -> None:
    """[FR102] Every minute: a spot held for someone who did not finish paying goes back (and is offered to the waitlist)."""
    from app.components.ticketing import interface as ticketing

    while True:
        try:
            await asyncio.sleep(60)
            expired = await ticketing.run_hold_expiry()
            if expired:
                logger.info("payment holds expired: %s", expired)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 — retried next minute
            logger.exception("hold expiry failed")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Milavn",
        description="MOD02 Milavn — real-world participation network. One package per component (architecture.md §2).",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health", tags=["ops"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "module": "MOD02-milavn"}

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        # The member is identified by the ForKhatri session cookie (credentials); the legacy
        # X-Milavn-Member-Id header is only accepted from browsers when the dev stand-in is on.
        allow_headers=["Content-Type", "Authorization", "Idempotency-Key", "X-Milavn-Language"] + (["X-Milavn-Member-Id"] if settings.dev_identity_enabled else []),
    )

    @app.middleware("http")
    async def bind_language(request: Request, call_next):  # noqa: ANN001, ANN202
        # [FR002/ADR-010] One language per request, readable anywhere below.
        from app.i18n import current_language, resolve_language

        token = current_language.set(resolve_language(request.headers.get("x-milavn-language") or request.headers.get("accept-language")))
        try:
            return await call_next(request)
        finally:
            current_language.reset(token)

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limited(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        from app.i18n import resolve_language, translate

        lang = resolve_language(request.headers.get("x-milavn-language"))
        secs = exc.result.retry_after_seconds
        return JSONResponse(
            status_code=429,
            content={"detail": translate("common.rateLimited", lang, seconds=secs)},
            headers={"Retry-After": str(secs)},
        )

    def _women_only_response(request: Request, needs_answer: bool) -> JSONResponse:
        from app.i18n import resolve_language, translate

        lang = resolve_language(request.headers.get("x-milavn-language"))
        key = "circle.womenOnly.askFirst" if needs_answer else "circle.womenOnly.notEligible"
        return JSONResponse(status_code=403, content={"detail": {"message": translate(key, lang), "code": "women_only", "needs_answer": needs_answer}})

    @app.exception_handler(WomenOnly)
    async def _women_only(request: Request, exc: WomenOnly) -> JSONResponse:
        # [050] The friendly refusal of a women-only circle, whichever door the member came through.
        return _women_only_response(request, exc.unknown)

    @app.exception_handler(DBAPIError)
    async def _db_error(request: Request, exc: DBAPIError) -> JSONResponse:
        # [050] The database itself refuses a membership row in a women-only circle (trigger, SQLSTATE WO001):
        # invites, links and the organizer's approval all end there. Anything else is a real fault.
        if "women_only" in str(exc.orig):
            return _women_only_response(request, False)
        raise exc

    @app.exception_handler(IdempotencyConflict)
    async def _idem_conflict(request: Request, exc: IdempotencyConflict) -> JSONResponse:
        from app.i18n import resolve_language, translate

        lang = resolve_language(request.headers.get("x-milavn-language"))
        return JSONResponse(status_code=409, content={"detail": translate("common.idempotencyConflict", lang)})

    app.include_router(identity.router)
    app.include_router(profile.router)
    _include_feature_routers(app)

    # [045] Private folders (circle posts/documents/covers, chat, moments) are answered by the gated
    # routes in app/api/routes/media.py, registered before this mount so they match first; the
    # mount itself refuses those folders, so nothing private is reachable by URL alone.
    from app.api.routes import media

    app.include_router(media.router)
    media_root: Path = settings.media_root
    media_root.mkdir(exist_ok=True)
    app.mount("/media", media.PublicMedia(directory=media_root), name="media")
    return app


def _include_feature_routers(app: FastAPI) -> None:
    """Feature routers land here as each FR is implemented (09-implementation.md)."""
    from app.api.routes import discovery

    app.include_router(discovery.router)
    try:
        from app.api.routes import occurrences

        app.include_router(occurrences.router)
    except ImportError:
        pass
    for name in (
        "circles",
        "calendar",
        "trust",
        "privacy",
        "connect",
        "public",
        "notifications",
        "organizer",
        "safety",
        "feedback",
        "admin",
        "insights",
        "erasure",  # [056] delete my data (member) and internal erase (platform)
        "conversation",
        "chat",
        "payments",
        "tickets",
        "events",  # [054] agenda, speakers, stalls, tournament teams, online join, recording
        "circle_social",  # [053] albums, per-circle notification setting, co-hosting circles
        "listings",  # [060] "List your event" (public), reviewer queue, main events
        "classes",  # classes near me, starting one with set days and batches
    ):
        try:
            module = __import__(f"app.api.routes.{name}", fromlist=["router"])
        except ImportError:
            continue
        app.include_router(module.router)
        for extra in ("presence_router", "ws_router", "internal_router", "public_router", "discovery_router", "intro_router"):
            if hasattr(module, extra):
                app.include_router(getattr(module, extra))


app = create_app()
