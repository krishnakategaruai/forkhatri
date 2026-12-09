"""Draws today's screen beside the proposed one (design mock-up only; the app is not changed)."""
import subprocess
from pathlib import Path
H = Path(__file__).resolve().parent
S = "../app-tour/shots"
CSS = """<meta charset=utf-8><style>
*{margin:0;padding:0;box-sizing:border-box}body{width:900px;height:960px;background:#dedbd4;font-family:'Segoe UI',sans-serif;color:#161616;display:flex;gap:40px;padding:20px 40px}
.col h4{font-size:20px;margin-bottom:14px;text-align:center}.ph{width:390px;height:844px;border-radius:36px;overflow:hidden;position:relative;background:#faf8f4;box-shadow:0 12px 40px #0003}
.ph>img{width:100%}.pad{padding:26px 22px 0}.top{display:flex;justify-content:space-between;align-items:center;font-size:15px;color:#6b665e}
.av{width:36px;height:36px;border-radius:50%;background:#161616;color:#fff;display:grid;place-items:center;font-size:14px}
h1{font:400 36px/1.12 Georgia,serif;letter-spacing:-.5px;margin:22px 0 18px}
.ask{display:flex;align-items:center;justify-content:space-between;background:#fff;border-radius:40px;padding:8px 8px 8px 22px;box-shadow:0 6px 24px #0000000f;color:#8a857c;font-size:16px}
.mic{width:46px;height:46px;border-radius:50%;background:#2748c9;display:grid;place-items:center;font-size:20px}
.sec{display:flex;justify-content:space-between;margin:28px 0 12px;font-size:14px;color:#6b665e}.sec b{color:#161616;font-size:16px}
.hero{height:230px;border-radius:22px;background-size:cover;background-position:center}
.t{font-size:19px;font-weight:600;margin-top:12px}.m{font-size:14px;color:#6b665e;margin-top:3px}
.row{display:flex;gap:14px;align-items:center;margin-top:18px}.row i{width:68px;height:68px;border-radius:16px;background-size:cover;background-position:center;flex:none}
.row b{display:block;font-size:16px}.row span{font-size:14px;color:#6b665e}
nav{position:absolute;bottom:0;left:0;right:0;height:72px;background:#faf8f4;border-top:1px solid #ebe7df;display:flex;justify-content:space-around;align-items:center;font-size:13px;color:#8a857c}
nav b{color:#161616}
.cover{height:330px;background-size:cover;background-position:center}.ok{color:#14703f;font-weight:600}
.grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}.grid i{height:106px;border-radius:14px;background-size:cover;background-position:center}
.cta{position:absolute;bottom:22px;left:22px;right:22px;background:#2748c9;color:#fff;border-radius:40px;padding:17px;text-align:center;font-size:17px;font-weight:600}
</style>"""
bg = lambda n, pos="center": f"style=\"background-image:url('photos/{n}');background-position:{pos}\""
HOME = f"""<div class=pad><div class=top><span>Gachibowli</span><span class=av>S</span></div>
<h1>Good morning,<br>Suresh.</h1><div class=ask><span>What work do you want?</span><span class=mic>🎙</span></div>
<div class=sec><b>Best for you</b><span>Filter</span></div><div class=hero {bg('switch3.jpg')}></div>
<div class=t>New kitchen power points</div><div class=m>₹4,500 · 1 km away · posted today</div>
<div class=sec><b>Also near you</b><span>See all</span></div>
<div class=row><i {bg('switch3.jpg','left bottom')}></i><div><b>Wiring for a home kitchen</b><span>₹4,500 · Gachibowli</span></div></div></div>
<nav><b>Home</b><span>Post</span><span>Messages</span><span>You</span></nav>"""
PROFILE = f"""<div class=cover {bg('pickle0.jpg')}></div><div class=pad><h1 style="margin:0 0 6px">Lakshmi Home Foods</h1>
<div class=m>Pickles, snacks and function catering · Gachibowli</div>
<div class=m style="margin-top:12px"><span class=ok>✓ Phone verified</span> · Business not checked yet</div>
<div class=sec><b>Her work</b><span>See all</span></div>
<div class=grid><i {bg('pickle0.jpg','left')}></i><i {bg('pickle0.jpg','center bottom')}></i><i {bg('pickle0.jpg','right top')}></i></div></div>
<div class=cta>Ask for a price</div>"""
for name, shot, new in (("home", "v-m-home", HOME), ("profile", "v-listings-mine", PROFILE)):
    page = H / f"{name}.html"
    page.write_text(f"{CSS}<div class=col><h4>Today</h4><div class=ph><img src='{S}/{shot}.png'></div></div><div class=col><h4>Suggested</h4><div class=ph>{new}</div></div>", encoding="utf-8")
    subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars",
                    "--window-size=900,960", f"--screenshot={H / (name + '.png')}", page.as_uri()], check=True, capture_output=True, timeout=90)
