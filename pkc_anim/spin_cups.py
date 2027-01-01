"""Memory game "Follow your kart": sixteen identical karts on turntables. Every rest position looks the same, so a few frames serve every shuffle.
Sets of turntables: A four blocks, B the two middle columns, C the two middle rows, D the centre. Frames (every second fortieth, the film makes the rest by optical flow): rest, lit (your kart's lights on, set LIT_SET), A_02..D_38.

    .venv/bin/python -I pkc_anim/spin_cups.py [--only rest,A_15] [--part 0/2] [--threads 2] [--samples 24] [--res 1440] [--out dir]"""
from __future__ import annotations
import argparse, json, math, os, sys, time
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer.spin_plan import BLOCKS, N, P, START, FIRST, END, after, cell_xy, turned  # noqa: E402
from pkc_anim.pass_choice import mat, lin  # noqa: E402


def emit(name, c, e):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.01, .01, .015, 1); b.inputs["Emission Color"].default_value = (*lin(c), 1); b.inputs["Emission Strength"].default_value = e; return m


def torus(x, y, r, t, m, z=.03):
    bpy.ops.mesh.primitive_torus_add(location=(x, y, z), major_radius=r, minor_radius=t, major_segments=96, minor_segments=8); o = bpy.context.object; o.scale.z = .5; o.data.materials.append(m); return o


def light(sc, kind, loc, e, c, size=1, aim=(0, 0, 0)):
    L = bpy.data.lights.new("l", kind); L.energy = e; L.color = lin(c)
    if kind == "AREA":
        L.size = size
    o = bpy.data.objects.new("l", L); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); return o


def build():
    from pkc_render.kart_factory import make_kart
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*lin("#1A2250"), 1); w.node_tree.nodes["Background"].inputs[1].default_value = .34
    bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, -.02)); bpy.context.object.data.materials.append(mat("floor", "#14182A", .38, color2="#0E1120", scale=.9, bump=.12))
    plate, pad = mat("plate", "#1E2540", .32), mat("pad", "#2B3458", .4); R = P * .7071
    for cx in range(3):
        for cy in range(3):
            x, y = (cx - 1) * P, (cy - 1) * P; torus(x, y, R, .05, mat(f"g{cx}{cy}", "#39456F", .35))
            if cx % 2 == cy % 2 == 0:
                bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R * .36, depth=.05, location=(x, y, .0)); bpy.context.object.data.materials.append(plate)
    rings = {k: [torus(*c, R, .085, emit(f"ring{k}{i}", "#16D8F0", 0), .05) for i, (c, _) in enumerate(v)] for k, v in BLOCKS.items()}; karts = {}
    for c in range(4):
        for r in range(4):
            k = make_kart(sc, 10 + c * 4 + r, " ", "white"); k.scale = (1.12,) * 3; bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.12, depth=.10, location=(0, 0, .03)); d = bpy.context.object; d.data.materials.append(pad); karts[c, r] = (k, d)
    glow = [torus(0, 0, 1.30, .10, emit("glow", "#FF7A1C", 7), .12), light(sc, "POINT", (0, 0, 3.0), 200, "#FFB060"), light(sc, "POINT", (0, 0, .25), 90, "#FF7A1C"), make_kart(sc, 9, "YOU", "orange")]; glow[-1].scale = (1.12,) * 3
    light(sc, "AREA", (-4, -12, 20), 6200, "#FFE2C0", 9); light(sc, "AREA", (13, 9, 13), 1900, "#6F8CFF", 7); light(sc, "AREA", (-14, 8, 11), 1300, "#C070FF", 6)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; a = math.radians(27); D = 50; cam.location = (0, -D * math.sin(a), D * math.cos(a)); cam.rotation_euler = (a, 0, 0); cam.data.lens = 36 * D / 21.0; cam.data.sensor_width = 36; cam.data.clip_end = 300
    return sc, cam, karts, rings, glow


def pose(S, key, u, lit):
    """lit: the cell whose kart has its lights on, or None."""
    sc, cam, karts, rings, glow = S; where = {c: turned(c, key, u) if key else cell_xy(c) for c in karts}
    for c, (k, d) in karts.items():
        x, y = where[c]; k.location = (x, y, .08); d.location = (x, y, .03)
    for q, v in rings.items():
        for o in v:
            o.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.2 * math.sin(math.pi * u) if q == key else 0; o.hide_render = q != key
    for o in glow:                                                                     # your kart is orange while its lights are on, then white like the others
        o.hide_render = lit is None
        if lit:
            o.location.x, o.location.y = where[lit]
    glow[-1].location.z = .08; [setattr(q, "hide_render", lit is None) for q in glow[-1].children_recursive]; [setattr(q, "hide_render", c == lit) for c, (k, _) in karts.items() for q in k.children_recursive]
    bpy.context.view_layer.update(); return {f"{c[0]}{c[1]}": [round(world_to_camera_view(sc, cam, Vector((*cell_xy(c), 1.1)))[i], 5) for i in (0, 1)] for c in karts}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only"); ap.add_argument("--part", default="0/1"); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--samples", type=int, default=12); ap.add_argument("--res", type=int, default=1152); ap.add_argument("--out", default=os.path.join(ROOT, "renders/spin_cups")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    S = build(); sc = S[0]; r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.sample_clamp_indirect = 4; r.use_persistent_data = True; r.resolution_x = r.resolution_y = a.res; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96; sc.view_settings.view_transform = "Standard"
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    jobs = {"rest": (None, 0, None), "lit0": (None, 0, START), "lit1": (None, 0, after(START, FIRST)), "lit9": (None, 0, END)}
    jobs |= {f"lit_{i:02d}": (FIRST, i / N, START) for i in range(2, N, 2)}; jobs |= {f"{k}_{i:02d}": (k, i / N, None) for k in BLOCKS for i in range(2, N, 2)}
    i, n = map(int, a.part.split("/")); todo = a.only.split(",") if a.only else list(jobs)[i::n]
    for name in todo:
        p = os.path.join(a.out, name + ".jpg")
        if os.path.exists(p) and not a.only:
            continue
        t0 = time.time(); j = pose(S, *jobs[name]); r.filepath = p; bpy.ops.render.render(write_still=True); print(f"[spin] {name} {time.time() - t0:.1f}s", flush=True)
        if name == "rest":
            json.dump(j, open(os.path.join(a.out, "cells.json"), "w"))


if __name__ == "__main__":
    main()
