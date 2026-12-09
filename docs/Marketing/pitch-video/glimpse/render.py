"""python render.py            -> the film;  python render.py sheet -> one still per cut, to check by eye."""
import base64, io, json, subprocess, sys, wave
from pathlib import Path
import numpy as np, imageio_ffmpeg
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = Path(__file__).parent; ROOT = HERE.parents[3]; FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = HERE.parent / "output" / "ForKhatri-glimpse-45s.mp4"; SR, FPS = 44100, 30
CREDIT = "Real app screens with sample people. Photos: Adityamadhav83, Wikimedia Commons, CC BY 4.0, and others."
if (HERE / "credit.txt").exists(): CREDIT = (HERE / "credit.txt").read_text("utf8").strip()
tl = json.loads((HERE / "timeline.json").read_text("utf8")); D = tl["duration"]; N = int(D * SR)

def sound():
    rng = np.random.default_rng(7); voice = np.zeros(N, np.float32); bed = np.zeros(N, np.float32)
    def add(buf, at, x):
        i = max(0, int(at * SR)); x = x[: max(0, N - i)]; buf[i : i + len(x)] += x
    for l in tl["lines"]:
        with wave.open(str(HERE / "vo" / f'{l["id"]}.wav')) as w: add(voice, l["audio_at"], np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768)
    T = lambda s: np.arange(int(s * SR)) / SR
    t = T(3); bell = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * t) for f, a, d in [(523.25, 1, 1.4), (1046.5, .5, .9), (1318.5, .3, .6), (2093, .15, .4)]); add(bed, .05, .16 * bell)
    t = T(.3); low = np.sin(2 * np.pi * (62 * t + 46 * .05 * (1 - np.exp(-t / .05)))) * np.exp(-t / .1)
    t = T(.2); high = np.sin(2 * np.pi * 330 * t) * np.exp(-t / .035) + .4 * np.sin(2 * np.pi * 520 * t) * np.exp(-t / .02)
    t = T(.06); tick = rng.standard_normal(len(t)) * np.exp(-t / .012); tick = np.diff(tick, prepend=0)
    start = {l["id"]: l["start"] for l in tl["lines"]}; beat = 60 / 116
    def pluck(f):
        t = T(1.1); return sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.6 + h * 1.5)) / h for h in range(1, 6))
    # quiet pulse while the question is asked
    b = start["who"]
    while b < start["brand"] - beat: add(bed, b, .16 * low); b += beat * 2
    # full rhythm from the name to the last line (Raag Bhupali notes, bright and simple)
    notes = [261.63, 329.63, 392.0, 440.0, 523.25, 440.0, 392.0, 329.63]; k = 0; b = start["brand"]
    while b < start["end"]:
        q = k % 8
        if q in (0, 3, 4): add(bed, b, .30 * low)
        if q in (2, 6, 7): add(bed, b, .09 * high)
        add(bed, b, (.05 if q % 2 else .028) * tick); add(bed, b, .055 * pluck(notes[(k * 3) % 8] * (1 if k % 16 < 8 else .75 if (k // 16) % 2 else 1)))
        b += beat / 2; k += 1
    for f in (130.81, 261.63, 392.0, 523.25):
        t = T(3.2); add(bed, start["end"], .06 * np.sin(2 * np.pi * f * t) * np.exp(-t / 1.4) * np.minimum(1, t / .01))
    add(bed, start["end"], .4 * low)
    t = T(.22); wh = np.convolve(rng.standard_normal(len(t)), np.ones(9) / 9, "same") * np.sin(np.pi * t / .22) ** 2
    for l in tl["lines"]:
        for c in l["cuts"]: add(bed, c["t"] - .13, .07 * wh)
    v = voice / (np.abs(voice).max() + 1e-9) * .9
    env = np.convolve(np.abs(v[::441]), np.ones(25) / 25, "same"); duck = 1 - .45 * np.clip(env / .08, 0, 1)
    mix = v + bed * np.interp(np.arange(N), np.arange(len(duck)) * 441, duck)
    mix[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR)); mix = np.tanh(mix * .95)
    with wave.open(str(HERE / "vo" / "mix.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32000).astype(np.int16).tobytes())

def main(sheet):
    for l in tl["lines"]:
        for c in l["cuts"]:
            if c["pic"]:
                im = Image.open(ROOT / c["pic"]).convert("RGB"); b = io.BytesIO(); im.save(b, "JPEG", quality=95, subsampling=0); c["src"] = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    emblem = (ROOT / "platform/forkhatri-web/public/assets/devotional/sahasrarjun-emblem.svg").read_text("utf8")
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.on("pageerror", lambda e: print("PAGE ERROR", e)); pg.goto((HERE / "film.html").as_uri()); pg.evaluate("c=>{window.CREDIT=c}", CREDIT)
        print("fonts:", pg.evaluate("([t,e])=>build(t,e)", [tl, emblem]))
        if sheet:
            ts = [.8]; cuts = [c["t"] for l in tl["lines"] for c in l["cuts"]] + [D]
            ts += [a + (z - a) * .7 for a, z in zip(cuts, cuts[1:])]; cols = 8; S = Image.new("RGB", (cols * 244, (len(ts) + cols - 1) // cols * 430), "#888")
            for i, t in enumerate(ts):
                pg.evaluate("t=>seek(t)", t); S.paste(Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((240, 427)), (i % cols * 244, i // cols * 430))
            S.save(sys.argv[2]); b.close(); return
        sound(); OUT.parent.mkdir(exist_ok=True)
        ff = subprocess.Popen([FF, "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-i", str(HERE / "vo" / "mix.wav"), "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", "48000", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", str(D), str(OUT)], stdin=subprocess.PIPE)
        for i in range(int(D * FPS)):
            pg.evaluate("t=>seek(t)", i / FPS); ff.stdin.write(pg.screenshot(type="jpeg", quality=94))
        ff.stdin.close(); ff.wait(); b.close(); print(OUT, OUT.stat().st_size // 1024, "KB", ff.returncode)
main(len(sys.argv) > 1 and sys.argv[1] == "sheet")
