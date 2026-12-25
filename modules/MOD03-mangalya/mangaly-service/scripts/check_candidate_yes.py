"""Live checks for DEC-V1-038 (migration 070): the bride or groom says the final yes,
a profile says who handles it, and families chat once the match is made.

Runs on throwaway members it signs up itself (one-time codes from the development
identity service), so nobody's seeded data is touched, and erases them before it exits.

What the check insists on:

  * a parent can send, like and refuse, but a match is made only when both candidates
    have said yes themselves - in every order, whoever sent the request;
  * nothing opens before that: no full profile, no private chat, no chat between families;
  * the candidate can undo a parent's no, and a parent cannot undo the candidate's yes;
  * the database refuses a yes written for somebody else, whatever the code does;
  * "handled by" comes from the facts (self / self with family / made by her mother).

    python -m scripts.check_candidate_yes          (--keep leaves the people for a UI walk)
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
import urllib.request
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import asyncpg

from scripts import _check_support as support
from scripts._check_support import Client, Results, portrait, services_up

IDENTITY_OWNER_DSN = (
    "postgresql://identity_owner:identity_owner_dev_password@localhost:5433/forkhatri_identity"
)
# A number asks for a new code only every 30 seconds, so each run uses its own.
PHONE_PREFIX = "+91900070"
RUN = int(time.time()) % 1000
PHONES = [f"{PHONE_PREFIX}{RUN:03d}{n:02d}" for n in range(1, 13)]


@dataclass
class Person:
    client: Client
    id: str
    phone: str
    name: str

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
        return self.client.json(method, f"{support.API}{path}", body)


async def _run(dsn: str, *statements: tuple[str, tuple[Any, ...]]) -> list[Any]:
    conn = await asyncpg.connect(dsn)
    try:
        return [await conn.fetch(sql, *args) for sql, args in statements]
    finally:
        await conn.close()


def sql(query: str, *args: Any) -> list[Any]:
    return asyncio.run(_run(support.OWNER_DSN, (query, args)))[0]


def remove_people() -> None:
    ids = [
        r["id"]
        for r in sql(
            "SELECT id FROM mangaly_identity.account WHERE phone_identifier LIKE $1", PHONE_PREFIX + "%"
        )
    ]
    for member in ids:
        sql("SELECT mangaly_identity.erase_member_data($1)", member)
    asyncio.run(
        _run(
            IDENTITY_OWNER_DSN,
            ("DELETE FROM identity.member WHERE phone_e164 LIKE $1", (PHONE_PREFIX + "%",)),
        )
    )


def join(phone: str, name: str) -> Person:
    """Sign in with a one-time code; a new number is welcomed under `name`."""
    c = Client()
    status, code = c.json("POST", f"{support.IDENTITY}/v1/auth/code", {"identifier": phone})
    if status != 202:
        raise RuntimeError(f"code for {phone}: {status} {code}")
    proof = {"challenge_id": code["challenge_id"], "code": code["dev_code"]}
    status, body = c.json("POST", f"{support.IDENTITY}/v1/auth/code/verify", proof)
    if not (status == 200 and c.json("GET", f"{support.API}/auth/me")[0] == 200):
        status, body = c.json(
            "POST", f"{support.IDENTITY}/v1/auth/welcome", {**proof, "display_name": name}
        )
    status, me = c.json("GET", f"{support.API}/auth/me")
    if status != 200:
        raise RuntimeError(f"{name} could not sign in: {status} {me} {body}")
    return Person(c, str(me["account_id"]), phone, name)


def fields(name: str, gender: str) -> dict[str, str]:
    return {
        "name": name,
        "date_of_birth": "1997-05-04" if gender == "female" else "1994-02-11",
        "gender": gender,
        "looking_for": "groom" if gender == "female" else "bride",
        "city_locality": "Hyderabad, Telangana",
        "education_level": "masters",
        "occupation": "Architect" if gender == "female" else "Engineer",
        "marital_status": "never_married",
        "relocation_willingness": "open_to_discussion",
    }


def make_profile(p: Person, gender: str) -> None:
    status, body = p.client.multipart(
        f"{support.API}/profile", fields(p.name, gender), "photo.jpg", portrait(), "image/jpeg"
    )
    if status != 201:
        raise RuntimeError(f"profile for {p.name}: {status} {body}")
    p.call("PATCH", "/profile/partner_preference", AGE)


AGE = {"age_range": {"state": "value", "value": {"min": 22, "max": 40}}}


def bring_in(candidate: Person, member: Person, relation: str) -> str:
    status, inv = candidate.call(
        "POST", "/home-circle/invite", {"invitee_identifier": member.phone, "relation": relation}
    )
    if status != 201:
        raise RuntimeError(f"invite {member.name}: {status} {inv}")
    status, body = member.call("POST", f"/home-circle/invitations/{inv['invitation_id']}/accept")
    if status != 201:
        raise RuntimeError(f"{member.name} accepts: {status} {body}")
    return str(body["membership_id"])


def opened(a: Person, b: Person) -> bool:
    return a.call("GET", f"/profile/view/{b.id}/full")[1] is not None


def main() -> int:
    print("\nMangaly - the candidate says the final yes (DEC-V1-038)\n")
    if not services_up():
        print(f"  The Mangaly API ({support.API}) or the ForKhatri identity service is not running.")
        return 2
    keep = "--keep" in sys.argv
    r = Results()
    remove_people()
    try:
        run(r)
    finally:
        if not keep:
            remove_people()
            r.check(
                "Everyone this check created is gone",
                not sql(
                    "SELECT 1 FROM mangaly_identity.account WHERE phone_identifier LIKE $1",
                    PHONE_PREFIX + "%",
                ),
            )
    return r.finish()


def run(r: Results) -> None:
    priya, mother, sister = (
        join(PHONES[0], "Priya Khanna"),
        join(PHONES[1], "Sunita Khanna"),
        join(PHONES[2], "Nisha Khanna"),
    )
    rohan, father = join(PHONES[3], "Rohan Mehra"), join(PHONES[4], "Anil Mehra")
    arjun, kabir = join(PHONES[5], "Arjun Seth"), join(PHONES[6], "Kabir Vohra")
    for p in (rohan, arjun, kabir):
        make_profile(p, "male")
    make_profile(priya, "female")
    bring_in(priya, mother, "mother")
    bring_in(priya, sister, "sister")
    bring_in(rohan, father, "father")

    def card(reader: Person, who: Person, seat: str = "") -> Any:
        _, page = reader.call("GET", f"/discovery/search?page_size=50{seat}")
        return next((x for x in page["results"] if x["candidate_account_id"] == who.id), None)

    # -- Who handles a profile ------------------------------------------------
    print("\n  Who handles a profile")
    seen = card(arjun, priya)
    r.check(
        "Priya runs her own profile with family helping",
        bool(seen) and seen["handled_by"]["kind"] == "self_family",
        seen and seen["handled_by"],
    )
    seen = card(priya, arjun)
    r.check("Arjun handles his own", bool(seen) and seen["handled_by"]["kind"] == "self")
    # A development account has no camera, so the check's result is sent directly.
    mother.client.multipart(
        f"{support.API}/profile/member/photo", {}, "photo.jpg", portrait(), "image/jpeg"
    )
    mother.call(
        "POST",
        "/verification/face-match",
        {"consent": True, "distance": 0.3, "liveness_passed": True, "photos_compared": 1},
    )
    status, made = mother.client.multipart(
        f"{support.API}/profile/managed",
        {**fields("Meera Khanna", "female"), "child_phone": PHONES[7], "relation": "mother"},
        "photo.jpg",
        portrait(),
        "image/jpeg",
    )
    meera_id = str(made.get("account_id") or made.get("candidate_account_id") or "") if status == 201 else ""
    r.check("Sunita makes a profile for her younger daughter Meera", status == 201, f"{status} {made}")
    if meera_id:
        # Sunita fills in who they are looking for, so other families can find Meera.
        managing = urllib.request.Request(
            f"{support.API}/profile/partner_preference",
            data=json.dumps(AGE).encode(),
            method="PATCH",
            headers={"Content-Type": "application/json", "X-Mangalya-Manage": meera_id},
        )
        r.check("...and completes it for her", mother.client._send(managing)[0] == 204)
        status, pub = arjun.call("GET", f"/profile/view/{meera_id}/public")
        h = (pub or {}).get("handled_by") or {}
        r.check(
            "Meera's profile says it is handled by her mother, with no name",
            h.get("kind") == "family" and h.get("relation") == "mother"
            and "Sunita" not in json.dumps(pub),
            h,
        )

    # -- The owner's example: a mother asks, two families, two candidates ------
    print("\n  Rohan's father asks for Priya")
    status, sent = father.call(
        "POST", "/connections", {"target_account_id": priya.id, "on_behalf_of_account_id": rohan.id}
    )
    r.check("Anil sends a request for Rohan (201)", status == 201, status)
    cid = sent["id"]
    _, mine = rohan.call("GET", "/connections/to-confirm")
    r.check(
        "Rohan is asked whether he likes the match his father sent",
        [c["id"] for c in mine] == [cid] and mine[0]["sent_by"]["relation"] == "father",
    )
    _, notes = rohan.call("GET", "/notifications")
    r.check("...and is told so", any(n["kind"] == "request_sent_for_you" for n in notes))
    status, a = sister.call("POST", f"/connections/{cid}/accept?for_candidate={priya.id}")
    r.check("Priya's sister cannot answer (403)", status == 403, status)
    status, a = mother.call("POST", f"/connections/{cid}/accept?for_candidate={priya.id}")
    r.check("Priya's mother says yes: the family likes it, no match yet", status == 200 and a["connected"] is False, a)
    _, inc = priya.call("GET", "/connections/incoming")
    r.check(
        "Priya still sees the request, and that her mother likes it",
        inc[0]["id"] == cid and inc[0]["status"] == "pending" and inc[0]["family_liked"]
        and inc[0]["family_answer"]["relation"] == "mother",
        inc and inc[0]["family_answer"],
    )
    _, w = father.call("GET", f"/connections/with/{priya.id}?for_candidate={rohan.id}")
    r.check(
        "Rohan's side sees that her family is interested, not who",
        w["family_liked"] and not w["target_yes"] and w["family_answer"] is None,
    )
    r.check("No full profile is open", not opened(priya, rohan) and not opened(rohan, priya))
    status, _ = mother.call("POST", "/messages/direct/open", {"account_id": father.id})
    r.check("The mothers and fathers cannot chat yet", status >= 400, status)
    status, _ = priya.call("POST", f"/messages/{cid}", {"content": "hello"})
    r.check("Priya and Rohan cannot chat yet", status == 403, status)

    status, a = priya.call("POST", f"/connections/{cid}/accept")
    r.check("Priya says yes: still waiting for Rohan himself", status == 200 and a["connected"] is False, a)
    r.check("...so nothing is open", not opened(priya, rohan) and not opened(rohan, priya))
    status, body = mother.call("POST", f"/connections/{cid}/decline?for_candidate={priya.id}")
    r.check("Her mother cannot undo Priya's own yes (409)", status == 409, status)
    status, a = father.call("POST", f"/connections/{cid}/accept?for_candidate={rohan.id}")
    r.check("Rohan's father cannot say Rohan's yes (404)", status == 404, status)
    _, notes = rohan.call("GET", "/notifications")
    r.check("Rohan is told it is his turn", any(n["kind"] == "match_awaits_your_yes" for n in notes))
    status, a = rohan.call("POST", f"/connections/{cid}/accept")
    r.check("Rohan says yes: matched", status == 200 and a["connected"] is True, a)
    status, _ = rohan.call("POST", f"/connections/{cid}/accept")
    r.check("A second yes changes nothing (404)", status == 404, status)
    r.check("Both full profiles are open to each other", opened(priya, rohan) and opened(rohan, priya))
    grants = sql("SELECT count(*) n FROM mangaly_authz.grant WHERE source_reference_id = $1 AND scope = 'candidate_info'", UUID(cid))
    r.check("...with exactly one permission each way", grants[0]["n"] == 2, grants[0]["n"])
    status, _ = priya.call("POST", f"/messages/{cid}", {"content": "hello"})
    r.check("Their private chat works", status == 201, status)
    for who in (mother, father):
        status, _ = who.call("GET", f"/messages/{cid}")
        r.check(f"...and {who.name} cannot read it", status in (403, 404), status)

    print("\n  Families after the match")
    _, contacts = mother.call("GET", "/messages/direct/contacts")
    them = {c["account_id"]: c for c in contacts if c["side_account_id"] == rohan.id}
    r.check("Sunita can reach Rohan's father by name and relation", them.get(father.id, {}).get("relation") == "father")
    status, chat = mother.call("POST", "/messages/direct/open", {"account_id": father.id})
    status2, _ = mother.call("POST", f"/messages/{chat.get('conversation_id')}?kind=direct", {"content": "Namaste"})
    r.check("...and write to him one to one", status in (200, 201) and status2 == 201, f"{status} {status2}")
    status, _ = sister.call("POST", "/messages/direct/open", {"account_id": father.id})
    r.check("Priya's sister, who helped look, can write to him too", status in (200, 201), status)
    status, _ = sister.call("POST", f"/conversations/{cid}/family/open")
    r.check("A sister cannot open the family group", status >= 400, status)
    status, _ = father.call("POST", f"/conversations/{cid}/family/open")
    r.check("A father can", status in (200, 201), status)
    status, _ = sister.call("POST", f"/messages/{cid}?kind=family", {"content": "Hello all"})
    r.check("...and then the sister takes part", status == 201, status)
    _, w = mother.call("GET", f"/connections/with/{rohan.id}?for_candidate={priya.id}")
    r.check("Sunita's view of Rohan says connected", w["status"] == "accepted", w["status"])

    # -- A candidate's own request -------------------------------------------
    print("\n  Arjun asks for himself")
    _, sent = arjun.call("POST", "/connections", {"target_account_id": priya.id})
    cid = sent["id"]
    mother.call("POST", f"/connections/{cid}/decline?for_candidate={priya.id}")
    _, refused = priya.call("GET", "/connections/family-declined")
    r.check(
        "Her mother says no, and Priya can see that",
        [c["id"] for c in refused] == [cid] and refused[0]["family_answer"]["relation"] == "mother",
    )
    status, _ = arjun.call("POST", f"/connections/{cid}/reopen")
    r.check("Arjun cannot reopen it himself (404)", status == 404, status)
    status, _ = mother.call("POST", f"/connections/{cid}/reopen")
    r.check("Nor can her mother (404)", status == 404, status)
    status, a = priya.call("POST", f"/connections/{cid}/reopen")
    r.check("Priya says yes anyway: matched, since Arjun asked himself", status == 200 and a["connected"], a)
    _, refused = priya.call("GET", "/connections/family-declined")
    r.check("...and it leaves the refused list", refused == [])

    # -- The daughter says no ------------------------------------------------
    print("\n  Priya says no")
    _, sent = mother.call(
        "POST", "/connections", {"target_account_id": kabir.id, "on_behalf_of_account_id": priya.id}
    )
    cid = sent["id"]
    status, a = kabir.call("POST", f"/connections/{cid}/accept")
    r.check("Kabir says yes to a request Sunita sent: no match without Priya", a["connected"] is False, a)
    status, _ = priya.call("POST", f"/connections/{cid}/withdraw")
    r.check("Priya says no to it (204)", status == 204, status)
    status, _ = kabir.call("POST", f"/connections/{cid}/accept")
    r.check("...and it is closed (404)", status == 404, status)
    r.check("Nothing ever opened between them", not opened(kabir, priya))

    _, sent = kabir.call("POST", "/connections", {"target_account_id": priya.id})
    if isinstance(sent, dict) and sent.get("id"):
        cid = sent["id"]
        mother.call("POST", f"/connections/{cid}/accept?for_candidate={priya.id}")
        status, _ = priya.call("POST", f"/connections/{cid}/decline")
        _, w = priya.call("GET", f"/connections/with/{kabir.id}")
        r.check(
            "Her mother likes Kabir, Priya says no: it ends, and is not put on her mother",
            status == 204 and w["status"] == "declined" and w["family_answer"] is None,
            w,
        )

    # -- The database's own guard --------------------------------------------
    print("\n  The database refuses a borrowed yes")
    if not meera_id:
        r.check("Meera's profile exists for this part", False)
        return
    _, sent = kabir.call("POST", "/connections", {"target_account_id": meera_id})
    if isinstance(sent, dict) and sent.get("id"):
        cid = sent["id"]
        status, a = mother.call("POST", f"/connections/{cid}/accept?for_candidate={meera_id}")
        r.check("Sunita made Meera's profile, but her yes is only a like", a == {"connected": False}, a)
        meera = join(PHONES[7], "Meera Khanna")
        r.check("Meera signs in with her own number to the same profile", meera.id == meera_id)
        for label, change in (
            ("another person's yes", "target_agreed_at = now()"),
            ("a match without it", "status = 'accepted'"),
        ):
            try:
                asyncio.run(_as(mother.id, f"UPDATE mangaly_connection.connection_request SET {change} WHERE id = $1", cid))
                r.check(f"The database refuses {label}", False, "it was written")
            except asyncpg.PostgresError as exc:
                r.check(f"The database refuses {label}", exc.sqlstate in ("MGL70", "MGL71"), exc.sqlstate)
        status, a = meera.call("POST", f"/connections/{cid}/accept")
        r.check("Meera's own yes makes the match", a == {"connected": True}, a)
        # Until she takes the profile over it is still her mother's to delete (067).
        meera.call("POST", "/profile/claim")
        sql("SELECT mangaly_identity.erase_member_data($1)", UUID(mother.id))
        row = sql(
            "SELECT status::text, family_liked_by FROM mangaly_connection.connection_request WHERE id = $1",
            UUID(cid),
        )
        r.check(
            "When Sunita deletes her account, Meera keeps her match and Sunita's id is gone",
            bool(row) and row[0]["status"] == "accepted" and row[0]["family_liked_by"] is None,
            row,
        )
    else:
        r.check("Kabir can ask for Meera", False, sent)


async def _as(account: str, statement: str, cid: str) -> None:
    """One statement as `account`, rolled back."""
    conn = await asyncpg.connect(support.OWNER_DSN)
    tx = conn.transaction()
    await tx.start()
    try:
        await conn.execute("SELECT set_config('mangaly.account_id', $1, true)", account)
        await conn.execute(statement, UUID(cid))
    finally:
        await tx.rollback()
        await conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
