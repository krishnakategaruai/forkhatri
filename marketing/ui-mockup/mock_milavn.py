"""Today's Milavn screens beside the suggested ones (mock-up only; the app is not changed)."""
import subprocess
from pathlib import Path
import mock_css
H = Path(__file__).resolve().parent
P = "../milavn-video/photos"
bg = lambda n, pos="center": f"style=\"background-image:url('{P}/{n}');background-position:{pos}\""
who = lambda *a: "<span class=who>" + "".join(f"<em style='background:{c}'>{x}</em>" for x, c in zip(a, ("#b5562f", "#2f6f5e", "#6a4c93"))) + "</span>"
nav = lambda on: "<nav>" + "".join(f"<div class='{'on' if n == on else ''}'><span>{e}</span>{n}</div>" for e, n in (("🏠", "Home"), ("👥", "Circles"), ("➕", "Create"), ("💬", "Chats"), ("🙂", "You"))) + "</nav>"
head = lambda t: f"<div class=top><b>{t}</b><span class=ic>🔔</span></div>"

HOME = f"""<div class=pad>{head('📍 Hyderabad ▾')}
<div class='card big' {bg('gopuram.jpg')}><div class=shade><small>SAT 12 DEC · 6 AM</small><h2>Srisailam teerth yatra</h2><div class=line>{who('K','A','M')} Kavita + 6 are going</div><div class=btn>🙏 I'm coming</div></div></div>
<div class=sec><b>This week</b><span>Calendar 📅</span></div>
<div class=row><i {bg('chai.jpg')}></i><div><b>Founders' chai meet</b><span>Sat 5 pm · Madhapur</span>{who('V','S','R')}</div></div>
<div class=row><i {bg('kw-cricket.jpg')}></i><div><b>Sunday box cricket</b><span>Sun 7 am · Madhapur</span>{who('I','P','N')}</div></div></div>{nav('Home')}"""
CIRCLES = f"""<div class=pad>{head('Circles')}<div class=ask>🔍 Find your people</div>
<div class=sec><b>People you know are here</b></div>
<div class='card mid' {bg('aarti.jpg')}><div class=shade><h2>🪔 Adyar satsang</h2><div class=line>{who('K','A','M')} Kavita + 2 you know<span class=join>Join</span></div></div></div>
<div class='card mid' {bg('night.jpg')}><div class=shade><h2>🏛️ Jaipur samaj</h2><div class=line>{who('S','R','V')} 12 members<span class=join>Join</span></div></div></div></div>{nav('Circles')}"""
YOU = f"""<div class=pad>{head('You')}<div class=me><em>S</em><div><h2>Suresh Kumar</h2><span>Hyderabad · New here 🌱</span></div></div>
<div class=sec><b>Your next plan</b></div><div class=row><i {bg('kw-cricket.jpg')}></i><div><b>Sunday box cricket</b><span>Sun 7 am · you're going ✅</span></div></div>
<div class=sec><b>Your circles</b></div><div class=chips><span>🏏 Weekend cricket</span><span>🪔 Satsang</span><span class=add>＋ Find more</span></div>
<div class=sec><b>You like</b></div><div class=chips><span>🚴 Cycling</span><span class=add>＋ Add</span></div></div>{nav('You')}"""

for name, shot, new in (("milavn-home", "_m-home", HOME), ("milavn-circles", "_m-circles", CIRCLES), ("milavn-you", "_m-me", YOU)):
    page = H / f"{name}.html"
    page.write_text(f"{mock_css.CSS}<div class=col><h4>Today</h4><div class=ph><img src='{shot}.png'></div></div><div class=col><h4>Suggested</h4><div class=ph>{new}</div></div>", encoding="utf-8")
    subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars",
                    "--window-size=900,960", f"--screenshot={H / (name + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=90)
