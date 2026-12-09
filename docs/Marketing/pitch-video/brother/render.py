"""python render.py            -> the film;  python render.py sheet -> one still per cut, to check by eye."""
import base64, io, json, subprocess, sys, wave
from pathlib import Path
import numpy as np, imageio_ffmpeg
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = Path(__file__).parent; ROOT = HERE.parents[3]; FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = HERE.parent / "output" / "ForKhatri-brother-45s.mp4"; SR, FPS = 44100, 30
CREDIT = "Real app screens with sample people. Temple photo: Adityamadhav83, Wikimedia Commons, CC BY 4.0"
tl = json.loads((HERE / "timeline.json").read_text("utf8")); D = tl["duration"]; N = int(D * SR)

def sound():
    voice = np.zeros(N, np.float32); bed = np.zeros(N, np.float32)
    def add(buf, at, x):
        i = max(0, int(at * SR)); x = x[: max(0, N - i)]; buf[i : i + len(x)] += x
    for l in tl["lines"]:
        with wave.open(str(HERE / "vo" / f'{l["id"]}.wav')) as w: add(voice, l["audio_at"], np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768)
    T = lambda s: np.arange(int(s * SR)) / SR
    start = {l["id"]: l["start"] for l in tl["lines"]}
    def pluck(f, d=2.2):
        t = T(d); return sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.5 + h * 1.1)) / h for h in range(1, 6)) * np.minimum(1, t / .004)
    def pad(f, d):
        t = T(d); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.003 * t) + .25 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / .8) * np.minimum(1, (d - t) / .8)
    t = T(.35); low = np.sin(2 * np.pi * (60 * t + 2 * (1 - np.exp(-t / .05)))) * np.exp(-t / .12)
    t = T(.15); tap = np.sin(2 * np.pi * 300 * t) * np.exp(-t / .03)
    S3, gone, why, end = 130.81, start["gone"], start["why"], start["end"]
    beat = 60 / 88; scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25]
    # warm and gentle while the brother is there
    b, k = 0.0, 0; warm = [0, 2, 3, 4, 3, 2, 1, 2]
    while b < gone - .5: add(bed, b, .075 * pluck(scale[warm[k % 8]])); b += beat; k += 1
    for f in (S3, S3 * 1.5): add(bed, 0, .03 * pad(f, gone - .2))
    # he is gone: one low held note, nothing else
    add(bed, gone - .1, .05 * pad(110.0, why - gone + .4)); add(bed, gone, .05 * pluck(220.0, 3))
    # ForKhatri arrives: melody and rhythm return
    for f in (261.63, 329.63, 392.0, 523.25): add(bed, why + .7, .06 * pluck(f, 3))
    b, k = why + .7, 0; mel = [5, 4, 3, 2, 3, 4, 3, 1, 2, 3, 4, 5, 4, 3, 2, 0]
    while b < end:
        if k % 4 in (0, 3): add(bed, b, .2 * low)
        if k % 4 == 2: add(bed, b, .07 * tap)
        add(bed, b, (.06 if k % 2 == 0 else .035) * pluck(scale[mel[k % 16]], 1.4)); b += beat / 2; k += 1
    add(bed, why + .7, .025 * pad(S3, D - why - .7)); add(bed, why + .7, .02 * pad(S3 * 1.5, D - why - .7))
    for f in (S3, 261.63, 329.63, 392.0, 523.25): add(bed, end, .06 * pluck(f, 4))
    v = voice / (np.abs(voice).max() + 1e-9) * .9
    env = np.convolve(np.abs(v[::441]), np.ones(25) / 25, "same"); duck = 1 - .45 * np.clip(env / .08, 0, 1)
    mix = v + bed * np.interp(np.arange(N), np.arange(len(duck)) * 441, duck)
    mix[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR)); mix = np.tanh(mix * .95)
    with wave.open(str(HERE / "vo" / "mix.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32000).astype(np.int16).tobytes())

def main(sheet):
    for l in tl["lines"]:
        for c in l["cuts"]:
            if c["pic"] and "/" in c["pic"]:
                im = Image.open(ROOT / c["pic"]).convert("RGB"); b = io.BytesIO(); im.save(b, "JPEG", quality=95, subsampling=0); c["src"] = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.on("pageerror", lambda e: print("PAGE ERROR", e)); pg.goto((HERE / "film.html").as_uri()); pg.evaluate("c=>{window.CREDIT=c}", CREDIT)
        print("fonts:", pg.evaluate("t=>build(t)", tl))
        if sheet:
            ts = []; cuts = [c["t"] for l in tl["lines"] for c in l["cuts"]] + [D]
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
