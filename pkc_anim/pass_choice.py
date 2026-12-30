"""Reel "How do you pass?" (A, B or C): a hairpin built from code, two karts from the template, three glowing ways past.

    .venv/bin/python -I pkc_anim/pass_choice.py [--times 0,5 | --part 0/4] [--samples 12] [--scale 1.0] [--out dir]
Frames f_NNNN.jpg plus f_NNNN.json (screen position of the three line heads and of the karts), resumable."""
from __future__ import annotations
import argparse, json, math, os, random, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
FPS, DUR = 30, 10.5                                    # times follow the voice (config/pass_choice.yaml)
T_RISE, T_TOP, T_CTA = 2.25, 2.95, 8.05
GROW = {"A": (2.95, 4.15), "B": (4.45, 5.75), "C": (6.2, 7.7)}
COL = {"A": "#16D9FF", "B": "#FFC814", "C": "#FF2FA0"}
RI, RO = 2.8, 10.8                                    # hairpin: inner and outer edge, centre in the origin
PTS = {
    "A": [(5.9, -90), (5.9, -40), (5.9, -30), (5.6, -23), (4.3, -15), (3.6, -6), (3.6, 0), (2.4, 4.2), (-1.2, 7.4), (-5.6, 7.6), (-8.8, 3.6), (-9.9, -3), (-10.0, -10), (-10.0, -45)],
    "B": [(6.8, -90), (6.8, -40), (6.8, -30), (7.3, -23), (8.7, -15), (9.0, -6), (8.8, 1), (7.0, 5.7), (3.6, 8.4), (0, 9.2), (-3.6, 8.5), (-6.7, 5.8), (-7.9, 1), (-7.7, -6), (-7.5, -14), (-7.5, -45)],
    "C": [(7.7, -90), (7.7, -40), (7.7, -30), (8.4, -23), (10.0, -14), (10.1, -5), (9.4, 1.5), (6.6, 6.2), (2.6, 7.0), (-1.4, 5.2), (-3.6, 1.6), (-4.2, -4), (-4.6, -12), (-4.8, -45)],
}


def ss(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def spline(pts, step=.12):
    """Centripetal Catmull-Rom, resampled at even steps."""
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for p0, p1, p2, p3 in zip(P, P[1:], P[2:], P[3:]):
        t0 = 0; t1 = t0 + np.linalg.norm(p1 - p0) ** .5; t2 = t1 + np.linalg.norm(p2 - p1) ** .5; t3 = t2 + np.linalg.norm(p3 - p2) ** .5
        for t in np.linspace(t1, t2, 60, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3; out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out = np.array(out + [P[-2]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; s = np.arange(0, d[-1], step)
    return np.stack([np.interp(s, d, out[:, k]) for k in (0, 1)], 1), s


LINES = {k: spline(v) for k, v in PTS.items()}


def lin(h):
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]


def mat(name, color, rough=.8, noise=0.0, scale=3.0, bump=0.0, color2=None, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(color), 1); b.inputs["Roughness"].default_value = rough
    if color2:
        g = n.new("ShaderNodeNewGeometry"); z = n.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = scale; z.inputs["Detail"].default_value = 6; l.new(g.outputs["Position"], z.inputs["Vector"])
        r = n.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .35; r.inputs["From Max"].default_value = .65; l.new(z.outputs[0], r.inputs[0]); x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = (*lin(color), 1); x.inputs[7].default_value = (*lin(color2), 1); l.new(r.outputs[0], x.inputs[0]); l.new(x.outputs[2], b.inputs["Base Color"])
        if bump:
            f = n.new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value = 60; l.new(g.outputs["Position"], f.inputs["Vector"]); u = n.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .01; l.new(f.outputs[0], u.inputs["Height"]); l.new(u.outputs[0], b.inputs["Normal"])
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(color), 1); b.inputs["Emission Strength"].default_value = emit
    return m


def mesh(name, V, F, mats, idx=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); [me.materials.append(m) for m in mats]
    if idx is not None:
        me.polygons.foreach_set("material_index", idx)
    if uv is not None:
        lay = me.uv_layers.new(name="UV"); lay.data.foreach_set("uv", [c for f in F for v in f for c in uv[v]])
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def strip(name, L, R, z, mats, idx=None, uv=None):
    n = len(L); V = [(*p, z) for p in L] + [(*p, z) for p in R]; return mesh(name, V, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], mats, idx, uv)


CUBE = [(x, y, z) for z in (-.5, .5) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]; CF = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def cubes(name, items, mats):
    """items: (x, y, z, sx, sy, sz, material index[, yaw]) in one mesh."""
    V, F, I = [], [], []
    for it in items:
        x, y, z, sx, sy, sz, m = it[:7]; a = it[7] if len(it) > 7 else 0; c, s = math.cos(a), math.sin(a); o = len(V)
        V += [(x + p * sx * c - q * sy * s, y + p * sx * s + q * sy * c, z + r * sz) for p, q, r in CUBE]; F += [tuple(o + k for k in f) for f in CF]; I += [m] * 6
    return mesh(name, V, F, mats, I)


Y0 = -95.0                                           # where the straight begins (a longer one for other reels)


def edge(r, y0=None, n=72):
    """Edge of the track at distance r from the centre line of the hairpin: up one side, round, back down."""
    y0 = Y0 if y0 is None else y0
    return np.array([(r, y) for y in np.linspace(y0, 0, 96)] + [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.pi, n)[1:]] + [(-r, y) for y in np.linspace(0, y0, 96)[1:]])


def ribbon(k):
    P, s = LINES[k]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nrm = np.stack([-t[:, 1], t[:, 0]], 1); obs = []
    for kind, w, z in (("glow", 1.4, .010 + .003 * "ABC".index(k)), ("core", .36, .024 + .004 * "ABC".index(k))):
        uv = [(a, 0.0) for a in s] + [(a, 1.0) for a in s]; m = bpy.data.materials.new(f"L{k}{kind}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
        U = N("ShaderNodeUVMap"); U.uv_map = "UV"; X = N("ShaderNodeSeparateXYZ"); L(U.outputs[0], X.inputs[0])

        def f(op, a, b=0.0):
            q = N("ShaderNodeMath"); q.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    q.inputs[i].default_value = v
                else:
                    L(v, q.inputs[i])
            return q.outputs[0]

        def prop(p):
            q = N("ShaderNodeAttribute"); q.attribute_type = "OBJECT"; q.attribute_name = p; return q.outputs["Fac"]
        side = f("ABSOLUTE", f("SUBTRACT", X.outputs[1], .5)); on = f("MULTIPLY", f("LESS_THAN", X.outputs[0], prop("head")), f("GREATER_THAN", X.outputs[0], prop("tail"))); E = N("ShaderNodeEmission"); E.inputs[0].default_value = (*lin(COL[k]), 1)
        if kind == "core":
            chev = f("LESS_THAN", f("FRACT", f("ADD", f("DIVIDE", f("SUBTRACT", f("ADD", X.outputs[0], f("MULTIPLY", side, 1.3)), prop("flow")), 1.7), 100.0)), .36); mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(COL[k]), 1); mx.inputs[7].default_value = (1, 1, 1, 1); L(f("MULTIPLY", chev, .85), mx.inputs[0]); L(mx.outputs[2], E.inputs[0]); L(f("MULTIPLY", prop("power"), .95), E.inputs[1]); a = on
        else:
            L(f("MULTIPLY", prop("power"), 1.3), E.inputs[1]); a = f("MULTIPLY", on, f("MULTIPLY", f("POWER", f("SUBTRACT", 1.0, f("MULTIPLY", side, 2.0)), 2.2), .55))
        T = N("ShaderNodeBsdfTransparent"); M = N("ShaderNodeMixShader"); O = N("ShaderNodeOutputMaterial"); L(a, M.inputs[0]); L(T.outputs[0], M.inputs[1]); L(E.outputs[0], M.inputs[2]); L(M.outputs[0], O.inputs[0])
        o = strip(f"line{k}{kind}", P + nrm * w, P - nrm * w, z, [m], uv=uv); o.visible_shadow = False
        for p in ("head", "tail", "flow", "power"):
            o[p] = 1.0
        obs.append(o)
    return obs


def tree(rnd, x, y, s, M):
    """A tree of cubes: the page's pixels, in three dimensions."""
    it = [(x, y, .9 * s, .5 * s, .5 * s, 1.8 * s, 0)]; u = .62 * s
    for i in range(-3, 4):
        for j in range(-3, 4):
            for k in range(-2, 4):
                d = (i / 3.1) ** 2 + (j / 3.1) ** 2 + (k / 3.2) ** 2
                if d < 1 and d > .35 and rnd.random() < .93:
                    it.append((x + i * u, y + j * u, 3.3 * s + k * u, u * .98, u * .98, u * .98, 1 + min(3, max(0, int((k + 2) / 1.6 + rnd.random() * 1.2)))))
    return it


def build(karts=True, track=True):
    from pkc_render.kart_factory import make_kart
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rnd = random.Random(7)
    grass, grass2 = mat("grass", "#2F8A3C", .95, color2="#256F33", scale=.35), mat("grass2", "#3E9E45", .95, color2="#328A3D", scale=.35); asphalt = mat("asphalt", "#33363F", .62, color2="#23262E", scale=1.3, bump=.35); rubber = mat("rubber", "#17191F", .5)
    red, white, dark = mat("red", "#E8262E", .45), mat("white", "#F2F2EC", .5), mat("dark", "#141A38", .5); sand = mat("sand", "#D9A866", .95, color2="#C08F50", scale=2.5, bump=.6); cyan, orange = mat("cyan", "#19C8E8", .4), mat("orange", "#FF7A1C", .45)
    # ground: mown stripes, gravel outside the bend, asphalt, white lines, kerbs
    n = int((100 - Y0 + 45) / 4); V = [(x, Y0 - 45 + 4 * i, -.03) for i in range(n + 1) for x in (-160, 160)]; mesh("grass", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], [grass, grass2], [i % 2 for i in range(n)])
    a = np.linspace(-.15, math.pi + .15, 60); strip("sand", [(12.2 * math.cos(t), 12.2 * math.sin(t)) for t in a], [((16.5 + 2.4 * math.sin(t)) * math.cos(t), (16.5 + 2.4 * math.sin(t)) * math.sin(t)) for t in a], -.015, [sand])
    I, O = edge(RI), edge(RO); strip("track", O, I, 0, [asphalt]); [strip("wl", edge(r + .09), edge(r - .09), .004, [white]) for r in (RI + .3, RO - .3)]
    def kerb(r, w, a0, a1, y0):
        """Raised kerb, red and white blocks, along the bend and a little down the straights."""
        pts = [(r, y, 0) for y in np.arange(y0, 0, .8)] + [(r * math.cos(t), r * math.sin(t), t) for t in np.arange(a0, a1, .8 / r)] + [(-r, -y, math.pi) for y in np.arange(0, -y0, .8)]
        cubes("kerb", [(x, y, .02, w, .8, .09, i % 2, t) for i, (x, y, t) in enumerate(pts)], [red, white])
    kerb(RI - .3, .62, 0, math.pi, -4); kerb(RO + .35, .7, 0, math.pi, -9)
    # skid marks on the usual line
    sk, _ = spline([(8.6, -40), (8.6, -14), (7.8, -3), (4.8, 3.2), (0, 4.6), (-4.8, 3.2), (-7.8, -3), (-8.6, -14), (-8.6, -40)]); t = np.gradient(sk, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; q = np.stack([-t[:, 1], t[:, 0]], 1)
    for d in (-.55, .55):
        strip("skid", sk + q * (d + .09), sk + q * (d - .09), .006, [rubber])
    # tyre wall round the outside
    ty = []; R = 19.6
    for i, th in enumerate(np.arange(-.2, math.pi + .2, .9 / R)):
        x, y = R * math.cos(th), R * math.sin(th); [ty.append((x, y, .22 + .42 * k, .84, .86, .4, (0, 1, 2)[(i // 3) % 3], th)) for k in range(3)]
    cubes("tyres", ty, [dark, white, orange])
    # barriers along the straights with the page's colours
    cubes("rail", [(s * 15, y, .55, .25, 3.9, 1.1, (i + (s > 0)) % 3) for s in (-1, 1) for i, y in enumerate(np.arange(Y0 - 23, -5, 4.0))], [dark, cyan, white])
    # stand behind the bend, crowd of cubes
    st, cr = [], []; PAL = 7
    for r in range(8):
        st.append((0, 25 + 1.5 * r, .6 + .75 * r, 38, 1.5, 1.2 + .01 * r, 0))
        for c in range(46):
            if rnd.random() < .86:
                x = -18.4 + c * .82; y = 25 + 1.5 * r; z = 1.25 + .75 * r; cr += [(x, y, z + .3, .5, .4, .62, rnd.randrange(PAL)), (x, y, z + .8, .34, .34, .34, 7)]
    st += [(0, 38, 9.6, 41, 9, .35, 1)] + [(x, 38.5, 5, .35, .35, 9.4, 1) for x in (-19, -9.5, 0, 9.5, 19)]; cubes("stand", st, [mat("stand", "#46507A", .7), dark]); cubes("crowd", cr, [mat(f"c{i}", c, .7) for i, c in enumerate(("#E8333A", "#2F6BFF", "#FFD93B", "#F4F4F0", "#2FCB5A", "#FF8A1F", "#8B3CFF", "#D9A07A"))])
    # trees and hills
    M = [mat("trunk", "#6B4226", .9), mat("l0", "#1E6B38", .9), mat("l1", "#2C8A3F", .9), mat("l2", "#46A844", .9), mat("l3", "#7CC24A", .9)]; it = []
    for i in range(46):
        side = rnd.choice((-1, 1)); y = rnd.uniform(-60, 62); x = side * rnd.uniform(24 if y > 16 else 19, 62); it += tree(rnd, x, y, rnd.uniform(.85, 1.5), M)
    for x, y in ((-24, 20), (25, 19), (28, 12), (-27, 11), (21.5, -6), (22, -18), (-21, -2), (-22, -16), (0, -46), (0, -66)):
        it += tree(rnd, x, y, 1.05 if x else .45, M)
    for y in np.arange(-64, Y0 - 30, -9.0):                    # a longer straight needs more of them
        it += tree(rnd, rnd.uniform(18.5, 24), y, rnd.uniform(.9, 1.4), M) + tree(rnd, -rnd.uniform(18.5, 24), y + 4, rnd.uniform(.9, 1.4), M)
    cubes("trees", it, M)
    cubes("hills", [(x, 150 + rnd.uniform(-12, 12), 0, 24, 24, h, 0) for x, h in ((x, 14 + 12 * math.sin(x / 31) + rnd.uniform(0, 12)) for x in range(-210, 211, 22))], [mat("hill", "#6A4C93", 1)])
    # lights of the day: a low warm sun and a painted sky
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 4.6; s.color = (1, .83, .64); s.angle = .02; o = bpy.data.objects.new("sun", s); o.rotation_euler = Vector((.55, .62, -.62)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); x = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(tc.outputs["Generated"], x.inputs[0]); nt.links.new(x.outputs[2], r.inputs[0]); e = r.color_ramp.elements
    e[0].position, e[0].color = 0, (*lin("#FFB066"), 1); e[1].position, e[1].color = .55, (*lin("#2A3FA8"), 1)
    for p, c in ((.07, "#FF7F6E"), (.18, "#B95BA8"), (.33, "#5A4FC0")):
        k = e.new(p); k.color = (*lin(c), 1)
    nt.links.new(r.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = .85
    if not track:                                              # the same place without the circuit
        for o in [o for o in sc.objects if o.name.split(".")[0] in ("sand", "track", "wl", "kerb", "skid", "tyres", "rail")]:
            bpy.data.objects.remove(o)
    if not karts:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "HORIZONTAL"; cam.data.clip_end = 900; return sc, cam
    you = make_kart(sc, 1, "YOU", "blue"); foe = make_kart(sc, 2, "RIVAL", "red"); lines = {k: ribbon(k) for k in "ABC"}
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "HORIZONTAL"; cam.data.clip_end = 900
    return sc, cam, you, foe, lines


def ykart(t):
    """Distance along the straight: race speed, then slow motion once the camera is up."""
    v0, v1 = 9.6, .75; y = -45.6
    if t <= T_RISE:
        return y + v0 * t
    u = min(t, T_TOP) - T_RISE; d = T_TOP - T_RISE; y += v0 * T_RISE + v0 * u + (v1 - v0) * u * u / (2 * d); return y + max(t - T_TOP, 0) * v1


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines = S; y = ykart(t); wob = math.sin(t * 5.3) * .012 * (1 - ss((t - T_RISE) / .5)); bump = .006 * math.sin(t * 61) * (1 - ss((t - T_RISE) / .4))
    big = 1 + .45 * ss((t - T_RISE) / (T_TOP - T_RISE)); fy = y + 4.9 + .5 * math.sin(t * 1.1); fx = 6.6 + .25 * math.sin(t * 1.7) * (1 - ss((t - T_RISE) / .8))
    place(you, (6.8, y, .0 + abs(bump)), wob, roll=bump); place(foe, (fx, fy, 0), -.06 * math.cos(t * 1.7) * (1 - ss((t - T_RISE) / .8)), roll=-bump); pose_wheels(you, y, wob * 4); pose_wheels(foe, fy, 0)
    you.scale = foe.scale = (big,) * 3
    up = ss((t - T_RISE) / (T_TOP - T_RISE)); g = max(t - T_TOP, 0)
    c0, l0 = Vector((6.8 + .10 * math.sin(t * 2), y - 3.3 - .12 * t, 1.95)), Vector((6.1, y + 6, .75)); c1, l1 = Vector((5.0, -27 + .25 * g, 33 - .25 * g)), Vector((.5, -.6, 0))
    cam.location = c0.lerp(c1, up) + Vector((0, 0, 5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25 + (45 - 25) * up
    heads = {}
    for k, obs in lines.items():
        P, s = LINES[k]; cut = np.interp(-10.0, P[:len(P) // 2, 1], s[:len(P) // 2]); a, b = GROW[k]; h = cut + (s[-1] - cut) * ss((t - a) / (b - a)); on = [q for q in "ABC" if GROW[q][0] <= t < GROW[q][1] + .1]
        pw = 1.0 if not on else (1.25 if k in on else .55); pw = pw if t < T_CTA else 1 + .3 * max(0, math.sin((t - T_CTA) * 2 * math.pi / 1.5 - "ABC".index(k) * 2.094))
        for o in obs:
            o["head"], o["tail"], o["flow"], o["power"] = float(h), float(np.interp(y - 9, P[:len(P) // 2, 1], s[:len(P) // 2])) if t < T_RISE else 0.0, float(t * 4.0), float(pw); o.update_tag()
        i = min(int(np.searchsorted(s, h)), len(P) - 1); heads[k] = (P[i][0], P[i][1], .1)
    bpy.context.view_layer.update(); W = lambda p: [round(v, 5) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"t": t, "heads": {k: W(p) for k, p in heads.items()}, "you": W((6.8, y, 1.2)), "foe": W((fx, fy, 1.4)), "spots": {"A": W((3.1, 1.6, .1)), "B": W((-6.6, 6.3, .1)), "C": W((-4.2, -5, .1))}}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--times"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=12); ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/pass_choice")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transparent_max_bounces = 12; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.1
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/")); fr = [round(float(x) * FPS) for x in a.times.split(",")] if a.times else range(i, round(DUR * FPS), n)
    for f in fr:
        p = os.path.join(a.out, f"f_{f:04d}")
        if os.path.exists(p + ".json") and not a.times:
            continue
        t0 = time.time(); j = pose(S, f / FPS); r.filepath = p + ".jpg"; bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[pass] {f} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
