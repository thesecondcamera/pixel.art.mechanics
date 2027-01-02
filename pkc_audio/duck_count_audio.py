"""Voice, passing karts, ticks and a quack -> renders/duck_count_mix.wav.   .venv/bin/python -I pkc_audio/duck_count_audio.py DIR  (DIR holds info.json)"""
from __future__ import annotations
import json, os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

I = json.load(open(os.path.join(sys.argv[1], "info.json"))); SR, DUR = 48000, I["N"] / 30; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_duck_count"); v = np.zeros(int(DUR * SR), "f")
for k, a0, a1, t in (("a1", 0, 1.9, .05), ("b1", 0, .48, 9.08), ("b1", 1.0, 1.7, 9.85), ("c1", 0, 1.3, 11.1), ("e1", 0, .95, 12.62), ("e2", 0, 1.55, 15.3), ("e2", 2.38, 3.9, 17.0)):      # file, from, to, when
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = resample_poly(a[int(a0 * sr):int(a1 * sr)], SR, sr); i = int(t * SR); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, SR); m = Mix(DUR)


def fade(x, a=.05, b=.2):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


def passing(t, f, db, slow=1.0):
    """One kart going by: the note drops and the sound swells at the moment it passes."""
    d = 1.7 / slow; x = sfx.engine([(0, f * 1.16 * slow), (d * .42, f * 1.14 * slow), (d * .58, f * .9 * slow), (d, f * .86 * slow)], d, db=-12); q = np.arange(len(x)) / SR - d / 2; x = x * np.exp(-(q / (.30 / slow)) ** 2 / 2) ** .8; i = max(0, t - d / 2); m.put(i, fade(sfx.norm(x, db)[int(max(0, d / 2 - t) * SR):], .02, .1))


def quack(f=330, db=-7):
    d = .24; t = np.arange(int(d * SR)) / SR; p = 2 * np.pi * np.cumsum(f * (1.12 - .9 * t) * (1 + .03 * np.sin(2 * np.pi * 38 * t))) / SR; x = sum(np.sin(k * p) / k ** .5 for k in range(1, 14)); x = sfx.band(x, 700, 1500) * 1.6 + sfx.band(x, 2200, 3200) + .25 * x; return fade(sfx.norm(np.tanh(x / np.abs(x).max() * 2.4), db), .012, .09)


for i, t in enumerate(I["pas"]):
    if 0 < t < 9.2:
        passing(t, 150 + (i * 37) % 60, -15)
m.put(0, fade(sfx.norm(sfx.engine([(0, 118), (9, 132), (11, 120)], 11, db=-12), -27), .05, .3)); m.put(11, fade(sfx.norm(sfx.engine([(0, 62), (4.2, 60)], 4.2, db=-12), -25), .1, .2)); m.put(15.2, fade(sfx.norm(sfx.engine([(0, 95), (3.5, 104)], 3.6, db=-12), -22), .05, .2))
for i in range(14):                                                                              # a clock, twice as fast near the end
    m.put(i * .5 + 1.0, sfx.tap(-20 if i % 2 else -17))
for i in range(4):
    m.put(7.9 + i * .25, sfx.tap(-14))
m.put(7.88, sfx.pop(-10)); m.put(9.02, sfx.impact(.8, db=-9)); m.put(9.05, sfx.shimmer(1.0, -19)); m.put(10.8, sfx.whoosh(.4, False, -13)); m.put(11.4, sfx.riser(1.25, -17))
for t, f in ((12.95 + .45, 330), (13.75, 300), (16.75, 340), (18.45, 330)):
    m.put(t, quack(f, -8))
m.put(12.63, sfx.impact(.9, db=-6)); m.put(15.15, sfx.whoosh(.35, True, -13)); m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/duck_count_mix.wav"))
