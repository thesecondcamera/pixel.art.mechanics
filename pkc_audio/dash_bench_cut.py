"""Second edit of the takes of "5 dashboard lights": no recap, the request to send inside the last light (docs/29)."""
from __future__ import annotations
import json
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import dash_lights_cut as C  # noqa: E402

OUT = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_dash_bench"); SR = C.SR; TEMPO = 1.07
GAP = {"a1": .10, "a1b": .20, "a2": .30, "b1": .18, "b2": .16, "b3": .10, "b4": .18, "b5": .30, "c1": .18, "c2": .18, "c3": .12, "c4": .30, "d1": .18, "d2": .22, "d3": .20, "d4": .30, "e1": .18, "e2": .30, "g1": .40}


def main():
    os.makedirs(OUT, exist_ok=True); takes = {}
    for g in "ABC":
        a, sr = sf.read(os.path.join(C.D, f"take_{g}.wav"), dtype="float32"); takes[g] = resample_poly(a, SR // sr, 1)
    lines = {p[0]: p for p in C.P}; t, out, phrases, shots = 0.0, [], [], {}
    for pid, gap in GAP.items():
        _, g, _, ws = lines[pid]; k = ws.split(); w = [(k[i], float(k[i + 1]), float(k[i + 2])) for i in range(0, len(k), 3)]
        a, b = max(w[0][1] - .04, 0), w[-1][2] + .04; x = C.stretch(takes[g][int(a * SR):int(b * SR)], TEMPO)[:int((b - a) / TEMPO * SR)]; e = int(.008 * SR); x[:e] *= np.linspace(0, 1, e); x[-e * 3:] *= np.linspace(1, 0, e * 3)
        shots.setdefault({"g": "tire"}.get(pid[0], C.SHOT_OF[pid[0]]), round(max(t - .10, 0), 3)); phrases.append({"id": pid, "t": round(t, 3), "words": [(n, round(t + (p - a) / TEMPO, 3), round(t + (q - a) / TEMPO, 3)) for n, p, q in w]})
        out += [x, np.zeros(int(gap * SR))]; t += (len(x) + int(gap * SR)) / SR
    y = np.concatenate(out); sf.write(os.path.join(OUT, "voice.wav"), (y / np.max(np.abs(y)) * .8).astype(np.float32), SR); dur = np.ceil(t * 24) / 24
    with open(os.path.join(OUT, "clock.json"), "w") as f:
        json.dump({"duration": round(float(dur), 4), "shots": shots, "phrases": phrases}, f, indent=0)
    print(dur, shots); print({p["id"]: p["t"] for p in phrases})


if __name__ == "__main__":
    main()
