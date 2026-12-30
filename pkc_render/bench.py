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


def lathe(name, prof, mat, loc=(0, 0, 0), n=96, angle=35, ring=False):
    """Turned part around Y: prof = [(radius, y)]; ring: the profile closes on itself (a tyre) instead of being capped."""
    bm = bmesh.new(); rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))) for i in range(n)] for r, y in prof]
    for a, b in zip(rings, rings[1:] + (rings[:1] if ring else [])):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if not ring:
        bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(angle)); ob = bpy.data.objects.new(name, me); ob.location = loc; bpy.context.collection.objects.link(ob); return ob


def tube(name, pts, r, mat):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True; s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.use_smooth = True; c.materials.append(mat); ob = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(ob); return ob


def box(name, loc, size, mat, bevel=.03, rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rot)); o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True, location=False, rotation=False); o.data.materials.append(mat); b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4; o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); o.data.set_sharp_from_angle(angle=.6); return o


def light(name, loc, target, size, power, color="#FFFFFF", sy=None):
    d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"; d.size = size; d.size_y = sy or size; d.energy = power; d.color = rgb(color); o = bpy.data.objects.new(name, d); o.visible_camera = False; o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o); return o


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
        small = [(x * .985 - .002, 1.95 + (z - 1.95) * .985) for x, z in out]; plate("housing", [small, circle(.52, 64, ax, az)[::-1], *[circle(.10, 24, x, z)[::-1] for x, z in ((1.30, .75), (1.32, 2.05))]], .30, A, .045, (0, .18, 0))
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


def wheel(R, S, D, C):
    """Tyre with tread blocks and a five spoke rim, turned around Y, from y = 1.94 to 2.66 (outer face)."""
    q = []
    q.append(lathe("tyre", [(.76, 2.02), (.82, 1.95), (1.05, 1.94), (1.17, 2.01), (1.20, 2.10), (1.20, 2.50), (1.17, 2.59), (1.05, 2.66), (.82, 2.65), (.76, 2.58)], R, n=128, ring=True)); q.append(lathe("barrel", [(.78, 1.98), (.78, 2.62), (.75, 2.63), (.72, 2.60), (.70, 2.45), (.70, 2.05), (.74, 1.98)], S, n=128, ring=True))
    for i in range(44):                                                                                # tread blocks
        for y, sh in ((2.17, 0), (2.30, .5), (2.43, 0)):
            a = 2 * math.pi * (i + sh) / 44; o = box("tread", (1.205 * math.cos(a), y, 1.205 * math.sin(a)), (.05, .105, .125), R, .012); o.rotation_euler = (0, -a, 0); q.append(o)
    for i in range(5):
        a = 2 * math.pi * i / 5; w = [(.16, -.55), (.735, -.20), (.735, -.05), (.30, -.10), (.30, .10), (.735, .05), (.735, .20), (.16, .55)]; q.append(plate(f"spoke{i}", [fillet([(r * math.cos(a + d), r * math.sin(a + d)) for r, d in w], .03, 4)], .12, S, .03, (0, 2.46, 0)))
    q += [lathe("cap", [(.05, 2.60), (.17, 2.60), (.21, 2.57), (.23, 2.52), (.23, 2.35)], C)]
    for i in range(5):
        a = 2 * math.pi * (i + .5) / 5; q.append(lathe("nut", [(.045, 2.50), (.045, 2.56), (.03, 2.58), (.005, 2.58)], D, (.30 * math.cos(a) * .9, 0, .30 * math.sin(a) * .9), 6))
    return q


class Load:
    """What the pawl holds: a wheel and a brake on the far end of the shaft, and a cast weight on a cable (the car)."""
    def __init__(self, p):
        ax, az = AXIS.x, AXIS.z; R = material("rubber", "#15161A", 0, .62, .08, .35, 12); S = p.steel; D = material("dark2", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); C = material("caliper", "#E8741C", .2, .32, .05, .1, 6, coat=.5); I = material("iron", "#30343C", .8, .48, .1, .8, 7, wear="#9AA2AE")
        self.axle = bpy.data.objects.new("axle", None); bpy.context.collection.objects.link(self.axle); self.axle.location = (ax, 0, az); q = [lathe("halfshaft", [(.13, .2), (.13, 2.5)], D)]
        q += wheel(R, S, D, C)
        holes = [circle(.032, 12, r * math.cos(a), r * math.sin(a))[::-1] for r, n, z in ((.52, 14, 0), (.66, 18, .1)) for a in (2 * math.pi * k / n + z for k in range(n))]
        q.append(plate("disc", [circle(.80, 96), circle(.13, 24)[::-1], *holes], .09, S, .012, (0, 1.25, 0))); q.append(lathe("hat", [(.13, 1.07), (.33, 1.07), (.36, 1.10), (.36, 1.23)], D))
        for o in q:
            o.parent = self.axle
        shape = fillet([(-.98, .28), (-.98, -.34), (-.52, -.30), (-.50, .24)], .08, 6); self.pads = [plate(f"pad{i}", [[(x + ax, z + az) for x, z in shape]], .16, C, .035) for i in range(2)]; self.bridge = plate("bridge", [[(ax - 1.08, az + .22), (ax - 1.08, az - .28), (ax - .94, az - .28), (ax - .94, az + .22)]], .56, C, .04, (0, 1.25, 0)); tube("hose", [(ax - 1.02, 1.0, az + .2), (ax - 1.05, .85, az + .55), (ax - 1.1, .6, az + .75), (ax - 1.1, .3, az + .8)], .04, R)
        for z in (-.18, .12):                                                                              # pistons, bolts and ribs of the caliper
            b = lathe("boss", [(.13, 0), (.13, -.09), (.11, -.115), (.075, -.115), (.07, -.10), (.02, -.10)], C, (ax - .74, -.08, az + z - .0)); b.parent = self.pads[0]; h = plate("cb", [circle(.05, 6)], .06, S, .01, (ax - .74, -.20, az + z)); h.parent = self.pads[0]
        for z in (-.14, -.03, .08):
            box("rib", (ax - 1.10, 1.25, az + z), (.05, .42, .045), C, .012)
        self.back = light("back", (-4.6, 5.2, 5.0), (0, 1.8, 1.6), 2.4, 520, "#FFE6C8"); self.back2 = light("back2", (4.0, 5.5, 3.0), (0, 1.8, 1.6), 1.0, 260, "#8FD8FF", 4)
        self.weight = bpy.data.objects.new("weight", None); bpy.context.collection.objects.link(self.weight); w = lathe("body", [(.02, 0), (.40, 0), (.44, .04), (.44, .62), (.40, .68), (.17, .74), (.13, .80), (.13, .86), (.02, .88)], I); w.rotation_euler = (math.pi / 2, 0, 0); b = lathe("band", [(.445, .24), (.452, .25), (.452, .43), (.445, .44)], C); b.rotation_euler = (math.pi / 2, 0, 0); e = tube("eye", [(.10 * math.cos(a), 0, .95 + .10 * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(25))], .028, S)
        for o in (w, b, e):
            o.parent = self.weight
        self.cable = tube("cable", [(0, 0, 0), (0, 0, 1)], .022, S); self.drum = lathe("drum", [(.05, -.64), (.25, -.64), (.27, -.66), (.27, -.68), (.21, -.70), (.21, -.99), (.27, -1.01), (.27, -1.03), (.25, -1.05), (.17, -1.05), (.155, -1.03), (.06, -1.03), (.05, -1.05)], S); self.drum.parent = p.gear
        self.wind = tube("wind", [(.235 * math.cos(a), -.95 + .20 * a / (10 * math.pi), .235 * math.sin(a)) for a in (2 * math.pi * k / 32 for k in range(161))], .022, S); self.wind.parent = p.gear

    def pose(self, spin=0.0, weight=None, clamp=0.0, side=False):
        """weight: height of its base above the mat, or None without it."""
        self.back.hide_render = self.back2.hide_render = not side; self.axle.rotation_euler = (0, spin, 0); g = .035 * (1 - clamp)
        for o, s in zip(self.pads, (-1, 1)):
            o.location = (0, 1.25 + s * (.13 + g), 0)
        on = weight is not None; x, y = AXIS.x + .235, AXIS.y - .84
        for o in (*self.weight.children, self.cable, self.drum, self.wind):
            o.hide_render = not on
        if on:
            self.weight.location = (x, y, weight); self.cable.location = (x, y, weight + 1.05); self.cable.scale = (1, 1, max(AXIS.z - weight - 1.05, .01))


class Brake:
    """A ventilated disc on its stand, seen by its edge from the front: caliper with a window, two pads that wear, and the tab that screams."""
    AZ, HALF = 1.75, .135

    def __init__(self):
        S = self.steel = material("steel", "#D3D7DE", 1, .24, .045, .06, 5, wear="#F2F4F7"); D = material("dark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); A = material("cast", "#A9B1BC", .9, .50, .10, .9, 9, wear="#D5DAE1"); R = material("caliper", "#C4261C", .15, .30, .05, .12, 6, coat=.6, wear="#F0786A"); F = material("friction", "#4A4640", 0, .82, .1, 1.0, 16); Z = material("back", "#7F8AA0", 1, .36, .08, .15, 7, wear="#DDE2E8"); T = self.tabmat = material("tab", "#FFB81C", .7, .28, .05, .05, 6, wear="#FFF0B8")
        dm = self.discmat = material("disc", "#C9CDD4", 1, .22, .05, .05, 3); self.dn = dm.node_tree.nodes["Principled BSDF"]; self.dn.inputs["Emission Color"].default_value = (*rgb("#FF2A00"), 1)
        root = self.root = bpy.data.objects.new("root", None); bpy.context.collection.objects.link(root); root.location = (0, 0, self.AZ); root.rotation_euler = (0, 0, math.pi / 2); self.rotor = bpy.data.objects.new("rotor", None); bpy.context.collection.objects.link(self.rotor); self.rotor.parent = root; q = []
        holes = [circle(.045, 14, r * math.cos(a), r * math.sin(a))[::-1] for r, n, z in ((.80, 15, 0), (.96, 15, .14), (1.13, 15, .28)) for a in (2 * math.pi * k / n + z for k in range(n))]
        for y in (-.095, .095):
            q.append(plate("face", [circle(1.35, 160), circle(.60, 80)[::-1], *holes], .08, dm, .010, (0, y, 0)))
        for i in range(40):
            a = 2 * math.pi * i / 40; o = box("vane", (.98 * math.cos(a), 0, .98 * math.sin(a)), (.70, .12, .035), D, .008); o.rotation_euler = (0, -a - .25, 0); q.append(o)
        q.append(lathe("hat", [(.16, -.36), (.52, -.36), (.56, -.33), (.58, -.06), (.62, -.04), (.62, .04), (.50, .06), (.16, .06)], D)); q.append(lathe("hub", [(.02, -.52), (.13, -.52), (.16, -.49), (.18, -.36), (.18, 1.2)], S))
        for i in range(5):
            a = 2 * math.pi * i / 5; q.append(lathe("stud", [(.02, -.60), (.045, -.60), (.05, -.585), (.05, -.36)], S, (.34 * math.cos(a), 0, .34 * math.sin(a)), 24)); h = plate("nut", [circle(.085, 6)], .10, Z, .014, (.34 * math.cos(a), -.42, .34 * math.sin(a))); q.append(h)
        for o in q:
            o.parent = self.rotor
        arc = lambda r0, r1, a0, a1, k=18: [(r1 * math.cos(math.radians(a)), r1 * math.sin(math.radians(a))) for a in (a0 + (a1 - a0) * i / k for i in range(k + 1))] + [(r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))) for a in (a1 + (a0 - a1) * i / k for i in range(k + 1))]
        self.pads = []; self.fric = []; self.pist = []
        for s in (-1, 1):
            e = bpy.data.objects.new("pad", None); bpy.context.collection.objects.link(e); e.parent = root; self.pads.append((e, s)); b = plate("backing", [arc(.74, 1.32, 153, 207)], .07, Z, .012); f = plate("friction", [arc(.78, 1.215, 156, 179)], 1, F, .02); f2 = plate("friction2", [arc(.78, 1.215, 181, 204)], 1, F, .02); b.parent = f.parent = f2.parent = e; self.fric.append((f, f2))
            w = box("tabarm", (-1.335, 0, 0), (.03, .10, .30), T, .010); t = box("tabtip", (-1.27, -s * .075, 0), (.035, .17, .24), T, .010); k2 = box("tabneck", (-1.305, -s * .01, 0), (.09, .04, .24), T, .010); r1 = lathe("rivet", [(.045, 0), (.045, -.02), (.03, -.035), (.004, -.035)], Z, (-1.35, 0, .10), 20); r1.rotation_euler = (0, 0, -math.pi / 2); r1.parent = e
            w.parent = t.parent = k2.parent = e
            if s < 0:
                self.tip = e
            for d in (168, 192):
                x, z = 1.0 * math.cos(math.radians(d)), 1.0 * math.sin(math.radians(d)); p = lathe("piston", [(.17, .035), (.17, .50), (.05, .50)] if s > 0 else [(.05, -.50), (.17, -.50), (.17, -.035)], S, (x, 0, z), 48); p.parent = e
            h = plate("half", [fillet(arc(.70, 1.46, 146, 214), .06, 3)], .40, R, .05, (0, s * .80, 0)); h.parent = root
            for d in (168, 192):
                x, z = 1.0 * math.cos(math.radians(d)), 1.0 * math.sin(math.radians(d)); o = lathe("bore", [(.05, s * 1.0), (.16, s * 1.0), (.20, s * 1.04), (.24, s * 1.04), (.26, s * .99)], R, (x, 0, z), 48); o.parent = root
        for a0, a1 in ((139, 149), (211, 221)):
            o = plate("bridge", [fillet(arc(1.42, 1.66, a0, a1, 4), .03, 3)], 2.0, R, .04); o.parent = root
            for y in (-.8, .8):
                a = math.radians((a0 + a1) / 2); n = box("bolt", (1.69 * math.cos(a), y, 1.69 * math.sin(a)), (.09, .16, .16), Z, .02); n.rotation_euler = (0, -a, 0); n.parent = root
        tube("line", [(-1.0, -1.0, 2.3), (-1.25, -.9, 2.75), (-1.55, -.5, 3.0), (-1.7, .2, 2.9), (-1.7, .9, 2.2)], .045, D)
        k = plate("knuckle", [fillet([(-.75, -1.45), (.95, -1.45), (.75, .2), (.45, .75), (-.45, .75), (-.70, .2)], .16, 8), circle(.20, 40)[::-1]], .34, A, .05, (0, 1.35, 0)); k.parent = root; r = lathe("bearing", [(.20, 1.10), (.44, 1.10), (.48, 1.14), (.48, 1.2), (.2, 1.2)], S); r.parent = root
        light("key2", (5.2, -5.2, 5.6), (0, -.6, 1.9), 2.2, 520, "#FFE6C8"); light("card", (6.0, .6, 3.4), (0, 0, 1.9), 4.5, 420, "#DDE9FF", 4); light("low", (1.6, -5.5, .9), (0, -1, 2), 1.6, 110, "#FFC384")
        for x, w, h, c in ((-3.0, 1.6, 1.3, "#1E8C9A"), (-4.9, 1.2, 1.8, "#C4261C"), (-6.6, 1.5, 1.2, "#E9A81C"), (-8.4, 1.4, 1.7, "#1E8C9A"), (-10.4, 1.8, 1.3, "#C4261C")):
            box("can3", (x, 9.1, 3.66 + h / 2), (w, 1.1, h), material("c", c, .05, .36, coat=.4), .08); box("band3", (x, 8.53, 3.66 + h * .55), (w * .8, .05, h * .22), S, .01)
        box("shelf3", (-9, 9.2, 3.55), (9, 1.8, .22), material("wood3", "#5A3A22", 0, .6), .04)
        for x, z, c in ((-3.6, 7.4, "#FFB057"), (-6.0, 8.6, "#59D8FF"), (-8.0, 7.0, "#FFB057"), (-10.5, 8.8, "#FF6A3D")):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.13, location=(x, 12.5, z)); bpy.context.object.data.materials.append(material("lamp", c, emit=40))
        box("foot", (-1.0, .1, .16), (1.9, 2.6, .30), D, .05); box("post", (-1.35, -1.05, 1.0), (.34, .30, 1.6), A, .05)

    def pose(self, spin=0.0, wear=0.0, press=1.0, heat=0.0, buzz=0.0, warn=0.0):
        """wear 0 new pads .. 1 the tab touches .. 1.3 nothing left; press 1 pads on the disc, 0 away."""
        self.rotor.rotation_euler = (0, spin, 0); f = max(.26 - .175 * wear, .012)
        for (e, s), (a, b) in zip(self.pads, self.fric):
            y = self.HALF + f + .035 + (1 - press) * .06; e.location = (0, s * (y + buzz * .5), buzz)
            for o in (a, b):
                o.scale = (1, f, 1); o.location = (0, -s * (.035 + f / 2), 0)
        self.dn.inputs["Emission Strength"].default_value = heat * .9; n = self.tabmat.node_tree.nodes["Principled BSDF"]; n.inputs["Emission Color"].default_value = (*rgb("#FF6A1A"), 1); n.inputs["Emission Strength"].default_value = warn * 1.5

    def contact(self, s=-1, deg=180, r=1.27):
        """Where the tab of a pad meets the disc, in the world."""
        a = math.radians(deg); return Vector((-s * self.HALF, r * math.cos(a), self.AZ + r * math.sin(a)))


class Pedal:
    """Brake pedal on its bulkhead, with the push rod and cylinder behind it; x0 is where it stands."""
    def __init__(self, x0):
        S = material("psteel", "#D3D7DE", 1, .24, .045, .06, 5, wear="#F2F4F7"); O = material("parm", "#E8741C", 1, .30, .06, .22, 7, wear="#FFD9A0"); R = material("prub", "#17181C", 0, .58, .08, .5, 14); A = material("pcast", "#A9B1BC", .9, .50, .10, .9, 9, wear="#D5DAE1"); Z = material("pbolt", "#6E7682", 1, .30, .08, .05, 9, wear="#DDE2E8"); D = material("pdark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE")
        root = bpy.data.objects.new("proot", None); bpy.context.collection.objects.link(root); root.location = (x0, 0, 0); root.rotation_euler = (0, 0, math.pi / 2); q = []
        wall = plate("wall", [fillet([(-2.0, .1), (2.0, .1), (2.0, 4.3), (-2.0, 4.3)], .3, 8), circle(.34, 48, 0, 2.35)[::-1]], .22, A, .05); w2 = bpy.data.objects.new("w", None); bpy.context.collection.objects.link(w2); w2.parent = root; w2.rotation_euler = (0, 0, math.pi / 2); w2.location = (1.35, 0, 0); wall.parent = w2
        for x in (-1.3, -.65, .65, 1.3):
            r = plate("prib", [[(x - .06, .4), (x + .06, .4), (x + .06, 4.0), (x - .06, 4.0)]], .12, A, .03, (0, .15, 0)); r.parent = w2
        for x in (-1.7, 1.7):
            for z in (.5, 2.2, 3.9):
                h = plate("ph", [circle(.13, 6, x, z)], .14, Z, .016, (0, .16, 0)); h.parent = w2
        for s in (-1, 1):
            br = plate("bracket", [fillet([(-.35, 3.45), (1.3, 3.0), (1.3, 4.1), (-.1, 4.1), (-.40, 3.8)], .12, 6)], .10, D, .02, (0, s * .28, 0)); br.parent = root
        q.append(lathe("pivot", [(.02, -.46), (.13, -.46), (.15, -.44), (.15, -.36), (.09, -.34), (.09, .34), (.15, .36), (.15, .46), (.02, .46)], S, (0, 0, 3.6), 48)); q[-1].parent = root
        self.arm = bpy.data.objects.new("arm", None); bpy.context.collection.objects.link(self.arm); self.arm.parent = root; self.arm.location = (0, 0, 3.6)
        p = plate("parm", [fillet([(-.20, .16), (.20, .16), (.24, -.60), (.20, -1.25), (-.10, -1.95), (-.42, -2.30), (-.60, -2.16), (-.30, -1.80), (-.10, -1.15), (-.16, -.55)], [.12, .12, .4, .4, .3, .06, .06, .3, .4, .4], 7)], .20, O, .045)
        b = lathe("pboss", [(.09, -.22), (.24, -.22), (.26, -.20), (.26, .20), (.24, .22), (.09, .22)], O, n=64); foot = bpy.data.objects.new("foot", None); bpy.context.collection.objects.link(foot); foot.parent = self.arm; foot.location = (-.56, 0, -2.22); foot.rotation_euler = (0, .42, 0)
        for o in (p, b):
            o.parent = self.arm
        o = box("pad", (0, 0, 0), (.09, 1.42, .98), S, .03); o.parent = foot; o = box("rubber", (-.09, 0, 0), (.13, 1.34, .90), R, .05); o.parent = foot
        for z in (-.32, -.16, 0, .16, .32):
            o = box("rib", (-.175, 0, z), (.07, 1.16, .085), R, .022); o.parent = foot
        rod = lathe("prod", [(.02, 0), (.06, 0), (.06, 1.35), (.02, 1.35)], S, n=40); rod.rotation_euler = (0, 0, -math.pi / 2); rod.parent = root; rod.location = (.12, 0, 2.35); self.rod = rod; self.x0 = x0
        c = lathe("boot", [(.30, 0), (.33, .06), (.24, .12), (.30, .18), (.21, .24), (.26, .30), (.17, .36), (.20, .42), (.08, .46)], R, n=64); c.rotation_euler = (0, 0, math.pi / 2); c.parent = root; c.location = (1.24, 0, 2.35)

    def pose(self, push=0.0):
        """push: angle, 0 at rest, about .25 on the floor."""
        self.arm.rotation_euler = (0, -push, 0); self.rod.location.x = .12 + 1.25 * math.sin(push)


class Corner:
    """One wheel on its strut, standing on the mat, which can slide under it."""
    def __init__(self, x0):
        S = material("csteel", "#D3D7DE", 1, .24, .045, .06, 5, wear="#F2F4F7"); D = material("cdark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); C = material("ccap", "#E8741C", .2, .32, .05, .1, 6, coat=.5); R = material("crub", "#15161A", 0, .62, .08, .35, 12)
        self.turn = bpy.data.objects.new("turn", None); bpy.context.collection.objects.link(self.turn); self.turn.location = (x0, 0, 1.235); self.axle = bpy.data.objects.new("caxle", None); bpy.context.collection.objects.link(self.axle); self.axle.parent = self.turn; self.axle.location = (0, 0, 0)
        for o in wheel(R, S, D, C) + [lathe("cdisc", [(.02, 1.95), (.70, 1.95), (.71, 1.96), (.71, 2.04), (.70, 2.05), (.02, 2.05)], S)]:
            o.parent = self.axle
        self.axle.rotation_euler = (0, 0, math.pi); self.axle.location = (0, 2.30, 0); q = [box("knuckle", (0, .62, .10), (.34, .26, 1.1), D, .05), lathe("tube", [(.16, 0), (.16, 1.5), (.13, 1.52), (.02, 1.52)], D, n=48), lathe("rod", [(.07, 1.4), (.07, 3.6), (.02, 3.6)], S, n=40), lathe("perch", [(.10, 1.0), (.40, 1.0), (.42, 1.03), (.42, 1.08), (.10, 1.10)], D, n=64)]
        for o in q[1:]:
            o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, .78, .35)
        n = 7; q.append(tube("cspring", [(.31 * math.cos(a), .78 + .31 * math.sin(a), 1.47 + 1.9 * a / (2 * math.pi * n)) for a in (2 * math.pi * k / 36 for k in range(36 * n + 1))], .055, C))
        for o in q:
            o.parent = self.turn

    def pose(self, roll=0.0, steer=0.0, sink=0.0):
        """roll: distance covered; steer: angle of the wheel."""
        self.axle.rotation_euler = (0, roll / 1.235, math.pi); self.turn.rotation_euler = (0, 0, steer)


class Exhaust:
    """Four header pipes from the cylinder head into a collector, and a bolted joint whose upper half can slide."""
    HEAD = (0, -.6, 1.9)                                                          # the pipes grow from the collector up

    def __init__(self):
        S = material("esteel", "#D3D7DE", 1, .24, .05, .06, 5, wear="#F2F4F7"); A = material("ehead", "#A9B1BC", .9, .50, .10, .9, 9, wear="#D5DAE1"); Z = material("ebolt", "#6E7682", 1, .30, .08, .05, 9, wear="#DDE2E8"); D = material("edark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); O = material("eorange", "#E8741C", 1, .30, .06, .2, 7, wear="#FFD9A0"); Y = material("epaint", "#FFC928", 0, .45, .1, .1, 9)
        T = material("epipe", "#C9B08A", 1, .24, .07, .10, 5); n, l = T.node_tree.nodes, T.node_tree.links; b = n["Principled BSDF"]; tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; l.new(tc.outputs["Object"], nz.inputs["Vector"]); ad = n.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; l.new(nz.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = .7; l.new(sep.outputs[2], ad.inputs[2])
        mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 1.7; mr.inputs["From Max"].default_value = 3.7; l.new(ad.outputs[0], mr.inputs[0]); cr = n.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position, e[1].position = 0, 1; e[0].color, e[1].color = (*rgb("#C8CDD4"), 1), (*rgb("#C98A3A"), 1)      # colours that heat leaves on steel
        for x, c in ((.25, "#4C86C6"), (.45, "#6B4FA8"), (.65, "#B0568A")):
            q = e.new(x); q.color = (*rgb(c), 1)
        l.new(mr.outputs[0], cr.inputs[0]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; l.new(cr.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*rgb("#2B1410"), 1); mx.inputs[0].default_value = 0; l.new(mx.outputs[2], b.inputs["Base Color"]); self.scale = mx.inputs[0]
        lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = .45; ec = n.new("ShaderNodeValToRGB"); c = ec.color_ramp.elements; c[0].position, c[1].position = .05, .85; c[0].color, c[1].color = (1.0, .13, .0, 1), (.45, .015, .0, 1); l.new(lw.outputs["Facing"], ec.inputs[0]); l.new(ec.outputs[0], b.inputs["Emission Color"])      # bright orange heart, dark red edge
        gl = n.new("ShaderNodeMath"); gl.operation = "MULTIPLY"; gl.inputs[1].default_value = 0; mr2 = n.new("ShaderNodeMapRange"); mr2.inputs["From Min"].default_value = 2.0; mr2.inputs["From Max"].default_value = 3.7; mr2.inputs["To Min"].default_value = .03; l.new(ad.outputs[0], mr2.inputs[0]); l.new(mr2.outputs[0], gl.inputs[0]); l.new(gl.outputs[0], b.inputs["Emission Strength"]); self.glow = gl.inputs[1]
        self.lights = [(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT"]
        E = lambda nm, loc: (lambda o: (bpy.context.collection.objects.link(o), setattr(o, "location", loc), o)[2])(bpy.data.objects.new(nm, None)); self.hot = E("hot", self.HEAD); self.top = E("top", (0, 0, 0)); up = (math.pi / 2, 0, 0)

        def put(o, par, off=(0, 0, 0)):
            o.parent = par; o.location = tuple(a - c for a, c in zip(o.location, off)); return o
        plate("ehead", [fillet([(-2.5, 2.35), (2.5, 2.35), (2.5, 4.1), (-2.5, 4.1)], .16, 6)], .9, A, .05, (0, 1.65, 0)); plate("ecover", [fillet([(-2.3, 4.1), (2.3, 4.1), (2.2, 4.75), (-2.2, 4.75)], .2, 6)], .7, material("ered", "#C4261C", .1, .30, .05, 0, 4, coat=.6), .08, (0, 1.65, 0))
        for i in range(7):
            plate("efin", [[(-2.45, 2.47 + i * .235), (2.45, 2.47 + i * .235), (2.45, 2.53 + i * .235), (-2.45, 2.53 + i * .235)]], .10, A, .02, (0, 1.17, 0))
        for i, x in enumerate((-1.65, -.55, .55, 1.65)):
            plate("eport", [fillet([(x - .46, 3.1), (x, 2.72), (x + .46, 3.1), (x, 3.48)], .16, 6)], .16, S, .025, (0, 1.05, 0))
            for d in (-.33, .33):
                plate("eb", [circle(.095, 6, x + d, 3.1)], .16, Z, .014, (0, .93, 0)); plate("est", [circle(.05, 20, x + d, 3.1)], .30, S, .01, (0, .90, 0))
            f = abs(x) < 1; q = ((x, 1.05, 3.1), (x, -1.25, 3.55), (math.copysign(.17, x), -.6 + (.17 if f else -.17), 3.05 if f else 2.85), (math.copysign(.17, x), -.6 + (.17 if f else -.17), 2.12))
            pts = [tuple(sum(w * c[k] for w, c in zip(((1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3), q)) for k in range(3)) for u in (j / 40 for j in range(41))] + [(*q[3][:2], 1.9), (*q[3][:2], 1.74)]; put(tube("epipe", pts, .235, T), self.hot, self.HEAD)
        c = lathe("ecol", [(.56, 2.04), (.62, 2.04), (.63, 2.00), (.62, 1.76), (.37, 1.52), (.34, 1.34)], S); c.rotation_euler = up; c.location = (0, -.6, 0); put(c, self.top); w = lathe("eweld", [(.33, 1.36), (.41, 1.37), (.40, 1.42), (.34, 1.44)], D, n=72); w.rotation_euler = up; w.location = (0, -.6, 0); put(w, self.top)
        oval = lambda k=1: fillet([(-1.02 * k, .0), (-.42, .60 * k), (.42, .60 * k), (1.02 * k, .0), (.42, -.60 * k), (-.42, -.60 * k)], .24, 8)

        def flat(nm, out, z, h, m, par=None, bev=.022):
            o = plate(nm, out, h, m, bev, (0, 0, 0)); o.rotation_euler = up; o.location = (0, -.6, z); return put(o, par) if par else o
        flat("ef1", [oval()], 1.30, .13, O, self.top); flat("egask", [oval(.985)], 1.222, .03, D); flat("ef2", [oval()], 1.14, .13, S)
        for x in (-.72, .72):
            flat("ebh", [circle(.15, 6, x, 0)], 1.435, .14, Z); flat("ewash", [circle(.20, 48, x, 0)], 1.372, .025, S, None, .006); flat("ebn", [circle(.15, 6, x, 0)], 1.00, .14, Z); flat("ebt", [circle(.075, 24, x, 0)], 1.25, .72, S)
        for z, par in ((1.30, self.top), (1.14, None)):
            o = box("emark", (.12, -1.196, z), (.085, .012, .125), Y, .004); (put(o, par) if par else None)
        c = lathe("edown", [(.32, 0), (.34, 0), (.34, 1.08), (.32, 1.08)], S); c.rotation_euler = up; c.location = (0, -.6, 0); c = lathe("ebase", [(.33, .02), (.66, .02), (.68, .05), (.68, .14), (.66, .17), (.38, .17), (.35, .22)], D); c.rotation_euler = up; c.location = (0, -.6, 0)

    def pose(self, heat=0.0, grow=0.0, slide=0.0):
        """heat: glow 0 to 1; grow: 1 = the pipes at their longest; slide: sideways shift of the upper half of the joint."""
        self.glow.default_value = heat * .85; self.scale.default_value = min(heat * .4, .3)
        for o, e in self.lights:                                                                         # the shop goes dark while the metal glows
            o.data.energy = e * (1 - .55 * min(heat * 1.25, 1))
        self.hot.scale = (1 + .05 * grow, 1 + .07 * grow, 1 + .03 * grow); self.top.location = (slide, 0, 0); self.hot.location = (slide, *self.HEAD[1:])


def workshop():
    """Mat with a printed grid, lamps and tools far out of focus."""
    m = material("mat", "#0E1B33", 0, .62, .10, .35, 14); n, l = m.node_tree.nodes, m.node_tree.links; tc = n.new("ShaderNodeTexCoord"); br = n.new("ShaderNodeTexBrick"); br.offset = 0; br.inputs["Scale"].default_value = 1; br.inputs["Mortar Size"].default_value = .012; br.inputs["Mortar Smooth"].default_value = .1; br.inputs["Brick Width"].default_value = .8; br.inputs["Row Height"].default_value = .8
    br.inputs["Color1"].default_value = br.inputs["Color2"].default_value = (*rgb("#0F1D38"), 1); br.inputs["Mortar"].default_value = (*rgb("#3C86A8"), 1); l.new(tc.outputs["Object"], br.inputs["Vector"]); l.new(br.outputs["Color"], n["Principled BSDF"].inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(m); bpy.context.object.name = "floor"
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 14, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(material("wall", "#141725", 0, .9))
    red = material("red", "#C4261C", .1, .32, .05, 0, 4, coat=.6); st = material("tool", "#C4C9D0", 1, .22, .08, 0, 6); wood = material("wood", "#5A3A22", 0, .6, .1, .2, 3, (1, 8, 8)); yel = material("yellow", "#E9A81C", 0, .4); tea = material("teal", "#1E8C9A", 0, .4)
    box("shelf", (3, 9.2, 3.55), (16, 1.8, .22), wood, .04)
    for x, w, h, m2 in ((-1.2, 1.1, 1.5, yel), (.6, 2.0, 1.25, red), (2.6, .9, 1.7, tea), (4.2, 1.7, 1.2, red), (6.0, 1.0, 1.6, yel), (7.6, 1.6, 1.1, tea)):
        box("can", (x, 9.1, 3.66 + h / 2), (w, 1.1, h), m2, .08); box("band", (x, 8.53, 3.66 + h * .55), (w * .8, .05, h * .22), st, .01)
    random.seed(4)
    for i in range(7):
        x, z = random.uniform(-7, 7), random.uniform(6.2, 9.5); c = random.choice(["#FFB057", "#FFB057", "#59D8FF", "#FF6A3D"]); bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(.07, .15), location=(x, 12.5, z)); bpy.context.object.data.materials.append(material("lamp", c, emit=random.uniform(30, 70)))
    for i in range(7):                                                                                   # the same shop seen from the side
        y, z = random.uniform(-6, 9), random.uniform(3.0, 7.5); bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(.08, .17), location=(11, y, z)); bpy.context.object.data.materials.append(material("lamp", random.choice(["#FFB057", "#59D8FF", "#FF6A3D"]), emit=random.uniform(20, 45)))
    for i in range(8):
        x, z = random.uniform(-3, 9), random.uniform(1.5, 7); bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(.08, .16), location=(x, -13, z)); bpy.context.object.data.materials.append(material("lamp", random.choice(["#FFB057", "#59D8FF", "#FF6A3D"]), emit=random.uniform(20, 45)))
    for y, w, h, m2 in ((-3.5, 1.6, 2.2, tea), (-1.2, 2.2, 1.6, red), (1.6, 1.3, 2.6, yel), (3.8, 2.0, 1.8, tea), (6.2, 1.6, 2.4, red)):
        box("can2", (9.5, y, h / 2), (1.2, w, h), m2, .08); box("band2", (8.88, y, h * .6), (.05, w * .8, h * .2), st, .01)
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
