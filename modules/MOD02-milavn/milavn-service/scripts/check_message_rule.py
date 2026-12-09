"""[ML-2/ML-3, 2026-12-09] Who may message whom, and women-only groups approve each person.
Read-only checks against the development database, using the people already in it.

    .venv/Scripts/python -X utf8 scripts/check_message_rule.py
"""
import asyncio
import os
import sys

import asyncpg

DSN = os.environ.get("MILAVN_OWNER_DSN", "postgres://milavn_owner:milavn_owner_dev_password@localhost:5433/forkhatridb")
failures = 0


def ok(name, cond, extra="") -> None:
    global failures
    failures += not cond
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")


PAIRS = """
WITH pairs AS (
  SELECT x.member_id a, y.member_id b, x.status sa, y.status sb
    FROM milavn_activity.participation x JOIN milavn_activity.participation y
      ON x.occurrence_id = y.occurrence_id AND x.member_id < y.member_id),
shared AS (
  SELECT p.*, EXISTS (SELECT 1 FROM milavn_circle.circle_membership m1 JOIN milavn_circle.circle_membership m2 ON m1.circle_id = m2.circle_id
                       WHERE m1.member_id = p.a AND m2.member_id = p.b AND m1.left_at IS NULL AND m2.left_at IS NULL) AS circle,
         EXISTS (SELECT 1 FROM milavn_activity.occurrence o WHERE o.creator_member_id IN (p.a, p.b)) AS hosting
    FROM pairs p)
SELECT a, b, sa, sb FROM shared WHERE {where} LIMIT 20
"""


async def main() -> None:
    conn = await asyncpg.connect(DSN)
    try:
        # Tapping "Interested" is a bookmark: two people with no shared circle and no host between them may not message.
        rows = await conn.fetch(PAIRS.format(where="(sa = 'interested' OR sb = 'interested') AND NOT circle AND NOT hosting"))
        bad = [r for r in rows if await conn.fetchval("SELECT milavn_connect.can_message($1, $2)", r["a"], r["b"])]
        ok(f"'Interested' alone never opens messaging ({len(rows)} pairs)", not bad, len(bad))
        # Two confirmed spots in the same activity still may.
        rows = await conn.fetch(PAIRS.format(where="sa = 'going' AND sb = 'going'"))
        good = [r for r in rows if await conn.fetchval("SELECT milavn_connect.can_message($1, $2)", r["a"], r["b"])]
        ok(f"two people who are both going may message ({len(rows)} pairs)", rows and len(good) == len(rows), f"{len(good)}/{len(rows)}")
        defn = await conn.fetchval("SELECT pg_get_functiondef('milavn_connect.can_message(uuid,uuid)'::regprocedure)")
        ok("the rule no longer mentions 'interested'", "interested" not in defn)
        # A women-only group is never open to anyone who asks.
        loose = await conn.fetchval("SELECT count(*) FROM milavn_circle.circle WHERE women_only AND join_policy <> 'approval'")
        ok("every women-only group approves each person", loose == 0, loose)
    finally:
        await conn.close()
    print("failures:", failures)
    sys.exit(1 if failures else 0)


asyncio.run(main())
