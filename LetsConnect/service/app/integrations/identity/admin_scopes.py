# [IMP-ADMIN — Admin & Governance Console, ADR-012 / TR-PLAT-01] Host admin
# scopes -> LetsConnect operator permissions.
#
# The host platform grants console access as scopes on the resolved session
# (ForKhatri: `admin_scopes` in POST /internal/v1/sessions/resolve). LetsConnect's
# own authorization — the route chokepoints and the RLS helper
# letsconnect_identity.is_operator(permission) — speaks five permission names, the
# same ones members.operator_permissions holds. This table is the one place
# the two vocabularies meet; the core never reads a host scope name.
#
# Unknown scopes are ignored (another module's `milavn.moderate`, or a scope
# LetsConnect does not know yet), so a host adding scopes can never widen LetsConnect
# access by accident.
from __future__ import annotations

from collections.abc import Iterable

SCOPE_MODERATE = "letsconnect.moderate"
SCOPE_VERIFY = "letsconnect.verify"
SCOPE_COMMERCIAL = "letsconnect.commercial"
SCOPE_ANALYTICS = "letsconnect.analytics"

ADMIN_SCOPE_PERMISSIONS: dict[str, frozenset[str]] = {
    SCOPE_MODERATE: frozenset({"moderation", "content"}),
    SCOPE_VERIFY: frozenset({"verification"}),
    SCOPE_COMMERCIAL: frozenset({"commercial"}),
    SCOPE_ANALYTICS: frozenset({"analytics"}),
}

# The permission names the database accepts (members.operator_permissions
# CHECK and letsconnect_identity.session_permissions()).
OPERATOR_PERMISSIONS: frozenset[str] = frozenset({"verification", "content", "commercial", "analytics", "moderation"})


def permissions_for_scopes(scopes: Iterable[str] | None) -> frozenset[str]:
    if not scopes:
        return frozenset()
    granted: set[str] = set()
    for scope in scopes:
        if isinstance(scope, str):
            granted |= ADMIN_SCOPE_PERMISSIONS.get(scope.strip(), frozenset())
    return frozenset(granted)


def parse_scope_list(value: str | None) -> list[str]:
    """`"letsconnect.moderate, letsconnect.verify"` -> ["letsconnect.moderate", "letsconnect.verify"]."""
    return [s.strip() for s in (value or "").split(",") if s.strip()]
