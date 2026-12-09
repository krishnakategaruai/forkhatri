"""Natural voice, made on this laptop: Chatterbox, guided by a synthetic Indian voice persona published by
Maya Research under Apache-2.0 (no real person's voice is copied). Writes vo/<id>.wav and vo/words.json."""
import json, re, sys
from pathlib import Path
import numpy as np, torch, torchaudio as ta
HERE = Path(__file__).parent; VO = HERE / "vo"; VO.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE)); from lines import LINES
REF = sys.argv[1]
from chatterbox.tts import ChatterboxTTS
m = ChatterboxTTS.from_pretrained(device="cuda")
ONLY = sys.argv[2:]
for i, (lid, text) in enumerate(LINES):
    if ONLY and lid not in ONLY: continue
    say = re.sub(r"\[([^\]]+)\]", r"\1", text).replace("|", "")
    torch.manual_seed(21 + i)
    w = m.generate(say, audio_prompt_path=REF, exaggeration=0.55, cfg_weight=0.35, temperature=0.7)
    a = w[0].numpy(); lim = 10 ** (-45 / 20); nz = np.where(np.abs(a) > lim)[0]
    a = a[max(0, nz[0] - 1200): nz[-1] + 2400]
    ta.save(str(VO / f"{lid}.wav"), torch.from_numpy(a)[None], m.sr); print(lid, round(len(a) / m.sr, 2), flush=True)
