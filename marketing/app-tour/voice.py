"""One MP3 per scene with Microsoft's online Indian English voice Neerja (the narration text is sent to Microsoft).

Needs `pip install edge-tts`. Run after tour.py.
"""
import asyncio
import json
from pathlib import Path

import edge_tts

HERE = Path(__file__).resolve().parent

# Vyapar lines written the way a person talks, one per scene in order.
VYAPAR = """Vyapar. Work and customers, close to home.
This is Lakshmi. She runs a home kitchen, and she needs an electrician.
First, just say what you want: find work, hire someone, or get customers.
Your home screen shows work and people near you.
You can post what you need, or set up your profile.
Type it, or simply say it. Vyapar fills in the form for you.
Here's Lakshmi's business page, with her packages.
You can browse businesses and professionals nearby.
And her post is live, with the budget and timing.
Now meet Suresh, an electrician looking for work nearby.
He sees Lakshmi's job, right near him.
He applies. It's free, and nobody should ever ask him to pay.
His profile shows his skills, and his verified phone number.
Now, Lakshmi picks the right person.
All the replies are in one place. Shortlist, hire, or politely decline.
Every request is here, the ones you got, and the ones you sent.
They fix a time in a private chat.
You can also ask any business a question, or ask for a price.
And you decide who can call you, and when.
Time to get the work done, stage by stage.
The job is split into stages, each with a clear amount.
Payments are in test mode for now, so no real money moves yet.
Suresh can see what's been paid, and what comes next.
All your contracts stay together.
Now, the next job. Work that fits you, finds you.
Vyapar also shows Lakshmi who has the right skill, close by.
For Suresh, work that fits his profile comes first, under For you.
He applies, and Lakshmi shortlists him. She can see why he fits.
Suresh is alerted twice: a new match, and you're shortlisted.
One job can become regular business.
Lakshmi proposes a business partnership.
Suresh accepts. Now there's work every season.
A verified business can pay to be promoted.
Who sees it? People searching nearby for that work. It's marked Sponsored, and others keep their place.
Your promotions and receipts are here.
A business plan adds team roles and campaigns.
Your information, your choices.
See what you saved, posted and finished.
This is your work profile, and your business.
See what Vyapar has learned about you, and remove it if you like.
You choose who sees what.
If anything is limited, you're told why.
And you can appeal.
Vyapar, part of For Khatri.""".splitlines()


async def main():
    path = HERE / "tour.json"
    tour = json.loads(path.read_text(encoding="utf-8"))
    assert len(VYAPAR) == len(tour["vyapar"]["scenes"])
    for scene, line in zip(tour["vyapar"]["scenes"], VYAPAR):
        scene["say"] = line
    path.write_text(json.dumps(tour, indent=1), encoding="utf-8")
    (HERE / "voice").mkdir(exist_ok=True)
    for key, video in tour.items():
        for i, scene in enumerate(video["scenes"]):
            await edge_tts.Communicate(scene["say"], "en-IN-NeerjaExpressiveNeural", rate="-4%").save(str(HERE / "voice" / f"{key}-{i}.mp3"))
        print(key, len(video["scenes"]))


asyncio.run(main())
