"""Today vs suggested for Home and Create: topic orbs, one living poster, and a sentence instead of a form (mock-up only)."""
import subprocess
from pathlib import Path

H = Path(__file__).resolve().parent
P = "../milavn-video/photos"
CSS = """<meta charset=utf-8><link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Inter:wght@400;500;600&display=swap" rel=stylesheet><style>
*{margin:0;padding:0;box-sizing:border-box}body{width:1740px;height:930px;background:#d9d8e0;font-family:Inter,'Segoe UI','Segoe UI Emoji';display:flex;gap:24px;padding:18px 24px;color:#141218}
h4{font:800 20px 'Bricolage Grotesque';text-align:center;margin-bottom:12px}h4 i{font-style:normal;color:#77737f}
.ph{width:390px;height:844px;border-radius:50px;overflow:hidden;position:relative;box-shadow:0 24px 60px #0003;background:#0d0d0f}.ph>img{width:100%}
.new{background:radial-gradient(circle at 0 0,#ffdcb8,transparent 42%),radial-gradient(circle at 100% 22%,#e2d0ff,transparent 50%),radial-gradient(circle at 10% 100%,#c6f0e2,transparent 52%),#fbf9ff}
.hd{display:flex;justify-content:space-between;align-items:center;padding:24px 22px 0;font-size:14px;font-weight:600}
.av{width:38px;height:38px;border-radius:50%;display:grid;place-items:center;background:#fff;box-shadow:0 0 0 3px #ff5d7a;font-size:19px}
.orbs{display:flex;gap:12px;padding:18px 18px 4px;align-items:flex-end}.orb{text-align:center;font-size:12px;font-weight:600}
.orb b{display:grid;place-items:center;border-radius:50%;margin-bottom:6px;box-shadow:inset 0 -10px 18px #0002,inset 0 8px 14px #fff8,0 10px 20px #0002;position:relative;font-weight:400}
.orb u{position:absolute;right:-2px;top:-2px;background:#17151f;color:#fff;text-decoration:none;font:600 11px Inter;border-radius:20px;padding:3px 7px}
.poster{margin:14px 12px 0;height:500px;border-radius:40px;position:relative;background:url('%P%/aarti.jpg') center/cover;color:#fff;box-shadow:0 22px 40px #0004;z-index:2}
.poster:before{content:'';position:absolute;inset:0;border-radius:40px;background:linear-gradient(#0002 35%,#000e)}
.when{position:absolute;left:18px;top:18px;background:#fff;color:#e11d48;border-radius:30px;padding:8px 13px;font:600 12px Inter}
.pb{position:absolute;left:22px;right:22px;bottom:20px}.pb h2{font:800 42px/.98 'Bricolage Grotesque';letter-spacing:-1.6px}.pb p{font-size:14px;margin:10px 0 14px;opacity:.93}
.slide{height:62px;border-radius:40px;background:#ffffff2e;backdrop-filter:blur(14px);border:1px solid #ffffff55;display:flex;align-items:center;padding:6px;gap:14px;font-weight:600;font-size:16px}
.slide b{width:50px;height:50px;border-radius:50%;background:#fff;color:#141218;display:grid;place-items:center;font-size:22px}.slide span{margin-left:auto;margin-right:16px;opacity:.7;letter-spacing:3px}
.peek{position:absolute;left:30px;right:30px;height:90px;border-radius:34px}
.dock{position:absolute;left:50%;transform:translateX(-50%);bottom:18px;display:flex;gap:6px;background:#17151ff2;border-radius:40px;padding:7px;z-index:5;box-shadow:0 14px 30px #0005}
.dock i{font-style:normal;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-size:23px}.dock i.on{background:#ffffff26}.dock i.add{background:linear-gradient(140deg,#ff4d6d,#8b5cf6)}
.tk{margin:16px 20px 0;height:270px;border-radius:36px;position:relative;overflow:hidden;color:#fff;background:linear-gradient(150deg,#ff9a44,#ff4d6d 55%,#8b5cf6);padding:22px;display:flex;flex-direction:column;justify-content:flex-end;transform:rotate(-2deg);box-shadow:0 24px 40px #ff4d6d55}
.tk .big{position:absolute;right:4px;top:-6px;font-size:150px;transform:rotate(12deg);filter:drop-shadow(0 18px 18px #0005)}.tk h2{font:800 34px/1 'Bricolage Grotesque';letter-spacing:-1.2px}.tk p{font-size:14px;margin-top:8px}
.say{padding:26px 24px 0;font:600 29px/1.85 'Bricolage Grotesque';letter-spacing:-.8px;color:#55505f}
.say b{font-weight:800;color:#141218;background:#fff;border-radius:18px;padding:3px 13px;box-shadow:0 6px 16px #0000001a;white-space:nowrap}.say b.hot{background:#17151f;color:#fff}
.mic{position:absolute;left:20px;right:20px;bottom:22px;display:flex;gap:10px}.mic i{font-style:normal;width:64px;height:64px;border-radius:50%;background:#fff;display:grid;place-items:center;font-size:26px;box-shadow:0 8px 22px #0002}
.mic span{flex:1;height:64px;border-radius:40px;background:#17151f;color:#fff;display:grid;place-items:center;font-weight:600;font-size:17px}
</style>""".replace("%P%", P)

orb = lambda e, name, size, c, n="": f"<div class=orb><b style='width:{size}px;height:{size}px;font-size:{size // 2}px;background:{c}'>{e}{f'<u>{n}</u>' if n else ''}</b>{name}</div>"
HOME = ("<div class=hd><span>📍 Kukatpally ▾</span><div class=av>🙂</div></div><div class=orbs>"
        + orb("🪔", "Bhajan", 84, "#ffd08a", 3) + orb("🏸", "Badminton", 70, "#b9ecd2", 2) + orb("🛕", "Yatra", 62, "#ffc2cf", 1) + orb("🤝", "Seva", 54, "#d9ccff") + orb("🔭", "More", 48, "#fff")
        + "</div><div class=poster><span class=when>● TONIGHT 7 PM · 800 m</span><div class=pb><h2>Aarti and<br>bhajan evening</h2><p>🪔 Bhajan · 22 going, 3 you know · Free</p><div class=slide><b>🙌</b>Slide to join<span>›››</span></div></div></div>"
        + "<div class=peek style='top:690px;background:#b9ecd2'></div><div class=peek style='top:710px;left:46px;right:46px;background:#d9ccff'></div>"
        + "<div class=dock><i class=on>🏠</i><i>👥</i><i class=add>➕</i><i>💬</i><i>🔎</i></div>")
CREATE = ("<div class=hd><span>✕</span><span>New plan</span></div><div class=tk><span class=big>🪔</span><h2>Friday bhajan<br>at our home</h2><p>Fri 11 Dec · 7 pm · Kukatpally</p></div>"
          "<div class=say>I'm hosting <b class=hot>🪔 Bhajan</b><br>on <b>Friday, 7 pm</b><br>at <b>🏠 our home</b><br>for <b>family &amp; elders</b><br>and it's <b>free</b>.</div>"
          "<div class=mic><i>🎙️</i><span>Make it happen 🎉</span></div>")
today = lambda f: f"<img src='{f}'>"
cols = (("Home <i>· today</i>", "", today("_today-home.png")), ("Home · suggested", "new", HOME), ("Create <i>· today</i>", "", today("_today-create.png")), ("Create · suggested", "new", CREATE))
page = H / "v5.html"
page.write_text(CSS + "".join(f"<div><h4>{a}</h4><div class='ph {c}'>{b}</div></div>" for a, c, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1740,930", f"--screenshot={H / 'milavn-v5.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
