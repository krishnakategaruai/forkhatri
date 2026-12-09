"""A second electrician job, so the alert and shortlist scenes are real."""
import json
from api import call
L, N = "mangaly-parent", "new-member"
ids = json.load(open("ids.json"))
old = call(8011, L, "GET", f"/v1/opportunities/{ids['opp']}")
body = {k: old[k] for k in ("type", "work_mode", "location", "lat", "lng", "required_capabilities", "compensation") if old.get(k) is not None}
body |= {"source_segment": "community", "required_capabilities": ["electrical"], "title": "Electrician for new kitchen points", "description": "Four new power points and a chimney connection in my home kitchen this week."}
new = call(8011, L, "POST", "/v1/opportunities", body)
print("created", new and (new["id"], new["state"]))
if new and new["state"] == "draft":
    print("submit", (call(8011, L, "POST", f"/v1/opportunities/{new['id']}/submit", {}) or {}).get("state"))
ids["opp2"] = new["id"]
json.dump(ids, open("ids.json", "w"))
for _ in range(3):
    print("matcher", call(8011, N, "POST", "/v1/dev/run-notification-matcher", {}))
    notes = call(8011, N, "GET", "/v1/notifications")
    if any(new["id"] in (n.get("link") or "") for n in notes):
        break
for n in notes[:6]:
    print(n.get("title"), "|", n.get("link"))
