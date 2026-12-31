"""Reel "How late do you brake?": the kart rushes at the hairpin over a green, a yellow and a red zone, past the last line and into the gravel. One picture every STEP metres.

    .venv/bin/python -I pkc_anim/brake_late.py [--frames 0,60 | --part 0/2] [--threads 2] [--samples 10] [--scale 1] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402

STEP, Y0, LINE = .45, -38.0, -5.0; N = 112                                              # LINE: the nose past here is a crash
ZONES = [(-29, -20, "z_green", "#1FBF55"), (-20, -12, "z_yellow", "#FFC814"), (-12, LINE, "z_red", "#F0202C")]


def build():
    S = PC.build(); sc, cam, you, foe, lines = S
    for o in list(foe.children_recursive) + [foe] + [o for v in lines.values() for o in v]:
        o.hide_render = True
    for a, b, n, c in ZONES:                                                                               # zones as stripes, so the speed shows
        m = PC.mat(n, c, .5, emit=.35); PC.cubes(n, [(6.8, y + .6, .012, 7.2, .86, .02, 0, 0) for y in np.arange(a, b - .5, 1.25)], [m])
    PC.cubes("last", [(3.2 + .45 + .9 * i, LINE + .3 + .45 * r, .02, .9, .45, .03, (i + r) % 2, 0) for i in range(8) for r in (0, 1)], [PC.mat("lw", "#FFFFFF", .5), PC.mat("lb", "#0B0D14", .5)]); return sc, cam, you


def pose(S, f):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you = S; y = Y0 + STEP * f; late = max(y - 1.5, 0); place(you, (6.8, y, .01 * math.sin(f * 2.1) + (.10 if late > 1 else 0)), .02 * math.sin(f * .7) - .035 * late, roll=.02 * math.sin(f * 1.3) * (late > 0)); pose_wheels(you, y, 0)
    back = 3.7 + .45 * late; cam.location = Vector((6.8, y - back, 2.35 + .09 * late)); cam.rotation_euler = (Vector((6.8 - .10 * late, y + 6, .8)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25; bpy.context.view_layer.update(); q = world_to_camera_view(sc, cam, Vector((6.8, y, .8)))
    return {"left": LINE - (y + .95), "kart": [round(q.x, 5), round(1 - q.y, 5)]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--frames"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/brake_late")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.05
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/"))
    for f in ([int(x) for x in a.frames.split(",")] if a.frames else range(i, N, n)):
        p = os.path.join(a.out, f"f_{f:03d}"); t0 = time.time(); j = pose(S, f); r.filepath = p + ".jpg"; full = False
        r.resolution_x, r.resolution_y, c.samples = (1080, 1920, 48) if full else (int(1080 * a.scale), int(1920 * a.scale), a.samples); bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[brake] {f} {time.time() - t0:.1f}s", flush=True)
