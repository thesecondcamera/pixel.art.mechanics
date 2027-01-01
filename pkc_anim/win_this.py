"""Reel "How do you win this?": final straight, one rival who covers each move. Every frame is rendered: nothing ever stands still. Lettering: pkc_trailer/win_this.py.

    .venv/bin/python -I pkc_anim/win_this.py [--frames 0,90 | --part 0/2] [--threads 2] [--samples 10] [--scale 1] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, sys, time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402
from pkc_anim.pass_choice import ss  # noqa: E402

N, V, Y0, END = 290, 10.2, -114.0, -6.0; GROW = {"A": (3.5, 4.7), "B": (4.75, 6.2), "C": (6.25, 8.5)}; CTA = 8.6
PTS = {"A": [(5.5, -6), (5.5, 1.5), (4.5, 6.5), (4.1, 13), (4.5, 30)], "B": [(8.1, -6), (8.1, 1.5), (9.1, 6.5), (9.5, 13), (9.1, 30)], "C": [(6.8, -6), (6.8, 2), (6.8, 12), (6.8, 30)]}      # seen from the kart: the lines travel with it
PC.LINES = {k: PC.spline(v) for k, v in PTS.items()}; PC.edge.__defaults__ = (-170.0, 72)


def build():
    S = PC.build(); sc = S[0]; dark, white, black = PC.mat("gantry", "#171B2E", .5), PC.mat("gw", "#F4F4EE", .5), PC.mat("gb", "#0B0D14", .5)
    PC.cubes("gantry", [(x, END + .3, 2.8, .35, .35, 5.6, 0, 0) for x in (2.2, 11.4)], [dark]); PC.cubes("banner", [(2.45 + .5 * i, END + .3, 4.6 + .5 * r, .5, .3, .5, (i + r) % 2, 0) for i in range(18) for r in range(3)], [white, black])
    PC.cubes("finish", [(3.2 + .45 + .9 * i, END + .45 * r, .012, .9, .45, .02, (i + r) % 2, 0) for i in range(8) for r in range(4)], [white, black]); return S


def cover(t):
    """Where the rival goes: always onto the line being talked about."""
    x = 6.8 + .45 * math.sin(t * 2.3)
    for k, to in (("A", 4.75), ("B", 8.9), ("C", 6.8)):
        a, b = GROW[k]; u = ss((t - a - .15) / .45) * (1 - ss((t - b + .1) / .4)); x += (to - x) * u
    return x


def pose(S, f):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines = S; t = f / 30; y = Y0 + V * t; bump = .008 * math.sin(t * 61); x = 6.8 + .16 * math.sin(t * 1.9); fx = cover(t); vx = (cover(t + .03) - cover(t - .03)) / .06; fy = y + 4.9 + .35 * math.sin(t * 1.3) - .8 * ss((t - 6.3) / 2)
    place(you, (x, y, abs(bump)), -.03 * math.cos(t * 1.9), roll=bump); place(foe, (fx, fy, 0), -math.atan2(vx, V) * 1.3, roll=-.02 * vx); pose_wheels(you, y, 0); pose_wheels(foe, fy, -vx * .05); foe.scale = (1.2,) * 3
    cam.location = Vector((6.8 + .10 * math.sin(t * 2), y - 3.6, 2.3 + .012 * math.sin(t * 47))); cam.rotation_euler = (Vector((6.8, y + 6, .8)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25; on = next((k for k, (a, b) in GROW.items() if a <= t < b + .05), None)
    for k, obs in lines.items():
        pw = 1.0 if on is None else (1.25 if k == on else .30); pw = pw if t < CTA else 1 + .3 * max(0, math.sin((t - CTA) * 2 * math.pi / 1.2 - "ABC".index(k) * 2.094))
        for o in obs:
            o.location.y = y; o["head"], o["tail"], o["flow"], o["power"] = float(PC.LINES[k][1][-1]), 0.0, t * 6.0, float(pw); o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"badge": {"A": W((5.5, y - 1.15, 0)), "B": W((8.1, y - 1.15, 0)), "C": W((6.8, y - 2.05, 0))}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--frames"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/win_this")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.05
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/"))
    for f in ([int(x) for x in a.frames.split(",")] if a.frames else range(i, N, n)):
        p = os.path.join(a.out, f"f_{f:03d}"); t0 = time.time(); j = pose(S, f); r.filepath = p + ".jpg"; full = False
        r.resolution_x, r.resolution_y, c.samples = (1080, 1920, 48) if full else (int(1080 * a.scale), int(1920 * a.scale), a.samples); bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[win] {f} {time.time() - t0:.1f}s", flush=True)
