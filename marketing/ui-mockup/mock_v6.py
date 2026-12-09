"""Same layout as v5, in Milavn's own colours (app/milavn.css): neutral surfaces and one amber accent, light and dark (mock-up only)."""
import re
from pathlib import Path

src = Path(__file__).with_name("mock_v5.py").read_text(encoding="utf-8")
src = src.split("cols = (")[0]
ns = {"__file__": __file__}; exec(src, ns); globals().update({k: ns[k] for k in ("H", "CSS", "HOME", "CREATE", "subprocess")})

F = "../../modules/MOD02-milavn/milavn-web/app/fonts"
CSS = CSS.replace("'Bricolage Grotesque'", "'AppHead'").replace("Inter", "AppBody")  # the app's own fonts, not new ones
CSS = re.sub(r"<link [^>]*>", "", CSS) + f"<style>@font-face{{font-family:AppHead;src:url('{F}/sora.woff2');font-weight:100 900}}@font-face{{font-family:AppBody;src:url('{F}/geist.woff2');font-weight:100 900}}h2,.say,.say b{{letter-spacing:-.3px!important}}h2{{font-weight:700!important}}.say,.say b{{font-family:AppBody!important;font-size:25px!important}}.pb h2{{font-size:34px!important;line-height:1.1!important}}.tk h2{{font-size:28px!important;line-height:1.15!important}}</style>"
SKIN = """<style>
body{width:1740px;background:#cfcdc8}
.new{--bg:#fafaf8;--card:#ffffff;--sunk:#f3f2ef;--ink:#18181a;--soft:#62626a;--acc:#d97706;--line:#ecebe7;--inv:#fafaf8;background:var(--bg);color:var(--ink)}
.dk{--bg:#0c0c0d;--card:#141415;--sunk:#1d1d1f;--ink:#f1f1f0;--soft:#a3a3a8;--acc:#f5a524;--line:#2b2b2e;--inv:#0c0c0d}
.new .av{background:var(--card);box-shadow:0 0 0 2px var(--acc)}
.new .orb b{background:var(--sunk)!important;box-shadow:0 0 0 1px var(--line)}.new .orb:first-child b{box-shadow:0 0 0 3px var(--acc)}.new .orb u{background:var(--acc);color:#1a1206}
.new .peek{background:var(--sunk)!important;border:1px solid var(--line)}
.new .when{background:#fff;color:#18181a}
.new .dock{background:var(--card);border:1px solid var(--line);box-shadow:0 10px 30px #0003}.new .dock i.on{background:var(--sunk)}.new .dock i.add{background:var(--acc)}
.new .tk{background:var(--sunk);color:var(--ink);box-shadow:none;border:1px solid var(--line);transform:none}.new .tk:after{content:'';position:absolute;left:22px;top:24px;width:44px;height:6px;border-radius:6px;background:var(--acc)}.new .tk p{color:var(--soft)}
.new .tk .big{font-size:120px;top:-8px}
.new .say{color:var(--soft)}.new .say b{background:var(--card);color:var(--ink);box-shadow:0 0 0 1px var(--line)}.new .say b.hot{background:var(--card);color:var(--ink);box-shadow:0 0 0 2px var(--acc)}
.new .mic i{background:var(--card);box-shadow:0 0 0 1px var(--line)}.new .mic span{background:var(--ink);color:var(--inv)}
</style>"""
cols = (("Home · light", "new", HOME), ("Home · dark", "new dk", HOME), ("Create · light", "new", CREATE), ("Create · dark", "new dk", CREATE))
page = H / "v6.html"
page.write_text(CSS + SKIN + "".join(f"<div><h4>{a}</h4><div class='ph {c}'>{b}</div></div>" for a, c, b in cols), encoding="utf-8")
subprocess.run([r"C:/Program Files/Google/Chrome/Application/chrome.exe", "--headless=new", f"--user-data-dir={H / '.chrome'}", "--hide-scrollbars", "--virtual-time-budget=6000",
                "--window-size=1740,930", f"--screenshot={H / 'milavn-v6.png'}", page.as_uri()], check=True, capture_output=True, timeout=90)
