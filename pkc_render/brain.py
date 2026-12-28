"""A hyper-coloured, anatomically true brain: the hook of the reel "Race 5: entries open". The only shot of the series that is
NOT pixel art, on purpose.

    .venv/bin/python -I pkc_render/brain.py --frames 0,60,120 --size 540x960 --samples 16 --out renders/race5_open/brain

The folds are the cortical surface of the fsaverage template (FreeSurfer, fetched from TemplateFlow into data/local/brain/, see
docs/23_RACE5_ENTRIES.md). Cerebellum and stem are modelled here. Frames are at 60 per second, resumable, one PNG each.
"""
from __future__ import annotations
import argparse
import base64
import colorsys
import gzip
import math
import os
import re
import zlib

import bpy
import numpy as np
from mathutils import Quaternion, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data/local/brain")
FPS, T1 = 60, 2.75


def gii(path):
    """The arrays of a GIFTI file (base64, zlib)."""
    s = open(path, encoding="utf-8").read(); out = []
    for m in re.finditer(r"<DataArray(.*?)>(.*?)</DataArray>", s, re.S):
        a, body = m.groups(); g = lambda k: re.search(k + r'="([^"]*)"', a).group(1)                              # noqa: E731
        raw = base64.b64decode(re.search(r"<Data>(.*?)</Data>", body, re.S).group(1)); raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else zlib.decompress(raw)
        dt = {"NIFTI_TYPE_FLOAT32": "<f4", "NIFTI_TYPE_INT32": "<i4"}[g("DataType")]; dim = [int(g(f"Dim{i}")) for i in range(int(g("Dimensionality")))]
        out.append(np.frombuffer(raw, dt).reshape(dim))
    return out


smooth = lambda x: x * x * (3 - 2 * x)                                                                      # noqa: E731
ramp = lambda x, a, b: smooth(np.clip((x - a) / (b - a), 0, 1))                                             # noqa: E731


def rainbow(p):
    """Neon hues that flow over the surface: front pink, over the top orange and gold, back green, cyan, violet below."""
    x, y, z = p.T; a = np.arctan2(z - 5, y + 18) / (2 * np.pi); w = .030 * np.sin(x / 9 + y / 17) + .022 * np.sin(y / 11 - z / 13) + .05 * np.abs(x) / 60
    h = (a * 1.0 + w + .92) % 1.0; key = np.linspace(0, 1, 9); hues = np.array([.90, .97, 1.05, 1.12, 1.25, 1.43, 1.53, 1.66, 1.90]); hh = np.interp(h, key, hues) % 1
    return np.array([colorsys.hsv_to_rgb(k, .93, 1.0) for k in np.round(hh, 3)])


def mesh(name, v, f, sulc, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", (v / 100).astype(np.float32).ravel()); n = len(f); me.loops.add(3 * n); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, 3 * n, 3, dtype=np.int32)); me.update(calc_edges=True); me.validate(); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    c = me.color_attributes.new("hue", "FLOAT_COLOR", "POINT"); c.data.foreach_set("color", np.c_[rainbow(v) ** 2.2, np.ones(len(v))].astype(np.float32).ravel())
    s = me.attributes.new("sulc", "FLOAT", "POINT"); s.data.foreach_set("value", sulc.astype(np.float32))
    d = np.linalg.norm(v - [40, 70, 10], axis=1) + 7 * np.sin(v[:, 0] / 8) + 6 * np.sin(v[:, 2] / 7 + v[:, 1] / 15); q = me.attributes.new("far", "FLOAT", "POINT"); q.data.foreach_set("value", (d / 100).astype(np.float32))
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def grid_faces(nu, nv):
    i, j = np.meshgrid(np.arange(nu), np.arange(nv - 1), indexing="ij"); a = i * nv + j; b = ((i + 1) % nu) * nv + j; return np.concatenate([np.stack([a, b, b + 1], -1).reshape(-1, 3), np.stack([a, b + 1, a + 1], -1).reshape(-1, 3)])


def cerebellum(side, nu=420, nv=260):
    u = np.arange(nu) / nu * 2 * np.pi; w = np.linspace(.002, np.pi - .002, nv); U, W = np.meshgrid(u, w, indexing="ij"); x, y, z = np.sin(W) * np.cos(U), np.sin(W) * np.sin(U), np.cos(W)
    ph = 62 * (z * .5 + .10 * np.sin(3 * x) + .16 * x * x + .05 * np.sin(4 * y)); fold = np.abs(np.sin(ph)) ** .55; lobe = np.abs(np.sin(ph / 5.0)) ** .35; r = 1 + .055 * (fold - 1) + .10 * (lobe - 1)
    v = np.stack([x * 31 * r + side * 24, y * 26 * r - 62, z * 21 * r - 43 + 2.5 * np.abs(x)], -1).reshape(-1, 3); return v, grid_faces(nu, nv), (1 - fold * lobe).ravel() * 1.6 - .5


def stem():
    nu, nv = 96, 120; u = np.arange(nu) / nu * 2 * np.pi; s = np.linspace(0, 1, nv); U, S = np.meshgrid(u, s, indexing="ij"); r = 12.5 + 5.5 * np.exp(-((S - .28) / .16) ** 2) - 5.0 * S; r = r * (1 + .012 * np.sin(50 * S)) * np.where(S > .97, np.sqrt(np.clip((1 - S) / .03, 0, 1)), 1)
    v = np.stack([r * np.cos(U), r * .85 * np.sin(U) - 24 - 16 * S, -22 - 78 * S], -1).reshape(-1, 3); return v, grid_faces(nu, nv), np.full(nu * nv, -.2)


def flesh():
    """Wet, translucent, with light that runs through the folds. The Value node "t" is the clock, "on" the share that is lit."""
    m = bpy.data.materials.new("BRAIN"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]

    def node(kind, **kw):
        n = N.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math_(op, a, c=0.0, clamp=False):
        n = node("Math", operation=op, use_clamp=clamp)
        for i, x in enumerate((a, c)):
            if hasattr(x, "links"):
                L.new(x, n.inputs[i])
            else:
                n.inputs[i].default_value = x
        return n.outputs[0]
    hue, sulc, far = (node("Attribute", attribute_name=k) for k in ("hue", "sulc", "far")); t, on = node("Value", name="t", label="t"), node("Value", name="on", label="on"); t.name, on.name = "t", "on"
    gyr = math_("MULTIPLY_ADD", sulc.outputs["Fac"], -.55); gyr.node.inputs[2].default_value = .5; gyr.node.use_clamp = True                        # 1 on the crowns, 0 in the depths
    dark = node("Mix", data_type="RGBA", blend_type="MULTIPLY"); dark.inputs[0].default_value = 1.0; L.new(hue.outputs["Color"], dark.inputs[6]); k = node("Mix", data_type="RGBA"); L.new(gyr, k.inputs[0]); k.inputs[6].default_value = (.16, .03, .30, 1); k.inputs[7].default_value = (1, 1, 1, 1); L.new(k.outputs[2], dark.inputs[7]); L.new(dark.outputs[2], b.inputs["Base Color"])
    wave = math_("FRACT", math_("SUBTRACT", math_("MULTIPLY", far.outputs["Fac"], 2.1), t.outputs[0])); band = math_("POWER", math_("SUBTRACT", 1.0, math_("ABSOLUTE", math_("MULTIPLY_ADD", wave, 2.0))), 7.0)
    band.node.inputs[0].links[0].from_node.inputs[1].links[0].from_node.inputs[0].links[0].from_node.inputs[2].default_value = -1.0
    lit = math_("LESS_THAN", far.outputs["Fac"], on.outputs[0]); deep = math_("POWER", math_("SUBTRACT", 1.0, gyr, True), 2.0)                             # light sits in the folds and washes over the crowns
    glow = math_("MULTIPLY", math_("ADD", math_("MULTIPLY", band, math_("MULTIPLY_ADD", deep, 5.0)), math_("MULTIPLY", deep, .55)), math_("MULTIPLY_ADD", lit, .85)); glow.node.inputs[1].links[0].from_node.inputs[2].default_value = .15
    glow.node.inputs[0].links[0].from_node.inputs[0].links[0].from_node.inputs[1].links[0].from_node.inputs[2].default_value = 1.1
    hot = node("Mix", data_type="RGBA"); L.new(math_("MULTIPLY", band, .30), hot.inputs[0]); L.new(hue.outputs["Color"], hot.inputs[6]); hot.inputs[7].default_value = (1, .96, .85, 1); L.new(hot.outputs[2], b.inputs["Emission Color"]); L.new(glow, b.inputs["Emission Strength"])
    noise = node("TexNoise"); noise.inputs["Scale"].default_value = 38.0; noise.inputs["Detail"].default_value = 5.0; bump = node("Bump"); bump.inputs["Strength"].default_value = .16; bump.inputs["Distance"].default_value = .012; L.new(noise.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .30; b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = .06; b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (.06, .03, .05); b.inputs["Subsurface Scale"].default_value = 1.0
    return m


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; m = flesh(); parts = []
    for h in "LR":
        v, f = gii(f"{SRC}/tpl-fsaverage_hemi-{h}_den-164k_pial.surf.gii"); s = gii(f"{SRC}/tpl-fsaverage_hemi-{h}_den-164k_sulc.shape.gii")[0].ravel(); parts.append(mesh("hemi" + h, v.astype(float), f, s, m))
    for k, (v, f, s) in enumerate((cerebellum(-1), cerebellum(1), stem())):
        parts.append(mesh(f"low{k}", v, f, s, m))
    hub = bpy.data.objects.new("brain", None); sc.collection.objects.link(hub)
    for o in parts:
        o.parent = hub; o.location = (0, .18, -.02)
    # lamps: a white key, and colours all round, so that every fold has two edges
    for n, loc, size, e, col in (("key", (2.2, 3.4, 3.6), 1.6, 130, (1, .95, .88)), ("cyan", (-3.6, 1.4, .6), 1.4, 190, (.05, .75, 1)), ("pink", (3.4, -1.6, .2), 1.2, 210, (1, .06, .55)), ("gold", (0, -3.2, 3.2), 1.6, 210, (1, .55, .08)), ("low", (.4, 1.6, -3.0), 1.6, 80, (.35, .10, 1))):
        d = bpy.data.lights.new(n, "AREA"); d.size = size; d.energy = e; d.color = col; o = bpy.data.objects.new(n, d); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.0025, .0012, .009, 1)
    # sparks of thought around it
    rng = np.random.default_rng(5); base = bpy.data.meshes.new("dot"); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); bm.to_mesh(base); bm.free(); motes = []
    for i in range(150):
        c = colorsys.hsv_to_rgb(rng.uniform(0, 1), .85, 1.0); mm = bpy.data.materials.new(f"m{i}") if i < 12 else bpy.data.materials[f"m{i % 12}"]
        if i < 12:
            mm.use_nodes = True; p = mm.node_tree.nodes["Principled BSDF"]; p.inputs["Emission Color"].default_value = (*c, 1); p.inputs["Emission Strength"].default_value = 14; p.inputs["Base Color"].default_value = (0, 0, 0, 1)
        me = base.copy(); me.materials.append(mm); o = bpy.data.objects.new(f"mote{i}", me); sc.collection.objects.link(o); motes.append((o, rng.uniform(1.15, 3.0), rng.uniform(0, 6.28), rng.uniform(-1.3, 1.5), rng.uniform(.4, 1.3) * rng.choice([-1, 1]), .0045 * rng.uniform(.6, 2.6)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 1.1; return sc, hub, m, cam, motes


def pose(sc, hub, m, cam, motes, t):
    """A brain at first sight: from the side, turning, more and more of it lit; then the lens dives in."""
    n = m.node_tree.nodes; n["t"].outputs[0].default_value = 1.15 * t + .5 * t * t; n["on"].outputs[0].default_value = float(1.15 + 1.4 * ramp(t, .1, 2.0))
    hit = math.exp(-t / .16); punch = ramp(t, 2.05, T1 + .1) ** 1.4; d = 4.55 - .30 * hit - 1.95 * punch - .10 * t; yaw = math.radians(196 - 62 * smooth(min(t / 2.75, 1.0)) - 14 * hit); el = math.radians(13 + 9 * math.sin(1.5 * t))
    hub.scale = (1 + .022 * math.exp(-((t * 2.3) % 1) / .22) + .05 * punch,) * 3; loc = Vector((d * math.cos(yaw) * math.cos(el), d * math.sin(yaw) * math.cos(el), d * math.sin(el))); q = (Vector((0, 0, -.06)) - loc).to_track_quat("-Z", "Y")
    cam.location = loc; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q @ Quaternion((0, 0, 1), .11 * math.sin(1.7 * t + .5)); cam.data.lens = 50; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; cam.data.dof.focus_distance = max(d - .75, .5)
    for o, r, a, z, w, s in motes:
        k = a + w * t; o.location = (r * math.cos(k), r * math.sin(k), z + .10 * math.sin(3 * t + a)); o.scale = (s,) * 3


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", default="all"); ap.add_argument("--part", default="0/1"); ap.add_argument("--size", default="864x1536"); ap.add_argument("--samples", type=int, default=12); ap.add_argument("--out", required=True); ap.add_argument("--threads", type=int, default=0); a = ap.parse_args()
    sc, *S = build(); w, h = map(int, a.size.split("x")); r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.use_persistent_data = True; c = sc.cycles; c.samples = a.samples; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 4; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.sample_clamp_indirect = 4
    sc.view_settings.view_transform = "Standard"; r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "8"; r.image_settings.compression = 15
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    k, n = map(int, a.part.split("/")); fr = range(int(T1 * FPS)) if a.frames == "all" else [int(x) for x in a.frames.split(",")]; os.makedirs(a.out, exist_ok=True)
    for f in sorted(list(fr)[k::n], key=lambda f: f % 2):          # the even ones first: half the frames are already a film
        p = os.path.join(a.out, f"b{f:04d}.png")
        if not os.path.exists(p):
            pose(sc, *S, f / FPS); r.filepath = p; bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
