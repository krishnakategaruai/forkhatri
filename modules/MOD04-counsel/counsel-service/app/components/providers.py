"""Providers: the public card and profile, reputation, and deterministic
search + explainable ranking (relevance + trust + reliability + suitability).
No LLM or vector store is needed for normal discovery."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from uuid import UUID

from app import db
from app.components import places
from app.i18n import AREA_NAME_COLUMNS, SUPPORTED, area_name

VERIFICATION_DIMENSIONS = ("identity", "contact", "experience", "qualification", "certification", "registration", "business", "portfolio")


def _fold(s: str) -> str:
    return re.sub(r"[^a-z0-9ऀ-ॿఀ-౿ಀ-೿ ]+", " ", (s or "").lower()).strip()


# --- Matching words ---------------------------------------------------------------
# People type the word they know, often an Indian word in English letters. Each group
# lists words that mean the same thing for finding a consultant.
_SAME = (
    {"lawyer", "advocate", "legal", "vakil", "vakeel", "wakil", "nyayavadi", "kanoon"},
    {"tax", "gst", "itr", "pannu", "terige"},
    {"accountant", "accounts", "ca", "chartered", "bookkeeping"},
    {"farm", "farming", "farmer", "agriculture", "kheti", "sheti", "krishi", "vyavasayam", "raitu"},
    {"job", "career", "naukri", "nokri", "udyogam", "employment"},
    {"business", "startup", "vyapar", "vyaparam", "karobar"},
    {"doctor", "medical", "health", "vaidya", "vaidyudu", "arogya", "arogyam"},
)


def _stem(w: str) -> str:
    """Plural and singular meet: taxes/tax, crops/crop. Only for English words."""
    if w.isascii() and len(w) > 3:
        if w.endswith("ies") and len(w) > 4:
            return w[:-3] + "y"
        if w.endswith(("xes", "ches", "shes", "sses")):
            return w[:-2]
        if w.endswith("s") and not w.endswith("ss"):
            return w[:-1]
    return w


_SYNONYMS: dict[str, frozenset[str]] = {}
for _g in _SAME:
    for _w in _g:
        _SYNONYMS[_stem(_w)] = frozenset(_stem(x) for x in _g)


def words_for(hints: list[str]) -> list[str]:
    """What people call an area, with the Indian words for the same thing ("legal" brings
    "vakeel"), so a list of areas can be searched in one's own words."""
    out = [h.strip() for h in hints]
    return sorted({*out, *(s for h in out for s in _SYNONYMS.get(_stem(h), ()))})


def term_matches(term: str, words: set[str]) -> bool:
    """Whole words, not fragments ("tax" must not find "syntax"). The start of a longer
    word counts ("consult" finds "consultation"), and Indian words may carry an ending."""
    def one(t: str) -> bool:
        if t in words:
            return True
        return len(t) >= 3 and any(w.startswith(t) or (len(w) >= 4 and t.startswith(w)) for w in words)

    t = _stem(term)
    return one(t) or any(s in words for s in _SYNONYMS.get(t, ()))


# --- What others see -----------------------------------------------------------------

RELIABILITY_MIN = 10   # below this many bookings a percentage says more than is known


def reviewer_label(name: str | None, sensitive: bool) -> str | None:
    """In a community where people know each other, a full name beside a consultant tells
    everyone who needed advice. Reviews show "Asha R."; in regulated areas (health, legal,
    money) no name at all (the client then reads "ForKhatri member")."""
    from app.components.privacy import DELETED_NAME
    parts = (name or "").split()
    if sensitive or not parts or name == DELETED_NAME:
        return None
    return parts[0] if len(parts) == 1 else f"{parts[0]} {parts[-1][0]}."


async def reputation(conn, provider_id: UUID) -> dict:
    return (await reputations(conn, [provider_id]))[provider_id]


async def reputations(conn, ids: list[UUID]) -> dict[UUID, dict]:
    rows = await conn.fetch(
        """
        WITH who AS (SELECT unnest($1::uuid[]) AS id),
        b AS (SELECT provider_id,
                     count(*) FILTER (WHERE status='completed')                                         AS completed,
                     count(DISTINCT seeker_id) FILTER (WHERE status='completed')                        AS clients,
                     count(*) FILTER (WHERE status IN ('cancelled_by_provider','no_show_provider'))     AS provider_cancels,
                     count(*) FILTER (WHERE status NOT IN ('pending_payment','expired'))                AS total
                FROM booking WHERE provider_id = ANY($1::uuid[]) GROUP BY provider_id),
        again AS (SELECT provider_id, count(*) AS n FROM (
                    SELECT provider_id FROM booking WHERE provider_id = ANY($1::uuid[]) AND status='completed'
                     GROUP BY provider_id, seeker_id HAVING count(*) > 1) x GROUP BY provider_id),
        r AS (SELECT provider_id, count(*) AS review_count, round(avg(overall)::numeric,1) AS rating, round(avg(expertise)::numeric,1) AS r_expertise, round(avg(communication)::numeric,1) AS r_communication, round(avg(professionalism)::numeric,1) AS r_professionalism, round(avg(punctuality)::numeric,1) AS r_punctuality
                FROM review WHERE provider_id = ANY($1::uuid[]) AND NOT hidden GROUP BY provider_id)
        SELECT who.id, coalesce(b.completed,0) AS completed, coalesce(b.clients,0) AS clients, coalesce(again.n,0) AS repeat_clients,
               coalesce(b.provider_cancels,0) AS provider_cancels, coalesce(b.total,0) AS total, coalesce(r.review_count,0) AS review_count,
               r.rating, r.r_expertise, r.r_communication, r.r_professionalism, r.r_punctuality
          FROM who LEFT JOIN b ON b.provider_id=who.id LEFT JOIN again ON again.provider_id=who.id LEFT JOIN r ON r.provider_id=who.id
        """, ids)
    return {r["id"]: _reputation(r) for r in rows}


def _reputation(r) -> dict:
    total = r["total"] or 0
    reliability = round(100 * (1 - (r["provider_cancels"] or 0) / total)) if total >= RELIABILITY_MIN else None
    return {
        "completed": r["completed"], "clients": r["clients"], "repeat_clients": r["repeat_clients"],
        "reliability_percent": reliability,
        "rating": float(r["rating"]) if r["rating"] is not None else None, "review_count": r["review_count"],
        "dimensions": {
            "expertise": float(r["r_expertise"]) if r["r_expertise"] else None,
            "communication": float(r["r_communication"]) if r["r_communication"] else None,
            "professionalism": float(r["r_professionalism"]) if r["r_professionalism"] else None,
            "punctuality": float(r["r_punctuality"]) if r["r_punctuality"] else None,
        },
    }


async def _by_provider(conn, sql: str, ids: list[UUID], *more) -> dict[UUID, list]:
    """Rows of one query for many consultants, grouped by consultant and in the query's order."""
    out: dict[UUID, list] = {i: [] for i in ids}
    for r in await conn.fetch(sql, ids, *more):
        out[r["provider_id"]].append(r)
    return out


async def verifications(conn, provider_id: UUID) -> list[str]:
    return (await verifications_of(conn, [provider_id]))[provider_id]


async def verifications_of(conn, ids: list[UUID]) -> dict[UUID, list[str]]:
    rows = await _by_provider(conn, "SELECT provider_id, dimension FROM verification WHERE provider_id = ANY($1::uuid[]) ORDER BY dimension", ids)
    return {i: [r["dimension"] for r in found] for i, found in rows.items()}


async def expertise_of(conn, provider_id: UUID, lang: str) -> list[dict]:
    return (await expertise_of_many(conn, [provider_id], lang))[provider_id]


async def expertise_of_many(conn, ids: list[UUID], lang: str) -> dict[UUID, list[dict]]:
    rows = await _by_provider(
        conn, f"SELECT pe.provider_id, a.id, {AREA_NAME_COLUMNS}, a.regulated, pe.years, pe.is_primary FROM provider_expertise pe JOIN expertise_area a ON a.id=pe.area_id "
        "WHERE pe.provider_id = ANY($1::uuid[]) ORDER BY pe.is_primary DESC, pe.years DESC", ids)
    return {i: [{"id": r["id"], "name": area_name(dict(r), lang), "years": r["years"], "primary": r["is_primary"], "regulated": r["regulated"]} for r in found]
            for i, found in rows.items()}


async def next_slot(conn, provider_id: UUID) -> str | None:
    services = await _by_provider(conn, SERVICES_SQL, [provider_id])
    return (await _next_slots(conn, services)).get(provider_id)


SERVICES_SQL = "SELECT * FROM service WHERE provider_id = ANY($1::uuid[]) AND status='active' ORDER BY price_minor"


async def _next_slots(conn, services: dict[UUID, list]) -> dict[UUID, str]:
    """The first open time of each consultant's lowest-priced service, in the next two weeks."""
    from datetime import date

    from app.components import availability
    times = await availability.next_open(conn, {i: dict(rows[0]) for i, rows in services.items() if rows}, date.today(), 14)
    return {i: t.isoformat() for i, t in times.items()}


REPLY_MIN_SAMPLES = 2


async def reply_hours(conn, ids: list[UUID]) -> dict[UUID, float]:
    """Median hours a consultant takes to answer time requests and paid questions
    over the last 180 days (GrowthMentor shows each mentor's average response
    time). Shown only with at least REPLY_MIN_SAMPLES answers, so one lucky
    reply does not become a promise."""
    rows = await conn.fetch(
        """
        SELECT provider_id, count(*) AS n, percentile_cont(0.5) WITHIN GROUP (ORDER BY h) AS median FROM (
          SELECT provider_id, extract(epoch FROM decided_at - created_at) / 3600 AS h FROM time_request
           WHERE provider_id = ANY($1::uuid[]) AND decided_at IS NOT NULL AND status IN ('accepted','declined') AND created_at > now() - interval '180 days'
          UNION ALL
          SELECT pu.provider_id, extract(epoch FROM q.answered_at - q.created_at) / 3600 FROM question q JOIN purchase pu ON pu.id=q.purchase_id
           WHERE pu.provider_id = ANY($1::uuid[]) AND q.answered_at IS NOT NULL AND q.created_at > now() - interval '180 days'
        ) x GROUP BY provider_id
        """, ids)
    return {r["provider_id"]: round(float(r["median"]), 1) for r in rows if r["n"] >= REPLY_MIN_SAMPLES and r["median"] is not None}


# [C-3 / C-4, 2026-12-09] Regulated advice. A consultant whose services include legal
# advice shows no stars, no review text and no rating badges (the Madras High Court,
# Jul 2024, held that advocates may not be rated or promoted on connection platforms;
# the owner asked Claude to recommend, and the cautious option is the one that can be
# undone). Every consultant in a regulated area carries the area's notice on the card
# and the profile, not only at payment.
RATING_BADGES = frozenset({"highly_rated", "on_time"})


def _notices(rows) -> tuple[list[str], bool]:
    """(the notice keys to show, whether ratings and reviews are hidden)."""
    keys: list[str] = []
    legal = False
    for r in rows:
        if r["key"] and r["key"] not in keys:
            keys.append(r["key"])
        if r["area_id"] == "legal" or r["parent_id"] == "legal":
            legal = True
    return keys, legal


async def card(conn, provider_id: UUID, lang: str, viewer_id: UUID | None = None) -> dict | None:
    return next(iter(await cards(conn, [provider_id], lang, viewer_id)), None)


async def cards(conn, provider_ids: list[UUID], lang: str, viewer_id: UUID | None = None) -> list[dict]:
    """The public cards of these consultants, in this order. Everything is read once
    for the whole list, so twenty cards cost the database no more trips than one."""
    from app.components import badges as badge_rules
    ids = list(dict.fromkeys(provider_ids))
    if not ids:
        return []
    people = {p["member_id"]: p for p in await conn.fetch(
        "SELECT p.*, m.display_name FROM provider p JOIN member m ON m.member_id=p.member_id WHERE p.member_id = ANY($1::uuid[])", ids)}
    ids = [i for i in ids if i in people]
    reps = await reputations(conn, ids)
    services = await _by_provider(conn, SERVICES_SQL, ids)
    areas = await expertise_of_many(conn, ids, lang)
    checks = await verifications_of(conn, ids)
    notice_rows = await _by_provider(
        conn, """SELECT DISTINCT s.provider_id, a.id AS area_id, a.parent_id, (SELECT r.disclaimer_key FROM compliance_rule r WHERE r.area_id = a.id
                                                          ORDER BY (r.jurisdiction = '*') LIMIT 1) AS key
             FROM service s JOIN expertise_area a ON a.id = s.area_id
            WHERE s.provider_id = ANY($1::uuid[]) AND s.status = 'active' ORDER BY a.id""", ids)
    saved = {r["provider_id"] for r in await conn.fetch(
        "SELECT provider_id FROM saved_provider WHERE member_id=$1 AND provider_id = ANY($2::uuid[])", viewer_id, ids)} if viewer_id else set()
    badges = await badge_rules.for_display_many(conn, ids)
    replies = await reply_hours(conn, ids)
    next_times = await _next_slots(conn, services)
    now = datetime.now(timezone.utc)
    out = []
    for i in ids:
        p, rep, svc = people[i], reps[i], services[i]
        notices, ratings_hidden = _notices(notice_rows[i])
        # The card already lists each check ("Identity", "Registration"): a second, broader stamp says less.
        earned = [b for b in badges[i] if b["id"] != "verified_professional" and not (ratings_hidden and b["id"] in RATING_BADGES)]
        top = sorted(earned, key=lambda b: badge_rules.CARD_PRIORITY.index(b["id"]) if b["id"] in badge_rules.CARD_PRIORITY else 99)[:2]
        out.append({
            "notices": notices, "ratings_hidden": ratings_hidden,
            "id": str(i), "name": p["display_name"], "headline": p["headline"], "photo_url": p["photo_url"],
            "city": places.label(p["city"], lang), "city_id": places.resolve(p["city"]), "country": p["country"], "languages": p["languages"], "status": p["status"],
            "expertise": areas[i], "verified": checks[i],
            "rating": None if ratings_hidden else rep["rating"], "review_count": 0 if ratings_hidden else rep["review_count"], "completed": rep["completed"],
            "from_minor": svc[0]["price_minor"] if svc else None, "service_count": len(svc), "currency": p["currency"],
            "next_slot": next_times.get(i), "saved": i in saved,
            "badges": top, "standing": p["standing"], "reply_hours": replies.get(i),
            "approved_at": p["reviewed_at"].isoformat() if p["reviewed_at"] else None,
            "available_now": bool(p["available_until"] and p["available_until"] > now and any(s["instant_allowed"] for s in svc)),
        })
    return out


async def profile(conn, provider_id: UUID, lang: str, viewer_id: UUID | None = None) -> dict | None:
    c = await card(conn, provider_id, lang, viewer_id)
    if not c:
        return None
    p = await conn.fetchrow("SELECT * FROM provider WHERE member_id=$1", provider_id)
    services = db.rows(await conn.fetch(
        f"SELECT s.*, {AREA_NAME_COLUMNS} FROM service s JOIN expertise_area a ON a.id=s.area_id WHERE s.provider_id=$1 AND s.status='active' ORDER BY s.price_minor", provider_id))
    for s in services:
        s["area_name"] = area_name(s, lang)
        s["id"] = str(s["id"]); s["provider_id"] = str(s["provider_id"])
        for k in [f"name_{lang}" for lang in SUPPORTED]:
            s.pop(k, None)
    evidence = db.rows(await conn.fetch(
        "SELECT id, kind, title, issuer, year_from, year_to, status FROM provider_evidence WHERE provider_id=$1 ORDER BY kind, year_from DESC NULLS LAST", provider_id))
    for e in evidence:
        e["id"] = str(e["id"])
    reviews = db.rows(await conn.fetch(
        "SELECT r.id, r.overall, r.body, r.created_at, m.display_name AS reviewer, coalesce(a.regulated, true) AS sensitive FROM review r LEFT JOIN member m ON m.member_id=r.reviewer_id "
        "JOIN booking b ON b.id=r.booking_id JOIN service s ON s.id=b.service_id LEFT JOIN expertise_area a ON a.id=s.area_id "
        "WHERE r.provider_id=$1 AND NOT r.hidden ORDER BY r.created_at DESC LIMIT 20", provider_id))
    for r in reviews:
        r["id"] = str(r["id"]); r["created_at"] = r["created_at"].isoformat()
        r["reviewer"] = reviewer_label(r["reviewer"], r.pop("sensitive"))
    rep = await reputation(conn, provider_id)
    if c["ratings_hidden"]:
        reviews = []
        rep = {**rep, "rating": None, "review_count": 0, "dimensions": {k: None for k in rep["dimensions"]}}
    rules = db.rows(await conn.fetch("SELECT weekday, start_time::text, end_time::text, kind FROM availability_rule WHERE provider_id=$1 ORDER BY weekday, start_time", provider_id))
    from app.components import badges as badge_rules
    c["badges"] = [b for b in await badge_rules.for_display(conn, provider_id) if not (c["ratings_hidden"] and b["id"] in RATING_BADGES)]
    return {**c, "intro": p["intro"], "timezone": p["timezone"], "links": p["links"], "services": services,
            "evidence": evidence, "reviews": reviews, "reputation": rep, "weekly": rules}


# --- Search ----------------------------------------------------------------------

# Bayesian average for "Top rated": every consultant starts with PRIOR_REVIEWS
# imaginary reviews at the platform's average, so one 5-star review cannot beat
# two hundred reviews at 4.8 (the IMDb top-list method).
PRIOR_REVIEWS = 5
SORTS = ("best", "rating", "consultations", "price_asc", "price_desc", "soonest", "newest", "experience", "nearest")


def bayes(avg: float | None, n: int, prior_mean: float) -> float:
    return (PRIOR_REVIEWS * prior_mean + (avg or 0) * n) / (PRIOR_REVIEWS + n)


async def search(conn, *, lang: str, q: str = "", area: str | None = None, max_price_minor: int | None = None,
                 language: str | None = None, verified_only: bool = False, duration_max: int | None = None,
                 sort: str = "best", viewer_id: UUID | None = None, limit: int = 40, available_now: bool = False,
                 min_price_minor: int | None = None, min_rating: float | None = None, near: str | None = None,
                 nearby_only: bool = False, within_hours: int | None = None) -> list[dict]:
    sort = "price_asc" if sort == "price" else sort
    near = places.resolve(near)
    if sort == "nearest" and not near:
        sort = "best"
    rows = await conn.fetch(
        """
        SELECT p.member_id, m.display_name, p.headline, p.intro, p.languages, p.city, p.reviewed_at,
               array_remove(array_agg(DISTINCT pe.area_id), NULL) AS areas,
               array_remove(array_agg(DISTINCT nullif(concat_ws(' ', a.name_en, a.name_hi, a.name_te, a.name_mr, a.name_kn), '')), NULL) AS area_names,
               array_remove(array_agg(DISTINCT s.title || ' ' || s.description), NULL) AS service_text,
               min(s.price_minor) AS from_minor, min(s.duration_min) AS min_duration,
               (SELECT coalesce(max(years),0) FROM provider_expertise x WHERE x.provider_id=p.member_id) AS years,
               (SELECT count(*) FROM verification v WHERE v.provider_id=p.member_id) AS vcount,
               (SELECT count(*) FROM booking b WHERE b.provider_id=p.member_id AND b.status='completed') AS completed,
               (SELECT avg(overall) FROM review r WHERE r.provider_id=p.member_id AND NOT r.hidden) AS rating,
               bool_or(s.area_id = 'legal' OR sa.parent_id = 'legal') AS ratings_hidden,
               (SELECT count(*) FROM review r WHERE r.provider_id=p.member_id AND NOT r.hidden) AS reviews,
               (SELECT count(*) FROM booking b WHERE b.provider_id=p.member_id AND b.status IN ('cancelled_by_provider','no_show_provider')) AS pcancels
        FROM provider p
        JOIN member m ON m.member_id = p.member_id
        JOIN service s ON s.provider_id = p.member_id AND s.status = 'active'
        JOIN expertise_area sa ON sa.id = s.area_id
        LEFT JOIN provider_expertise pe ON pe.provider_id = p.member_id
        LEFT JOIN expertise_area a ON a.id = pe.area_id
        WHERE p.status = 'approved'
        GROUP BY p.member_id, m.display_name
        """
    )
    prior_mean = float(await conn.fetchval("SELECT coalesce(avg(overall), 4.0) FROM review WHERE NOT hidden"))
    terms = [t for t in _fold(q).split() if len(t) > 1]
    scored = []
    facts: dict = {}
    for r in map(dict, rows):
        if r["ratings_hidden"]:
            # Not shown on the card, so not usable to filter or rank by either.
            r["rating"], r["reviews"] = None, 0
        if area and area not in (r["areas"] or []):
            continue
        if max_price_minor and (r["from_minor"] or 0) > max_price_minor:
            continue
        if min_price_minor and (r["from_minor"] or 0) < min_price_minor:
            continue
        if language and language not in (r["languages"] or []):
            continue
        if verified_only and (r["vcount"] or 0) == 0:
            continue
        if duration_max and (r["min_duration"] or 999) > duration_max:
            continue
        if min_rating and (r["rating"] is None or float(r["rating"]) < min_rating):
            continue
        dist = places.distance_km(near, r["city"]) if near else None
        if nearby_only and (dist is None or dist > places.NEARBY_KM):
            continue
        hay = _fold(" ".join([r["display_name"], r["headline"], r["intro"], " ".join(r["area_names"] or []), " ".join(r["service_text"] or [])]))
        relevance = 0.0
        if terms:
            words = {_stem(w) for w in hay.split()}
            hits = sum(1 for t in terms if term_matches(t, words))
            if hits == 0:
                continue
            relevance = hits / len(terms)
        weighted = bayes(float(r["rating"]) if r["rating"] is not None else None, r["reviews"] or 0, prior_mean)
        trust = min((r["vcount"] or 0) / 4, 1.0)
        experience = min((r["years"] or 0) / 15, 1.0)
        proven = min((r["completed"] or 0) / 20, 1.0)
        satisfaction = max(0.0, (weighted - 3) / 2)
        total = (r["completed"] or 0) + (r["pcancels"] or 0)
        reliability = 1 - (r["pcancels"] or 0) / total if total else 0.7
        score = 0.35 * relevance + 0.2 * trust + 0.15 * experience + 0.1 * proven + 0.1 * satisfaction + 0.1 * reliability
        why = []
        if relevance >= 0.99 and terms: why.append("matches_all_terms")
        if (r["vcount"] or 0) >= 2: why.append("well_verified")
        if (r["years"] or 0) >= 8: why.append("experienced")
        if (r["completed"] or 0) >= 5: why.append("proven")
        if reliability >= 0.95 and total >= 3: why.append("reliable")
        facts[r["member_id"]] = {"weighted": weighted, "reviews": r["reviews"] or 0, "completed": r["completed"] or 0,
                                 "price": r["from_minor"] or 0, "years": r["years"] or 0, "dist": dist,
                                 "approved": r["reviewed_at"].timestamp() if r["reviewed_at"] else 0}
        scored.append((score, r["member_id"], why[:2]))

    def f(pid):
        return facts[pid]

    keys = {
        "rating": lambda x: (-f(x[1])["weighted"], -f(x[1])["reviews"]),
        "consultations": lambda x: (-f(x[1])["completed"], -x[0]),
        "price_asc": lambda x: (f(x[1])["price"], -x[0]),
        "price_desc": lambda x: (-f(x[1])["price"], -x[0]),
        "newest": lambda x: (-f(x[1])["approved"], -x[0]),
        "experience": lambda x: (-f(x[1])["years"], -x[0]),
        "nearest": lambda x: (f(x[1])["dist"] if f(x[1])["dist"] is not None else 1e9, -x[0]),
    }
    scored.sort(key=keys.get(sort, lambda x: -x[0]))
    # Time-based filters and "soonest" need each consultant's next open time, so
    # they are applied on the built cards rather than in SQL.
    needs_all = sort == "soonest" or bool(within_hours) or available_now
    out = []
    now = datetime.now(timezone.utc)
    picked = scored if needs_all else scored[:limit]
    reasons = {str(pid): why for _, pid, why in picked}
    for c in await cards(conn, [pid for _, pid, _ in picked], lang, viewer_id):
        if available_now and not c["available_now"]:
            continue
        if within_hours and not c["available_now"] and not (
                c["next_slot"] and (datetime.fromisoformat(c["next_slot"]) - now).total_seconds() <= within_hours * 3600):
            continue
        c["why"] = reasons[c["id"]]
        c["distance_km"] = f(UUID(c["id"]))["dist"]
        out.append(c)
    if sort == "soonest":
        far = datetime.max.replace(tzinfo=timezone.utc)
        out.sort(key=lambda c: now if c["available_now"] else (datetime.fromisoformat(c["next_slot"]) if c["next_slot"] else far))
    return out[:limit]
