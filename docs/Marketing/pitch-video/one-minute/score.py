"""The sound: cleans the voice, plays a new score made for this cut, and mixes them.
usage: python score.py <workdir>   needs voice_raw.wav, tl.json and film/events.json; writes mix.wav"""
import json, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve
W = sys.argv[1] + "/"; SR = 48000; TL = json.load(open(W + "tl.json")); EV = json.load(open(W + "film/events.json")); S = EV["T"]; EV = EV["EV"]; D = TL["D"]; N = int(D * SR)
L = {l["id"]: l for l in TL["lines"]}; rng = np.random.default_rng(8); T = lambda d: np.arange(int(d * SR)) / SR; db = lambda d: 10 ** (d / 20)
flt = lambda x, f, t, o=2: sosfiltfilt(butter(o, f, t, fs=SR, output="sos"), x, axis=0)
def bell_eq(x, f, g, q):
    A = 10 ** (g / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return sosfilt(np.array([[b[0] / a[0], b[1] / a[0], b[2] / a[0], 1, a[1] / a[0], a[2] / a[0]]]), x)
sm = lambda x, n: np.convolve(x, np.ones(n) / n, "same")
# ---- voice: warmer, clearer, one even level, soft s sounds
v, _ = sf.read(W + "voice_raw.wav"); v = v[:N]; gate = np.zeros(N)
for l in TL["lines"]: gate[int((l["a"] - .04) * SR):int((l["b"] + .06) * SR)] = 1
v = flt(v, 80, "high"); v = bell_eq(v, 170, 2.2, .8); v = bell_eq(v, 340, -2.4, 1); v = bell_eq(v, 3000, 2.4, .8)
for l in TL["lines"]:  # each phrase to the same loudness
    a, b = int(l["a"] * SR), int(l["b"] * SR); x = v[a:b]; r = np.sqrt((x[np.abs(x) > .02] ** 2).mean()); v[max(0, a - 960):b + 2400] *= .12 / r
v += .05 * flt(np.tanh(flt(v, 3500, "high") * 6) / 6, 6000, "high")
e = np.sqrt(sm(v ** 2, 1440)); ref = np.percentile(e[gate > .9], 70); g = np.minimum(1.4, (np.maximum(e, ref * .12) / ref) ** -.36); v *= sm(g, 1920)
hs = flt(v, 4800, "high"); eh = np.sqrt(sm(hs ** 2, 240)); cap = np.percentile(np.sqrt(sm(v ** 2, 1440))[gate > .9], 75) * .30; v -= hs * (1 - sm(np.minimum(1, cap / (eh + 1e-9)), 480))
v *= db(-3) / np.abs(v).max()
# ---- instruments
hz = lambda n: 130.8128 * 2 ** (n / 12); mus = np.zeros((N, 2)); wet = np.zeros((N, 2)); fx = np.zeros((N, 2))
def add(b, s, x, g=1, pan=0, send=.3):
    i = int(s * SR)
    if i < 0: x = x[-i:]; i = 0
    if i >= N: return
    x = x[:N - i] * g; p = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]); y = x[:, None] * p if x.ndim == 1 else x; b[i:i + len(y)] += y; wet[i:i + len(y)] += y * send
def pluck(f, d=2.4, br=.5, sd=0):  # veena and tanpura strings
    t = T(d); r = np.random.default_rng(int(f * 10) + sd); y = np.zeros(len(t))
    for h in range(1, 18):
        if f * h > 13000: break
        y += np.sin(2 * np.pi * f * h * np.sqrt(1 + .00011 * h * h) * t + r.uniform(0, 6.28)) * np.exp(-t * (1 + h * (1.35 - br) * .85)) * np.sin(np.pi * h * .17) / h ** 1.02
    return y * np.minimum(1, t / .002)
def santoor(f, d=1.8):  # struck strings, bright and short
    t = T(d); y = sum(np.sin(2 * np.pi * f * h * dt * t) * np.exp(-t * (2.2 + 1.5 * h)) / h ** 1.15 for h in range(1, 9) for dt in (1, 1.0017) if f * h < 14000)
    return (y + .25 * flt(rng.normal(0, 1, len(t)), (2500, 7000), "band") * np.exp(-t / .006)) * np.minimum(1, t / .001)
def flute(notes, vib=1):  # one breath through several notes: [(semitone, seconds)...]
    d = sum(x[1] for x in notes); t = T(d); f = np.concatenate([np.full(int(q * SR), hz(n)) for n, q in notes]); f = np.pad(f, (0, max(0, len(t) - len(f))), "edge")[:len(t)]; f = np.exp(sm(np.log(np.pad(f, 3000, "edge")), 3000)[3000:-3000])
    vb = np.clip((t - .3) / .5, 0, 1) * .006 * vib * np.sin(2 * np.pi * 5.2 * t); ph = 2 * np.pi * np.cumsum(f * (1 + vb)) / SR; env = np.minimum(1, t / .12) * np.minimum(1, np.maximum(0, d - t) / .28) * (1 + .08 * np.sin(2 * np.pi * 5.2 * t))
    return (np.sin(ph) + .26 * np.sin(2 * ph) + .11 * np.sin(3 * ph) + .03 * np.sin(4 * ph) + flt(rng.normal(0, 1, len(t)), (900, 5200), "band") * .07) * env
def strings(ns, d, a=1.0, br=1.5):
    t = T(d); y = np.zeros((len(t), 2))
    for n in ns:
        for j in range(5):
            f = hz(n) * (1 + (j - 2) * .0026 + .0012 * np.sin(2 * np.pi * (4.6 + .3 * j) * t + j)); ph = 2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 6); w = sum(np.sin(ph * h) / h ** br for h in range(1, 9)); p = (j - 2) / 2.4; y[:, 0] += w * (1 - p); y[:, 1] += w * (1 + p)
    return y * (np.minimum(1, t / a) * np.minimum(1, np.maximum(0, d - t) / a))[:, None]
def bass(n, d): t = T(d); return (np.sin(2 * np.pi * hz(n) * t) + .35 * np.sin(4 * np.pi * hz(n) * t)) * np.exp(-t * 1.0) * np.minimum(1, t / .015) * np.minimum(1, np.maximum(0, d - t) / .1)
def drum(k):
    if k == "dha": t = T(.6); return np.sin(2 * np.pi * (72 * t + 1.9 * (1 - np.exp(-t / .05)))) * np.exp(-t / .2) + .3 * np.sin(2 * np.pi * 330 * t) * np.exp(-t / .05)
    if k == "ge": t = T(.5); return np.sin(2 * np.pi * (84 * t + 9 * t * t)) * np.exp(-t / .16)
    if k == "na": t = T(.3); return (np.sin(2 * np.pi * 392 * t) + .5 * np.sin(2 * np.pi * 790 * t) + .25 * np.sin(2 * np.pi * 1180 * t)) * np.exp(-t / .055) * .5 + .2 * flt(rng.normal(0, 1, len(t)), 3000, "high") * np.exp(-t / .01)
    if k == "sh": t = T(.09); return flt(rng.normal(0, 1, len(t)), 6500, "high") * np.exp(-((t - .02) / .016) ** 2) * .5
def ting(f, d=3.4): t = T(d); return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for m, a, k in ((1, 1, 1), (2.01, .5, 1.7), (2.99, .28, 2.7), (4.2, .16, 4.3), (5.4, .08, 6))) * np.minimum(1, T(d) / .002)
def whoosh(d=1.0): t = T(d); n = rng.normal(0, 1, len(t)); w = t / d; return (flt(n, (220, 900), "band") * (1 - w) + flt(n, (1200, 5200), "band") * w * .6) * np.sin(np.pi * w) ** 2.2
def boom(d=2.2): t = T(d); return np.sin(2 * np.pi * (42 * t + 2.2 * (1 - np.exp(-t / .07)))) * np.exp(-t / .6) + .15 * flt(rng.normal(0, 1, len(t)), 400, "low") * np.exp(-t / .12)
def riser(d): t = T(d); n = rng.normal(0, 1, len(t)); w = t / d; return flt(n, (700, 7000), "band") * w ** 2.6 * np.minimum(1, (d - t) / .03)
# ---- the score. C major with a Telugu wedding lift: I, vi, IV, V
s = 0.0
while s < D - 2:  # tanpura under everything
    for j, n in enumerate((-5, 0, 0, -12)): add(mus, s + j * .6, pluck(hz(n), 3.4, .82, j), .017 * (.6 if S["far"] < s < S["fk"] else 1), [-.5, .2, .5, 0][j], .5)
    s += 2.4
add(fx, 0.02, boom(), .22, 0, .3); [add(mus, .05 + j * .06, ting(hz(n + 12)), .030, -.5 + .25 * j, .8) for j, n in enumerate((12, 16, 19, 24, 28))]; add(mus, 0, strings((0, 7, 12, 16), 3.0, .5), .0075)
add(mus, 1.5, strings((0, 7, 16), 3.6), .0050); add(mus, 1.7, flute([(19, .5), (21, .4), (24, 1.5)]), .026, -.2, .8); add(mus, 3.6, flute([(21, .4), (19, 1.0)]), .022, -.2, .8)
add(mus, S["ring"], strings((-3, 4, 12, 19), 3.0, .5), .0070)
for i in range(26): add(mus, S["ring"] + .05 + i * .068, santoor(hz([0, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28, 31][i % 13] + (12 if i >= 13 else 0) + 0)), .024 + .0006 * i, .7 * np.sin(i * .9), .7)
add(mus, S["far"] + .1, strings((-3, 0, 4), 3.2, .8), .0058); add(mus, S["far"] + .5, flute([(16, .7), (14, .5), (12, 1.2)], .6), .019, .2, .9)
for i in range(7): t = T(.05); add(fx, S["far"] + .2 + i * .36, np.sin(2 * np.pi * (2300 if i % 2 else 1850) * t) * np.exp(-t / .006), .04, .5, .4)
add(fx, S["fk"] - 1.0, riser(1.15), .05, 0, .5)
t0 = S["fk"] + .15; add(fx, t0, boom(), .30, 0, .3); [add(mus, t0 + j * .04, ting(hz(n + 12)), .034, -.6 + .3 * j, .8) for j, n in enumerate((12, 19, 24, 28, 31))]
bt = 60 / 92; bar = 4 * bt; CH = [(0, 4, 7), (-3, 0, 4), (-7, -3, 0), (-5, -1, 2)]; end = S["end"] + .35
MEL = [24, None, 28, 26, 24, None, 21, 19, 21, None, 24, 28, 26, None, 23, None]; i = 0; s = t0
while s < end - .1:
    b = int((s - t0) / bar + 1e-6); c = CH[b % 4]; st = i % 16; full = s > S["mangaly"]; rem = end - s
    if st == 0:
        add(mus, s, strings([c[0], c[1] + 12, c[2] + 12, c[0] + 24 if full else c[2]], min(bar + .7, rem + .5), .5), .0062 if full else .0052, 0, .4)
        for q, dd in ((0, 1.5), (1.5, .5), (2, 1.5)): add(mus, s + q * bt, bass(c[0] - 12 if c[0] > -6 else c[0], dd * bt), .085, 0, .05)
    arp = [c[0], c[1], c[2], c[0] + 12, c[2], c[1] + 12, c[0] + 12, c[2]][(i // 2) % 8] if i % 2 == 0 else None
    if arp is not None: add(mus, s, pluck(hz(arp + 12), 1.6, .5, i % 5), .036, .5 * np.sin(i * 1.3), .35)
    if full and st % 4 == 2: add(mus, s, santoor(hz(c[(i // 4) % 3] + 24)), .016, -.5, .5)
    m = MEL[(i // 2) % 16] if i % 2 == 0 else None
    if m is not None and b % 2 == 1: add(mus, s, santoor(hz(m + 0), 2.2), .030, .25, .6)
    if s > S["div"]:  # hand drums, eight beats
        k = {0: "dha", 4: "ge", 6: "na", 8: "na", 11: "ge", 12: "dha", 14: "na"}.get(st)
        if k: add(mus, s, drum(k), {"dha": .125, "ge": .085, "na": .030}[k], {"na": .3}.get(k, -.05), .14)
        if full and st % 2 == 0: add(mus, s, drum("sh"), .020 if st % 4 == 2 else .012, -.35, .12)
    i += 1; s = t0 + i * bt / 4
for a, ns in ((L["s6"]["b"] - .1, [(19, .22), (24, .5)]), (L["m6"]["b"] - .1, [(24, .2), (26, .2), (28, .7)]), (L["v6"]["b"] - .1, [(28, .2), (26, .2), (24, .7)]), (L["c3"]["b"] - .1, [(21, .2), (24, .2), (28, .7)]), (L["i6"]["b"] - .1, [(24, .2), (28, .2), (31, .8)])): add(mus, a, flute([(n, q) for n, q in ns]), .024, -.2, .8)
add(fx, end - .9, riser(.95), .04, 0, .5); add(fx, end, boom(2.6), .30, 0, .3)
add(mus, end, strings((-7, 5, 9, 12), 2.6, .3), .0072); add(mus, end + 2.1, strings((-5, 2, 7, 11, 14), 1.7, .4), .0068); add(mus, L["e3"]["b"] + .05, strings((-12, 0, 7, 12, 16, 24), 3.2, .35), .0085)
for j, n in enumerate((0, 7, 12, 16, 19, 24, 28, 31)): add(mus, L["e3"]["b"] + .08 + j * .06, santoor(hz(n + 0), 2.6), .046, -.6 + .17 * j, .8); add(mus, end + j * .05, santoor(hz(n + 5), 2.2), .026, .6 - .17 * j, .8)
add(mus, L["e3"]["b"] + .3, flute([(24, .25), (28, .25), (31, 1.5)]), .028, -.15, .9); add(fx, L["e3"]["b"] + .05, boom(2.2), .22, 0, .3)
for x in EV["whoosh"]: add(fx, x - .3, whoosh(.95), .075, 0, .4)
for j, x in enumerate(EV["pop"]): t = T(.32); add(fx, x, (np.sin(2 * np.pi * [784, 880, 988, 1047][j % 4] * t) + .4 * np.sin(4 * np.pi * [784, 880, 988, 1047][j % 4] * t)) * np.exp(-t / .06) * np.minimum(1, t / .003), .018, .3 * (-1) ** j, .5)
for x in EV["tap"]: t = T(.06); add(fx, x, np.sin(2 * np.pi * 620 * t) * np.exp(-t / .01), .09, 0, .2)
for j, x in enumerate(EV["bell"]): add(fx, x - .03, ting(hz([24, 28, 31, 36, 36][j % 5] + 12), 2.6), .040, [-.4, .4, -.4, .4, 0][j % 5], .7)
# ---- a hall for the music, room for the voice, and the mix
t = T(2.6); ir = rng.normal(0, 1, (len(t), 2)) * (np.exp(-t / .6) * np.minimum(1, t / .015))[:, None]; ir = flt(flt(ir, 5600, "low"), 240, "high"); ir /= np.sqrt((ir ** 2).sum(0)); rv = np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
music = flt(mus + fx + rv * .8, 34, "high"); env = np.sqrt(sm(v ** 2, 4800)); d = np.clip(env / np.percentile(env[gate > .9], 40), 0, 1); q = d[::64].copy(); a = np.exp(-1 / (.25 * SR / 64))
for i in range(1, len(q)): q[i] = max(q[i], a * q[i - 1])
d = np.interp(np.arange(N), np.arange(len(q)) * 64, sm(q, 75)); mid = bell_eq(music.sum(1), 2200, -4, .6) / 2; side = (music[:, 0] - music[:, 1]) / 2; music = np.stack([mid + side * 1.2, mid - side * 1.2], 1)
rms = lambda x, m: np.sqrt((x[m] ** 2).mean()); body = np.zeros(N, bool); body[int(S["mangaly"] * SR):int(S["end"] * SR)] = 1; music *= rms(v, gate > .9) / rms(music, body) * db(-5.5)
music *= (1 - .58 * d)[:, None]; t = T(.3); vi = rng.normal(0, 1, (len(t), 2)) * np.exp(-t / .06)[:, None]; vi = flt(vi, (300, 6000), "band"); vi /= np.sqrt((vi ** 2).sum(0)); vr = np.stack([fftconvolve(v, vi[:, c])[:N] for c in (0, 1)], 1) * .05
mix = v[:, None] + vr + music; f = np.ones(N); n = int(.9 * SR); f[-n:] = np.linspace(1, 0, n) ** 1.4; mix *= f[:, None]; mix = np.tanh(mix / np.abs(mix).max() * 1.15) / np.tanh(1.15) * .89
sf.write(W + "mix.wav", mix, SR, subtype="PCM_24"); m = gate > .9
print("voice over music while speaking: %.1f dB" % (20 * np.log10(rms(v, m) / rms(music.mean(1), m)))); print("music level by 5 s:", [round(20 * np.log10(np.sqrt((music[int(k * SR):int((k + 5) * SR)] ** 2).mean()) + 1e-9), 1) for k in range(0, 60, 5)])
