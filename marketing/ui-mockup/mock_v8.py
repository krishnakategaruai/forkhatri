"""v8 after the researcher and critic: a dated list, Join on every row, labelled Create rows, hard states shown (mock-up only)."""
import subprocess
from pathlib import Path

H = Path(__file__).resolve().parent
ns = {"__file__": str(H / "mock_v7.py")}
CSS = (H / "mock_v7.py").read_text(encoding="utf-8").split("row = lambda")[0]
exec(CSS, ns)
P = "../milavn-video/photos"
FONTS = "../../modules/MOD02-milavn/milavn-web/app/fonts"
CSS = ns["CSS"] + f"""<style>@font-face{{font-family:Tel;src:url('{FONTS}/noto-telugu.woff2')}}body{{font-family:Body,Tel,'Segoe UI Emoji'}}h2,h4{{font-family:Head,Tel}}
.top{{padding:28px 22px 0;color:var(--ink)}}.top b{{font:500 20px Head,Tel}}.ic{{display:flex;gap:18px;font-size:21px;align-items:center}}
.f{{display:flex;gap:22px;padding:22px 22px 12px;border-bottom:1px solid var(--line);font-size:15px;color:var(--soft);white-space:nowrap}}.f b{{color:var(--ink);font-weight:500;position:relative}}.f b:after{{content:'';position:absolute;left:0;right:0;bottom:-13px;height:2px;background:var(--acc)}}
.d{{padding:18px 22px 4px;font:500 13px Body,Tel;color:var(--soft)}}
.ev{{display:flex;gap:14px;padding:13px 22px;border-bottom:1px solid var(--line)}}.th{{width:60px;height:60px;border-radius:12px;flex:none;background:center/cover;display:grid;place-items:center;font-size:27px;border:1px solid var(--line)}}
.ev .m{{flex:1;min-width:0}}.ev h3{{font:500 16px/1.35 Body,Tel}}.ev p{{font-size:14px;line-height:1.45;color:var(--soft)}}.ev u{{text-decoration:none;color:var(--acc);font-size:15px;font-weight:600;align-self:center;white-space:nowrap}}.ev u.in{{color:var(--soft);font-weight:400}}
.nav{{font-size:12px}}.nav i{{font-size:21px}}.note{{margin:14px 22px 0;font-size:14px;line-height:1.5;color:var(--soft)}}.note a{{color:var(--acc);font-weight:600}}
.r{{display:flex;gap:16px;align-items:center;min-height:66px;border-bottom:1px solid var(--line);margin:0 22px}}.r i{{font-style:normal;font-size:22px;width:28px}}.r small{{display:block;font-size:13px;color:var(--soft)}}.r span{{font-size:17px}}.r em{{margin-left:auto;font-style:normal;color:var(--soft)}}
.go{{bottom:26px;left:22px;right:22px;background:#d97706;color:#1a1206}}</style>"""

def ev(title, line1, line2, act="Join", img="", emoji="", done=False):
    pic = f"style=\"background-image:url('{P}/{img}')\"" if img else ""
    return f"<div class=ev><div class=th {pic}>{emoji}</div><div class=m><h3>{title}</h3><p>{line1}<br>{line2}</p></div><u class='{'in' if done else ''}'>{act}</u></div>"

def head(place):
    return f"<div class=top><b>{place} ▾</b><div class=ic>🔍 🔔 <span>➕</span></div></div>"

def filters(*f):
    return f"<div class=f><b>{f[0]}</b>" + "".join(f"<span>{x}</span>" for x in f[1:]) + "</div>"

def nav(*n):
    return "<div class=nav>" + "".join(f"<div class='{'on' if k == 0 else ''}'><i>{e}</i>{t}</div>" for k, (e, t) in enumerate(zip(("🏠", "👥", "📅", "💬", "🙂"), n))) + "</div>"

EN = ("Home", "Circles", "Calendar", "Chats", "You")
HOME = (head("Kukatpally") + filters("All", "Today", "Weekend", "My circles")
        + "<div class=d>Today</div>" + ev("Aarti and bhajan evening", "7 pm · 800 m · Free", "22 going · 3 you know", img="aarti.jpg")
        + "<div class=d>Saturday, 12 Dec</div>" + ev("Srisailam teerth yatra", "6 am · Jubilee Hills", "7 going", "Going ✓", "gopuram.jpg", done=True)
        + ev("Founders' chai meet", "5 pm · Madhapur", "4 going · 16 places left", img="chai.jpg")
        + "<div class=d>Sunday, 13 Dec</div>" + ev("Sunday box cricket", "7 am · Madhapur", "5 going · 7 places left", emoji="🏏") + nav(*EN))
TE = (head("కూకట్‌పల్లి") + filters("అన్నీ", "ఈరోజు", "వారాంతం", "నా సర్కిళ్లు")
      + "<div class=d>ఈరోజు</div>" + ev("హారతి, భజన సాయంత్రం", "సాయంత్రం 7 · 800 మీ · ఉచితం", "22 మంది వస్తున్నారు", "చేరండి", emoji="🪔")
      + "<div class=d>శనివారం, 12 డిసెంబర్</div>" + ev("శ్రీశైలం తీర్థయాత్ర", "ఉదయం 6 · జూబ్లీ హిల్స్", "7 మంది వస్తున్నారు", "వస్తున్నారు ✓", emoji="🛕", done=True)
      + "<div class=d>ఆదివారం, 13 డిసెంబర్</div>" + ev("ఆదివారం క్రికెట్", "ఉదయం 7 · మాదాపూర్", "ఇంకా 7 ఖాళీలు", "చేరండి", emoji="🏏") + nav("హోమ్", "సర్కిళ్లు", "క్యాలెండర్", "చాట్‌లు", "ప్రొఫైల్"))
NEW = (head("Kompally") + filters("All", "Today", "Weekend", "My circles")
       + "<div class=note>Nothing in Kompally this week.<br>Showing plans nearby. <a>Start one</a></div><div class=d>Saturday · within 10 km</div>"
       + ev("Park clean-up drive", "7 am · 6 km · Free", "9 going", emoji="🤝") + ev("Evening badminton", "6 pm · 8 km", "3 places left", emoji="🏸")
       + "<div class=d>Circles you can join</div>" + ev("Kompally walkers", "👣 Morning walks", "18 members", emoji="🚶") + nav(*EN))
r = lambda e, label, value: f"<div class=r><i>{e}</i><div><small>{label}</small><span>{value}</span></div><em>›</em></div>"
CREATE = ("<div class=top><span>✕</span><b>New plan</b><span>🎙️ Say it</span></div><div style='height:18px'></div>"
          + r("🪔", "What", "Friday bhajan") + r("🕖", "When", "Friday, 11 Dec · 7:00 pm") + r("📍", "Where", "Home · Kukatpally") + r("👀", "Who can see it", "My circle only") + r("₹", "Cost", "Free")
          + "<div class=note>Your exact address is shown only to people who join.</div><div style='height:10px'></div>" + r("➕", "Optional", "Photo, places, guests, repeat…") + "<div class=go>Create</div>")
cols = (("Home", "", HOME), ("Telugu · no photos", "dk", TE), ("New area · never empty", "", NEW), ("Create", "", CREATE))
page = H / "v8.html"
page.write_text(CSS + "".join(f"<div><h4>{a}</h4><div class='ph {c}'>{b}</div></div>" for a, c, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1740,930", f"--screenshot={H / 'milavn-v8.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
