"""Runtime configuration for the ForKhatri Identity & Trust Service.

Every environment-specific value binds to `.env` (placeholders in `.env.example`,
docs/ParentApp/07-tech-reqs.md TR24). Production refuses to start while any
development-only switch or placeholder secret is still in place.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_DIR = Path(__file__).resolve().parents[2]
LANGUAGES = ("en", "hi", "te", "mr", "kn")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=SERVICE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "production"] = "development"

    db_host: str = "localhost"
    db_port: int = 5433
    db_name: str = "forkhatri_identity"
    db_app_user: str = "identity_app"
    db_app_password: str = "identity_app_dev_password"
    db_pool_size: int = 10

    api_host: str = "127.0.0.1"
    api_port: int = 8100
    cors_allowed_origins: list[str] = [
        "http://localhost:3100",
        "http://127.0.0.1:3100",
        "http://localhost:3000",
        "http://localhost:3001",
        # Vyapar (MOD01), which follows the member's ForKhatri language.
        "http://localhost:3011",
        # Counsel (MOD04)
        "http://localhost:3014",
    ]

    session_cookie_name: str = "fk_session"
    session_cookie_secure: bool = False
    session_ttl_days: int = 30
    # Optional, decoupled from any specific host: unset (the default) leaves the
    # cookie host-only, exactly today's behaviour. Set only to let the session
    # cookie ride across sibling hosts that share a real parent domain (e.g. every
    # module tunnelled under one owned domain) — never a public suffix such as
    # trycloudflare.com, which browsers refuse to accept as a cookie Domain.
    session_cookie_domain: str = ""
    # "lax" (default) matches today's behaviour. A deployment that fronts every
    # module behind separate hostnames and needs cross-site fetch to carry the
    # cookie can raise this to "none" (paired with SESSION_COOKIE_SECURE=true) —
    # this stays a plain setting, not a code change, so any hosting arrangement
    # can be supported without editing this service.
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    otp_pepper: str = "CHANGE_ME_dev_otp_pepper"
    otp_ttl_seconds: int = 300
    otp_max_attempts: int = 5
    otp_resend_seconds: int = 30
    otp_verified_grace_seconds: int = 600
    dev_expose_otp: bool = True
    # [TR19] console = log the code (development only); disabled = the channel is
    # not offered (`503 delivery_unavailable`); resend = Resend's HTTP email API.
    # shared = ForKhatri's shared messaging library (shared/forkhatri-integrations);
    # SHARED_SMS_SENDER / SHARED_EMAIL_SENDER name its adapter (a vendor once registered there).
    sms_provider: Literal["console", "disabled", "shared"] = "console"
    email_provider: Literal["console", "disabled", "resend", "shared"] = "console"
    shared_sms_sender: str = "disabled"
    shared_email_sender: str = "disabled"
    # India's DLT-registered template id for the sign-in SMS (needed by every Indian SMS vendor).
    sms_dlt_template_id: str = ""
    resend_api_key: str = ""
    resend_api_url: str = "https://api.resend.com/emails"
    # "ForKhatri <no-reply@example.in>"; the domain must be verified in Resend.
    email_from: str = ""
    delivery_timeout_seconds: float = 10.0

    # Deployment kit local rehearsal over plain http://localhost only: lets a
    # production build use `fk_session` without Secure. Never set on a real host.
    local_http_test: bool = False

    # Development tools (07-tech-reqs.md "Development tools"): the `/dev/v1` router
    # that switches the signed-in member without a password. Mounted only when
    # ENVIRONMENT=development, DEV_TOOLS_ENABLED=true and LOCAL_HTTP_TEST is off.
    # Production refuses to start with it enabled.
    dev_tools_enabled: bool = False
    # Optional (at least 32 characters): lets non-browser tests receive the session
    # token in the response body by sending `X-ForKhatri-Dev-Token`.
    dev_tools_token: str = ""

    # [TR20] Contract defaults. Local .env may raise the per-IP and per-member
    # values because every local browser test shares 127.0.0.1 and two seeded members.
    rate_limit_window_seconds: int = 900
    rate_limit_code_per_identifier: int = 5
    rate_limit_code_per_ip: int = 30
    rate_limit_verify_per_challenge: int = 10
    rate_limit_password_per_identifier: int = 10
    rate_limit_password_per_ip: int = 30

    service_keys: dict[str, str] = {
        "mangaly": "CHANGE_ME_dev_mangaly_service_key",
        "milavn": "CHANGE_ME_dev_milavn_service_key",
        "vyapar": "CHANGE_ME_dev_vyapar_service_key",
        "counsel": "CHANGE_ME_dev_counsel_service_key",
    }
    services_receiving_identifiers: list[str] = ["mangaly"]

    module_entry_urls: dict[str, str] = {
        "mangaly": "http://localhost:3000",
        "milavn": "http://localhost:3001",
        "vyapar": "http://localhost:3011",
        "counsel": "http://localhost:3014",
    }

    # Members dashboard (GET /v1/insights, open to every signed-in member).
    # Where the platform asks each module for the facts it owns (gender, age, city),
    # server to server with that module's service key. Environment configuration only
    # (MODULE_API_URLS in `.env`), never a code default: a module not configured is
    # simply not asked, and the dashboard says its numbers are missing.
    module_api_urls: dict[str, str] = {}
    insights_timeout_seconds: float = 5.0

    # Admin & Governance Console (ADR-012, TR-PLAT-01): module APIs whose admin views the
    # console federates, in addition to MODULE_API_URLS (a module may offer admin views
    # before it answers the members dashboard, e.g. Vyapar). Environment only.
    admin_module_api_urls: dict[str, str] = {}
    admin_gateway_timeout_seconds: float = 8.0

    # Account deletion (docs/ParentApp/ACCOUNT-DELETION.md): where identity asks each module to
    # erase a member (POST /internal/v1/members/{id}/erase). Environment only
    # (ERASE_MODULE_API_URLS); entries here win over MODULE_API_URLS / ADMIN_MODULE_API_URLS, so a
    # deployment can point erasure at a private network address. Every module in SERVICE_KEYS
    # must be reachable by one of the three, otherwise its deletion row stays failed (never skipped).
    erase_module_api_urls: dict[str, str] = {}
    # Samaj Notices (docs/ParentApp/SAMAJ-NOTICES.md): notices between Samajs.
    # Per Samaj (the central committee counts as one), per calendar day (IST).
    notices_daily_limit_per_samaj: int = 3
    # The same text from the same Samaj within this window is refused.
    notices_duplicate_window_minutes: int = 60
    # A reminder to the people who haven't read a notice, at most this often.
    notices_remind_gap_hours: int = 12
    # The message outside the app, through the shared messaging utility
    # (shared/forkhatri-integrations): channel and adapter name. "disabled" until a
    # WhatsApp/SMS vendor is chosen (BACKLOG V3/V4); "console" logs it in development.
    notices_outbound_channel: Literal["whatsapp", "sms"] = "whatsapp"
    notices_outbound_sender: str = "disabled"
    # Where a notice message links to (the ForKhatri entrance). Environment configuration.
    entrance_url: str = "http://localhost:3100"
    erase_timeout_seconds: float = 60.0
    # One-way tombstone for deleted members (HMAC-SHA256 of the member id). Real secret in production.
    deletion_tombstone_pepper: str = "CHANGE_ME_dev_deletion_tombstone_pepper"
    deletion_retry_interval_seconds: int = 30
    deletion_retry_window_days: int = 7
    deletion_rate_limit_per_hour: int = 3

    @property
    def erase_modules(self) -> dict[str, str | None]:
        """Every registered module (those holding a service key) and its erase base URL, if configured."""
        urls = {**self.admin_modules, **self.erase_module_api_urls}
        return {module: urls.get(module) for module in self.service_keys}

    @property
    def admin_modules(self) -> dict[str, str]:
        return {**self.module_api_urls, **self.admin_module_api_urls}

    @property
    def dev_tools_active(self) -> bool:
        """The development member switcher is mounted only here, never in production or a rehearsal."""
        return self.environment == "development" and self.dev_tools_enabled and not self.local_http_test

    @model_validator(mode="after")
    def _production_guard(self) -> Settings:
        if self.environment != "production":
            return self
        problems: list[str] = []
        if self.dev_tools_enabled:
            problems.append("DEV_TOOLS_ENABLED must be false")
        if not self.local_http_test:
            if not self.session_cookie_secure:
                problems.append("SESSION_COOKIE_SECURE must be true")
            if not self.session_cookie_name.startswith("__Host-"):
                problems.append("SESSION_COOKIE_NAME must use the __Host- prefix")
            if self.session_cookie_domain:
                problems.append("SESSION_COOKIE_DOMAIN must be unset — the __Host- prefix forbids a Domain attribute")
            if self.session_cookie_samesite == "none":
                problems.append("SESSION_COOKIE_SAMESITE must not be none in production")
        if self.dev_expose_otp:
            problems.append("DEV_EXPOSE_OTP must be false")
        if (
            "CHANGE_ME" in self.otp_pepper
            or len(self.otp_pepper) < 32
            or any("CHANGE_ME" in k or len(k) < 32 for k in self.service_keys.values())
        ):
            problems.append("OTP_PEPPER and SERVICE_KEYS must be real secrets of at least 32 characters")
        if "CHANGE_ME" in self.deletion_tombstone_pepper or len(self.deletion_tombstone_pepper) < 32:
            problems.append("DELETION_TOMBSTONE_PEPPER must be a real secret of at least 32 characters")
        if "console" in (self.sms_provider, self.email_provider):
            problems.append("SMS_PROVIDER and EMAIL_PROVIDER must not be console (use a real provider or disabled)")
        if self.email_provider == "resend" and (not self.resend_api_key or "CHANGE_ME" in self.resend_api_key):
            problems.append("RESEND_API_KEY is required when EMAIL_PROVIDER=resend")
        if self.email_provider == "resend" and "@" not in self.email_from:
            problems.append("EMAIL_FROM is required when EMAIL_PROVIDER=resend")
        if problems:
            raise ValueError("; ".join(problems))
        return self

    @property
    def sqlalchemy_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.db_app_user}:{self.db_app_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
