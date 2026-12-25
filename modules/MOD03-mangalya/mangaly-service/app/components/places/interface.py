"""Places — search and look up a place of birth.

A kundli needs the birthplace's coordinates and the time zone it kept on the
day of birth. The browser never supplies those: it sends the id of a place it
found through `search`, and the server resolves the id here, so a stored
latitude, longitude and IANA zone always come from this list.

Data: `data/places.tsv`, built by `scripts/build_places.py` from GeoNames
(CC BY 4.0, see `data/ATTRIBUTION.md`): every Indian place of 5,000+ people,
places of 15,000+ elsewhere, Indian district towns under the names families
use. Villages: `data/villages.tsv.gz`, built by `scripts/build_villages.py`
from India Post's directory, about 150,000 with their PIN code, so a village
missing by name is still found by typing its PIN code.
"""

from __future__ import annotations

import csv
import gzip
import re
import unicodedata
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from typing import Any, Final

__all__ = ["Place", "get", "nearest", "search"]

_DATA: Final = Path(__file__).parent / "data" / "places.tsv"
_VILLAGES: Final = Path(__file__).parent / "data" / "villages.tsv.gz"


@dataclass(frozen=True, slots=True)
class Place:
    id: str
    name: str
    region: str
    country_code: str
    country: str
    latitude: float
    longitude: float
    timezone: str
    population: int
    # Villages only.
    district: str = ""
    pin: str = ""

    @property
    def label(self) -> str:
        """"Visakhapatnam, Andhra Pradesh, India"; the region is skipped when it repeats the name."""
        parts = [self.name]
        if self.region and self.region.lower() != self.name.lower():
            if self.district and self.district.lower() not in (self.name.lower(), self.region.lower()):
                parts.append(self.district)
            parts.append(f"{self.region} {self.pin}".strip())
        parts.append(self.country)
        return ", ".join(parts)

    def to_geo(self) -> dict[str, Any]:
        """What is stored beside `horoscope.birth_place`: everything a chart needs."""
        d = asdict(self)
        d.pop("population")
        if not self.pin:
            d.pop("district")
            d.pop("pin")
        d["label"] = self.label
        return d


def _fold(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(c for c in decomposed if c.isalnum() and not unicodedata.combining(c)).lower()


def _sound(folded: str) -> str:
    """One spelling for the ways an Indian place name is written in English:
    Kothapalli / Kottapally, Lakshmipuram / Laxmipuram, Vemuru / Wemooru."""
    for a, b in (("ksh", "x"), ("ks", "x"), ("sh", "s"), ("ch", "c"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("ph", "p"),
                 ("gh", "g"), ("kh", "k"), ("jh", "j"), ("ee", "i"), ("oo", "u"), ("ou", "u"), ("w", "v"), ("z", "j"), ("y", "i")):
        folded = folded.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", folded)


@cache
def _load() -> tuple[list[Place], list[tuple[str, ...]], dict[str, Place]]:
    places: list[Place] = []
    keys: list[tuple[str, ...]] = []
    with _DATA.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            p = Place(
                id=row["id"],
                # Indian places read as families write them ("Bhimavaram",
                # not the transliteration "Bhīmavaram"); elsewhere the
                # local spelling ("São Paulo") is kept.
                name=row["ascii"] if row["cc"] == "IN" else row["name"],
                region=row["region"],
                country_code=row["cc"],
                country=row["country"],
                latitude=float(row["lat"]),
                longitude=float(row["lon"]),
                timezone=row["tz"],
                population=int(row["population"] or 0),
            )
            places.append(p)
            names = {row["name"], row["ascii"], *[a for a in row["alternates"].split("|") if a]}
            keys.append(tuple(sorted({_fold(n) for n in names if n})))
    with gzip.open(_VILLAGES, "rt", encoding="utf-8", newline="") as z:
        for row in csv.DictReader(z, delimiter="\t"):
            key = re.sub(r"[^a-z0-9]", "", row["name"].lower())
            places.append(
                Place(
                    id=f"po-{row['pin']}-{key}",
                    name=row["name"],
                    region=row["state"],
                    country_code="IN",
                    country="India",
                    latitude=float(row["lat"]),
                    longitude=float(row["lon"]),
                    timezone="Asia/Kolkata",
                    population=0,
                    district=row["district"],
                    pin=row["pin"],
                )
            )
            keys.append((key,))
    return places, keys, {p.id: p for p in places}


@cache
def _sounds() -> list[tuple[str, ...]]:
    return [tuple(_sound(n) for n in names) for names in _load()[1]]


def get(place_id: str) -> Place | None:
    return _load()[2].get(str(place_id))


def _find(name: str, qualifiers: list[str], *, by_sound: bool) -> list[tuple[tuple[int, int, int], Place]]:
    places, keys, _ = _load()
    q = _sound(name) if by_sound else name
    found: list[tuple[tuple[int, int, int], Place]] = []
    for p, names in zip(places, _sounds() if by_sound else keys, strict=True):
        if not any(n.startswith(q) for n in names):
            continue
        if qualifiers:
            where = (_fold(p.region), _fold(p.district), _fold(p.country), _fold(p.country_code), p.pin)
            if not all(any(w and w.startswith(x) for w in where) for x in qualifiers):
                continue
        exact = 0 if q in names else 1
        india = 0 if p.country_code == "IN" else 1
        found.append(((exact, india, -p.population), p))
    found.sort(key=lambda x: x[0])
    return found


def search(query: str, *, limit: int = 8) -> list[Place]:
    """Places whose name (or a common spelling) starts with the query.

    Ordered: exact name first, then India before elsewhere (most members are
    born in India), then by population, so towns come before villages. A
    district, state, country or PIN code narrows it, after a comma or simply as
    the last word ("Kothapalli Guntur"). A PIN code alone lists its villages.
    With few names spelled so, those that sound the same follow."""
    raw = (query or "").strip()
    limit = max(1, min(limit, 20))
    if re.fullmatch(r"[1-9]\d{2}\s?\d{3}", raw):
        pin = raw.replace(" ", "")
        villages = [p for p in _load()[0] if p.pin == pin]
        if not villages:
            return []
        # The town of that PIN code is in the list of towns, which have none.
        near = nearest(villages[0].latitude, villages[0].longitude, max_km=15.0, towns_only=True)
        return [*([near[0]] if near else []), *villages][:20]
    head, *tail = raw.split(",")
    name = _fold(head)
    qualifiers = [x for part in tail for x in [_fold(part)] if x]
    if len(name) < 2:
        return []
    tries = [(name, qualifiers)]
    words = head.split()
    if len(words) > 1 and len(_fold(" ".join(words[:-1]))) >= 2:
        tries.append((_fold(" ".join(words[:-1])), [_fold(words[-1]), *qualifiers]))
    out: dict[str, Place] = {}
    for by_sound in (False, True):
        for n, more in tries:
            for _, p in _find(n, more, by_sound=by_sound):
                out.setdefault(p.id, p)
                if len(out) >= limit:
                    return list(out.values())
    if not out and qualifiers:
        # Towns carry no district: better the towns of that name than nothing.
        return search(head, limit=limit)
    if not out and len(words) > 1:
        return search(" ".join(words[:-1]), limit=limit)
    return list(out.values())


def nearest(latitude: float, longitude: float, *, max_km: float = 300.0, towns_only: bool = False) -> tuple[Place, float] | None:
    """[Owner, 2026-12-09] The listed place closest to a pair of coordinates, with
    the distance in km, or None when nothing is within `max_km`. A family that
    keeps the birthplace's latitude and longitude (a village is not in the list)
    gives them directly; the nearest listed place supplies the time zone and the
    name shown back to them. The coordinates themselves are used for the chart."""
    from math import asin, cos, radians, sin, sqrt

    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        return None
    lat1, lon1 = radians(latitude), radians(longitude)
    if not towns_only:
        # In or beside a town, its name says more than that of a post office.
        town = nearest(latitude, longitude, max_km=min(max_km, 5.0), towns_only=True)
        if town is not None:
            return town
    best: tuple[Place, float] | None = None
    # A degree of latitude is 111 km: nothing further off can be within reach, or nearer than the best so far.
    for p in _load()[0]:
        if towns_only and p.pin:
            continue
        if abs(p.latitude - latitude) * 111.0 > (best[1] if best else max_km):
            continue
        lat2, lon2 = radians(p.latitude), radians(p.longitude)
        a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
        km = 2 * 6371.0 * asin(sqrt(a))
        if best is None or km < best[1]:
            best = (p, km)
    return best if best is not None and best[1] <= max_km else None
