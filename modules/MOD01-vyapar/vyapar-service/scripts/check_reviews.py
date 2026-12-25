"""Reviews after the work ends, against a running Vyapar API (DEV_MODE=true).

m_rahul answers m_shreya's job post, both write, she marks it done, each reviews the
other: hidden until both are written, the right words for each side, shown on the
profile, one public answer, one reminder. Everything it creates is deleted.

    python scripts/check_reviews.py [--api http://127.0.0.1:8011]
    --prepare   stop when both may review and print the request id (for a browser test)
    --clean ID  delete what --prepare left
"""
from __future__ import annotations

import argparse
import asyncio
import sys
import uuid

import asyncpg
from check_contracts import RESULTS, Api, check, code, owner_dsn, settled

WORKER, HIRER, OTHER = "m_rahul", "m_shreya", "m_priya"


async def clean(db: asyncpg.Connection, eid: str) -> None:
    async with db.transaction():
        rids = [str(r["id"]) for r in await db.fetch("DELETE FROM vyapar_reviews.reviews WHERE interaction_id = $1 RETURNING id", uuid.UUID(eid))]
        await db.execute("DELETE FROM vyapar_reviews.review_invites WHERE interaction_id = $1", uuid.UUID(eid))
        like = [f"%{i}%" for i in [eid, *rids]]
        await db.execute("DELETE FROM vyapar_integration.notifications WHERE link LIKE ANY($1) OR params::text LIKE ANY($1) OR idempotency_key LIKE ANY($1)", like)
        for table in ("vyapar_enquiries.outbox_event", "vyapar_reviews.outbox_event"):
            await db.execute(f"DELETE FROM {table} WHERE payload::text LIKE ANY($1)", like)
        await db.execute("DELETE FROM vyapar_integration.audit_events WHERE object_id LIKE ANY($1) OR details::text LIKE ANY($1)", like)
        await db.execute("DELETE FROM vyapar_enquiries.enquiries WHERE id = $1", uuid.UUID(eid))


async def prepare(api: Api, db: asyncpg.Connection) -> str:
    opp = await db.fetchval(
        """SELECT o.id::text FROM vyapar_opportunities.opportunities o WHERE o.poster_id = $1 AND o.type = 'employment' AND o.state = 'active'
             AND NOT EXISTS (SELECT 1 FROM vyapar_enquiries.enquiries e WHERE e.opportunity_id = o.id AND e.sender_id = $2) ORDER BY o.created_at LIMIT 1""", HIRER, WORKER)
    st, e = api.call("POST", "/v1/enquiries", WORKER, {"opportunity_id": opp, "message": "I have done this work for three years and can start on Monday."})
    if st != 201:
        raise SystemExit(f"cannot apply: {st} {e}")
    eid = e["id"]
    st, _ = api.call("POST", f"/v1/enquiries/{eid}/accept", HIRER)
    for who, text in ((HIRER, "Good, please come on Monday at ten."), (WORKER, "Thank you, I will be there.")):
        st, out = api.call("POST", f"/v1/enquiries/{eid}/messages", who, {"body": text})
        check(st == 201, f"{who} writes a message ({st}{'' if st == 201 else f' {out}'})")
    for step in ("resolve",):
        st, out = api.call("POST", f"/v1/enquiries/{eid}/{step}", HIRER)
        check(st == 200, f"{step}: {st}{'' if st == 200 else f' {out}'}")
    await settled(db, "SELECT count(*) FROM vyapar_reviews.review_invites WHERE interaction_id = $1", uuid.UUID(eid), want=2)
    return eid


async def main(args) -> int:
    api, db = Api(args.api), await asyncpg.connect(owner_dsn())
    if args.clean:
        await clean(db, args.clean)
        await db.close()
        return 0
    eid = await prepare(api, db)
    if args.prepare:
        print(eid)
        await db.close()
        return 0
    try:
        def invite(who): return api.call("GET", f"/v1/reviews/invite/enquiry/{eid}", who)[1]
        def write(who, yes, tags, comment=None):
            return api.call("POST", "/v1/reviews", who, {"interaction_kind": "enquiry", "interaction_id": eid, "recommend": yes, "tags": tags, "comment": comment})
        w, h = invite(WORKER), invite(HIRER)
        check(w["can_review"] and h["can_review"], "both are asked")
        check(w["subject_role"] == "hirer" and "paid_as_agreed" in w["tags_positive"] and "quality" not in w["tags_positive"], "the worker is asked about pay, not about quality of work")
        check(h["subject_role"] == "worker" and "quality" in h["tags_positive"], "the hirer is asked about the work")
        check(not api.call("GET", f"/v1/reviews/invite/enquiry/{eid}", OTHER)[1]["can_review"], "nobody else is asked")

        # one reminder, in the last week only
        reminders = "SELECT count(*) FROM vyapar_integration.notifications WHERE template_id = 'reviewReminder' AND link LIKE $1"
        path = args.trust_pass
        if path:
            api.call("POST", path, HIRER)
            check(await db.fetchval(reminders, f"%{eid}") == 0, "no reminder with thirty days left")
            await db.execute("UPDATE vyapar_reviews.review_invites SET expires_at = now() + interval '5 days' WHERE interaction_id = $1", uuid.UUID(eid))
            api.call("POST", path, HIRER)
            api.call("POST", path, HIRER)
            check(await db.fetchval(reminders, f"%{eid}") == 2, "one reminder each in the last week, never two")

        check(code(write(WORKER, True, ["quality"])[1]) is not None and not invite(WORKER)["already_reviewed"], "a word from the other list is refused")
        profile = await db.fetchval("SELECT id::text FROM vyapar_listings.listings WHERE owner_id = $1 AND state IN ('active_unverified','active_verified')", WORKER)
        hirer_profile = await db.fetchval("SELECT id::text FROM vyapar_listings.listings WHERE owner_id = $1 AND state IN ('active_unverified','active_verified')", HIRER)
        def reviews(listing, who): return [r for r in api.call("GET", f"/v1/listings/{listing}/reviews", who)[1] if r["tags"] in (["quality", "on_time"], ["paid_late"])]
        before = api.call("GET", f"/v1/listings/{profile}", OTHER)[1]["reputation"]["interactions"]
        hirer_before = api.call("GET", f"/v1/listings/{hirer_profile}", OTHER)[1]["reputation"]["interactions"]

        st, _ = write(HIRER, True, ["quality", "on_time"], "Came on time each day and did careful work.")
        check(st == 201, "the hirer writes first")
        w = invite(WORKER)
        check(w["they_reviewed"] and not w["revealed"] and w["their_review"] is None, "the worker learns that there is one, not what it says")
        check(reviews(profile, WORKER) == [] and reviews(profile, OTHER) == [], "nobody else can read it yet")
        rid = str(await db.fetchval("SELECT id FROM vyapar_reviews.reviews WHERE interaction_id = $1 AND author_id = $2", uuid.UUID(eid), HIRER))
        check(api.call("POST", f"/v1/reviews/{rid}/reply", WORKER, {"reply": "Thank you"})[0] == 403, "it cannot be answered while hidden")
        check(await settled(db, "SELECT count(*) FROM vyapar_integration.notifications WHERE template_id = 'reviewWaiting' AND member_id = $1 AND link LIKE $2", WORKER, f"%{eid}", want=1) == 1, "the worker is told")

        st, _ = write(WORKER, False, ["paid_late"], "Good work place but the pay came two weeks late.")
        check(st == 201 and write(WORKER, False, [])[0] == 409, "the worker writes, once")
        w, h = invite(WORKER), invite(HIRER)
        check(w["their_review"]["comment"].startswith("Came on time") and h["their_review"]["tags"] == ["paid_late"], "now each reads the other's")
        seen = reviews(profile, OTHER)
        check(len(seen) == 1 and seen[0]["subject_role"] == "worker" and seen[0]["work_title"], "work done through a post shows on the worker's own profile")
        check(api.call("GET", f"/v1/listings/{profile}", OTHER)[1]["reputation"]["interactions"] == before + 1, "and counts there")
        hs = reviews(hirer_profile, OTHER)
        check(len(hs) == 1 and hs[0]["subject_role"] == "hirer", "the hirer's stands apart, as someone who hires")
        check(api.call("GET", f"/v1/listings/{hirer_profile}", OTHER)[1]["reputation"]["interactions"] == hirer_before, "and does not change the count for their own work")

        bad = str(await db.fetchval("SELECT id FROM vyapar_reviews.reviews WHERE interaction_id = $1 AND author_id = $2", uuid.UUID(eid), WORKER))
        check(api.call("POST", f"/v1/reviews/{bad}/reply", OTHER, {"reply": "Not true"})[0] == 403, "only the person it is about can answer")
        check(api.call("POST", f"/v1/reviews/{bad}/reply", HIRER, {"reply": " "})[0] == 422, "an empty answer is refused")
        check(api.call("POST", f"/v1/reviews/{bad}/reply", HIRER, {"reply": "Our bank was slow that month. It is paid now, sorry."})[0] == 201, "the hirer answers in public")
        check(api.call("POST", f"/v1/reviews/{bad}/reply", HIRER, {"reply": "Again"})[0] == 409, "once only")
        check(reviews(hirer_profile, OTHER)[0]["reply"].startswith("Our bank") and not reviews(hirer_profile, HIRER)[0]["can_reply"], "everyone reads the answer")
        check(await settled(db, "SELECT count(*) FROM vyapar_integration.notifications WHERE template_id = 'reviewReply' AND member_id = $1 AND idempotency_key LIKE $2", WORKER, f"%{bad}", want=1) == 1, "the writer is told")
    finally:
        await clean(db, eid)
        await db.close()
    failed = [label for ok, label in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--api", default="http://127.0.0.1:8011")
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--clean")
    p.add_argument("--trust-pass", default="/v1/trust/jobs/run", help="the dev path that runs the hourly trust pass now")
    sys.exit(asyncio.run(main(p.parse_args())))
