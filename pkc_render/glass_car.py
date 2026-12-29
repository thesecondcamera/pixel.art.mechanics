"""A low-poly hatchback that can turn to glass, with the parts a warning light talks about inside it (Blender).

The car looks along +y, x is its right, the wheels touch z = 0. Every painted part shares one control, `xray` (0 paint, 1 glass);
every inner part has its own colour and glow, set per frame with Car.pose()."""
from __future__ import annotations
import math

import bpy
import bmesh
from mathutils import Matrix, Vector

FOG = {"color": (0.05, 0.05, 0.12), "scale": 90.0, "max": .9}


def hexlin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def material(name, color, rough=.6, metal=0.0, emit=0.0, emit_color=None, xray=None, fog=False, rim="#5FE9FF", ghost=.05):
    """xray: a driver value node is made and the shell fades to a rim-lit ghost. fog: fades to FOG with the distance."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); b.name = "B"
    c = hexlin(color) if isinstance(color, str) else color
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    e = hexlin(emit_color) if emit_color else c
    b.inputs["Emission Color"].default_value = (*e, 1); b.inputs["Emission Strength"].default_value = emit
    last = b.outputs[0]
    if xray is not None:
        v = N.new("ShaderNodeValue"); v.name = "xray"; v.outputs[0].default_value = 0.0
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .35
        q = N.new("ShaderNodeMath"); q.operation = "POWER"; L.new(lw.outputs["Facing"], q.inputs[0]); q.inputs[1].default_value = 2.6; p = N.new("ShaderNodeMath"); p.operation = "MULTIPLY_ADD"; L.new(q.outputs[0], p.inputs[0]); p.inputs[1].default_value = .55; p.inputs[2].default_value = ghost * .4
        tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*hexlin(rim), 1); em.inputs[1].default_value = .9
        g = N.new("ShaderNodeMixShader"); L.new(p.outputs[0], g.inputs[0]); L.new(tr.outputs[0], g.inputs[1]); L.new(em.outputs[0], g.inputs[2])
        mx = N.new("ShaderNodeMixShader"); L.new(v.outputs[0], mx.inputs[0]); L.new(last, mx.inputs[1]); L.new(g.outputs[0], mx.inputs[2]); last = mx.outputs[0]
    if fog:
        cd = N.new("ShaderNodeCameraData"); a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; a.inputs[1].default_value = -1 / FOG["scale"]; L.new(cd.outputs["View Distance"], a.inputs[0])
        x = N.new("ShaderNodeMath"); x.operation = "EXPONENT"; L.new(a.outputs[0], x.inputs[0])
        s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY_ADD"; L.new(x.outputs[0], s.inputs[0]); s.inputs[1].default_value = -FOG["max"]; s.inputs[2].default_value = FOG["max"]
        em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*FOG["color"], 1)
        mx = N.new("ShaderNodeMixShader"); L.new(s.outputs[0], mx.inputs[0]); L.new(last, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); last = mx.outputs[0]
    L.new(last, out.inputs[0])
    if emit < 9 or name.startswith("fx_"):                 # what only looks bright is not sampled as a lamp: twice as fast
        m.cycles.emission_sampling = "NONE"
    return m


class Mesh:
    """Collects boxes, tubes and quads of many materials into one object."""
    def __init__(self):
        self.v, self.f, self.m, self.mats = [], [], [], []

    def _mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def poly(self, vs, fs, mat):
        k = len(self.v); self.v += [tuple(x) for x in vs]; i = self._mat(mat)
        for f in fs:
            self.f.append([k + j for j in f]); self.m.append(i)
        return self

    def quad(self, a, b, c, d, mat):
        return self.poly([a, b, c, d], [(0, 1, 2, 3)], mat)

    def box(self, c, s, mat, taper=1.0, rot=0.0):
        x, y, z = (k / 2 for k in s); vs = []
        for sz, k in ((-z, 1), (z, taper)):
            for sx, sy in ((-x, -y), (x, -y), (x, y), (-x, y)):
                p = Vector((sx * k, sy * k, 0)); p.rotate(Matrix.Rotation(rot, 3, "Z")); vs.append((c[0] + p.x, c[1] + p.y, c[2] + sz))
        return self.poly(vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)

    def tube(self, a, b, r0, mat, r1=None, n=12):
        a, b = Vector(a), Vector(b); r1 = r0 if r1 is None else r1; q = (b - a).to_track_quat("Z", "Y"); vs = []
        for p, r in ((a, r0), (b, r1)):
            for i in range(n):
                w = Vector((math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r, 0)); w.rotate(q); vs.append(p + w)
        return self.poly(vs, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat)

    def pipe(self, pts, r, mat, n=8):
        for a, b in zip(pts, pts[1:]):
            self.tube(a, b, r, mat, n=n)
        return self

    def build(self, name, smooth=False, parent=None):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m); me.polygons.foreach_set("use_smooth", [smooth] * len(self.f)); me.update()
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o


def loft(rings):
    n = len(rings[0]); vs = [p for r in rings for p in r]; k = len(rings)
    fs = [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    for j in range(k - 1):
        fs += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    return vs, fs


WHEELS = {"rl": (-.80, -1.27), "rr": (.80, -1.27), "fl": (-.80, 1.22), "fr": (.80, 1.22)}
R = .335
INNER = {"oil": "#4E6488", "block": "#7FA0C8", "piston": "#DDE8F5", "head": "#5F7FA8", "crank": "#B8C8DC", "radiator": "#4FA8FF", "battery": "#4A7CFF", "alternator": "#FFB02E", "belt": "#33405C", "exhaust": "#8FA2BC", "cat": "#C9D3E0"}


class Car:
    def __init__(self, paint="#12C9D6", roof="#F4F1E4"):
        sc = bpy.context.scene; self.root = bpy.data.objects.new("car", None); sc.collection.objects.link(self.root)
        self.body = bpy.data.objects.new("body", None); sc.collection.objects.link(self.body); self.body.parent = self.root
        M = lambda *a, **k: material(*a, xray=0, **k)
        self.shell = dict(paint=M("paint", paint, .28), roof=M("roof", roof, .3), glass=M("glass", "#0B1230", .08), dark=M("dark", "#141826", .5),
                          chrome=M("chrome", "#C8D2E0", .25, .8), tail=M("tail", "#7A0712", .4, emit=1.0, emit_color="#FF1A2B", ghost=.22, rim="#FF3040"),
                          head=M("headlight", "#FFF3CF", .3, emit=6.0, ghost=.18, rim="#FFF3CF"), amber=M("amber", "#5A2C04", .4, emit=0.0, emit_color="#FF9A1A", ghost=.2, rim="#FF9A1A"),
                          plate=M("plate", "#F6F2DF", .5, emit=.35))
        self.solid = dict(rim=material("rim", "#E9EEF7", .3, .3), skin=material("helmet", "#FFD93B", .35), visor=material("visor", "#10152B", .1), suit=material("suit", "#E04AAA", .7), hub=material("hub", "#5A6480", .4))
        self.tire = {k: material("tyre_" + k, "#171923", .85, emit=0.0, emit_color="#FFB81A", xray=0, rim="#8FA8D8", ghost=.12) for k in WHEELS}
        self.inner = {k: material("in_" + k, c, .4, .1, emit=.35, xray=0, rim=c, ghost=.16) for k, c in INNER.items()}
        self._shell(); self._cabin(); self._wheels(); self._engine(); self._seats()

    # ------------------------------------------------------------------------------------------------ the shell
    def _shell(self):
        S = self.shell; st = [(-2.00, .40, .84, .74), (-1.93, .29, .95, .81), (-1.3, .23, .98, .865), (0, .22, .95, .88), (.85, .22, .935, .875), (1.45, .24, .87, .85), (1.85, .28, .77, .79), (2.02, .38, .64, .70)]
        rings = [[(-w * .90, y, a), (w * .90, y, a), (w, y, a + .13), (w, y, b - .14), (w * .92, y, b), (-w * .92, y, b), (-w, y, b - .14), (-w, y, a + .13)] for y, a, b, w in st]
        m = Mesh().poly(*loft(rings), S["paint"]); o = m.build("shell", parent=self.body)
        bev = o.modifiers.new("b", "BEVEL"); bev.width = .035; bev.segments = 2; bev.limit_method = "ANGLE"; bev.angle_limit = .5
        cut = Mesh()
        for x, y in WHEELS.values():
            s = 1 if x > 0 else -1; cut.tube((s * .62, y, R + .01), (s * 1.1, y, R + .01), R + .085, S["dark"], n=20)
        c = cut.build("arches", parent=self.body); c.hide_render = True; c.hide_viewport = True
        bo = o.modifiers.new("c", "BOOLEAN"); bo.object = c; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
        d = Mesh()
        d.box((0, -1.995, .40), (1.50, .09, .16), S["dark"]).box((0, 2.0, .37), (1.36, .10, .14), S["dark"]).box((0, 2.0, .53), (.72, .07, .09), S["dark"])
        for s in (-1, 1):
            d.box((s * .60, -1.985, .76), (.24, .06, .22), S["tail"]).box((s * .60, -1.99, .62), (.24, .055, .045), S["amber"])
            d.box((s * .52, 1.955, .655), (.27, .13, .13), S["head"]).box((s * .725, 1.90, .60), (.07, .14, .09), S["amber"])
            d.box((s * .875, .05, .27), (.05, 1.75, .10), S["dark"]).box((s * .885, -.02, .80), (.02, .16, .03), S["chrome"])
            d.box((s * .96, .62, 1.00), (.17, .10, .12), S["roof"]).box((s * .884, -.62, .60), (.006, .012, .5), S["dark"]).box((s * .884, .52, .60), (.006, .012, .5), S["dark"])
        d.box((0, -2.015, .60), (.46, .03, .13), S["plate"]).box((0, 2.055, .43), (.44, .02, .11), S["plate"]).build("trim", parent=self.body)

    def _cabin(self):
        S = self.shell
        B = [(-.79, -1.90, .95), (.79, -1.90, .95), (.79, .98, .92), (-.79, .98, .92)]; T = [(-.61, -1.52, 1.46), (.61, -1.52, 1.46), (.60, .18, 1.46), (-.60, .18, 1.46)]
        c = Mesh().poly(B + T, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], S["paint"]).poly([(x * 1.02, y, z + .001) for x, y, z in T], [(0, 1, 2, 3)], S["roof"])
        o = c.build("cabin", parent=self.body)
        g = Mesh().box((0, -.67, 1.475), (1.16, 1.60, .05), S["roof"], .94)

        def pane(a, b, c_, d, u0, u1, v0, v1):
            a, b, c_, d = map(Vector, (a, b, c_, d)); n = (b - a).cross(d - a).normalized() * .012
            P = lambda u, v: (a.lerp(b, u)).lerp(d.lerp(c_, u), v) + n
            g.quad(P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1), S["glass"])
        pane(B[0], B[1], T[1], T[0], .09, .91, .16, .90); pane(B[2], B[3], T[3], T[2], .07, .93, .10, .92)
        pane(B[1], B[2], T[2], T[1], .07, .47, .12, .88); pane(B[1], B[2], T[2], T[1], .51, .90, .12, .88)
        pane(B[3], B[0], T[0], T[3], .10, .49, .12, .88); pane(B[3], B[0], T[0], T[3], .53, .93, .12, .88)
        g.box((0, -1.66, 1.47), (1.10, .20, .035), S["dark"]).build("windows", parent=self.body)

    def _wheels(self):
        self.wheels, self.tyres = {}, {}
        for k, (x, y) in WHEELS.items():
            s = 1 if x > 0 else -1; n = 28; prof = [(-.105, .20), (-.11, .29), (-.075, .335), (.075, .335), (.11, .29), (.105, .20)]
            rings = [[(p, math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r) for i in range(n)] for p, r in prof]
            vs, fs = loft(rings); t = Mesh().poly(vs, fs[2:], self.tire[k]).build("tyre_" + k, True, self.root); t.location = (x, y, R)
            t["base"] = [c for v in t.data.vertices for c in v.co]; self.tyres[k] = t
            w = Mesh().tube((-.09, 0, 0), (.095 * s, 0, 0), .21, self.solid["hub"], n=20)
            for i in range(5):
                a = 2 * math.pi * i / 5; w.poly([(s * .115, math.cos(a + q) * r, math.sin(a + q) * r) for q, r in ((-.45, .05), (-.20, .205), (.20, .205), (.45, .05))], [(0, 1, 2, 3)], self.solid["rim"])
            w.tube((s * .10, 0, 0), (s * .125, 0, 0), .055, self.solid["rim"])
            o = w.build("rim_" + k, False, self.root); o.location = (x, y, R); self.wheels[k] = o

    def _seats(self):
        s = Mesh(); d = self.solid
        for x in (-.34, .34):
            s.box((x, -.28, .52), (.44, .46, .12), self.inner["belt"]).box((x, -.52, .80), (.44, .12, .56), self.inner["belt"])
        s.build("seats", parent=self.body)
        h = Mesh().box((-.34, -.36, .78), (.36, .24, .46), d["suit"], .8)
        for a, b in (((-.50, -.30, .92), (-.44, .10, .88)), ((-.18, -.30, .92), (-.24, .10, .88))):
            h.tube(a, b, .055, d["suit"])
        h.build("driver", parent=self.body); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.17); me = bpy.data.meshes.new("helmet"); bm.to_mesh(me); bm.free(); me.materials.append(d["skin"])
        self.helmet = bpy.data.objects.new("helmet", me); bpy.context.scene.collection.objects.link(self.helmet); self.helmet.parent = self.body; self.helmet.location = (-.34, -.34, 1.18)
        v = Mesh().box((0, .11, .02), (.27, .13, .09), d["visor"]).build("visor", parent=self.helmet)
        w = Mesh().tube((-.34, .10, .88), (-.34, .14, .90), .15, self.inner["belt"], n=16).build("wheel", parent=self.body)

    # ------------------------------------------------------------------------------------------- what is inside
    def _engine(self):
        I = self.inner; g = {}
        self.eng = bpy.data.objects.new("engine", None); bpy.context.scene.collection.objects.link(self.eng); self.eng.parent = self.body
        y0, dy = .66, .175; self.cyl_y = [y0 + dy * i for i in range(4)]
        ghost = material("sleeve", "#7FA0C8", .3, xray=0, rim="#8FC8FF", ghost=.10); ghost.node_tree.nodes["xray"].outputs[0].default_value = 1.0
        b = Mesh().box((0, y0 + 1.5 * dy, .43), (.34, .74, .05), I["block"])
        for y in self.cyl_y:
            b.tube((0, y, .45), (0, y, .74), .083, ghost, n=14)
        b.build("block", parent=self.eng)
        Mesh().box((0, y0 + 1.5 * dy, .775), (.30, .76, .075), I["head"]).box((0, y0 + 1.5 * dy, .825), (.18, .70, .035), I["block"]).build("head", parent=self.eng)
        Mesh().box((0, y0 + 1.5 * dy, .275), (.36, .70, .09), I["oil"], 1.12).build("pan", parent=self.eng)
        self.crank = Mesh().tube((0, y0 - .12, 0), (0, y0 + 3.7 * dy, 0), .03, I["crank"]).build("crank", parent=self.eng); self.crank.location = (0, 0, .385)
        self.pistons = []
        for i, y in enumerate(self.cyl_y):
            m = material(f"piston{i}", INNER["piston"], .3, .2, emit=.4, xray=0, rim=INNER["piston"], ghost=.16); I[f"piston{i}"] = m
            p = Mesh().tube((0, 0, -.05), (0, 0, .05), .076, m, n=14).box((0, 0, -.13), (.035, .03, .16), I["crank"]).build(f"piston{i}", parent=self.eng); p.location = (0, y, .6); self.pistons.append(p)
        r = Mesh().box((0, 1.70, .52), (1.02, .05, .40), I["radiator"])
        for i in range(12):
            r.box((-.46 + .0836 * i, 1.73, .52), (.022, .03, .38), I["head"])
        r.box((0, 1.70, .735), (1.06, .09, .05), I["block"]).box((0, 1.70, .315), (1.06, .09, .05), I["block"]).pipe([(.36, 1.68, .73), (.30, 1.45, .80), (.10, 1.24, .78)], .035, I["radiator"]).tube((-.30, 1.70, .755), (-.30, 1.70, .80), .055, I["crank"]).build("radiator", parent=self.body)
        self.fan = Mesh(); [self.fan.box((math.cos(a) * .09, 0, math.sin(a) * .09), (.16 if i % 2 == 0 else .05, .012, .05 if i % 2 == 0 else .16), I["crank"]) for i, a in enumerate((0, math.pi / 2, math.pi, 3 * math.pi / 2))]
        self.fan = self.fan.build("fan", parent=self.body); self.fan.location = (0, 1.60, .52)
        t = Mesh().box((.52, 1.02, .67), (.24, .36, .24), I["battery"]).box((.52, 1.02, .80), (.25, .37, .03), I["belt"])
        t.tube((.52, .92, .81), (.52, .92, .86), .03, I["alternator"]).tube((.52, 1.12, .81), (.52, 1.12, .86), .03, I["belt"]); t.build("battery", parent=self.body)
        self.alt_c = (-.34, 1.18, .60); a = Mesh().tube((-.34, 1.02, .60), (-.34, 1.28, .60), .115, I["alternator"], n=16)
        for i in range(8):
            q = 2 * math.pi * i / 8; a.box((-.34 + math.cos(q) * .118, 1.15, .60 + math.sin(q) * .118), (.02, .20, .02), I["belt"])
        a.build("alternator", parent=self.body)
        self.pulley = Mesh().tube((0, -.015, 0), (0, .015, 0), .06, I["crank"], n=6).build("pulley", parent=self.body); self.pulley.location = (-.34, 1.32, .60)
        self.belt_pts = [(-.34, 1.32, .67), (0, 1.32, .47), (.06, 1.32, .385), (0, 1.32, .30), (-.36, 1.32, .535)]
        Mesh().pipe(self.belt_pts + self.belt_pts[:1], .016, I["belt"], 6).build("belt", parent=self.body)
        self.wire = [(-.34, 1.10, .74), (-.10, 1.36, .84), (.30, 1.34, .86), (.52, 1.12, .88)]
        Mesh().pipe(self.wire, .018, I["alternator"], 6).build("wire", parent=self.body)
        self.exh = [(.18, .92, .62), (.24, .80, .40), (.22, .45, .20), (.22, .20, .19)]
        Mesh().pipe(self.exh, .042, I["exhaust"]).pipe([(.22, -.42, .19), (.22, -1.35, .20), (.44, -1.50, .33)], .042, I["exhaust"]).tube((.44, -1.42, .33), (.44, -1.84, .33), .09, I["exhaust"]).tube((.44, -1.84, .33), (.44, -2.05, .33), .038, I["belt"]).build("exhaust", True, self.body)
        self.cat_c = (.22, -.11, .20); Mesh().tube((.22, .22, .19), (.22, .10, .20), .045, I["cat"], .13).tube((.22, .10, .20), (.22, -.32, .20), .13, I["cat"], n=16).tube((.22, -.32, .20), (.22, -.44, .19), .13, I["cat"], .045).build("cat", True, self.body)

    # ------------------------------------------------------------------------------------------------ per frame
    def set_inner(self, key, color=None, glow=None, ghost=0.0):
        self.inner[key].node_tree.nodes["xray"].outputs[0].default_value = ghost; b = self.inner[key].node_tree.nodes["B"]
        if color is not None:
            c = hexlin(color) if isinstance(color, str) else color
            b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Emission Color"].default_value = (*c, 1)
        if glow is not None:
            b.inputs["Emission Strength"].default_value = glow

    def pose(self, xray=0.0, dist=0.0, rev=0.0, steer=0.0, x=0.0, y=0.0, yaw=0.0, bob=0.0, pitch=0.0, roll=0.0, brake=0.0, hazard=0.0, lamps=1.0, flat=None, flat_k=0.0, tyre_glow=0.0, shake=0.0, look=0.0, wheel_ghost=None):
        self.root.location = (x, y, 0); self.root.rotation_euler = (0, 0, yaw); self.body.location = (0, 0, bob); self.body.rotation_euler = (pitch, roll, 0)
        for k, m in self.shell.items():
            m.node_tree.nodes["xray"].outputs[0].default_value = xray
        self.shell["tail"].node_tree.nodes["B"].inputs["Emission Strength"].default_value = (1.2 + 7 * brake) * lamps; self.shell["head"].node_tree.nodes["B"].inputs["Emission Strength"].default_value = 7 * lamps
        self.shell["amber"].node_tree.nodes["B"].inputs["Emission Strength"].default_value = 9 * hazard
        for k, o in self.wheels.items():
            a = steer if k[0] == "f" else 0.0; o.rotation_euler = (-dist / R, 0, a); self.tyres[k].rotation_euler = (0, 0, a); drop = flat_k * .085 if k == flat else 0.0; o.location.z = R - drop
            if k == flat:
                t = self.tyres[k]; base = t["base"]; co = []
                for i in range(0, len(base), 3):
                    px, py, pz = base[i], base[i + 1], base[i + 2] - drop; under = max(-R + .012 - pz, 0)
                    if pz < -.1:
                        px *= 1 + 5.5 * drop * min((-.1 - pz) / .2, 1); py *= 1 + 1.2 * drop
                    co += [px, py, pz + under]
                t.data.vertices.foreach_set("co", co); t.data.update()
        for k, m in self.tire.items():
            m.node_tree.nodes["xray"].outputs[0].default_value = wheel_ghost[1] if wheel_ghost and wheel_ghost[0] == k else 0.0; self.wheels[k].hide_render = bool(wheel_ghost and wheel_ghost[0] == k and wheel_ghost[1] > .6); self.tyres[k].hide_render = bool(wheel_ghost and wheel_ghost[0] == k and wheel_ghost[1] > .85)
            m.node_tree.nodes["B"].inputs["Emission Strength"].default_value = tyre_glow if k == flat else 0.0
        ph = rev; self.crank.rotation_euler = (0, ph, 0); self.fan.rotation_euler = (0, ph * .7, 0); self.pulley.rotation_euler = (0, ph * 1.6, 0)
        for i, p in enumerate(self.pistons):
            p.location.z = .60 + .065 * math.cos(ph + (0, math.pi, math.pi, 0)[i])
        self.eng.location = (shake * math.sin(ph * 1.3), 0, abs(shake * math.cos(ph * .9))); self.helmet.rotation_euler = (0, 0, look)
