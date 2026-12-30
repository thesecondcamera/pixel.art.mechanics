"""Effects and mix of "Whose fault?" -> renders/whose_fault_mix.wav. The voice leads, no music."""
from __future__ import annotations
import os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

DUR, SLOW, HIT, BACK, HOLD, CTA = 11.0, 1.75, 2.86, 3.95, 4.75, 9.24


def fade(x, a=.02, b=.05):
    x = np.array(x, float); i, j = int(a * 48000), int(b * 48000); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


m = Mix(DUR); m.put(0, sfx.impact(.7, db=-11))
for f, db in ((150, -13), (164, -17)):
    m.put(0, fade(sfx.norm(sfx.engine([(0, f), (SLOW, f * 1.12), (2.35, f * .55), (HIT, f * .5)], HIT + .02, db=-12), db), .02, .04))
    m.put(CTA + .5, fade(sfx.norm(sfx.engine([(0, f * .5), (DUR - CTA - .5, f)], DUR - CTA - .5, db=-12), db - 8), .5, .03))
m.put(SLOW, sfx.whoosh(.6, True, -9)); m.put(1.9, fade(sfx.screech(.95, -17), .05, .05))
m.put(HIT, sfx.impact(1.0, db=-3)); m.put(HIT + .03, sfx.thump(.4, -5)); m.put(HIT + .1, fade(sfx.screech(.8, -15), .02, .3))
back = np.asarray(sfx.whoosh(HOLD - BACK, True, -7), float); m.put(BACK, back)
for i in range(7):
    m.put(BACK + .1 * i, sfx.pop(-20))
m.put(HOLD, sfx.pop(-9))
for a in (5.02, 6.2):
    m.put(a - .02, sfx.pop(-9)); m.put(a, sfx.whoosh(.75, True, -13))
m.put(7.29, sfx.pop(-7))
for i in range(2):                                                                                         # the judge's hammer
    m.put(CTA + .02 + .22 * i, sfx.thump(.25, -7)); m.put(CTA + .02 + .22 * i, sfx.pop(-13))
m.put(DUR - .6, sfx.riser(.6, -13))
m.write(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_whose_fault/voice.wav"), os.path.join(ROOT, "renders/whose_fault_mix.wav"))
