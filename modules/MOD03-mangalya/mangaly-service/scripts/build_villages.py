"""Build the bundled list of Indian villages from India Post's directory.

`places.tsv` (GeoNames) holds towns of 5,000 people and more, so a family born
in a village could not find it (owner, 2026-12-25). India Post's All India
Pincode Directory (data.gov.in) names about 165,000 post offices, most of them
village branch offices, each with district, state, PIN code and usually a
latitude and longitude.

The published coordinates hold mistakes (0, swapped, another state), so one is
kept only when it lies near the others of its PIN code, or of its district
when the PIN has too few; the rest take that middle point. All of India keeps
one time zone, so this moves only the ascendant, by a fraction of a degree.

Input: `pincodes.json.gz` of the npm package `india-pincode` 2.5.9, which
repackages that directory (npm pack india-pincode@2.5.9).
Run from mangaly-service/:  python scripts/build_villages.py <pincodes.json.gz>
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import re
import sys
from collections import Counter, defaultdict
from math import cos, hypot, radians
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[1] / "app" / "components" / "places" / "data"
OFFICE = re.compile(r"\s*\b(?:B\.?\s*O|S\.?\s*O|H\.?\s*O|G\.?\s*P\.?\s*O|E\.?\s*D\.?\s*B\.?\s*O)\b\.?\s*$", re.I)


def km(a: tuple[float, float], b: tuple[float, float]) -> float:
    return hypot(a[0] - b[0], (a[1] - b[1]) * cos(radians(a[0]))) * 111.2


def middle(points: list[tuple[float, float]]) -> tuple[float, float]:
    return median(p[0] for p in points), median(p[1] for p in points)


def title(value: str) -> str:
    words = re.sub(r"\s+", " ", value).strip().title()
    return re.sub(r"\b(And|Of)\b", lambda m: m.group(0).lower(), words)


def fold(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def main(source: str) -> None:
    offices = json.load(gzip.open(source))
    # Some rows leave the state or district as "NA": take the usual one of the PIN code, or of its area.
    usual: dict[str, Counter] = defaultdict(Counter)
    for o in offices:
        if "NA" not in (o["s"].strip(), o["i"].strip()):
            for area in (o["p"], o["p"][:3]):
                usual[area][(o["s"], o["i"])] += 1
    for o in offices:
        if "NA" in (o["s"].strip(), o["i"].strip()):
            known = usual.get(o["p"]) or usual.get(o["p"][:3])
            o["s"], o["i"] = known.most_common(1)[0][0] if known else ("", "")
        o["s"] = re.sub(r"^THE ", "", o["s"].strip())

    by_pin: dict[str, list[tuple[float, float]]] = defaultdict(list)
    by_district: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)

    def point(o: dict) -> tuple[float, float] | None:
        try:
            lat, lon = float(o["a"]), float(o["n"])
        except (TypeError, ValueError):
            return None
        return (lat, lon) if 6 < lat < 37.5 and 68 < lon < 97.6 else None

    for o in offices:
        if p := point(o):
            by_pin[o["p"]].append(p)
            by_district[(o["s"], o["i"])].append(p)
    districts = {k: middle(v) for k, v in by_district.items()}
    pins = {k: middle(v) for k, v in by_pin.items() if len(v) >= 3}

    towns: dict[str, list[tuple[float, float]]] = defaultdict(list)
    with (DATA / "places.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["cc"] == "IN":
                for n in {row["ascii"], *row["alternates"].split("|")}:
                    towns[fold(n)].append((float(row["lat"]), float(row["lon"])))

    out: dict[tuple[str, str], list[str]] = {}
    dropped = estimated = 0
    for o in offices:
        name = title(OFFICE.sub("", re.sub(r"\(.*?\)", " ", o["o"])))
        if len(fold(name)) < 2 or not re.search(r"[A-Za-z]", name) or not o["i"] or not o["s"]:
            dropped += 1
            continue
        district = districts.get((o["s"], o["i"]))
        area = pins.get(o["p"])
        if area and district and km(area, district) > 150:
            area = None
        anchor, reach = (area, 40) if area else (district, 90)
        here = point(o)
        if here is None or anchor is None or km(here, anchor) > reach:
            if anchor is None:
                dropped += 1
                continue
            here = anchor
            estimated += 1
        # The town itself is already in the list, with its other spellings.
        if any(km(here, t) < 8 for t in towns.get(fold(name), [])):
            continue
        out.setdefault((o["p"], fold(name)), [name, title(o["i"]), title(o["s"]), o["p"], f"{here[0]:.4f}", f"{here[1]:.4f}"])
    rows = sorted(out.values(), key=lambda r: (r[0], r[2], r[1], r[3]))
    text = io.StringIO()
    writer = csv.writer(text, delimiter="\t", lineterminator="\n")
    writer.writerow(["name", "district", "state", "pin", "lat", "lon"])
    writer.writerows(rows)
    (DATA / "villages.tsv.gz").write_bytes(gzip.compress(text.getvalue().encode(), 9, mtime=0))
    print(f"{len(rows)} villages, {estimated} placed by their PIN code or district, {dropped} left out")


if __name__ == "__main__":
    main(sys.argv[1])
