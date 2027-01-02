"""Voice, effects and mix of "When do you shift?" -> renders/shift_late_mix.wav. Three runs, each faster, that end with the engine in pieces."""
from __future__ import annotations
import os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

SR, DUR = 48000, 270 / 30; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_shift_late"); AT = [("a1", 0, .70, .02), ("a1", 1.12, 1.75, .68), ("a2", 0, 1.4, 1.32), ("b1", 0, 1.04, 3.6), ("c1", 0, 1.2, 5.9), ("e1", .93, 1.84, 7.74)]; v = np.zeros(int(DUR * SR), "f")
for k, a0, a1, t in AT:                                                                                  # file, from, to, when: pauses cut by hand
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = resample_poly(a[int(a0 * sr):int(a1 * sr)], SR, sr); i = int(t * SR); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, SR)


def fade(x, a=.03, b=.06):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


m = Mix(DUR)
for a, st, f in ((0, 1, 120), (118, 2, 165), (187, 3, 215)):
    a /= 30; n = 101 / st / 30; hit = 70 / st / 30; m.put(a, fade(sfx.norm(sfx.engine([(0, f * .62), (hit * .5, f * 1.05), (hit, f * 1.75)], hit + .03, db=-12), -12), .02, .03)); m.put(a + hit - .02, sfx.impact(1.1, db=-4)); m.put(a + hit, fade(sfx.norm(sfx.noise(.5) * np.exp(-np.arange(int(.5 * SR)) / SR / .12), -9))); m.put(a + hit + .1, sfx.fall(.5, -13)); m.put(a + hit + .02, sfx.whoosh(.5, True, -10)); m.put(a + n - .06, sfx.thump(.4, -10))
    [m.put(a + (q - 10) / st / 30, sfx.pop(-13)) for q in (27, 51, 68)]
m.put(7.6, sfx.pop(-8)); m.put(DUR - .6, sfx.riser(.6, -15)); m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/shift_late_mix.wav"))
