"""Voice, effects and mix of "Stop it in the box!" -> renders/pit_box_mix.wav. Each pass is an engine that rises, passes and falls."""
from __future__ import annotations
import os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

DUR = 324 / 30; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_pit_box"); AT = {"a1": .03, "a2": 1.5, "b1": 3.75, "c1": 5.78, "d1": 7.25, "e1": 9.42}; v = np.zeros(int(DUR * 48000), "f")
for k, t in AT.items():
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = a if sr == 48000 else resample_poly(a, 48000, sr); i = int(t * 48000); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, 48000)
m = Mix(DUR); PASS = [(0, 1.73, 120), (2.0, 1.83, 125), (142 / 30, .95, 165), (6.8, .4, 215), (9.0, .17, 270)]
for t, n, f in PASS:
    n2 = n + .35; x = np.array(sfx.norm(sfx.engine([(0, f * 1.12), (n * .45, f * 1.08), (n * .62, f * .86), (n2, f * .8)], n2, db=-12), -12), float); u = np.linspace(0, 1, len(x)); m.put(max(t - .05, 0), x * np.exp(-((u - .42) / .30) ** 2)); m.put(max(t - .05, 0), sfx.whoosh(max(n, .3), True, -9)); m.put(t + n * .5, sfx.pop(-12))
for t in (3.72, 5.75, 7.22):
    m.put(t, sfx.impact(.6, db=-13))
m.put(9.42, sfx.pop(-8)); m.put(DUR - .6, sfx.riser(.6, -14))
m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/pit_box_mix.wav"))
