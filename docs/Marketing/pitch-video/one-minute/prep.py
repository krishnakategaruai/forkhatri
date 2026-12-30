"""Collects the pictures and fonts film.html needs into <workdir>/film.
usage: python prep.py <workdir> <folder of fresh app screens> <node_modules with @fontsource packages>"""
import glob, os, shutil, sys
from PIL import Image, ImageFilter
work, shots, nm = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(here + "/../../../..") + "/"; F = work + "/film/"
for d in "i f".split(): os.makedirs(F + d, exist_ok=True)
MG = R + "marketing/mangalya-video/screens/"
S = {k: f"{shots}/{k}.png" for k in "H V1 V4 V5 C1 C2 C4 C5b M1 M2 M4 M5".split()}
S = {k: p if os.path.exists(p) else f"{here}/screens/{k}.jpg" for k, p in S.items()}
S |= dict(g1=MG + "mangaly-family__home.png", g2=MG + "circle_full.png", g3=MG + "kv_fit.png", g4=MG + "wd_first_meeting.png", g5=MG + "wd_families_agreed.png", g6=MG + "wd_wedding_fixed.png")
bar = {}
for k, p in S.items():
    m = Image.open(p).convert("RGB")
    if k[0] == "V" and p.endswith("png"):  # hide the small development marker on the avatar
        d = m.load(); cx, cy, rr = 355 * 3, 71 * 3, 18 * 3; av, hd = d[cx, cy - 40], d[386 * 3, 60 * 3]
        for x in range(357 * 3, 382 * 3):
            for y in range(74 * 3, 96 * 3):
                if (x - 369.5 * 3) ** 2 + (y - 84.5 * 3) ** 2 < 33 ** 2: d[x, y] = av if (x - cx) ** 2 + (y - cy) ** 2 < rr ** 2 else hd
    bar[k] = "rgb(%d,%d,%d)" % m.getpixel((m.width - 12, 3)); m.resize((1170, 2532), Image.LANCZOS).save(F + f"i/{k}.jpg", quality=93, subsampling=0)
A = R + "platform/forkhatri-web/public/assets/"
for k in "forkhatri mangaly vyapar counsel milavn".split():
    m = Image.open(A + f"logo-{k}.png").convert("RGBA").resize((768, 768), Image.LANCZOS); m = m.filter(ImageFilter.UnsharpMask(3, 60, 2)); m.save(F + f"i/logo-{k}.png")
for k in "vyapar counsel milavn".split(): shutil.copy(A + f"logo-{k}.svg", F + "i/")
C = R + "modules/MOD02-milavn/milavn-web/public/assets/covers/"
for k in "bathukamma temple family boating cricket festival trek biryani running coffee cycling bookclub guitar yoga football chess".split():
    m = Image.open(C + f"kw-{k}.jpg").convert("RGB"); w, h = m.size; s = max(520 / w, 390 / h); m = m.resize((round(w * s), round(h * s)), Image.LANCZOS); x, y = (m.width - 520) // 2, (m.height - 390) // 2; m.crop((x, y, x + 520, y + 390)).save(F + f"i/p-{k}.jpg", quality=90)
for k in "i-plug i-tap i-hammer i-shop i-truck i-calc i-roller i-bricks".split():
    m = Image.open(R + f"modules/MOD01-vyapar/vyapar-web/public/art/{k}.webp").convert("RGBA"); b = m.getbbox(); m.crop(b).save(F + f"i/{k}.png")
d = Image.open(here + "/lamp.png").convert("RGBA").crop((180, 260, 1020, 690)); d.save(F + "i/diya.png")
for n, r in ((1, 5), (2, 13), (3, 28)):
    c = Image.new("RGBA", (d.width + 160, d.height + 160)); c.paste(d, (80, 80)); c = c.convert("RGBa").filter(ImageFilter.GaussianBlur(r)).convert("RGBA"); c.save(F + f"i/diya{n}.png")
want = {"te": "anek-telugu/files/*telugu-telugu-wght-normal*", "tel": "anek-telugu/files/*telugu-latin-wght-normal*", "sora": "sora/files/*latin-wght-normal*", "man": "instrument-serif/files/*latin-400-normal.woff2", "vy": "anek-latin/files/*latin-latin-standard-normal*", "co": "fraunces/files/*latin-full-normal*", "mi": "bricolage-grotesque/files/*latin-wght-normal*"}
for k, g in want.items():
    f = [x for x in glob.glob(nm + "/@fontsource*/" + g) if "-ext-" not in x][0]; shutil.copy(f, F + f"f/{k}.woff2")
import json
json.dump(bar, open(F + "bar.json", "w")); tl = json.load(open(work + "/tl.json"))
open(F + "data.js", "w").write("const BAR=" + json.dumps(bar) + ",TL=" + json.dumps(tl, ensure_ascii=False) + ";")
print(len(S), "screens", bar)
