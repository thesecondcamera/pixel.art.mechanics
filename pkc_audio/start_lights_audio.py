"""Voice, effects and mix of "Beat the lights!" -> renders/start_lights_mix.wav. A beep for each lamp, engines that rev, then the launch."""
from __future__ import annotations
import os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

SR, DUR = 48000, 322 / 30; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_start_lights"); AT = {"a1": .03, "b1": 3.0, "c1": 6.25, "e1": 9.72}; v = np.zeros(int(DUR * SR), "f")
for k, t in AT.items():
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = resample_poly(a, SR, sr); i = int(t * SR); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, SR)


def fade(x, a=.03, b=.06):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


def beep(f=620, s=.11):
    u = np.arange(int(s * SR)) / SR; return fade(.16 * np.sign(np.sin(2 * np.pi * f * u)) * .5 + .12 * np.sin(2 * np.pi * f * u), .004, .03)


m = Mix(DUR)
for a, st, out in ((0, 8, 54), (96, 6, 160), (194, 5, 252)):
    a, st, out = a / 30, st / 30, out / 30; w = out - a; m.put(a, fade(sfx.norm(sfx.engine([(0, 62), (w * .5, 92), (w * .7, 84), (w, 118)], w, db=-12), -21)))
    [m.put(a + st * i, beep()) for i in range(5)]; m.put(out, fade(sfx.norm(sfx.engine([(0, 112), (.55, 205), (.62, 150), (1.2, 235)], 1.2, db=-12), -12), .01, .25)); m.put(out, fade(sfx.screech(.45, -17))); m.put(out + .15, sfx.whoosh(.8, True, -12))
m.put(9.6, sfx.pop(-8)); m.put(DUR - .6, sfx.riser(.6, -15)); m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/start_lights_mix.wav"))
