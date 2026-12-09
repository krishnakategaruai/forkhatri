"""The v6 layout made light: no boxes or bubbles, hairlines and space, regular weights; app colours and fonts (mock-up only)."""
import subprocess
from pathlib import Path

H = Path(__file__).resolve().parent
F = "../../modules/MOD02-milavn/milavn-web/app/fonts"
P = "../milavn-video/photos"
CSS = f"""<meta charset=utf-8><style>
@font-face{{font-family:Head;src:url('{F}/sora.woff2');font-weight:100 800}}@font-face{{font-family:Body;src:url('{F}/geist.woff2');font-weight:100 900}}
*{{margin:0;padding:0;box-sizing:border-box}}body{{width:1740px;height:930px;background:#cfcdc8;font-family:Body,'Segoe UI Emoji';display:flex;gap:42px;padding:18px 30px}}
h4{{font:500 18px Head;text-align:center;margin-bottom:14px;color:#18181a}}
.ph{{--bg:#fafaf8;--ink:#18181a;--soft:#62626a;--acc:#a15800;--line:#e4e2dc;width:390px;height:844px;border-radius:50px;overflow:hidden;position:relative;background:var(--bg);color:var(--ink);box-shadow:0 20px 50px #0003}}
.dk{{--bg:#0c0c0d;--ink:#f1f1f0;--soft:#a3a3a8;--acc:#f5a524;--line:#262628}}
.top{{display:flex;justify-content:space-between;align-items:center;padding:30px 26px 0;font-size:14px;color:var(--soft)}}.top b{{font-weight:500;color:var(--ink)}}
.tabs{{display:flex;gap:22px;padding:26px 26px 12px;font-size:15px;color:var(--soft);border-bottom:1px solid var(--line);white-space:nowrap}}.tabs b{{font-weight:500;color:var(--ink);position:relative}}.tabs b:after{{content:'';position:absolute;left:0;right:0;bottom:-13px;height:1.5px;background:var(--acc)}}
.hero{{margin:22px 26px 0;height:310px;border-radius:14px;background:url('{P}/aarti.jpg') center 30%/cover}}
.meta{{padding:16px 26px 0}}.over{{font-size:13px;color:var(--acc)}}h2{{font:500 24px/1.25 Head;letter-spacing:-.4px;margin:6px 0}}.meta p{{font-size:14px;color:var(--soft)}}
.act{{display:flex;justify-content:space-between;align-items:center;margin-top:14px;padding-bottom:18px;border-bottom:1px solid var(--line)}}.act span{{font-size:14px;color:var(--soft)}}.join{{border:1px solid var(--acc);color:var(--acc);border-radius:30px;padding:9px 30px;font-size:15px;font-weight:500}}
.row{{display:flex;gap:16px;padding:16px 26px 0;align-items:baseline}}.row i{{font-style:normal;font-size:13px;color:var(--soft);width:62px;flex:none;white-space:nowrap}}.row b{{display:block;font-weight:500;font-size:16px}}.row span{{font-size:13px;color:var(--soft)}}
.nav{{position:absolute;left:0;right:0;bottom:0;height:76px;border-top:1px solid var(--line);background:var(--bg);display:flex;justify-content:space-around;align-items:center;font-size:11px;color:var(--soft);text-align:center;padding-bottom:6px}}.nav i{{display:block;font-style:normal;font-size:19px;margin-bottom:3px}}.nav .on{{color:var(--ink);font-weight:500}}
.lead{{padding:52px 30px 0;font:300 15px Body;color:var(--soft)}}
.say{{padding:14px 30px 0;font:300 29px/2 Head;letter-spacing:-.6px;color:var(--soft)}}.say b{{font-weight:500;color:var(--ink);border-bottom:1.5px solid var(--line);padding-bottom:3px;white-space:nowrap}}.say b.hot{{border-color:var(--acc)}}
.opt{{margin:34px 30px 0;border-top:1px solid var(--line)}}.opt div{{display:flex;justify-content:space-between;padding:15px 0;border-bottom:1px solid var(--line);font-size:15px}}.opt span{{color:var(--soft)}}
.go{{position:absolute;left:30px;right:30px;bottom:34px;height:52px;border-radius:30px;background:var(--ink);color:var(--bg);display:grid;place-items:center;font-size:16px;font-weight:500}}
</style>"""
row = lambda time, title, sub: f"<div class=row><i>{time}</i><div><b>{title}</b><span>{sub}</span></div></div>"
HOME = ("<div class=top><b>Kukatpally ▾</b><span>🔍&nbsp;&nbsp;&nbsp;&nbsp;🔔</span></div><div class=tabs><b>For you</b><span>🪔 Bhajan</span><span>🏸 Badminton</span><span>🛕 Yatra</span><span>🤝 Seva</span></div>"
        "<div class=hero></div><div class=meta><div class=over>Tonight, 7 pm · 800 m</div><h2>Aarti and bhajan evening</h2><p>🪔 Bhajan · Free</p><div class=act><span>22 going · 3 you know</span><div class=join>Join</div></div></div>"
        + row("Sat 6 am", "Srisailam teerth yatra", "You're going · Jubilee Hills") + row("Sun 7 am", "Sunday box cricket", "Madhapur · 7 places left")
        + "<div class=nav><div class=on><i>🏠</i>Home</div><div><i>👥</i>Circles</div><div><i>➕</i>Create</div><div><i>💬</i>Chats</div><div><i>🙂</i>You</div></div>")
CREATE = ("<div class=top><span>✕</span><span>New plan</span></div><div class=lead>Tap any word to change it</div>"
          "<div class=say>I'm hosting <b class=hot>🪔 Bhajan</b><br>on <b>Friday, 7 pm</b><br>at <b>our home</b><br>for <b>family and elders</b><br>and it's <b>free</b>.</div>"
          "<div class=opt><div>Name<span>Friday bhajan at our home ›</span></div><div>Add a photo<span>›</span></div><div>More options<span>›</span></div></div><div class=go>Make it happen</div>")
cols = (("Home · light", "", HOME), ("Home · dark", "dk", HOME), ("Create · light", "", CREATE), ("Create · dark", "dk", CREATE))
page = H / "v7.html"
page.write_text(CSS + "".join(f"<div><h4>{a}</h4><div class='ph {c}'>{b}</div></div>" for a, c, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1740,930", f"--screenshot={H / 'milavn-v7.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
