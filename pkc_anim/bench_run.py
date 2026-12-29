"""Shared by the bench reels: clock, camera moves, spark streams and the render loop.
A reel module has NAME, plan(t) -> dict(shot, cam, focus, sparks=[(point, direction, power)], at={name: point}, ...), build(B) and pose(set, plan).

    PKC_BENCH=brake_scream .venv/bin/python -I pkc_anim/bench_run.py [--part 0/1] [--times 0,1.5 --out /tmp/x --samples 8]"""
from __future__ import annotations
import argparse
import importlib
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); FPS = 24
sm = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(min(max((t - a) / (b - a), 0), 1))
lerp = lambda a, b, k: tuple(p + (q - p) * k for p, q in zip(a, b))
blend = lambda a, b, k: (lerp(a[0], b[0], k), lerp(a[1], b[1], k), a[2] + (b[2] - a[2]) * k)


class Clock:
    def __init__(self, take):
        with open(os.path.join(ROOT, f"cache/vo_gemini/Orus/fl_{take}/clock.json")) as f:
            self.raw = c = json.load(f)
        self.S, self.DUR = c["shots"], c["duration"]; self.P = {p["id"]: p["t"] for p in c["phrases"]}; self.names = n = list(self.S); self.END = {k: (self.S[n[i + 1]] if i + 1 < len(n) else self.DUR) for i, k in enumerate(n)}
        self.W = {(p["id"], w[0].lower().strip(".,?:!")): w[1] for p in reversed(c["phrases"]) for w in reversed(p["words"])}

    def shot(self, t):
        return [k for k in self.names if t >= self.S[k] - 1e-6][-1]


def shaken(cam, u, amp=.065):
    """A knock at u = 0 that dies away."""
    if u < 0:
        return cam
    s = amp * math.exp(-u * 7); return (cam[0][0] + s * math.sin(u * 70), cam[0][1], cam[0][2] + s * math.cos(u * 83)), cam[1], cam[2]


def main(R):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    from pkc_render import bench as B
    ap = argparse.ArgumentParser(); ap.add_argument("--part", default="0/1"); ap.add_argument("--times"); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--samples", type=int, default=16); ap.add_argument("--out", default=os.path.join(ROOT, f"renders/bench_{R.NAME}/frames")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    sc, cam = B.scene(a.samples, a.threads); B.workshop(); st = R.build(B); rnd = random.Random(3); hot = B.material("spark", "#FF9A2E", emit=22); sp = []
    for i in range(70):
        sp.append((B.lathe(f"s{i}", [(.002, -.5), (.006, -.1), (.006, .3), (.002, .5)], hot, n=6), rnd.random(), Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))), rnd.uniform(.16, .42), rnd.uniform(.6, 1.3)))
    i, k = map(int, a.part.split("/")); fr = [int(round(float(x) * FPS)) for x in a.times.split(",")] if a.times else range(i, int(round(R.DUR * FPS)), k)
    for f in fr:
        base = os.path.join(a.out, f"b_{f:04d}")
        if os.path.exists(base + ".png") and not a.times:
            continue
        t = f / FPS; q = R.plan(t); R.pose(st, q); B.aim(cam, *q["cam"], q.get("fstop", 2.6), focus=q["focus"]); src = q.get("sparks") or []
        for j, (o, ph, jit, life, sp0) in enumerate(sp):
            o.hide_render = True
            if src:
                pt, d, pw = src[j % len(src)]; u = ((t / life + ph) % 1) * life
                if ph * 7.3 % 1 < pw:
                    v = (Vector(d) * sp0 + jit * .16 * Vector(d).length); w = v + Vector((0, 0, -9 * u)); o.location = Vector(pt) + v * u + Vector((0, 0, -4.5 * u * u)); o.rotation_euler = w.to_track_quat("Y", "Z").to_euler(); o.scale = (1, .065 * w.length * (1 - u / life) + .015, 1); o.hide_render = False
        bpy.context.view_layer.update(); at = {}
        for nm, v in q.get("at", {}).items():
            c = world_to_camera_view(sc, cam, Vector(v)); at[nm] = [round(c.x * B.RES[0], 1), round((1 - c.y) * B.RES[1], 1)]
        sc.render.filepath = base + ".tmp.png"; bpy.ops.render.render(write_still=True)
        with open(base + ".json", "w") as h:
            json.dump(dict(t=t, shot=q["shot"], at=at), h)
        os.replace(base + ".tmp.png", base + ".png")


if __name__ == "__main__":
    main(importlib.import_module("pkc_anim.bench_" + os.environ["PKC_BENCH"]))
