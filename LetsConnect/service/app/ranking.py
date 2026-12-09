# [TR019] Canonical eligibility-then-ranking function with signal allow-list
# (FR19) — the module's single most explicit anti-bias control. Every
# ranked-list endpoint in this codebase (TR015 listings search, TR018
# opportunity feed, TR020 "why this?", TR055 opportunity detail) calls THIS
# module, never a second, independently-coded scorer — closing the exact
# gap `discovery.py`'s IMP09 Decision flagged (an interim listings-only
# scorer used ahead of FR19 existing).
# Approach: `RankingSignals` is a typed struct whose fields are EXACTLY the
# FR19 allow-list (capability/intent/location/timing/value/experience/
# freshness/trust fit) — a structural absence: there is no field for a
# sensitive attribute, community status, account age, paid status,
# popularity, or report signal, so no future change can pass one in without
# first changing this one reviewable type. Hard-constraint exclusion
# (non-Active state, blocks, radius-when-on-site, eligibility mismatch)
# happens in each caller's own repository-layer query/filter BEFORE this
# module ever sees a candidate — this module only scores and diversifies
# what already passed. Weights are a plain dict (a stand-in for the
# `config` table TR019 names — no live config-admin UI exists yet this
# session; see Decisions) with safe defaults on any missing key.
# Traces to: FR19, FR20, TR019, TR020, SP019, SP020
from __future__ import annotations

from pydantic import BaseModel

# [SP019 — this file's own most load-bearing rule] the ONLY allowed scoring
# inputs. Adding a field here for a sensitive attribute, community status,
# account age, paid status, popularity, or report signal is a Critical-
# severity defect at code review, not a style nit — SP019's own text says
# so explicitly.
#
# [Recommendations that learn, 2026-09-30] `taste_fit` is allow-listed for a
# stated reason, not as a precedent: it is computed ONLY from the member's
# OWN actions (applied, hired, saved, shared, "More like this", "Not
# interested" and its reason) over CONTENT attributes of the posts and
# profiles they acted on (skills, category, kind of post, work mode, distance
# band, pay band, shift, experience band, trade words). It reads nothing
# about the poster (no id, name, community, gender, religion, badge) and
# nothing about other members (no popularity, no "people like you") — see
# app/taste.py, whose CONTENT_KEYS is the whole of what it can read. Its value
# is overlap x confidence, so its effective weight ramps from 0 (no history:
# ranking exactly as before) to DEFAULT_WEIGHTS["taste_fit"] after 10
# meaningful actions. It is switched off entirely when the member turns off
# personalised recommendations or usage analytics.
class RankingSignals(BaseModel):
    capability_fit: float = 0.0
    intent_fit: float = 0.0
    location_fit: float = 0.0
    timing_fit: float = 0.0
    value_fit: float = 0.0
    experience_fit: float = 0.0
    freshness_fit: float = 0.0
    trust_fit: float = 0.0
    taste_fit: float = 0.0


DEFAULT_WEIGHTS: dict[str, float] = {
    "capability_fit": 3.0,
    "intent_fit": 2.0,
    "location_fit": 2.0,
    "timing_fit": 1.0,
    "value_fit": 1.0,
    "experience_fit": 1.0,
    "freshness_fit": 1.5,
    "trust_fit": 1.5,
    "taste_fit": 2.0,
}

# [Product-owner i18n rule, 2026-09-15] This module used to hold a
# `SIGNAL_PHRASES` dict of pre-baked English phrases returned directly in
# API responses — a hardcoded-English leak into member-facing JSON.
# `top_signals()` now returns the raw signal KEY (e.g. "capability_fit")
# unchanged; every caller (discovery.py, feed.py) is responsible for
# translating via `translate('ranking.signal.'+key, lang)` before it
# reaches a member. One source of truth for WHICH signals mattered still
# holds — only the language-specific text moved to the i18n catalogs
# (app/i18n/locales/<lang>/ranking.json), so score and explanation can
# never drift (TR020's own anti-drift requirement) in any language.


def score(signals: RankingSignals, weights: dict[str, float] | None = None) -> float:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    return sum(getattr(signals, field) * w.get(field, DEFAULT_WEIGHTS[field]) for field in RankingSignals.model_fields)


def top_signal_keys(signals: RankingSignals, limit: int = 3, weights: dict[str, float] | None = None) -> list[str]:
    """[FR20] Top-N contributing signal KEYS by (weighted) magnitude — reads
    the exact same signals and weights `score()` used, never a separate
    explanation model. Callers translate each key themselves (see module note
    above); a `taste_fit` key is refined by the caller into which phrase fits
    ("Like jobs you applied to", "Similar to posts you saved", "Matches what
    you usually look for")."""
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    weighted = [
        (getattr(signals, f) * w[f], f) for f in RankingSignals.model_fields if getattr(signals, f) > 0
    ]
    weighted.sort(reverse=True)
    return [f for _, f in weighted[:limit]]


def diversify(items: list, provider_key, type_key, max_consecutive: int = 3) -> list:
    """[FR19] No more than `max_consecutive` results in a row share the
    same provider or type — a stable-ish reordering that keeps overall rank
    order as intact as possible while enforcing the cap."""
    result: list = []
    pending = list(items)
    while pending:
        placed = False
        for i, item in enumerate(pending):
            tail = result[-max_consecutive:]
            same_provider = len(tail) == max_consecutive and all(provider_key(t) == provider_key(item) for t in tail)
            same_type = len(tail) == max_consecutive and all(type_key(t) == type_key(item) for t in tail)
            if not (same_provider or same_type):
                result.append(pending.pop(i))
                placed = True
                break
        if not placed:
            # every remaining item would violate the cap — place the best
            # remaining one anyway rather than drop data.
            result.append(pending.pop(0))
    return result


# [TR049] Ranking diagnostics for commercial administration (FR49): the SAME
# scorer, explained. `explain()` returns each allow-listed signal's raw value,
# its configured weight and the weighted contribution, so an operator sees why
# a record scores what it scores. There is deliberately no second scoring
# implementation here — it reads the identical `RankingSignals` struct and
# `DEFAULT_WEIGHTS` that `score()` uses, so a diagnostic can never disagree
# with the real ranking. It also stays read-only: nothing in this module (or
# reachable from the admin surface) can write a weight — `letsconnect_app` holds
# SELECT-only rights on `letsconnect_integration.config`.
# Traces to: FR49, TR049, SP049, TR019
def explain(signals: RankingSignals, weights: dict[str, float] | None = None) -> dict:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    parts = []
    for field, weight in w.items():
        value = getattr(signals, field)
        parts.append({"signal": field, "value": round(value, 4), "weight": weight, "contribution": round(value * weight, 4)})
    parts.sort(key=lambda p: p["contribution"], reverse=True)
    return {"total": round(score(signals, weights), 4), "signals": parts}
