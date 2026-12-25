"""How fast each route really is, from the request lines the APIs print (common.request_log).

    vercel logs <deployment> --json | python deploy/vercel/latency.py
    python deploy/vercel/latency.py exported-logs.json

p95 means: 95 of 100 requests were at least this fast. Routes over 500 ms at p95 are marked."""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict

LINE = re.compile(r'\{"level":"\w+","event":"request".*?\}')


def at(values: list[int], share: float) -> int:
    return values[min(len(values) - 1, int(len(values) * share))]


def main() -> None:
    text = open(sys.argv[1], encoding="utf-8") if len(sys.argv) > 1 else sys.stdin
    routes: dict[str, list[int]] = defaultdict(list)
    failed: dict[str, int] = defaultdict(int)
    for raw in text:
        # A log export wraps our line inside its own JSON, with the quotes escaped.
        for found in LINE.findall(raw.replace('\\"', '"')):
            r = json.loads(found)
            name = f"{r['service']} {r['method']} {r['route']}"
            routes[name].append(r["ms"])
            failed[name] += r["status"] >= 500
    if not routes:
        raise SystemExit("No request lines found.")
    print(f"{'p50':>6} {'p95':>6} {'p99':>6} {'count':>6} {'failed':>6}  route")
    for name, ms in sorted(((n, sorted(v)) for n, v in routes.items()), key=lambda x: -at(x[1], 0.95)):
        mark = " <- slow" if at(ms, 0.95) > 500 else ""
        print(f"{at(ms, .5):>6} {at(ms, .95):>6} {at(ms, .99):>6} {len(ms):>6} {failed[name]:>6}  {name}{mark}")


if __name__ == "__main__":
    main()
