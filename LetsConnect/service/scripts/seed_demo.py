"""Development people and posts, created through the public API exactly as a
person would: sign up, finish the start, post, publish. Re-running skips people
who already exist. Every account uses the password given on the command line.

    .venv/Scripts/python scripts/seed_demo.py --api http://127.0.0.1:8020 --password <dev password>
"""
from __future__ import annotations

import argparse
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request

# name, email, country, timezone, goal, skills, city, headline
PEOPLE = [
    ("Amara Okafor", "amara@letsconnect.example", "NG", "Africa/Lagos", "get_customers", ["digital_marketer", "social_media"], "Lagos", "Campaigns for small brands across West Africa"),
    ("Daniel Reyes", "daniel@letsconnect.example", "US", "America/Chicago", "find_work", ["software", "react", "python"], "Austin", "Full-stack developer, React and Python"),
    ("Sofia Lindqvist", "sofia@letsconnect.example", "SE", "Europe/Stockholm", "get_customers", ["interior_design", "architecture"], "Stockholm", "Calm, practical interiors for homes and studios"),
    ("Priya Nair", "priya@letsconnect.example", "IN", "Asia/Kolkata", "find_work", ["accounting", "tax"], "Bengaluru", "Accounts and tax for growing companies"),
    ("Omar Haddad", "omar@letsconnect.example", "AE", "Asia/Dubai", "get_customers", ["catering", "events"], "Dubai", "Catering for offices and private events"),
    ("Grace Tan", "grace@letsconnect.example", "SG", "Asia/Singapore", "get_customers", ["photography", "video_editing"], "Singapore", "Product and event photography"),
    ("Tom Whitaker", "tom@letsconnect.example", "GB", "Europe/London", "find_work", ["electrical", "plumbing"], "London", "Electrician and plumber, 12 years on site"),
    ("Lucia Moreno", "lucia@letsconnect.example", "ES", "Europe/Madrid", "find_work", ["content_writing", "tutoring"], "Barcelona", "Writer and Spanish tutor"),
]
E, F, L = "employment", "freelance", "local_service"
# poster email, title, type, city, mode, skills, money (main units), description
POSTS = [
    ("amara", "React developer for a storefront rebuild", F, "Lagos", "remote", ["react", "software"], {"budget_type": "fixed", "budget_min": 2500, "budget_max": 4000, "duration": "1_3_months", "experience_level": "intermediate"}, "USD", "We sell home goods across West Africa and need our storefront rebuilt so it loads quickly on slow connections. Designs are ready."),
    ("sofia", "Frontend engineer, design tools", E, "Stockholm", "both", ["react", "software"], {"salary_min": 48000, "salary_max": 60000, "openings": 1}, "SEK", "Join a six-person studio building planning tools for interior designers. You would own the canvas and the component library."),
    ("grace", "Video editor for weekly product reels", F, "Singapore", "remote", ["video_editing"], {"budget_type": "hourly", "hourly_rate_min": 35, "hourly_rate_max": 50, "duration": "ongoing", "experience_level": "intermediate"}, "SGD", "Four short reels a week from footage we shoot. Captions, colour and sound. We brief on Monday and publish on Friday."),
    ("omar", "Event photographer for a two-day summit", L, "Dubai", "on_site", ["photography"], {"budget": 3500, "urgency": "this_week"}, "AED", "Business summit with about 200 guests. We need stage, networking and food shots, with edited photos two days later."),
    ("daniel", "Electrician for a home office rewire", L, "Austin", "on_site", ["electrical"], {"budget": 900, "urgency": "this_week"}, "USD", "Converted garage needs six new outlets, a dedicated circuit and better lighting. Panel has space."),
    ("tom", "Bookkeeper for a small trades company", F, "London", "remote", ["accounting", "tax"], {"budget_type": "hourly", "hourly_rate_min": 22, "hourly_rate_max": 30, "duration": "ongoing", "experience_level": "entry"}, "GBP", "Monthly invoices, expenses and quarterly returns for a team of four. Receipts arrive as photos."),
    ("lucia", "Website and brand for a language school", F, "Barcelona", "remote", ["software", "interior_design"], {"budget_type": "fixed", "budget_min": 1800, "budget_max": 2600, "duration": "1_4_weeks", "experience_level": "intermediate"}, "EUR", "A five-page site with class booking for a small Spanish school, plus a simple logo."),
    ("priya", "Python developer for reporting tools", E, "Bengaluru", "both", ["python", "software"], {"salary_min": 90000, "salary_max": 140000, "openings": 2}, "INR", "Build the reports our finance clients open every morning. Python, SQL and patience for messy spreadsheets."),
    ("amara", "Social media manager, beauty brand", E, "Lagos", "both", ["social_media", "digital_marketer"], {"salary_min": 350000, "salary_max": 500000, "openings": 1}, "NGN", "Plan and run daily content for a fast-growing skincare brand. You will work with two photographers and our founder."),
    ("sofia", "3D visualiser for apartment projects", F, "Stockholm", "remote", ["architecture", "interior_design"], {"budget_type": "fixed", "budget_min": 1200, "budget_max": 2000, "duration": "1_4_weeks", "experience_level": "expert"}, "USD", "Eight still images of two apartments from our plans and material boards."),
    ("grace", "Full-stack engineer, booking platform", E, "Singapore", "remote", ["software", "react", "python"], {"salary_min": 6500, "salary_max": 9000, "openings": 1}, "SGD", "Own the booking flow for photographers and clients, from payment to delivery. Small team, remote within Asia and Europe."),
    ("daniel", "Technical writer for developer guides", F, "Austin", "remote", ["content_writing"], {"budget_type": "hourly", "hourly_rate_min": 45, "hourly_rate_max": 65, "duration": "1_3_months", "experience_level": "intermediate"}, "USD", "Turn our rough notes into clear setup guides and tutorials. You should enjoy running the code yourself."),
]


class Person:
    def __init__(self, api: str) -> None:
        self.api = api
        self.http = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(self.api + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        try:
            with self.http.open(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null")

    def must(self, method: str, path: str, body: dict | None = None):
        status, out = self.call(method, path, body)
        if status >= 400:
            sys.exit(f"{method} {path} -> {status}: {json.dumps(out)[:600]}")
        return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://127.0.0.1:8020")
    ap.add_argument("--password", required=True)
    args = ap.parse_args()
    people: dict[str, Person] = {}
    for name, email, country, tz, goal, skills, city, headline in PEOPLE:
        p = Person(args.api)
        status, out = p.call("POST", "/v1/account/sign-up", {"name": name, "email": email, "password": args.password, "country": country, "timezone": tz})
        if status == 409:
            print("exists  ", name)
            continue
        if status != 201:
            sys.exit(f"sign-up {name}: {status} {out}")
        for kind in ("privacy", "terms"):
            p.must("POST", f"/v1/legal/{kind}/accept")
        out = p.must("POST", "/v1/first-run/start", {"goal": goal, "capabilities": skills, "locality": city, "date_of_birth": "1992-04-12", "headline": headline})
        print("created ", name, "| live:", out["live"], out["publish_blocked"] or "")
        people[email.split("@")[0]] = p
    for who, title, type_, city, mode, skills, money, currency, text in POSTS:
        if who not in people:
            continue
        structured = {(k + "_paise" if k.startswith(("salary", "budget_m", "hourly")) or k == "budget" else k): (v * 100 if k.startswith(("salary", "budget_m", "hourly")) or k == "budget" else v) for k, v in money.items()}
        post = people[who].must("POST", "/v1/opportunities", {"entry_mode": "create", "source_segment": "community", "title": title, "type": type_, "location": city, "work_mode": mode,
                                                             "required_capabilities": skills, "structured": structured, "currency": currency, "description": text})
        pub = people[who].must("POST", f"/v1/opportunities/{post['id']}/publish")
        print("posted  ", title, "|", pub.get("compensation_label") or post["compensation_label"], "|", pub.get("state"))


if __name__ == "__main__":
    main()
