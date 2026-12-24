"""Counsel tests run the real API against a real PostgreSQL.

They build their own database, `counsel_test`, from db/migrations and db/seeds.sql on the
server named in `.env`, and drop it afterwards; the development database is never touched.
Run: `python -m pytest` in counsel-service, after `bash db/init.sh` has created the roles.
Only sign-in is replaced: the session cookie is simply the member's id."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import asyncpg
import httpx
import pytest

TEST_DB = "counsel_test"
os.environ["DB_NAME"] = TEST_DB
os.environ["PAYMENT_PROVIDER"] = "mock"
os.environ["NOTIFICATION_CHANNELS"] = "inapp"
os.environ["AI_PROVIDER"] = "rules"

from app import db, identity  # noqa: E402
from app.components import limits  # noqa: E402
from app.main import app  # noqa: E402
from app.settings import get_settings  # noqa: E402

SERVICE = Path(__file__).resolve().parents[1]
ASHA, NEWBIE = "11111111-1111-1111-1111-111111111111", "a0000000-0000-4000-8000-000000000002"
MEERA, RAVI, ARJUN, NEHA, VIKRAM = (f"{str(n) * 8}-{str(n) * 4}-{str(n) * 4}-{str(n) * 4}-{str(n) * 12}" for n in (3, 4, 6, 7, 2))
ADMIN = "ad000000-0000-4000-8000-000000000001"
IDEA, GST, LEGAL, CAREER = (f"50000000-0000-4000-8000-0000000000{n}" for n in ("01", "11", "31", "41"))


def _dsn(user: str, password: str, name: str) -> str:
    s = get_settings()
    return f"postgresql://{user}:{password}@{s.db_host}:{s.db_port}/{name}"


def _env() -> dict[str, str]:
    lines = (SERVICE / ".env").read_text(encoding="utf-8").splitlines()
    return {**dict(x.split("=", 1) for x in lines if "=" in x and not x.startswith("#")), **os.environ}


@pytest.fixture(scope="session", autouse=True)
async def database():
    env = _env()
    admin_dsn = lambda name: _dsn(env["DB_ADMIN_USER"], env["DB_ADMIN_PASSWORD"], name)  # noqa: E731
    admin = await asyncpg.connect(admin_dsn("postgres"))
    await admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
    await admin.execute(f"CREATE DATABASE {TEST_DB} OWNER {env['DB_OWNER_USER']}")
    ext = await asyncpg.connect(admin_dsn(TEST_DB))
    await ext.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    await ext.close()
    owner = await asyncpg.connect(_dsn(env["DB_OWNER_USER"], env["DB_OWNER_PASSWORD"], TEST_DB))
    for f in [*sorted((SERVICE / "db/migrations").glob("*.sql")), SERVICE / "db/seeds.sql"]:
        await owner.execute(f.read_text(encoding="utf-8"))
    await owner.close()
    await db.open_pool()
    yield
    await db.close_pool()
    await admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
    await admin.close()


@pytest.fixture(autouse=True)
def signed_in_by_id(monkeypatch):
    async def resolve(token):
        if not token:
            return None
        return identity.Actor(member_id=UUID(token), display_name=f"Member {token[:4]}", language="en", is_admin=token == ADMIN)

    monkeypatch.setattr(identity, "resolve", resolve)
    limits._hits.clear()


class Client:
    def __init__(self, member: str | None):
        cookies = {get_settings().platform_session_cookie: member} if member else {}
        self.http = httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test", cookies=cookies)

    async def __call__(self, method: str, path: str, body=None, expect: int | None = None, code: str | None = None, **kw):
        r = await self.http.request(method, path, json=body, **kw)
        if code:
            assert r.status_code >= 400 and r.json()["detail"]["code"] == code, r.text
        else:
            assert r.status_code == expect if expect else r.status_code < 300, (r.status_code, r.text)
        return r.json() if "json" in r.headers.get("content-type", "") else r


@pytest.fixture
def as_member():
    return Client


async def make_booking(*, seeker=ASHA, service=IDEA, starts: timedelta, status="confirmed", purchase=None, minutes=45) -> str:
    """A paid booking at any moment, past or future, as the API would have stored it."""
    start = datetime.now(timezone.utc) + starts
    async with db.tx() as conn:
        s = await conn.fetchrow("SELECT * FROM service WHERE id=$1", UUID(service))
        policy = await conn.fetchval("SELECT value FROM platform_setting WHERE key='cancellation_policy'")
        fee = s["price_minor"] // 10
        # Tests share consultants: clear earlier bookings that would overlap this time.
        await conn.execute("UPDATE booking SET status='expired' WHERE provider_id=$1 AND status IN ('pending_payment','confirmed','in_progress')", s["provider_id"])
        bid = await conn.fetchval(
            "INSERT INTO booking (service_id, provider_id, seeker_id, starts_at, ends_at, status, service_title, duration_min, currency, gross_minor, "
            "platform_fee_minor, provider_payable_minor, cancellation_policy, purchase_id) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,'INR',$9,$10,$11,$12,$13) RETURNING id",
            s["id"], s["provider_id"], UUID(seeker), start, start + timedelta(minutes=minutes), status, s["title"], minutes, s["price_minor"], fee, s["price_minor"] - fee, policy, purchase)
        if not purchase:
            await conn.execute("INSERT INTO payment (booking_id, provider_name, external_ref, amount_minor, currency, status) VALUES ($1,'mock',$2,$3,'INR',$4)",
                               bid, f"ref_{bid}", s["price_minor"], "created" if status in ("pending_payment", "expired") else "succeeded")
    return str(bid)


async def in_room(booking: str, member: str, start_min: float, end_min: float | None) -> None:
    """The member was in the room between these minutes after the booked start (None: never left)."""
    at = await db.fetchval("SELECT starts_at FROM booking WHERE id=$1", UUID(booking))
    await db.execute("INSERT INTO session_event (booking_id, member_id, kind, at) VALUES ($1,$2,'joined',$3)", UUID(booking), UUID(member), at + timedelta(minutes=start_min))
    if end_min is not None:
        await db.execute("INSERT INTO session_event (booking_id, member_id, kind, at) VALUES ($1,$2,'left',$3)", UUID(booking), UUID(member), at + timedelta(minutes=end_min))


async def row(booking: str) -> dict:
    return dict(await db.fetchrow("SELECT * FROM booking WHERE id=$1", UUID(booking)))


async def refunds(booking: str) -> list[int]:
    return [-r["amount_minor"] for r in await db.fetch("SELECT amount_minor FROM ledger_entry WHERE booking_id=$1 AND kind='refund'", UUID(booking))]
