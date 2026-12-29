"""Trial reel "Why do your brakes scream?" (config/brake_scream.yaml): the wear tab, on the bench brake."""
from __future__ import annotations
import math

from pkc_anim.bench_run import Clock, blend, lerp, shaken, sm

NAME = "brake_scream"; CK = Clock(NAME); S, P, END, WORD, DUR = CK.S, CK.P, CK.END, CK.W, CK.DUR; CLOCK = CK.raw; g = lambda *k: WORD[k]
THIN, TOUCH, SCREAM, ANNOY, MEANS, NOW = g("d1", "thin") + .35, g("d1", "touches") + .1, g("d1", "screams"), g("d1", "made") - .35, g("d1", "means") - .15, g("d1", "change")
TAB = (.27, -1.31, 1.75); EDGE = (.135, -1.30, 1.75); START = ((1.55, -5.0, 3.1), (.04, -1.15, 2.2), 66); FRONT = ((.45, -5.2, 2.6), (0, -1.2, 2.10), 72); HERO = ((3.4, -7.0, 3.1), (.0, -.5, 2.2), 46)
FAST = 2.6                                                                       # turning speed that the eye can still follow at 24 fps


def plan(t):
    n = CK.shot(t); T, e = S[n], END[n]; wear, press, heat, warn, scream = 0.0, 1.0, 0.0, 0.0, 0.0; focus = (.1, -1.33, 1.8); shake = -1
    if n == "ask":
        wear = 1.0; scream = 1; warn = .8 + .2 * math.sin(t * 40); cam = blend(START, ((1.2, -4.5, 2.9), (.05, -1.2, 2.14), 74), sm(t, 0, e))
    elif n == "tab":
        cam = blend(HERO, ((1.5, -5.0, 3.0), (.04, -1.2, 2.12), 70), sm(t, T, g("b1", "metal") + .1))
    elif n == "years":
        cam = blend(((-1.1, -4.9, 2.7), (0, -1.2, 2.10), 72), ((-.7, -4.7, 2.6), (0, -1.2, 2.08), 74), (t - T) / (e - T))
    elif n == "worn" and t < ANNOY:
        wear = .82 * sm(t, T + .1, THIN) + .18 * sm(t, THIN + .3, TOUCH + .1); scream = sm(t, SCREAM - .05, SCREAM + .02); warn = sm(t, TOUCH, SCREAM) * (.8 + .2 * math.sin(t * 40)); shake = t - SCREAM; cam = blend(FRONT, ((.75, -4.0, 2.6), (.10, -1.2, 2.06), 88), sm(t, THIN, SCREAM))
    elif n == "worn":
        wear = 1.0; scream = .55 if t < MEANS else .9; warn = .6 + .4 * math.sin(t * 22); cam = blend(((3.0, -6.0, 2.9), (.05, -.8, 2.2), 52), ((1.6, -4.7, 2.8), (.08, -1.2, 2.1), 72), sm(t, MEANS - .1, NOW + .5))
    elif n == "grind":
        heat = .35 + .65 * sm(t, T, g("e1", "grinds") + .3); wear = 1.44; scream = 1.0; warn = 1; shake = (t - g("e1", "grinds")) if t > g("e1", "grinds") else -1; cam = blend(((2.6, -5.6, 3.3), (.0, -.95, 2.2), 58), ((2.1, -4.8, 3.0), (.0, -1.0, 2.16), 62), (t - T) / (e - T))
    else:
        k = sm(t, T + .2, DUR - .05); wear = 1.0; scream = sm(t, DUR - .9, DUR - .2); warn = .8 * k + .2 * math.sin(t * 40) * k; cam = blend(HERO, START, k)
    spin = (t - DUR) * FAST * (1 if n != "grind" else 1.0); buzz = .010 * scream * math.sin(t * 157) if n != "grind" else .012 * math.sin(t * 131)
    s = []
    if scream > .02:
        pw = scream * (.45 if n != "grind" else 1.0); d = (.9, -1.3, 3.0) if n != "grind" else (1.3, -2.0, 3.8); s = [((.15, -1.29, 1.80), d, pw), ((-.15, -1.29, 1.80), (-d[0], d[1], d[2]), pw * .8)]
    return dict(shot=n, wear=wear, press=press, heat=heat, warn=warn, buzz=buzz, spin=spin, sparks=s, cam=shaken(cam, shake, .05), focus=focus, at=dict(tab=(.30 if wear < .9 else .24, -1.34, 1.75), pad=(.27 - .1 * wear, -1.22, 1.95), disc=(.10, -1.20, 2.35)))


def build(B):
    return B.Brake()


def pose(st, q):
    st.pose(q["spin"], q["wear"], q["press"], q["heat"], q["buzz"], max(q["warn"], 0))


def overlay(im, t, m, T):
    n, at = m["shot"], m["at"]
    if n == "ask":
        T.title(im, "WHY DO BRAKES", "SCREAM?", t if t < .4 else -1, shiver=1); return
    if n == "worn" and SCREAM - .02 <= t < ANNOY - .1:
        T.title(im, "", "SCREECH!", t - SCREAM, shiver=1)
    else:
        T.caption(im, t)
    if n == "tab":
        T.tag(im, at["tab"], (270, 760), "WEAR TAB", T.YEL, t - g("b1", "metal"))
    elif n == "years":
        T.tag(im, at["tab"], (270, 760), "NO TOUCH", T.GRN, t - g("c1", "years"))
    elif n == "worn" and t < TOUCH:
        T.tag(im, at["pad"], (270, 760), "PAD GETS THIN", T.WHITE, t - g("d1", "pad"))
    elif n == "worn" and t < SCREAM - .02:
        T.tag(im, at["tab"], (270, 760), "TOUCH!", T.RED, t - TOUCH)
    elif n == "worn" and t >= NOW - .1:
        T.tag(im, at["pad"], (270, 760), "NEW PADS NOW", T.RED, t - NOW)
    elif n == "grind":
        T.tag(im, at["disc"], (270, 760), "NO PAD LEFT", T.RED, t - g("e1", "metal"))
    elif n == "end":
        T.follow(im)


def sound(m, D):
    import numpy as np
    from pkc_audio import sfx
    wh = lambda t, db=-19: m.put(t - .12, sfx.whoosh(.30, True, db))

    def squeal(t0, t1, db):
        x = sfx.tt(t1 - t0); f = 2650 + 60 * np.sin(2 * np.pi * 7 * x) + 40 * np.sin(2 * np.pi * 23 * x); ph = 2 * np.pi * np.cumsum(f) / 48000; y = np.sin(ph) + .5 * np.sin(2 * ph + .4) + .22 * np.sin(3 * ph) + .25 * sfx.band(sfx.noise(t1 - t0), 2000, 7000)[:len(x)]; y *= (.75 + .25 * np.sin(2 * np.pi * 11 * x)) * np.minimum(np.minimum(x / .04, 1), np.minimum((t1 - t0 - x) / .08, 1)); m.put(t0, sfx.norm(y, db))

    def rub(t0, t1, db, lo=250, hi=1500):
        x = sfx.tt(t1 - t0); y = sfx.band(sfx.noise(t1 - t0), lo, hi)[:len(x)] * (.6 + .4 * np.sin(2 * np.pi * 2.4 * x)) * np.minimum(np.minimum(x / .08, 1), np.minimum((t1 - t0 - x) / .08, 1)); m.put(t0, sfx.norm(y, db))
    squeal(0, .55, -17); squeal(.55, S["tab"] - .02, -27); [wh(S[k]) for k in ("tab", "years", "worn", "grind", "end")]; rub(S["tab"], TOUCH, -31); m.put(g("b1", "metal"), sfx.pop(-14)); m.put(g("c1", "years"), sfx.pop(-17)); m.put(g("d1", "pad"), sfx.pop(-17)); m.put(TOUCH, sfx.tap(-12)); squeal(SCREAM, ANNOY - .12, -12); wh(ANNOY); squeal(ANNOY, MEANS, -33); m.put(NOW, sfx.impact(.5, db=-12)); squeal(NOW + .9, S["grind"] - .05, -24)
    rub(S["grind"], S["end"] - .02, -17, 700, 6000); x = sfx.tt(S["end"] - S["grind"] - .02); m.put(S["grind"], sfx.norm(np.sign(np.sin(2 * np.pi * 74 * x)) * .4 + np.sin(2 * np.pi * 311 * x) * (.6 + .4 * np.sin(2 * np.pi * 19 * x)), -27)); m.put(g("e1", "grinds"), sfx.thump(.4, -10)); m.put(S["end"], sfx.pop(-14)); m.put(DUR - .45, sfx.whoosh(.45, True, -17)); squeal(DUR - .5, DUR, -25)
