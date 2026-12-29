"""Edits the voice lines of "4 things your car hates" into one track and writes the clock of the reel (cache/.../clock.json).
Words are the script's own; their times come from Whisper (words.json)."""
from __future__ import annotations
import difflib
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
import yaml
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio.dash_lights_cut import stretch  # noqa: E402

REEL = os.environ.get("PKC_REEL", "car_habits")                                                         # another reel with the same tools
D = os.path.join(ROOT, f"cache/vo_gemini/Orus/fl_{REEL}"); SR = 48000; TEMPO = 1.0
GAP = {"a1": .22, "a2": .34, "b1": .20, "b2": .34, "c1": .20, "c2": .34, "d1": .18, "d2": .26, "d3": .36, "e1": .22, "e2": .06}
norm = lambda w: re.sub(r"[^a-z']", "", w.lower())


def words(text, got, dur):
    """Script words with times: matched words keep theirs, the others share the room between their neighbours."""
    ws = text.split(); t = [None] * len(ws)
    for a, b, n in difflib.SequenceMatcher(None, [norm(w) for w in ws], [norm(g[0]) for g in got], False).get_matching_blocks():
        for k in range(n):
            t[a + k] = (got[b + k][1], got[b + k][2])
    miss = [ws[i] for i, x in enumerate(t) if x is None]; i = 0
    while i < len(ws):
        if t[i] is None:
            j = i
            while j < len(ws) and t[j] is None:
                j += 1
            a = t[i - 1][1] if i else 0.0; b = t[j][0] if j < len(ws) else dur - .1; s = (b - a) / (j - i)
            for k in range(i, j):
                t[k] = (a + s * (k - i), a + s * (k - i + 1))
            i = j
        i += 1
    return [(w, *x) for w, x in zip(ws, t)], miss


def main():
    with open(os.path.join(ROOT, f"config/{REEL}.yaml")) as f:
        v = yaml.safe_load(f)["voice"]; lines = v["lines"]; GAP.update(v.get("gap", {}))
    with open(os.path.join(D, "words.json")) as f:
        got = json.load(f)
    t, out, ph, shots = 0.0, [], [], {}
    for ln in lines:
        a, sr = sf.read(os.path.join(D, ln["id"] + ".wav"), dtype="float32"); x = resample_poly(a, SR // sr, 1); n = int(len(x) / TEMPO); x = stretch(x, TEMPO)[:n]; w, miss = words(ln["text"], got[ln["id"]]["words"], got[ln["id"]]["dur"])
        e = 384; x[:e] *= np.linspace(0, 1, e); x[-3 * e:] *= np.linspace(1, 0, 3 * e); shots.setdefault(ln["shot"], round(max(t - .08, 0) if t else 0.0, 3))
        ph.append({"id": ln["id"], "t": round(t, 3), "words": [(q, round(t + p / TEMPO, 3), round(t + r / TEMPO, 3)) for q, p, r in w]}); g = int(GAP[ln["id"]] * SR); out += [x, np.zeros(g)]; t += (len(x) + g) / SR
        if miss:
            print("no time for", ln["id"], miss)
    y = np.concatenate(out); y = y / np.abs(y).max() * .8; dur = round(float(np.ceil(t * 30) / 30), 4); sf.write(os.path.join(D, "voice.wav"), y.astype(np.float32), SR)
    with open(os.path.join(D, "clock.json"), "w") as f:
        json.dump({"duration": dur, "shots": shots, "phrases": ph}, f, indent=0)
    print("duration", dur, shots); print({p["id"]: p["t"] for p in ph})


if __name__ == "__main__":
    main()
