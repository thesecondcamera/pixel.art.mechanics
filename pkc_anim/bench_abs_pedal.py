"""Trial reel "Why does the pedal shake?" (config/abs_pedal.yaml): pedal, wheel and brake on the bench."""
from __future__ import annotations
import math

from pkc_anim.bench_run import Clock, blend, shaken, sm

NAME = "abs_pedal"; CK = Clock(NAME); S, P, END, WORD, DUR = CK.S, CK.P, CK.END, CK.W, CK.DUR; CLOCK = CK.raw; g = lambda *k: WORD[k]
XP, XW = -9.0, 5.0; LOCK, NOSTEER, GO, GRAB, FAST = g("b1", "stop"), g("b1", "steer") - .75, g("c1", "lets"), g("c1", "grabs"), g("c1", "many"); PUSH, STEER = g("e1", "push"), g("e1", "steer") - .12; HZ = 6.0
at = lambda x, c: ((c[0][0] + x, *c[0][1:]), (c[1][0] + x, *c[1][1:]), c[2]); PED = at(XP, ((1.9, -5.4, 2.7), (0, -.4, 2.05), 48)); PED2 = at(XP, ((1.4, -4.4, 2.3), (0, -.5, 1.95), 54)); FRONT = ((.45, -5.2, 2.6), (0, -1.2, 2.10), 66)
SPEED = 3.4


def rolled(t):
    """Road covered, and wheel turned, in the two road shots."""
    if t < S["pulse"]:
        r = SPEED * (t - S["lock"]); stop = SPEED * (LOCK - S["lock"]); return r, min(r, stop)
    return SPEED * (t - STEER), SPEED * (t - STEER)


def plan(t):
    n = CK.shot(t); T, e = S[n], END[n]; q = dict(set="pedal", push=.16, press=1.0, spin=0.0, road=0.0, roll=0.0, steer=0.0, slip=0.0); wob = math.sin(2 * math.pi * 9 * t + .8); shake = -1; pts = {}; focus = (XP, -.62, 1.4); sparks = []
    if n == "ask":
        q["push"] = .16 + .050 * wob; cam = blend(PED, PED2, sm(t, 0, e))
    elif n == "lock":
        q["set"] = "wheel"; q["road"], q["roll"] = rolled(t); q["slip"] = sm(t, LOCK, LOCK + .1); q["steer"] = .42 * sm(t, NOSTEER, NOSTEER + .35); cam = at(XW, blend(((-2.3, -6.4, 1.9), (.0, .1, 1.75), 46), ((-1.9, -5.4, 1.7), (0, .1, 1.70), 48), (t - T) / (e - T))); shake = t - LOCK; focus = (XW - .3, -.4, 1.3); pts = dict(tyre=(XW, -.35, 1.24))
    elif n == "pulse":
        q["set"] = "brake"
        if t < GO: q["press"] = 1
        elif t < GRAB: q["press"] = 1 - 2.2 * sm(t, GO, GO + .09)
        elif t < FAST: q["press"] = -1.2 + 2.2 * sm(t, GRAB, GRAB + .07)
        else: q["press"] = 1 - 2.2 * (.5 - .5 * math.cos(2 * math.pi * HZ * (t - FAST)))
        free = 0 if t < GO else (min(t, GRAB) - GO) + max(t - FAST, 0) * .5; q["spin"] = 3.0 * free; cam = blend(FRONT, ((.9, -4.7, 2.7), (.04, -1.2, 2.08), 72), sm(t, T, e)); shake = t - GRAB if GRAB <= t < FAST else -1; focus = (.1, -1.33, 1.8); pts = dict(pad=(.33, -1.24, 1.98), pad2=(-.33, -1.24, 1.98))
    elif n == "feel":
        q["push"] = .16 + .055 * wob; cam = blend(at(XP, ((-1.7, -4.2, 1.9), (0, -.5, 1.90), 52)), at(XP, ((-1.4, -3.7, 1.8), (0, -.5, 1.85), 56)), (t - T) / (e - T)); pts = dict(pad=(XP, -.72, 1.42))
    elif n == "rule" and t < STEER:
        k = sm(t, PUSH, PUSH + .16); q["push"] = .16 + .16 * k + (.05 - .02 * k) * wob; cam = blend(at(XP, ((2.6, -4.6, 2.2), (0, -.3, 2.05), 48)), at(XP, ((2.3, -4.2, 2.0), (0, -.3, 1.95), 50)), sm(t, T, STEER)); shake = t - PUSH - .1; pts = dict(pad=(XP, -.70, 1.42))
    elif n == "rule":
        q["set"] = "wheel"; q["road"], q["roll"] = rolled(t); q["steer"] = .45 * sm(t, STEER, STEER + .35); cam = at(XW, ((-1.9, -5.8, 1.9), (0, .1, 1.72), 47)); focus = (XW - .3, -.4, 1.3); pts = dict(tyre=(XW, -.35, 1.24))
    else:
        q["push"] = .16 + .050 * wob * sm(t, T, DUR - .4); cam = blend(at(XP, ((2.9, -7.4, 3.2), (0, -.2, 2.15), 46)), PED, sm(t, T, DUR - .05))
    q.update(shot=n, cam=shaken(cam, shake, .05), focus=focus, sparks=sparks, at=pts); return q


def build(B):
    import bpy
    st = dict(brake=B.Brake(), pedal=B.Pedal(XP), wheel=B.Corner(XW)); rig = bpy.data.objects.new("rig", None); bpy.context.collection.objects.link(rig)
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            o.parent = rig
    st["rig"] = rig; st["floor"] = bpy.data.objects["floor"]; return st


def pose(st, q):
    st["rig"].location.x = {"brake": 0, "pedal": XP, "wheel": XW}[q["set"]]; st["pedal"].pose(q["push"]); st["brake"].pose(q["spin"], .25, q["press"]); st["wheel"].pose(q["roll"], q["steer"])
    a = q["steer"] if q["shot"] == "rule" else 0.0; r = q["road"] % .8 if not a else q["road"]; st["floor"].rotation_euler = (0, 0, 0)
    if q["set"] == "wheel":
        st["floor"].location = (q["road"] % .8, 0, 0) if not a else ((q["road"] * math.cos(a)) % .8, (q["road"] * math.sin(a)) % .8, 0)
    else:
        st["floor"].location = (0, 0, 0)


def overlay(im, t, m, T):
    n, at_ = m["shot"], m["at"]
    if n == "ask":
        T.title(im, "BRAKE PEDAL", "SHAKING?", t if t < .4 else -1, shiver=1); return
    T.caption(im, t)
    if n == "lock":
        T.tag(im, at_["tyre"], (270, 790), "LOCKED" if t < NOSTEER else "CAN'T STEER", T.RED, t - LOCK if t < NOSTEER else t - NOSTEER)
    elif n == "pulse" and t >= FAST:
        T.tag(im, at_["pad"], (270, 760), "ON-OFF-ON-OFF", T.YEL, t - FAST)
    elif n == "pulse" and t >= GO:
        o = t < GRAB; T.tag(im, at_["pad"], (270, 760), "LET GO" if o else "GRAB", T.GRN if o else T.RED, t - (GO if o else GRAB))
    elif n == "feel":
        T.tag(im, at_["pad"], (270, 800), "IT WORKS!", T.GRN, t - g("d1", "feel"))
    elif n == "rule" and t < STEER:
        T.tag(im, at_["pad"], (270, 800), "DON'T LIFT" if t < PUSH else "PUSH HARD", T.RED if t < PUSH else T.GRN, t - (g("e1", "don't") if t < PUSH else PUSH))
    elif n == "rule":
        T.tag(im, at_["tyre"], (270, 790), "STEER", T.GRN, t - STEER)
    elif n == "end":
        T.follow(im)


def sound(m, D):
    import numpy as np
    from pkc_audio import sfx
    wh = lambda t, db=-19: m.put(t - .12, sfx.whoosh(.30, True, db))

    def judder(t0, t1, db):
        t = t0
        while t < t1:
            m.put(t, sfx.thump(.12, db)); m.put(t + .01, sfx.tap(db - 7)); t += 1 / 9
    judder(0, S["lock"] - .05, -13); [wh(S[k]) for k in ("lock", "pulse", "feel", "rule", "end")]; d = LOCK - S["lock"]; x = sfx.tt(d); m.put(S["lock"], sfx.norm(sfx.band(sfx.noise(d), 80, 700)[:len(x)] * np.minimum(x / .1, 1), -25)); m.put(LOCK, sfx.thump(.4, -9)); m.put(LOCK, sfx.screech(min(S["pulse"] - LOCK, 2.6), -17)); m.put(NOSTEER, sfx.beep(196, .25, -17))
    m.put(GO, sfx.pop(-12)); m.put(GRAB, sfx.impact(.3, db=-10)); t = FAST
    while t < S["feel"] - .05:
        m.put(t, sfx.thump(.12, -10)); m.put(t + .5 / HZ, sfx.pop(-17)); t += 1 / HZ
    judder(S["feel"], S["rule"] - .05, -15); m.put(g("d1", "feel"), sfx.pop(-14)); judder(S["rule"], STEER - .05, -18); m.put(PUSH + .1, sfx.impact(.5, db=-9)); wh(STEER); d = S["end"] - STEER; x = sfx.tt(d); m.put(STEER, sfx.norm(sfx.band(sfx.noise(d), 80, 900)[:len(x)] * np.minimum(x / .05, 1), -23)); m.put(S["end"], sfx.pop(-14)); judder(DUR - .9, DUR - .05, -17)
