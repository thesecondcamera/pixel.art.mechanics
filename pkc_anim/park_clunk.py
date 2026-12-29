"""Plan of "Why does it go clunk?" (config/park_clunk.yaml): the glass car of car_habits.py on a hill, and the hook that holds it.
Import this before anything that reads car_habits: it puts its own clock and plan there.

    .venv/bin/python -I pkc_anim/park_clunk.py --part 0/4 --threads 1 --out renders/park_clunk/frames
    .venv/bin/python -I pkc_anim/park_clunk.py --times 0,1.0 --out /tmp/x"""
from __future__ import annotations
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import car_habits as C  # noqa: E402
from pkc_anim.dash_lights import keys, sm  # noqa: E402

with open(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_park_clunk/clock.json")) as _f:
    CLOCK = json.load(_f)
S, DUR = CLOCK["shots"], CLOCK["duration"]; P = {p["id"]: p["t"] for p in CLOCK["phrases"]}; NAMES = list(S)
END = {n: (S[NAMES[i + 1]] if i + 1 < len(NAMES) else DUR) for i, n in enumerate(NAMES)}
WORD = {(p["id"], w[0].lower().strip(".,?:!")): w[1] for p in reversed(CLOCK["phrases"]) for w in reversed(p["words"])}
START = (-2.05, .62, 1.02, 0, .40, .60)                                          # the video starts and ends here
HITS = [WORD["a1", "clunk"] + .06, WORD["d1", "clunk"] + .04]                       # the hook jumps out of the gear
DROP = WORD["b1", "drops"] + .16                                                   # and falls into it


def jump(t, t0):
    """Angle of the hook around the moment it snaps free: nothing, then up with a bounce."""
    u = t - t0; return 0.0 if u < 0 else -.46 * (1 - math.exp(-u * 38) * math.cos(u * 30))


def lurch(t, t0):
    """The car lets itself go by a few centimetres and swings back."""
    u = t - t0; return 0.0 if u < 0 else math.exp(-u * 4.5) * math.sin(u * 17)


def plan(t):
    n = [k for k in NAMES if t >= S[k] - 1e-6][-1]; T = S[n]; e = END[n]; p = dict(xray=.96, lamps=.9, look=0); fx = []; tilt = -.20; d = 0.0
    ex = dict(fuel=.6, pump=0.0, disc=0.0, pawl=1.0, tank=0.0, strain=0.0, safe=0.0, lift=0.0, spin=0.0)
    shiver = lambda w: -.022 * w * (1 + math.sin(t * 19))
    if n == "ask":
        h = HITS[0]; b = lurch(t, h); ex.update(strain=.85 if t < h else .85 * math.exp(-(t - h) * 5), lift=jump(t, h)); ex["spin"] = 0 if t < h else .16 * b; d = shiver(.85) if t < h else -.03 + .06 * b
        p.update(pitch=.030 * b, bob=.02 * abs(b), look=.5 * b); fx = [("sparks", (-.02, .36, .74), (.35 if t < h else 1.3 * math.exp(-(t - h) * 4)), 0)]
        cam = keys(t, [(T, START), (h, (-1.80, .52, .92, 0, .40, .62)), (h + .3, (-2.5, .55, 1.10, 0, .36, .62)), (e, (-3.3, .50, 1.25, 0, .25, .66))])
    elif n == "drop":
        roll = 1 - sm(t, T, DROP); ex.update(spin=-math.radians(72) * roll, lift=-.46 * (1 - sm(t, DROP - .13, DROP)) - .10 * abs(lurch(t, DROP)) * (t > DROP)); d = -.55 * roll
        w = sm(t, WORD["b1", "locks"], WORD["b1", "locks"] + .3); fx = [("sparks", (-.02, .36, .74), 1.1 * math.exp(-max(t - DROP, 0) * 5) * (t >= DROP), 0)]; tilt = -.10
        cam = keys(t, [(T, (-1.95, .95, 1.12, 0, .42, .62)), (DROP - .1, (-1.34, .62, .90, 0, .44, .62)), (WORD["b1", "locks"] - .1, (-1.30, .58, .88, 0, .44, .62)), (WORD["b1", "locks"] + .55, (-3.5, 2.6, 1.15, -.1, .62, .52)), (e, (-3.6, 2.5, 1.15, -.1, .62, .52))]); p.update(brake=1 - w)
    elif n == "lean":
        k = sm(t, WORD["c1", "whole"], WORD["c1", "leans"] + .4); ex.update(strain=.15 + .85 * k); d = shiver(.15 + .85 * k); tilt = -.14 - .10 * sm(t, T, T + .8); p.update(pitch=.014 * k * math.sin(t * 19), look=.25 * math.sin(t * 5) * k)
        fx = [("sparks", (-.02, .36, .74), .8 * k, 0)]
        cam = keys(t, [(T, (-5.7, .1, 1.35, 0, .05, .72)), (WORD["c1", "whole"], (-5.2, .15, 1.25, 0, .1, .70)), (WORD["c1", "leans"] + .2, (-1.62, .44, .80, 0, .40, .60)), (e, (-1.42, .42, .78, 0, .40, .60))])
    elif n == "snap":
        h = HITS[1]; b = lurch(t, h); pull = sm(t, WORD["d1", "pull"], h); ex.update(strain=1.0 if t < h else math.exp(-(t - h) * 4), lift=(-.05 * pull if t < h else jump(t, h)), spin=0 if t < h else .16 * b); d = shiver(1 + .5 * pull) if t < h else -.03 + .08 * b
        p.update(pitch=.036 * b, bob=.024 * abs(b), look=.6 * b); fx = [("sparks", (-.02, .36, .74), (.5 + .7 * pull if t < h else 1.6 * math.exp(-(t - h) * 3)), 0)]
        cam = keys(t, [(T, (-1.75, -.35, .95, 0, .38, .62)), (h - .05, (-1.15, .10, .84, 0, .40, .64)), (h + .22, (-2.3, .1, 1.05, 0, .36, .62)), (e, (-3.6, .2, 1.25, 0, .22, .68))])
    elif n == "fix":
        s1, s2 = sm(t, WORD["e1", "parking"], WORD["e1", "parking"] + .3), sm(t, WORD["e1", "then"], WORD["e1", "then"] + .25); ex.update(lift=-.46 * (1 - s2), safe=s2); p.update(brake=s1)
        cam = keys(t, [(T, (-4.6, -1.6, 1.3, 0, 0, .7)), (WORD["e1", "then"] - .1, (-4.3, -1.2, 1.25, 0, .05, .7)), (WORD["e1", "then"] + .5, (-1.9, .30, .92, 0, .38, .62)), (e, (-1.8, .36, .90, 0, .38, .62))])
    else:
        k = sm(t, T, DUR - .1); ex.update(strain=.85 * k); d = shiver(.85) * k + 0; p.update(look=.4 * math.sin(t * 6) * (1 - k)); fx = [("sparks", (-.02, .36, .74), .35 * k, 0)]
        cam = keys(t, [(T, (-5.0, 1.5, 1.45, 0, .1, .75)), (T + .55, (-4.7, 1.3, 1.4, 0, .15, .74)), (DUR - .02, START)])
    return dict(env="city", shot=n, pose=dict(p, dist=d, rev=0), cam=cam, tilt=tilt, inner={"block": ("#7FA0C8", .3)}, fx=fx, ex=ex, t=t)


C.CLOCK, C.S, C.DUR, C.P, C.NAMES, C.END, C.WORD, C.plan = CLOCK, S, DUR, P, NAMES, END, WORD, plan
if __name__ == "__main__":
    C.main()
