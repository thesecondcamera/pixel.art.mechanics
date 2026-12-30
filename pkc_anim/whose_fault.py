"""Reel "Whose fault?" (config/whose_fault.yaml): blue dives inside, red turns in, they touch; replay with both paths, A B or C.
The hairpin, karts and glowing lines come from pkc_anim/pass_choice.py.

    .venv/bin/python -I pkc_anim/whose_fault.py [--times 0,5 | --part 0/2] [--threads 2] [--samples 8] [--scale .6667] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, random, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402
from pkc_anim.pass_choice import ss  # noqa: E402

FPS, DUR = 30, 11.0; HIT, BACK, HOLD, CTA = 2.86, 3.95, 4.75, 9.24; SHOW = {"A": (5.02, 5.8), "B": (6.2, 7.0)}      # times follow the voice
BLUE = [(6.6, -60), (6.4, -34), (5.6, -22), (4.75, -13), (4.35, -6), (4.25, -.9), (4.6, 3.6), (2.6, 7.6), (-2.0, 8.8), (-6.4, 6.6), (-8.4, 0), (-8.6, -12), (-8.6, -45)]
RED = [(7.4, -60), (7.7, -34), (8.4, -22), (8.8, -13), (8.4, -5.5), (7.45, -1.7), (6.05, 1.0), (3.6, 3.3), (0, 4.3), (-3.8, 3.4), (-6.2, 0), (-7.6, -12), (-7.8, -45)]
PC.LINES = {"A": PC.spline(BLUE), "B": PC.spline(RED), "C": PC.spline(PC.PTS["C"])}; PC.COL = {"A": "#16A9FF", "B": "#FF2B2B", "C": "#FFC814"}
AT = {}
for _k, _y in (("A", -.9), ("B", 1.0)):                                       # where each kart is when they touch
    _p, _s = PC.LINES[_k]; AT[_k] = float(np.interp(_y, _p[:_p[:, 1].argmax(), 1], _s[:_p[:, 1].argmax()]))


def left(t):
    """Metres the blue kart still has to drive before the contact: race speed, then slow motion."""
    v0, v1, a, b = 10.5, 2.6, 1.75, 2.35
    if t >= b:
        return v1 * (HIT - t)
    r = v1 * (HIT - b); u = b - max(t, a); r += v1 * u + (v0 - v1) * u * u / (2 * (b - a)); return r + v0 * max(a - t, 0)


def on(k, s):
    P, d = PC.LINES[k]; f = lambda q: np.array([np.interp(q, d, P[:, i]) for i in (0, 1)]); p = f(s); h = f(s + .25) - f(s - .25); return p, math.atan2(-h[0], h[1])          # noqa: E731


def karts(tau):
    """Positions and yaw at story time tau (it runs backwards in the replay)."""
    r = max(left(min(tau, HIT)), 0); b, yb = on("A", AT["A"] - r); q, yr = on("B", AT["B"] - r * .95); zb = zr = 0.0; u = max(tau - HIT, 0) / (BACK - HIT)
    if u > 0:
        e = 1 - (1 - min(u, 1)) ** 2.2; b = b + np.array([-.55, 2.6]) * e; yb += -1.15 * e; q = q + np.array([.4, 6.6]) * e; yr += 6.6 * e; zr = .55 * math.sin(math.pi * min(u * 2.2, 1)); zb = .22 * math.sin(math.pi * min(u * 2.6, 1))
    return b, yb, zb, q, yr, zr


def story(t):
    if t <= BACK:
        return t
    if t < HOLD:
        return BACK + (HIT - BACK) * ss((t - BACK) / (HOLD - BACK))
    return HIT


def build():
    from pkc_render import kart_factory as K
    mk = K.make_kart; K.make_kart = lambda sc, i, n, c: mk(sc, i, {"YOU": "BLUE", "RIVAL": "RED"}[n], c); S = PC.build(); rnd = random.Random(5); bits = []; M = [PC.mat(f"bit{i}", c, .5) for i, c in enumerate(("#2F6BFF", "#E8333A", "#F2F2EC", "#17191F", "#FFC814"))]
    for o in S[4]["C"]:
        o.hide_render = True
    for i in range(44):
        s = rnd.uniform(.09, .26); bits.append((PC.cubes(f"bit{i}", [(0, 0, 0, s, s * rnd.uniform(.6, 1.4), s * .7, 0)], [M[i % 5]]), Vector((rnd.gauss(0, 2.3), rnd.gauss(1.6, 2.3), rnd.uniform(2.0, 6.0))), rnd.uniform(-9, 9)))
    smoke = bpy.data.materials.new("smoke"); smoke.use_nodes = True; smoke.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.75, .75, .78, 1); puffs = []
    for i in range(26):
        puffs.append((PC.cubes(f"puff{i}", [(0, 0, 0, 1, 1, 1, 0)], [smoke]), rnd.uniform(0, .75), rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), rnd.uniform(.3, .62), rnd.random() < .5))
    return (*S, bits, puffs)


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, blue, red, lines, bits, puffs = S; tau = story(t); b, yb, zb, q, yr, zr = karts(tau); up = ss((t - 1.55) / .85); big = 1 + .45 * up; r = left(min(tau, HIT)); shake = .010 * math.sin(t * 61) * (1 - up)
    place(blue, (*b, zb + abs(shake)), yb, roll=shake + .25 * math.sin(math.pi * min(max(tau - HIT, 0) * 2.6, 1))); place(red, (*q, zr), yr, roll=-shake - .4 * math.sin(math.pi * min(max(tau - HIT, 0) * 2.2, 1))); blue.scale = red.scale = (big,) * 3
    st = ss((tau - 1.9) / .7); pose_wheels(blue, 60 - r, -.20 * st); pose_wheels(red, 60 - r * .95, .45 * st)
    c = Vector((5.2, .1, .3)); u = tau - HIT
    for o, v, w in bits:
        o.hide_render = not 0 < u; o.location = c + v * max(u, 0) + Vector((0, 0, -9 * max(u, 0) ** 2)); o.location.z = max(o.location.z, .07); o.rotation_euler = (w * u, w * .7 * u, w * u)
    for o, t0, dx, dy, s, isred in puffs:                                                          # tyre smoke, as cubes
        a = u - t0; o.hide_render = not 0 < a < .62
        if not o.hide_render:
            kb = karts(HIT + t0); p = kb[3] if isred else kb[0]; o.location = (p[0] + dx, p[1] + dy, .25 + 1.5 * a); k = s * (.5 + 2.2 * a) * min(1, (.62 - a) / .25); o.scale = (k,) * 3; o.rotation_euler = (a, a * 2, dx)
    g = max(t - HOLD, 0) / (DUR - HOLD); y = on("A", AT["A"] - r)[0]
    c0 = Vector((y[0] + .7, y[1] - 4.0, 2.15)); l0 = Vector((y[0] + 1.0, y[1] + 6, .65)); c1 = Vector((5.4 + 2.6 * math.sin(g * 2.6 - .6) * (t > HOLD) + 0, -13.5, 17.5 + .9 * g)); l1 = Vector((4.4, 1.9, 0)) if t < HIT else Vector((4.4, 1.9 + .6 * ss((tau - HIT) * 1.5), 0))
    if t >= HOLD:
        c1.x = 5.4 + 2.6 * (math.sin(g * 2.6 - .6) - math.sin(-.6)) * .8
    kick = math.exp(-max(t - HIT, 0) * 6) * (t >= HIT) * .35; cam.location = c0.lerp(c1, up) + Vector((kick * math.sin(t * 70), kick * math.cos(t * 83), 2.5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25 + 21 * up + 6 * ss((t - HIT + .2) / .5)
    for k in "AB":
        P, s = PC.LINES[k]; a, e = SHOW[k]; h = AT[k] - 13 + 13.6 * ss((t - a) / (e - a)); hot = SHOW["A"][0] <= t < SHOW["B"][0] if k == "A" else SHOW["B"][0] <= t < 7.31; pw = 1.3 if hot else (.55 if t < 7.31 else 1 + .3 * max(0, math.sin((t - 7.31) * 4 - (k == "B") * math.pi)))
        for o in lines[k]:
            o["head"], o["tail"], o["flow"], o["power"] = float(h if t >= a else 0), float(AT[k] - 13), float(t * 3), float(pw); o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 5) for v in (lambda z: (z.x, 1 - z.y, z.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    P = lambda k: on(k, AT[k] - 6.5)[0]                                        # noqa: E731
    return {"t": t, "tau": tau, "blue": W((*b, 1.2 + zb)), "red": W((*q, 1.2 + zr)), "hit": W(tuple(c)), "A": W((*P("A"), .1)), "B": W((*P("B"), .1))}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--times"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/whose_fault")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transparent_max_bounces = 12; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.1
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/")); fr = [round(float(x) * FPS) for x in a.times.split(",")] if a.times else range(i, round(DUR * FPS), n)
    for f in fr:
        p = os.path.join(a.out, f"f_{f:04d}")
        if not a.times and (os.path.exists(p + ".json") or BACK * FPS < f < HOLD * FPS):                 # the replay reuses the crash frames, backwards (pkc_trailer/whose_fault.py)
            continue
        t0 = time.time(); j = pose(S, f / FPS); r.filepath = p + ".jpg"; bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[fault] {f} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
