"""M2 look-dev renders: kart and circuit shots under two golden-hour sun presets, with data passes,
then the pixel-art post-process and comparison sheets.

    .venv/bin/python pkc_render/lookdev.py               # render + post
    PKC_POST_ONLY=1 .venv/bin/python pkc_render/lookdev.py   # re-run the post on existing renders

Outputs: renders/lookdev/<preset>/<shot>.{png,exr,json}  (raw + passes)
         renders/lookdev/<preset>/<shot>_px.png           (pixel art, internal res)
         renders/lookdev/<preset>/<shot>_px_x3.png        (1080x1920)
         renders/lookdev/sheet_<preset>.png               (raw vs pixel art, all shots)
Env: PKC_SAMPLES (32), PKC_SHOTS, PKC_PRESETS, PKC_EEVEE=1 (time one Eevee frame of the first shot).
"""
from __future__ import annotations
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_render.coords import track_heading_blender, track_point_blender  # noqa: E402
from pkc_render.kart_factory import make_kart, palette, place, pose_wheels, yaw_from_heading  # noqa: E402
from pkc_render.lighting import cycles_preset, golden_hour  # noqa: E402
from pkc_render.passes import frame_meta, render_with_passes, setup_passes, tag_kart  # noqa: E402
from pkc_render.test_kart import KARTS, N, chase_camera, ground_pose, tag_list, track  # noqa: E402

OUT = os.path.join(ROOT, "renders/lookdev")

# name -> sun (elevation deg, azimuth deg, sun strength, sky strength)
PRESETS = {
    "front": (9.0, 15.0, 6.5, 0.30),     # sun behind the chase cameras on the pit straight: lit karts
    "back": (8.0, 200.0, 7.0, 0.30),     # sun ahead: rim light, glare, long shadows toward camera
}
# kart shots: (name, kart id, dist, elev, azim, lens, target)
KART_SHOTS = [
    ("hero_rear34", 2, 2.3, 18, 32, 40, "wing"),
    ("chase30", 2, 3.2, 30, 0, 35, "wing"),
    ("low_rear", 2, 1.9, 6, 0, 32, "rear"),
    ("wing_close_long", 3, 1.9, 38, 0, 40, "wing"),
]
# circuit shots: (name, station, lateral, height, look-at station, look-at height, lens)
CIRCUIT_SHOTS = [
    ("pit_straight", N - 35, 3.0, 0.9, 40, 0.5, 28),
    ("chicane_elevated", 530, -14.0, 7.0, 585, 0.0, 30),
    ("aerial_parabolica", 2430, -120.0, 70.0, 2560, 0.0, 24),
    ("lesmo_trees", 1060, 2.0, 1.6, 1095, 1.0, 26),
]
TARGETS = {"wing": (0.0, -0.70, 0.60), "rear": (0.0, -0.70, 0.32)}


def build_scene():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "data/blend/circuit.blend"))
    sc = bpy.context.scene
    cycles_preset(sc, w=360, h=640, samples=int(os.environ.get("PKC_SAMPLES", 32)))
    sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0
    cam = bpy.data.objects.get("PKC_Cam") or bpy.data.objects.new("PKC_Cam", bpy.data.cameras.new("PKC_Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.data.clip_start = 0.05; cam.data.clip_end = 6000
    sc.camera = cam
    golden_hour(sc)   # sun object must exist before the raycasts (it doesn't affect them)
    poses = {}
    for pid, user, colr, num, st, lat in KARTS:
        p = track_point_blender(track, st % N, lat)
        h = track_heading_blender(track, st % N)
        yaw = yaw_from_heading(h[0], h[1])
        z, pitch, roll = ground_pose(sc, p[0], p[1], yaw)
        poses[pid] = (Vector((p[0], p[1], z)), yaw, pitch, roll)
    roots = {}
    for i, (pid, user, colr, num, st, lat) in enumerate(KARTS):
        r = make_kart(sc, pid, user, colr, num)
        place(r, *poses[pid])
        pose_wheels(r, distance=st * 0.37 + i, steer=math.radians((-4, 3, 0)[i]))
        r["pkc_test_pos"] = i + 1
        roots[pid] = r
    setup_passes(sc)
    for r in roots.values():
        tag_kart(r)
    return sc, cam, roots


def aim_circuit(cam, st, lat, up, look_st, look_up, lens):
    p = Vector(track_point_blender(track, st % N, lat, up))
    q = Vector(track_point_blender(track, look_st % N, 0.0, look_up))
    cam.location = p
    cam.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def shots():
    for s in KART_SHOTS:
        yield s[0], ("kart", s)
    for s in CIRCUIT_SHOTS:
        yield s[0], ("circuit", s)
    yield "wide_three", ("wide", None)


def render_all():
    sc, cam, roots = build_scene()
    only = set(filter(None, os.environ.get("PKC_SHOTS", "").split(",")))
    presets = [p for p in os.environ.get("PKC_PRESETS", ",".join(PRESETS)).split(",") if p]
    timing = {}
    for pname in presets:
        el, az, ss, sk = PRESETS[pname]
        sun = golden_hour(sc, elevation_deg=el, azimuth_deg=az, sun_strength=ss, sky_strength=sk)
        for name, (kind, s) in shots():
            if only and name not in only:
                continue
            if kind == "kart":
                _, k, dist, elv, azm, lens, tgt = s
                chase_camera(cam, roots[k], TARGETS[tgt], dist, elv, azm, lens)
            elif kind == "circuit":
                aim_circuit(cam, *s[1:])
            else:
                p = Vector(track_point_blender(track, 14, 0.0, 2.6)); q = Vector(track_point_blender(track, 36, 0.0, 0.4))
                cam.location = p; cam.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 30
            bpy.context.view_layer.update()
            meta = frame_meta(sc, cam, sun, roots.values())
            if kind == "wide":
                meta["tags"] = tag_list(sc, cam, roots.values())
            base = os.path.join(OUT, pname, name)
            t = time.time()
            render_with_passes(sc, base, meta)
            timing[f"{pname}/{name}"] = round(time.time() - t, 1)
            print(f"[lookdev] {pname}/{name}: {timing[f'{pname}/{name}']}s", flush=True)
    if os.environ.get("PKC_EEVEE"):
        name, (kind, s) = next(iter(shots()))
        _, k, dist, elv, azm, lens, tgt = s
        chase_camera(cam, roots[k], TARGETS[tgt], dist, elv, azm, lens)
        sc.render.engine = "BLENDER_EEVEE"
        for i in range(2):   # first frame includes shader compilation
            t = time.time(); bpy.ops.render.render(); timing[f"eevee_{name}_run{i}"] = round(time.time() - t, 1)
            print(f"[lookdev] eevee run {i}: {timing[f'eevee_{name}_run{i}']}s", flush=True)
        bpy.data.images["Render Result"].save_render(os.path.join(OUT, f"eevee_{name}.png"), scene=sc)
        sc.render.engine = "CYCLES"
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "timing.json"), "w") as f:
        json.dump(timing, f, indent=1)


def post_all():
    from PIL import Image, ImageDraw, ImageFont
    from pkc_look.frames import load_frame
    from pkc_look.pixelart import graded_only, load_look, stylise, upscale
    from pkc_render.tags import draw_tags
    look = load_look()
    k = look["upscale"]
    font = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf"), 12)
    for pname in PRESETS:
        d = os.path.join(OUT, pname)
        if not os.path.isdir(d):
            continue
        tiles = []
        for name, _ in shots():
            base = os.path.join(d, name)
            if not os.path.exists(base + ".exr"):
                continue
            fr = load_frame(base)
            t = time.time()
            rgb, idx = stylise(fr["beauty"], fr["depth"], fr["obj"], fr["mat"], fr["glossy"], fr["meta"], look)
            dt = time.time() - t
            im = Image.fromarray(rgb)
            if "tags" in fr["meta"]:
                im = draw_tags(im.convert("RGBA"), fr["meta"]["tags"]).convert("RGB")
            im.save(base + "_px.png")
            Image.fromarray(upscale(np.asarray(im), k)).save(base + "_px_x3.png")
            raw = Image.open(base + ".png").convert("RGB")
            print(f"[post] {pname}/{name}: {dt:.2f}s, colours used: {len(np.unique(idx))}", flush=True)
            tiles.append((name, raw, Image.fromarray(graded_only(fr["beauty"], look)), im))
        if not tiles:
            continue
        W, H = tiles[0][1].size
        pad, lab = 8, 22
        sheet = Image.new("RGB", (pad + len(tiles) * (W + pad), lab + 2 * (H + pad) + pad), (11, 16, 48))
        dr = ImageDraw.Draw(sheet)
        for i, (name, raw, _g, px) in enumerate(tiles):
            x = pad + i * (W + pad)
            dr.text((x, 5), name.upper().replace("_", " ")[:22], font=font, fill=(255, 217, 59))
            sheet.paste(raw, (x, lab)); sheet.paste(px, (x, lab + H + pad))
        sheet.save(os.path.join(OUT, f"sheet_{pname}.png"))


if __name__ == "__main__":
    if not os.environ.get("PKC_POST_ONLY"):
        render_all()
    post_all()
