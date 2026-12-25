"""Live place search — any village, asked from OpenStreetMap as the person searches.

[Owner, 2026-12-25] "All the places which people search, it should be coming
live." The built-in list (`interface.search`) answers at once while typing; a
name it lacks is looked up here, in any script ("నారావారిపల్లె"). Nothing is
added by hand.

The server is Nominatim (`PLACES_LIVE_URL`), whose public policy is one request
a second, a named client, cached answers and no request per keystroke: the
screen asks once the person stops typing, or taps "Search all places". For real
traffic point the setting at our own server. Only the words of the search are
sent: never who searches, or for whom.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import OrderedDict, defaultdict, deque
from typing import Any, Final

import httpx

from app.components.places import interface as places
from app.config.settings import get_settings

log = logging.getLogger(__name__)

_SETTLEMENTS: Final = {
    "city", "town", "village", "hamlet", "municipality", "isolated_dwelling", "suburb", "neighbourhood",
    "quarter", "city_district", "borough", "locality",
}
_GAP: Final = 1.1
_KEEP_SECONDS: Final = 86400
_MAX_WAITING: Final = 6
_PER_MINUTE: Final = 20

_cache: OrderedDict[str, tuple[float, list[places.Place]]] = OrderedDict()
_recent: defaultdict[str, deque[float]] = defaultdict(deque)
_locks: dict[int, asyncio.Lock] = {}
_state = {"last": 0.0, "waiting": 0}


class LiveSearchUnavailable(Exception):
    """Switched off, busy, or the server did not answer."""


def parse(result: dict[str, Any]) -> places.Place | None:
    """A village, town or part of a town; never a street, a shop or a whole state."""
    kind = str(result.get("addresstype") or result.get("type") or "")
    if result.get("category") not in ("place", "boundary") or kind not in _SETTLEMENTS:
        return None
    where = result.get("address") or {}
    name = str(result.get("name") or where.get(kind) or "").strip()
    try:
        lat, lon = float(result["lat"]), float(result["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    cc = str(where.get("country_code") or "").upper()
    if not name or not cc:
        return None
    return places.make(
        name=name[:80],
        district=str(where.get("state_district") or where.get("county") or "")[:80],
        region=str(where.get("state") or "")[:80],
        pin=str(where.get("postcode") or "").replace(" ", "")[:10] if cc == "IN" else "",
        country_code=cc,
        country=str(where.get("country") or "")[:80],
        latitude=lat,
        longitude=lon,
    )


async def _get(path: str, params: dict[str, str]) -> Any:
    async with httpx.AsyncClient(timeout=6.0, headers={"User-Agent": "ForKhatri-Mangalya/1.0"}) as client:
        answer = await client.get(
            f"{get_settings().places_live_url.rstrip('/')}/{path}",
            params={**params, "format": "jsonv2", "addressdetails": "1", "accept-language": "en"},
        )
    answer.raise_for_status()
    return answer.json()


def spellings(query: str) -> list[str]:
    """The words as given, then the other ways the same name is written:
    Naravaripalli / Naravaripalle, Kodumur / Kodumuru, and its English letters."""
    name, comma, rest = places.romanize(query).partition(",")
    forms = [query, name + comma + rest]
    for pattern, others in ((r"pal(?:li|le|ly)\b", ("palle", "palli")), (r"uru?$", ("uru", "ur"))):
        forms += [re.sub(pattern, o, name, flags=re.IGNORECASE) + comma + rest for o in others]
    return list(dict.fromkeys(forms))[:3]


def _allow(account: str) -> bool:
    now = time.monotonic()
    mine = _recent[account]
    while mine and now - mine[0] > 60:
        mine.popleft()
    if len(mine) >= _PER_MINUTE:
        return False
    mine.append(now)
    if len(_recent) > 5000:
        for key in [k for k, v in _recent.items() if not v or now - v[-1] > 60]:
            del _recent[key]
    return True


async def _ask(tries: list[tuple[str, dict[str, str]]], *, key: str, account: str) -> list[places.Place]:
    """The first of `tries` that finds something: cached, one request at a time, a second apart."""
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < _KEEP_SECONDS:
        return hit[1]
    if not get_settings().places_live_url or _state["waiting"] >= _MAX_WAITING or not _allow(account):
        raise LiveSearchUnavailable
    # A lock belongs to one event loop.
    lock = _locks.setdefault(id(asyncio.get_running_loop()), asyncio.Lock())
    found: dict[str, places.Place] = {}
    _state["waiting"] += 1
    try:
        async with lock:
            for path, params in tries:
                await asyncio.sleep(max(0.0, _GAP - (time.monotonic() - _state["last"])))
                try:
                    raw = await _get(path, params)
                except (httpx.HTTPError, ValueError) as exc:
                    log.warning("live place search failed: %s", type(exc).__name__)
                    raise LiveSearchUnavailable from exc
                finally:
                    _state["last"] = time.monotonic()
                for p in filter(None, map(parse, raw if isinstance(raw, list) else [raw])):
                    found.setdefault(p.label, p)
                if found:
                    break
    finally:
        _state["waiting"] -= 1
    out = sorted(found.values(), key=lambda p: p.country_code != "IN")
    _cache[key] = (time.monotonic(), out)
    while len(_cache) > 2000:
        _cache.popitem(last=False)
    return out


async def search(query: str, *, account: str, limit: int = 10) -> list[places.Place]:
    """Raises `LiveSearchUnavailable`; an empty list means the place is not known there either."""
    q = " ".join(query.split())[:80]
    if len(q) < 3:
        return []
    tries = [("search", {"q": form, "limit": "20"}) for form in spellings(q)]
    return (await _ask(tries, key=q.casefold(), account=account))[:limit]


async def near(latitude: float, longitude: float, *, account: str) -> places.Place | None:
    """The village at a position (sent to about 100 m), keeping the exact position given.
    Without an answer the nearest listed place names it."""
    where = {"lat": f"{latitude:.3f}", "lon": f"{longitude:.3f}", "zoom": "13"}
    try:
        found = await _ask([("reverse", where)], key=f"@{where['lat']},{where['lon']}", account=account)
    except LiveSearchUnavailable:
        found = []
    return places.at(latitude, longitude, named=found[0] if found else None)
