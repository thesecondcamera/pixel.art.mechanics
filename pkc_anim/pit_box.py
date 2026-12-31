"""Reel "Stop it in the box!": a kart crosses the pit box, the viewer holds the screen to stop it. One pass is rendered at N even positions;
pkc_trailer/pit_box.py plays it at four speeds. Position MID is exactly in the box, and kart.png (its mask) gives the outline.

    .venv/bin/python -I pkc_anim/pit_box.py [--pos 0,30 | --part 0/2] [--threads 2] [--samples 10] [--scale .6667] [--out dir]"""
from __future__ import annotations
import argparse, math, os, sys, time
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC  # noqa: E402

N, MID, Y0, STEP, X = 61, 30, -52.0, .205, 6.8


def build():
    S = PC.build(); sc, cam, you, foe, lines = S
    for obs in lines.values():
        for o in obs:
            o.hide_render = True
    for o in bpy.data.objects:
        r = o
        while r.parent:
            r = r.parent
        if r == foe:
            o.hide_render = True
    w, c = PC.mat("box", "#FFD21F", .5, emit=.25), PC.mat("boxw", "#F4F4F0", .5); L, W = 2.05, 1.35                 # the pit box, painted on the track
    it = [(X + s * W, Y0, .006, .13, 2 * L + .13, .012, 0) for s in (-1, 1)] + [(X, Y0 + s * L, .006, 2 * W, .13, .012, 0) for s in (-1, 1)]
    it += [(X + s * (W + .5), Y0 + k * .82, .006, .5, .2, .012, 1) for s in (-1, 1) for k in range(-2, 3)]; PC.cubes("box", it, [w, c])
    ty = [(11.6, y, .22 + .42 * k, .84, .86, .4, (0, 1, 2)[i // 2 % 3], 0) for i, y in enumerate([Y0 - 9 + .9 * q for q in range(21)]) for k in range(3)]; PC.cubes("wall", ty, [PC.mat("tw0", "#141A38", .5), PC.mat("tw1", "#F2F2EC", .5), PC.mat("tw2", "#FF7A1C", .45)])
    for n in ("stand", "crowd"):                                                                           # the stand comes behind the box
        o = bpy.data.objects[n]; o.rotation_euler = (0, 0, -math.pi / 2); o.location = (-7.5, Y0, -.6)
    cam.location = (-2.1, Y0 + .35, 2.7); cam.rotation_euler = (Vector((X, Y0, .95)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 49; return S


def pose(S, i):
    from pkc_render.kart_factory import place, pose_wheels
    y = Y0 + (i - MID) * STEP; place(S[2], (X, y, 0), 0, pitch=0, roll=0); S[2].scale = (1.6,) * 3; pose_wheels(S[2], y, 0); bpy.context.view_layer.update()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pos"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=10); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out", default=os.path.join(ROOT, "renders/pit_box")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False
    r.use_persistent_data = True; r.resolution_x, r.resolution_y = int(1080 * a.scale), int(1920 * a.scale); r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = .1
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    i, n = map(int, a.part.split("/")); ps = [int(x) for x in a.pos.split(",")] if a.pos else [-1, *range(N)][i::n]
    if -1 in ps:                                                                                           # -1: the empty box, then the mask of the kart in it
        ps = [p for p in ps if p >= 0] + [-1]
    for p in ps:
        f = os.path.join(a.out, f"p_{p:03d}.jpg" if p >= 0 else "empty.jpg")
        if os.path.exists(f) and not a.pos:
            continue
        t0 = time.time(); pose(S, p if p >= 0 else 400); r.filepath = f; bpy.ops.render.render(write_still=True); print(f"[box] {p} {time.time() - t0:.1f}s", flush=True)
        if p < 0:
            pose(S, MID)
            for o in bpy.data.objects:
                q = o
                while q.parent:
                    q = q.parent
                if q != S[2] and o.type == "MESH":
                    o.hide_render = True
            r.resolution_x, r.resolution_y = 1080, 1920; r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.filepath = os.path.join(a.out, "kart.png"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
