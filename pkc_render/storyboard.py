"""Storyboard key frames for the trailer (config/trailer.yaml), rendered with the pixel-art look.

    .venv/bin/python -I pkc_render/storyboard.py            # all frames
    PKC_FRAMES=drop_air,cta_grid .venv/bin/python -I pkc_render/storyboard.py

Outputs renders/trailer/storyboard/<frame>.{png,exr,json} and <frame>_px.png (360x640 pixel art).
The json carries screen anchors (kart tags, the empty grid slot, the prize) for the 2D overlays.
Example drivers (hyphenated handles that cannot exist on Instagram) come from config/trailer.yaml.
"""
from __future__ import annotations
import math
import os
import sys
import time

import bpy
import bmesh
import numpy as np
import yaml
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_render.coords import track_pose_blender  # noqa: E402
from pkc_render.kart_factory import make_kart, place, pose_wheels, srgb_to_linear, yaw_from_heading  # noqa: E402
from pkc_render.lighting import cycles_preset, golden_hour  # noqa: E402
from pkc_render.lookdev import PRESETS  # noqa: E402
from pkc_render.passes import CLASS_INDEX, frame_meta, render_with_passes, setup_passes, tag_kart  # noqa: E402
from pkc_render.test_kart import chase_camera, ground_pose, track  # noqa: E402

OUT = os.path.join(ROOT, "renders/trailer/storyboard")
STEP = float(track["step"]); N = len(track["centre"]); LAP = STEP * N
with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
    CFG = yaml.safe_load(f)
DRIVERS = {i + 1: (u, c) for i, (u, c) in enumerate(CFG["demo_drivers"])}
VOID_LOOK = {"sky": {"enabled": False, "background": "#05060F"}, "fog": {"enabled": False},
             "grade": {"black_lift": 0.0, "exposure_ev": 0.0}}
TARGET = {"wing": (0.0, -0.70, 0.60), "rear": (0.0, -0.70, 0.32)}


def st(s):
    return int(round(s / STEP)) % N


def race_lat(s, extra=0.0):
    return float(track["race_offset"][st(s)]) + extra


def steer_at(s):
    return math.atan(float(track["curvature"][st(s)]) * 1.0)


def grid_slot(k):
    row, col = divmod(k, 2)
    return LAP - 12.0 - row * 8.0 - col * 4.0, (2.8 if col == 0 else -2.8)


def tp(s, lat=0.0, up=0.0):
    p, h = track_pose_blender(track, s % LAP, lat, up)
    return Vector(p), h


# --------------------------------------------------------------------------------------- frame list
# kart entry: (pid, s, lat, air m, pitch deg, yaw deg)
def grid_karts(n, skip=(), air=None):
    out = []
    for k in range(n):
        if k in skip:
            continue
        s, lat = grid_slot(k)
        h = (air or {}).get(k, 0.0)
        out.append((k + 1, s, lat, h, -9.0 if h else 0.0, (k * 37 % 11 - 5) * 1.5 if h else 0.0))
    return out


def frames():
    s0, lat0 = grid_slot(0)
    s29, lat29 = grid_slot(29)
    F = {}
    F["empty_straight"] = dict(preset="back", karts=[], cam=("look", tp(LAP - 70, 3.0, 0.9)[0], tp(80, 0.0, 0.5)[0], 28))
    F["reveal_aerial"] = dict(preset="back", karts=[], cam=("look", tp(2430 * STEP, -120.0, 70.0)[0], tp(2560 * STEP, 0, 0)[0], 24))
    F["drop_air"] = dict(preset="back", karts=[(1, s0, lat0, 3.4, -12.0, 4.0)],
                         cam=("look", tp(s0 - 8.5, 1.6, 0.9)[0], tp(s0, lat0, 2.3)[0], 26), anchors=["kart:1"])
    F["drop_wing"] = dict(preset="back", karts=[(1, s0, lat0, 0.0, 0.0, 0.0)],
                          cam=("chase", 1, "wing", 1.9, 36, 8, 40), anchors=["kart:1"])
    air = {22: 9.0, 23: 6.5, 24: 4.0, 25: 11.0, 26: 2.5, 27: 7.5, 28: 5.0}
    F["grid_rain"] = dict(preset="back", karts=grid_karts(29, air=air),
                          cam=("look", tp(grid_slot(28)[0] - 14, 0.0, 9.0)[0], tp(LAP - 55, 0.0, 0.0)[0], 24))
    F["cta_grid"] = dict(preset="back", karts=grid_karts(29), slot=29,
                         cam=("look", tp(s29 - 9.0, -1.6, 2.4)[0], tp(LAP - 40, 0.0, 0.5)[0], 28), anchors=["slot"])
    # race (s in metres along the lap)
    a = 420.0
    F["race_low"] = dict(preset="back", karts=[(3, a, race_lat(a, 1.0), 0, 0, 0), (2, a + 6, race_lat(a, -1.5), 0, 0, 0),
                                                (5, a + 12, race_lat(a, 2.2), 0, 0, 0), (8, a + 15, race_lat(a, -2.4), 0, 0, 0),
                                                (1, a + 21, race_lat(a, 0.5), 0, 0, 0), (10, a + 27, race_lat(a, -1.0), 0, 0, 0)],
                         cam=("local", 3, (-1.05, -2.6, 0.30), (0.55, 2.5, 0.42), 22), anchors=["kart:3", "kart:2", "kart:1"])
    b = 1200.0
    wl = float(track["width_left"][st(b)]); wrb = float(track["width_right"][st(b)])
    room_l, room_r = wl - race_lat(b), wrb + race_lat(b)
    side_lat = race_lat(b) + min(room_l - 1.0, 7.0) if room_l > room_r else race_lat(b) - min(room_r - 1.0, 7.0)
    F["race_side"] = dict(preset="back", karts=[(2, b, race_lat(b, 1.3), 0, 0, 0), (4, b + 0.9, race_lat(b, -1.3), 0, 0, 0),
                                                 (9, b - 9, race_lat(b, 0.2), 0, 0, 0)],
                          cam=("look", tp(b - 0.5, side_lat, 0.75)[0], tp(b + 0.4, race_lat(b), 0.40)[0], 45),
                          anchors=["kart:2", "kart:4"])
    c = 2050.0
    F["race_wheel"] = dict(preset="back", karts=[(7, c, race_lat(c), 0, 0, 0), (9, c + 10, race_lat(c, 1.0), 0, 0, 0),
                                                  (11, c + 17, race_lat(c, -0.8), 0, 0, 0)],
                           cam=("local", 7, (1.20, -1.30, 0.22), (0.15, 2.6, 0.22), 18))
    d = 3480.0
    F["race_onboard"] = dict(preset="back", karts=[(12, d, race_lat(d), 0, 0, 0), (6, d + 5.5, race_lat(d + 5.5, 0.4), 0, 0, 0),
                                                    (13, d + 11.5, race_lat(d + 11.5, -0.6), 0, 0, 0)],
                             cam=("local", 12, (0.0, -0.55, 1.25), (0.0, 6.0, 0.55), 24), anchors=["kart:6"])
    e = 520.0
    F["race_overtake"] = dict(preset="back", karts=[(1, e, race_lat(e, -0.6), 0, 0, -2.0), (3, e - 0.6, race_lat(e, 3.2), 0, 0, 4.0),
                                                     (14, e + 9, race_lat(e + 9), 0, 0, 0), (15, e + 15, race_lat(e + 15, 1.0), 0, 0, 0)],
                              cam=("look", tp(e - 9.0, race_lat(e, 1.3), 3.6)[0], tp(e + 7, race_lat(e, 1.3), 0.3)[0], 28),
                              anchors=["kart:1", "kart:3"])
    g = 4800.0
    wr = float(track["width_right"][st(g)])
    F["race_corner"] = dict(preset="back", karts=[(16 + i, g - 30 + i * 6.0, race_lat(g - 30 + i * 6.0, (i % 2) * 0.6 - 0.3), 0, 0, 0)
                                                   for i in range(6)],
                            cam=("look", tp(g - 44, race_lat(g - 44, -4.0), 6.0)[0], tp(g - 8, race_lat(g - 8), 0.3)[0], 35))
    F["hook_closeup"] = dict(void="kart")
    F["prize"] = dict(void="prize", anchors=["prize"])
    return F


# ------------------------------------------------------------------------------------------ helpers
def set_hidden(root, hidden):
    for o in [root] + list(root.children_recursive):
        o.hide_render = hidden


def aim(cam, loc, tgt, lens):
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def screen(sc, cam, p):
    v = world_to_camera_view(sc, cam, Vector(p))
    return [round(v.x * sc.render.resolution_x, 1), round((1 - v.y) * sc.render.resolution_y, 1), round(v.z, 2)]


def emission_mat(name, hexstr, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*srgb_to_linear(hexstr), 1)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def principled(name, hexstr, metallic=0.0, rough=0.4):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*srgb_to_linear(hexstr), 1)
    b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = rough
    return m


def mesh_object(name, bm, mat, pass_index, collection):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.pass_index = pass_index
    collection.objects.link(o)
    return o


def slot_glow(collection):
    """Glowing outline of the empty grid slot (cyan, emissive): 'your slot'."""
    bm = bmesh.new()
    for (x, y, sx, sy) in ((0, 1.15, 1.7, 0.08), (0, -1.15, 1.7, 0.08), (0.85, 0, 0.08, 2.38), (-0.85, 0, 0.08, 2.38)):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, 0.03), verts=r["verts"])
        bmesh.ops.translate(bm, vec=(x, y, 0.02), verts=r["verts"])
    return mesh_object("FX_SLOT", bm, emission_mat("PKC_FX_Cyan", "#10F0F0", 12.0), CLASS_INDEX["fx"], collection)


def torus(bm, R, r, seg=32, sides=10, center=(0, 0, 0), axis="Y"):
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(sides):
            b = 2 * math.pi * j / sides
            x = (R + r * math.cos(b)) * math.cos(a); z = (R + r * math.cos(b)) * math.sin(a); y = r * math.sin(b)
            p = (x, y, z) if axis == "Y" else (y, x, z)
            verts.append(bm.verts.new((p[0] + center[0], p[1] + center[1], p[2] + center[2])))
    for i in range(seg):
        for j in range(sides):
            a = verts[i * sides + j]; b = verts[i * sides + (j + 1) % sides]
            c = verts[((i + 1) % seg) * sides + (j + 1) % sides]; d = verts[((i + 1) % seg) * sides + j]
            bm.faces.new((a, b, c, d))


def trophy(collection):
    """A generic trophy-shaped silhouette (never revealed: the real prize is secret)."""
    bm = bmesh.new()

    def cube(sx, sy, sz, z):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=r["verts"]); bmesh.ops.translate(bm, vec=(0, 0, z), verts=r["verts"])

    def cone(r1, r2, depth, z, seg=40):
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
        bmesh.ops.translate(bm, vec=(0, 0, z), verts=r["verts"])
    cube(0.56, 0.56, 0.12, 0.06); cube(0.42, 0.42, 0.10, 0.17)
    cone(0.07, 0.05, 0.30, 0.37)
    r = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.085)
    bmesh.ops.translate(bm, vec=(0, 0, 0.47), verts=r["verts"])
    cone(0.06, 0.30, 0.44, 0.75); cone(0.31, 0.31, 0.04, 0.97)
    torus(bm, 0.12, 0.024, center=(0.31, 0, 0.80)); torus(bm, 0.12, 0.024, center=(-0.31, 0, 0.80))
    return mesh_object("PRIZE_TROPHY", bm, principled("PKC_Gold", "#E0A82E", 1.0, 0.22), CLASS_INDEX["prize"], collection)


def area_light(name, collection, loc, target, energy, color, size, glossy=False):
    li = bpy.data.lights.new(name, "AREA"); li.energy = energy; li.color = color; li.size = size
    o = bpy.data.objects.new(name, li); collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = glossy         # False: lights the scene without showing as a blob in the glossy floor
    return o


def build_void():
    """Dark stage for the hook close-up and the secret prize: black world, glossy floor, rim lights."""
    sc = bpy.data.scenes.new("VOID")
    cycles_preset(sc, w=360, h=640, samples=int(os.environ.get("PKC_SAMPLES", 24)))
    sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0
    w = bpy.data.worlds.new("PKC_VoidWorld"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    sc.world = w
    col = bpy.data.collections.new("VOID_SET"); sc.collection.children.link(col)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=120.0)
    floor = mesh_object("VOID_FLOOR", bm, principled("PKC_VoidFloor", "#0B0C16", 0.0, 0.18), CLASS_INDEX["void"], col)
    kart = make_kart(sc, 101, DRIVERS[1][0], DRIVERS[1][1], 1, collection="HOOK")
    place(kart, Vector((0, 0, 0)), 0.0)
    pose_wheels(kart, 0.0, math.radians(-8))
    tag_kart(kart)
    lights_k = [area_light("HOOK_RIM", col, (-1.6, -2.2, 1.6), (0, 0, 0.4), 900, (0.25, 0.95, 1.0), 1.2),
                area_light("HOOK_KEY", col, (2.4, 2.6, 0.9), (0, 0.3, 0.4), 120, (1.0, 0.55, 0.3), 0.8)]
    pz = Vector((30.0, 0.0, 0.0))
    tro = trophy(col); tro.location = pz
    lights_p = [area_light("PRIZE_BACK", col, pz + Vector((0, 1.6, 1.9)), pz + Vector((0, 0, 0.6)), 1100, (1.0, 0.70, 0.32), 1.0, True),
                area_light("PRIZE_L", col, pz + Vector((-1.4, 1.3, 0.9)), pz + Vector((0, 0, 0.6)), 380, (1.0, 0.78, 0.40), 0.4, True),
                area_light("PRIZE_R", col, pz + Vector((1.4, 1.3, 0.9)), pz + Vector((0, 0, 0.6)), 380, (1.0, 0.78, 0.40), 0.4, True)]
    cam = bpy.data.objects.new("VOID_Cam", bpy.data.cameras.new("VOID_Cam")); col.objects.link(cam)
    cam.data.clip_start = 0.05; cam.data.clip_end = 200; sc.camera = cam
    setup_passes(sc)
    return sc, cam, kart, tro, lights_k, lights_p, floor


def post(base):
    from PIL import Image
    from pkc_look.frames import load_frame
    from pkc_look.pixelart import stylise
    fr = load_frame(base)
    rgb, _ = stylise(fr["beauty"], fr["depth"], fr["obj"], fr["mat"], fr["glossy"], fr["meta"])
    Image.fromarray(rgb).save(base + "_px.png")


# --------------------------------------------------------------------------------------------- main
def main():
    only = set(filter(None, os.environ.get("PKC_FRAMES", "").split(",")))
    F = {k: v for k, v in frames().items() if not only or k in only}
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "data/blend/circuit.blend"))
    sc = bpy.context.scene
    cycles_preset(sc, w=360, h=640, samples=int(os.environ.get("PKC_SAMPLES", 24)))
    sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 1.0
    cam = bpy.data.objects.new("PKC_Cam", bpy.data.cameras.new("PKC_Cam")); sc.collection.objects.link(cam)
    cam.data.clip_start = 0.05; cam.data.clip_end = 6000; sc.camera = cam
    sun = golden_hour(sc)

    # ground poses for every kart placement, before any kart exists (raycasts must hit the circuit only)
    poses = {}
    for name, fd in F.items():
        for (pid, s, lat, h, pdeg, ydeg) in fd.get("karts", []):
            p, hd = tp(s, lat)
            yaw = yaw_from_heading(hd[0], hd[1])
            z, pitch, roll = ground_pose(sc, p.x, p.y, yaw)
            poses[(name, pid)] = (Vector((p.x, p.y, z + h)), yaw + math.radians(ydeg), pitch + math.radians(pdeg),
                                  roll, s, steer_at(s) if h == 0 else 0.0)
    pids = sorted({pid for fd in F.values() for (pid, *_r) in fd.get("karts", [])})
    roots = {}
    for pid in pids:
        u, c = DRIVERS[pid]
        roots[pid] = make_kart(sc, pid, u, c, pid)
    setup_passes(sc)
    for r in roots.values():
        tag_kart(r)
    fxcol = bpy.data.collections.new("FX"); sc.collection.children.link(fxcol)
    glow = slot_glow(fxcol)

    timing = {}
    for name, fd in F.items():
        if "void" in fd:
            continue
        el, az, ss, sk = PRESETS[fd["preset"]]
        sun = golden_hour(sc, elevation_deg=el, azimuth_deg=az, sun_strength=ss, sky_strength=sk)
        used = {pid for (pid, *_r) in fd["karts"]}
        for pid, r in roots.items():
            set_hidden(r, pid not in used)
            if pid in used:
                loc, yaw, pitch, roll, s, steer = poses[(name, pid)]
                place(r, loc, yaw, pitch, roll)
                pose_wheels(r, distance=s, steer=steer)
        glow.hide_render = "slot" not in fd
        if "slot" in fd:
            s, lat = grid_slot(fd["slot"])
            p, hd = tp(s, lat)
            z, _, _ = ground_pose(sc, p.x, p.y, yaw_from_heading(hd[0], hd[1]))
            glow.location = (p.x, p.y, z); glow.rotation_euler = (0, 0, yaw_from_heading(hd[0], hd[1]))
        sc.view_layers[0].update()
        kind = fd["cam"][0]
        if kind == "look":
            aim(cam, *fd["cam"][1:])
        elif kind == "chase":
            _, pid, tgt, dist, el_, az_, lens = fd["cam"]
            chase_camera(cam, roots[pid], TARGET[tgt], dist, el_, az_, lens)
        elif kind == "local":
            _, pid, cl, ll, lens = fd["cam"]
            mw = roots[pid].matrix_world
            aim(cam, mw @ Vector(cl), mw @ Vector(ll), lens)
        sc.view_layers[0].update()
        meta = frame_meta(sc, cam, sun, [roots[p] for p in used])
        anchors = {}
        for pid in used:
            a = bpy.data.objects[f"KART.{pid}.tag_anchor"].matrix_world.translation
            anchors[f"kart:{pid}"] = screen(sc, cam, a)
        if "slot" in fd:
            anchors["slot"] = screen(sc, cam, glow.matrix_world.translation + Vector((0, 0, 0.3)))
        meta["anchors"] = anchors
        base = os.path.join(OUT, name)
        t = time.time(); render_with_passes(sc, base, meta); post(base)
        timing[name] = round(time.time() - t, 1)
        print(f"[storyboard] {name}: {timing[name]}s", flush=True)

    voids = [k for k, v in F.items() if "void" in v]
    if voids:
        vs, vcam, kart, tro, lk, lp, floor = build_void()
        for name in voids:
            fd = F[name]
            is_kart = fd["void"] == "kart"
            set_hidden(kart, not is_kart); tro.hide_render = is_kart
            floor.hide_render = not is_kart          # the prize floats in the void: no floor reflections
            for o in lk:
                o.hide_render = not is_kart
            for o in lp:
                o.hide_render = is_kart
            if is_kart:
                aim(vcam, (1.25, 2.35, 0.30), (0.05, 0.35, 0.36), 30)
                key = lk[1]; roots_v = [kart]
            else:
                aim(vcam, tro.location + Vector((0, -3.2, 0.62)), tro.location + Vector((0, 0, 0.52)), 50)
                key = lp[0]; roots_v = []
            vs.view_layers[0].update()
            meta = frame_meta(vs, vcam, key, roots_v, look_overrides=VOID_LOOK)
            meta["class_index"].update({str(CLASS_INDEX[k]): k for k in ("prize", "fx", "void")})
            meta["anchors"] = {"prize": screen(vs, vcam, tro.location + Vector((0, 0, 0.6)))} if not is_kart else {}
            base = os.path.join(OUT, name)
            t = time.time(); render_with_passes(vs, base, meta); post(base)
            timing[name] = round(time.time() - t, 1)
            print(f"[storyboard] {name}: {timing[name]}s", flush=True)
    print("[storyboard] done", timing, flush=True)


if __name__ == "__main__":
    main()
