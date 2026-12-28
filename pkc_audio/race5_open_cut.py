"""The chosen takes of "Race 5: entries open", with the pauses shortened: <id>.wav -> f_<id>.wav."""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "config/race5_open.yaml")) as f:
    V = yaml.safe_load(f)["voice"]
D = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"]); KEEP = {"b2": .15}                 # its pauses are punches

for ln in V["lines"]:
    src = ln.get("src", ln["id"] + ".wav"); a, sr = sf.read(os.path.join(D, src)); a = a if a.ndim == 1 else a.mean(1)
    if "span" in ln:
        a = a[int(ln["span"][0] * sr):int(ln["span"][1] * sr)]
    n = sr // 100; e = np.array([np.sqrt((a[i:i + n] ** 2).mean()) for i in range(0, len(a) - n, n)]); on = np.flatnonzero(e > .012); keep = KEEP.get(ln["id"], .06); out = []; i0 = max(on[0] - 2, 0); prev = on[0]
    for k in on[1:]:
        if (k - prev) * .01 > keep + .05:
            out.append(a[i0 * n:int((prev + 3 + keep * 50) * n)]); i0 = int(k - keep * 50)
        prev = k
    out.append(a[i0 * n:(prev + 7) * n]); w = int(.005 * sr)
    for x in out:
        x[:w] *= np.linspace(0, 1, w); x[-w:] *= np.linspace(1, 0, w)
    y = np.concatenate(out); y = np.concatenate([y, np.zeros(int(.08 * sr))]); sf.write(os.path.join(D, f"f_{ln['id']}.wav"), y, sr); print(ln["id"], round(len(y) / sr - .08, 2), "s at tempo", ln.get("tempo", 1), "->", round((len(y) / sr - .08) / ln.get("tempo", 1), 2))
