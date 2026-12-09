import json
from api import call
L, N = "mangaly-parent", "new-member"
ids = json.load(open("ids.json")); k = ids["contract"]; e = ids["enq"]
ids["order"] = "4f7c6e9b-b4fc-4747-a798-ba1472d1a113"
show = lambda t, r: print(t, "ok" if r is not None else "-")
show("pay", call(8011, L, "POST", f"/v1/payments/orders/{ids['order']}/simulate", {"outcome": "succeeded"}))
m = "c8b8fa95-0fa4-4075-baa0-7d00564465bf"
show("submit", call(8011, N, "POST", f"/v1/contracts/{k}/milestones/{m}/submit", {"note": "Wiring finished and tested."}))
show("approve", call(8011, L, "POST", f"/v1/contracts/{k}/milestones/{m}/approve", {}))
show("resolve-L", call(8011, L, "POST", f"/v1/enquiries/{e}/resolve", {}))
show("resolve-N", call(8011, N, "POST", f"/v1/enquiries/{e}/resolve", {}))
show("review", call(8011, L, "POST", "/v1/reviews", {"interaction_kind": "enquiry", "interaction_id": e, "recommend": True, "tags": [], "comment": "Neat work, came on time."}))
show("partner", call(8011, N, "POST", f"/v1/partnership-requests/{ids['partner']}/accept", {}))
json.dump(ids, open("ids.json", "w"))
prof = {w: call(8011, w, "GET", "/v1/me/profile")["profile"]["id"] for w in (L, N)}
print(prof)
V, C = "http://localhost:3011", "http://localhost:3014"
MEERA = "33333333-3333-3333-3333-333333333333"
shots = []
def add(prefix, base, persona, rows):
    for n, p in rows:
        shots.append({"name": f"{prefix}-{n}", "persona": persona, "url": base + p, "wait": 5500})
add("v", V, L, [("home", "/"), ("first-run", "/first-run"), ("post", "/post"), ("opp-new", "/opportunities/new"), ("opp", f"/opportunities/{ids['opp']}"), ("applicants", f"/opportunities/{ids['opp']}/applicants"), ("section", "/opportunities/section/new_today"), ("businesses", "/businesses"), ("listing", f"/listings/{prof[N]}"), ("listings-mine", f"/listings/{prof[L]}"), ("enquiries", "/enquiries/mine"), ("enquiry", f"/enquiries/{e}"), ("enquiry-new", f"/enquiries/new?listing={prof[N]}"), ("contracts", "/contracts"), ("contract", f"/contracts/{k}"), ("checkout", f"/payments/checkout/{ids['order']}"), ("partnership-new", f"/partnerships/new?listing={prof[N]}"), ("partnership", f"/partnerships/{ids['partner']}"), ("boost", f"/boost/opportunity/{ids['opp']}"), ("promotions", "/promotions"), ("workspace", f"/workspace/{prof[L]}"), ("activity", "/activity"), ("profile", "/profile"), ("contact", "/profile/contact"), ("learned", "/profile/learned"), ("restrictions", "/profile/restrictions"), ("privacy", "/privacy"), ("outcomes", "/moderation/outcomes"), ("paid", f"/paid-on-time/{prof[N]}")])
add("c", C, L, [("home", "/"), ("discover", "/discover"), ("provider", f"/p/{MEERA}"), ("book", "/book/50000000-0000-4000-8000-000000000001"), ("bookings", "/bookings"), ("booking", f"/bookings/{ids['booking']}"), ("room", f"/room/{ids['booking']}"), ("saved", "/saved"), ("notifications", "/notifications"), ("me", "/me")])
add("c", C, MEERA, [("provide", "/provide"), ("p-profile", "/provide/profile"), ("p-services", "/provide/services"), ("p-availability", "/provide/availability"), ("p-bookings", "/provide/bookings"), ("p-earnings", "/provide/earnings")])
add("c", C, "milavn-moderator", [("a-home", "/admin"), ("a-providers", "/admin/providers"), ("a-provider", f"/admin/providers/{MEERA}"), ("a-expertise", "/admin/expertise"), ("a-reports", "/admin/reports"), ("a-disputes", "/admin/disputes"), ("a-transactions", "/admin/transactions"), ("a-settings", "/admin/settings")])
json.dump(shots, open("list2.json", "w"))
print(len(shots), "screens")
