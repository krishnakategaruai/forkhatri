"""Third direction, "Pulse": a living mosaic, stacks that hold any number, and an ask bar (mock-up only)."""
import subprocess
from pathlib import Path
H = Path(__file__).resolve().parent
P = "../milavn-video/photos"
CSS = """<meta charset=utf-8><link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800&family=Inter:wght@400;500;600&display=swap" rel=stylesheet><style>
*{margin:0;padding:0;box-sizing:border-box}body{width:1300px;height:960px;background:#dcdbe4;font-family:Inter,'Segoe UI';display:flex;gap:35px;padding:20px 30px;color:#141218}
h4{font:800 19px 'Bricolage Grotesque';text-align:center;margin-bottom:14px}
.ph{width:390px;height:844px;border-radius:50px;overflow:hidden;position:relative;box-shadow:0 24px 60px #0003;background:radial-gradient(circle at 0 0,#ffe3c4,transparent 45%),radial-gradient(circle at 100% 18%,#e6d6ff,transparent 50%),radial-gradient(circle at 20% 100%,#c9f1e4,transparent 55%),#faf8ff}
h1,h2,h3{font-family:'Bricolage Grotesque';font-weight:800;letter-spacing:-1.4px}.s{padding:24px 14px}
.hd{display:flex;justify-content:space-between;align-items:center;font-size:14px;font-weight:600;padding:0 6px}.me{width:38px;height:38px;border-radius:50%;background:conic-gradient(#ff5d5d,#ffb25b,#7b5cff,#ff5d5d);padding:3px}.me i{display:grid;place-items:center;height:100%;border-radius:50%;background:#fff;font-style:normal}
h1{font-size:44px;line-height:.98;margin:18px 6px 16px}h1 em{font-style:normal;background:linear-gradient(90deg,#ff4d6d,#8b5cf6);-webkit-background-clip:text;color:transparent}
.g{display:grid;grid-template-columns:repeat(6,1fr);grid-auto-rows:84px;gap:8px}
.t{border-radius:28px;position:relative;overflow:hidden;padding:14px;display:flex;flex-direction:column;justify-content:flex-end;color:#fff;background-size:cover;background-position:center}
.t.pic:before{content:'';position:absolute;inset:0;background:linear-gradient(transparent 30%,#000d)}.t>*{position:relative}.t h3{font-size:20px;line-height:1.02;letter-spacing:-.6px}.t small{font-size:12px;opacity:.92;margin-top:4px;font-weight:500}
.t .e{position:absolute;right:8px;top:6px;font-size:44px;filter:drop-shadow(0 8px 10px #0004)}
.live{position:absolute!important;top:12px;left:12px;background:#fff;color:#e11d48;border-radius:20px;padding:5px 10px;font:600 11px Inter}
.o{background:linear-gradient(140deg,#ff9a44,#ff4d6d)}.v{background:linear-gradient(140deg,#8b5cf6,#d946a0)}.k{background:linear-gradient(140deg,#10b981,#2563eb)}.n{background:#17151f}
.ask{position:absolute;left:16px;right:16px;bottom:18px;height:64px;border-radius:40px;background:#17151ff2;color:#fff;display:flex;align-items:center;padding:7px;gap:8px;box-shadow:0 14px 34px #0005}
.ask .a,.ask .m{width:50px;height:50px;border-radius:50%;display:grid;place-items:center;font-size:22px;flex:none}.ask .a{background:#ffffff1f}.ask p{flex:1;font-size:15px;color:#cfcbdc}.ask .m{background:linear-gradient(140deg,#ff4d6d,#8b5cf6)}
.days{display:flex;gap:8px;margin:16px 4px 20px}.days span{flex:1;border-radius:24px;background:#ffffffb0;text-align:center;padding:9px 0;font-size:11px;font-weight:600}.days b{display:block;font:800 20px 'Bricolage Grotesque'}.days .on{background:#17151f;color:#fff}.days i{display:block;height:5px;margin:5px auto 0;border-radius:5px;background:linear-gradient(90deg,#ff4d6d,#8b5cf6)}
.deck{height:108px;border-radius:32px;margin-top:-18px;padding:20px 22px;color:#fff;position:relative;box-shadow:0 -8px 22px #0000002e}.deck h3{font-size:23px}.deck small{font-size:13px;font-weight:500;opacity:.92}.deck .n2{position:absolute;right:22px;top:18px;font:800 34px 'Bricolage Grotesque'}
.open{height:250px;background-size:cover;background-position:center;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden;padding-bottom:34px}.open:before{content:'';position:absolute;inset:0;border-radius:32px;background:linear-gradient(#0003,#000d)}.open>*{position:relative}
.faces{display:flex;align-items:center;margin-top:8px}.faces em{width:30px;height:30px;border-radius:50%;border:2px solid #fff;margin-right:-9px;display:grid;place-items:center;font:600 12px Inter;font-style:normal;background:#e4572e}.faces span{margin-left:16px;font-size:13px}
.you{margin:16px 0 14px auto;width:fit-content;max-width:300px;background:#17151f;color:#fff;border-radius:26px 26px 6px 26px;padding:14px 18px;font-size:16px}
.say{font:800 28px/1.1 'Bricolage Grotesque';letter-spacing:-1px;margin:0 6px 14px}.card{height:188px;margin-bottom:8px}.card h3{font-size:26px}
.chips{display:flex;gap:8px;margin-top:6px;flex-wrap:wrap}.chips span{background:#fff;border-radius:30px;padding:10px 15px;font-size:13px;font-weight:600;box-shadow:0 4px 14px #0000000f}
</style>"""
ph = lambda n: f"style=\"background-image:url('{P}/{n}')\""
def t(c, w, h, title, sub, e="", extra="", style=""):
    return f"<div class='t {c}' style=\"grid-column:span {w};grid-row:span {h};{style}\">{extra}{f'<span class=e>{e}</span>' if e else ''}<h3>{title}</h3><small>{sub}</small></div>"
bg = lambda n: f"background-image:url('{P}/{n}')"
ask = f"<div class=ask><span class=a>➕</span><p>Ask: “anything free tonight?”</p><span class=m>🎙️</span></div>"
HOME = ("<div class=s><div class=hd><span>📍 Hyderabad ▾</span><div class=me><i>🙂</i></div></div><h1>Tonight has<br><em>14 plans</em></h1><div class=g>"
        + t("pic", 4, 3, "Founders'<br>chai meet", "5 pm · 9 going", extra="<span class=live>● STARTS IN 40 MIN</span>", style=bg("chai.jpg"))
        + t("o", 2, 2, "Box<br>cricket", "Need 1", "🏏") + t("n", 2, 1, "💬 3", "new in chats")
        + t("pic", 3, 2, "Srisailam yatra", "You're going ✓", style=bg("gopuram.jpg")) + t("v", 3, 2, "Bhajan<br>evening", "Your circle · 22", "🎶")
        + t("k", 6, 1, "🧘 Yoga · 🏃 Run · 📚 Books", "+ 9 more tonight →") + "</div></div>" + ask)
deck = lambda c, title, sub, n: f"<div class='deck {c}'><h3>{title}</h3><small>{sub}</small><span class=n2>{n}</span></div>"
WEEK = ("<div class=s><div class=hd><span>‹ This week</span><span>112 plans</span></div><div class=days>"
        + "".join(f"<span class='{'on' if d == 'SAT' else ''}'>{d}<b>{n}</b><i style='width:{w}px'></i></span>" for d, n, w in (("TUE", 8, 8), ("WED", 9, 10), ("THU", 10, 12), ("FRI", 11, 18), ("SAT", 12, 34), ("SUN", 13, 28)))
        + f"</div><div class='deck open' {ph('hampi.jpg')} style=\"margin-top:0;background-image:url('{P}/hampi.jpg')\"><h3>🧳 Hampi weekend trip</h3><small>Sat 5 am · 12 seats left</small><div class=faces><em>S</em><em style='background:#17877d'>R</em><em style='background:#6a4cdb'>V</em><span>2 you know</span></div></div>"
        + deck("o", "🏏 Sports", "Cricket, run, badminton", 11) + deck("v", "🙏 Spiritual", "Yatra, bhajan, satsang", 9) + deck("k", "🚀 Networking", "Founders, careers", 6) + deck("n", "🤝 Seva", "Blood camp, food drive", 4) + "</div>" + ask)
card = lambda title, sub, faces, style="", c="pic", e="": f"<div class='t {c} card' style=\"{style}\">{f'<span class=e>{e}</span>' if e else ''}<h3>{title}</h3><small>{sub}</small></div>"
ASK = ("<div class=s><div class=hd><span>✕</span><span>Ask Milavn</span></div><div class=you>Something free on Sunday I can take my parents to</div><div class=say>2 good ones for<br>your family 👇</div>"
       + card("Temple darshan walk", "Sun 7 am · 1.2 km · elder friendly", "", bg("night.jpg")) + card("Samaj bhajan evening", "Sun 6 pm · veg prasad · 22 going", "", "", "v", "🎶")
       + "<div class=chips><span>Nearer</span><span>Morning only</span><span>Add to calendar</span><span>Tell my family ↗️</span></div></div>" + ask)
cols = (("Home · what's alive now", HOME), ("Week · stacks hold any number", WEEK), ("Ask · instead of filters", ASK))
page = H / "v4.html"
page.write_text(CSS + "".join(f"<div><h4>{a}</h4><div class=ph>{b}</div></div>" for a, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1300,960", f"--screenshot={H / 'milavn-v4.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
