"""Reel "When do you shift?": a race down the straight, the revs climb, the exhaust spits longer flames and then the engine blows. One picture a position.

    .venv/bin/python -I pkc_anim/shift_late.py [--frames 0,60 | --part 0/2] [--threads 2] [--samples 10] [--scale 1] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402

Y0, HIT, N, X = -88.0, 80, 112, 7.5                                                          # start, picture of the explosion, pictures, your lane
R = np.random.RandomState(5); BITS = [(R.uniform(-1, 1), R.uniform(-.7, .9), R.uniform(.7, 1.6), R.uniform(.10, .24), i % 4, R.uniform(-.5, .5)) for i in range(34)]; PUFF = [(R.uniform(-.5, .5), R.uniform(-.3, .5), R.uniform(.3, 1), R.uniform(.16, .36), R.uniform(0, 9)) for _ in range(64)]


def box(n, m, s=1):
    PC.cubes(n, [(0, 0, 0, s, s, s, 0, 0)], [m]); return [o for o in bpy.data.objects if o.name.startswith(n)][-1]


def build():
    S = PC.build(); sc, cam, you, foe, lines = S
    for o in [o for v in lines.values() for o in v]:
        o.hide_render = True
    hot = [PC.mat(f"fl{i}", c, .5, emit=e) for i, (c, e) in enumerate((("#FFE9A0", 6), ("#FFB020", 5), ("#FF5A14", 4)))]; grey = [PC.mat(f"sm{i}", c, .9) for i, c in enumerate(("#3A3C46", "#55586A", "#2A2B33"))]; steel = PC.mat("steel", "#B9C0CC", .3)
    flame = [(box(f"flame{s}{i}_", hot[i % 3]), s, i) for s in (-1, 1) for i in range(11)]; bits = [box(f"bit{i:02d}_", ([*hot[1:], steel, steel])[b[4]]) for i, b in enumerate(BITS)]; puff = [box(f"puff{i:02d}_", grey[i % 3] if i % 4 else hot[1 + i % 2]) for i in range(len(PUFF))]
    return sc, cam, you, foe, flame, bits, puff


def pose(S, f):
    """The revs climb up to HIT, then the engine lets go."""
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, flame, bits, puff = S; g = min(f, HIT); s = max(f - HIT, 0); r = g / HIT; y = Y0 + .30 * g + .0017 * g * g + .50 * s - .0075 * s * s; ry = y + 4.2 - 2.6 * r + .012 * s * s * 1.6; sh = .012 + .035 * r ** 2 if not s else .02
    place(you, (X + sh * math.sin(f * 2.3), y, abs(sh * .6 * math.sin(f * 3.7)) + (.30 * math.sin(math.pi * min(s / 11, 1)) if s else 0)), .02 * math.sin(f * .7) + .012 * s, .14 * math.sin(math.pi * min(s / 11, 1)) if s else 0, roll=sh * .8 * math.sin(f * 4.1)); pose_wheels(you, y, 0); place(foe, (4.7 + .05 * math.sin(f * .4), ry, 0), .01 * math.sin(f * .5)); pose_wheels(foe, ry, 0)
    for o, sd, i in flame:
        k = (.25 + 1.15 * r ** 2.2) * (1 - i / 12) * (.75 + .25 * math.sin(f * 5.3 + i * 2.1 + sd)); o.hide_render = s > 0; o.scale = (.17 * k,) * 3; o.location = (X + sd * .30, y - 1.08 - .085 * i * (.5 + 1.6 * r ** 2), .42 + .012 * i * r); o.rotation_euler = (f * .9 + i, i, f)
    t = s / 30
    for o, (vx, vy, vz, sz, _, sp) in zip(bits, BITS):
        o.hide_render = not s; o.location = (X + 3.2 * vx * t * 1.3, y - .7 + 2.2 * vy * t + .2, max(sz / 2, .6 + 5.2 * vz * t - 6.5 * t * t)); o.scale = (sz,) * 3; o.rotation_euler = (sp * s, .3 * s, sp * s)
    for o, (dx, dy, dz, sz, ph) in zip(puff, PUFF):
        q = min(t * 3.2, 1); o.hide_render = not s; o.location = (X + dx * (.5 + 1.7 * q), y - .8 + dy * (.5 + 2 * q) - .9 * t, .7 + dz * (.5 + 1.9 * q + .9 * t)); o.scale = (sz * (.35 + .95 * q),) * 3; o.rotation_euler = (ph, ph * 2, ph * 3)
    cam.location = Vector((6.75, y - 4.3 + .5 * r ** 2, 2.25)); cam.rotation_euler = (Vector((6.75, y + 4.6, .80)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 26 - 4 * r ** 2; bpy.context.view_layer.update(); q = world_to_camera_view(sc, cam, Vector((X, y, .8)))
    return {"left": (HIT - f) / HIT, "kart": [round(q.x, 5), round(1 - q.y, 5)]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--frames"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/shift_late")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.05
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/"))
    for f in ([int(x) for x in a.frames.split(",")] if a.frames else range(i, N, n)):
        p = os.path.join(a.out, f"f_{f:03d}"); t0 = time.time(); j = pose(S, f); r.filepath = p + ".jpg"; full = False
        r.resolution_x, r.resolution_y, c.samples = (1080, 1920, 48) if full else (int(1080 * a.scale), int(1920 * a.scale), a.samples); bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[shift] {f} {time.time() - t0:.1f}s", flush=True)
