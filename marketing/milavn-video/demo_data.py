"""Creates the made-up yatra circle and samaj meeting shown in the video, in the LOCAL development database only.
Acts through the normal Milavn API as two development personas: `asha` organises, `mangaly-parent` is the viewer."""
import json, subprocess, sys, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "http://localhost:8001"
OUT = Path(__file__).with_name("demo_data.json")


def cookie(persona):
    r = subprocess.run([str(ROOT / "platform/identity-service/.venv/Scripts/python"), str(ROOT / "platform/identity-service/scripts/dev_session.py"), persona, "--cookie-header"], capture_output=True, text=True, check=True)
    return r.stdout.strip().removeprefix("Cookie: ")


def call(who, method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Cookie": who, "Content-Type": "application/json", "Origin": "http://localhost:3001", "Idempotency-Key": str(uuid.uuid4())})
    try:
        with urllib.request.urlopen(req) as res:
            raw = res.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path}: {e.code} {e.read().decode()[:400]}")


if OUT.exists():
    sys.exit("Already created: " + OUT.read_text())
host, viewer = cookie("asha"), cookie("mangaly-parent")
place = {"locality_city": "Hyderabad", "locality_zone": "West Zone", "locality_locality": "Jubilee Hills", "locality_state": "Telangana", "locality_lat": 17.4325, "locality_lng": 78.4073}
for who in (host, viewer):
    call(who, "PUT", "/circles/gender/me", {"gender": "woman"})
CID = sys.argv[1] if len(sys.argv) > 1 else None  # reuse a circle if an earlier run stopped part way
if CID:
    cid = CID
else:
    circle = call(host, "POST", "/circles", {"name": "Mahila Yatra Mandali", "circle_type": "travel", "women_only": True, "starts_on": "2026-12-12", "ends_on": "2026-12-13",
                                             "description": "Women of our samaj travelling together for darshan.", "locality_city": "Hyderabad", "locality_locality": "Jubilee Hills"})
    cid = circle.get("id") or circle.get("circle_id")
call(host, "PUT", f"/circles/{cid}/trip-plan", {"stops": [
    {"place": "Community hall", "on_day": "2026-12-12", "note": "Bus leaves at 6 am"},
    {"place": "Srisailam temple", "on_day": "2026-12-12", "note": "Darshan and evening aarti"},
    {"place": "Back home", "on_day": "2026-12-13", "note": "Around 5 pm"}]})
call(host, "POST", f"/circles/{cid}/invites", {"member_ids": ["a0000000-0000-4000-8000-000000000003"]})
for inv in call(viewer, "GET", "/circles/invites/mine"):
    if inv["circle"].get("id", inv["circle"].get("circle_id")) == cid:
        call(viewer, "POST", f"/circles/invites/{inv['invite_id']}/respond", {"accept": True})
yatra = call(host, "POST", "/occurrences", {**place, "title": "Srisailam teerth yatra", "intent_category": "explore", "event_format": "trip", "circle_id": cid, "visibility_scope": "circle",
                                            "time_start": "2026-12-12T06:00:00+05:30", "time_end": "2026-12-13T17:00:00+05:30", "capacity": 30,
                                            "audience_tags": ["elder_friendly"], "description": "Darshan, aarti and bhajans together. Bus from the community hall."})
sabha = call(host, "POST", "/occurrences", {**place, "title": "Samaj meeting at the community hall", "intent_category": "meet", "event_format": "town_hall",
                                            "time_start": "2026-12-20T17:00:00+05:30", "time_end": "2026-12-20T19:00:00+05:30",
                                            "audience_tags": ["family_friendly", "elder_friendly"], "description": "Everyone is welcome. Come with your questions and ideas."})
ids = {"circle": cid, "yatra": yatra, "sabha": sabha}
OUT.write_text(json.dumps(ids, indent=1, default=str))
print(OUT.read_text()[:1500])
