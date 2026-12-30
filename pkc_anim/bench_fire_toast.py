"""Trial reel "This kart engine toasts a marshmallow" (config/fire_toast.yaml): why a kart spits fire, on the bench."""
from __future__ import annotations
import math
import os
import random

import numpy as np

from pkc_anim.bench_run import Clock, blend, shaken, sm

NAME = "fire_toast"; CK = Clock(NAME); S, P, END, WORD, DUR = CK.S, CK.P, CK.END, CK.W, CK.DUR; CLOCK = CK.raw; g = lambda *k: WORD[k]
LIFT, FIRES, NIL, AIR, DINNER, GRILL = g("a1", "lift") - .05, g("c1", "fires"), g("c1", "nothing"), g("d1", "air"), g("d1", "dinner's"), g("e1", "grill")
IGN = AIR + .10; LOOK = g("a1", "all") - .30; LAST = DUR - .42; TAU = 2 * math.pi; R = random.Random(5); RND = [(R.random(), R.random(), R.random(), R.random()) for _ in range(60)]
START = ((-1.5, -7.6, 2.75), (-.18, -.6, 2.02), 50); GASC = ((-2.0, -4.6, 4.35), (-.85, -.1, 3.80), 52)
PIPE = [(0, ((.9, -4.3, 4.1), (.55, -.1, 3.62), 58)), (.30, ((1.0, -4.6, 3.6), (.95, -.3, 3.25), 58)), (.62, ((.7, -5.2, 2.3), (.95, -1.0, 1.75), 58)), (1, ((.15, -5.9, 2.0), (.18, -1.2, 1.42), 56))]


def fire(t):
    """How strong the flame is, 0 to 1."""
    f = 1 - sm(t, LOOK - .15, LOOK + .25) if t < S["shut"] else 0
    if t >= IGN:
        f = (sm(t, IGN, IGN + .06) * 1.15 - .15 * sm(t, IGN + .1, IGN + .5)) * (1 - sm(t, g("e1", "speed") + .1, g("e1", "speed") + .55))
    if t >= S["end"]:
        f = sm(t, LAST, LAST + .10)
    return f * (.90 + .10 * math.sin(t * 31) * math.sin(t * 17.3))


def plan(t):
    from mathutils import Vector
    from pkc_render import bench_engine as K
    n = CK.shot(t); T, e = S[n], END[n]; w = (t - T) / (e - T); vin = vex = arc = 0.0; gas = 1.0; glow = .55; brown = 0.0; fuel, air = [], []; focus = (-.2, -1.0, 1.7); shake = -1; th = TAU * 1.5 * t

    def cloud(i, th, top=3.42):
        a, b, c, _ = RND[i]; z0 = K.crown(th) + .05; return Vector(((a * 2 - 1) * .47, -.10 - .28 * b, z0 + (max(top - z0, .02)) * c))

    def flow(path, i, u):
        a, b, c, _ = RND[i]; return K.along(path, u) + Vector(((a - .5) * .15, -.05 - .06 * b, (c - .5) * .17))
    if n in ("toast", "end"):
        brown = .42 * sm(t, .1, 2.4) if n == "toast" else 0
        ph = (th / TAU) % 2; vex = max(0, math.sin(math.pi * (ph - .5) / .5)) if .5 < ph < 1 else 0; vin = max(0, math.sin(math.pi * (ph - 1) / .5)) if 1 <= ph < 1.5 else 0
    if n == "toast":
        k = sm(t, LOOK, LIFT - .05); cam = blend(blend(START, ((-1.35, -7.0, 2.6), (-.18, -.7, 1.92), 50), sm(t, 0, LOOK)), GASC, k); gas = 1 - sm(t, LIFT, LIFT + .16); focus = (-.2 - .9 * k, -1.2 + 1.1 * k, 1.5 + 2.4 * k); shake = t if t < .4 else (t - LIFT - .14)
        if t > LOOK - .3:
            for i in range(30):
                u = (RND[i][3] + 1.1 * (min(t, LIFT + .08) - LOOK)) % 1 * .55
                if t < LIFT + .08 or u < .20:
                    air.append(flow(K.IN, i, u))
    elif n == "shut":
        gas = 0; s = sm(t, T + .1, e); th = TAU * .02 + math.pi * .93 * s; vin = math.sin(math.pi * min(max(w * 1.05, 0), 1)) ** .7 if w < .95 else 0; mv = sm(t, g("b1", "air") + .2, g("b1", "fuel") + .35); cam = blend(blend(GASC, ((-1.9, -4.3, 4.30), (-.90, -.1, 3.80), 52), sm(t, T, T + 1.2)), ((-1.0, -4.9, 3.8), (-.25, -.1, 3.32), 56), mv); focus = (-.4, -.1, 3.6)
        air = [flow(K.IN, i, .06 + .13 * RND[i][3] + .012 * math.sin(t * 9 + i)) for i in range(22)]
        for i in range(22, 26):                                                                                 # the little air that leaks past
            u = .30 + .9 * (w * 1.3 - .18 * (i - 22)); air.append(flow(K.IN, i, u) if .30 < u < 1 else cloud(i, th) if u >= 1 else None)
        for i in range(24):
            t0 = g("b1", "little") - .15 + 1.15 * i / 24; u = .55 + (t - t0) / .62 * .45
            fuel.append(None if t < t0 else flow(K.IN, i, u) if u < 1 else K.along(K.IN, 1).lerp(cloud(i, th), sm(u, 1, 1.35)))
    elif n == "spark":
        gas = 0; top = FIRES - .10; th = -math.pi * .93 * (1 - sm(t, T, top)) + math.pi * .55 * sm(t, NIL - .5, e + .3); fuel = [cloud(i, th) for i in range(24)]; air = [None] * 22 + [cloud(i, th) for i in range(22, 26)]; cam = blend(((-.9, -4.6, 3.75), (-.05, -.1, 3.20), 58), ((-.35, -3.3, 3.6), (0, -.1, 3.36), 62), sm(t, T, FIRES)); focus = (0, -.2, 3.4)
        for k in (0, .30, .55):
            arc = max(arc, 1 - (t - FIRES - k) / .11 if 0 <= t - FIRES - k < .11 else 0)
        shake = t - FIRES
    elif n == "pipe":
        gas = 0; ex0 = T + .15; th = math.pi + math.pi * sm(t, ex0, ex0 + 2.0); vex = math.sin(math.pi * min(max((t - ex0) / 2.1, 0), 1)) ** .6; glow = .45 + .55 * sm(t, g("d1", "glowing") - .3, g("d1", "pipe")); u = sm(t, T + .3, g("d1", "fresh")); i = [j for j in range(len(PIPE) - 1) if u >= PIPE[j][0]][-1]; a, b = PIPE[i], PIPE[i + 1]; cam = blend(a[1], b[1], min((u - a[0]) / (b[0] - a[0]), 1)); f = K.along(K.OUT, u); focus = (f.x, f.y - .1, f.z) if t < IGN else (-.3, -1.5, 1.1)
        if t >= IGN:
            cam = blend(cam, ((-.70, -6.4, 2.1), (-.36, -1.3, 1.45), 52), sm(t, IGN - .25, IGN + .45)); shake = t - IGN; brown = .8 * sm(t, IGN + .1, e)
        for j in range(24):
            t0 = ex0 + .12 + 1.05 * RND[j][3]; t1 = g("d1", "pipe") + .75 * RND[j][3]; v = (t - t0) / (t1 - t0); fuel.append(cloud(j, th) if v <= 0 else flow(K.OUT, j, v) if v < 1 else K.NOZZLE + Vector((-(t - t1) * (.75 + .5 * RND[j][0]), (RND[j][1] - .7) * .3 * min((t - t1) * 2, 1), (RND[j][2] - .4) * .5 * (t - t1))) if t < IGN + .04 else None)
        air = [None if not g("d1", "finds") < t < IGN + .04 else Vector((-1.35 + 1.7 * RND[j][0] + .12 * math.sin(t * 2 + j), -1.75 + .4 * RND[j][1], .72 + .85 * RND[j][2])) for j in range(26)]
    elif n == "snack":
        gas = 0; glow = .8; brown = .8 + .15 * w; cam = blend(((-1.7, -4.9, 1.85), (-.66, -1.4, 1.36), 54), ((-1.75, -4.0, 1.65), (-1.0, -1.5, 1.28), 58), sm(t, T, GRILL)); focus = (-.95, -1.75, 1.2); shake = t - GRILL if t >= GRILL else -1
    else:
        cam = blend(((-1.75, -8.0, 2.95), (-.18, -.5, 2.12), 50), START, sm(t, T, DUR - .05)); shake = t - LAST
    F = fire(t); return dict(shot=n, th=th, vin=vin, vex=vex, gas=gas, glow=max(glow, .75 * F), fire=F, arc=arc, brown=brown, dim=.42 * min(F, 1), fuel=fuel, air=air, cam=shaken(cam, shake, .03), focus=focus, sparks=[(tuple(K.NOZZLE), (-2.6, -.2, .9), .30 * F)] if F > .2 else [],
        at=dict(nozzle=tuple(K.NOZZLE), mallow=tuple(K.MALLOW), tip=(-1.5, -1.5, 1.42), disc=(K.DISC.x, -.2, K.DISC.z), fuel=(-.32, -.2, 3.72), plug=(0, -.05, 3.42), pipe=tuple(K.OUT[95]), bore=(.2, -.3, 3.2)))


def build(B):
    from pkc_render.bench_engine import Kart
    return Kart()


def pose(st, q):
    st.pose(**{k: q[k] for k in ("th", "vin", "vex", "gas", "glow", "fire", "arc", "brown", "dim", "fuel", "air")})


# ---- the flame, painted on the frame between the nozzle and just past the marshmallow
_rng = np.random.default_rng(11)


def _tile(n):
    from scipy.ndimage import zoom
    a = _rng.random((n, n)); a = np.pad(a, 2, mode="wrap"); k = 256 // n; return zoom(a, k, order=3)[2 * k:-2 * k, 2 * k:-2 * k][:256, :256]


NZ = [_tile(k) for k in (8, 16, 32, 64)]


def noise(x, y):
    from scipy.ndimage import map_coordinates
    return sum(w * map_coordinates(a, [(y * 32) % 256, (x * 32) % 256], order=1, mode="grid-wrap") for w, a in zip((.46, .28, .17, .09), NZ))


RAMP = np.array([[0, 0, 0], [.35, .02, .0], [.95, .20, .01], [1.25, .55, .06], [1.4, .98, .35], [1.5, 1.4, 1.05]]); RX = [0, .16, .36, .58, .80, 1.0]


def flame(im, p0, p1, t, power):
    if power < .03:
        return im
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    p0, p1 = np.array(p0, float), np.array(p1, float); ax = p1 - p0; L = np.hypot(*ax); ax /= L; nr = np.array([-ax[1], ax[0]]); nr = nr if nr[1] < 0 else -nr; Y, X = np.mgrid[0:960, 0:540].astype(float); s = ((X - p0[0]) * ax[0] + (Y - p0[1]) * ax[1]) / L; v = ((X - p0[0]) * nr[0] + (Y - p0[1]) * nr[1]) / L
    v = v - .05 * np.clip(s, 0, 2) ** 2; reach = 1.42 * (.45 + .55 * power); q = s / reach; w1 = noise(s * 1.6 - t * 5.2, v * 1.8 + 3.1) - .5; w2 = noise(s * 3.0 - t * 7.5 + 7.7, v * 3.4 + .4) - .5
    v2 = v + np.clip(q, 0, 1.2) * (.34 * w1 + .20 * w2); wd = (.115 + .27 * np.clip(q, 0, 1) ** .75) * (1 - np.clip(q, 0, 1) ** 3.2) ** .8 + 1e-3; body = 1 - np.abs(v2) / wd; tongue = noise(s * 2.6 - t * 6.4 + 1.3, v2 * 4.6 + 9)
    d = np.clip(body * 1.25 + (tongue - .52) * (1.0 + 2.2 * np.clip(q, 0, 1)) - .55 * np.clip(q, 0, 1) ** 2.2, 0, 1) * (s > -.012) * (q < 1.05); d *= np.clip((s + .012) / .03, 0, 1); T = np.clip(d * (1.0 - .42 * np.clip(q, 0, 1)) * (.65 + .35 * power), 0, 1) ** 1.05
    col = np.stack([np.interp(T, RX, RAMP[:, c]) for c in range(3)], -1); blue = np.exp(-((q - .03) / .07) ** 2) * np.clip(body * 1.6, 0, 1) * .55; col = col * (1 - .55 * blue[..., None]) + blue[..., None] * np.array([.10, .32, 1.0]); glow = sum(gaussian_filter(col, (r, r, 0)) * a for r, a in ((9, .30), (34, .30)))
    a = np.asarray(im.convert("RGB")).astype(float) / 255; al = np.clip(T * 1.5, 0, .92)[..., None]; a = a * (1 - al) + col * al; g = np.clip(glow, 0, 1); a = 1 - (1 - np.clip(a, 0, 1)) * (1 - g); return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def zap(im, at, t):
    """The electric arc at the plug, drawn on the frame."""
    from PIL import Image, ImageDraw, ImageFilter
    for k in (0, .30, .55):
        u = t - FIRES - k
        if -.01 <= u < .13:
            r = random.Random(int(t * 24)); lay = Image.new("RGBA", im.size, (90, 170, 255, 0)); d = ImageDraw.Draw(lay)
            for _ in range(4):
                a = r.uniform(0, TAU); x, y = at[0], at[1] - 6; pts = [(x, y)]
                for _ in range(5):
                    a += r.uniform(-.9, .9); x += 13 * math.cos(a); y += 9 * math.sin(a); pts.append((x, y))
                d.line(pts, fill=(110, 190, 255, 255), width=5)
                d.line(pts, fill=(245, 252, 255, 255), width=2)
            im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(9))); im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3))); im.alpha_composite(lay)


def overlay(im, t, m, T):
    n, at = m["shot"], m["at"]; F = fire(t); im.paste(flame(im, at["nozzle"], at["mallow"], t, F))
    if n == "spark":
        zap(im, at["plug"], t)
    if n == "toast" and t < LOOK:
        T.title(im, "ENGINE OR", "GRILL?", t); return
    if n == "end":
        T.caption(im, t); return
    if n == "pipe" and t >= DINNER - .04:
        T.title(im, "DINNER'S", "READY!", t - DINNER)
    elif n == "snack" and t >= g("e1", "it's") - .04:
        T.title(im, "IT'S A", "GRILL.", t - g("e1", "it's")); T.follow(im)
    else:
        T.caption(im, t)
    if n == "toast" and t < LIFT + .1:
        T.tag(im, at["disc"], (270, 760), "GAS ON", T.GRN, t - LOOK - .5)
    elif n == "toast":
        T.tag(im, at["disc"], (270, 760), "GAS OFF", T.RED, t - LIFT - .1)
    elif n == "shut" and t < g("b1", "but"):
        T.tag(im, at["disc"], (270, 760), "AIR BLOCKED", T.CYAN, t - g("b1", "off"))
    elif n == "shut" and t < g("b1", "sneaks"):
        T.tag(im, at["fuel"], (270, 760), "FUEL", T.YEL, t - g("b1", "fuel"))
    elif n == "spark" and t < FIRES - .03:
        T.tag(im, at["plug"], (270, 760), "SPARK", T.YEL, t - g("c1", "spark"))
    elif n == "spark" and t >= NIL:
        T.tag(im, at["bore"], (270, 760), "NO AIR, NO BANG", T.RED, t - NIL)
    elif n == "pipe" and g("d1", "finds") + .1 <= t < IGN:
        T.tag(im, (at["nozzle"][0] - 90, at["nozzle"][1] + 6), (270, 770), "FUEL + AIR", T.YEL, t - g("d1", "finds") - .1)
    elif n == "pipe" and g("d1", "glowing") <= t < IGN:
        T.tag(im, at["nozzle"] if at["nozzle"][0] < 520 and at["nozzle"][1] < 740 else at["pipe"], (270, 770), "RED HOT", T.RED, t - g("d1", "glowing"))
    elif n == "snack" and g("e1", "thinks") <= t < g("e1", "speed") + .45:
        T.tag(im, (min(at["mallow"][0] + 175, 505), at["mallow"][1] + 8), (300, 770), "0 HP EXTRA", T.RED, t - g("e1", "flames"))


def sound(m, D):
    from pkc_audio import sfx
    wh = lambda t, db=-19: m.put(t - .12, sfx.whoosh(.30, True, db))

    def roar(t0, t1, db):
        d = t1 - t0; x = sfx.tt(d); y = (sfx.band(sfx.noise(d), 70, 420)[:len(x)] + .35 * sfx.band(sfx.noise(d), 900, 3800)[:len(x)]) * (.75 + .25 * np.sin(x * 57) * np.sin(x * 23)) * np.minimum(x / .02, 1) * np.minimum((d - x) / .3, 1); m.put(t0, sfx.norm(y, db))

    def putt(t0, t1, db):
        t = t0
        while t < t1:
            m.put(t, sfx.norm(sfx.sweep(120, 55, .12) * sfx.decay(.12, .035), db)); t += 1 / 9
    m.put(0, sfx.impact(.4, db=-13)); roar(0, LOOK + .25, -17); putt(0, LIFT + .1, -25); wh(LOOK + .1); m.put(LIFT + .12, sfx.tap(-9)); m.put(LIFT + .14, sfx.thump(.25, -13)); wh(S["shut"])
    [m.put(g("b1", "little") + .16 * i, sfx.pop(-21)) for i in range(7)]; wh(S["spark"]); m.put(FIRES - .4, sfx.riser(.4, -19))
    for k in (0, .30, .55):
        x = sfx.tt(.10); m.put(FIRES + k, sfx.norm(sfx.band(sfx.noise(.10), 2500, 9000)[:len(x)] * np.exp(-x / .02), -13))
    m.put(NIL, sfx.fall(.45, -17)); wh(S["pipe"]); m.put(g("d1", "rolls"), sfx.whoosh(1.2, True, -22)); m.put(IGN - .5, sfx.riser(.5, -16)); m.put(IGN, sfx.impact(.6, db=-6)); m.put(IGN, sfx.thump(.5, -7)); roar(IGN, g("e1", "speed") + .5, -19); m.put(DINNER - .05, sfx.pop(-14)); wh(S["snack"], -22); m.put(g("e1", "it's"), sfx.pop(-14)); m.put(GRILL, sfx.thump(.25, -14)); wh(S["end"]); m.put(LAST, sfx.impact(.4, db=-12)); roar(LAST, DUR, -17)
