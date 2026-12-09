"""Word times for every line (faster-whisper), saved to vo/words.json."""
import json, subprocess, wave, numpy as np, imageio_ffmpeg
from pathlib import Path
from faster_whisper import WhisperModel
from lines import LINES
HERE = Path(__file__).parent; VO = HERE / "vo"; FF = imageio_ffmpeg.get_ffmpeg_exe()
m = WhisperModel("base.en", device="cpu", compute_type="int8"); out = json.loads((VO / "words.json").read_text("utf8")) if (VO / "words.json").exists() else {}
import sys; ONLY = sys.argv[1:]
for lid, text in LINES:
    if ONLY and lid not in ONLY: continue
    subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(VO / f"{lid}.wav"), "-ac", "1", "-ar", "16000", str(VO / "t16.wav")], check=True)
    a = np.frombuffer(wave.open(str(VO / "t16.wav")).readframes(10**8), np.int16).astype(np.float32) / 32768
    seg, _ = m.transcribe(a, word_timestamps=True, initial_prompt="ForKhatri, Mangalya, Vyapar, Milavn, Samaj.")
    w = [(x.word.strip(), round(x.start, 2), round(x.end, 2)) for s in seg for x in s.words]
    out[lid] = {"dur": round(len(a) / 16000, 2), "words": w}; print(lid, out[lid]["dur"], " ".join(f"{x[0]}@{x[1]}" for x in w))
(VO / "words.json").write_text(json.dumps(out, indent=1), "utf8")
