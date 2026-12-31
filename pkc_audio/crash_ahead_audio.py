"""Effects and mix of "Where do you go?" -> renders/crash_ahead_mix.wav. The voice leads, no music."""
from __future__ import annotations
import os, sys
import numpy as np
from scipy.signal import butter, sosfilt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

SR, DUR, RISE, TOP, CTA = 48000, 258 / 30, 1.3, 1.9, 6.57; GROW = {"A": (1.9, 2.9), "B": (3.16, 4.1), "C": (4.35, 6.2)}; rng = np.random.RandomState(2)


def fade(x, a=.02, b=.05):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


def noise(sec, lo, hi):
    return sosfilt(butter(2, (lo, hi), "band", fs=SR, output="sos"), rng.randn(int(sec * SR)))


m = Mix(DUR); m.put(0, sfx.impact(.8, db=-9)); m.put(0, fade(sfx.screech(1.3, -14))); m.put(0, fade(sfx.norm(sfx.engine([(0, 163), (RISE, 184), (TOP, 66)], TOP + .05, db=-12), -13), .02, .3))      # the rival, louder than you
m.put(0, fade(sfx.norm(sfx.engine([(0, 150), (RISE - .15, 171), (RISE + .12, 164), (TOP, 60)], TOP + .05, db=-12), -14), .02, .3))
m.put(TOP - .25, fade(sfx.norm(sfx.engine([(0, 56), (4, 50), (DUR - TOP - .35, 54), (DUR - TOP + .2, 150)], DUR - TOP + .25, db=-12), -25), .2, .03))
m.put(RISE - .05, sfx.whoosh(.75, True, -8)); m.put(TOP - .08, sfx.impact(1.0, db=-10))
for a, b in GROW.values():
    m.put(a - .02, sfx.pop(-9)); m.put(a, sfx.whoosh(b - a, True, -13))
m.put(CTA, sfx.pop(-8)); [m.put(CTA + .75 * i + d, sfx.thump(.3, -9 - 20 * d)) for i in range(2) for d in (0, .19)]; m.put(DUR - .6, sfx.riser(.6, -13))
m.write(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_crash_ahead/voice.wav"), os.path.join(ROOT, "renders/crash_ahead_mix.wav"))
