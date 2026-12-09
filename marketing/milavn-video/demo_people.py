"""Fills the video scenarios (see SCENARIOS.md) with made-up activity in the LOCAL development database,
through the normal Milavn API. Needs demo_data.py to have run and the QA members seeded."""
import json, subprocess, sys, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V = Path(__file__).parent
API = "http://localhost:8001"
IDS = json.loads((V / "demo_data.json").read_text())
_cookies = {}


def cookie(who):
    who = f"c2000000-0000-4000-8000-{who:012d}" if isinstance(who, int) else who
    if who not in _cookies:
        r = subprocess.run([str(ROOT / "platform/identity-service/.venv/Scripts/python"), str(ROOT / "platform/identity-service/scripts/dev_session.py"), who, "--cookie-header"], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"sign-in {who}: {r.stderr[:300]}")
        _cookies[who] = r.stdout.strip().removeprefix("Cookie: ")
    return _cookies[who]


def call(who, method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Cookie": cookie(who), "Content-Type": "application/json", "Origin": "http://localhost:3001", "Idempotency-Key": str(uuid.uuid4())})
    try:
        with urllib.request.urlopen(req) as res:
            raw = res.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print(f"  skipped {method} {path}: {e.code} {e.read().decode()[:200]}")
        return None


def member(n):
    return f"c2000000-0000-4000-8000-{n:012d}"


circle, yatra, sabha = IDS["circle"], IDS["yatra"]["id"], IDS["sabha"]["id"]

# Family story: women of the samaj join the circle and the yatra, and talk about it.
women = [3, 5, 7, 9, 13, 15]
for n in women:
    call(n, "PUT", "/circles/gender/me", {"gender": "woman"})
call("asha", "POST", f"/circles/{circle}/invites", {"member_ids": [member(n) for n in women]})
for n in women:
    for inv in call(n, "GET", "/circles/invites/mine") or []:
        call(n, "POST", f"/circles/invites/{inv['invite_id']}/respond", {"accept": True})
    call(n, "POST", f"/occurrences/{yatra}/participation", {"status": "going"})
for who, text in [("asha", "Bus leaves the community hall at 6 am sharp on Saturday. 🙏"), (3, "I will bring prasadam for everyone."),
                  (9, "Can my mother-in-law sit in the front? She is 70."), ("asha", "Yes, front seats are kept for our elders."), (15, "Let us practise the bhajan on Friday evening 🪔")]:
    call(who, "POST", f"/circles/{circle}/posts", {"body": text})
for n in [3, 5, 6, 9, 14, 15, 17]:
    call(n, "POST", f"/occurrences/{sabha}/participation", {"status": "going"})

# Gen Z story: Ananya (member 1) and friends in Hyderabad.
place = {"locality_city": "Hyderabad", "locality_zone": "West Zone", "locality_locality": "Madhapur", "locality_state": "Telangana", "locality_lat": 17.4483, "locality_lng": 78.3915}
plans = {
    "cricket": (14, {"title": "Sunday box cricket", "intent_category": "play", "event_format": "meetup", "time_start": "2026-12-13T07:00:00+05:30", "time_end": "2026-12-13T09:00:00+05:30", "capacity": 12, "description": "Friendly 6-a-side. Beginners welcome. Chai after the match.", "audience_tags": ["beginner_friendly"]}, [4, 11, 12, 18, 10]),
    "founders": (4, {"title": "Founders' chai meet", "intent_category": "professional", "event_format": "meetup", "time_start": "2026-12-12T17:00:00+05:30", "time_end": "2026-12-12T19:00:00+05:30", "capacity": 20, "description": "Bring one idea and one problem. No slides.", "audience_tags": ["beginner_friendly"]}, [11, 12, 17, 16]),
    "hampi": (8, {"title": "Hampi weekend trip", "intent_category": "explore", "event_format": "trip", "time_start": "2026-12-19T05:00:00+05:30", "time_end": "2026-12-20T21:00:00+05:30", "capacity": 15, "description": "Ruins, boulders and a sunrise. Overnight stay."}, [17, 5, 2]),
}
for key, (host, body, going) in plans.items():
    if key not in IDS:
        made = call(host, "POST", "/occurrences", {**place, **body})
        if not made:
            sys.exit(f"could not create {key}")
        IDS[key] = made
        (V / "demo_data.json").write_text(json.dumps(IDS, indent=1))
    for n in going:
        call(n, "POST", f"/occurrences/{IDS[key]['id']}/participation", {"status": "going"})
call(1, "POST", f"/occurrences/{IDS['cricket']['id']}/participation", {"status": "going"})
for who, text in [(14, "Ground is booked, 7 am Sunday 🏏"), (4, "We need one more. Anyone?"), (1, "Count me in! I just moved here."), (14, "Welcome Ananya 🎉")]:
    call(who, "POST", f"/occurrences/{IDS['cricket']['id']}/messages", {"body": text})
call(1, "POST", f"/occurrences/{IDS['cricket']['id']}/participation", {"status": "cancelled"})  # so the video can show her tapping Join
print({k: (v["slug"] if isinstance(v, dict) else v) for k, v in IDS.items()})
