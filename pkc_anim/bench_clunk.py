"""Look test on the bench: the pawl under load, then CLUNK. Four seconds, 24 fps.
    .venv/bin/python -I pkc_anim/bench_clunk.py --part 0/1 [--frames 40,41]"""
import argparse
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from pkc_render import bench as B  # noqa: E402

FPS, DUR, HIT = 24, 4.0, 1.75; OUT = os.path.join(ROOT, "renders/bench/frames")
sm = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(min(max((t - a) / (b - a), 0), 1))


def state(t):
    u = t - HIT
    if u < 0:
        k = sm(t, .2, HIT); w = math.sin(t * 61) * .012 * k; return dict(lift=-.02 * k + w * .5, spin=.045 * k + w)
    return dict(lift=1 - math.exp(-u * 9) * math.cos(u * 27) if u > .02 else .3, spin=.045 - .34 * (1 - math.exp(-u * 7) * math.cos(u * 15)))


def camera(t):
    a, b, c = ((-2.9, -5.6, 3.15), (-.10, -.3, 2.55), 47), ((-1.9, -4.3, 3.2), (.02, -.3, 2.75), 54), ((-2.3, -5.2, 3.05), (-.02, -.3, 2.62), 49); k = sm(t, 0, HIT); q = sm(t, HIT, HIT + .5); mix = lambda x, y, f: tuple(p + (r - p) * f for p, r in zip(x, y))
    pos, tgt, lens = mix(mix(a[0], b[0], k), c[0], q), mix(mix(a[1], b[1], k), c[1], q), (a[2] + (b[2] - a[2]) * k) * (1 - q) + c[2] * q; u = t - HIT; s = .07 * math.exp(-u * 7) if u >= 0 else 0
    return (pos[0] + s * math.sin(u * 70), pos[1], pos[2] + s * math.cos(u * 83)), tgt, lens


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--part", default="0/1"); ap.add_argument("--frames"); ap.add_argument("--threads", type=int, default=4); a = ap.parse_args(); os.makedirs(OUT, exist_ok=True)
    sc, cam = B.scene(20, a.threads); B.workshop(); p = B.Pawl(); random.seed(2); hot = B.material("spark", "#FF9A2E", emit=22); sp = []
    for i in range(46):
        o = B.lathe(f"s{i}", [(.002, -.5), (.006, -.1), (.006, .3), (.002, .5)], hot, n=6); an = random.uniform(-.5, 3.6); v = random.uniform(1.5, 5.5); sp.append((o, Vector((math.cos(an) * v, random.uniform(-3.5, -.4), math.sin(an) * v)), random.uniform(.18, .55)))
    n = int(DUR * FPS); i, k = map(int, a.part.split("/")); fr = [int(x) for x in a.frames.split(",")] if a.frames else range(i, n, k); contact = Vector((.12, -.42, 2.46))
    for f in fr:
        out = os.path.join(OUT, f"b_{f:04d}.png")
        if os.path.exists(out) and not a.frames:
            continue
        t = f / FPS; p.pose(**state(t)); B.aim(cam, *camera(t), 2.6, focus=(0, -.42, 2.45)); u = t - HIT
        for o, v, life in sp:
            on = 0 <= u < life; o.hide_render = not on
            if on:
                w = v + Vector((0, 0, -9 * u)); o.location = contact + v * (u + .012) + Vector((0, 0, -4.5 * u * u)); o.rotation_euler = w.to_track_quat("Y", "Z").to_euler(); L = .075 * w.length * (1 - u / life) + .02; o.scale = (1, L, 1)
        sc.render.filepath = out + ".tmp.png"; bpy.ops.render.render(write_still=True); os.replace(out + ".tmp.png", out)


if __name__ == "__main__":
    main()
