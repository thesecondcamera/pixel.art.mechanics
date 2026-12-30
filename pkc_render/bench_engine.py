"""A kart engine sliced in half on the bench: painted cut faces, moving piston, valves and throttle, an exhaust open at the front,
drops of fuel, puffs of air and a marshmallow on a skewer where the flame comes out."""
from __future__ import annotations
import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union

from pkc_render.bench import box, circle, fillet, lathe, light, material, plate, rgb, tube

ZC, THROW, ROD, BORE, DECK, VX = 1.25, .42, 1.25, .58, 3.25, .29; UP = (math.pi / 2, 0, 0); PIN_Y = -.02


def bez(ps, n=14):
    """Smooth curve through points (Catmull-Rom)."""
    ps = [Vector(p) for p in ps]; q = [2 * ps[0] - ps[1], *ps, 2 * ps[-1] - ps[-2]]; out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        out += [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for u in (i / n for i in range(n))]
    return out + [ps[-1]]


OUT = bez([(VX, -.02, 3.55), (VX + .05, -.03, 3.74), (.62, -.04, 3.90), (.98, -.06, 3.93), (1.24, -.16, 3.72), (1.36, -.42, 3.05), (1.36, -.85, 2.25), (1.28, -1.25, 1.55), (1.05, -1.46, 1.16), (.72, -1.50, 1.05), (.50, -1.50, 1.05)])
IN = bez([(-2.05, -.04, 4.02), (-1.5, -.04, 4.0), (-.98, -.04, 3.93), (-.62, -.03, 3.90), (-VX - .05, -.03, 3.74), (-VX, -.02, 3.55)])
NOZZLE, MALLOW, DISC = Vector((.50, -1.50, 1.05)), Vector((-1.02, -1.50, 1.20)), Vector((-1.45, -.03, 3.995))


def along(path, u):
    x = min(max(u, 0), 1) * (len(path) - 1); i = min(int(x), len(path) - 2); return path[i].lerp(path[i + 1], x - i)


def pipe(name, pts, r0, r1, mat, open_deg=0, ny=(0, -1, 0)):
    """A pipe with a wall; open_deg: how much of it is cut away on the side of ny. Stores 0..1 along the pipe as an attribute."""
    bm = bmesh.new(); lay = bm.verts.layers.float.new("along"); full = open_deg == 0; k = 48 if full else 36; rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = Vector(ny); n = (n - t * n.dot(t)).normalized(); b = t.cross(n); h = math.radians(open_deg / 2); row = []
        an = [2 * math.pi * j / k for j in range(k)] if full else [h + (2 * math.pi - 2 * h) * j / k for j in range(k + 1)]
        for r in (r1, r0):
            ring = [bm.verts.new(p + r * (math.cos(a) * n + math.sin(a) * b)) for a in an]
            for v in ring:
                v[lay] = i / (len(pts) - 1)
            row.append(ring)
        rows.append(row)
    m = len(rows[0][0])
    for A, B in zip(rows, rows[1:]):
        for s in (0, 1):
            for j in range(m if full else m - 1):
                bm.faces.new((A[s][j], A[s][(j + 1) % m], B[s][(j + 1) % m], B[s][j]))
        if not full:
            for j in (0, m - 1):
                bm.faces.new((A[0][j], A[1][j], B[1][j], B[0][j]))
    for R in (rows[0], rows[-1]):
        for j in range(m if full else m - 1):
            bm.faces.new((R[0][j], R[0][(j + 1) % m], R[1][(j + 1) % m], R[1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.6); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def slab(name, geo, y0, y1, mat, bevel=.02):
    for i, g in enumerate(geo.geoms if hasattr(geo, "geoms") else [geo]):
        if g.area > .004:
            plate(f"{name}{i}", [list(g.exterior.coords)[:-1], *[list(h.coords)[:-1] for h in g.interiors]], y1 - y0, mat, bevel, (0, (y0 + y1) / 2, 0))


def crown(th):
    return ZC + THROW * math.cos(th) + math.sqrt(ROD ** 2 - (THROW * math.sin(th)) ** 2) + .26


class Kart:
    def __init__(self):
        S = material("ksteel", "#D3D7DE", 1, .22, .05, .05, 5, wear="#F2F4F7"); A = material("kcast", "#A9B1BC", .9, .48, .10, .9, 9, wear="#D5DAE1"); D = material("kdark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); Z = material("kbolt", "#6E7682", 1, .30, .08, .05, 9, wear="#DDE2E8")
        O = material("kcut", "#E8641C", .1, .30, .05, .04, 5, coat=.6); L = material("kliner", "#8E959F", 1, .30, .06, .05, 12, (1, 1, 14)); W = material("kwhite", "#EDEAE2", 0, .25, .05, 0, 5, coat=.5); B = material("kbrass", "#D9A441", 1, .25, .06, .05, 6); K = material("krub", "#17181C", 0, .55, .08, .3, 14); P = material("kpiston", "#C9CED6", 1, .27, .05, .12, 7, wear="#F2F4F7")
        E = lambda nm, loc=(0, 0, 0): (lambda o: (bpy.context.collection.objects.link(o), setattr(o, "location", loc), o)[2])(bpy.data.objects.new(nm, None))

        def up(o, loc=(0, 0, 0), par=None):
            o.rotation_euler = UP; o.location = loc
            if par:
                o.parent = par
            return o
        # the block: one drawing, cut into a painted face, a front layer with the ports and a deep layer with the bore
        fins = [rect(-1.02, z, 1.02, z + .075) for z in (2.28, 2.45, 2.62, 2.79, 2.96)] + [rect(-1.06, z, 1.06, z + .075) for z in (3.42, 3.60)]
        solid = unary_union([Point(0, ZC).buffer(1.0, 48), rect(-.80, 1.7, .80, DECK), rect(-.96, 3.14, .96, 3.36), rect(-.94, DECK, .94, 4.18), rect(-1.02, 3.72, 1.02, 4.12), *fins, rect(-1.05, .16, 1.05, .55)]).buffer(-.02).buffer(.04).buffer(-.02)
        bore = unary_union([rect(-BORE, 1.4, BORE, DECK + .04), Point(0, ZC).buffer(.80, 48)]); room = Polygon([(-BORE, DECK), (-BORE, DECK + .05), (-.47, 3.53), (.47, 3.53), (BORE, DECK + .05), (BORE, DECK)])
        ports = [LineString([(p.x, p.z) for p in q]).buffer(.165, cap_style=2) for q in ([v for v in OUT if v.x < 1.15 and v.z > 3.4], [v for v in IN if v.x > -1.2])]
        holes = unary_union([bore, room, *ports, rect(-.075, 3.5, .075, 4.3)])
        face = solid.difference(holes); slab("cut", face, -.035, .0, O, .008); slab("front", face, .0, .20, A, .012); slab("deep", solid.difference(bore), .20, 1.05, A, .02); slab("back", Point(0, ZC).buffer(.85), .78, .9, A, .01)
        gasket = rect(-.955, 3.24, .955, 3.262).difference(rect(-BORE, 3.2, BORE, 3.3)); slab("gasket", gasket, -.05, .02, Z, .004)
        pipe("liner", [Vector((0, 0, 1.72)), Vector((0, 0, 2.5)), Vector((0, 0, DECK))], BORE - .002, BORE + .06, L, 178)
        for x in (-.86, .86):
            for z in (.36,):
                plate("foot", [circle(.10, 6, x, z)], .12, Z, .014, (0, -.09, 0)); lathe("fw", [(.02, 0), (.15, 0), (.15, -.025), (.02, -.025)], S, (x, -.035, z), 40)
        for x in (-.84, .84):
            up(lathe("stud", [(.02, 0), (.05, 0), (.05, .22), (.02, .24)], S, n=24), (x, .22, 4.10)); up(plate("nut", [circle(.105, 6)], .11, Z, .014), (x, .22, 4.22))
        box("base", (0, .45, .08), (2.5, 1.7, .16), D, .04)
        # crank, rod, piston
        self.crank = E("crank", (0, .30, ZC)); cw = unary_union([Point(0, 0).buffer(.33), Point(0, THROW).buffer(.20), Polygon([(-.25, .1), (-.17, THROW), (.17, THROW), (.25, .1)]), Point(0, 0).buffer(.68, 48).intersection(rect(-.7, -.7, .7, -.08))]).buffer(-.03).buffer(.06).buffer(-.03)
        q = [plate("web", [list(cw.exterior.coords)[:-1]], .16, S, .025), lathe("main", [(.02, -.12), (.15, -.12), (.17, -.10), (.17, .5), (.02, .5)], D), lathe("cpin", [(.02, -.52), (.10, -.52), (.12, -.50), (.12, 0), (.02, 0)], D, (0, 0, THROW), 40)]
        for o in q:
            o.parent = self.crank
        self.rod = E("rod", (0, PIN_Y, ZC)); rd = unary_union([Point(0, 0).buffer(.21), Point(0, ROD).buffer(.15), Polygon([(-.12, 0), (-.075, ROD), (.075, ROD), (.12, 0)])]).buffer(-.03).buffer(.06).buffer(-.03); r = plate("rodp", [list(rd.exterior.coords)[:-1], circle(.122, 40)[::-1]], .15, Z, .02); r.parent = self.rod; g = plate("groove", [fillet([(-.045, .28), (.045, .28), (.03, 1.02), (-.03, 1.02)], .02, 4)], .16, D, .006); g.parent = self.rod
        self.pist = E("pist"); pr = [(.02, .26), (.50, .26), (.555, .245), (.565, .20), (.565, .17), (.535, .17), (.535, .13), (.565, .13), (.565, .07), (.535, .07), (.535, .03), (.565, .03), (.565, -.26), (.545, -.28), (.02, -.28)]; up(lathe("piston", pr[::-1], P), par=self.pist)
        for z in (.15, .05):
            up(lathe("ring", [(.53, z - .015), (.572, z - .015), (.572, z + .015), (.53, z + .015)], D, ring=True), par=self.pist)
        o = lathe("gudgeon", [(.02, -.575), (.10, -.575), (.115, -.56), (.115, -.4), (.02, -.4)], D, n=40); o.parent = self.pist
        # valves, springs, plug
        self.valves = []
        for s in (-1, 1):
            v = E("valve", (s * VX, 0, 3.53)); self.valves.append(v); up(lathe("v", [(.02, -.045), (.205, -.045), (.215, -.02), (.19, .015), (.09, .06), (.034, .13), (.030, 1.12), (.02, 1.13)], S, n=56), par=v); up(lathe("ret", [(.02, 1.02), (.15, 1.02), (.165, 1.04), (.165, 1.07), (.05, 1.09), (.02, 1.09)], O, n=48), par=v)
            c = tube("spring", [(.125 * math.cos(a), .125 * math.sin(a), .36 * a / (12 * math.pi)) for a in (2 * math.pi * k / 24 for k in range(145))], .021, S); c.location = (s * VX, 0, 4.18); v["spring"] = c.name; up(lathe("guide", [(.035, 0), (.075, 0), (.075, .1), (.035, .1)], B, n=32), (s * VX, 0, 4.17))
        up(lathe("plug", [(.02, 0), (.030, 0), (.030, .12), (.02, .12)], S, n=24), (0, -.01, 3.45)); up(lathe("thread", [(.02, 0), (.068, 0), (.072, .02), (.072, .46), (.02, .46)], B, n=32), (0, -.01, 3.55)); up(plate("phex", [circle(.13, 6, a0=.5)], .16, Z, .015), (0, -.01, 4.10)); up(lathe("cer", [(.02, 0), (.085, 0), (.085, .05), (.07, .07), (.08, .09), (.066, .11), (.076, .13), (.06, .15), (.055, .42), (.02, .42)], W, n=40), (0, -.01, 4.18)); up(lathe("cap", [(.02, 0), (.10, 0), (.115, .02), (.115, .20), (.08, .24), (.02, .25)], K, n=40), (0, -.01, 4.52)); tube("lead", bez([(0, -.01, 4.74), (.05, .1, 4.95), (.35, .5, 5.05), (.9, 1.0, 4.7), (1.1, 1.3, 3.6)]), .045, K); tube("gnd", [(.062, -.01, 3.56), (.062, -.01, 3.40), (.05, -.01, 3.385), (-.02, -.01, 3.385)], .014, S)
        self.arc = tube("arc", [(0, -.03, 3.45), (.018, -.05, 3.43), (-.012, -.04, 3.415), (.006, -.03, 3.39)], .010, material("karc", "#9FD8FF", emit=60)); d = bpy.data.lights.new("arcl", "POINT"); d.color = rgb("#8FC8FF"); d.shadow_soft_size = .05; self.arcl = bpy.data.objects.new("arcl", d); self.arcl.location = (0, -.30, 3.40); bpy.context.collection.objects.link(self.arcl)
        # intake with throttle, exhaust
        pipe("intake", [v for v in IN if v.x < -.97], .165, .215, A, 170); pipe("trumpet", bez([(-2.02, -.04, 4.018), (-2.12, -.04, 4.02), (-2.2, -.04, 4.024)], 5), .20, .245, S, 0); pipe("iflange", [Vector((-1.10, -.04, 3.955)), Vector((-1.0, -.04, 3.935))], .2, .31, Z, 170)
        self.disc = E("disc", tuple(DISC)); o = plate("dd", [fillet([(-.16, -.016), (.16, -.016), (.16, .016), (-.16, .016)], .008, 3)], .30, B, .006); o.parent = self.disc; o = lathe("shaft", [(.02, -.17), (.04, -.17), (.045, -.16), (.045, .30), (.02, .30)], S, n=28); o.parent = self.disc
        X = self.exh = material("kexh", "#B9A58A", 1, .26, .07, .10, 5); n, l = X.node_tree.nodes, X.node_tree.links; b = n["Principled BSDF"]; at = n.new("ShaderNodeAttribute"); at.attribute_name = "along"; cr = n.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position, e[1].position = .05, 1; e[0].color, e[1].color = (*rgb("#C8CDD4"), 1), (*rgb("#5A3A30"), 1)
        for x, c in ((.30, "#C98A3A"), (.48, "#B0568A"), (.62, "#5B57B0"), (.78, "#4C7FB6")):
            z = e.new(x); z.color = (*rgb(c), 1)
        l.new(at.outputs["Fac"], cr.inputs[0]); l.new(cr.outputs[0], b.inputs["Base Color"]); mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .45; mr.inputs["From Max"].default_value = 1.0; l.new(at.outputs["Fac"], mr.inputs[0]); gl = n.new("ShaderNodeMath"); gl.operation = "MULTIPLY"; l.new(mr.outputs[0], gl.inputs[0]); gl.inputs[1].default_value = 0; l.new(gl.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (1.0, .055, .0, 1); self.glow = gl.inputs[1]
        ex = [v for v in OUT if v.x > .97 or v.z < 3.4]; self.ex = ex; m = int(len(ex) * .74); o = pipe("exh", ex[:m + 1], .165, .215, X, 150)
        for v in o.data.attributes["along"].data:
            v.value *= .74
        o = pipe("tip", ex[m:], .165, .218, X, 0)
        for v in o.data.attributes["along"].data:
            v.value = .74 + .26 * v.value
        pipe("oflange", [Vector((.98, -.05, 3.935)), Vector((1.06, -.075, 3.90))], .2, .31, Z, 150)
        i = min(range(m), key=lambda j: abs(ex[j].z - 2.45)); p = ex[i]; tube("stay", [tuple(p + Vector((0, .20, 0))), (p.x - .05, .15, p.z), (.95, .3, p.z)], .035, Z)
        # marshmallow
        M = material("kmallow", "#F6EFE4", 0, .75, .1, .25, 5); n, l = M.node_tree.nodes, M.node_tree.links; b = n["Principled BSDF"]; b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (.1, .06, .04); nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5; nz.inputs["Detail"].default_value = 6; tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["Object"], nz.inputs["Vector"]); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sp.inputs[0])
        ma = n.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; l.new(sp.outputs[1], ma.inputs[0]); ma.inputs[1].default_value = .8; ma.inputs[2].default_value = .0; ad = n.new("ShaderNodeMath"); l.new(ma.outputs[0], ad.inputs[0]); l.new(nz.outputs[0], ad.inputs[1]); a2 = n.new("ShaderNodeMath"); l.new(ad.outputs[0], a2.inputs[0]); a2.inputs[1].default_value = -1; self.brown = a2.inputs[1]
        cr = n.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].position, e[1].position = .0, .85; e[0].color, e[1].color = (*rgb("#F8F2E8"), 1), (*rgb("#2A130A"), 1)
        for x, c in ((.18, "#F0D9A8"), (.38, "#D98F3C"), (.6, "#8A4315")):
            z = e.new(x); z.color = (*rgb(c), 1)
        l.new(a2.outputs[0], cr.inputs[0]); l.new(cr.outputs[0], b.inputs["Base Color"])
        prof = [(.02, -.24), (.17, -.24), (.225, -.225), (.245, -.18), (.25, -.05), (.25, .05), (.245, .18), (.225, .225), (.17, .24), (.02, .24)]; self.mal = lathe("mallow", prof[::-1], M, tuple(MALLOW), 72, 70); self.mal.rotation_euler = (0, 0, -math.pi / 2 - .0); sb = self.mal.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1
        self.stick = E("stick"); o = tube("skewer", [(MALLOW.x + .33, -1.5, 1.20), (MALLOW.x - 1.3, -1.5, 1.20)], .022, S); o = lathe("post", [(.02, 0), (.07, 0), (.07, 1.4), (.02, 1.4)], Z, n=32); up(o, (-1.95, -1.5, 0)); o = up(lathe("pbase", [(.02, 0), (.34, 0), (.36, .03), (.36, .09), (.33, .12), (.02, .12)], D, n=56), (-1.95, -1.5, 0)); box("clamp", (-1.95, -1.5, 1.20), (.2, .2, .18), O, .03)
        # fuel, air, fire light
        F = material("kfuel", "#FF8A00", 0, .12, .02, 0, 4, coat=1, emit=.55); G = material("kair", "#2FC4FF", 0, .3, .05, 0, 4, emit=.6); rnd = random.Random(7); self.fuel, self.air = [], []
        for lst, mt, k, r in ((self.fuel, F, 40, .040), (self.air, G, 44, .033)):
            for i in range(k):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r * rnd.uniform(.75, 1.3)); o = bpy.context.object; o.data.materials.append(mt); bpy.ops.object.shade_smooth(); lst.append(o)
        self.flame = []
        for u, e in ((.15, 1.0), (.75, .8)):
            d = bpy.data.lights.new("fl", "POINT"); d.color = rgb("#FF8A2A"); d.shadow_soft_size = .22; o = bpy.data.objects.new("fl", d); o.location = NOZZLE.lerp(MALLOW, u) + Vector((-.05, -.32, .10)); bpy.context.collection.objects.link(o); self.flame.append((o, e))
        light("kside", (-5.0, -5.5, 3.2), (0, 0, 2.6), 2.0, 260, "#FFE6C8"); self.shop = [(o, o.data.energy) for o in bpy.data.objects if o.type == "LIGHT" and o.name not in ("arcl", "fl", "fl.001")]

    def pose(self, th=0.0, vin=0.0, vex=0.0, gas=1.0, glow=.5, fire=0.0, arc=0.0, brown=0.0, dim=0.0, fuel=(), air=(), mallow=True):
        """th crank angle; vin, vex valve lift 0-1; gas throttle 0-1; fuel, air: points."""
        self.crank.rotation_euler = (0, th, 0); px, pz = THROW * math.sin(th), ZC + THROW * math.cos(th); pin = crown(th) - .26; self.rod.location = (px, PIN_Y, pz); self.rod.rotation_euler = (0, math.atan2(-px, pin - pz), 0); self.pist.location = (0, 0, pin)
        for v, k in zip(self.valves, (vin, vex)):
            v.location.z = 3.53 - .17 * k; bpy.data.objects[v["spring"]].scale = (1, 1, 1 - .45 * k)
        self.disc.rotation_euler = (0, math.radians(8 + 76 * (1 - gas)), 0); self.glow.default_value = glow * .62; self.arc.hide_render = arc < .05; self.arcl.data.energy = 60 * arc; self.brown.default_value = -.72 + .80 * brown
        for o, e in self.flame:
            o.data.energy = 95 * e * fire
        for o, e in self.shop:
            o.data.energy = e * (1 - dim)
        for lst, pts in ((self.fuel, fuel), (self.air, air)):
            for i, o in enumerate(lst):
                o.hide_render = i >= len(pts) or pts[i] is None
                if not o.hide_render:
                    o.location = pts[i]
