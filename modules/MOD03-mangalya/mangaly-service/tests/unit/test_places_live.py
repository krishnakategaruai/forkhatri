"""Places in no list: found live, or given as latitude and longitude."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from app.components.places import interface as places
from app.components.places import live

FOUND = {
    "category": "place", "addresstype": "village", "name": "Naravaripalle", "lat": "13.6222937", "lon": "79.2635730",
    "address": {"village": "Naravaripalle", "county": "Chandragiri", "state_district": "Tirupati", "state": "Andhra Pradesh",
                "postcode": "517101", "country": "India", "country_code": "in"},
}


@pytest.fixture(autouse=True)
def _fresh(monkeypatch: pytest.MonkeyPatch) -> None:
    live._cache.clear()
    live._recent.clear()
    monkeypatch.setattr(live, "_GAP", 0.0)


def test_Given_a_village_in_no_list_When_searched_live_Then_its_id_resolves_and_it_is_asked_once(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []

    async def ask(path: str, params: dict) -> list[dict]:
        q = params["q"]
        asked.append(q)
        return [FOUND, {**FOUND, "addresstype": "healthcare", "category": "healthcare"}, {**FOUND, "addresstype": "state"}]

    monkeypatch.setattr(live, "_get", ask)
    for _ in range(2):
        [p] = asyncio.run(live.search("Naravaripalle", account="a"))
    assert asked == ["Naravaripalle"]
    assert p.label == "Naravaripalle, Tirupati, Andhra Pradesh 517101, India"
    assert places.get(p.id) == p
    assert p.to_geo()["timezone"] == "Asia/Kolkata"


def test_Given_a_changed_id_Then_it_is_refused() -> None:
    p = live.parse(FOUND)
    other = live.parse({**FOUND, "name": "Elsewhere"})
    assert p and other
    assert places.get(p.id[:-1] + ("0" if p.id[-1] != "0" else "1")) is None
    assert places.get(other.id.split(".")[0] + "." + p.id.split(".")[1]) is None
    assert places.get("live-") is None and places.get("live-x.é") is None


def test_Given_a_server_that_fails_or_a_person_who_asks_too_much_Then_it_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    async def down(path: str, params: dict) -> list[dict]:
        raise httpx.ConnectError("away")

    monkeypatch.setattr(live, "_get", down)
    with pytest.raises(live.LiveSearchUnavailable):
        asyncio.run(live.search("Naravaripalle", account="a"))

    async def none(path: str, params: dict) -> list[dict]:
        return []

    monkeypatch.setattr(live, "_get", none)
    with pytest.raises(live.LiveSearchUnavailable):
        for n in range(live._PER_MINUTE + 1):
            asyncio.run(live.search(f"village {n}", account="a"))
    assert asyncio.run(live.search("another village", account="b")) == []


@pytest.mark.parametrize(
    "typed", ["13.616667, 79.266667", "13.616667 79.266667", "13.616667° N, 79.266667° E", "13°37′0″N 79°16′0″E", "13°37'N79°16'E", "79.266667 E, 13.616667 N"]
)
def test_Given_coordinates_in_the_ways_maps_write_them_Then_they_are_read(typed: str) -> None:
    lat, lon = places.coordinates(typed) or (0, 0)
    assert abs(lat - 13.616667) < 1e-5 and abs(lon - 79.266667) < 1e-5


def test_Given_other_text_Then_it_is_not_a_position() -> None:
    assert [places.coordinates(t) for t in ("522101", "522 101", "12 34", "Guntur", "95.1, 20.2", "Guntur, 522101")] == [None] * 6


def test_Given_coordinates_Then_the_exact_position_is_kept_under_the_nearest_name() -> None:
    p = places.at(13.6167, 79.2667)
    assert p and (p.latitude, p.longitude, p.timezone, p.region) == (13.6167, 79.2667, "Asia/Kolkata", "Andhra Pradesh")
    assert places.get(p.id) == p
    assert places.at(0.0, -140.0) is None


def test_Given_the_other_spelling_When_nothing_is_found_Then_it_is_tried_too(monkeypatch: pytest.MonkeyPatch) -> None:
    async def ask(path: str, params: dict) -> list[dict]:
        q = params["q"]
        return [FOUND] if q == "Naravaripalle, Tirupati" else []

    monkeypatch.setattr(live, "_get", ask)
    assert [p.name for p in asyncio.run(live.search("Naravaripalli, Tirupati", account="a"))] == ["Naravaripalle"]


@pytest.mark.parametrize("written", ["కోడుమూరు", "कोडुमूर", "ಕೋಡುಮೂರು"])
def test_Given_an_indian_script_When_searched_Then_the_listed_place_is_found(written: str) -> None:
    assert "Kurnool" in {p.district for p in places.search(written)}


def test_Given_coordinates_When_the_village_is_found_live_Then_it_names_the_exact_position(monkeypatch: pytest.MonkeyPatch) -> None:
    async def village(path: str, params: dict) -> dict:
        assert (path, params["lat"], params["lon"]) == ("reverse", "13.617", "79.267")
        return FOUND

    monkeypatch.setattr(live, "_get", village)
    p = asyncio.run(live.near(13.61671, 79.26672, account="a"))
    assert p and (p.name, p.latitude, p.longitude) == ("Naravaripalle", 13.61671, 79.26672)

    async def away(path: str, params: dict) -> dict:
        raise httpx.ConnectError("away")

    live._cache.clear()
    monkeypatch.setattr(live, "_get", away)
    p = asyncio.run(live.near(13.61671, 79.26672, account="a"))
    assert p and p.region == "Andhra Pradesh"
