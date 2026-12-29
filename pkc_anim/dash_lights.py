"""Plans and renderer of "5 dashboard lights" (config/dash_lights.yaml, clock from pkc_audio/dash_lights_cut.py).

    .venv/bin/python -I pkc_anim/dash_lights.py --part 0/2 --threads 2          # all frames, resumable
    .venv/bin/python -I pkc_anim/dash_lights.py --times 1.2,8.0 --out /tmp/x    # some stills
Writes <out>/f_00000.png and .json (where the parts are on the screen)."""
from __future__ import annotations
import argparse
import json
import math
import os
import random
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
W, H, FPS = 360, 640, 30
with open(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_dash_lights/clock.json")) as _f:
    CLOCK = json.load(_f)
S, DUR = CLOCK["shots"], CLOCK["duration"]; P = {p["id"]: p["t"] for p in CLOCK["phrases"]}
NAMES = list(S); END = {n: (S[NAMES[i + 1]] if i + 1 < len(NAMES) else DUR) for i, n in enumerate(NAMES)}
WORD = {(p["id"], w[0].lower().strip(".,?")): w[1] for p in reversed(CLOCK["phrases"]) for w in reversed(p["words"])}        # the first time a word is said
ENV = {"oil": "city", "heat": "desert", "battery": "snow", "engine": "tunnel", "tire": "coast", "end": "coast"}
CUTS = [("city", "oil"), ("desert", "heat"), ("snow", "battery"), ("tunnel", "engine"), ("coast", "tire")]            # five quick looks back
R0, R1 = S["recap"], P["f3"] - .12; CUT = (R1 - R0) / 5


def sm(t, a, b):
    k = min(max((t - a) / (b - a), 0), 1); return k * k * (3 - 2 * k)


def keys(t, ks):
    """ks: [(time, tuple)], smooth between them, with a slow drift that never stops."""
    if t <= ks[0][0]:
        return np.array(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b:
            return np.array(x, float) + (np.array(y, float) - np.array(x, float)) * sm(t, a, b)
    return np.array(ks[-1][1], float)


def travel(t, t0, v):
    """Distance covered since t0 with speed keys v = [(time, m/s)], straight between them."""
    ts = np.linspace(t0, max(t, t0 + 1e-6), 80); return float(np.trapezoid(np.interp(ts, *zip(*v)), ts)), float(np.interp(t, *zip(*v)))


def shot_at(t):
    n = [k for k in NAMES if t >= S[k] - 1e-6][-1]; return n


def plan(t):
    """Everything of one frame: env, pose of the car, camera, colours of the parts, particles."""
    n = shot_at(t); u = t - S[n]; p = dict(xray=0.0, brake=0.0, hazard=0.0, lamps=1.0); inner = {}; fx = []; blink = 1.0 if (t * 2.6) % 1 < .55 else 0.0; rev = t * 26; T = S[n]
    if n == "oil":
        v = [(T, 22), (P["a1b"], 22), (P["a1b"] + 1.0, 0), (99, 0)]; d, sp = travel(t, T, v); p.update(xray=.96 * sm(u, .10, .60), brake=float(P["a1b"] < t < P["a1b"] + 1.3), pitch=-.035 * sm(t, P["a1b"], P["a1b"] + .35) * (1 - sm(t, P["a1b"] + .95, P["a1b"] + 1.25)))
        hot = sm(t, P["a2"], WORD["a2", "grinding"]); cam = keys(t, [(T, (2.25, 5.3, 1.75, 0, .75, .72)), (P["a1b"], (2.1, 4.9, 1.6, 0, .8, .68)), (P["a2"] + .5, (2.35, 2.15, 1.05, .02, .93, .56)), (END[n], (2.15, 1.75, .92, .02, .93, .54))])
        rev = t * 26 if t < P["a2"] else P["a2"] * 26 + 26 * (t - P["a2"]) * (1 - .45 * sm(t, P["a2"], END[n])); p["shake"] = .012 * hot; p["wheel_ghost"] = ("fr", .9 * sm(t, P["a2"] - .2, P["a2"] + .3))
        inner = {"oil": ("#FF2A20", .5 + 1.0 * blink), "battery": ("#4A7CFF", .2, .95), **{f"piston{i}": (mix("#DDE8F5", "#FF5A1E", hot), .4 + 1.1 * hot) for i in range(4)}, "crank": (mix("#B8C8DC", "#FF7A2A", hot), .4 + .9 * hot)}
        fx = [("sparks", (0, .92, .40), sm(t, WORD["a2", "metal"], WORD["a2", "grinding"]), 0), ("smoke", (0, 1.0, .9), .9 * sm(u, 0, .1), sp)]
    elif n == "heat":
        v = [(T, 20), (P["b3"], 20), (P["b4"] + .75, 0), (99, 0)]; d, sp = travel(t, T, v); side = 2.55 * sm(t, P["b3"], P["b4"] + .5); off = sm(t, WORD["b4", "off"], WORD["b4", "off"] + .25); hot = sm(t, T + .3, WORD["b2", "overheating"]); close = sm(t, P["b5"] - .1, P["b5"] + .45)
        p.update(x=side, yaw=-.13 * math.sin(math.pi * sm(t, P["b3"], P["b4"] + .5)), xray=.96 * sm(u, .25, .8), brake=float(P["b3"] + .2 < t < P["b4"] + 1.0), hazard=blink * float(t > P["b3"]), lamps=1 - .85 * off); te = WORD["b4", "off"]; rev = min(t, te) * 26
        cam = keys(t, [(T, (-2.3, 5.4, 1.7, 0, .9, .74)), (P["b3"], (-1.95, 4.6, 1.5, 0, 1.0, .72)), (P["b4"] + .4, (-1.9, 5.6, 1.7, 0, .8, .8)), (P["b5"] + .5, (-1.45, 3.35, 1.42, -.05, 1.5, .78)), (END[n], (-1.30, 3.15, 1.36, -.05, 1.5, .80))]) + np.array([side, 0, 0, side, 0, 0])
        inner = {"radiator": (mix("#4FA8FF", "#FF3A1A", hot), .5 + .8 * hot), "head": (mix("#5F7FA8", "#FF5A2A", hot), .4 + .7 * hot), "block": (mix("#7FA0C8", "#FF8A3A", hot * .8), .4 + .5 * hot)}
        fx = [("steam", (-.30, 1.70, .82), hot, sp), ("geyser", (-.30, 1.70, .84), close, 0)]
    elif n == "battery":
        d, sp = travel(t, T, [(T, 19), (P["c4"], 19), (END[n], 6), (99, 6)]); dead = sm(t, P["c3"] + .1, WORD["c3", "stopped"] + .1); fade = sm(t, P["c4"], END[n] - .15); flick = 1.0 if fade < .15 else (.25 + .75 * (math.sin(t * 47) + math.sin(t * 31) > -.4))
        p.update(xray=.96 * sm(u, .25, .8), lamps=max((1 - .92 * fade) * flick, .04)); alt = t > P["c3"] - .15
        cam = keys(t, [(T, (2.35, 5.3, 1.7, .05, .85, .74)), (P["c2"] + .35, (2.0, 3.6, 1.55, .25, 1.05, .74)), (P["c3"] - .1, (1.9, 3.45, 1.5, .25, 1.05, .74)), (WORD["c3", "alternator"] + .35, (-1.7, 3.25, 1.35, -.18, 1.12, .66)), (P["c4"] - .1, (-1.65, 3.2, 1.3, -.18, 1.12, .66)), (P["c4"] + .9, (-2.1, 5.0, 1.55, 0, .8, .75)), (END[n], (-2.2, 5.3, 1.6, 0, .8, .75))])
        inner = {"battery": (mix("#4A7CFF", "#2BE07A", sm(t, P["c2"], P["c2"] + .4)) if not alt else mix("#2BE07A", "#FF3A2A", fade), .6 + .5 * sm(t, P["c2"], P["c2"] + .4)), "alternator": (mix("#FFB02E", "#FF2A20", dead), .6 + dead * (.2 + .8 * blink))}
        fx = [("beads", None, 1 - dead, 0)]
        p["alt_stop"] = dead
    elif n == "engine":
        st = P["d3"] + .35; d, sp = travel(t, T, [(T, 24), (st, 24), (P["d4"] + .3, 0), (99, 0)]); side = .62 * sm(t, st, P["d4"] + .2); mis = float(t > P["d3"]); cook = sm(t, WORD["d4", "misfiring"], WORD["d4", "cook"] + .25); beat = max(math.sin(rev * .5), 0) ** 6
        p.update(x=side, yaw=-.05 * math.sin(math.pi * sm(t, st, P["d4"] + .2)), hazard=blink * float(t > st), brake=float(st + .2 < t < P["d4"] + .5), xray=.96 * sm(t, P["d3"] - .1, P["d3"] + .5), shake=.022 * mis, wheel_ghost=("fl", .9 * sm(t, P["d4"] - .3, P["d4"] + .1)))
        cam = keys(t, [(T, (.9, -5.6, 1.95, -.05, .2, .85)), (P["d2"] + 1.2, (.3, -5.1, 1.8, -.05, .2, .85)), (P["d3"], (-.6, -5.0, 1.7, -.05, .2, .8)), (P["d3"] + .8, (-4.3, -1.6, 1.5, -.05, .3, .7)), (P["d4"] + .15, (-1.75, 1.75, 1.42, .02, .95, .62)), (WORD["d4", "and"], (-1.55, 1.6, 1.32, .02, .95, .62)), (WORD["d4", "cook"], (-2.7, .75, .80, .15, .02, .34)), (END[n], (-2.4, .60, .72, .18, -.05, .32))]) + np.array([side, 0, 0, side, 0, 0])
        inner = {"alternator": ("#FFB02E", .2, .94 * mis), "belt": ("#33405C", .2, .9 * mis), "piston2": (mix("#DDE8F5", "#FF8A1E", mis), .4 + mis * 2.2 * beat), "cat": (mix("#C9D3E0", "#FF6A1A", cook) if cook < .98 else mix("#FF5A12", "#FF9A2A", sm(t, WORD["d4", "cook"] + .25, END[n] - .3)), .4 + 1.1 * cook), "exhaust": (mix("#8FA2BC", "#FF7A2A", cook * .7), .4 + .7 * cook)}
        fx = [("flame", (.44, -2.10, .33), mis * beat, 0), ("heatdots", None, mis, 0), ("sparks", (0, 1.01, .74), .75 * float(P["d4"] < t < WORD["d4", "can"]), 0)]
    elif n == "tire":
        d, sp = travel(t, T, [(T, 14), (P["e3"], 14), (P["e3"] + .5, 16), (END[n], 33), (99, 33)]); k = sm(t, P["e2"] - .2, WORD["e2", "tires"] + .1); w = sm(t, P["e3"] + .35, END[n])
        p.update(flat="rl", flat_k=k, tyre_glow=(.12 + .38 * blink) * k, roll=-.028 * k + .018 * w * math.sin(t * 21), yaw=.05 * w * math.sin(t * 6.5), x=.22 * w * math.sin(t * 6.5 + 1))
        cam = keys(t, [(T, (-1.6, -5.8, 1.9, -.05, .1, .82)), (P["e2"] - .15, (-2.0, -5.4, 1.7, -.05, .0, .8)), (P["e2"] + .75, (-3.15, -3.35, .62, -.72, -1.05, .44)), (P["e3"], (-3.0, -3.2, .58, -.72, -1.05, .44)), (P["e3"] + .7, (-1.6, -5.6, 1.35, -.05, 0, .72)), (END[n], (-1.3, -6.0, 1.45, -.05, 0, .72))])
        fx = [("sparks", (-.8, -1.35, .03), w * .8, 1), ("dust", (-.8, -1.45, .06), .35 * k + .65 * w, sp)]
    elif n == "recap":
        if t < R1:
            i = min(int((t - R0) / CUT), 4); env, what = CUTS[i]; q = (t - R0) / CUT - i; d, sp = 40 * i + 22 * (t - R0), 22; s = 1 if i % 2 == 0 else -1; p.update(xray=.96 if what != "tire" else 0.0)
            if what == "tire":
                p.update(xray=0, flat="rl", flat_k=1, tyre_glow=.4, roll=-.028); cam = np.array((-3.5 + .3 * q, -4.6, .9, -.5, -.8, .5))
            elif what == "engine":
                cam = np.array((-4.2 + .3 * q, -.9, 1.3, .1, .05, .5)); inner = {"cat": ("#FF5A12", 1.4), "piston2": ("#FFB31E", 1.8)}
            else:
                cam = np.array((s * (2.2 - .25 * q), 4.6 - .3 * q, 1.65, 0, .85, .72)); inner = {"oil": {"oil": ("#FF2A20", 1.4)}, "heat": {"radiator": ("#FF3A1A", 1.3), "head": ("#FF5A2A", 1)}, "battery": {"battery": ("#FF3A2A", 1.1), "alternator": ("#FF2A20", 1.4)}}[what]
                fx = [("steam", (-.30, 1.70, .82), .9, 22)] if what == "heat" else []
            return dict(env=env, shot=n, pose=dict(p, dist=d, rev=rev), cam=cam, inner=inner, fx=fx, t=t)
        d, sp = travel(t, R1, [(R1, 22), (P["f4"], 22), (P["f4"] + .75, 0), (P["f5"], 0), (P["f5"] + .7, 12), (99, 14)]); p.update(brake=float(P["f4"] - .05 < t < P["f5"] - .1), pitch=.03 * sm(t, P["f4"], P["f4"] + .3) * (1 - sm(t, P["f4"] + .7, P["f4"] + 1)) * -1)
        cam = keys(t, [(R1, (-.9, -5.4, 1.9, -.05, .2, .95)), (P["f4"] + .4, (-.6, -4.9, 1.7, -.05, .2, .95)), (END[n], (.5, -5.9, 2.0, -.05, .2, .95))]); return dict(env="city", shot=n, pose=dict(p, dist=d + 200, rev=rev), cam=cam, inner={}, fx=[], t=t)
    else:                                                                                                   # everything is broken, and nobody cares
        d, sp = travel(t, T, [(T, 15), (99, 15)]); b2 = max(math.sin(rev * .5), 0) ** 6
        p.update(xray=.55, flat="fl", flat_k=1, tyre_glow=.4, roll=-.03 + .012 * math.sin(t * 17), bob=.015 * abs(math.sin(t * 13)), shake=.03, lamps=.35 + .65 * (math.sin(t * 40) > -.3), hazard=0, look=.35 * math.sin(t * 7.4), yaw=.03 * math.sin(t * 3), x=.12 * math.sin(t * 3 + 1))
        cam = keys(t, [(T, (-2.05, 4.9, 1.75, 0, .35, .85)), (DUR, (-2.35, 5.9, 1.95, 0, .25, .95))])
        inner = {"oil": ("#FF2A20", 1.4), "radiator": ("#FF3A1A", 1.3), "head": ("#FF5A2A", 1.1), "battery": ("#FF3A2A", 1.1), "alternator": ("#FF2A20", 1.4), "cat": ("#FF5A12", 1.4), "piston2": ("#FFB31E", 2 * b2 + .3)}
        fx = [("steam", (-.30, 1.70, .82), 1, sp), ("smoke", (.1, .9, .95), 1, sp), ("flame", (.44, -2.10, .33), b2, 0), ("sparks", (-.8, 1.15, .03), .8, 1)]
    return dict(env=ENV[n], shot=n, pose=dict(p, dist=d + {"end": 100}.get(n, 0), rev=rev), cam=cam, inner=inner, fx=fx, t=t)


def mix(a, b, k):
    from pkc_render.glass_car import hexlin
    x, y = (hexlin(v) if isinstance(v, str) else v for v in (a, b)); return tuple(i + (j - i) * k for i, j in zip(x, y))


class Stage:
    def __init__(self, env, samples, threads):
        import bpy
        from pkc_render import glass_car as G
        from pkc_render.night_roads import LOOK, Road
        bpy.ops.wm.read_factory_settings(use_empty=True); self.bpy, self.G = bpy, G; sc = self.sc = bpy.context.scene; self.road = Road(env); self.car = G.Car(); self.env = env
        sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.use_denoising = True; c.denoising_prefilter = "FAST"; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transparent_max_bounces = 14; c.sample_clamp_indirect = 4; c.seed = 3
        r = sc.render; r.resolution_x, r.resolution_y = W, H; r.use_persistent_data = True; r.threads_mode = "FIXED"; r.threads = threads; sc.view_settings.view_transform = "Standard"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 30
        self.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(self.cam); sc.camera = self.cam; self.cam.data.sensor_fit = "HORIZONTAL"; self.cam.data.lens = 36; self.cam.data.shift_y = .20; self.cam.data.clip_end = 600
        self.key = []
        for nm, col, e, size in (("key", "#FFF1DC", {"tunnel": 170, "snow": 150, "city": 170}.get(env, 120), 2.5), ("rim", {"city": "#FF6FD0", "snow": "#7FE0FF", "tunnel": "#FFB060", "desert": "#FF9A5A", "coast": "#FFB0C8"}[env], 160, 2.0)):
            l = bpy.data.lights.new(nm, "AREA"); l.color = G.hexlin(col); l.energy = e; l.size = size; o = bpy.data.objects.new(nm, l); sc.collection.objects.link(o); self.key.append(o)
        self.pool = {}; M = G.material
        self.mats = {"smoke": M("fx_smoke", "#4A4658", .9, emit=.10), "steam": M("fx_steam", "#F4F8FF", .9, emit=.55), "spark": M("fx_spark", "#FFC84A", .5, emit=14), "flame": M("fx_flame", "#FF7A1E", .5, emit=10), "flame2": M("fx_flame2", "#FFE27A", .5, emit=14), "bead": M("fx_bead", "#FFE45A", .4, emit=10), "dust": M("fx_dust", "#D8B8B0", .9, emit=.15)}
        self.used = {}

    def blob(self, kind, loc, size, rot=0.0, sharp=False):
        bpy = self.bpy; i = self.used.get(kind, 0); self.used[kind] = i + 1; pool = self.pool.setdefault(kind, [])
        if i >= len(pool):
            import bmesh
            if not pool:
                me = bpy.data.meshes.new(kind); bm = bmesh.new(); (bmesh.ops.create_cube(bm, size=1.6) if sharp else bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)); bm.to_mesh(me); bm.free(); me.materials.append(self.mats[kind])
            else:
                me = pool[0].data
            o = bpy.data.objects.new(f"{kind}{i}", me); self.sc.collection.objects.link(o); pool.append(o)
        o = pool[i]; o.hide_render = False; o.location = loc; o.scale = size if isinstance(size, tuple) else (size,) * 3; o.rotation_euler = (rot, rot * 1.7, rot * .6)

    def particles(self, pl):
        self.used = {}; t = pl["t"]; bx, by = pl["pose"].get("x", 0), pl["pose"].get("y", 0)
        for kind, at, k, sp in pl["fx"]:
            if k <= .01:
                continue
            if at is not None:
                ax, ay, az = at[0] + bx, at[1] + by, at[2]
            if kind in ("smoke", "steam", "dust"):
                n, life = {"smoke": (16, 1.5), "steam": (18, 1.2), "dust": (14, .7)}[kind]
                for i in range(n):
                    r = random.Random(i * 7 + len(kind)); a = ((t / life) + i / n) % 1; g = math.sin(math.pi * min(a * 1.15, 1)) ** .7; up = {"smoke": 1.3, "steam": 1.5, "dust": .35}[kind]
                    self.blob(kind, (ax + r.uniform(-.16, .16) * (1 + 2 * a), ay + r.uniform(-.1, .1) - min(sp, 14) * .16 * a * a * life - (.5 * a if kind == "dust" else 0), az + up * a ** .8), max((.045 + .17 * a) * g * k * r.uniform(.7, 1.2), .001), i)
            elif kind == "geyser":
                for i in range(34):
                    r = random.Random(i + 50); a = (t / .55 + i / 34) % 1; self.blob("steam", (ax + r.uniform(-.38, .38) * a ** 1.3, ay + r.uniform(-.3, .3) * a ** 1.3, az + 1.25 * a), max((.03 + .13 * a) * (1 - a ** 4) * k, .001), i)
            elif kind == "sparks":
                for i in range(26):
                    a = (t / .38 + i / 26) % 1; r = random.Random(i * 31 + int(t / .38 + i / 26)); q = r.uniform(0, 6.28); vx, vy, vz = math.cos(q) * r.uniform(.4, 1.3), math.sin(q) * r.uniform(.4, 1.3) - 3.0 * (sp > 0), r.uniform(.3, 1.6)
                    z = az + vz * a * .5 - 1.8 * (a * .5) ** 2 * 2
                    if r.random() < k and z > 0:
                        self.blob("spark", (ax + vx * a * .55, ay + vy * a * .55, z), .013 * (1.2 - a), i, True)
            elif kind == "flame":
                self.blob("flame", (ax, ay - .16 * k, az), (.07 * k + .001, .24 * k + .001, .07 * k + .001)); self.blob("flame2", (ax, ay - .08 * k, az), (.042 * k + .001, .15 * k + .001, .045 * k + .001))
            elif kind in ("beads", "heatdots"):
                pts = np.array(self.car.wire if kind == "beads" else self.car.exh + [(.22, -.42, .19), (.22, -1.35, .20), (.44, -1.50, .33), (.44, -2.03, .33)]); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]; m = 7 if kind == "beads" else 9
                for i in range(m):
                    s = ((t * .9 + i / m) % 1) * cum[-1]; self.blob("bead" if kind == "beads" else "flame", (*[float(np.interp(s, cum, pts[:, j])) + (bx if j == 0 else 0) for j in range(3)],), .036 * k if kind == "beads" else .052 * k)
        for kind, pool in self.pool.items():
            for o in pool[self.used.get(kind, 0):]:
                o.hide_render = True

    def frame(self, t, base):
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Vector
        pl = plan(t); ps = dict(pl["pose"]); alt = ps.pop("alt_stop", 0.0); d = ps["dist"]; ps["bob"] = ps.get("bob", 0) + .006 * math.sin(d * .9); self.car.pose(**ps); self.car.pulley.rotation_euler = (0, ps["rev"] * 1.6 * (1 - alt), 0); self.road.move(d, t)
        for k, v in self.G.INNER.items():
            self.car.set_inner(k, *pl["inner"].get(k, (v, .3, .72 if pl["inner"] and k != "belt" else 0.0)))
        for i in range(4):
            self.car.set_inner(f"piston{i}", *pl["inner"].get(f"piston{i}", (self.G.INNER["piston"], .4, .5 if "radiator" in pl["inner"] or "battery" in pl["inner"] else 0.0)))
        self.particles(pl); c = pl["cam"]; jit = np.array([math.sin(t * 5.1), math.sin(t * 4.3 + 1), math.sin(t * 6.2 + 2)]) * .008; pos = Vector(c[:3] + jit); tgt = Vector(c[3:]); self.cam.location = pos; self.cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler(); f = (tgt - pos).normalized(); side = f.cross(Vector((0, 0, 1)))
        for o, q in zip(self.key, (pos + side * 1.6 + Vector((0, 0, 1.4)), tgt + f * 3.0 - side * 1.8 + Vector((0, 0, 2.4)))):
            o.location = q; o.rotation_euler = (tgt - q).to_track_quat("-Z", "Y").to_euler()
        self.bpy.context.view_layer.update(); A = {"pan": (0, .92, .27), "pistons": (0, .92, .62), "radiator": (0, 1.73, .52), "cap": (-.30, 1.70, .82), "battery": (.52, 1.02, .82), "alternator": (-.34, 1.15, .66), "cat": self.car.cat_c, "cyl": (0, self.car.cyl_y[2], .64), "tyre": (-.86, -1.27, .22), "roof": (0, -.6, 1.5)}
        out = {}
        for k, v in A.items():
            q = world_to_camera_view(self.sc, self.cam, self.car.root.matrix_world @ Vector(v)); out[k] = [round(q.x * W, 1), round((1 - q.y) * H, 1)]
        self.sc.render.filepath = base + ".tmp.png"; self.bpy.ops.render.render(write_still=True); json.dump(dict(t=t, env=self.env, shot=pl["shot"], at=out), open(base + ".json", "w")); os.replace(base + ".tmp.png", base + ".png")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--times"); ap.add_argument("--range"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=12); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--step", type=int, default=1); ap.add_argument("--out", default=os.path.join(ROOT, "renders/dash_lights/frames")); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); N = int(round(DUR * FPS)); fr = [int(round(float(x) * FPS)) for x in a.times.split(",")] if a.times else list(range(0, N, a.step))
    if a.range:
        lo, hi = map(float, a.range.split(":")); fr = [f for f in fr if lo <= f / FPS < hi]
    i, k = map(int, a.part.split("/")); base = lambda f: os.path.join(a.out, f"f_{f:05d}"); envs = {}
    for f in fr[i::k]:
        if a.force or not os.path.exists(base(f) + ".png"):
            envs.setdefault(plan(f / FPS)["env"], []).append(f)
    for e, fs in envs.items():
        st = Stage(e, a.samples, a.threads)
        for f in fs:
            st.frame(f / FPS, base(f))
        print("[done]", e, len(fs), flush=True)


if __name__ == "__main__":
    main()
