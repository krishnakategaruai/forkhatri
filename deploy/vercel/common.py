"""Runs one ForKhatri API as a service of the single Vercel project (deploy/vercel/README.md).

The APIs themselves are unchanged: this file only prepares what a Vercel function lacks.

1. Configuration: every service reads the same setting names (DB_HOST, PLATFORM_SERVICE_KEY...)
   with different values, but a Vercel project has one set of variables. The values are worked
   out here from a few `FK_*` variables; `<SERVICE>__NAME` overrides NAME for one service.
2. Addresses: the public prefix (/api/milavn/...) is removed before the API sees the request,
   and internal routes and API docs are never answered through it. Service-to-service calls
   arrive through private Vercel bindings, without the prefix. The one exception is the platform's
   calls to a module's /internal routes (insights, account deletion): they come in on the public
   address and are answered only when they carry that module's service key.
3. Files: a function's disk is temporary, so uploads are mirrored to the service's own database.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import importlib
import json
import logging
import os
import re
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
log = logging.getLogger("forkhatri.vercel")

MODULES = ("mangaly", "milavn", "vyapar", "counsel")


@dataclass(frozen=True)
class Service:
    name: str
    folder: str
    media_env: str | None = None

    @property
    def role(self) -> str:
        return f"{self.name}_app"

    @property
    def media_schema(self) -> str:
        return f"fk_hosting_{self.name}"


SERVICES = {
    s.name: s
    for s in (
        Service("identity", "platform/identity-service"),
        Service("mangaly", "modules/MOD03-mangalya/mangaly-service", "MANGALY_MEDIA_ROOT"),
        Service("milavn", "modules/MOD02-milavn/milavn-service", "MILAVN_MEDIA_ROOT"),
        Service("vyapar", "modules/MOD01-vyapar/vyapar-service", "VYAPAR_UPLOAD_DIR"),
        Service("counsel", "modules/MOD04-counsel/counsel-service", "STORAGE_ROOT"),
    )
}


# --- configuration -----------------------------------------------------------


def derive(secret: str, label: str) -> str:
    """One strong FK_SECRET gives every internal password and key, each independent of the others."""
    return hmac.new(secret.encode(), label.encode(), hashlib.sha256).hexdigest()


def public_origin() -> str:
    # Set by hand: Vercel's own "production URL" can name a different project's address.
    explicit = os.environ.get("FK_PUBLIC_ORIGIN", "").rstrip("/")
    if not explicit:
        raise RuntimeError("Set FK_PUBLIC_ORIGIN, for example https://forkhatri.example")
    return explicit


def allowed_origins() -> list[str]:
    hosts = (os.environ.get(k) for k in ("VERCEL_URL", "VERCEL_BRANCH_URL"))
    return list(dict.fromkeys([public_origin(), *(f"https://{h}" for h in hosts if h)]))


def settings_for(service: Service) -> dict[str, str]:
    secret = os.environ.get("FK_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError("FK_SECRET must be set (at least 32 characters)")
    # Every service keeps its own schemas and role inside one hosted database. A pooler that tells
    # projects apart by user name (Supabase) needs FK_DB_USER_SUFFIX, for example ".project-ref".
    host, port = os.environ["FK_DB_HOST"], os.environ.get("FK_DB_PORT", "5432")
    database = os.environ.get("FK_DB_NAME", "postgres")
    db_user = service.role + os.environ.get("FK_DB_USER_SUFFIX", "")
    origin = public_origin()
    origins = json.dumps(allowed_origins())
    db_password = derive(secret, f"db:{service.role}")
    # The application keeps its QA aids (one-time codes shown on screen) only when FK_QA=true.
    qa = os.environ.get("FK_QA", "").lower() == "true"
    if qa and os.environ.get("FK_SITE", "").strip().lower() == "live":
        # Codes shown on screen would let anyone sign in as any real member.
        raise RuntimeError("FK_QA=true is not allowed when FK_SITE=live")

    if service.name == "identity":
        # Vercel forbids circular private links (the modules already link to identity), so identity
        # reaches each module on the project's own address; see HostedApp for how that stays closed.
        urls = {m: f"{origin}/api/{m}" for m in MODULES}
        values = {
            "ENVIRONMENT": "development" if qa else "production",
            "DEV_EXPOSE_OTP": "true" if qa else "false",
            # The password-less "act as" switcher stays off on any public address.
            "DEV_TOOLS_ENABLED": "false",
            "SMS_PROVIDER": "console" if qa else "disabled",
            "EMAIL_PROVIDER": "console" if qa else "disabled",
            "SESSION_COOKIE_NAME": "__Host-fk_session",
            "SESSION_COOKIE_SECURE": "true",
            "OTP_PEPPER": derive(secret, "otp-pepper"),
            "DELETION_TOMBSTONE_PEPPER": derive(secret, "deletion-tombstone"),
            "SERVICE_KEYS": json.dumps({m: derive(secret, f"service:{m}") for m in MODULES}),
            "MODULE_ENTRY_URLS": json.dumps({m: f"{origin}/{m}" for m in MODULES}),
            "MODULE_API_URLS": json.dumps(urls),
            "CORS_ALLOWED_ORIGINS": origins,
            "DB_POOL_SIZE": "3",
        }
        if qa:  # a whole QA team usually shares one office address
            values |= {
                "RATE_LIMIT_CODE_PER_IP": "500",
                "RATE_LIMIT_PASSWORD_PER_IP": "500",
                "RATE_LIMIT_CODE_PER_IDENTIFIER": "50",
            }
    else:
        identity_url = os.environ["PLATFORM_IDENTITY_URL"].rstrip("/")
        key = derive(secret, f"service:{service.name}")
        values = {
            "PLATFORM_IDENTITY_URL": identity_url,
            "PLATFORM_SERVICE_NAME": service.name,
            "PLATFORM_SERVICE_KEY": key,
            "PLATFORM_SESSION_COOKIE": "__Host-fk_session",
            "PLATFORM_SESSION_COOKIE_NAME": "__Host-fk_session",
            "FORKHATRI_ENTRANCE_URL": origin,
            "CORS_ALLOWED_ORIGINS": origins,
            "DB_POOL_MAX_CONNECTIONS": "4",
            "DB_POOL_MAX": "4",
            "DEV_IDENTITY_ENABLED": "false",
            "INTERIM_IDENTITY_ENABLED": "false",
            "WEB_ORIGIN": f"{origin}/{service.name}",
            "WEB_BASE_URL": f"{origin}/{service.name}",
        }
        if service.name == "mangaly":
            values["HOROSCOPE_SERVICE_TOKEN"] = derive(secret, "horoscope")
        if service.name == "vyapar":
            values |= {
                # Development mode gives QA the test checkout. Members are still identified only by
                # their ForKhatri session, and /v1/dev is never answered publicly (see HostedApp).
                "DEV_MODE": "true" if qa else "false",
                "IDENTITY_PROVIDERS": "bearer,forkhatri",
                "IDENTITY_SERVICE_INTERNAL_URL": identity_url,
                "IDENTITY_SERVICE_KEY": key,
                "IDENTITY_SESSION_COOKIE": "__Host-fk_session",
                "DATABASE_URL": f"postgresql://{db_user}:{db_password}@{host}:{port}/{database}",
                "INTEGRATION_SECRET_KEY": derive(secret, "vyapar-integrations"),
                "ANALYTICS_PSEUDONYM_SECRET": derive(secret, "vyapar-analytics"),
                # Without these the service would use the placeholder values written in its public code.
                "VERIFICATION_IDENTIFIER_ENCRYPTION_KEY": derive(secret, "vyapar-verification"),
                "PAYMENT_WEBHOOK_SECRET": derive(secret, "vyapar-payment-webhook"),
                "WEBHOOK_ALLOW_PRIVATE_TARGETS": "false",
            }

    values |= {
        "DB_HOST": host,
        "DB_PORT": port,
        "DB_NAME": database,
        "DB_APP_USER": db_user,
        "DB_APP_PASSWORD": db_password,
    }
    prefix = f"{service.name.upper()}__"
    values |= {k[len(prefix):]: v for k, v in os.environ.items() if k.startswith(prefix)}
    return values


# --- uploaded files ----------------------------------------------------------


class MediaMirror:
    """Keeps a temporary folder in step with `<schema>.media` in the service's own database."""

    REFRESH_SECONDS = 3.0

    def __init__(self, dsn: str, schema: str, root: Path) -> None:
        self.dsn, self.schema, self.root = dsn, schema, root
        self.known: dict[str, tuple[int, int]] = {}
        self.seq = 0
        self.checked = 0.0
        self.pool = None
        self.lock = asyncio.Lock()

    async def start(self) -> None:
        import asyncpg

        self.pool = await asyncpg.create_pool(self.dsn, min_size=0, max_size=1, max_inactive_connection_lifetime=30)
        await self.pull(force=True)

    async def stop(self) -> None:
        if self.pool:
            await self.pool.close()

    def _stat(self, path: Path) -> tuple[int, int]:
        st = path.stat()
        return st.st_mtime_ns, st.st_size

    async def pull(self, *, force: bool = False) -> None:
        if not force and time.monotonic() - self.checked < self.REFRESH_SECONDS:
            return
        async with self.lock:
            rows = await self.pool.fetch(
                f"SELECT path, data, deleted, seq FROM {self.schema}.media WHERE seq > $1 ORDER BY seq", self.seq
            )
            for row in rows:
                target = (self.root / row["path"]).resolve()
                if self.root.resolve() not in target.parents:
                    continue
                if row["deleted"]:
                    target.unlink(missing_ok=True)
                    self.known.pop(row["path"], None)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(row["data"])
                    self.known[row["path"]] = self._stat(target)
                self.seq = row["seq"]
            self.checked = time.monotonic()

    async def push(self) -> None:
        """Save files the request just added, changed or removed, before its answer is sent."""
        async with self.lock:
            now = {p.relative_to(self.root).as_posix(): p for p in self.root.rglob("*") if p.is_file()}
            for name, path in now.items():
                stat = self._stat(path)
                if self.known.get(name) == stat:
                    continue
                await self.pool.execute(
                    f"INSERT INTO {self.schema}.media (path, data) VALUES ($1, $2) ON CONFLICT (path) DO UPDATE "
                    f"SET data = excluded.data, deleted = false, seq = nextval('{self.schema}.media_seq')",
                    name, path.read_bytes(),
                )
                self.known[name] = stat
            for name in [n for n in self.known if n not in now]:
                await self.pool.execute(
                    f"UPDATE {self.schema}.media SET data = ''::bytea, deleted = true, "
                    f"seq = nextval('{self.schema}.media_seq') WHERE path = $1", name,
                )
                del self.known[name]


# --- the ASGI application ----------------------------------------------------


# Never answered on the public address: service-to-service routes, development tools, API docs.
_PRIVATE = re.compile(r"^/+(internal|dev|v1/+dev|docs|redoc|openapi\.json)(/.*)?$", re.I)
_INTERNAL = re.compile(r"^/+internal(/.*)?$", re.I)
KEY_HEADER = b"x-forkhatri-service-key"

_ID = re.compile(r"/(?:[0-9a-f]{8}-[0-9a-f-]{27}|[0-9a-f]{16,}|\d+)(?=/|$)", re.I)
_LONG = re.compile(r"/[^/]{40,}(?=/|$)")
SLOW_MS = 1500


def route_of(path: str) -> str:
    """The path without ids or tokens, so logs count one route once and say nothing about a person."""
    return _LONG.sub("/:token", _ID.sub("/:id", path))


def request_log(service: str, method: str, path: str, status: int, ms: float) -> None:
    """One JSON line per request (deploy/vercel/latency.py turns them into p50/p95/p99).

    Never the query string, the body, a cookie or an address: those can say who the member is."""
    line = {
        "level": "error" if status >= 500 else "warning" if ms >= SLOW_MS else "info",
        "event": "request", "service": service, "method": method, "route": route_of(path), "status": status, "ms": round(ms),
    }
    print(json.dumps(line, separators=(",", ":")), flush=True)


def from_other_site(headers: list[tuple[bytes, bytes]]) -> bool:
    """A change sent by a page on someone else's website, using this member's sign-in cookie.

    The cookie is SameSite=Lax, which already stops this in current browsers; this is the second lock.
    Payment and other servers call without a cookie or browser headers, so they are not affected."""
    h = {k.lower(): v.decode("latin-1") for k, v in headers}
    if b"cookie" not in h:
        return False
    origin = h.get(b"origin")
    if origin in allowed_origins():
        return False
    where = h.get(b"sec-fetch-site")
    if where:
        return where not in ("same-origin", "none")
    return origin is not None and urlsplit(origin).netloc != h.get(b"host")


class HostedApp:
    def __init__(self, app, prefix: str, media: MediaMirror | None, service_key: str | None) -> None:  # noqa: ANN001
        self.app, self.prefix, self.media, self.service_key = app, prefix, media, service_key
        self.name = prefix.rsplit("/", 1)[-1]
        self._loop: asyncio.AbstractEventLoop | None = None
        self._context = None
        self._starting: asyncio.Lock | None = None

    async def _ensure_started(self) -> None:
        """Run the API's own startup once per instance, whether or not the runtime sends lifespan events."""
        loop = asyncio.get_running_loop()
        if self._loop is loop and self._context is not None:
            return
        if self._loop is not loop:
            self._loop, self._context, self._starting = loop, None, asyncio.Lock()
            if self.media:
                self.media.lock = asyncio.Lock()
        async with self._starting:
            if self._context is None:
                if self.media:
                    await self.media.start()
                context = self.app.router.lifespan_context(self.app)
                await context.__aenter__()
                self._context = context

    async def _lifespan(self, receive, send) -> None:  # noqa: ANN001
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                try:
                    await self._ensure_started()
                except Exception:
                    log.exception("startup failed")
                    await send({"type": "lifespan.startup.failed", "message": "startup failed, see the log"})
                    return
                await send({"type": "lifespan.startup.complete"})
            else:
                if self._context is not None:
                    await self._context.__aexit__(None, None, None)
                    self._context = None
                    if self.media:
                        await self.media.stop()
                await send({"type": "lifespan.shutdown.complete"})
                return

    async def __call__(self, scope, receive, send) -> None:  # noqa: ANN001
        if scope["type"] == "lifespan":
            await self._lifespan(receive, send)
            return
        if scope["type"] != "http":
            await self._serve(scope, receive, send)
            return
        began, status = time.perf_counter(), 500

        async def timed(message) -> None:  # noqa: ANN001
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                spent = f"app;dur={(time.perf_counter() - began) * 1000:.0f}".encode()
                message = {**message, "headers": [*message.get("headers", []), (b"server-timing", spent)]}
            await send(message)

        try:
            await self._serve(scope, receive, timed)
        finally:
            path = scope["path"].removeprefix(self.prefix) or "/"
            request_log(self.name, scope["method"], path, status, (time.perf_counter() - began) * 1000)

    async def _serve(self, scope, receive, send) -> None:  # noqa: ANN001
        await self._ensure_started()

        path = scope["path"]
        public = path == self.prefix or path.startswith(self.prefix + "/")
        scope = dict(scope)
        if public:
            path = path[len(self.prefix):] or "/"
            if _PRIVATE.match(path):
                if not self._platform_call(path, scope):
                    await self._not_found(scope, receive, send)
                    return
                # The modules take X-Forwarded-For as the sign of a public edge and refuse; this call
                # has just proved it holds the service key.
                scope["headers"] = [(k, v) for k, v in scope["headers"] if k.lower() != b"x-forwarded-for"]
            raw = scope.get("raw_path")
            head = self.prefix.encode()
            scope["path"] = path
            if raw and raw.startswith(head):
                scope["raw_path"] = raw[len(head):] or b"/"
        else:
            # Only a private Vercel binding reaches here. The modules refuse internal calls that
            # carry X-Forwarded-For (their sign of a public edge), which the binding adds.
            scope["headers"] = [(k, v) for k, v in scope["headers"] if k.lower() != b"x-forwarded-for"]

        changes = scope["type"] == "http" and scope["method"] in ("POST", "PUT", "PATCH", "DELETE")
        if public and changes and from_other_site(scope["headers"]):
            await self._answer(send, 403, b'{"detail":{"code":"origin_not_allowed","message":"This change came from another website."}}')
            return

        if self.media and scope["type"] == "http" and scope["method"] in ("GET", "HEAD"):
            await self.media.pull()
        writes = self.media and changes

        async def outgoing(message) -> None:  # noqa: ANN001
            if message["type"] == "http.response.start":
                if writes:
                    await self.media.push()
                if public:
                    message = {**message, "headers": [self._location(k, v) for k, v in message.get("headers", [])]}
            await send(message)

        await self.app(scope, receive, outgoing)

    def _platform_call(self, path: str, scope) -> bool:  # noqa: ANN001
        if not (self.service_key and _INTERNAL.match(path) and scope["type"] == "http"):
            return False
        presented = next((v for k, v in scope["headers"] if k.lower() == KEY_HEADER), b"")
        return hmac.compare_digest(presented, self.service_key.encode())

    def _location(self, key: bytes, value: bytes) -> tuple[bytes, bytes]:
        """A redirect the API makes to itself (a missing trailing slash) must keep the public prefix."""
        if key.lower() != b"location":
            return key, value
        parts = urlsplit(value.decode("latin-1"))
        hosts = {urlsplit(o).netloc for o in allowed_origins()}
        own = not parts.netloc or parts.netloc in hosts
        web = f"/{self.prefix.rsplit('/', 1)[-1]}"
        if own and not (parts.path.startswith((self.prefix, web + "/")) or parts.path in (web, "/")):
            query = f"?{parts.query}" if parts.query else ""
            return key, f"{self.prefix}{parts.path}{query}".encode("latin-1")
        return key, value

    async def _not_found(self, scope, receive, send) -> None:  # noqa: ANN001
        if scope["type"] == "websocket":
            await receive()
            await send({"type": "websocket.close", "code": 1008})
            return
        await self._answer(send, 404, b'{"detail":"Not Found"}')

    @staticmethod
    async def _answer(send, status: int, body: bytes) -> None:  # noqa: ANN001
        headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})


def limit_connections(maximum: int = 4) -> None:
    """The hosted database allows few connections, and every running function instance opens its own."""
    import asyncpg
    import sqlalchemy.ext.asyncio as sa
    from sqlalchemy.pool import NullPool

    open_pool, open_engine = asyncpg.create_pool, sa.create_async_engine
    # Supabase's shared ("transaction") pooler listens on 6543: many app copies share a few real
    # database connections. The direct/session address (5432) keeps its one-to-one connections.
    shared_pooler = os.environ.get("DB_PORT") == "6543"

    def create_pool(*args, **kw):  # noqa: ANN002, ANN003, ANN202
        kw["min_size"], kw["max_size"] = 0, min(kw.get("max_size", maximum), maximum)
        if shared_pooler:
            # The pooler hands a different database connection to each transaction, so nothing may
            # be remembered on one: no cached statements, no session settings (the role carries them).
            kw["statement_cache_size"] = 0
            if isinstance(kw.get("server_settings"), dict):
                kw["server_settings"] = {k: v for k, v in kw["server_settings"].items() if k != "search_path"} or None
        kw["max_inactive_connection_lifetime"] = 5
        return open_pool(*args, **kw)

    def create_async_engine(*args, **kw):  # noqa: ANN002, ANN003, ANN202
        if shared_pooler:
            # Idle connections to the shared pooler cost the database nothing, so keep two warm.
            kw["pool_size"], kw["max_overflow"], kw["pool_recycle"] = 2, 2, 300
        else:
            # Direct address: no idle pool, so a waiting function instance holds no connection (the
            # pooler allows about 15 per login and many warm instances would fill it).
            for k in ("pool_size", "max_overflow", "pool_recycle", "pool_timeout", "pool_pre_ping"):
                kw.pop(k, None)
            kw["poolclass"] = NullPool
        if shared_pooler:
            import uuid

            args_ = dict(kw.get("connect_args") or {})
            args_.update(
                statement_cache_size=0,
                prepared_statement_cache_size=0,
                prepared_statement_name_func=lambda: f"__asyncpg_{uuid.uuid4()}__",
            )
            kw["connect_args"] = args_
        return open_engine(*args, **kw)

    asyncpg.create_pool, sa.create_async_engine = create_pool, create_async_engine


def create(name: str) -> HostedApp:
    service = SERVICES[name]
    os.environ.update(settings_for(service))
    limit_connections()
    media = None
    if service.media_env:
        root = Path(tempfile.gettempdir()) / "forkhatri-media" / name
        root.mkdir(parents=True, exist_ok=True)
        os.environ[service.media_env] = str(root)
        e = os.environ
        media = MediaMirror(
            f"postgresql://{e['DB_APP_USER']}:{e['DB_APP_PASSWORD']}@{e['DB_HOST']}:{e['DB_PORT']}/{e['DB_NAME']}",
            service.media_schema,
            root,
        )
    # Every service names its package `app`; each runs in its own function, so there is no clash.
    sys.path[:0] = [str(ROOT / service.folder), str(ROOT / "shared/forkhatri-integrations")]
    key = None if name == "identity" else os.environ["PLATFORM_SERVICE_KEY"]
    return HostedApp(importlib.import_module("app.main").app, f"/api/{name}", media, key)
