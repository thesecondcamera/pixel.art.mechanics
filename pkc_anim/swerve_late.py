"""Reel "How late do you swerve?": you catch a slower rival, with a green, a yellow and a red zone behind him, until the contact. One picture every STEP metres.

    .venv/bin/python -I pkc_anim/swerve_late.py [--frames 0,60 | --part 0/2] [--threads 2] [--samples 10] [--scale 1] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402

STEP, CLOSE, Y0, HIT, N = .45, .17, -84.0, 80, 112; X = 6.8                              # metres a picture, metres gained on the rival, start, picture of the contact
ZONES = [(5.0, 9.0, "z_green", "#1FBF55"), (2.0, 5.0, "z_yellow", "#FFC814"), (0, 2.0, "z_red", "#F0202C")]                # metres behind the rival


def build():
    S = PC.build(); sc, cam, you, foe, lines = S; zone = []
    for o in [o for v in lines.values() for o in v]:
        o.hide_render = True
    for a, b, n, c in ZONES:                                                                               # stripes that travel with the rival
        m = PC.mat(n, c, .5, emit=.35); w = .5; k = round((b - a) / w); old = set(bpy.data.objects); PC.cubes(n, [(X, -(a + (i + .5) * (b - a) / k), .012, 3.3, .34, .02, 0, 0) for i in range(k)], [m]); zone += [o for o in bpy.data.objects if o not in old]
    return sc, cam, you, foe, zone


def pose(S, f):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, zone = S; s = max(f - HIT, 0); g = min(f, HIT); y = Y0 + STEP * g + .34 * s - .0045 * s * s; gap = CLOSE * (HIT - f); ry = Y0 + STEP * g + 1.9 + CLOSE * (HIT - g) + .46 * s - .004 * s * s; u = s / 26
    place(you, (X + .012 * math.sin(f * 2.1) - .02 * s, y, .25 * math.sin(math.pi * min(u, 1)) * (s > 0)), .015 * math.sin(f * .7) - .075 * s, -.22 * math.sin(math.pi * min(u, 1)) * (s > 0), roll=.02 * math.sin(f * 1.3) * (s > 0)); pose_wheels(you, y, 0)
    place(foe, (X + .05 * s, ry, max(0, 3.3 * 4 * u * (1 - u)) if s else 0), .09 * s, .27 * s, roll=.12 * s); pose_wheels(foe, ry, 0)
    for o in zone:
        o.location.y = ry - .95; o.hide_render = s > 0
    cy = y - .012 * s; cam.location = Vector((X + 2.0, cy - 3.8, 2.85)); cam.rotation_euler = (Vector((X + .05, cy + 3.6, .62 + .03 * s)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25; bpy.context.view_layer.update(); q = world_to_camera_view(sc, cam, Vector((X, y, .8)))
    return {"left": gap, "kart": [round(q.x, 5), round(1 - q.y, 5)]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--frames"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/swerve_late")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.05
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/"))
    for f in ([int(x) for x in a.frames.split(",")] if a.frames else range(i, N, n)):
        p = os.path.join(a.out, f"f_{f:03d}"); t0 = time.time(); j = pose(S, f); r.filepath = p + ".jpg"; full = False
        r.resolution_x, r.resolution_y, c.samples = (1080, 1920, 48) if full else (int(1080 * a.scale), int(1920 * a.scale), a.samples); bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[swerve] {f} {time.time() - t0:.1f}s", flush=True)
