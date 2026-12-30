"""Cuts the one-minute script from the recorded Telugu lines in ../film-3d/voice.flac.
usage: python cut.py <workdir>   writes voice_raw.wav and tl.json (start, end and word times of every line)"""
import json, os, sys
import numpy as np, soundfile as sf
here = os.path.dirname(os.path.abspath(__file__)); src = here + "/../film-3d/"; out = sys.argv[1]
D = 60.0
# (line, silence after it in seconds)
CUT = [("o1", .32), ("o5", .50), ("b1", .55), ("s1", .30), ("s6", .55),
       ("d1", .28), ("d2", .34), ("d3", .34), ("d4", .34), ("d5", .62),
       ("m1", .28), ("m2", .24), ("m6", .60), ("v1", .28), ("v4", .12), ("v5", .12), ("v6", .60),
       ("c1", .28), ("c2", .14), ("c3", .60), ("i1", .28), ("i6", .62), ("e2", .14), ("e3", 0)]
START = 1.75
v, sr = sf.read(src + "voice.flac"); L = {l["id"]: l for l in json.load(open(src + "timeline.json"))["lines"]}
o = np.zeros(int(D * sr)); t = START; lines = []
for i, gap in CUT:
    l = L[i]; a, b = l["a"] - .02, l["b"] + .05
    y = v[int(a * sr):int(b * sr)].copy(); n = int(.012 * sr); y[:n] *= np.linspace(0, 1, n); y[-3 * n:] *= np.linspace(1, 0, 3 * n)
    k = int((t - .02) * sr); o[k:k + len(y)] += y; d = l["b"] - l["a"]
    lines.append(dict(id=i, a=round(t, 3), b=round(t + d, 3), text=l["text"], words=[round(t + w - l["a"], 3) for w in l["words"]])); t += d + gap
sf.write(out + "/voice_raw.wav", o, sr); json.dump(dict(D=D, lines=lines), open(out + "/tl.json", "w"), ensure_ascii=False, indent=0)
for l in lines: print(l["id"], l["a"], l["b"])
