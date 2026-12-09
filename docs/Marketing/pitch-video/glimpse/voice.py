import asyncio, json, re, subprocess, sys
from pathlib import Path
import wave
import numpy as np
import edge_tts, imageio_ffmpeg
from script import LINES
HERE = Path(__file__).parent; VO = HERE / "vo"; VO.mkdir(exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe(); VOICE, RATE = "en-IN-PrabhatNeural", "+12%"
LEAD = 1.25  # seconds of quiet opening (emblem and bell)
async def one(lid, phrases):
    text = " ".join(p[0] for p in phrases); words = []; mp3 = VO / f"{lid}.mp3"
    with open(mp3, "wb") as f:
        async for c in edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary").stream():
            if c["type"] == "audio": f.write(c["data"])
            elif c["type"] == "WordBoundary": words.append((c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7, c["text"]))
    subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", "44100", str(VO / f"{lid}.wav")], check=True)
    return tighten(VO / f"{lid}.wav", words)

def tighten(path, words, keep=0.17, sr=44100):
    """Shorten the silences between phrases (found by loudness, never inside a word) and move the word times to match."""
    with wave.open(str(path)) as w: a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    hop = 441; n = len(a) // hop
    loud = np.sqrt((a[:n * hop].astype(np.float32).reshape(n, hop) ** 2).mean(1)) > 180
    cut = np.zeros(n, bool); i = 0
    while i < n:
        if loud[i]: i += 1; continue
        j = i
        while j < n and not loud[j]: j += 1
        k = int(keep * 100)
        if j - i > k and i > 0 and j < n: cut[i + k // 2 : j - (k - k // 2)] = True
        i = j
    out = a[:n * hop].reshape(n, hop)[~cut].reshape(-1)
    with wave.open(str(path), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())
    gone = np.concatenate([[0], np.cumsum(cut)]) / 100
    f = lambda t: t - gone[min(int(t * 100), n)]
    return [(f(s), f(e), x) for s, e, x in words]

async def main():
    t, out = LEAD, []
    for lid, gap, phrases in LINES:
        
        for attempt in range(5):
            try: words = await one(lid, phrases); break
            except edge_tts.exceptions.EdgeTTSException:
                if attempt == 4: raise
                await asyncio.sleep(4)
        t += gap; first, last = words[0][0], words[-1][1]
        i, cuts = 0, []
        for say, show, pic in phrases:
            n = len(re.findall(r"[\w']+", say)); cuts.append({"t": t + words[i][0] - first, "show": show, "pic": pic, "say": say}); i += n
        assert i == len(words), (lid, i, words)
        out.append({"id": lid, "audio_at": t - first, "start": t, "cuts": cuts}); t += last - first
        print(f"{lid:9s}{cuts[0]['t']:6.2f} -> {t:6.2f}")
    (HERE / "timeline.json").write_text(json.dumps({"lines": out, "voice_end": t, "duration": round(t + 1.5, 2)}, indent=1), "utf8")
    print("total", round(t + 1.5, 2))
asyncio.run(main())
