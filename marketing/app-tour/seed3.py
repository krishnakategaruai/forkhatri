import json, time
from datetime import datetime, timedelta, timezone
from api import call
L, N = "mangaly-parent", "new-member"
V, C = 8011, 8014
ids = {}
later = lambda d: (datetime.now(timezone.utc) + timedelta(days=d)).replace(hour=11, minute=0, second=0, microsecond=0).isoformat()
show = lambda tag, r: print(tag, json.dumps(r)[:200] if r is not None else None)
for who, ph in ((L, "9800000101"), (N, "9800000102")):
    for kind in ("privacy", "terms"):
        call(V, who, "POST", f"/v1/legal/{kind}/accept")
    p = call(V, who, "GET", "/v1/me/profile")["profile"]["id"]
    r = call(V, who, "POST", f"/v1/listings/{p}/otp/request", {"phone": "+91" + ph}) or {}
    if r.get("dev_code"):
        call(V, who, "POST", f"/v1/listings/{p}/otp/verify", {"code": r["dev_code"]})
    call(V, who, "PATCH", "/v1/me/profile", {"categories": ["food_catering"], "capabilities": ["catering", "cook"]} if who == L else {"categories": ["electrical"], "capabilities": ["electrical"]}, quiet=False)
    call(V, who, "POST", f"/v1/listings/{p}/submit")
o = {"id": json.load(open("ids.json"))["opp"]} or ({"entry_mode": "create", "title": "Electrician needed for our kitchen wiring", "type": "local_service", "description": "New points for two ovens and a deep freezer in our home kitchen.", "location": "Gachibowli", "work_mode": "on_site", "source_segment": "community", "response_method": "in_app", "allow_precall": True, "precall_channel": "call_and_whatsapp", "structured": {"budget_paise": 450000, "urgency": "this_week"}, "lat": 17.4401, "lng": 78.3489})
show("opp", o)
if o:
    ids["opp"] = o["id"]; show("publish", call(V, L, "POST", f"/v1/opportunities/{o['id']}/publish"))
    e = call(V, N, "POST", "/v1/enquiries", {"opportunity_id": o["id"], "message": "I can do this on Thursday. I have 6 years in house wiring."})
    show("apply", e)
    if e:
        ids["enq"] = e["id"]
        show("accept", call(V, L, "POST", f"/v1/enquiries/{e['id']}/accept"))
        for who, t in [(L, "Can you come at 10 am on Thursday?"), (N, "Yes madam, I will bring the cable and switches."), (L, "Good. See you then.")]:
            call(V, who, "POST", f"/v1/enquiries/{e['id']}/messages", {"body": t})
        k = call(V, L, "POST", "/v1/contracts", {"enquiry_id": e["id"], "title": "Kitchen wiring", "kind": "fixed", "total_paise": 420000, "milestones": [{"title": "Wiring and points", "amount_paise": 300000}, {"title": "Testing and cleanup", "amount_paise": 120000}], "propose": True})
        show("contract", k)
        if k:
            ids["contract"] = k.get("id") or k.get("contract", {}).get("id")
            show("c-accept", call(V, N, "POST", f"/v1/contracts/{ids['contract']}/accept"))
            d = call(V, L, "GET", f"/v1/contracts/{ids['contract']}")
            m = (d.get("milestones") or d["contract"]["milestones"])[0]
            f = call(V, L, "POST", f"/v1/contracts/{ids['contract']}/milestones/{m['id']}/fund")
            show("fund", f)
            if f:
                oid = f.get("order_id") or f.get("order", {}).get("id")
                ids["order"] = oid
                show("pay", call(V, L, "POST", f"/v1/payments/orders/{oid}/simulate", {"outcome": "success"}))
                show("submit", call(V, N, "POST", f"/v1/contracts/{ids['contract']}/milestones/{m['id']}/submit", {"note": "Wiring finished and tested."}))
pid = lambda who: call(V, who, "GET", "/v1/me/profile")["profile"]["id"]
show("partner", p := call(V, L, "POST", "/v1/partnership-requests", {"recipient_listing_id": pid(N), "sender_listing_id": pid(L), "need": "An electrician for our function catering stalls", "offer": "Regular work every wedding season", "expectations": "Come on time and test everything", "category": "home_services", "locality": "Gachibowli", "timing": "From January", "next_step": "Meet over tea"}))
if p: ids["partner"] = p["id"]
show("save", call(V, L, "POST", f"/v1/listings/{pid(N)}/save", {}))
show("review", call(V, L, "POST", "/v1/reviews", {"interaction_kind": "enquiry", "interaction_id": ids.get("enq", "x"), "recommend": True, "tags": [], "comment": "Neat work, came on time."}))
show("promo-options", call(V, L, "GET", f"/v1/promotions/options?target_kind=opportunity&target_id={ids.get('opp')}"))
ids["booking"] = json.load(open("ids.json"))["booking"]
json.dump(ids, open("ids.json", "w"))
print(ids)
