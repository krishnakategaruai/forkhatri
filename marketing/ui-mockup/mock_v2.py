"""Second Milavn direction, "Living posters": each case with a photo and without one (mock-up only)."""
import subprocess
from pathlib import Path
H = Path(__file__).resolve().parent
P = "../milavn-video/photos"
CSS = """<meta charset=utf-8><link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Inter:wght@400;500;600&display=swap" rel=stylesheet><style>
*{margin:0;padding:0;box-sizing:border-box}body{width:1300px;height:960px;background:#e9e9ee;font-family:Inter,'Segoe UI';display:flex;gap:35px;padding:20px 30px;color:#101014}
h4{font:700 19px 'Bricolage Grotesque';text-align:center;margin-bottom:14px}.ph{width:390px;height:844px;border-radius:48px;overflow:hidden;position:relative;background:#fff;box-shadow:0 24px 60px #0003}
h1,h2,h3{font-family:'Bricolage Grotesque';letter-spacing:-1.5px}
.full{position:absolute;inset:0;background-size:cover;background-position:center;color:#fff}
.veil{position:absolute;inset:0;background:linear-gradient(#0006 0,transparent 20%,transparent 45%,#000d 78%)}
.aura{background:radial-gradient(circle at 15% 12%,#ffd166 0,transparent 42%),radial-gradient(circle at 92% 30%,#ff5d8f 0,transparent 50%),radial-gradient(circle at 30% 75%,#7b5cff 0,transparent 60%),#2a1b5e}
.glass{background:#ffffff2e;backdrop-filter:blur(22px) saturate(1.6);border:1px solid #ffffff40}
.bar{position:absolute;top:22px;left:18px;right:18px;display:flex;justify-content:space-between}.pill{border-radius:40px;padding:10px 16px;font-weight:600;font-size:14px}
.info{position:absolute;left:24px;right:24px;bottom:112px}.when{font-weight:600;font-size:15px;opacity:.9}h1{font-size:52px;line-height:.98;margin:10px 0 14px;font-weight:800}
.faces{display:flex;align-items:center;font-size:15px;font-weight:500}.faces em{width:34px;height:34px;border-radius:50%;border:2px solid #fff;margin-right:-10px;display:grid;place-items:center;font:600 13px Inter;font-style:normal;color:#fff}.faces span{margin-left:18px}
.go{margin-top:20px;display:flex;gap:10px}.go b{flex:1;background:#fff;color:#101014;border-radius:40px;padding:17px;text-align:center;font-size:17px}.go i{width:56px;border-radius:50%;display:grid;place-items:center;font-style:normal;font-size:21px}
.dock{position:absolute;bottom:22px;left:50%;transform:translateX(-50%);display:flex;gap:6px;border-radius:44px;padding:8px;background:#101014e0;backdrop-filter:blur(20px)}
.dock span{width:50px;height:50px;border-radius:50%;display:grid;place-items:center;font-size:22px}.dock .on{background:#fff}.dock .plus{background:#ff5d5d}
.dots{position:absolute;right:12px;top:330px;display:flex;flex-direction:column;gap:7px}.dots i{width:5px;height:5px;border-radius:5px;background:#fff8}.dots i:first-child{height:22px;background:#fff}
.emoji{position:absolute;top:120px;left:0;right:0;text-align:center;font-size:170px;filter:drop-shadow(0 24px 30px #0005)}
.pad{padding:30px 16px}h2{font-size:42px;font-weight:800;margin:0 6px 18px}
.bento{display:grid;grid-template-columns:1fr 1fr;gap:10px;grid-auto-rows:168px}.t{border-radius:30px;padding:16px;display:flex;flex-direction:column;justify-content:flex-end;background-size:cover;background-position:center;color:#fff;position:relative;overflow:hidden}
.t h3{font-size:23px;line-height:1.05;position:relative}.t small{font-size:13px;position:relative;opacity:.9;margin-top:4px}.t.ph2:before{content:'';position:absolute;inset:0;background:linear-gradient(transparent 30%,#000c)}
.wide{grid-column:span 2;grid-row:span 1;height:100%}.tall{grid-row:span 2}.big{position:absolute;top:14px;right:14px;font-size:46px}
.a{background:linear-gradient(145deg,#ffb25b,#ff5d5d)}.b{background:linear-gradient(145deg,#27c4a0,#1668c4)}.c{background:linear-gradient(145deg,#8e6bff,#d24d9b)}
</style>"""
faces = lambda text, *n: "<div class=faces>" + "".join(f"<em style='background:{c}'>{x}</em>" for x, c in zip(n, ("#e4572e", "#17877d", "#6a4cdb"))) + f"<span>{text}</span></div>"
dock = lambda on: "<div class=dock>" + "".join(f"<span class='{'on' if i == on else 'plus' if i == 2 else ''}'>{e}</span>" for i, e in enumerate(("🏠", "👥", "➕", "💬", "🙂"))) + "</div>"
top = "<div class=bar><span class='pill glass'>📍 Hyderabad</span><span class='pill glass'>🔔 3</span></div>"
def poster(cls, style, extra, when, title, people, cta):
    return f"<div class='full {cls}' {style}><div class=veil></div>{extra}{top}<div class=dots><i></i><i></i><i></i><i></i></div><div class=info><div class=when>{when}</div><h1>{title}</h1>{people}<div class=go><b>{cta}</b><i class=glass>💬</i><i class=glass>↗️</i></div></div></div>{dock(0)}"
A = poster("", f"style=\"background-image:url('{P}/gopuram.jpg')\"", "", "Sat 12 Dec · 6 am · in 4 days", "Srisailam<br>teerth yatra", faces("Kavita + 6 going", "K", "A", "M"), "🙏 I'm coming")
B = poster("aura", "", "<div class=emoji>🏏</div>", "Sun 13 Dec · 7 am · Madhapur", "Sunday box<br>cricket", faces("Need 1 more!", "I", "P", "N"), "🙌 Count me in")
tile = lambda cls, extra, title, sub, big="": f"<div class='t {cls}' {extra}>{f'<span class=big>{big}</span>' if big else ''}<h3>{title}</h3><small>{sub}</small></div>"
ph = lambda n: f"style=\"background-image:url('{P}/{n}')\""
C = ("<div class=pad style='background:#fff;height:100%'><h2>Your people</h2><div class=bento>"
     + tile("tall ph2", ph("aarti.jpg"), "Adyar satsang", "Kavita + 2 you know")
     + tile("a", "", "Weekend cricket", "18 members", "🏏") + tile("b", "", "Founders", "Meets Saturday", "🚀")
     + tile("wide ph2", ph("night.jpg"), "Jaipur samaj", "Town hall this month")
     + tile("c", "", "Women's travel", "Next: Srisailam", "🧳") + tile("ph2", ph("chai.jpg"), "Chai circle", "9 members")
     + "</div></div>" + dock(1))
cols = (("Home · with a photo", A), ("Home · no photo", B), ("Circles · both mixed", C))
page = H / "v2.html"
page.write_text(CSS + "".join(f"<div><h4>{t}</h4><div class=ph>{b}</div></div>" for t, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1300,960", f"--screenshot={H / 'milavn-v2.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
