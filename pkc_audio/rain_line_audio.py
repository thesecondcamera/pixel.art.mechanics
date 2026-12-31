"""Effects and mix of "Which line in rain?" -> renders/rain_line_mix.wav. The voice leads, no music."""
from __future__ import annotations
import os, sys
import numpy as np
from scipy.signal import butter, sosfilt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

SR, DUR, RISE, TOP, CTA = 48000, 326 / 30, 2.3, 3.0, 9.15; GROW = {"A": (3.05, 4.5), "B": (4.9, 6.6), "C": (7.2, 8.6)}; rng = np.random.RandomState(2)


def fade(x, a=.02, b=.05):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


def noise(sec, lo, hi):
    return sosfilt(butter(2, (lo, hi), "band", fs=SR, output="sos"), rng.randn(int(sec * SR)))


m = Mix(DUR); m.put(0, fade(sfx.norm(noise(DUR, 900, 9000), -27), .01, .01)); d = np.zeros(int(DUR * SR))          # rain: hiss and single drops
for _ in range(420):
    i = rng.randint(0, len(d) - 900); d[i:i + 800] += rng.uniform(.2, 1) * np.sin(2 * np.pi * rng.uniform(1400, 4200) * np.arange(800) / SR) * np.exp(-np.arange(800) / 110)
m.put(0, sfx.norm(d, -20)); m.put(0, fade(sfx.norm(noise(1.8, 35, 170) * np.exp(-np.arange(int(1.8 * SR)) / SR * 2.2), -8), .01, .2))      # thunder on the first word
m.put(0, fade(sfx.norm(sfx.engine([(0, 150), (RISE - .15, 171), (RISE + .12, 164), (TOP, 60)], TOP + .05, db=-12), -14), .02, .3)); m.put(0, fade(sfx.norm(noise(TOP, 1800, 6000), -23), .05, .6))                                    # spray
m.put(TOP - .25, fade(sfx.norm(sfx.engine([(0, 56), (4, 50), (DUR - TOP - .35, 54), (DUR - TOP + .2, 150)], DUR - TOP + .25, db=-12), -25), .2, .03))
m.put(RISE - .05, sfx.whoosh(.75, True, -8)); m.put(TOP - .08, sfx.impact(1.0, db=-10))
for a, b in GROW.values():
    m.put(a - .02, sfx.pop(-9)); m.put(a, sfx.whoosh(b - a, True, -13))
m.put(CTA, sfx.pop(-8)); m.put(CTA + .05, fade(sfx.norm(noise(1.6, 35, 150) * np.exp(-np.arange(int(1.6 * SR)) / SR * 2), -13), .05, .2)); m.put(DUR - .6, sfx.riser(.6, -13))
m.write(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_rain_line/voice.wav"), os.path.join(ROOT, "renders/rain_line_mix.wav"))
