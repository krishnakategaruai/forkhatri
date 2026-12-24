"""Finding people, privacy, input checks and limits."""

from datetime import timedelta
from uuid import UUID

import pytest

from app import db
from app.components import ai, providers, storage
from conftest import ADMIN, ARJUN, ASHA, CAREER, GST, MEERA, NEHA, NEWBIE, RAVI, make_booking

H = timedelta(hours=1)
WORDS = {providers._stem(w) for w in "gst and income tax consultation syntax crop advice agriculture legal".split()}


@pytest.mark.parametrize("term,found", [
    ("tax", True), ("taxes", True), ("consult", True), ("crops", True), ("vakeel", True), ("kheti", True), ("syn", True),
    ("ax", False), ("ntax", False), ("naukri", False), ("wedding", False)])
def test_words_match_as_words(term, found):
    assert providers.term_matches(term, WORDS) is found


@pytest.mark.parametrize("text,area", [
    ("Need a CA for my tax return", "finance"), ("my aim is a better job", "career"), ("help with AI for my website", "technology"),
    ("land dispute, need an advocate", "legal")])
def test_a_sentence_finds_its_area(text, area):
    assert ai.rules_parse(text)["areas"][0] == area


def test_aim_is_not_ai():
    assert "technology" not in ai.rules_parse("what is the aim of camping")["areas"]


async def test_search_by_an_indian_word(as_member):
    names = [c["name"] for c in await as_member(None)("GET", "/search?q=vakeel")]
    assert names == ["Arjun Nair"]


async def test_areas_come_with_the_words_people_use(as_member):
    words = {a["id"]: a["words"] for a in await as_member(None)("GET", "/expertise")}
    assert "vakeel" in words["legal"] and "gst" in words["finance"] and "kheti" in words["agriculture"]


async def test_reviews_never_show_a_full_name(as_member):
    p = await as_member(None)("GET", f"/providers/{MEERA}")
    assert p["reviews"] and {r["reviewer"] for r in p["reviews"]} == {"Asha R.", "Rahul V."}
    tax = await as_member(None)("GET", f"/providers/{RAVI}")
    assert tax["reviews"] and all(r["reviewer"] is None for r in tax["reviews"])   # money matters: no name
    cards = await as_member(None)("GET", "/search")
    assert "verified_professional" not in [b["id"] for c in cards for b in c["badges"]]


async def test_reliability_waits_for_ten_bookings(as_member):
    async def shown():
        return (await as_member(None)("GET", f"/providers/{NEHA}"))["reputation"]["reliability_percent"]

    await db.execute("UPDATE booking SET status='expired' WHERE provider_id=$1", UUID(NEHA))
    for n in range(1, 10):
        await make_booking(service=CAREER, starts=-n * 24 * H, status="completed")
    assert await shown() is None
    await make_booking(service=CAREER, starts=-240 * H, status="cancelled_by_provider")
    assert await shown() == 90


async def test_legal_ratings_cannot_be_read_through_filters(as_member):
    anyone = as_member(None)
    assert ARJUN not in [c["id"] for c in await anyone("GET", "/search?min_rating=1")]
    assert ARJUN in [c["id"] for c in await anyone("GET", "/search")]


async def test_profile_input_is_checked(as_member):
    me = as_member(NEWBIE)
    base = {"headline": "Teacher"}
    await me("PUT", "/provide/profile", {**base, "timezone": "Mars/Base"}, expect=422)
    await me("PUT", "/provide/profile", {**base, "links": {"website": "javascript:alert(1)"}}, expect=422)
    await me("PUT", "/provide/profile", {**base, "links": {"website": "example.com/me", "linkedin": " "}, "photo_url": "https://tracker.example/x.png"})
    p = await db.fetchrow("SELECT links, photo_url FROM provider WHERE member_id=$1", UUID(NEWBIE))
    assert p["links"] == {"website": "https://example.com/me"} and p["photo_url"] is None


async def test_evidence_cannot_point_at_someone_elses_file(as_member):
    me = as_member(MEERA)
    e = await me("POST", "/provide/evidence", {"kind": "business", "title": "x", "document_url": f"private/evidence/{RAVI}/a.pdf"})
    assert e["document_url"] is None
    await db.execute("UPDATE provider_evidence SET document_url=$2 WHERE id=$1", UUID(e["id"]), f"private/evidence/{RAVI}/a.pdf")
    await me("GET", f"/provide/evidence/{e['id']}/document", code="not_found")


async def test_a_suspended_consultant_cannot_reopen_services(as_member):
    await as_member(ADMIN)("POST", f"/admin/providers/{RAVI}/decide", {"decision": "suspend", "note": "x"})
    try:
        svc = {"title": "GST", "area_id": "finance", "duration_min": 30, "price_minor": 100000, "status": "active"}
        await as_member(RAVI)("PUT", f"/provide/services/{GST}", svc, code="suspended")
        await as_member(RAVI)("POST", "/provide/services", svc, code="suspended")
    finally:
        await as_member(ADMIN)("POST", f"/admin/providers/{RAVI}/decide", {"decision": "reinstate"})
        await db.execute("UPDATE service SET status='active' WHERE provider_id=$1", UUID(RAVI))


async def test_files_are_what_they_say_and_removed_means_removed(as_member):
    b = await make_booking(starts=48 * H)
    asha = as_member(ASHA).http
    bad = await asha.post(f"/bookings/{b}/files", files={"file": ("x.pdf", b"MZ\x90\x00", "application/pdf")})
    assert bad.status_code == 422 and bad.json()["detail"]["code"] == "file_type"
    f = (await asha.post(f"/bookings/{b}/files", files={"file": ("x.pdf", b"%PDF-1.7 hello", "application/pdf")})).json()
    path = storage.path_for(await db.fetchval("SELECT storage_key FROM file WHERE id=$1", UUID(f["id"])))
    assert path.is_file() and b"hello" not in path.read_bytes()
    assert (await asha.get(f"/bookings/{b}/files/{f['id']}")).content == b"%PDF-1.7 hello"
    assert (await as_member(NEWBIE).http.get(f"/bookings/{b}/files/{f['id']}")).status_code == 403
    await asha.delete(f"/bookings/{b}/files/{f['id']}")
    assert not path.exists()


@pytest.mark.parametrize("key,value,ok", [
    ("platform_fee_percent", 1000, False), ("platform_fee_percent", 10, True), ("payout_hold_hours", -1, False),
    ("cancellation_policy", {"seeker": []}, False), ("cancellation_policy", {"seeker": [{"min_hours_before": 1, "refund_percent": 200}]}, False)])
async def test_settings_refuse_slips(as_member, key, value, ok):
    await as_member(ADMIN)("PUT", f"/admin/settings/{key}", {"value": value}, **({} if ok else {"code": "invalid_setting"}))
    if not ok:
        await as_member(ASHA)("PUT", f"/admin/settings/{key}", {"value": value}, code="forbidden")


async def test_floods_are_slowed(as_member):
    anyone = as_member(None)
    for _ in range(20):
        await anyone("POST", "/understand", {"text": "tax"})
    await anyone("POST", "/understand", {"text": "tax"}, code="rate_limited")


async def test_answers_carry_safe_headers(as_member):
    r = await as_member(ASHA).http.get("/me")
    assert r.headers["x-frame-options"] == "DENY" and r.headers["cache-control"] == "no-store" and r.headers["x-content-type-options"] == "nosniff"


async def test_erasing_a_member_leaves_no_trace_of_them(as_member):
    gone = "c2000000-0000-4000-8000-000000000034"
    await db.execute("INSERT INTO member (member_id, display_name) VALUES ($1,'Gone Person')", UUID(gone))
    b = await make_booking(seeker=gone, starts=48 * H)
    me = as_member(gone)
    await me("POST", f"/bookings/{b}/messages", {"body": "hello"})
    await me("GET", f"/bookings/{b}/messages")
    r = await me("POST", "/me/delete-account-data", {"confirm": "DELETE"})
    assert r["erased"] and await db.fetchval("SELECT refund_minor=gross_minor FROM booking WHERE id=$1", UUID(b))
    cols = await db.fetch("SELECT c.table_name, c.column_name FROM information_schema.columns c JOIN information_schema.tables t USING (table_schema, table_name) "
                          "WHERE c.table_schema='counsel' AND c.data_type='uuid' AND t.table_type='BASE TABLE'")
    left = [f"{c['table_name']}.{c['column_name']}" for c in cols
            if await db.fetchval(f"SELECT 1 FROM {c['table_name']} WHERE {c['column_name']}=$1 LIMIT 1", UUID(gone))]
    assert left == []


@pytest.mark.parametrize(("years", "ok"), [(0, False), (1, True), (60, True), (61, False), (1000, False), (-1, False)])
async def test_years_of_experience_are_a_working_life(as_member, years, ok):
    c = as_member(NEWBIE)
    body = {"headline": "Tailor", "expertise": [{"id": "career", "years": years}]}
    await c("PUT", "/provide/profile", body, expect=200 if ok else 422)


@pytest.mark.parametrize(("first", "last", "ok"), [(2010, 2015, True), (2010, None, True), (2015, 2010, False), (2010, 2999, False), (12, None, False)])
async def test_evidence_years_make_sense(as_member, first, last, ok):
    c = as_member(MEERA)
    await c("POST", "/provide/evidence", {"kind": "experience", "title": "Shop", "year_from": first, "year_to": last}, expect=200 if ok else 422)


@pytest.mark.parametrize("change,ok", [
    ({}, True), ({"price_minor": 1}, False), ({"price_minor": 99_99_99_999_00}, False), ({"formats": []}, False), ({"formats": ["fax"]}, False), ({"title": ""}, False)])
async def test_a_service_must_be_bookable(as_member, change, ok):
    body = {"title": "Try", "area_id": "business", "duration_min": 30, "price_minor": 500_00, "formats": ["video"], "status": "paused", **change}
    await as_member(MEERA)("POST", "/provide/services", body, expect=200 if ok else 422)
