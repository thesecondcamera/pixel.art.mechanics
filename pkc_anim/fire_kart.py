"""Plans and renderer of "Why does a kart spit fire?" (config/fire_kart.yaml, clock from pkc_audio/fire_kart_cut.py).

    .venv/bin/python -I pkc_anim/fire_kart.py --part 0/2 --threads 2          # all frames, resumable
    .venv/bin/python -I pkc_anim/fire_kart.py --times 0,8.0 --out /tmp/x      # some stills
The last frame leads into the first one: same camera, same flame, same place on the road. Writes f_00000.png and .json."""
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
with open(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_fire_kart/clock.json")) as _f:
    CLOCK = json.load(_f)
DUR = CLOCK["duration"]; P = {p["id"]: p["t"] for p in CLOCK["phrases"]}; E = {p["id"]: p["end"] for p in CLOCK["phrases"]}
WORD = {(p["id"], w[0].lower().strip(".,?")): w[1] for p in reversed(CLOCK["phrases"]) for w in reversed(p["words"])}
FZ, OPEN, BOOM = P["a2"] + .06, WORD["a3", "open"], WORD["d2", "boom"]; IGN, FIZ = WORD["b3", "lights"], WORD["c1", "fires"]; OFF = WORD["a1", "off"]; LIFT = WORD["b5", "lift"]
AT, K = (.40, -.05, .19), .62                                     # the engine on the kart
TAIL = (.40, AT[1] - 1.58 * K, AT[2] + .235 * K)
LIFE = .36


def sm(t, a, b):
    k = min(max((t - a) / (b - a), 0), 1); return k * k * (3 - 2 * k)


def keys(t, ks):
    if t <= ks[0][0]:
        return np.array(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b:
            return np.array(x, float) + (np.array(y, float) - np.array(x, float)) * sm(t, a, b)
    return np.array(ks[-1][1], float)


_T = np.linspace(0, DUR, 6001); _R = np.interp(_T, [0, FZ, FZ + .10, BOOM, BOOM + .10, DUR], [1, 1, .012, .012, 1, 1]); _C = np.r_[0, np.cumsum((_R[1:] + _R[:-1]) / 2 * np.diff(_T))]
world = lambda t: float(np.interp(t, _T, _C)) if t >= 0 else t   # noqa: E731   the time of the world: it nearly stops while the engine is open
RUN = 48.0 * round(24 * _C[-1] / 48)                               # a whole number of road tiles: the loop closes
POPS = [(-.075, 1.0), (.26, .75), (WORD["a1", "fire"] - .10, 1.2), (WORD["a1", "fire"] + .20, .8), (OFF - .02, 1.15), (FZ - .10, 1.2), (BOOM - .02, 1.75), (WORD["e1", "not"], .7), (WORD["e1", "power"], .95), (WORD["e2", "wasted"], 1.05), (WORD["e2", "fuel"], 1.0), (WORD["e3", "showing"], 1.0), (WORD["e3", "off"], 1.25)]
POPS += [(P["e4"] + .10 + .42 * i, (.9, 1.05)[i % 2]) for i in range(5)] + [(DUR - .075, 1.0), (BOOM + .42, 1.0), (P["f1"] + .02, .9), (P["f1"] + .40, 1.05)]
TH = [(P["a3"], 600), (E["b1"], 722), (E["b2"] + .10, 900), (IGN - .02, 1072), (WORD["b4", "bang"] - .05, 1094), (WORD["b4", "piston"] + .30, 1262), (P["b5"], 1285), (E["b5"], 1430), (P["b6"], 1446), (E["b7"] + .10, 1622), (FIZ, 1796), (P["c3"], 1812), (E["c3"] + .10, 1966), (WORD["c4", "fuel"], 1984), (E["c4"] + .1, 2090), (E["c5"], 2158), (BOOM, 2160)]
LEAD = [(WORD["c4", "fuel"] + .08, 0), (E["c4"], .20), (WORD["c5", "scorching"], .42), (E["c5"], .74), (WORD["d1", "meets"] + .1, .93), (BOOM, 1.06)]
theta = lambda t: float(keys(t, [(a, (b,)) for a, b in TH])[0]); lead = lambda t: float(keys(t, [(a, (b,)) for a, b in LEAD])[0])   # noqa: E731
HOOK = (1.45, -2.60, .73, .24, -.98, .42)
CAM = [(0, HOOK), (FZ, (1.50, -2.42, .62, .24, -1.02, .42)), (P["a3"], (2.15, -1.95, .62, .26, -.92, .40)), (OPEN + .25, (1.75, -.55, .60, .36, -.12, .37)), (P["b1"] + .1, (1.00, -.09, .40, .40, -.025, .32)), (P["b5"] - .1, (.98, -.06, .395, .40, -.025, .32)),
       (P["b6"], (1.02, .09, .41, .40, .065, .338)), (E["b7"], (1.00, .06, .405, .40, .045, .333)), (FIZ - .1, (.925, -.03, .39, .40, -.05, .325)), (E["c3"], (.91, -.05, .385, .40, -.05, .322)), (E["c4"], (.98, -.24, .41, .40, -.20, .325)), (E["c5"], (1.00, -.76, .43, .40, -.70, .31)), (E["d1"], (1.08, -1.12, .43, .40, -1.02, .335)), (BOOM - .04, (1.06, -1.12, .42, .40, -1.03, .335)),
       (BOOM + .16, (1.95, -2.80, .66, .28, -1.28, .46)), (P["e1"] + .1, (2.05, -2.90, .74, .28, -1.22, .44)), (P["e2"] + .2, (3.45, -3.95, 1.36, .32, -2.50, .50)), (E["e4"] - .25, (3.30, -4.10, 1.42, .32, -2.46, .50)), (DUR, HOOK)]


def plan(t):
    w = world(t); th = theta(t); op = sm(t, OPEN - .10, P["b1"] - .02) * (1 - sm(t, BOOM - .02, BOOM + .10)); paused = sm(t, P["a3"], P["a3"] + .5) * (1 - sm(t, BOOM - .03, BOOM + .05))
    thr = sm(t, WORD["a1", "when"] + .12, WORD["a1", "when"] + .32) * (1 - sm(t, OFF - .12, OFF + .02)) if t < P["a3"] else 1 - sm(t, LIFT - .05, LIFT + .22) if t < BOOM else 0.0     # every flame comes with the foot off the gas
    gas = ("#3FD8FF", 0.0, 1.0)
    if th >= 720 and t < IGN:
        gas = ("#3FD8FF", .05 + .16 * sm(th, 720, 900) + .22 * sm(th, 900, 1075), 1.0)
    elif IGN <= t < P["b6"]:
        q = sm(th, 1090, 1262); gas = (lerp("#FFF3B0", "#FF7A1E", q), .92 - .40 * q - .5 * sm(th, 1262, 1420), 3.2 - 2.2 * q)
    elif P["b6"] <= t < BOOM:
        gas = ("#3FD8FF", .035 * (1 - sm(th, 1990, 2100)), 1.0)
    heat = .25 + .30 * float(t < P["b6"]) + .75 * sm(t, WORD["c4", "leaves"], WORD["c5", "scorching"] + .2) * (1 - sm(t, BOOM + .3, BOOM + 1.5))
    k2 = float(np.interp(t, [0, P["e1"] + .1, P["e2"] + .25, WORD["e4", "same"] + .1, E["e4"] + .55, DUR], [-60, -11, -3.35, -3.35, -15, -60]))
    toast = sm(t, P["e2"] + .4, WORD["e3", "off"] + .2) + sm(t, P["e4"] + .4, WORD["e4", "exactly"])
    return dict(t=t, w=w, th=th, open=op, xray=paused * .985, back=.965 * sm(t, P["a3"] + .35, P["b1"]) * (1 - sm(t, BOOM - .05, BOOM + .02)), throttle=thr, gas=gas, heat=heat, dist=RUN * w / _C[-1], cam=keys(t, CAM), k2=k2, toast=toast, wheel=sm(t, P["a3"] + .1, P["a3"] + .55) * (1 - sm(t, BOOM, BOOM + .15)))


def lerp(a, b, k):
    from pkc_render.glass_car import hexlin
    x, y = hexlin(a), hexlin(b); return tuple(i + (j - i) * k for i, j in zip(x, y))


def glassify(m):
    """Adds to a material of the kart a switch from paint (0) to a rim-lit ghost (1)."""
    if "xray" in m.node_tree.nodes:
        return
    from pkc_render.glass_car import hexlin
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket
    v = N.new("ShaderNodeValue"); v.name = "xray"; v.outputs[0].default_value = 0; lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .35; p = N.new("ShaderNodeMath"); p.operation = "POWER"; p.inputs[1].default_value = 3.2; L.new(lw.outputs["Facing"], p.inputs[0]); s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY"; s.inputs[1].default_value = .30; L.new(p.outputs[0], s.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*hexlin("#4FB8FF"), 1); em.inputs[1].default_value = .8; g = N.new("ShaderNodeMixShader"); mx = N.new("ShaderNodeMixShader")
    L.new(s.outputs[0], g.inputs[0]); L.new(tr.outputs[0], g.inputs[1]); L.new(em.outputs[0], g.inputs[2]); L.new(v.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(g.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"


class Stage:
    def __init__(self, samples, threads):
        import bpy
        import bmesh
        from pkc_render import glass_car as G
        from pkc_render import kart_factory as F
        from pkc_render.cut_engine import Engine
        from pkc_render.night_roads import Road
        bpy.ops.wm.read_factory_settings(use_empty=True); self.bpy, self.G = bpy, G; sc = self.sc = bpy.context.scene; self.road = Road("circuit")
        self.kart = F.make_kart(sc, "1", "PIXEL.ART", "red"); self.kart2 = F.make_kart(sc, "2", "HUNGRY", "yellow"); self.part = lambda k, n: bpy.data.objects[f"KART.{k}.{n}"]
        body = self.part(1, "body"); slots = [(s.link, s.material) for s in body.material_slots]; body.data = body.data.copy(); bm = bmesh.new(); bm.from_mesh(body.data)                     # the right pod makes room for the engine
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if .285 < f.calc_center_median().x and -.30 < f.calc_center_median().y < .33 and f.calc_center_median().z < .42], context="FACES"); bm.to_mesh(body.data); bm.free()
        for s, (l, m) in zip(body.material_slots, slots):
            s.link = l; s.material = m
        self.paint = {s.material for k in (1, 2) for o in bpy.data.objects if o.name.startswith(f"KART.{k}.") and o.type == "MESH" for s in o.material_slots if s.material}
        for m in self.paint:
            glassify(m)
        self.eng = Engine(self.part(1, "chassis"), AT, K)
        sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.use_denoising = True; c.denoising_prefilter = "FAST"; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transparent_max_bounces = 20; c.sample_clamp_indirect = 4; c.seed = 3
        r = sc.render; r.resolution_x, r.resolution_y = W, H; r.use_persistent_data = True; r.threads_mode = "FIXED"; r.threads = threads; sc.view_settings.view_transform = "Standard"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 30
        self.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(self.cam); sc.camera = self.cam; self.cam.data.sensor_fit = "HORIZONTAL"; self.cam.data.lens = 36; self.cam.data.shift_y = .03; self.cam.data.clip_start = .03; self.cam.data.clip_end = 600
        self.lamp = {}
        for nm, col, size, kind in (("key", "#FFF1DC", 1.6, "AREA"), ("rim", "#5FB8FF", 2.0, "AREA"), ("fire", "#FF8A2A", .12, "POINT"), ("bang", "#FFD07A", .05, "POINT")):
            l = bpy.data.lights.new(nm, kind); l.color = G.hexlin(col); (setattr(l, "size", size) if kind == "AREA" else setattr(l, "shadow_soft_size", size)); o = bpy.data.objects.new(nm, l); sc.collection.objects.link(o); self.lamp[nm] = o
        M = G.material; self.mats = {"fire0": M("fx_fire0", (0, 0, 0), 1, emit=1.0, emit_color="#FF4A12"), "fire1": M("fx_fire1", (0, 0, 0), 1, emit=1.0, emit_color="#FFA01E"), "fire2": M("fx_fire2", (0, 0, 0), 1, emit=1.5, emit_color="#FFF0A0"), "air": M("fx_air", "#38DCFF", .4, emit=1.5), "fuel": M("fx_fuel", "#FFD21E", .3, emit=1.6), "burnt": M("fx_burnt", "#8A8FA8", .9, emit=.35), "spark": M("fx_spark", "#EAF6FF", .5, emit=12), "smoke": M("fx_smoke", "#55587A", .9, emit=.12)}; self.pool, self.used = {}, {}
        self._backdrop(); self._marshmallow()

    def _backdrop(self):
        """A blueprint sheet that comes down behind the engine and leaves the world in the dark."""
        bpy, G = self.bpy, self.G; self.sheet = []
        for nm, col in (("sheet", "#0C1440"), ("grid", "#23337C")):
            m = bpy.data.materials.new("fx_" + nm); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); mx = N.new("ShaderNodeMixShader"); mx.name = "mix"; tr = N.new("ShaderNodeBsdfTransparent"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*G.hexlin(col), 1); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); m.cycles.emission_sampling = "NONE"; self.sheet.append(m)
        me = G.Mesh().quad((.265, -6, -.02), (.265, 5, -.02), (.265, 5, 4), (.265, -6, 4), self.sheet[0])
        for i in range(90):
            y = -5.5 + .115 * i; me.quad((.267, y, 0), (.267, y + .0035, 0), (.267, y + .0035, 4), (.267, y, 4), self.sheet[1])
        for i in range(30):
            z = .02 + .115 * i; me.quad((.267, -6, z), (.267, 5, z), (.267, 5, z + .0035), (.267, -6, z + .0035), self.sheet[1])
        self.back = me.build("backdrop"); self.back.visible_diffuse = self.back.visible_glossy = self.back.visible_shadow = False

    def _marshmallow(self):
        G = self.G; self.mm = G.material("mallow", "#FFF8EA", .8, emit=.25); wood = G.material("stick", "#C08A4A", .8, emit=.1)
        a = (.18, .33, .60); b = (.17, 1.62, .42); self.stick = G.Mesh().tube(a, b, .012, wood, n=6).build("stick", parent=self.kart2); d = [(q - p) for p, q in zip(a, b)]; n = math.sqrt(sum(x * x for x in d)); d = [x / n for x in d]; p0 = [q - x * .19 for q, x in zip(b, d)]; self.mall = G.Mesh().tube(p0, [q + x * .02 for q, x in zip(b, d)], .105, self.mm, n=14).build("mallow", True, parent=self.kart2)

    def blob(self, kind, loc, size, rot=0.0):
        bpy = self.bpy; i = self.used.get(kind, 0); self.used[kind] = i + 1; pool = self.pool.setdefault(kind, [])
        if i >= len(pool):
            import bmesh
            if not pool:
                me = bpy.data.meshes.new(kind); bm = bmesh.new(); (bmesh.ops.create_cube(bm, size=1.5) if kind == "spark" else bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)); [setattr(f, "smooth", True) for f in bm.faces]; bm.to_mesh(me); bm.free(); me.materials.append(self.mats[kind])
            else:
                me = pool[0].data
            o = bpy.data.objects.new(f"{kind}{i}", me); self.sc.collection.objects.link(o); pool.append(o); o.visible_shadow = False
        o = pool[i]; o.hide_render = False; o.location = loc; o.scale = size if isinstance(size, tuple) else (size,) * 3; o.rotation_euler = (rot, rot * 1.7, rot * .6)

    def flames(self, pl):
        """Every pop: a jet that shoots out, lets go of the pipe and breaks up."""
        t, w = pl["t"], pl["w"]; e = 0.0; tip = TAIL
        if P["b1"] < t < BOOM - .03:
            return e, tip
        for j, (t0, p) in enumerate(POPS):
            age = w - world(t0)
            if not 0 <= age < LIFE:
                continue
            L = 1.0 * p * (1 - (1 - min(age / .11, 1)) ** 3); s0 = L * max(age - .15, 0) / (LIFE - .15) * .75; fade = 1 - max((age - .16) / (LIFE - .16), 0) ** 1.6; e = max(e, p * fade * min(age / .03, 1)); tip = (TAIL[0], TAIL[1] - (s0 + L) * .45, TAIL[2] + .06)
            eye = np.array(pl["cam"][:3]) - np.array(tip); eye = eye / np.linalg.norm(eye)
            for kind, n, R, reach, front in (("fire0", 34, .150, 1.0, 0), ("fire1", 26, .105, .80, .17), ("fire2", 18, .062, .58, .28)):
                for i in range(n):
                    q = random.Random(i * 13 + j * 101 + len(kind) * 7 + ord(kind[-1])); u = (i + .5) / n * reach; r = R * p ** .6 * math.sin(math.pi * min((u + .04) ** .62, 1)) ** .9 * fade; spread = R * (.25 + 1.1 * u) * p; f = int(w * 24); g = random.Random(i * 7 + f * 31 + j)
                    rr = max(r * g.uniform(.50, .98), .001); fr = front * p ** .6 * min(u * 6, 1) * fade; self.blob(kind, (TAIL[0] + q.uniform(-1, 1) * spread * .8 + eye[0] * fr, TAIL[1] - s0 - (L - s0) * u - .02 + eye[1] * fr * .4, TAIL[2] + (s0 + (L - s0) * u) * .10 + q.uniform(-.8, 1) * spread * .8 + .18 * max(age - .12, 0) + eye[2] * fr * .3), (rr * .85, rr * (1.5 + 1.2 * u), rr * .85), 0)
            for i in range(12):
                q = random.Random(i + j * 50); v = q.uniform(1.4, 4.2) * p; self.blob("spark", (TAIL[0] + q.uniform(-1, 1) * .9 * age * p, TAIL[1] - v * age, TAIL[2] + q.uniform(-.2, 1.5) * age - 2 * age * age), .011 * fade + .0005, i)
        return e, tip

    def dots(self, pl):
        """Air (cyan) and fuel (amber) in the pipes and in the cylinder, in the engine's own axes."""
        from pkc_render.cut_engine import CROWN, ROOF, along, piston_z
        t, th = pl["t"], pl["th"]; put = lambda k, p, s: self.blob(k, tuple(AT[i] + K * p[i] for i in range(3)), s * K)   # noqa: E731
        if not P["b1"] - .3 < t < BOOM:
            return
        top = piston_z(th) + CROWN; hin = self.eng.inp[::-1]; ex = self.eng.exp; one = t < P["b6"]; t0 = 720 if one else 1440

        def cyl(q):
            f = q.uniform(.12, .88); return np.array([q.uniform(-.065, .0) + .003 * math.sin(t * 9 + f * 20), q.uniform(-.068, .068) + .005 * math.sin(t * 7 + f * 40), top + .012 + f * max(ROOF - .034 - top, .008)])
        for kind, n in (("air", 22 if one else 3), ("fuel", 9 if one else 10)):
            for i in range(n):
                q = random.Random(i * 17 + (kind == "fuel") * 5 + one); d = (i + q.random() * .6) / n * .62; u = (th - t0 + 24) / 200; s = (u - d) / .38; tgt = cyl(q); s0 = 0.0 if kind == "air" else .52
                if s <= 0 or (one and t > IGN + .03):
                    continue
                side = np.array([-.012 + q.uniform(-.014, .008), 0, q.uniform(-.020, .020)]); p = along(hin, s0 + (1 - s0) * min(s / .72, 1)) + side * (1 - sm(s, .5, .75)); p = p + (tgt - p) * sm(s, .70, 1.0)
                if not one and s >= 1:                                                                    # it leaves without having burned
                    k = lead(t) - .030 * i - (.02 if kind == "air" else 0); m = sm(k, -.03, .02); p = tgt + (along(ex, max(k, 0)) + side * (1 + 1.2 * sm(k, .5, .7) * (1 - sm(k, .84, .9))) - tgt) * m
                    if k > 1:
                        p = along(ex, 1) + np.array([side[0], -(k - 1) * 3, side[2]])
                put(kind, p, .0150 if kind == "fuel" else .0115)
        if not one and t < E["c3"]:                                                                          # the air that waits behind the shut throttle
            for i in range(15):
                q = random.Random(i + 900); a = sm(t, LIFT, LIFT + .6 + i * .05); y = .455 + .012 * (i // 5) + .035 * (i // 5) + .006 * math.sin(t * 11 + i * 2.1); put("air", (-.012 + q.uniform(-.012, .006), .72 + (y - .72) * a, .470 + (-.028 + .014 * (i % 5)) + .003 * math.sin(t * 13 + i)), .0115)
        if one and th > 1262:                                                                                # the burnt gas goes out
            for i in range(16):
                q = random.Random(i + 300); k = (th - 1270) / 160 * .95 - .035 * i
                if k > 0 and k < 1:
                    put("burnt", along(ex, k) + np.array([-.012, 0, q.uniform(-.015, .015)]), .017)
        if t > E["c5"]:                                                                                      # fresh air at the end of the pipe
            for i in range(26):
                q = random.Random(i + 700); a = sm(t, WORD["d1", "it"] + .02 * i, BOOM); p0 = np.array([q.uniform(-.09, .10), -1.95 - q.random() * .35, .24 + q.uniform(-.34, .42)]); p1 = np.array([q.uniform(-.03, .03), -1.60 - q.random() * .14, .24 + q.uniform(-.06, .06)]); put("air", p0 + (p1 - p0) * a + .008 * np.array([0, math.sin(t * 6 + i), math.cos(t * 5 + i * 2)]), .0145)

    def sparks(self, pl):
        """The plug: once it lights the mixture, once it does not."""
        t = pl["t"]; on = 0.0
        for a, d in ((IGN - .05, .16), (FIZ, .55)):
            if a <= t < a + d:
                on = 1.0; f = int(t * 30)
                for i in range(9):
                    q = random.Random(f * 11 + i); r = q.uniform(.004, .045 if a > IGN else .06); b = q.uniform(0, 6.28); self.blob("spark", (AT[0] + .01, AT[1] + K * math.cos(b) * r, AT[2] + K * (.352 + math.sin(b) * r * .5)), .0055 * q.uniform(.5, 1.3), i)
        if IGN <= t < WORD["b4", "piston"]:                                                                 # the fire grows from the plug
            from pkc_render.cut_engine import CROWN, ROOF, piston_z
            top = piston_z(pl["th"]) + CROWN; h = max(ROOF - .02 - top, .012); g = sm(t, IGN, IGN + .3)
            for i in range(16):
                q = random.Random(i + int(t * 20) * 3); z = q.random(); self.blob(("fire1", "fire2")[i % 2], (AT[0] - .02 * K, AT[1] + K * q.uniform(-.062, .062) * g, AT[2] + K * (ROOF - .02 - h * z * g)), K * min(.030, h * .45) * q.uniform(.6, 1.1))
        if FIZ + .3 < t < P["c4"]:                                                                           # a sad little puff
            a = (t - FIZ - .3) / (P["c4"] - FIZ - .3)
            for i in range(3):
                self.blob("smoke", (AT[0] + .012, AT[1] + K * (-.012 + .012 * i), AT[2] + K * (.345 - .035 * a - .010 * i)), K * .014 * math.sin(math.pi * a) + .0003)
        return on

    def frame(self, t, base):
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Vector
        pl = plan(t); self.used = {}; d = pl["dist"]; w = pl["w"]; self.road.move(d, 0); ch = self.part(1, "chassis"); ch.location = (0, 0, .004 * math.sin(d * 1.4) * (1 - pl["xray"])); wob = sm(t, P["e3"], P["e3"] + .3) * (1 - sm(t, E["e4"] - .2, E["e4"] + .3)); self.kart.rotation_euler = (0, 0, .05 * wob * math.sin(t * 9)); self.kart.location = (.0, 0, 0)
        for k in (1, 2):
            for n in ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"):
                o = self.part(k, n); o.rotation_euler = (-(d if k == 1 else d + pl["k2"]) / .2, 0, 0); o["pkc_spin_blur"] = .8
        rr = self.part(1, "wheel_RR"); rr.location.x = .51 + 1.3 * pl["wheel"]; rr.hide_render = pl["wheel"] > .55; self.part(1, "wheel_FR").hide_render = pl["wheel"] > .9
        self.part(1, "helmet").rotation_euler = (0, .25 * wob * math.sin(t * 9), 0)
        for m in self.paint:
            m.node_tree.nodes["xray"].outputs[0].default_value = pl["xray"]
        far = pl["k2"] < -28 or t < P["e1"]
        for o in self.kart2.children_recursive:
            o.hide_render = far
        self.kart2.location = (.42, pl["k2"], 0); self.kart2.rotation_euler = (0, 0, .015 * math.sin(t * 5)); self.part(2, "helmet").rotation_euler = (-.12 * math.sin(t * 6), 0, 0)
        c = lerp("#FFF8EA", "#E89A3A", min(pl["toast"], 1)) if pl["toast"] <= 1 else lerp("#E89A3A", "#1C1420", pl["toast"] - 1); b = self.mm.node_tree.nodes["B"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Emission Color"].default_value = (*c, 1)
        self.eng.pose(pl["th"] if P["a3"] <= t < BOOM else w * 4000 % 720, pl["open"], pl["throttle"], pl["gas"], pl["heat"]); self.back.hide_render = pl["back"] < .01
        for m in self.sheet:
            m.node_tree.nodes["mix"].inputs[0].default_value = pl["back"]
        e, tip = self.flames(pl); self.dots(pl); on = self.sparks(pl)
        if pl["toast"] > 1.35 and not far:                                                                   # it has caught fire
            q = self.kart2.matrix_world @ Vector((-.02, 1.55, .37)) if False else Vector((.57, pl["k2"] + 1.53, .43))
            for i in range(9):
                r = random.Random(i + int(t * 20) * 5); a = (t * 2.6 + i / 9) % 1; self.blob(("fire0", "fire1", "fire2")[i % 3], (q.x + r.uniform(-.04, .04), q.y - .10 * a + r.uniform(-.05, .05), q.z + .06 + .24 * a), .055 * (1 - a) * min((pl["toast"] - 1.35) * 4, 1) + .001)
        for kind, pool in self.pool.items():
            for o in pool[self.used.get(kind, 0):]:
                o.hide_render = True
        cv = pl["cam"]; shake = .035 * math.exp(-max(t - BOOM, 0) / .16) * float(t >= BOOM) + .004 * (1 - pl["xray"]); per = 2 * math.pi / DUR; jit = np.array([math.sin(t * per * 31), math.sin(t * per * 23), math.sin(t * per * 37)]) * shake; pos = Vector(cv[:3] + jit); tgt = Vector(cv[3:]); self.cam.location = pos; self.cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler(); f = (tgt - pos).normalized(); side = f.cross(Vector((0, 0, 1))); z = (tgt - pos).length; near = pl["back"] / .9
        for n, q, en in (("key", pos + side * .8 * z + Vector((0, 0, .75 * z)), (26 * z * z / 2) * (1 - .35 * near)), ("rim", tgt + f * 1.8 - side * 1.5 + Vector((0, 0, 1.8)), 90 * (1 - near) + 6)):
            o = self.lamp[n]; o.location = q; o.data.energy = en; o.rotation_euler = (tgt - q).to_track_quat("-Z", "Y").to_euler()
        self.lamp["fire"].location = (tip[0] + .05, tip[1], tip[2] + .12); self.lamp["fire"].data.energy = 45 * e; g = float(IGN <= t < P["b5"]) * (1 - sm(t, IGN + .2, WORD["b4", "piston"])); self.lamp["bang"].location = (AT[0] + .12, AT[1], AT[2] + .22); self.lamp["bang"].data.energy = 1.6 * g + .25 * on
        self.bpy.context.view_layer.update(); L = lambda y, zz: Vector((AT[0], AT[1] + K * y, AT[2] + K * zz))   # noqa: E731
        A = {"throttle": L(.43, .47), "jet": L(.355, .42), "plug": L(0, .352), "cyl": L(0, .28), "in": L(.62, .47), "ex": L(-.047, .36), "pipe": L(-.74, .115), "tail": Vector(TAIL), "flame": Vector((TAIL[0], TAIL[1] - .35, TAIL[2] + .05)), "mallow": Vector((.57, pl["k2"] + 1.53, .43)), "helmet": Vector((.42, pl["k2"] - .34, 1.02))}; out = {}
        for k, v in A.items():
            q = world_to_camera_view(self.sc, self.cam, v); out[k] = [round(q.x * W, 1), round((1 - q.y) * H, 1)]
        self.sc.render.filepath = base + ".tmp.png"; self.bpy.ops.render.render(write_still=True); json.dump(dict(t=t, env="day" if pl["back"] < .45 else "cut", at=out, fire=round(e, 3), throttle=round(pl["throttle"], 3)), open(base + ".json", "w")); os.replace(base + ".tmp.png", base + ".png")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--times"); ap.add_argument("--range"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--step", type=int, default=1); ap.add_argument("--out", default=os.path.join(ROOT, "renders/fire_kart/frames")); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); n = int(round(DUR * FPS)); fr = [int(round(float(x) * FPS)) for x in a.times.split(",")] if a.times else list(range(0, n, a.step))
    if a.range:
        lo, hi = map(float, a.range.split(":")); fr = [f for f in fr if lo <= f / FPS < hi]
    i, k = map(int, a.part.split("/")); st = None
    for f in fr[i::k]:
        b = os.path.join(a.out, f"f_{f:05d}")
        if a.force or not os.path.exists(b + ".png"):
            st = st or Stage(a.samples, a.threads); st.frame(f / FPS, b)
    print("[done]", flush=True)


if __name__ == "__main__":
    main()
