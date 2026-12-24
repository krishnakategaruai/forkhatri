"""Activity: who applied to my posts, what waits for me, and that nobody sees
another member's numbers. In one transaction that is always rolled back.

    .venv/Scripts/python -X utf8 scripts/check_activity.py
"""
import asyncio
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import get_settings  # noqa: E402
from app.identity import AuthzContext  # noqa: E402
from app.services.activity import get_activity, get_waiting  # noqa: E402

POST = "00000000-0000-4000-8000-000000000101"  # Shreya's React post, one new applicant in the seeds
POSTER, OTHER = "m_shreya", "m_rahul"
failures = 0


def ok(name: str, cond: bool, extra="") -> None:
    global failures
    failures += not cond
    print(("PASS " if cond else "FAIL ") + name, extra if not cond else "")


async def main() -> None:
    conn = await asyncpg.connect(get_settings().database_url)
    tx = conn.transaction()
    await tx.start()

    async def as_(m: str) -> AuthzContext:
        await conn.execute("SELECT set_config('vyapar.authz_context', $1, true)", m)
        return AuthzContext(member_id=m)

    try:
        me = await as_(POSTER)
        before = await get_waiting(conn, me)
        ok("a new applicant waits for the poster", before.applicants >= 1, before)
        ok("total is the sum", before.total == before.applicants + before.requests + before.reviews + before.contracts + before.partnerships)
        act = await get_activity(conn, me)
        post = next(p for p in act.posted if p.id == POST)
        ok("the post says how many applied", (post.applicants or 0) >= 1 and (post.new_applicants or 0) >= 1, post)
        ok("a post with someone waiting comes first", bool(act.posted[0].new_applicants), act.posted[0])
        ok("the row knows its trade", "react" in post.skills and post.type == "employment", post)
        ok("both screens agree", act.waiting == before)

        await conn.execute("UPDATE vyapar_enquiries.enquiries SET stage = 'shortlisted' WHERE opportunity_id = $1 AND stage = 'new'", POST)
        after = await get_waiting(conn, me)
        ok("answering takes it off the list", after.applicants < before.applicants, after)
        post = next(p for p in (await get_activity(conn, me)).posted if p.id == POST)
        ok("the person still counts as applied", (post.applicants or 0) >= 1 and post.new_applicants == 0, post)

        other = await get_activity(conn, await as_(OTHER))
        ok("another member does not see the post as theirs", all(p.id != POST for p in other.posted))
        ok("nor its applicants", (await get_waiting(conn, await as_(OTHER))).applicants == 0)
    finally:
        await tx.rollback()
        await conn.close()
    print("failures:", failures)
    sys.exit(1 if failures else 0)


asyncio.run(main())
