"""Workshop bench look: one real mechanism in metal, softbox reflections, shallow focus (Cycles, CPU).
First subject: the parking pawl. Everything is modelled here, no outside assets.

    .venv/bin/python -I pkc_render/bench.py --out /tmp/a.png [--lift 0..1] [--spin rad] [--samples 48] [--cam hero|macro]"""
from __future__ import annotations
import argparse
import math
import random

import bpy
import bmesh
from mathutils import Vector

RES = (540, 960)


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def material(name, color, metal=0.0, rough=.5, var=.12, bump=.0, scale=6, stretch=(1, 1, 1), coat=0.0, wear=None, emit=0.0):
    """Principled with uneven roughness, fine bump and, for metals, paler worn edges."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(color), 1); b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; l.new(tc.outputs["Object"], mp.inputs[0])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = .65; l.new(mp.outputs[0], nz.inputs["Vector"])
    r = n.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = max(rough - var, .03); r.inputs["To Max"].default_value = rough + var; l.new(nz.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs["Roughness"])
    if bump:
        f = n.new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value = scale * 9; f.inputs["Detail"].default_value = 4; l.new(mp.outputs[0], f.inputs["Vector"]); bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .01; l.new(f.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], b.inputs["Normal"])
    if wear:
        g = n.new("ShaderNodeNewGeometry"); w = n.new("ShaderNodeMapRange"); w.inputs["From Min"].default_value = .52; w.inputs["From Max"].default_value = .60; l.new(g.outputs["Pointiness"], w.inputs[0]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*rgb(color), 1); mx.inputs[7].default_value = (*rgb(wear), 1); l.new(w.outputs[0], mx.inputs[0]); l.new(mx.outputs[2], b.inputs["Base Color"])
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb(color), 1); b.inputs["Emission Strength"].default_value = emit
    return m


def plate(name, outlines, depth, mat, bevel=.02, loc=(0, 0, 0), res=3, angle=35):
    """A flat part cut from sheet: outline and holes in the XZ plane, thickness along Y, rounded edges."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = depth / 2 - bevel; c.bevel_depth = bevel; c.bevel_resolution = res; c.offset = -bevel
    for o in outlines:
        s = c.splines.new("POLY"); s.points.add(len(o) - 1); s.use_cyclic_u = True
        for p, (x, z) in zip(s.points, o):
            p.co = (x, z, 0, 1)
    tmp = bpy.data.objects.new(name + "_c", c); bpy.context.collection.objects.link(tmp); me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.clear(); me.materials.append(mat); me.transform(__import__("mathutils").Matrix.Rotation(math.pi / 2, 4, "X"))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(angle)); ob.location = loc; return ob


def circle(r, n=72, cx=0, cz=0, a0=0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cz + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def fillet(pts, r, k=6):
    """Rounds the corners of a polygon; r is one radius or one for each corner."""
    out = []; n = len(pts); rs = r if isinstance(r, (list, tuple)) else [r] * n
    for i in range(n):
        p = Vector(pts[i]); a = Vector(pts[i - 1]) - p; b = Vector(pts[(i + 1) % n]) - p; ang = a.angle(b); d = min(rs[i] / math.tan(ang / 2), a.length * .48, b.length * .48); p0, p1 = p + a.normalized() * d, p + b.normalized() * d
        out += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * p + t * t * p1) for t in (j / k for j in range(k + 1))]
    return out


def lathe(name, prof, mat, loc=(0, 0, 0), n=96, angle=35):
    """Turned part around Y: prof = [(radius, y)]."""
    bm = bmesh.new(); rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))) for i in range(n)] for r, y in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(angle)); ob = bpy.data.objects.new(name, me); ob.location = loc; bpy.context.collection.objects.link(ob); return ob


def tube(name, pts, r, mat):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.use_smooth = True; c.materials.append(mat); ob = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(ob); return ob


def box(name, loc, size, mat, bevel=.03, rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rot)); o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True, location=False, rotation=False); o.data.materials.append(mat); b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.set_sharp_from_angle(angle=.6); return o


def light(name, loc, target, size, power, color="#FFFFFF", sy=None):
    d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"; d.size = size; d.size_y = sy or size; d.energy = power; d.color = rgb(color); o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o); return o


GEAR_R, TEETH = 1.02, 9; AXIS = Vector((0, -.30, 1.55)); PIVOT = Vector((-1.18, -.30, 2.93))


def gear_outline():
    o = []; p = 2 * math.pi / TEETH; rr, ra = .80, GEAR_R
    for i in range(TEETH):
        a = p * i; o += [(rr, a - .30 * p), (ra, a - .185 * p), (ra, a + .185 * p), (rr, a + .30 * p)]
        o += [(rr * .992, a + .40 * p), (rr * .99, a + .5 * p), (rr * .992, a + .60 * p)]
    q = [(r * math.cos(a), r * math.sin(a)) for r, a in o]; return fillet(q, [.05, .045, .045, .05, .01, .01, .01] * TEETH, 5)


class Pawl:
    """The parking mechanism on its stand: gear (turns), pawl (lifts), rod with cone (pushes the pawl)."""
    def __init__(self):
        S = self.steel = material("steel", "#D3D7DE", 1, .24, .045, .06, 5, wear="#F2F4F7"); F = self.forged = material("forged", "#E8741C", 1, .30, .06, .22, 7, wear="#FFD9A0"); D = material("dark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); A = material("cast", "#A9B1BC", .9, .50, .10, .9, 9, wear="#D5DAE1"); Z = material("bolt", "#6E7682", 1, .30, .08, .05, 9, wear="#DDE2E8")
        ax, az = AXIS.x, AXIS.z
        out = fillet([(-1.95, .38), (1.65, .38), (1.65, 2.35), (.95, 3.10), (-.55, 3.55), (-1.95, 3.35)], .28, 10)
        plate("housing", [out, circle(.52, 64, ax, az)[::-1], *[circle(.10, 24, x, z)[::-1] for x, z in ((1.30, .75), (1.32, 2.05))]], .30, A, .045, (0, .18, 0))
        rim = fillet([(-1.80, .53), (1.50, .53), (1.50, 2.28), (.88, 2.96), (-.58, 3.40), (-1.80, 3.21)], .22, 10); plate("rim", [out, rim[::-1]], .62, A, .04, (0, -.02, 0))
        for i in range(5):                                                                                 # cooling ribs behind the gear
            a = math.radians(200 + 34 * i); p0 = Vector((ax + .66 * math.cos(a), az + .66 * math.sin(a))); p1 = Vector((ax + 1.55 * math.cos(a), max(az + 1.55 * math.sin(a), .5))); d = (p1 - p0).normalized().orthogonal() * .045; plate(f"rib{i}", [[tuple(p0 + d), tuple(p1 + d), tuple(p1 - d), tuple(p0 - d)]], .12, A, .02, (0, .0, 0))
        lathe("race", [(.40, .1), (.56, .1), (.60, .06), (.60, -.02), (.56, -.06), (.52, -.06), (.50, -.02), (.42, -.02), (.40, -.06)], S, (ax, .0, az))
        for i in range(12):
            a = 2 * math.pi * i / 12; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=.055, location=(ax + .47 * math.cos(a), -.03, az + .47 * math.sin(a))); o = bpy.context.object; o.data.materials.append(S); bpy.ops.object.shade_smooth()
        self.gear = bpy.data.objects.new("gear", None); bpy.context.collection.objects.link(self.gear); self.gear.location = AXIS; g = []
        slots = [fillet([(math.cos(a + d) * r, math.sin(a + d) * r) for r, d in ((.50, -.25), (.67, -.27), (.67, 0), (.67, .27), (.50, .25), (.50, 0))], [.05, .05, .01, .05, .05, .01], 5)[::-1] for a in (2 * math.pi * k / 6 for k in range(6))]
        g.append(plate("wheel", [gear_outline(), circle(.24, 48)[::-1], *slots], .34, S, .028)); g.append(lathe("hub", [(.24, .30), (.40, .30), (.42, .27), (.42, -.20), (.39, -.235), (.30, -.235), (.27, -.21), (.24, -.21)], S))
        spl = []; [spl.extend([(r * math.cos(a + d), r * math.sin(a + d)) for r, d in ((.205, -.09), (.245, -.06), (.245, .06), (.205, .09))]) for a in (2 * math.pi * k / 16 for k in range(16))]
        g.append(plate("spline", [spl], 1.0, D, .012, (0, -.02, 0))); g.append(lathe("shaft", [(.19, -.50), (.19, -.60), (.165, -.63), (.05, -.63), (.03, -.60)], D))
        g.append(plate("circlip", [circle(.31, 48)[3:-3] + circle(.225, 48)[3:-3][::-1]], .04, Z, .008, (0, -.27, 0)))
        for o in g:
            o.parent = self.gear
        self.pawl = bpy.data.objects.new("pawl", None); bpy.context.collection.objects.link(self.pawl); self.pawl.location = PIVOT; tip = AXIS - PIVOT
        body = fillet([(-.27, .12), (-.10, .29), (.18, .27), (.75, .09), (1.38, .04), (1.60, -.10), (1.55, -.24), (1.335, -.30), (1.31, -.555), (1.05, -.555), (.985, -.27), (.70, -.20), (.20, -.25), (-.12, -.28), (-.28, -.10)], [.12, .14, .2, .3, .2, .09, .07, .09, .05, .05, .10, .3, .2, .14, .14], 7)
        q = [plate("arm", [body, circle(.125, 40)[::-1]], .27, F, .035), lathe("boss", [(.125, .19), (.21, .19), (.235, .165), (.235, -.165), (.21, -.19), (.125, -.19)], F)]
        q.append(plate("pocket", [fillet([(.30, .10), (.80, -.02), (1.20, -.05), (1.18, -.12), (.75, -.12), (.32, -.08)], .035, 5)], .285, D, .01))
        for o in q:
            o.parent = self.pawl
        lathe("pin", [(.12, .3), (.12, -.24), (.20, -.24), (.215, -.255), (.215, -.32), (.195, -.34), (.02, -.34)], Z, tuple(PIVOT))
        coil = [(PIVOT.x + .285 * math.cos(a), PIVOT.y + .02 + .055 * a / (2 * math.pi), PIVOT.z + .285 * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(0, 141))]; tube("spring", [(PIVOT.x + .95, PIVOT.y - .0, PIVOT.z + .215), *coil[0:0], *[(x, y + .06, z) for x, y, z in coil], (PIVOT.x - .42, .0, PIVOT.z + .45)], .026, S)
        self.rod = bpy.data.objects.new("rod", None); bpy.context.collection.objects.link(self.rod); r = lathe("cone", [(.055, -.95), (.055, -.32), (.16, -.02), (.165, .10), (.13, .13), (.055, .14), (.055, 1.5)], Z); r.rotation_euler = (0, 0, math.pi / 2); r.parent = self.rod; self.rod.location = (.55, -.30, 3.17)
        for x, z in ((-1.62, .72), (1.24, .74), (1.26, 2.12), (-1.62, 2.10)):
            hexa = circle(.13, 6, a0=.3); plate("hex", [hexa], .13, Z, .015, (x, -.09, z)); lathe("washer", [(.02, 0), (.19, 0), (.195, -.01), (.195, -.03), (.02, -.03)], S, (x, .02, z))
        box("foot", (-.15, .05, .20), (3.9, 1.25, .30), D, .05)
        for x in (-1.75, 1.45):
            box("lug", (x, .05, .42), (.38, .8, .28), D, .05)

    def pose(self, lift=0.0, spin=0.0):
        self.pawl.rotation_euler = (0, -.30 * lift, 0); self.gear.rotation_euler = (0, -(math.pi / 2 + math.pi / TEETH) + spin - .0, 0); self.rod.location.x = .55 + .65 * lift


def workshop():
    """Mat with a printed grid, lamps and tools far out of focus."""
    m = material("mat", "#0E1B33", 0, .62, .10, .35, 14); n, l = m.node_tree.nodes, m.node_tree.links; tc = n.new("ShaderNodeTexCoord"); br = n.new("ShaderNodeTexBrick"); br.offset = 0; br.inputs["Scale"].default_value = 1; br.inputs["Mortar Size"].default_value = .012; br.inputs["Mortar Smooth"].default_value = .1; br.inputs["Brick Width"].default_value = .8; br.inputs["Row Height"].default_value = .8
    br.inputs["Color1"].default_value = br.inputs["Color2"].default_value = (*rgb("#0F1D38"), 1); br.inputs["Mortar"].default_value = (*rgb("#3C86A8"), 1); l.new(tc.outputs["Object"], br.inputs["Vector"]); l.new(br.outputs["Color"], n["Principled BSDF"].inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(m)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 14, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(material("wall", "#141725", 0, .9))
    red = material("red", "#C4261C", .1, .32, .05, 0, 4, coat=.6); st = material("tool", "#C4C9D0", 1, .22, .08, 0, 6); wood = material("wood", "#5A3A22", 0, .6, .1, .2, 3, (1, 8, 8)); yel = material("yellow", "#E9A81C", 0, .4); tea = material("teal", "#1E8C9A", 0, .4)
    box("shelf", (3, 9.2, 3.55), (16, 1.8, .22), wood, .04)
    for x, w, h, m2 in ((-1.2, 1.1, 1.5, yel), (.6, 2.0, 1.25, red), (2.6, .9, 1.7, tea), (4.2, 1.7, 1.2, red), (6.0, 1.0, 1.6, yel), (7.6, 1.6, 1.1, tea)):
        box("can", (x, 9.1, 3.66 + h / 2), (w, 1.1, h), m2, .08); box("band", (x, 8.53, 3.66 + h * .55), (w * .8, .05, h * .22), st, .01)
    random.seed(4)
    for i in range(7):
        x, z = random.uniform(-7, 7), random.uniform(6.2, 9.5); c = random.choice(["#FFB057", "#FFB057", "#59D8FF", "#FF6A3D"]); bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(.07, .15), location=(x, 12.5, z)); bpy.context.object.data.materials.append(material("lamp", c, emit=random.uniform(30, 70)))
    Z = material("loose", "#A9AFB8", 1, .25, .08, 0, 6)                                                       # a few loose bolts near the lens
    for x, y, a in ((-1.45, -1.55, .5), (1.15, -1.85, 2.2), (1.72, -1.25, 1.2)):
        b = plate("lb", [circle(.15, 6)], .16, Z, .018, (x, y, .13)); b.rotation_euler = (0, 0, a); s = lathe("ls", [(.075, .07), (.075, .62), (.06, .64), (.01, .64)], Z, (x, y, .13)); s.rotation_euler = (0, 0, a)


CAMS = {"hero": ((-2.7, -6.6, 3.05), (-.12, -.25, 1.95), 46, 2.2), "macro": ((-1.55, -4.2, 3.35), (.0, -.3, 2.42), 62, 2.8)}


def scene(samples=48, threads=4):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100; sc.render.threads_mode = "FIXED"; sc.render.threads = threads; sc.render.use_persistent_data = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"; sc.view_settings.exposure = .25
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*rgb("#1B2742"), 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
    t = (0, 0, 1.9); light("key", (-4.2, -4.6, 6.2), t, 2.6, 620, "#FFE6C8"); light("strip", (4.6, -3.0, 3.6), t, .7, 330, "#8FD8FF", 5.5); light("top", (.5, .5, 7.0), t, 3.4, 260, "#FFFFFF", 1.2); light("rim", (3.0, 4.2, 4.6), t, 1.6, 420, "#FF9A4A"); light("front", (3.4, -7.5, 4.6), t, 2.6, 330, "#FFF4E6", 5); light("wall", (3, 6.0, 8.5), (3, 10, 4.5), 5, 520, "#FFC384", 1); light("fill", (-6, -1, 1.5), t, 1.0, 90, "#6FA8FF", 5)
    cam = bpy.data.cameras.new("c"); o = bpy.data.objects.new("c", cam); bpy.context.collection.objects.link(o); sc.camera = o; cam.dof.use_dof = True; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36; return sc, o


def aim(o, pos, tgt, lens, fstop, focus=None):
    o.location = pos; o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); o.data.lens = lens; o.data.dof.aperture_fstop = fstop / 10; o.data.dof.focus_distance = (Vector(focus or tgt) - Vector(pos)).length


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="/tmp/bench.png"); ap.add_argument("--lift", type=float, default=0); ap.add_argument("--spin", type=float, default=0); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--cam", default="hero"); a = ap.parse_args()
    sc, cam = scene(a.samples); workshop(); p = Pawl(); p.pose(a.lift, a.spin); aim(cam, *CAMS[a.cam]); sc.render.filepath = a.out; bpy.ops.render.render(write_still=True)
