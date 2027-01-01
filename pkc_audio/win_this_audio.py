"""Voice, effects and mix of "How do you win this?" -> renders/win_this_mix.wav. Two engines side by side, a whoosh for each move."""
from __future__ import annotations
import os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

SR, DUR = 48000, 290 / 30; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_win_this"); AT = {"a1": .0, "a2": 2.28, "b1": 3.52, "c1": 4.77, "d1": 6.27, "e1": 8.62}; v = np.zeros(int(DUR * SR), "f")
for k, t in AT.items():
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = resample_poly(a, SR, sr); i = int(t * SR); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, SR)


def fade(x, a=.03, b=.06):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


m = Mix(DUR); m.put(0, fade(sfx.norm(sfx.engine([(0, 168), (3.4, 184), (6.2, 190), (DUR, 206)], DUR, db=-12), -15), .03, .05)); m.put(0, fade(sfx.norm(sfx.engine([(0, 150), (3.4, 166), (6.2, 176), (DUR, 200)], DUR, db=-12), -16), .03, .05)); m.put(0, sfx.impact(.7, db=-11))
for a in (3.5, 4.75, 6.25):                                                                              # the rival moves across to cover
    m.put(a - .02, sfx.pop(-9)); m.put(a + .12, sfx.whoosh(.5, True, -11)); m.put(a + .15, fade(sfx.screech(.3, -19)))
m.put(8.6, sfx.pop(-8)); m.put(DUR - .9, sfx.riser(.9, -13)); m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/win_this_mix.wav"))
