"""Effects and mix of "How do you pass?" -> renders/pass_choice_mix.wav. The voice leads, no music."""
from __future__ import annotations
import os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

DUR, RISE, TOP, CTA = 10.5, 2.25, 2.95, 8.05; GROW = {"A": (2.95, 4.15), "B": (4.45, 5.75), "C": (6.2, 7.7)}


def fade(x, a=.02, b=.05):
    x = np.array(x, float); i, j = int(a * 48000), int(b * 48000); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


m = Mix(DUR); m.put(0, sfx.impact(.8, db=-9))
for f, db in ((148, -13), (161, -17)):                                                                     # two karts flat out, then slow motion
    m.put(0, fade(sfx.norm(sfx.engine([(0, f), (RISE - .15, f * 1.14), (RISE + .12, f * 1.1), (TOP, f * .36)], TOP + .05, db=-12), db), .02, .3))
    m.put(TOP - .25, fade(sfx.norm(sfx.engine([(0, f * .36), (4, f * .33), (DUR - TOP - .35, f * .35), (DUR - TOP + .2, f)], DUR - TOP + .25, db=-12), db - 11), .2, .03))
m.put(RISE - .05, sfx.whoosh(.75, True, -8)); m.put(TOP - .08, sfx.impact(1.0, db=-10))
for k, (a, b) in enumerate(GROW.values()):
    m.put(a - .02, sfx.pop(-9)); m.put(a, sfx.whoosh(b - a, True, -13)); m.put(b - .3, fade(sfx.screech(.35, -25)))
for i in range(3):                                                                                         # a heart that cannot decide
    t = CTA + .75 * i; m.put(t, sfx.thump(.3, -9)); m.put(t + .19, sfx.thump(.25, -13))
m.put(CTA, sfx.pop(-8)); m.put(CTA + .02, sfx.shimmer(.8, -19)); m.put(DUR - .6, sfx.riser(.6, -13))
m.write(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_pass_choice/voice.wav"), os.path.join(ROOT, "renders/pass_choice_mix.wav"))
