"""Live check: a match always uses the kundli of the birth details saved now.

Joins two test people, changes the groom's birth time and place through the API,
and after every save compares the match on the profile with the same details typed
into the Kundli matching page. Needs the API, the identity service and the
horoscope service. MANGALY_CHECK_API_NO_HOROSCOPE may name a second API that
cannot reach the horoscope service, to check a save made while it is down.
Removes everyone it created. Run: python -m scripts.check_kundli_follows_details
"""

from __future__ import annotations

import os
import sys
from typing import Any
from urllib.parse import quote

from app.components.profile.horoscope_fields import NAKSHATRAS
from scripts import _check_support as support
from scripts import check_candidate_yes as people


def main() -> int:
    ok = bad = 0

    def expect(what: str, good: bool, seen: Any = "") -> None:
        nonlocal ok, bad
        ok, bad = ok + good, bad + (not good)
        print(("PASS " if good else "FAIL ") + what + ("" if good else f"  -> {seen}"))

    people.remove_people()
    try:
        groom = people.join(people.PHONES[0], "Rohan Mehra")
        bride = people.join(people.PHONES[1], "Priya Khanna")
        people.make_profile(groom, "male")
        people.make_profile(bride, "female")

        def place(q: str) -> str:
            return groom.call("GET", f"/profile/places/search?q={quote(q)}")[1][0]["id"]

        hyderabad, dallas = place("Hyderabad, Telangana"), place("Dallas")
        born = {p.id: p.call("GET", "/profile/me")[1]["date_of_birth"] for p in (groom, bride)}

        def save(person: people.Person, time: str | None, where: str | None, api: str = support.API) -> None:
            body: dict[str, Any] = {
                "birth_time": {"state": "value", "value": time} if time else {"state": "declined", "value": None},
                "birth_time_accuracy": {"state": "value", "value": "exact" if time else "unknown"},
                "birth_place_geo": {"state": "value", "value": {"place_id": where}} if where else {"state": "declined", "value": None},
            }
            status, out = person.client.json("PATCH", f"{api}/profile/horoscope", body)
            assert status == 204, (status, out)

        def typed(time: str | None, where: str) -> Any:
            def side(p: people.Person, t: str | None, w: str) -> dict[str, Any]:
                return {"birth_date": born[p.id], "birth_time": t, "accuracy": "exact" if t else "unknown", "place_id": w}

            status, out = groom.call(
                "POST", "/horoscope/check", {"groom": side(groom, time, where), "bride": side(bride, "09:10", hyderabad)}
            )
            assert status == 200, (status, out)
            return out["match"]

        def same(what: str, time: str | None, where: str) -> None:
            want = typed(time, where)
            for who, viewer, other in (("groom", groom, bride), ("bride", bride, groom)):
                got = viewer.call("GET", f"/horoscope/match/{other.id}")[1]
                m = got.get("match") or {}
                expect(
                    f"{what}, seen by the {who}",
                    all(m.get(k) == want[k] for k in ("ashtakoota", "porutham", "mangal")),
                    [got.get("missing"), (m.get("mangal") or {}).get("groom"), want["mangal"]["groom"]],
                )

        save(bride, "09:10", hyderabad)
        save(groom, "06:15", hyderabad)
        same("first birth time", "06:15", hyderabad)
        save(groom, "18:40", hyderabad)
        same("time corrected", "18:40", hyderabad)
        save(groom, "06:15", hyderabad)
        same("time changed back", "06:15", hyderabad)
        save(groom, "06:15", dallas)
        same("place corrected", "06:15", dallas)
        save(groom, None, hyderabad)
        same("time not known", None, hyderabad)

        save(groom, "06:15", hyderabad)
        save(groom, "06:15", None)
        out = bride.call("GET", f"/horoscope/match/{groom.id}")[1]
        expect("place removed: no match from the old kundli", out["missing"] == "NO_CHART_OTHER", out["missing"])

        if down := os.environ.get("MANGALY_CHECK_API_NO_HOROSCOPE"):
            save(groom, "06:15", hyderabad)
            save(groom, "18:40", hyderabad, down)
            out = bride.call("GET", f"/horoscope/match/{groom.id}")[1]
            expect("saved while the calculation is down: the old kundli is not used", out["missing"] == "NO_CHART_OTHER", out["missing"])
            same("worked out when the person next looks", "18:40", hyderabad)

        save(groom, "06:15", hyderabad)
        wrong = {"nakshatra": {"state": "value", "value": "ashwini"}, "rashi": {"state": "value", "value": "mesh"}}
        groom.call("PATCH", "/profile/horoscope", wrong)
        out = bride.call("GET", f"/horoscope/match/{groom.id}")[1]
        moon = (out.get("moons") or {}).get("groom") or {}
        expect("the star the match used is given", bool(moon.get("nakshatra") and moon.get("rashi")), moon)
        expect("a different star in the biodata is pointed out", moon.get("stated_nakshatra") == "ashwini", moon)

        # The same pair by birth star alone, as a purohit works, and by a village.
        full = typed("06:15", hyderabad)
        moons = groom.call("GET", f"/horoscope/match/{bride.id}")[1]["moons"]
        by_star = {
            side: {"nakshatra": NAKSHATRAS[moons[side]["nakshatra"] - 1], "pada": moons[side]["pada"]} for side in moons
        }
        status, out = groom.call("POST", "/horoscope/check", by_star)
        got = (out.get("match") or {}) if status == 200 else {}
        expect("the birth stars alone give the same gunas", got.get("ashtakoota") == full["ashtakoota"], (status, out))
        expect("and the same poruthams", got.get("porutham") == full["porutham"], status)
        expect("a pada that does not exist is refused", groom.call("POST", "/horoscope/check", {**by_star, "bride": {"nakshatra": "ashwini", "pada": 5}})[0] == 422)
        village = typed("06:15", place("Vinjanampadu, Guntur"))
        expect("a village can be used, and gives the same gunas", village["ashtakoota"] == full["ashtakoota"])
    finally:
        people.remove_people()
    print(f"\n{ok} passed, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
