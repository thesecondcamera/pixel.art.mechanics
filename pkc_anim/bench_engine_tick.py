"""Trial reel "Why does it tick?" (config/engine_tick.yaml): hot exhaust pipes shrinking on the bench."""
from __future__ import annotations
import math

from pkc_anim.bench_run import Clock, blend, shaken, sm

NAME = "engine_tick"; CK = Clock(NAME); S, P, END, WORD, DUR = CK.S, CK.P, CK.END, CK.W, CK.DUR; CLOCK = CK.raw; g = lambda *k: WORD[k]
GROW, OFF, SHRINK, STICK, SLIP, TICK = g("b1", "grows") - .2, g("c1", "turn"), g("c1", "shrinks"), g("d1", "stick"), g("d1", "slip") + .12, g("d1", "tick")
HERO = ((-3.0, -7.4, 3.5), (.0, -.2, 2.55), 46); START = ((-2.3, -5.9, 3.3), (.0, -.4, 2.45), 48); JOINT = ((.75, -4.8, 2.15), (.05, -.8, 1.46), 80); JOINT2 = ((.55, -4.1, 1.95), (.08, -.8, 1.42), 84)
ASK = (.68, 1.35, 1.95); GAP = .075


def plan(t):
    n = CK.shot(t); T, e = S[n], END[n]; heat, grow, slide = .55, .5, 0.0; focus = (0, -1.0, 2.5); shake = -1
    if n == "ask":
        heat = .75 - .10 * t; cam = blend(START, ((-1.9, -5.3, 3.2), (.0, -.4, 2.40), 50), sm(t, 0, e)); last = [k for k in ASK if k <= t]; shake = t - last[-1] if last else -1
    elif n == "hot":
        heat = .35 + .65 * sm(t, T, g("b1", "pizza")); grow = sm(t, GROW, GROW + .45); cam = blend(((3.0, -6.2, 3.9), (0, -.2, 2.65), 50), ((2.5, -5.4, 3.7), (0, -.3, 2.55), 52), (t - T) / (e - T))
    elif n == "cool":
        heat = 1 - .93 * sm(t, OFF + .3, g("c1", "fast") + .4); grow = 1 - sm(t, SHRINK - .15, SHRINK + .4); cam = blend(((-2.6, -6.6, 3.4), (0, -.2, 2.55), 48), ((-1.5, -5.6, 3.0), (0, -.4, 2.30), 52), sm(t, T, e))
    elif n == "slip":
        heat = grow = 0; strain = .012 * sm(t, STICK, SLIP) * (1 + .5 * math.sin(t * 90)) if t < SLIP else 0; strain2 = .012 * sm(t, SLIP + .4, TICK) * (1 + .5 * math.sin(t * 90)) if SLIP <= t < TICK else 0
        slide = strain + strain2 + GAP * sm(t, SLIP, SLIP + .05) + GAP * .8 * sm(t, TICK, TICK + .05); cam = blend(JOINT, JOINT2, sm(t, T, STICK + .4)); focus = (.12, -1.2, 1.24); shake = t - TICK if t >= TICK else t - SLIP
    elif n == "fine":
        heat = grow = 0; slide = GAP * 1.8; cam = blend(((2.4, -5.8, 2.7), (0, -.4, 2.1), 50), ((2.9, -7.0, 3.3), (0, -.2, 2.45), 47), (t - T) / (e - T))
    else:
        k = sm(t, T, DUR - .05); heat = .75 * k; grow = .5 * k; cam = blend(HERO, START, k)
    return dict(shot=n, heat=max(heat, 0), grow=grow, slide=slide, cam=shaken(cam, shake, .04), focus=focus, sparks=[], at=dict(pipe=(-.45, -.95, 2.75), pipe2=(.75, -.85, 2.85), mark=(.12 + slide, -1.21, 1.30)))


def build(B):
    return B.Exhaust()


def pose(st, q):
    st.pose(q["heat"], q["grow"], q["slide"])


def overlay(im, t, m, T):
    n, at = m["shot"], m["at"]
    if n == "ask":
        last = [k for k in ASK if k <= t]; T.title(im, "PARKED CAR", "TICKS?", t if t < .4 else (t - last[-1] if last else -1), shiver=1 if last and t - last[-1] < .2 else 0); return
    if n == "slip" and t >= TICK - .02:
        T.title(im, "", "TICK!", t - TICK, shiver=1)
    else:
        T.caption(im, t)
    if n == "hot" and t < GROW:
        T.tag(im, at["pipe2"], (270, 790), "OVER 450\u00b0C", T.RED, t - g("b1", "hotter"))
    elif n == "hot":
        T.tag(im, at["pipe2"], (270, 790), "GETS LONGER", T.YEL, t - GROW)
    elif n == "cool" and t >= SHRINK - .15:
        T.tag(im, at["pipe"], (270, 790), "GETS SHORTER", T.GRN, t - SHRINK + .15)
    elif n == "slip" and STICK <= t < SLIP:
        T.tag(im, at["mark"], (270, 770), "STUCK", T.RED, t - STICK)
    elif n == "slip" and t >= SLIP:
        T.tag(im, at["mark"], (270, 770), "SLIPPED", T.GRN, t - SLIP)
    elif n == "fine":
        T.tag(im, at["pipe2"], (270, 790), "ALL GOOD", T.GRN, t - g("e1", "broken"))
    elif n == "end":
        T.follow(im)


def sound(m, D):
    import numpy as np
    from pkc_audio import sfx
    wh = lambda t, db=-19: m.put(t - .12, sfx.whoosh(.30, True, db))

    def tick(t, db=-9, f=3100):
        x = sfx.tt(.16); y = np.sin(2 * np.pi * f * x) * np.exp(-x / .018) + .6 * np.sin(2 * np.pi * f * 1.63 * x) * np.exp(-x / .010) + .35 * np.sin(2 * np.pi * f * .41 * x) * np.exp(-x / .03); m.put(t, sfx.norm(y, db)); m.put(t, sfx.tap(db - 6))
    [tick(k, -8, 3100 + 180 * i) for i, k in enumerate(ASK)]; [wh(S[k]) for k in ("hot", "cool", "slip", "fine", "end")]; d = OFF + .25 - S["hot"]; x = sfx.tt(d); m.put(S["hot"], sfx.norm(sfx.band(sfx.noise(d), 60, 480)[:len(x)] * np.minimum(x / .2, 1) * np.minimum((d - x) / .15, 1), -25)); m.put(GROW, sfx.riser(.5, -18)); m.put(OFF + .3, sfx.fall(.5, -16)); m.put(SHRINK, sfx.pop(-14))
    [tick(k, -17, f) for k, f in ((8.75, 3300), (9.3, 2900), (10.2, 3500))]; d = SLIP - STICK; x = sfx.tt(d); m.put(STICK, sfx.norm(np.sin(2 * np.pi * (180 + 60 * x / d) * x) * (.5 + .5 * np.sin(2 * np.pi * 27 * x)) * x / d, -24)); tick(SLIP, -8, 2900); tick(TICK, -4, 3200); m.put(TICK, sfx.thump(.25, -13)); [tick(k, -20, f) for k, f in ((16.8, 3400), (18.0, 3000))]; m.put(S["end"], sfx.pop(-14)); tick(20.55, -14)
