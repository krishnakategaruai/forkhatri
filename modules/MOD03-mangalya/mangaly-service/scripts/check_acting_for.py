"""Live checks for FR138 - a sibling or relative may send requests for the candidate
once the family says so (migration 069, owner decision 2026-12-09, FUNCTION-CHALLENGES M-1).

Real product flow with development people: Ananya Reddy is the candidate, Lakshmi her mother.
Rahul (a development member) is invited into Ananya's circle as her brother. What the
check insists on:

  * a brother starts as "suggest only": he is refused when he sends a request for her;
  * he can ask; Ananya and her mother can see the ask and answer it, he cannot answer himself;
  * once Ananya says yes he can send, and the request still says who sent it;
  * he cannot ANSWER requests that come in while a parent is in the circle;
  * Ananya can take the right away, and a refused ask can be made again;
  * the database rules for a profile still run by its maker (no parent or guardian in the
    circle) - tried inside a transaction that is rolled back.

Every row this check creates (profile, invitation, membership, connection, notifications)
is removed before it exits: the development database is the one the product owner clicks
through.

    python -m scripts.check_acting_for

Set MANGALY_CHECK_API to check a different instance (default http://127.0.0.1:8000).
"""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime, timezone

import asyncpg

from scripts import _check_support as support
from scripts._check_support import Client, Results, services_up

support.API = os.environ.get("MANGALY_CHECK_API", support.API)

ANANYA_ID = "2232df40-b6c9-45ef-bb49-6054c00464b5"
LAKSHMI_ID = "a0000000-0000-4000-8000-000000000003"
RAHUL_PHONE = "+919000000002"
# A development groom Ananya has no history with (searchable, looking for a bride).
TARGET_ID = "b1000000-0000-4000-8000-000000000106"
SOME_REQUEST = "00000000-0000-4000-8000-0000000000f1"


def sign_in(phone: str, password: str) -> Client:
    client = Client()
    status, body = client.json(
        "POST", f"{support.IDENTITY}/v1/auth/password", {"identifier": phone, "password": password}
    )
    if status != 200:
        raise RuntimeError(f"sign-in failed for {phone}: {status} {body}")
    return client


def _context(client: Client, candidate: str) -> dict | None:
    status, body = client.json("GET", f"{support.API}/home-circle/contexts")
    if status != 200:
        return None
    return next((c for c in body["circles"] if c["candidate_account_id"] == candidate), None)


async def _cleanup(connection_ids: list[str], membership_ids: list[str], invitation_ids: list[str], since: datetime) -> list[str]:
    left: list[str] = []
    conn = await asyncpg.connect(support.OWNER_DSN)
    try:
        async with conn.transaction():
            if connection_ids:
                await conn.execute(
                    "DELETE FROM mangaly_communication.message WHERE conversation_id IN "
                    "(SELECT id FROM mangaly_communication.conversation WHERE connection_id = ANY($1::uuid[]))",
                    connection_ids,
                )
                await conn.execute(
                    "DELETE FROM mangaly_communication.conversation WHERE connection_id = ANY($1::uuid[])",
                    connection_ids,
                )
                await conn.execute(
                    "DELETE FROM mangaly_authz.grant WHERE source_reference_id = ANY($1::uuid[])", connection_ids
                )
                await conn.execute(
                    "DELETE FROM mangaly_connection.connection_request WHERE id = ANY($1::uuid[])", connection_ids
                )
            if membership_ids:
                await conn.execute(
                    "DELETE FROM mangaly_authz.grant WHERE source_reference_id = ANY($1::uuid[])", membership_ids
                )
                await conn.execute(
                    "DELETE FROM mangaly_home_circle.membership WHERE id = ANY($1::uuid[])", membership_ids
                )
            if invitation_ids:
                await conn.execute(
                    "DELETE FROM mangaly_home_circle.invitation WHERE id = ANY($1::uuid[])", invitation_ids
                )
            await conn.execute(
                "DELETE FROM mangaly_notification.inbox_entry WHERE created_at >= $1 AND kind IN "
                "('acting_requested','acting_granted','acting_declined','acting_removed',"
                "'invitation_received','invitation_accepted','request_received','request_accepted')",
                since,
            )
        if membership_ids:
            left += [
                str(r[0])
                for r in await conn.fetch(
                    "SELECT id FROM mangaly_home_circle.membership WHERE id = ANY($1::uuid[])", membership_ids
                )
            ]
    except Exception as exc:  # noqa: BLE001 - report, never hide, a cleanup that did not finish
        left.append(f"cleanup error: {exc}")
    finally:
        await conn.close()
    return left


async def _maker_rules(results: Results) -> None:
    """The database rules for a profile still run by its maker. One transaction,
    always rolled back: Ananya's row is borrowed, her mother is taken out of the
    circle, and a brother is made the maker of a profile her own account has not
    taken over."""
    conn = await asyncpg.connect(support.OWNER_DSN)
    try:
        tx = conn.transaction()
        await tx.start()
        try:
            cand = ANANYA_ID
            maker = "00000000-0000-4000-8000-0000000000a1"
            other = "00000000-0000-4000-8000-0000000000a2"
            parent = "00000000-0000-4000-8000-0000000000a3"
            await conn.execute(
                "UPDATE mangaly_profile.profile SET created_by_account_id = $2, claimed_at = NULL WHERE account_id = $1",
                cand,
                maker,
            )
            await conn.execute(
                "UPDATE mangaly_home_circle.membership SET status = 'removed' "
                "WHERE candidate_profile_id = $1 AND relationship_type::text IN ('parent', 'guardian')",
                cand,
            )
            for who, role, relation, acting, source in (
                (maker, "sibling", "brother", "granted", "maker"),
                (other, "sibling", "sister", "none", None),
            ):
                await conn.execute(
                    "INSERT INTO mangaly_home_circle.membership (candidate_profile_id, member_account_id, "
                    "relationship_type, status, relation, acting_status, acting_source) "
                    "VALUES ($1, $2, $3::mangaly_home_circle.relationship_type, 'active', $4, $5, $6)",
                    cand, who, role, relation, acting, source,
                )

            async def may(fn: str, who: str) -> bool:
                return bool(await conn.fetchval(f"SELECT mangaly_home_circle.{fn}($1, $2)", who, cand))

            results.check("The maker (a brother) may decide who sends while the profile is still his to run", await may("may_decide_acting", maker))
            results.check("…and may answer incoming requests when no parent or guardian is in the circle", await may("may_answer_for", maker))
            results.check(
                "A sister who only joined may do neither",
                not await may("may_decide_acting", other) and not await may("may_answer_for", other),
            )
            await conn.execute(
                "INSERT INTO mangaly_home_circle.membership (candidate_profile_id, member_account_id, "
                "relationship_type, status, relation) VALUES ($1, $2, 'parent', 'active', 'mother')",
                cand, parent,
            )
            results.check("Once a parent is in the circle, the maker no longer answers incoming requests", not await may("may_answer_for", maker))
            results.check("…but the parent does", await may("may_answer_for", parent))
            results.check("…and the maker may still decide who sends", await may("may_decide_acting", maker))
            await conn.execute("UPDATE mangaly_profile.profile SET claimed_at = now() WHERE account_id = $1", cand)
            results.check("When the candidate takes the profile over, the maker no longer decides", not await may("may_decide_acting", maker))
        finally:
            await tx.rollback()
    finally:
        await conn.close()


def main() -> int:
    print("\nMangaly - a sibling acts for the candidate (FR138)\n")
    if not services_up():
        print(f"  The Mangaly API ({support.API}) or the ForKhatri identity service is not running.")
        return 2

    since = datetime.now(timezone.utc)
    results = Results()
    created: list[str] = []
    memberships: list[str] = []
    invitations: list[str] = []

    try:
        ananya = sign_in("+919000000001", "MangalyDev123!")
        rahul = sign_in(RAHUL_PHONE, "MangalyDev123!")
        lakshmi = sign_in("+919999900003", "ForKhatri-dev-2026")
        send = {"target_account_id": TARGET_ID, "on_behalf_of_account_id": ANANYA_ID}

        # -- Rahul joins Ananya's circle as her brother -----------------------
        status, inv = ananya.json(
            "POST", f"{support.API}/home-circle/invite", {"invitee_identifier": RAHUL_PHONE, "relation": "brother"}
        )
        results.check("Ananya invites Rahul as her brother (201)", status == 201, f"{status} {inv}")
        if status != 201:
            return results.finish()
        invitations.append(inv["invitation_id"])
        status, acc = rahul.json("POST", f"{support.API}/home-circle/invitations/{inv['invitation_id']}/accept")
        results.check("Rahul accepts (201)", status == 201, f"{status} {acc}")
        if status != 201:
            return results.finish()
        membership = acc["membership_id"]
        memberships.append(membership)

        ctx = _context(rahul, ANANYA_ID)
        results.check(
            "A brother who only joined starts as suggest-only",
            ctx is not None and ctx["acting_status"] == "none" and ctx["can_send"] is False and ctx["can_answer"] is False,
            ctx,
        )
        status, body = rahul.json("POST", f"{support.API}/connections", send)
        results.check("...and is refused when he sends a request for her (403)", status == 403, f"{status} {body}")

        # -- He asks; the family answers --------------------------------------
        status, body = rahul.json("POST", f"{support.API}/home-circle/members/{membership}/acting/ask")
        results.check("Rahul asks to look after her search (200)", status == 200 and body["acting_status"] == "requested", f"{status} {body}")
        status, _ = rahul.json("POST", f"{support.API}/home-circle/members/{membership}/acting/ask")
        results.check("Asking twice is refused (404)", status == 404, status)
        status, body = rahul.json("POST", f"{support.API}/home-circle/members/{membership}/acting", {"status": "granted"})
        results.check("Rahul cannot approve himself (404)", status == 404, f"{status} {body}")
        status, pending = ananya.json("GET", f"{support.API}/home-circle/acting/pending")
        results.check(
            "Ananya sees the ask, with his name",
            status == 200 and any(p["membership_id"] == membership and p["member_name"] for p in pending),
            pending,
        )
        status, pending = lakshmi.json("GET", f"{support.API}/home-circle/acting/pending")
        results.check("Her mother sees it too", status == 200 and any(p["membership_id"] == membership for p in pending), pending)
        status, pending = rahul.json("GET", f"{support.API}/home-circle/acting/pending")
        results.check("Rahul does not see his own ask as something to answer", status == 200 and pending == [], pending)

        # -- A refused ask can be made again ----------------------------------
        status, body = lakshmi.json("POST", f"{support.API}/home-circle/members/{membership}/acting", {"status": "declined"})
        results.check("Her mother says not yet (200)", status == 200 and body["acting_status"] == "declined", f"{status} {body}")
        status, body = rahul.json("POST", f"{support.API}/home-circle/members/{membership}/acting/ask")
        results.check("Rahul may ask again after a refusal (200)", status == 200, f"{status} {body}")

        # -- Ananya says yes ---------------------------------------------------
        status, body = ananya.json("POST", f"{support.API}/home-circle/members/{membership}/acting", {"status": "granted"})
        results.check("Ananya says yes (200)", status == 200 and body["acting_status"] == "granted", f"{status} {body}")
        ctx = _context(rahul, ANANYA_ID)
        results.check("Rahul can now send for her", ctx is not None and ctx["can_send"] is True and ctx["acting_status"] == "granted", ctx)
        results.check("...but still cannot answer incoming requests while her mother is in the circle", ctx is not None and ctx["can_answer"] is False, ctx)
        lctx = _context(lakshmi, ANANYA_ID)
        results.check("Her mother can answer", lctx is not None and lctx["can_answer"] is True and lctx["can_send"] is True, lctx)

        status, sent = rahul.json("POST", f"{support.API}/connections", send)
        results.check("Rahul sends a request for Ananya (201)", status == 201, f"{status} {sent}")
        if status == 201:
            created.append(sent["id"])
            results.check(
                "It is Ananya's request and records that her brother sent it",
                sent["subject_account_id"] == ANANYA_ID and sent["acting_account_id"] != ANANYA_ID and sent["sent_by_family"] is True,
                sent,
            )
            status, ananya_sent = ananya.json("GET", f"{support.API}/connections/sent")
            results.check(
                "Ananya sees what her brother sent in her name",
                isinstance(ananya_sent, list) and any(r["id"] == sent["id"] and r["sent_by_family"] for r in ananya_sent),
                [r for r in ananya_sent if r["id"] == sent["id"]] if isinstance(ananya_sent, list) else ananya_sent,
            )

        # -- Incoming requests: Rahul may not answer ---------------------------
        status, body = rahul.json("POST", f"{support.API}/connections/{SOME_REQUEST}/accept?for_candidate={ANANYA_ID}")
        results.check("Rahul cannot accept a request for her while her mother is in the circle (403)", status == 403, f"{status} {body}")
        status, body = rahul.json("POST", f"{support.API}/connections/{SOME_REQUEST}/decline?for_candidate={ANANYA_ID}")
        results.check("...or decline one (403)", status == 403, f"{status} {body}")
        status, body = lakshmi.json("POST", f"{support.API}/connections/{SOME_REQUEST}/accept?for_candidate={ANANYA_ID}")
        results.check("Her mother is let through to the request itself (404: there is no such request)", status == 404, f"{status} {body}")

        # -- Ananya takes it away ----------------------------------------------
        status, body = ananya.json("POST", f"{support.API}/home-circle/members/{membership}/acting", {"status": "none"})
        results.check("Ananya takes the right away (200)", status == 200 and body["acting_status"] == "none", f"{status} {body}")
        status, body = rahul.json("POST", f"{support.API}/connections", send)
        results.check("Rahul is refused again (403)", status == 403, f"{status} {body}")
        ctx = _context(rahul, ANANYA_ID)
        results.check("...and the screen knows (can_send false)", ctx is not None and ctx["can_send"] is False, ctx)

        # -- Somebody who is not in the circle cannot decide -------------------
        outsider = sign_in("+919800000001", "ForKhatri-dev-2026")
        status, _ = outsider.json("POST", f"{support.API}/home-circle/members/{membership}/acting", {"status": "granted"})
        results.check("Someone outside the circle cannot give the right (404)", status == 404, status)

        asyncio.run(_maker_rules(results))
    finally:
        left = asyncio.run(_cleanup(created, memberships, invitations, since))
        print(f"\n  cleanup: rows left {len(left)}")
        for item in left:
            print(f"    left behind: {item}")

    return results.finish()


if __name__ == "__main__":
    sys.exit(main())
