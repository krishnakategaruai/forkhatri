# Sign up, sign in, sign out and the member's own settings (name, country,
# currency, time zone). Passwords are hashed with scrypt from the standard
# library, off the event loop. Sign-in never says whether an email exists.
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import re
import secrets
from zoneinfo import available_timezones

import asyncpg
from pydantic import BaseModel, Field, field_validator

from app.config import get_settings
from app.errors import ApiError
from app.integrations.identity.account_session import hash_token
from app.money import CURRENCIES, DEFAULT_CURRENCY, currency_for_country, known_currency

SESSION_DAYS = 30
_N, _R, _P = 2**15, 8, 1
_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32, maxmem=128 * 1024 * 1024)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(_scrypt(password, salt)).decode()}"


def verify_password(password: str, stored: str) -> bool:
    _, salt, digest = stored.split("$")
    return hmac.compare_digest(_scrypt(password, base64.b64decode(salt)), base64.b64decode(digest))


_DUMMY_HASH = hash_password(secrets.token_hex(16))  # an unknown email costs the same time as a wrong password


def _clean_email(v: str) -> str:
    v = v.strip()
    if not _EMAIL.match(v):
        raise ValueError("invalid email")
    return v


class SignUpIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=200)
    country: str | None = Field(default=None, pattern=r"^[A-Za-z]{2}$")
    timezone: str | None = Field(default=None, max_length=64)

    _email = field_validator("email")(_clean_email)


class SignInIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=200)


class AccountOut(BaseModel):
    member_id: str
    name: str
    email: str | None
    country: str | None
    currency: str
    timezone: str
    platform_currency: str = Field(description="What LetsConnect charges in (boosts, plans)")
    pay_steps: list[int] = Field(description="Round monthly amounts for a pay filter, in the member's currency, main units")


class AccountPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    country: str | None = Field(default=None, pattern=r"^[A-Za-z]{2}$")
    currency: str | None = None
    timezone: str | None = Field(default=None, max_length=64)


def _timezone(value: str | None) -> str | None:
    return value if value and value in available_timezones() else None


async def _limit(conn: asyncpg.Connection, key: str, window: int, limit: int, lang: str) -> None:
    if not await conn.fetchval("SELECT letsconnect_platform.check_and_increment($1, $2, $3)", key, window, limit):
        raise ApiError(429, "accounts.error.tooManyAttempts", lang)


async def _open_session(conn: asyncpg.Connection, member_id: str) -> str:
    token = secrets.token_urlsafe(32)
    await conn.execute("SELECT letsconnect_accounts.open_session($1, $2, $3)", hash_token(token), member_id, SESSION_DAYS)
    return token


async def sign_up(conn: asyncpg.Connection, body: SignUpIn, client_ip: str, lang: str) -> str:
    await _limit(conn, f"signup:ip:{client_ip}", 3600, 20, lang)
    member_id = "m_" + secrets.token_hex(10)
    password_hash = await asyncio.to_thread(hash_password, body.password)
    country = body.country.upper() if body.country else None
    created = await conn.fetchval(
        "SELECT letsconnect_accounts.create_account($1, $2, $3, $4, $5, $6, $7, $8)",
        member_id, body.email, password_hash, body.name.strip(), lang, country, currency_for_country(country),
        _timezone(body.timezone) or "UTC",
    )
    if not created:
        raise ApiError(409, "accounts.error.emailTaken", lang)
    return await _open_session(conn, member_id)


async def sign_in(conn: asyncpg.Connection, body: SignInIn, client_ip: str, lang: str) -> str:
    email_key = hashlib.sha256(body.email.strip().lower().encode()).hexdigest()[:24]
    await _limit(conn, f"signin:ip:{client_ip}", 900, 60, lang)
    await _limit(conn, f"signin:email:{email_key}", 900, 10, lang)
    row = await conn.fetchrow("SELECT * FROM letsconnect_accounts.find_login($1)", body.email.strip())
    ok = await asyncio.to_thread(verify_password, body.password, row["password_hash"] if row else _DUMMY_HASH)
    if row is None or not ok:
        raise ApiError(401, "accounts.error.wrongCredentials", lang)
    return await _open_session(conn, row["member_id"])


async def sign_out(conn: asyncpg.Connection, token: str) -> None:
    await conn.execute("SELECT letsconnect_accounts.close_session($1)", hash_token(token))


async def get_account(conn: asyncpg.Connection, member_id: str) -> AccountOut:
    row = await conn.fetchrow(
        "SELECT id, display_name, country, currency, timezone FROM letsconnect_identity.members WHERE id = $1", member_id)
    floor = CURRENCIES.get(row["currency"], CURRENCIES[DEFAULT_CURRENCY]).monthly_floor
    return AccountOut(platform_currency=get_settings().platform_currency, pay_steps=[floor // 2, floor, floor * 2, floor * 4], member_id=row["id"], name=row["display_name"], country=row["country"], currency=row["currency"],
                      timezone=row["timezone"], email=await conn.fetchval("SELECT letsconnect_accounts.my_email()"))


async def update_account(conn: asyncpg.Connection, member_id: str, body: AccountPatch, lang: str) -> AccountOut:
    if body.currency is not None and known_currency(body.currency) is None:
        raise ApiError(422, "accounts.error.currencyUnknown", lang, currencies=", ".join(CURRENCIES))
    if body.timezone is not None and _timezone(body.timezone) is None:
        raise ApiError(422, "accounts.error.timezoneUnknown", lang)
    await conn.execute(
        """UPDATE letsconnect_identity.members SET display_name = COALESCE($2, display_name), country = COALESCE($3, country),
                  currency = COALESCE($4, currency), timezone = COALESCE($5, timezone), updated_at = now() WHERE id = $1""",
        member_id, body.name.strip() if body.name else None, body.country.upper() if body.country else None,
        known_currency(body.currency), body.timezone)
    return await get_account(conn, member_id)


async def member_currency(conn: asyncpg.Connection, member_id: str) -> str:
    return await conn.fetchval("SELECT currency FROM letsconnect_identity.members WHERE id = $1", member_id) or "USD"
