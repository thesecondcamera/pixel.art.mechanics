"""M1 kart test renders: personalised karts on the Monza pit straight, chase cameras at several
elevations, username readability measured in pixels at the internal (pixel-art) resolution.

Outputs (renders/tests/kart/):
  <shot>.png          internal resolution (360x640 by default), raw Cycles
  <shot>_x3.png       nearest-neighbour x3 -> 1080x1920
  <shot>_tags_x3.png  same + floating name tags (2D layer), for the shots that use tags
  readability.json    projected decal size and letter height (px) per kart/region/shot
  contact_sheet.png   overview

Env: PKC_SAMPLES (default 32), PKC_SHOTS (comma list of shot names), PKC_SUN_AZ (deg), PKC_W/PKC_H.
"""
from __future__ import annotations
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_render.coords import track_point_blender, track_heading_blender  # noqa: E402
from pkc_render.decal_text import info as decal_info  # noqa: E402
from pkc_render.kart_factory import (make_kart, palette, place, pose_wheels, template_info,  # noqa: E402
                                     yaw_from_heading)
from pkc_render.lighting import cycles_preset, golden_hour  # noqa: E402
from pkc_render.tags import draw_tags  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.join(ROOT, "renders/tests/kart")
track = np.load(os.path.join(ROOT, "data/track/track.npz"))
N = len(track["centre"])

# participant id, username, colour, number, station, lateral (+ = left of travel)
KARTS = [
    (1, "ab", "red", 7, 40, 2.6),
    (2, "pixel.art.mechanics", "cyan", 12, 34, -2.6),
    (3, "the.longest_username_ever_2026", "gold", 30, 28, 2.6),
]
# name, kart id, distance m, elevation deg, azimuth deg (0 = straight behind, + = kart's right), lens mm, target, tags
SHOTS = [
    *[(f"chase{el:02d}_k{k}", k, 3.2, el, 0, 35, "wing", None) for k in (1, 2, 3) for el in (15, 30, 45)],
    ("hero_rear34_k2", 2, 2.3, 18, 32, 40, "wing", None),
    ("wing_close_k3", 3, 1.9, 38, 0, 40, "wing", None),
    ("low_rear_k2", 2, 1.9, 6, 0, 32, "rear", None),
    ("wide_three", None, None, None, None, 30, None, "all"),
]


# ------------------------------------------------------------------------------------------ helpers
def ground_pose(sc, x, y, yaw):
    """Raycast the 4 wheel contact points onto the circuit -> (z, pitch, roll)."""
    dg = bpy.context.evaluated_depsgraph_get()
    c, s = math.cos(yaw), math.sin(yaw)
    pts = {}
    for name, (lx, ly) in {"FL": (-0.51, 0.5), "FR": (0.51, 0.5), "RL": (-0.51, -0.5), "RR": (0.51, -0.5)}.items():
        wx, wy = x + c * lx - s * ly, y + s * lx + c * ly
        hit, loc, *_ = sc.ray_cast(dg, Vector((wx, wy, 200.0)), Vector((0, 0, -1)))
        pts[name] = loc.z if hit else None
    zs = [v for v in pts.values() if v is not None]
    z = sum(zs) / len(zs)
    front = (pts["FL"] + pts["FR"]) / 2; rear = (pts["RL"] + pts["RR"]) / 2
    left = (pts["FL"] + pts["RL"]) / 2; right = (pts["FR"] + pts["RR"]) / 2
    pitch = math.atan2(front - rear, 1.0)          # nose up > 0 -> rotation about +X is nose up
    roll = math.atan2(left - right, 1.02)          # left side higher -> roll about +Y positive
    return z, pitch, roll


def decal_corners(body, region):
    """World-space corners of the decal rectangle: (bottom-left, bottom-right, top-left, top-right)
    in decal UV terms (u right, v up)."""
    me = body.data
    idx = next(i for i, m in enumerate(me.materials) if m and m.name.startswith(f"PKC_Decal_TEMPLATE_{region}"))
    vs = {v for p in me.polygons if p.material_index == idx for v in p.vertices}
    co = np.array([me.vertices[v].co[:] for v in vs])
    lo, hi = co.min(0), co.max(0)
    if region == "wing":
        z = float(np.median(co[:, 2]))
        local = [(lo[0], lo[1], z), (hi[0], lo[1], z), (lo[0], hi[1], z), (hi[0], hi[1], z)]
        normal = Vector((0, 0, 1))
    else:
        y = float(np.median(co[:, 1]))
        local = [(lo[0], y, lo[2]), (hi[0], y, lo[2]), (lo[0], y, hi[2]), (hi[0], y, hi[2])]
        normal = Vector((0, -1, 0))
    mw = body.matrix_world
    return [mw @ Vector(p) for p in local], (mw.to_3x3() @ normal).normalized()


def to_px(sc, cam, p):
    v = world_to_camera_view(sc, cam, p)
    W, H = sc.render.resolution_x, sc.render.resolution_y
    return np.array([v.x * W, (1 - v.y) * H]), v.z


def readability(sc, cam, kart_root):
    body = bpy.data.objects[f"{kart_root.name}.body"]
    user = kart_root["pkc_username"]
    res = {}
    info = template_info()
    for region, aspect in (("wing", info["decal_wing_aspect"]), ("rear", info["decal_rear_aspect"])):
        corners, n = decal_corners(body, region)
        centre = sum(corners, Vector()) / 4
        facing = n.dot((cam.matrix_world.translation - centre).normalized())
        px = [to_px(sc, cam, c)[0] for c in corners]
        bl, br, tl, tr = px
        h_px = float(np.linalg.norm((tl + tr) / 2 - (bl + br) / 2))
        w_px = float(np.linalg.norm((br + tr) / 2 - (bl + tl) / 2))
        di = decal_info(user, aspect)
        cap = di["cap_fraction"] * h_px
        res[region] = {
            "facing": round(facing, 3), "decal_px": [round(w_px, 1), round(h_px, 1)],
            "letter_height_px": round(cap, 2), "glyph_width_px": round(di["glyph_fraction"] * w_px, 2),
            "lines": len(di["lines"]),
            "readable": bool(facing > 0.15 and cap >= 5.0),
        }
    return res


def chase_camera(cam, root, target_local, dist, el, az, lens):
    bpy.context.view_layer.update()
    tgt = root.matrix_world @ Vector(target_local)
    yaw = root.rotation_euler.z
    el, az = math.radians(el), math.radians(az)
    off_local = Vector((math.sin(az) * math.cos(el) * dist, -math.cos(az) * math.cos(el) * dist, math.sin(el) * dist))
    cam.location = tgt + Matrix.Rotation(yaw, 3, "Z") @ off_local
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


KART_BOX = [(x, y, z) for x in (-0.64, 0.64) for y in (-0.91, 0.91) for z in (0.0, 1.05)]


def tag_list(sc, cam, roots):
    out = []
    for r in roots:
        a = bpy.data.objects[f"{r.name}.tag_anchor"].matrix_world.translation
        (x, y), depth = to_px(sc, cam, a)
        if depth <= 0 or not (0 <= x < sc.render.resolution_x and 0 <= y < sc.render.resolution_y):
            continue
        pts = np.array([to_px(sc, cam, r.matrix_world @ Vector(c))[0] for c in KART_BOX])
        out.append(dict(x=x, y=y, depth=depth, username=r["pkc_username"],
                        color_hex=palette()[r["pkc_color_key"]]["hex"], position=r["pkc_test_pos"],
                        kart_box=(*pts.min(0), *pts.max(0))))
    return out


# --------------------------------------------------------------------------------------------- main
def main():
    W, H = int(os.environ.get("PKC_W", 360)), int(os.environ.get("PKC_H", 640))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "data/blend/circuit.blend"))
    sc = bpy.context.scene
    golden_hour(sc, azimuth_deg=float(os.environ.get("PKC_SUN_AZ", 200.0)))
    cycles_preset(sc, w=W, h=H, samples=int(os.environ.get("PKC_SAMPLES", 32)))
    sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0     # crisp per-pixel area average
    cam = bpy.data.objects.get("PKC_Cam") or bpy.data.objects.new("PKC_Cam", bpy.data.cameras.new("PKC_Cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.data.clip_start = 0.05; cam.data.clip_end = 6000
    sc.camera = cam

    # poses first (raycasts must not hit karts)
    poses = {}
    for pid, user, colr, num, st, lat in KARTS:
        p = track_point_blender(track, st % N, lat)
        h = track_heading_blender(track, st % N)
        yaw = yaw_from_heading(h[0], h[1])
        z, pitch, roll = ground_pose(sc, p[0], p[1], yaw)
        poses[pid] = (Vector((p[0], p[1], z)), yaw, pitch, roll)
    roots = {}
    t = time.time()
    for i, (pid, user, colr, num, st, lat) in enumerate(KARTS):
        r = make_kart(sc, pid, user, colr, num)
        loc, yaw, pitch, roll = poses[pid]
        place(r, loc, yaw, pitch, roll)
        pose_wheels(r, distance=st * 0.37 + i, steer=math.radians((-4, 3, 0)[i]))
        r["pkc_test_pos"] = i + 1
        roots[pid] = r
    print(f"[kart] built {len(roots)} karts in {time.time() - t:.2f}s; pitch/roll deg:",
          {k: (round(math.degrees(v[2]), 2), round(math.degrees(v[3]), 2)) for k, v in poses.items()}, flush=True)

    targets = {"wing": (0.0, -0.70, 0.60), "rear": (0.0, -0.70, 0.32)}
    os.makedirs(OUT, exist_ok=True)
    only = set(filter(None, os.environ.get("PKC_SHOTS", "").split(",")))
    report = {}
    for name, k, dist, el, az, lens, tgt, tags in SHOTS:
        if only and name not in only:
            continue
        if k is not None:
            chase_camera(cam, roots[k], targets[tgt], dist, el, az, lens)
        else:   # wide: behind the pack, a little high
            p = Vector(track_point_blender(track, 14, 0.0, 2.6)); q = Vector(track_point_blender(track, 36, 0.0, 0.4))
            cam.location = p; cam.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
        bpy.context.view_layer.update()
        path = os.path.join(OUT, f"{name}.png")
        sc.render.filepath = path
        t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
        im = Image.open(path).convert("RGBA")
        im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(os.path.join(OUT, f"{name}_x3.png"))
        if tags:
            draw_tags(im, tag_list(sc, cam, roots.values())).resize((im.width * 3, im.height * 3), Image.NEAREST) \
                .save(os.path.join(OUT, f"{name}_tags_x3.png"))
        rd = {r["pkc_username"]: readability(sc, cam, r) for r in roots.values()} if k is None else \
            {roots[k]["pkc_username"]: readability(sc, cam, roots[k])}
        report[name] = {"render_s": round(dt, 1), "camera": [dist, el, az, lens], "karts": rd}
        print(f"[kart] {name}: {dt:.1f}s  " + "  ".join(
            f"{u[:12]}: wing {v['wing']['letter_height_px']}px rear {v['rear']['letter_height_px']}px"
            for u, v in rd.items()), flush=True)
    with open(os.path.join(OUT, "readability.json"), "w") as f:
        json.dump(report, f, indent=2)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "data/blend/test_karts.blend"), compress=True)


if __name__ == "__main__":
    main()
