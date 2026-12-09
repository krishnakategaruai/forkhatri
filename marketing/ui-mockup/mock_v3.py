"""The same direction with a lot of data: top picks, short groups, one find sheet (mock-up only)."""
import subprocess
from pathlib import Path
from mock_v2 import CSS, P, dock, faces
H = Path(__file__).resolve().parent
X = """<style>
.scr{height:100%;background:#fff;padding:22px 16px}.hd{display:flex;justify-content:space-between;align-items:center;font-weight:600;margin-bottom:14px}.find{background:#f1f1f4;border-radius:30px;padding:10px 16px;font-size:14px}
.picks{display:flex;gap:10px;width:600px}.pick{width:300px;height:330px;border-radius:32px;background-size:cover;background-position:center;position:relative;overflow:hidden;color:#fff;display:flex;flex-direction:column;justify-content:flex-end;padding:20px}
.pick:before{content:'';position:absolute;inset:0;background:linear-gradient(transparent 35%,#000d)}.pick>*{position:relative}.pick h1{font-size:32px;margin:6px 0 12px}.pick .em{position:absolute;top:50px;left:90px;font-size:110px}
.gh{display:flex;justify-content:space-between;margin:20px 4px 10px;font-size:14px;color:#2748c9;font-weight:600}.gh b{color:#101014;font:800 21px 'Bricolage Grotesque'}
.r{display:flex;gap:12px;align-items:center;margin-bottom:10px}.sq{width:56px;height:56px;border-radius:18px;background-size:cover;display:grid;place-items:center;font-size:28px;flex:none}.r b{font-size:15px;display:block}.r span{font-size:13px;color:#6b6b73}.r u{margin-left:auto;text-decoration:none;font-size:12px;font-weight:600;background:#f1f1f4;border-radius:20px;padding:6px 10px;white-space:nowrap}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 16px}.chips i{font-style:normal;background:#f1f1f4;border-radius:30px;padding:10px 15px;font-size:14px}.chips .on{background:#101014;color:#fff}.lab{font-size:13px;color:#6b6b73;margin-top:6px}
.search{background:#f1f1f4;border-radius:30px;padding:15px 20px;color:#6b6b73;margin-bottom:12px}.show{background:#101014;color:#fff;border-radius:40px;padding:17px;text-align:center;font-weight:600;margin-top:10px}
</style>"""
def row(art, title, sub, tag):
    style = f"background-image:url('{P}/{art}')" if art.endswith("jpg") else "background:linear-gradient(145deg,#8e6bff,#ff7a8a)"
    return f"<div class=r><div class=sq style=\"{style}\">{'' if art.endswith('jpg') else art}</div><div><b>{title}</b><span>{sub}</span></div><u>{tag}</u></div>"
HOME = ("<div class=scr><div class=hd><span>📍 Hyderabad · 🔔</span><span class=find>🔍 Find</span></div><div class=picks>"
        f"<div class=pick style=\"background-image:url('{P}/gopuram.jpg')\"><small>YOUR NEXT PLAN · SAT 6 AM</small><h1>Srisailam<br>teerth yatra</h1>{faces('Kavita + 6', 'K', 'A', 'M')}</div>"
        "<div class='pick aura'><span class=em>🏏</span><small>SUN 7 AM</small><h1>Box cricket</h1></div></div>"
        "<div class=gh><b>Today</b>See all 14</div>" + row("🧘", "Morning yoga in the park", "7 am · 0.8 km", "12 going") + row("chai.jpg", "Founders' chai meet", "5 pm · Madhapur", "✓ Going")
        + "<div class=gh><b>This weekend</b>See all 38</div>" + row("hampi.jpg", "Hampi weekend trip", "Sat 5 am", "12 left") + row("🎶", "Bhajan evening", "Sun 6 pm · samaj hall", "Your circle") + "</div>" + dock(0))
LIST = ("<div class=scr><div class=hd><span>‹ This weekend · 38</span><span class=find>🔍 Find</span></div><div class=gh><b>Saturday</b></div>"
        + row("hampi.jpg", "Hampi weekend trip", "5 am · Madhapur", "12 left") + row("🏃", "5K community run", "6 am · KBR Park", "40 going") + row("🩸", "Blood donation camp", "10 am · samaj hall", "Your circle")
        + row("📚", "Book circle", "11 am · Kondapur", "6 going") + row("chai.jpg", "Founders' chai meet", "5 pm · Madhapur", "✓ Going") + "<div class=gh><b>Sunday</b></div>"
        + row("🏏", "Sunday box cricket", "7 am · Madhapur", "Need 1") + row("🎨", "Kids' art morning", "10 am · Miyapur", "Family") + row("🎶", "Bhajan evening", "6 pm · samaj hall", "Your circle") + "</div>" + dock(0))
chips = lambda *c: "<div class=chips>" + "".join(f"<i class='{'on' if x.startswith('*') else ''}'>{x.lstrip('*')}</i>" for x in c) + "</div>"
FIND = ("<div class=scr><div class=hd><span>Find</span><span>✕</span></div><div class=search>🎙 Say or type: “cricket near me”</div>"
        "<div class=lab>When</div>" + chips("Today", "Tomorrow", "*Weekend", "This week") + "<div class=lab>What</div>" + chips("🏏 Sports", "🙏 Spiritual", "🚀 Networking", "🧳 Travel", "🎨 Culture", "🤝 Seva")
        + "<div class=lab>Who and how</div>" + chips("*Free", "👨‍👩‍👧 Family", "👵 Elders", "🥗 Veg") + "<div class=lab>Where</div>" + chips("My area", "My zone", "*My city") + "<div class=show>Show 11 plans</div></div>")
cols = (("Home · with 120 events", HOME), ("“See all” · plain, fast list", LIST), ("Find · one sheet", FIND))
page = H / "v3.html"
page.write_text(CSS + X + "".join(f"<div><h4>{t}</h4><div class=ph>{b}</div></div>" for t, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1300,960", f"--screenshot={H / 'milavn-v3.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
