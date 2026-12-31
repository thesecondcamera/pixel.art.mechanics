"""Voice, effects and mix of "How late do you brake?" -> renders/brake_late_mix.wav. Three runs, each faster, that end in the gravel."""
from __future__ import annotations
import os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

SR, DUR = 48000, 270 / 30; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_brake_late"); AT = {"a1": .03, "a2": 1.25, "b1": 3.62, "c1": 5.95, "e1": 7.72}; v = np.zeros(int(DUR * SR), "f")
for k, t in AT.items():
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = resample_poly(a, SR, sr); i = int(t * SR); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, SR)


def fade(x, a=.03, b=.06):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


m = Mix(DUR)
for a, st, f in ((0, 1, 120), (118, 2, 165), (187, 3, 215)):
    a /= 30; n = 101 / st / 30; hit = 61 / st / 30; m.put(a, fade(sfx.norm(sfx.engine([(0, f * .85), (hit, f * 1.15), (hit + .05, f * .9), (n, f * .5)], n + .2, db=-12), -14), .02, .15)); m.put(a + hit, fade(sfx.screech(max(n - hit, .3), -13))); m.put(a + hit, sfx.whoosh(.4, True, -10)); m.put(a + n - .04, sfx.impact(.7, db=-8))
    [m.put(a + (q - 10) / st / 30, sfx.pop(-13)) for q in (18, 38, 56)]
m.put(7.6, sfx.pop(-8)); m.put(DUR - .6, sfx.riser(.6, -15)); m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/brake_late_mix.wav"))
