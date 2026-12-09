"""Telugu narration: Microsoft's te-IN-MohanNeural voice (edge-tts). Writes vo_te/<id>.wav (24 kHz) and vo_te/words.json,
with each '|' cue placed in proportion to the letters spoken before it."""
import asyncio, json, re, subprocess
from pathlib import Path
import edge_tts, imageio_ffmpeg, numpy as np, soundfile as sf
from lines import LINES_TE
HERE = Path(__file__).parent; VO = HERE / "vo_te"; VO.mkdir(exist_ok=True); FF = imageio_ffmpeg.get_ffmpeg_exe()
async def main():
    out = {}
    for lid, text in LINES_TE:
        say = re.sub(r"\[([^\]]+)\]", r"\1", text).replace("|", "")
        for k in range(5):
            try: await edge_tts.Communicate(say, "te-IN-MohanNeural", rate="+12%").save(str(VO / f"{lid}.mp3")); break
            except Exception:
                if k == 4: raise
                await asyncio.sleep(4)
        subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(VO / f"{lid}.mp3"), "-ac", "1", "-ar", "24000", str(VO / f"{lid}.wav")], check=True)
        a, sr = sf.read(str(VO / f"{lid}.wav"), dtype="float32"); nz = np.where(np.abs(a) > 10 ** (-45 / 20))[0]
        a = a[max(0, nz[0] - 1200): nz[-1] + 2400]; sf.write(str(VO / f"{lid}.wav"), a, sr); dur = len(a) / sr
        parts = text.split("|"); letters = lambda s: len(re.sub(r"[\s\[\],.:]", "", s)); total = letters(text)
        cues, acc = [], 0
        for p in parts[:-1]: acc += letters(p); cues.append(round(.1 + (dur - .3) * acc / total, 2))
        out[lid] = {"dur": round(dur, 2), "cues": cues}; print(lid, out[lid])
    (VO / "words.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), "utf8")
asyncio.run(main())
