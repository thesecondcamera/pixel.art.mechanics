"""Reel "Beat the lights!": four karts on the grid under a gantry; frame 0 is the wait, frames 1 to 40 the launch. Lamps are drawn after (pkc_trailer/start_lights.py).

    .venv/bin/python -I pkc_anim/start_lights.py [--frames 0,20 | --part 0/2] [--threads 2] [--samples 10] [--scale 1] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, sys, time
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402

N = 41; Y = -46; GRID = [(8.7, 2.6, 3, "red"), (5.0, 4.4, 4, "yellow"), (8.7, 7.2, 5, "green")]; LAMPS = [(6.8 + (i - 2) * 1.35, Y + 7, 4.75) for i in range(5)]


def build():
    from pkc_render.kart_factory import make_kart
    S = PC.build(); sc, cam, you, foe, lines = S
    for o in list(foe.children_recursive) + [foe] + [o for v in lines.values() for o in v]:
        o.hide_render = True
    foes = [make_kart(sc, n, "RIVAL", c) for _, _, n, c in GRID]; dark, white = PC.mat("gantry", "#171B2E", .5), PC.mat("gridw", "#F2F2EC", .5)
    PC.cubes("gantry", [(x, Y + 7.3, 2.8, .35, .35, 5.6, 0, 0) for x in (2.2, 11.4)] + [(6.8, Y + 7.3, 4.75, 9.4, .35, 1.7, 0, 0)], [dark])
    PC.cubes("slots", [b for x, y in [(6.8, 0)] + [(g[0], g[1]) for g in GRID] for b in ((x, Y + y + 1.25, .012, 1.7, .10, .02, 0, 0), (x - .85, Y + y + .85, .012, .10, .9, .02, 0, 0), (x + .85, Y + y + .85, .012, .10, .9, .02, 0, 0))], [white]); return sc, cam, you, foes


def pose(S, f):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foes = S; t = f / 30; go = lambda t, a: .5 * a * max(t, 0) ** 2                           # noqa: E731
    d = go(t - .10, 9.0); place(you, (6.8, Y + d, 0), 0, roll=.0); pose_wheels(you, d * 1.6, 0)
    for k, (x, y, _, _), dl, a in zip(foes, GRID, (.20, .13, .24), (8.0, 8.8, 8.4)):
        e = go(t - dl, a); place(k, (x, Y + y + e, 0), .03 * math.sin(t * 9 + x) * min(e, 1), roll=0); pose_wheels(k, e * 1.6, 0)
    cam.location = Vector((6.8, Y - 4.4 + d * .86, 2.05)); cam.rotation_euler = (Vector((6.8, Y + 7 + d, 1.95)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 27 - 3 * min(t, 1); bpy.context.view_layer.update()
    W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"lamps": [W(p) for p in LAMPS]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--frames"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/start_lights")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.05
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/"))
    for f in ([int(x) for x in a.frames.split(",")] if a.frames else range(i, N, n)):
        p = os.path.join(a.out, f"f_{f:03d}"); t0 = time.time(); j = pose(S, f); r.filepath = p + ".jpg"; full = f == 0 and not a.frames
        r.resolution_x, r.resolution_y, c.samples = (1080, 1920, 48) if full else (int(1080 * a.scale), int(1920 * a.scale), a.samples); bpy.ops.render.render(write_still=True); json.dump(j, open(p + ".json", "w")); print(f"[lights] {f} {time.time() - t0:.1f}s", flush=True)
