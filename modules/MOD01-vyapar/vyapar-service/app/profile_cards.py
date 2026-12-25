# [Profile recommendations — product owner, 2026-09-21: "make sure we are
# prioritizing to show the skills as per person's profile, and like similar
# profiles, we will have other profiles for you"]
#
# One card shape and one matching rule for every place Vyapar recommends a
# business or professional profile:
#   - "Similar profiles" at the end of a profile (listing) page, the profile
#     counterpart of "Similar opportunities" on an opportunity page;
#   - "Profiles that match this" on a poster's own opportunity, so a person
#     who posted a job sees who already has the skills (Upwork's "invite
#     freelancers", without a paid tier).
#
# Matching is by shared skills, ordered by how many overlap, and every card
# carries WHICH skills matched, so the card can say why it is shown
# instead of asking the person to trust an opaque list.
#
# Privacy (FR05): a listing whose owner turned off capability_visible is
# never matched on its skills and never shows them, because matching on
# hidden skills would reveal them. RLS already limits the rows to public,
# active listings; `discoverable = false` listings are excluded too.
# [Recommendations that learn, 2026-09-30] A light taste term after the
# skill and category overlap: among equally matching profiles, the kinds the
# viewer saved or contacted before (skills, category, kind; their own actions
# only) come first. Advocates and architects stay neutral (profession rules
# win): they get no taste term.
# Traces to: FR16, FR19, FR05, FR28, UX09
from __future__ import annotations

import asyncpg
from pydantic import BaseModel

from app.reputation import badges_for_members, reputation_for_listings
from app.services.photos import photo_url
from app.services.profession_rules import verdict_for_row
from app.taste import Taste, listing_features
from app.taxonomy_cache import labels_for

CARD_LIMIT = 4
CARD_POOL = 40  # candidates re-ordered in Python before the top CARD_LIMIT are shown


class ProfileCard(BaseModel):
    id: str
    kind: str  # business | professional
    name: str
    headline: str | None
    locality: str
    verified: bool
    availability: str | None  # now | this_week | later
    experience_years: int | None
    matched_labels: list[str]  # the skills that caused this recommendation
    other_labels: list[str]  # the profile's remaining skills, for context
    reputation: dict | None = None
    badges: list[dict] = []  # [IMP-B/FR28] owner's count-based badges, localized
    # [Trust pack] the same profession object as ListingOut.profession (null
    # when no council rule applies); when restricted, the card carries no
    # counts, no reputation badges and none of the hidden fields.
    profession: dict | None = None
    photo_url: str | None = None  # their own photo, when their council allows one
    skills: list[str] = []  # skill slugs, else category slugs: picks the picture beside the name


async def recommend_profiles(
    conn: asyncpg.Connection,
    *,
    skills: list[str],
    categories: list[str],
    exclude_owner_ids: list[str],
    exclude_listing_id: str | None,
    viewer_locality: str | None,
    require_opportunity_participation: bool,
    lang: str,
    taste: Taste | None = None,
    within: tuple[float | None, float | None, float] | None = None,
) -> list[ProfileCard]:
    """`within` = (lat, lng, km) limits the pool to profiles within `km` of
    that point; with no point (lat/lng None) only profiles whose locality
    text matches `viewer_locality` qualify (decision 14, start flow 2026-10).
    None (the default) keeps the unlimited behaviour every other caller has."""
    if not skills and not categories:
        return []
    w_lat = within[0] if within else None
    w_lng = within[1] if within else None
    w_km = within[2] if within else None
    limit_by_text = bool(within) and (w_lat is None or w_lng is None)
    rows = await conn.fetch(
        """SELECT l.*,
                  CASE WHEN l.capability_visible
                       THEN cardinality(ARRAY(SELECT unnest(l.capabilities) INTERSECT SELECT unnest($1::text[])))
                       ELSE 0 END AS skill_overlap,
                  cardinality(ARRAY(SELECT unnest(l.categories) INTERSECT SELECT unnest($2::text[]))) AS category_overlap,
                  ($5::text IS NOT NULL AND l.locality ILIKE '%' || $5 || '%') AS near_viewer
             FROM vyapar_listings.listings l
            WHERE l.state IN ('active_unverified', 'active_verified')
              AND l.discoverable
              AND NOT (l.owner_id = ANY($3::text[]))
              AND ($4::uuid IS NULL OR l.id <> $4::uuid)
              AND (NOT $6 OR l.opportunity_participation)
              AND ((l.capability_visible AND l.capabilities && $1::text[]) OR l.categories && $2::text[])
              AND ($8::double precision IS NULL OR l.lat IS NULL OR l.lng IS NULL
                   OR vyapar_platform.distance_km($8::double precision, $9::double precision, l.lat, l.lng) <= $10::double precision)
              AND (NOT $11::boolean OR ($5::text IS NOT NULL AND l.locality ILIKE '%' || $5 || '%'))
              AND (NOT ($8::double precision IS NOT NULL AND (l.lat IS NULL OR l.lng IS NULL))
                   OR ($5::text IS NOT NULL AND l.locality ILIKE '%' || $5 || '%'))
            ORDER BY skill_overlap DESC,
                     category_overlap DESC,
                     (l.state = 'active_verified') DESC,
                     ($5::text IS NOT NULL AND l.locality ILIKE '%' || $5 || '%') DESC,
                     (l.availability = 'now') DESC,
                     l.updated_at DESC
            LIMIT $7""",
        skills, categories, exclude_owner_ids, exclude_listing_id, viewer_locality,
        require_opportunity_participation, CARD_POOL, w_lat, w_lng, w_km, limit_by_text,
    )
    # [Trust pack] A profile whose council forbids advertising (advocates,
    # architects) gets no verified-first or "available now" boost: among
    # equal skill matches it is ordered by nearness to the viewer, then name,
    # exactly as in search. Others keep the SQL order above.
    def _taste_term(r, neutral: bool) -> float:
        if neutral or taste is None:
            return 0.0
        return round(taste.listing_signal(listing_features(r, None)), 1)  # coarse: a tie-breaker, not a re-ranking

    def _key(item):
        index, r = item
        neutral = not verdict_for_row(r).allow_ranking_boost
        return (-r["skill_overlap"], -r["category_overlap"], -_taste_term(r, neutral),
                0 if neutral else -int(r["state"] == "active_verified"),
                -int(bool(r["near_viewer"])),
                0 if neutral else -int(r["availability"] == "now"),
                (r["name"] or "").lower() if neutral else "", index)

    rows = [r for _, r in sorted(enumerate(rows), key=_key)][:CARD_LIMIT]
    reputation = await reputation_for_listings(conn, rows)
    owner_badges = await badges_for_members(conn, [r["owner_id"] for r in rows], lang)
    wanted = set(skills)
    cards: list[ProfileCard] = []
    for r in rows:
        caps = list(r["capabilities"]) if r["capability_visible"] else []
        matched = [c for c in caps if c in wanted]
        others = [c for c in caps if c not in wanted]
        cards.append(
            ProfileCard(
                id=str(r["id"]),
                kind=r["kind"],
                name=r["name"],
                headline=r["headline"],
                locality=r["locality"],
                verified=r["verification_state"] in ("verified", "expiring"),
                availability=r["availability"],
                experience_years=r["experience_years"],
                matched_labels=labels_for(matched, lang),
                other_labels=labels_for(others, lang),
                reputation=reputation.get(str(r["id"])),
                badges=[b.model_dump() for b in owner_badges.get(r["owner_id"], [])],
                photo_url=photo_url(r["image_url"]),
                skills=(caps or list(r["categories"] or []))[:3],
            )
        )
        _apply_profession(cards[-1], verdict_for_row(r), lang)
    return cards


def _apply_profession(card: ProfileCard, verdict, lang: str) -> None:
    """[Trust pack] Council rules on a recommendation card, exactly as on the
    listing detail for a non-owner (profession_rules.apply_public_view)."""
    from app.reputation import FACT_BADGES
    from app.services.profession_rules import hidden_fields_for, profession_out

    if not verdict.rules:
        return
    hidden = hidden_fields_for(verdict)
    card.profession = profession_out(verdict, lang, hidden=hidden).model_dump()
    for name in ("headline", "availability", "photo_url"):
        if name in hidden:
            setattr(card, name, None)
    if not verdict.allow_public_reviews:
        card.reputation = None
        card.badges = [b for b in card.badges if b.get("key") in FACT_BADGES]
