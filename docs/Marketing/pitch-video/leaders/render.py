"""python render.py [sheet <png>]  -> the opening and Mangalya part (vertical) with voice and music."""
import base64, io, json, subprocess, sys, wave
from pathlib import Path
import numpy as np, imageio_ffmpeg, soundfile as sf
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = Path(__file__).parent; ROOT = HERE.parents[3]; FF = imageio_ffmpeg.get_ffmpeg_exe(); SR, FPS = 24000, 30
import os, re
LANG = os.environ.get("LANG_FILM", "en"); VOD = HERE / ("vo" if LANG == "en" else f"vo_{LANG}")
sys.path.insert(0, str(HERE)); from lines import LINES, LINES_TE; from texts import TEXT
SCRIPT = dict(LINES if LANG == "en" else LINES_TE)
OUT = HERE.parent / "output" / ("ForKhatri-for-Samaj-leaders-vertical.mp4" if LANG == "en" else f"ForKhatri-for-Samaj-leaders-vertical-{LANG}.mp4")
M = ROOT / "marketing/mangalya-video/screens"; H = ROOT / "docs/Marketing/pitch-video/build/assets"
V = ROOT / "marketing/app-tour/shots"; L = ROOT / "marketing/milavn-video"
PICS = {**{k: M / f"{k}.png" for k in ["hc6", "g_msgs", "mangaly-family__discover", "profile1", "fit", "wd_first_meeting", "wd_families_agreed", "g_wed"]}, **{k: V / f"{k}.png" for k in ["v-opp", "v-businesses", "v-opp-new", "v-m-people", "v-m-alert", "v-m-shortlist", "c-home", "c-discover", "c-provider", "c-book", "c-booking"]}, "notice": L / "notice.png", "chat": L / "chat.png", "mi-circles": H / "mi-circles.png", "circle": L / "circle.png", "sabha": L / "sabha.png", "a-team": H / "a-team.png", "words": M / "words.png", "understood": M / "understood.png", "kv_fit": M / "kv_fit.png", "wd_wedding_fixed": M / "wd_wedding_fixed.png", "hub": H / "hub-en.png"}
words = json.loads((VOD / "words.json").read_text("utf8"))
ORDER = ["open", "busy", "samaj", "mangalya", "vyapar", "counsel", "milavn", "leaders", "end"]
GAP = {"open": .4, "busy": .45, "samaj": .3, "mangalya": .5, "vyapar": 1.1, "counsel": .8, "milavn": 1.8, "leaders": 1.2, "end": .6}
TEMPO = 1.08 if LANG == "en" else 1.05  # English a little quicker, same pitch (Telugu is already sped up when made)
cues = {}
at, t = {}, 0.0
for k in ORDER:
    subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(VOD / f"{k}.wav"), "-af", f"atempo={TEMPO}", str(VOD / f"{k}.fast.wav")], check=True)
    if LANG == "en":  # where each "|" falls: the start time of the first word after it
        w = [x for x in words[k]["words"] if x[1] < words[k]["dur"] - .05]
        w = [x for x in w if x[2] - x[1] > .05 or x is w[0]]  # drop recogniser echoes
        one = re.sub(r"\[([^\]]+)\]", lambda m: m.group(1).replace(" ", ""), SCRIPT[k])  # a [spoken name] is one word
        idx = [len(re.findall(r"\S+", "".join(one.split("|")[:i + 1]))) for i in range(one.count("|"))]
        cues[k] = [w[i][1] / TEMPO for i in idx]
    else:
        cues[k] = words[k]["cues"]
    words[k]["dur"] = words[k]["dur"] / TEMPO
    t += GAP[k]; at[k] = t; t += words[k]["dur"]
D = round(t + 1.8, 2)
def sound():
    N = int(D * SR); voice = np.zeros(N, np.float32); bed = np.zeros(N, np.float32)
    def add(b, s, x):
        i = int(s * SR); x = x[: max(0, N - i)]; b[i:i + len(x)] += x
    for k, s in at.items():
        a, r = sf.read(str(VOD / f"{k}.fast.wav"), dtype="float32"); assert r == SR, r
        add(voice, s, a)
    T = lambda d: np.arange(int(d * SR)) / SR
    def pluck(f, d=2.0):
        x = T(d); return sum(np.sin(2*np.pi*f*h*x) * np.exp(-x*(1.4+h*1.2)) / h for h in range(1, 6)) * np.minimum(1, x/.004)
    def pad(f, d):
        x = T(d); return (np.sin(2*np.pi*f*x) + .4*np.sin(2*np.pi*f*1.004*x)) * np.minimum(1, x/.9) * np.minimum(1, (d-x)/.9)
    x = T(.35); low = np.sin(2*np.pi*(58*x + 2*(1-np.exp(-x/.05)))) * np.exp(-x/.12)
    sc = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25]; beat = 60 / 84
    b, k = 0.0, 0
    while b < at["busy"] - .2: add(bed, b, .07 * pluck(sc[[0,2,3,4,3,2,1,2][k % 8]])); b += beat; k += 1
    add(bed, 0, .03 * pad(130.81, at["busy"])); add(bed, at["busy"] - .1, .05 * pad(110.0, at["samaj"] - at["busy"] + .6))
    f0 = at["samaj"] + 1.9
    for f in (261.63, 329.63, 392.0, 523.25): add(bed, f0, .06 * pluck(f, 3))
    b, k = f0, 0; mel = [5, 4, 3, 2, 3, 4, 3, 1, 2, 3, 4, 5, 4, 3, 2, 0]
    while b < D - .6:
        if k % 4 in (0, 3): add(bed, b, .18 * low)
        add(bed, b, (.055 if k % 2 == 0 else .03) * pluck(sc[mel[k % 16]], 1.4)); b += beat / 2; k += 1
    add(bed, f0, .025 * pad(130.81, D - f0))
    for f in (130.81, 261.63, 329.63, 392.0, 523.25): add(bed, at["end"] + 1.9, .05 * pluck(f, 4))
    v = voice / (np.abs(voice).max() + 1e-9) * .9
    env = np.convolve(np.abs(v[::240]), np.ones(25)/25, "same"); duck = 1 - .45*np.clip(env/.08, 0, 1)
    mix = v + bed * np.interp(np.arange(N), np.arange(len(duck))*240, duck); mix[-int(.6*SR):] *= np.linspace(1, 0, int(.6*SR))
    with wave.open(str(HERE / "vo/mix.wav"), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.tanh(mix*.95)*32000).astype(np.int16).tobytes())
def main(sheet):
    src = {}
    for k, p in PICS.items():
        b = io.BytesIO(); Image.open(p).convert("RGB").save(b, "JPEG", quality=95, subsampling=0); src[k] = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1080, "height": 1920}); pg.on("pageerror", lambda e: print("PAGE ERROR", e))
        pg.goto((HERE / "film.html").as_uri()); print("fonts", pg.evaluate("([t,s])=>build(t,s)", [{"words": words, "at": at, "duration": D, "cues": cues, "text": TEXT[LANG], "lang": LANG}, src]), "duration", D)
        if sheet:
            ts = [float(x) for x in sys.argv[3].split(",")]; cols = 8; S = Image.new("RGB", (cols*244, (len(ts)+cols-1)//cols*430), "#888")
            for i, t in enumerate(ts):
                pg.evaluate("t=>seek(t)", t); S.paste(Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((240, 427)), (i%cols*244, i//cols*430))
            S.save(sys.argv[2]); br.close(); return
        sound()
        ff = subprocess.Popen([FF, "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-i", str(HERE / "vo/mix.wav"), "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", "48000", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", str(D), str(OUT)], stdin=subprocess.PIPE)
        for i in range(int(D * FPS)):
            pg.evaluate("t=>seek(t)", i / FPS); ff.stdin.write(pg.screenshot(type="jpeg", quality=94))
        ff.stdin.close(); ff.wait(); br.close(); print(OUT, ff.returncode)
main(len(sys.argv) > 1 and sys.argv[1] == "sheet")
