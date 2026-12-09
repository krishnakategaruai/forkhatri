"""Scenarios for the Vyapar and Counsel videos (English). Writes tour.json and SCENARIOS.md."""
import json
from pathlib import Path

VYAPAR = {"title": "Vyapar", "tag": "Work and customers, close to home.", "color": ["#eef1fd", "#b9c4f2"], "chapters": [
    ("Meet Lakshmi", "She runs a home kitchen and needs an electrician.", [
        ("v-first-run", "Say what you want: find work, hire someone, or get customers."),
        ("v-home", "Home shows work and people near you."),
        ("v-post", "Post a need, or set up your profile."),
        ("v-opp-new", "Type it, or just say it. Vyapar fills in the form."),
        ("v-listings-mine", "Lakshmi's business page, with her packages."),
        ("v-businesses", "Browse businesses and professionals nearby."),
        ("v-opp", "Her post is live, with budget and timing.")]),
    ("Meet Suresh", "An electrician looking for work nearby.", [
        ("v-w-home", "Suresh sees her job near him."),
        ("v-w-opp", "He applies. It is free, and nobody should ask him to pay."),
        ("v-listing", "His profile shows his skills and verified phone.")]),
    ("Choose and talk", "Lakshmi picks the right person.", [
        ("v-applicants", "All replies in one place: shortlist, hire or decline."),
        ("v-enquiries", "Every request, received and sent."),
        ("v-enquiry", "They agree the time in a private chat."),
        ("v-enquiry-new", "Or ask any business a question or a price."),
        ("v-contact", "You decide who can call you, and when.")]),
    ("Get it done", "Work and money, stage by stage.", [
        ("v-contract", "The job is split into stages with clear amounts."),
        ("v-checkout", "Payments run in test mode today. No real money moves yet."),
        ("v-w-contract", "Suresh sees what is paid and what is next."),
        ("v-contracts", "All your contracts together.")]),
    ("The next job", "Work that fits you finds you.", [
        ("v-m-people", "Vyapar also shows Lakshmi who has the right skill, close by."),
        ("v-m-home", "For Suresh, work that fits his profile comes first, under For you."),
        ("v-m-shortlist", "He applies, and Lakshmi shortlists him. She can see why he fits."),
        ("v-m-told", "Suresh is alerted twice: a new match, and you're shortlisted.")]),
    ("Grow", "From one job to regular business.", [
        ("v-partnership-new", "Propose a business partnership."),
        ("v-partnership", "Suresh accepts. Now there is work every season."),
        ("v-boost", "A verified business can pay to be promoted."),
        ("v-businesses", "Who sees it? People searching nearby for that work. It's marked Sponsored, and others keep their place."),
        ("v-promotions", "Your promotions and receipts."),
        ("v-workspace", "A business plan adds team roles and campaigns.")]),
    ("You stay in control", "Your data, your choices.", [
        ("v-activity", "What you saved, posted and finished."),
        ("v-profile", "Your work profile and your business."),
        ("v-learned", "See what Vyapar learned about you, and remove it."),
        ("v-privacy", "Choose who sees what."),
        ("v-restrictions", "If anything is limited, you are told why."),
        ("v-outcomes", "And you can appeal.")]),
]}

COUNSEL = {"title": "Counsel", "tag": "One hour with someone who has done it.", "color": ["#f6efe6", "#d8c3a5"], "chapters": [
    ("Lakshmi's question", "Should her pickle business start catering?", [
        ("c-home", "Describe what you need in your own words."),
        ("c-discover", "Find people by subject, city, language and rating."),
        ("c-provider", "Meera has built two companies. See what was checked."),
        ("c-saved", "Save people you may want later."),
        ("c-book", "Pick a time and say what you need help with."),
        ("c-booking", "Booked. The details and messages stay together."),
        ("c-bookings", "All your consultations in one place."),
        ("c-room", "A working room: video, chat, notes, actions and files."),
        ("c-notifications", "Reminders, so nothing is missed."),
        ("c-me", "Choose your language and look.")]),
    ("Meera's side", "Share what you know and earn.", [
        ("c-provide", "Steps to go live, and your verification."),
        ("c-p-profile", "Tell people who you are."),
        ("c-p-services", "Set your consultations and your price."),
        ("c-p-availability", "Choose your weekly hours."),
        ("c-p-bookings", "See who booked you and why."),
        ("c-p-earnings", "Track earnings and ask for a payout.")]),
    ("How trust is kept", "What the Counsel team does behind the scenes.", [
        ("c-a-home", "Everything waiting for a decision."),
        ("c-a-providers", "New consultants are reviewed before going live."),
        ("c-a-provider", "Their evidence is checked, one item at a time."),
        ("c-a-expertise", "New subject areas are approved."),
        ("c-a-reports", "Reports are looked into."),
        ("c-a-disputes", "Disputes are decided."),
        ("c-a-transactions", "Every payment can be traced."),
        ("c-a-settings", "Fees and cancellation rules are set clearly.")]),
]}

tour, md = {}, ["# Vyapar and Counsel video scenarios", "", "People are made up. Screens are the real apps on test data."]
for key, v in (("vyapar", VYAPAR), ("counsel", COUNSEL)):
    scenes = [{"kind": "title", "head": v["title"], "sub": v["tag"], "say": f"{v['title']}. {v['tag']}"}]
    md += ["", f"## {v['title']}"]
    for head, sub, items in v["chapters"]:
        scenes.append({"kind": "title", "head": head, "sub": sub, "say": f"{head}. {sub}"})
        md += ["", f"### {head}", sub, ""]
        for shot, line in items:
            assert Path("shots", shot + ".png").exists(), shot
            scenes.append({"kind": "screen", "shot": shot, "head": head, "say": line})
            md.append(f"- {line} (`{shot}`)")
    scenes.append({"kind": "title", "head": v["title"], "sub": v["tag"], "say": f"{v['title']}, part of For Khatri."})
    tour[key] = {"color": v["color"], "scenes": scenes}
Path("tour.json").write_text(json.dumps(tour, indent=1), encoding="utf-8")
Path("SCENARIOS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
used = {s.get("shot") for v in tour.values() for s in v["scenes"]}
print({k: len(v["scenes"]) for k, v in tour.items()}, "unused:", [p.stem for p in Path("shots").glob("*.png") if p.stem not in used])
