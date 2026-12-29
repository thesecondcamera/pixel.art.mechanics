"""A four-stroke single-cylinder kart engine that opens in half (Blender), with its throttle and its exhaust to the tail of the kart.

Local axes: the crank turns round x at the origin, +z is up the cylinder, +y is the front of the kart (intake), -y the back (exhaust).
The half at x < 0 stays; the half at x > 0 slides off and turns to glass. theta: 0 top dead centre, intake 0-180, compression 180-360,
power 360-540, exhaust 540-720 degrees."""
from __future__ import annotations
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from pkc_render.glass_car import Mesh, material

RC, ROD, CROWN, BORE, DECK, ROOF = .075, .21, .045, .095, .335, .368
IN = [(0, .047, ROOF - .01), (0, .058, .425), (0, .105, .462), (0, .20, .470), (0, .335, .470), (0, .62, .470)]
EX = [(0, -.047, ROOF - .01), (0, -.058, .425), (0, -.105, .452), (0, -.20, .450), (0, -.31, .415), (0, -.39, .33), (0, -.46, .22), (0, -.56, .145), (0, -.74, .115), (0, -.98, .12), (0, -1.16, .15), (0, -1.36, .19), (0, -1.58, .235)]
EX_R = [.030, .031, .034, .036, .037, .038, .039, .040, .042, .066, .066, .040, .043]
IN_R = [.030, .031, .034, .036, .040, .046]


def piston_z(th):
    a = math.radians(th); return RC * math.cos(a) + math.sqrt(ROD ** 2 - (RC * math.sin(a)) ** 2)


def lift(th, a, b):
    """0..1 opening of a valve between the angles a and b."""
    u = ((th % 720) - a) / (b - a); return math.sin(math.pi * u) ** .6 if 0 < u < 1 else 0.0


def along(path, s):
    """Point at the fraction s of a path."""
    p = np.array(path, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return np.array([np.interp(min(max(s, 0), 1) * d[-1], d, p[:, i]) for i in range(3)])


def fine(path, rad, n=36):
    """The same path with rounded corners."""
    p = np.array(path, float); t = np.linspace(0, len(p) - 1, n); from scipy.interpolate import PchipInterpolator as C
    k = np.arange(len(p)); return [tuple(float(C(k, p[:, i])(q)) for i in range(3)) for q in t], [float(np.interp(q, k, rad)) for q in t]


class Engine:
    def __init__(self, parent, at, scale):
        self.root = self._empty("engine", parent); self.root.location = at; self.root.scale = (scale,) * 3; self.near = self._empty("near", self.root)
        M = material; X = dict(xray=0, rim="#8FC8FF", ghost=.05)
        self.cut = M("e_cut", "#FF5D6C", .6, emit=.35); self.alu = M("e_alu", "#9FB0CC", .4, .3, emit=.06); self.dark = M("e_dark", "#1B2140", .8, emit=.10); self.steel = M("e_steel", "#E6EEFA", .25, .3, emit=.25); self.crank = M("e_crank", "#7E93BE", .35, .4, emit=.16); self.gold = M("e_gold", "#FFC23A", .35, .2, emit=.4)
        self.pipe = M("e_pipe", "#B9C4D8", .3, .5, emit=.10); self.hot = M("e_hot", "#2A2436", .7, emit=.10); self.valve = {"in": M("e_vin", "#3FD8FF", .3, .1, emit=.5), "ex": M("e_vex", "#FF9A3C", .3, .1, emit=.5)}
        self.shell = {"alu": M("n_alu", "#9FB0CC", .4, .3, **X), "red": M("n_red", "#E8333A", .35, emit=.05, **X), "pipe": M("n_pipe", "#B9C4D8", .3, .5, **X), "black": M("n_black", "#1C2136", .6, **X)}
        self.inp, self.inr = fine(IN, IN_R, 20); self.exp, self.exr = fine(EX, EX_R, 44); self._block(); self._pipes(); self._moving(); self._gas(); self._bake()

    def _bake(self):
        """The cuts are worked out once, not at every frame."""
        dg = bpy.context.evaluated_depsgraph_get(); done = [(o, bpy.data.meshes.new_from_object(o.evaluated_get(dg))) for o in bpy.data.objects if o.name.startswith("solid")]
        for o, me in done:
            o.modifiers.clear(); o.data = me
        for o in [o for o in bpy.data.objects if o.name.startswith(("h1", "h-1", "half1", "half-1"))]:
            bpy.data.objects.remove(o)

    def _empty(self, name, parent):
        o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o

    def _bool(self, o, cutter, op="DIFFERENCE"):
        cutter.hide_render = cutter.hide_viewport = True; m = o.modifiers.new("b", "BOOLEAN"); m.object = cutter; m.operation = op; m.solver = "EXACT"; m.use_self = True; m.material_mode = "TRANSFER"

    def _block(self):
        """Barrel, head and crankcase as one solid, minus everything that is hollow, minus one half."""
        for side, (mat, red, par) in {-1: (self.alu, self.alu, self.root), 1: (self.shell["alu"], self.shell["red"], self.near)}.items():
            in_mat = self.dark if side < 0 else mat; cut_mat = self.cut if side < 0 else mat
            solid = [Mesh().tube((0, 0, .09), (0, 0, DECK), .128, mat, n=28), Mesh().box((0, 0, .435), (.27, .31, .20), red), Mesh().tube((-.13, 0, 0), (.13, 0, 0), .165, mat, n=32)]
            hollow = [Mesh().tube((0, 0, .02), (0, 0, ROOF), BORE, in_mat, n=28), Mesh().tube((-.09, 0, 0), (.09, 0, 0), .135, in_mat, n=32)]
            for path, rad in ((self.inp, self.inr), (self.exp, self.exr)):
                k = next(i for i, p in enumerate(path) if abs(p[1]) > .19); a, b = Vector(path[k - 1]), Vector(path[k]); ps = path[:k] + [tuple(b + (b - a) * 2)]
                for p, q, r in zip(ps, ps[1:], rad):
                    d = (Vector(q) - Vector(p)) * .12; hollow.append(Mesh().tube(Vector(p) - d, Vector(q) + d, r, in_mat, n=14))
            for i, s in enumerate(solid):
                o = s.build(f"solid{side}{i}", parent=par)
                for j, h in enumerate(hollow):
                    self._bool(o, h.build(f"h{side}{i}{j}", parent=par))
                self._bool(o, Mesh().box((-side * 1.0, 0, .3), (2.0, 2, 2), cut_mat).build(f"half{side}{i}", parent=par))
            fins = Mesh()
            for i in range(6):
                self._half(fins, (0, 0, .165 + .030 * i), "z", .126, .185, .012, mat, side, cut_mat)
            for i in range(3):
                for s in (-1, 1):
                    fins.box((side * .0725, s * .172, .375 + .045 * i), (.145, .040, .013), red)
            fins.box((side * .062, 0, .548), (.124, .25, .030), self.dark if side < 0 else self.shell["black"]).build(f"fins{side}", parent=par)
        Mesh().tube((0, 0, .372), (0, 0, .50), .013, self.steel, n=10).tube((0, 0, .50), (0, 0, .60), .018, material("e_cer", "#FFF6E0", .4, emit=.5), n=10).tube((0, 0, .60), (0, 0, .64), .010, self.gold, n=8).pipe([(0, 0, .64), (0, .02, .70), (0, .12, .73), (-.05, .24, .66)], .012, self.dark, 6).build("plug", parent=self.root)

    def _half(self, m, c, axis, r0, r1, h, mat, side, cut):
        """Half a flat ring round z."""
        n = 14; A = [math.pi / 2 + math.pi * i / n for i in range(n + 1)] if side < 0 else [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]; q = lambda r, a, z: (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + z)
        for a, b in zip(A, A[1:]):
            for z in (-h / 2, h / 2):
                m.quad(q(r0, a, z), q(r1, a, z), q(r1, b, z), q(r0, b, z), mat)
            m.quad(q(r1, a, -h / 2), q(r1, b, -h / 2), q(r1, b, h / 2), q(r1, a, h / 2), mat)
        for a in (A[0], A[-1]):
            m.quad(q(r0, a, -h / 2), q(r1, a, -h / 2), q(r1, a, h / 2), q(r0, a, h / 2), cut)

    def _pipes(self):
        """Half pipes with a wall: the far half stays, open towards the viewer."""
        def sweep(name, path, rad, side, out, inn, parent):
            n = 10; m = Mesh(); P = [Vector(p) for p in path]; rings = []
            for i, p in enumerate(P):
                t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); x = Vector((1, 0, 0)); u = t.cross(x).normalized(); rings.append([[p + (x * side * math.sin(math.pi * k / n) + u * math.cos(math.pi * k / n)) * r for k in range(n + 1)] for r in (rad[i], rad[i] + .010)])
            for a, b in zip(rings, rings[1:]):
                for k in range(n):
                    m.quad(a[1][k], a[1][k + 1], b[1][k + 1], b[1][k], out)
                    if side < 0:
                        m.quad(a[0][k], a[0][k + 1], b[0][k + 1], b[0][k], inn)
                if side < 0:
                    for k in (0, n):
                        m.quad(a[0][k], a[1][k], b[1][k], b[0][k], self.cut)
            return m.build(name, True, parent)
        ki = next(i for i, p in enumerate(self.inp) if p[1] > .15); ke = next(i for i, p in enumerate(self.exp) if p[1] < -.15)
        for side, par in ((-1, self.root), (1, self.near)):
            s = side < 0; sweep(f"in{side}", self.inp[ki:], self.inr[ki:], side, self.alu if s else self.shell["alu"], self.dark, par); sweep(f"ex{side}", self.exp[ke:], self.exr[ke:], side, self.pipe if s else self.shell["pipe"], self.hot, par)
        f = Mesh()                                                                                          # the air filter, a crown of pleats: open on the near side
        for i in range(9):
            a = math.pi / 2 + math.pi * i / 8; f.box((math.cos(a) * .082, .69, .470 + math.sin(a) * .082), (.022, .15, .022), self.gold)
        f.box((-.045, .77, .470), (.09, .02, .19), self.dark).box((-.045, .615, .470), (.09, .02, .19), self.dark).build("filter", parent=self.root)
        n = Mesh().box((.045, .69, .470), (.09, .17, .19), self.shell["black"]).build("filter_n", parent=self.near)
        self.plate = Mesh().tube((0, -.004, 0), (0, .004, 0), .040, self.steel, n=18).tube((-.05, 0, 0), (.02, 0, 0), .008, self.gold, n=8).build("throttle", parent=self.root); self.plate.location = (0, .43, .470)
        self.jet = Mesh().tube((0, .355, .395), (0, .355, .438), .012, self.gold, n=8).box((-.03, .355, .345), (.09, .12, .10), self.alu).build("jet", parent=self.root)

    def _moving(self):
        self.pist = Mesh().tube((0, 0, -.055), (0, 0, CROWN), BORE - .003, self.steel, n=26).tube((0, 0, .022), (0, 0, .028), BORE - .001, self.dark, n=26).tube((0, 0, .004), (0, 0, .010), BORE - .001, self.dark, n=26).tube((.05, 0, -.02), (.097, 0, -.02), .020, self.gold, n=12).build("piston", parent=self.root)
        self.rod = Mesh().box((0, 0, ROD / 2), (.024, .030, ROD), self.gold).tube((-.016, 0, 0), (.016, 0, 0), .032, self.gold, n=16).build("rod", parent=self.root)
        self.web = Mesh().tube((-.045, 0, 0), (-.022, 0, 0), .118, self.crank, n=28).tube((-.05, 0, RC), (.022, 0, RC), .018, self.steel, n=12).box((-.028, 0, -.062), (.022, .16, .07), self.steel).tube((-.02, 0, 0), (.0, 0, 0), .025, self.steel, n=12).build("web", parent=self.root)
        self.val = {}
        for k, y in (("in", .047), ("ex", -.047)):
            m = self.valve[k]; self.val[k] = Mesh().tube((0, 0, 0), (0, 0, .010), .040, m, .040, 18).tube((0, 0, .010), (0, 0, .028), .040, m, .008, 18).tube((0, 0, .02), (0, 0, .235), .007, m, n=8).tube((0, 0, .215), (0, 0, .235), .024, m, n=12).build("valve_" + k, parent=self.root); self.val[k].location = (0, y, ROOF - .012)

    def _gas(self):
        """What fills the cylinder: one see-through body between the piston and the head."""
        self.gasm = {}
        m = bpy.data.materials.new("fx_gas"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); mx = N.new("ShaderNodeMixShader"); mx.name = "mix"; t = N.new("ShaderNodeBsdfTransparent"); e = N.new("ShaderNodeEmission"); e.name = "em"; L.new(t.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); m.cycles.emission_sampling = "NONE"; self.gasm = m
        self.gas = Mesh().tube((0, 0, 0), (0, 0, 1), BORE - .004, m, n=24).build("gas", parent=self.root)

    # ------------------------------------------------------------------------------------------------ per frame
    def pose(self, th, open_=0.0, throttle=1.0, gas=("#3FD8FF", .1, 1.0), heat=0.0, near_ghost=None):
        a = math.radians(th); zp = piston_z(th); self.pist.location = (0, 0, zp); self.web.rotation_euler = (-a, 0, 0); pin = Vector((0, RC * math.sin(a), RC * math.cos(a))); self.rod.location = pin; d = Vector((0, 0, zp)) - pin; self.rod.rotation_euler = d.to_track_quat("Z", "X").to_euler() if False else (math.atan2(-d.y, d.z), 0, 0)
        self.val["in"].location.z = ROOF - .012 - .030 * lift(th, -12, 200); self.val["ex"].location.z = ROOF - .012 - .030 * lift(th, 525, 735)
        self.plate.rotation_euler = (math.radians(4 + 82 * throttle), 0, 0); top = zp + CROWN; self.gas.location = (0, 0, top + .001); self.gas.scale = (1, 1, max(ROOF - top - .004, .004)); from pkc_render.glass_car import hexlin
        c = hexlin(gas[0]) if isinstance(gas[0], str) else gas[0]; N = self.gasm.node_tree.nodes; N["em"].inputs[0].default_value = (*c, 1); N["em"].inputs[1].default_value = gas[2]; N["mix"].inputs[0].default_value = gas[1]
        k = open_ * open_ * (3 - 2 * open_); self.near.location = (.55 * k, 0, 0); g = min(open_ * 1.25, 1)
        for o in self.near.children:
            o.hide_render = open_ > .97
        for m in self.shell.values():
            m.node_tree.nodes["xray"].outputs[0].default_value = g
        b = self.hot.node_tree.nodes["B"]; b.inputs["Emission Color"].default_value = (1.0, .12, .02, 1); b.inputs["Emission Strength"].default_value = .05 + .75 * heat
        b = self.pipe.node_tree.nodes["B"]; b.inputs["Emission Color"].default_value = (1.0, .16, .03, 1); b.inputs["Emission Strength"].default_value = .02 + .42 * heat
