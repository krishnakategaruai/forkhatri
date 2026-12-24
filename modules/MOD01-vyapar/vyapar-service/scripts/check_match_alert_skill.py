"""[V-5, 2026-12-09] "New match" alerts: said only when a skill is really shared.
The real strong-match pass runs twice inside one transaction that is rolled back,
so nothing reaches any real inbox. Every "strong_match" notification it writes must
be for a post that names at least one skill the member has.

    .venv/Scripts/python -X utf8 scripts/check_match_alert_skill.py
"""
import asyncio
import json
import os
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.notifications import run_strong_match_pass  # noqa: E402

failures = 0


def ok(name, cond, extra="") -> None:
    global failures
    failures += not cond
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")


async def main() -> None:
    conn = await asyncpg.connect(os.environ.get("VYAPAR_OWNER_DSN", "postgres://vyapar_owner:vyapar_owner_dev_password@localhost:5433/vyapar"))
    tr = conn.transaction()
    await tr.start()

    class _Pool:
        def acquire(self):
            class _C:
                async def __aenter__(self2):
                    return conn

                async def __aexit__(self2, *exc):
                    return False

            return _C()

    try:
        await conn.execute("DELETE FROM vyapar_platform.rate_limit_counter WHERE rate_limit_key LIKE 'notify:%'")
        # A member with skills and a nearby, fresh post that names no skill at all: never a strong match.
        member = await conn.fetchrow("SELECT id FROM vyapar_identity.members WHERE cardinality(capabilities) > 0 LIMIT 1")
        await conn.execute(
            """INSERT INTO vyapar_opportunities.opportunities (poster_id, title, type, compensation, location, source_segment, state, published_at, required_capabilities)
               SELECT id, 'Check: post naming no skill', 'local_service', '₹500 a day', 'Himayatnagar', 'community', 'active', now(), '{}'
                 FROM vyapar_identity.members WHERE id <> $1 LIMIT 1""", member["id"])
        await run_strong_match_pass(_Pool())
        await run_strong_match_pass(_Pool())
        new = await conn.fetch(
            "SELECT member_id, params FROM vyapar_integration.notifications WHERE created_at = now() AND kind = 'opportunity_match' AND template_id = 'strong_match'")
        bad = 0
        for n in new:
            p = n["params"] if isinstance(n["params"], dict) else json.loads(n["params"] or "{}")
            shared = await conn.fetchval(
                """SELECT cardinality(ARRAY((SELECT unnest(m.capabilities) UNION SELECT unnest(l.capabilities) FROM vyapar_listings.listings l WHERE l.owner_id = m.id AND l.state <> 'archived') INTERSECT SELECT unnest(o.required_capabilities)))
                     FROM vyapar_identity.members m, vyapar_opportunities.opportunities o WHERE m.id = $1 AND o.id = $2""",
                n["member_id"], p["opportunity_id"])
            bad += 0 if shared and shared > 0 else 1
        ok(f"every strong match ({len(new)} written) names a skill the member has", bad == 0, f"{bad} without")
        titles = await conn.fetchval(
            "SELECT count(*) FROM vyapar_integration.notifications WHERE created_at = now() AND title LIKE '%Check: post naming no skill%'")
        ok("a post that names no skill is never announced as a strong match", titles == 0, titles)
    finally:
        await tr.rollback()
        await conn.close()
    print("failures:", failures)
    sys.exit(1 if failures else 0)


asyncio.run(main())
