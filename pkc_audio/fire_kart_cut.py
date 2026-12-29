"""Edits the takes of "Why does a kart spit fire?" into one voice track and writes the clock of the reel (words, phrases, duration).
The end runs straight into the start: "And that is why" + "this kart spits fire when you take your foot off the gas"."""
from __future__ import annotations
import json
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio.dash_lights_cut import stretch  # noqa: E402

D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_fire_kart"); SR = 48000; TEMPO = 1.06
# id, take, from, to (None: the end), pause after, words with their start in the take
P = [
 ("a1", "a1", 0, None, .22, "This .00 kart .08 spits .30 fire .78 when 1.12 you 1.50 take 1.62 your 1.78 foot 1.94 OFF 2.12 the 2.50 gas. 2.78"),
 ("a2", "a2", 0, .80, .30, "Freeze. .00"),
 ("a3", "a2", .92, None, .30, "Let's .96 open 1.18 the 1.52 engine. 1.64"),
 ("b1", "b1", 0, .60, .16, "Flat .00 out, .18"),
 ("b2", "b1", .70, 1.80, .16, "air .74 and .92 fuel .98 go 1.16 in, 1.42"),
 ("b3", "b1", 1.88, 3.00, .14, "the 1.94 spark 2.02 lights 2.22 them, 2.50"),
 ("b4", "b1", 3.02, None, .42, "and 3.06 the 3.18 bang 3.26 pushes 3.44 the 3.86 piston. 4.06"),
 ("b5", "b2", 0, .95, .30, "Now .00 you .22 lift. .42"),
 ("b6", "b2", 1.30, 2.64, .14, "Almost 1.36 no 1.60 air 1.84 gets 2.12 in, 2.32"),
 ("b7", "b2", 2.68, None, .36, "but 2.74 some 2.88 fuel 3.16 still 3.40 does. 3.78"),
 ("c1", "c1", 0, 1.02, .22, "The .00 spark .10 fires, .30"),
 ("c2", "c1", 1.12, 2.30, .16, "and 1.20 nothing. 1.54"),
 ("c3", "c1", 2.44, None, .34, "Not 2.52 enough 2.80 air 2.94 to 3.16 burn. 3.28"),
 ("c4", "c2", 0, 1.62, .10, "So .00 the .22 fuel .30 leaves .54 unburned, .98"),
 ("c5", "c2", 1.70, None, .26, "down 1.82 a 2.14 scorching 2.24 hot 2.92 pipe. 3.16"),
 ("d1", "d1", 0, 1.14, .34, "Then .00 it .10 meets .18 fresh .34 air. .52"),
 ("d2", "d1", 1.46, None, .50, "Boom. 1.58"),
 ("e1", "e1", 0, 1.16, .16, "That's .00 not .30 power. .60"),
 ("e2", "e1", 1.26, 2.62, .20, "That's 1.32 wasted 1.50 fuel, 1.90"),
 ("e3", "e1", 2.80, None, .34, "showing 2.92 off. 3.26"),
 ("e4", "e2", 0, None, .40, "Send .00 this .16 to .30 the .42 friend .48 who .66 does .78 exactly .90 the 1.30 same. 1.64"),
 ("f1", "f1", 0, None, .06, "And .00 that .16 is .32 why .46"),
]


def main():
    takes, t, out, phrases = {}, 0.0, [], []
    for pid, k, a, b, gap, ws in P:
        if k not in takes:
            x, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); takes[k] = resample_poly(x, SR // sr, 1)
        x = takes[k][int(a * SR):None if b is None else int(b * SR)]; h = SR // 100; lev = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)]); on = np.flatnonzero(lev > .012 * 1.2)
        i0, i1 = max(on[0] - 2, 0) * h, min(on[-1] + 6, len(lev)) * h; x = x[i0:i1]; n = len(x); x = stretch(x, TEMPO)[:int(n / TEMPO)]
        e = SR // 200; x[:e] *= np.linspace(0, 1, e); x[-4 * e:] *= np.linspace(1, 0, 4 * e); s0 = a + i0 / SR
        q = ws.split(); w = [[q[i], round(t + max(float(q[i + 1]) - s0, 0) / TEMPO, 3)] for i in range(0, len(q), 2)]; end = t + len(x) / SR
        phrases.append(dict(id=pid, t=round(t, 3), end=round(end, 3), words=[[p[0], p[1], round(w[i + 1][1] if i + 1 < len(w) else end, 3)] for i, p in enumerate(w)]))
        out += [x, np.zeros(int(gap * SR))]; t = end + int(gap * SR) / SR
    dur = np.ceil(t * 30) / 30; y = np.concatenate(out); sf.write(os.path.join(D, "voice.wav"), (y / np.abs(y).max() * .8).astype(np.float32), SR)
    with open(os.path.join(D, "clock.json"), "w") as f:
        json.dump(dict(duration=round(float(dur), 4), phrases=phrases), f, indent=0)
    print("duration", dur); print([(p["id"], p["t"], p["end"]) for p in phrases])


if __name__ == "__main__":
    main()
