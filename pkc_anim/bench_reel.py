"""Plan of "Why does it go clunk?" in the bench look: same voice and clock as pkc_anim/park_clunk.py, 24 fps.

    .venv/bin/python -I pkc_anim/bench_reel.py --part 0/1            # all frames, resumable
    .venv/bin/python -I pkc_anim/bench_reel.py --times 0,1.0 --out /tmp/x"""
from __future__ import annotations
import argparse
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
with open(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_park_clunk/clock.json")) as _f:
    CLOCK = json.load(_f)
FPS = 24; S, DUR = CLOCK["shots"], CLOCK["duration"]; P = {p["id"]: p["t"] for p in CLOCK["phrases"]}; NAMES = list(S); END = {n: (S[NAMES[i + 1]] if i + 1 < len(NAMES) else DUR) for i, n in enumerate(NAMES)}
WORD = {(p["id"], w[0].lower().strip(".,?:!")): w[1] for p in reversed(CLOCK["phrases"]) for w in reversed(p["words"])}
HITS = [WORD["a1", "clunk"] + .06, WORD["d1", "clunk"] + .04]; DROP = WORD["b1", "drops"] + .16; SIDE = WORD["b1", "locks"] - .06; FALL = WORD["c1", "whole"] + .05; LAND = HITS[1] + .42; SETTLE = WORD["e1", "then"] - .08
sm = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(min(max((t - a) / (b - a), 0), 1)); START = ((-2.9, -6.0, 3.15), (.0, -.3, 2.42), 47); TIP = (.12, -.42, 2.46)


def blend(a, b, k):
    m = lambda x, y: tuple(p + (q - p) * k for p, q in zip(x, y)); return m(a[0], b[0]), m(a[1], b[1]), a[2] + (b[2] - a[2]) * k


def snap(u):
    """The hook jumps out (lift) and the gear, let go, kicks back (spin)."""
    return (1 - math.exp(-u * 9) * math.cos(u * 27) if u > .02 else .3), .045 - .34 * (1 - math.exp(-u * 7) * math.cos(u * 15))


def plan(t):
    n = [k for k in NAMES if t >= S[k] - 1e-6][-1]; T, e = S[n], END[n]; hold = lambda k: (-.02 * k + math.sin(t * 61) * .006 * k, .045 * k + math.sin(t * 61) * .010 * k); w = .22; clamp = 0.0; shake = 0.0; spark = None; focus = TIP
    if n == "ask":
        h = HITS[0]; u = t - h; lift, spin = hold(.55 + .45 * sm(t, 0, h)) if u < 0 else snap(u); spark = u; shake = max(u, 0); b = ((-1.9, -4.5, 3.25), (.05, -.3, 2.72), 52); c = ((-2.5, -5.6, 3.1), (.0, -.3, 2.50), 48)
        cam = blend(START, b, sm(t, 0, h)) if u < 0 else blend(b, c, sm(t, h, e))
    elif n == "drop" and t < SIDE:
        r = 1 - sm(t, T, DROP); lift = 1 - sm(t, DROP - .11, DROP) if t < DROP else -.0 + .10 * math.exp(-(t - DROP) * 11) * abs(math.sin((t - DROP) * 30)); spin = -2 * math.pi / 9 * 3 * r; w = None; spark = None; shake = (t - DROP) * 1.6 if t > DROP else 0
        cam = blend(((-1.2, -4.6, 4.0), (.0, -.3, 2.50), 46), ((-1.0, -3.7, 3.55), (.05, -.3, 2.62), 50), sm(t, T, DROP + .3)); focus = (.0, -.45, 2.5)
    elif n == "drop":
        k = math.exp(-(t - SIDE) * 5); lift = 0; spin = .05 * k * math.sin((t - SIDE) * 38); w = None; cam = blend(((-4.2, 6.3, 2.5), (-.05, 1.9, 2.0), 50), ((-3.6, 6.4, 2.4), (-.05, 1.9, 1.98), 52), (t - SIDE) / (e - SIDE)); focus = (-.4, 2.6, 1.6)
    elif n == "lean":
        k = 0 if t < FALL else 1; j = math.exp(-max(t - FALL, 0) * 6) * math.cos((t - FALL) * 26) * k; w = .22 + .34 * (1 - sm(t, T, FALL) ** 2) + .035 * j; lift, spin = hold(.1 + .9 * sm(t, FALL - .02, FALL + .1)); spin += .02 * j; shake = (t - FALL) * 2 if k else 0
        a = ((-2.4, -7.2, 2.0), (.05, -.6, 1.85), 47); b = ((-1.5, -4.1, 3.0), (.05, -.3, 2.72), 54); cam = blend(a, ((-2.3, -6.8, 2.0), (.05, -.6, 1.88), 47), sm(t, T, FALL)); cam = blend(cam, b, sm(t, WORD["c1", "leans"] - .1, WORD["c1", "leans"] + .6)); z = sm(t, WORD["c1", "leans"], WORD["c1", "leans"] + .5); focus = tuple(p + (q - p) * z for p, q in zip((.2, -1.3, 1.5), TIP))
    elif n == "snap":
        h = HITS[1]; u = t - h; lift, spin = hold(1 + .4 * sm(t, WORD["d1", "pull"], h)) if u < 0 else snap(u); f = min(max(u, 0) / (LAND - h), 1) ** 2; w = .22 * (1 - f); spin = spin if u < 0 else .045 + .235 ** -1 * .22 * f; shake = max(u, 0); spark = u
        b = ((1.35, -3.9, 2.75), (.08, -.3, 2.72), 54); cam = blend(((1.9, -4.9, 2.7), (.08, -.3, 2.60), 52), b, sm(t, T, h)); cam = blend(cam, ((1.7, -6.9, 2.5), (.05, -.5, 2.22), 45), sm(t, h + .1, LAND + .25))
        if t > LAND:
            shake = min(shake, (t - LAND) * 1.0 + .05)
    elif n == "fix" and t < SETTLE:
        clamp = sm(t, WORD["e1", "parking"] + .05, WORD["e1", "parking"] + .28); lift = 1; spin = .25 * (1 - clamp) * (T - t) * 2; w = None; cam = blend(((-4.7, 2.5, 3.0), (-.45, 1.40, 2.05), 47), ((-4.3, 2.4, 2.8), (-.5, 1.36, 1.98), 50), sm(t, T, SETTLE)); focus = (-1.0, 1.4, 1.6)
    elif n == "fix":
        clamp = 1; lift = 1 - sm(t, SETTLE + .12, SETTLE + .55); spin = 0; w = .22; cam = blend(((-1.7, -4.4, 3.3), (.05, -.3, 2.70), 52), ((-1.4, -4.0, 3.2), (.05, -.3, 2.72), 54), sm(t, SETTLE, e))
    else:
        k = sm(t, T, DUR); lift, spin = hold(.55 * k); cam = blend(((-3.6, -8.2, 3.3), (.1, -.3, 2.0), 45), START, sm(t, T, DUR - .06)); z = sm(t, T, DUR - .1); focus = tuple(p + (q - p) * z for p, q in zip((0, -.7, 1.8), TIP))
    if shake > 0:
        s = .065 * math.exp(-shake * 7); cam = ((cam[0][0] + s * math.sin(shake * 70), cam[0][1], cam[0][2] + s * math.cos(shake * 83)), cam[1], cam[2])
    side = (n == 'drop' and t >= SIDE) or (n == 'fix' and t < SETTLE); return dict(shot=n, side=side, lift=lift, spin=spin, weight=w, clamp=clamp, spark=spark, cam=cam, focus=focus)


def main():
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    from pkc_render import bench as B
    ap = argparse.ArgumentParser(); ap.add_argument("--part", default="0/1"); ap.add_argument("--times"); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--samples", type=int, default=20); ap.add_argument("--out", default=os.path.join(ROOT, "renders/bench_reel/frames")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    sc, cam = B.scene(a.samples, a.threads); B.workshop(); p = B.Pawl(); ld = B.Load(p); random.seed(2); hot = B.material("spark", "#FF9A2E", emit=22); sp = []
    for i in range(46):
        o = B.lathe(f"s{i}", [(.002, -.5), (.006, -.1), (.006, .3), (.002, .5)], hot, n=6); an = random.uniform(-.5, 3.6); v = random.uniform(1.5, 5.5); sp.append((o, Vector((math.cos(an) * v, random.uniform(-3.5, -.4), math.sin(an) * v)), random.uniform(.18, .55)))
    i, k = map(int, a.part.split("/")); fr = [int(round(float(x) * FPS)) for x in a.times.split(",")] if a.times else range(i, int(round(DUR * FPS)), k)
    for f in fr:
        base = os.path.join(a.out, f"b_{f:04d}")
        if os.path.exists(base + ".png") and not a.times:
            continue
        t = f / FPS; q = plan(t); p.pose(q["lift"], q["spin"]); ld.pose(q["spin"], q["weight"], q["clamp"], q["side"]); B.aim(cam, *q["cam"], 2.6, focus=q["focus"]); u = q["spark"]
        for o, v, life in sp:
            on = u is not None and 0 <= u < life; o.hide_render = not on
            if on:
                w = v + Vector((0, 0, -9 * u)); o.location = Vector(TIP) + v * (u + .012) + Vector((0, 0, -4.5 * u * u)); o.rotation_euler = w.to_track_quat("Y", "Z").to_euler(); o.scale = (1, .075 * w.length * (1 - u / life) + .02, 1)
        bpy.context.view_layer.update(); at = {}
        for nm, v in dict(pawl=(.18, -.45, 2.78), tip=TIP, wheel=(0, 2.6, 1.55), weight=(.24, -1.55, (q["weight"] or 0) + .35), pad=(-1.08, 1.25, 1.55)).items():
            c = world_to_camera_view(sc, cam, Vector(v)); at[nm] = [round(c.x * B.RES[0], 1), round((1 - c.y) * B.RES[1], 1)]
        sc.render.filepath = base + ".tmp.png"; bpy.ops.render.render(write_still=True)
        with open(base + ".json", "w") as h:
            json.dump(dict(t=t, shot=q["shot"], at=at), h)
        os.replace(base + ".tmp.png", base + ".png")


if __name__ == "__main__":
    main()
