"""The five sets of "5 dashboard lights" on the bench: crank bearing, radiator, alternator and battery, catalytic converter, soft tyre."""
from __future__ import annotations
import math

import bpy
from mathutils import Matrix, Vector

from pkc_render.bench import box, circle, fillet, lathe, light, material, plate, rgb, tube, wheel

UP = (math.pi / 2, 0, 0)


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o); o.location = loc; o.parent = parent; return o


def glow(m, c="#FF3A08"):
    """The emission strength of a material, ready to be driven."""
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (*rgb(c), 1); b.inputs["Emission Strength"].default_value = 0; return b.inputs["Emission Strength"]


class Mats:
    def __init__(self):
        self.S = material("dsteel", "#D3D7DE", 1, .24, .045, .06, 5, wear="#F2F4F7"); self.D = material("ddark", "#3A3F48", 1, .38, .1, .1, 8, wear="#9AA2AE"); self.A = material("dcast", "#A9B1BC", .9, .50, .10, .9, 9, wear="#D5DAE1"); self.Z = material("dbolt", "#6E7682", 1, .30, .08, .05, 9, wear="#DDE2E8")
        self.O = material("dorange", "#E8741C", 1, .30, .06, .22, 7, wear="#FFD9A0"); self.R = material("drub", "#15161A", 0, .60, .08, .35, 12); self.P = material("dplast", "#22252C", 0, .42, .08, .25, 14, coat=.2); self.C = material("dcopper", "#C8642A", 1, .26, .06, .05, 9); self.X = material("dred", "#C4261C", .1, .30, .05, .08, 6, coat=.6)


class Crank:
    """One cylinder cut open: crank web, pin, connecting rod with its copper bearing, piston between two walls."""
    AX, RAD, ROD = 1.28, .46, 1.72

    def __init__(self, m):
        self.root = empty("crank"); z0 = self.AX; r = self.root; q = []
        web = [(-.30, .62), (.30, .62), (.42, .15), (.95, -.25), (.86, -.72), (.40, -1.02), (-.40, -1.02), (-.86, -.72), (-.95, -.25), (-.42, .15)]
        self.turn = empty("cturn", (0, 0, z0), r)
        q += [plate("cweb", [fillet(web, [.26, .26, .2, .14, .2, .3, .3, .2, .14, .2], 8)], .34, m.A, .05, (0, .34, 0)), lathe("cpin", [(.03, -.40), (.22, -.40), (.25, -.37), (.25, .2)], m.S, (0, 0, self.RAD)), lathe("cmain", [(.36, .45), (.36, 1.5), (.02, 1.5)], m.S), lathe("coil", [(.004, -.41), (.05, -.41), (.05, -.38)], m.D, (0, 0, self.RAD), 32)]
        for a in (.6, 2.54):
            q.append(plate("cplug", [circle(.10, 32, .62 * math.cos(-a), .62 * math.sin(-a))], .04, m.Z, .01, (0, .17, 0)))
        for o in q:
            o.parent = self.turn
        self.rod = empty("crod", parent=r); L = self.ROD; self.hotm = material("dshell", "#D88A4A", 1, .24, .05, .05, 6); self.hot = glow(self.hotm, "#FF3000"); self.rm = material("drod", "#E8741C", 1, .30, .06, .22, 7, wear="#FFD9A0"); self.rg = glow(self.rm, "#FF2A00")
        body = fillet([(-.50, -.06), (-.44, .36), (-.17, .62), (-.12, L - .34), (.12, L - .34), (.17, .62), (.44, .36), (.50, -.06)], [.05, .2, .2, .2, .2, .2, .2, .05], 8)
        b = [plate("rbody", [body, circle(.31, 56)[::-1]], .30, self.rm, .04, (0, -.12, 0)), plate("rcap", [fillet([(-.62, -.02), (-.62, -.20), (-.40, -.42), (.40, -.42), (.62, -.20), (.62, -.02)], [.04, .06, .18, .18, .06, .04], 8), circle(.31, 56)[::-1]], .30, self.rm, .035, (0, -.12, -.02)), plate("rend", [circle(.27, 56), circle(.13, 40)[::-1]], .34, self.rm, .04, (0, -.12, L)), plate("rshell", [circle(.318, 72), circle(.262, 72)[::-1]], .36, self.hotm, .012, (0, -.12, 0)), plate("rbush", [circle(.14, 40), circle(.10, 40)[::-1]], .37, m.C, .008, (0, -.12, L)), plate("rcut", [fillet([(-.055, .74), (.055, .74), (.045, L - .42), (-.045, L - .42)], .04, 5)], .31, m.D, .008, (0, -.12, 0))]
        for x in (-.52, .52):
            h = plate("rbolt", [circle(.085, 6)], .16, m.Z, .014); h.rotation_euler = UP; h.location = (x, -.12, -.27); s = lathe("rstud", [(.045, 0), (.045, .55), (.01, .57)], m.S, n=24); s.rotation_euler = UP; s.location = (x, -.12, -.25); e = plate("rear", [fillet([(x - .11, -.05), (x + .11, -.05), (x + .09, .24), (x - .09, .24)], .05, 5)], .26, self.rm, .03, (0, -.12, 0)); b += [h, s, e]
        for o in b:
            o.parent = self.rod
        self.pis = empty("cpis", parent=r); p = lathe("piston", [(.10, -.42), (.60, -.42), (.615, -.40), (.615, .16), (.585, .165), (.585, .205), (.615, .21), (.615, .27), (.585, .275), (.585, .315), (.615, .32), (.615, .44), (.59, .47), (.10, .47)], m.S, n=128); p.rotation_euler = UP; p.parent = self.pis
        pin = lathe("wrist", [(.02, -.625), (.115, -.625), (.13, -.61), (.13, .3)], m.D); pin.parent = self.pis; w = plate("pboss", [circle(.22, 48)], .06, m.S, .018, (0, -.60, 0)); w.parent = self.pis
        for s in (-1, 1):                                                                                   # the cylinder walls, cut in half
            w = box("cwall", (s * .78, .35, 3.32), (.30, 1.1, 1.75), m.A, .04); w.parent = r; l = box("cliner", (s * .638, .35, 3.32), (.03, 1.1, 1.76), m.S, .008); l.parent = r
            for k in range(6):
                f = box("cfin", (s * 1.05, .35, 2.62 + k * .28), (.34, 1.05, .07), m.A, .02); f.parent = r
            leg = box("cleg", (s * 1.28, .95, 1.25), (.26, .5, 2.5), m.D, .05); leg.parent = r
        bk = box("cback", (0, .98, 3.32), (1.8, .14, 1.75), m.A, .03); bk.parent = r; bb = lathe("cbear", [(.37, .62), (.62, .62), (.66, .66), (.66, .86), (.37, .86)], m.X, (0, 0, z0)); bb.parent = r; ft = box("cfoot", (0, .55, .10), (3.0, 1.5, .20), m.D, .05); ft.parent = r; br = box("cbar", (0, .95, z0 - .35), (2.5, .3, .5), m.D, .05); br.parent = r

    def pose(self, a=0.0, heat=0.0, knock=0.0):
        x, z = self.RAD * math.sin(a), self.AX + self.RAD * math.cos(a); x += knock; b = math.asin(-x / self.ROD); self.turn.rotation_euler = (0, a, 0); self.rod.location = (x, 0, z); self.rod.rotation_euler = (0, b, 0); self.pis.location = (0, 0, z + self.ROD * math.cos(b)); self.hot.default_value = 1.5 * heat; self.rg.default_value = .16 * heat; self.big = (x, -.32, z)


class Radiator:
    """Tubes and fins in a frame, a black tank with its orange cap, a fan behind."""
    CAP = (.95, -.05, 3.52)

    def __init__(self, m):
        self.root = r = empty("radi"); q = []; self.cm = material("dcore", "#B9BEC6", 1, .34, .06, .1, 8); n, l = self.cm.node_tree.nodes, self.cm.node_tree.links; b = n["Principled BSDF"]; b.inputs["Emission Color"].default_value = (*rgb("#FF1C00"), 1)
        g = n.new("ShaderNodeNewGeometry"); sp = n.new("ShaderNodeSeparateXYZ"); mr = n.new("ShaderNodeMapRange"); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 0; l.new(g.outputs["Position"], sp.inputs[0]); l.new(sp.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = 3.0; l.new(mr.outputs[0], mu.inputs[0]); l.new(mu.outputs[0], b.inputs["Emission Strength"]); self.heat, self.lo, self.hi = mu.inputs[1], mr.inputs[1], mr.inputs[2]
        for i in range(17):
            q.append(box("rtube", (-1.52 + .19 * i, 0, 1.62), (.045, .34, 2.30), self.cm, .014))
        for i in range(44):
            q.append(box("rfin", (0, .02, .52 + .0515 * i), (3.10, .28, .010), self.cm, .002))
        for x in (-1.68, 1.68):
            q.append(box("rside", (x, 0, 1.62), (.12, .50, 2.62), m.A, .03))
        q += [box("rbot", (0, 0, .34), (3.5, .62, .36), m.P, .09), box("rtop", (0, 0, 2.96), (3.5, .68, .50), m.P, .12)]
        for i in range(9):
            q.append(box("rrib", (-1.5 + .375 * i, -.345, 2.96), (.05, .04, .36), m.P, .012))
        for z in (.55, 2.70):
            q.append(box("rrail", (0, -.02, z), (3.46, .56, .06), m.A, .015))
            q += [box("rcrimp", (-1.62 + .18 * i, -.31, z), (.07, .03, .09), m.S, .008) for i in range(19)]
        x, y, z = self.CAP; nk = lathe("rneck", [(.30, 3.12), (.30, 3.30), (.27, 3.33), (.27, 3.43), (.36, 3.44), (.36, 3.49), (.2, 3.49), (.2, 3.3)], m.S); nk.rotation_euler = UP; nk.location = (x, y, 0); q.append(nk)
        h = tube("rhose", [(-1.0, .2, 3.0), (-1.02, .75, 3.08), (-1.1, 1.3, 3.0), (-1.3, 1.8, 2.5), (-1.4, 2.0, 1.4), (-1.4, 2.0, .3)], .21, m.R); q.append(h); c = lathe("rclamp", [(.215, .34), (.235, .34), (.235, .46), (.215, .46)], m.S, (-1.0, .1, 3.03), 64, 35, True); q.append(c)
        for s in (-1, 1):
            q.append(box("rfoot", (s * 1.45, .1, .09), (.42, 1.1, .18), m.D, .04))
        for o in q:
            o.parent = r
        self.cap = empty("rcap", self.CAP, r); prof = [(.01, .20), (.13, .20), (.15, .17), (.33, .15), (.40, .12), (.42, .08), (.42, -.03), (.38, -.03), (.38, .02), (.01, .02)]; cp = lathe("rcp", prof, m.O); cp.rotation_euler = UP; cp.parent = self.cap; st = lathe("rcs", [(.01, 0), (.17, 0), (.17, -.22), (.20, -.23), (.20, -.28), (.01, -.28)], m.S); st.rotation_euler = UP; st.parent = self.cap
        for a in (0, math.pi):
            e = box("rear", (.46 * math.cos(a), .46 * math.sin(a), .03), (.20, .26, .07), m.O, .025); e.parent = self.cap
        t = box("rwarn", (0, -.0, .215), (.34, .09, .03), m.X, .01); t.parent = self.cap
        self.fan = empty("rfan", (0, .62, 1.62), r)
        for i in range(7):
            f = plate("rblade", [fillet([(.14, -.10), (.98, -.30), (1.05, .10), (.14, .12)], .05, 5)], .03, m.P, .008); f.parent = self.fan; f.rotation_euler = (.0, 2 * math.pi * i / 7, 0)
        hb = lathe("rhub", [(.02, -.08), (.18, -.08), (.21, -.05), (.21, .1)], m.P); hb.parent = self.fan

    def pose(self, heat=0.0, level=1.0, spin=0.0, off=0.0, t=0.0):
        """heat: glow; level: how far up it has climbed; off: 0 cap closed .. 1 blown away."""
        self.heat.default_value = .36 * heat; top = .2 + 3.0 * level; self.lo.default_value = top + .25; self.hi.default_value = top - .5; self.fan.rotation_euler = (0, spin, 0); x, y, z = self.CAP
        self.cap.location = (x + .16 * off + .008 * (0 < off < .1) * math.sin(t * 90), y - .1 * off, z + .95 * off); self.cap.rotation_euler = (.30 * off, .38 * off, -1.2 * min(off * 3, 1))


class Charge:
    """Battery on the left, alternator on the right with its copper windings, belt and cable."""
    ALT = (1.12, -.1, 1.62)

    def __init__(self, m):
        self.root = r = empty("charge"); q = [box("bbox", (-1.35, .1, 1.10), (1.75, 1.35, 1.70), m.P, .07), box("blid", (-1.35, .1, 2.02), (1.80, 1.40, .22), m.X, .05), box("blip", (-1.35, .1, 1.86), (1.82, 1.42, .06), m.P, .02)]
        for i in range(6):
            q.append(box("brib", (-2.02 + .268 * i, -.59, .82), (.05, .05, .90), m.P, .015)); c = lathe("bcap", [(.01, .05), (.09, .05), (.10, .03), (.10, 0)], m.P, n=32); c.rotation_euler = UP; c.location = (-2.02 + .268 * i, .35, 2.13); q.append(c)
        yl = material("dlabel", "#E9A81C", 0, .4, .05, .05, 6); q += [box("blabel", (-1.35, -.585, 1.52), (1.35, .03, .42), yl, .012), box("bminus", (-1.78, -.605, 1.52), (.20, .02, .055), m.P, .005), box("bplus", (-.92, -.605, 1.52), (.20, .02, .055), m.P, .005), box("bplus2", (-.92, -.605, 1.52), (.055, .022, .20), m.P, .005)]; self.posts = []
        for x, c in ((-1.98, m.D), (-.72, m.X)):
            p = lathe("bpost", [(.13, 2.12), (.115, 2.42), (.10, 2.44), (.01, 2.44)], m.S); p.rotation_euler = UP; p.location = (x, -.25, 0); k = lathe("bclamp", [(.135, 2.20), (.23, 2.20), (.24, 2.22), (.24, 2.33), (.23, 2.35), (.135, 2.35)], c); k.rotation_euler = UP; k.location = (x, -.25, 0); q += [p, k, box("bear", (x, -.52, 2.275), (.18, .28, .12), c, .03)]; h = plate("bnut", [circle(.075, 6)], .20, m.Z, .012, (0, 0, 0)); h.rotation_euler = (0, math.pi / 2, 0); h.location = (x, -.56, 2.275); q.append(h)
        ax, ay, az = self.ALT; q.append(tube("bcable", [(-.72, -.02, 2.28), (-.6, .3, 2.5), (-.2, .8, 2.85), (.4, 1.2, 2.9), (.9, 1.3, 2.6), (1.0, 1.15, 2.3)], .075, m.X))
        a0, S = empty("alt", self.ALT, r), m.S
        slots = lambda r0, r1, n, w: [fillet([(math.cos(a + d) * k, math.sin(a + d) * k) for k, d in ((r0, -w), (r1, -w * .8), (r1, w * .8), (r0, w))], .035, 4)[::-1] for a in (2 * math.pi * i / n for i in range(n))]
        g = [plate("aface", [circle(1.0, 96), circle(.24, 48)[::-1], *slots(.42, .88, 10, .20)], .14, m.A, .035, (0, -.32, 0)), lathe("arim", [(.90, -.36), (.99, -.36), (1.03, -.32), (1.03, .02), (.90, .02)], m.A, n=128, ring=True), lathe("astat", [(.80, .02), (1.0, .02), (1.0, .34), (.80, .34)], m.D, n=128, ring=True), lathe("arear", [(.80, .34), (1.03, .34), (1.03, .85), (.95, 1.0), (.1, 1.0)], m.A, n=128)]
        for i in range(6):
            g.append(lathe("alam", [(1.0, .05 + .05 * i), (1.012, .055 + .05 * i), (1.012, .075 + .05 * i), (1.0, .08 + .05 * i)], S, n=128))
        for i in range(36):                                                                                 # the copper heads of the windings
            a = 2 * math.pi * i / 36; pts = [((.66 + .13 * math.sin(math.pi * u)) * math.cos(a + .30 * (u - .5)), -.05 - .13 * math.sin(math.pi * u), (.66 + .13 * math.sin(math.pi * u)) * math.sin(a + .30 * (u - .5))) for u in (k / 8 for k in range(9))]; g.append(tube("acoil", pts, .032, m.C))
        for a in (math.radians(35), math.radians(145), math.radians(270)):
            g += [plate("alug", [circle(.17, 40, 1.10 * math.cos(a), 1.10 * math.sin(a)), circle(.07, 24, 1.10 * math.cos(a), 1.10 * math.sin(a))[::-1]], .34, m.A, .03, (0, -.16, 0)), plate("abolt", [circle(.10, 6, 1.10 * math.cos(a), 1.10 * math.sin(a))], .12, m.Z, .014, (0, -.38, 0))]
        for o in g:
            o.parent = a0
        self.rot = empty("arot", parent=a0); gr = [(.10, -.46), (.40, -.46), (.42, -.48)]
        for i in range(5):
            gr += [(.42, -.50 - .06 * i), (.375, -.53 - .06 * i)]
        gr += [(.42, -.80), (.42, -.83), (.40, -.85), (.26, -.85), (.24, -.82), (.12, -.82)]; w = [lathe("apul", gr, m.O, n=128), lathe("ashaft", [(.10, .3), (.10, -.92), (.08, -.94), (.01, -.94)], S), plate("anut", [circle(.17, 6)], .10, m.Z, .016, (0, -.86, 0)), lathe("arotor", [(.05, -.12), (.60, -.12), (.62, -.10), (.62, .3), (.05, .3)], m.D)]
        for i in range(5):
            a = 2 * math.pi * i / 5; w.append(plate("ahole", [circle(.055, 20, .325 * math.cos(a), .325 * math.sin(a))], .03, m.D, .006, (0, -.845, 0)))
        for i in range(12):                                                                                 # fan behind the slots
            a = 2 * math.pi * i / 12; f = box("afan", (.52 * math.cos(a), -.19, .52 * math.sin(a)), (.26, .10, .02), S, .005); f.rotation_euler = (0, -a - .5, 0); w.append(f)
        for o in w:
            o.parent = self.rot
        belt = [(ax + .44 * math.cos(math.radians(d)), ay - .64, az + .44 * math.sin(math.radians(d))) for d in range(-8, 189, 7)]; n = len(belt); path = [(ax + .52, ay - .64, -.3)] + belt[::1] + [(ax - .52, ay - .64, -.3)]; me = bpy.data.meshes.new("belt"); vs, fs = [], []
        for i, p in enumerate(path):
            a = Vector(path[max(i - 1, 0)]); b = Vector(path[min(i + 1, len(path) - 1)]); d = (b - a).normalized(); nn = Vector((d.z, 0, -d.x)); nn = nn if (Vector(p) - Vector((ax, ay - .64, min(az, p[2])))).dot(nn) > 0 else -nn
            for off, y in ((0, -.16), (.05, -.16), (.05, .16), (0, .16)):
                vs.append(tuple(Vector(p) + nn * off + Vector((0, y, 0))))
        for i in range(len(path) - 1):
            fs += [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for k in range(4)]
        me.from_pydata(vs, [], fs); me.materials.append(m.R); o = bpy.data.objects.new("belt", me); bpy.context.collection.objects.link(o); q.append(o)
        q += [box("astand", (ax, .55, .28), (1.5, .7, .56), m.D, .06), box("astand2", (ax, .35, .08), (2.0, 1.4, .16), m.D, .04)]
        for o in q:
            o.parent = r

    def pose(self, spin=0.0):
        self.rot.rotation_euler = (0, spin, 0)


class Cat:
    """Catalytic converter with its mouth open to us: steel shell, ceramic honeycomb that glows from the middle."""
    C = (0, 0, 1.95)

    def __init__(self, m):
        self.root = r = empty("cat"); q = []; k = self.m = material("dcomb", "#C9B79A", 0, .75, .1, .4, 14); n, l = k.node_tree.nodes, k.node_tree.links; b = n["Principled BSDF"]; tc = n.new("ShaderNodeTexCoord"); ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 0, 1); l.new(tc.outputs["Object"], mp.inputs[0]); l.new(mp.outputs[0], ln.inputs[0])
        nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.4; l.new(tc.outputs["Object"], nz.inputs["Vector"]); ad = n.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; l.new(nz.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = .7; l.new(ln.outputs["Value"], ad.inputs[2]); mr = n.new("ShaderNodeMapRange"); l.new(ad.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = 1.7; mr.inputs[2].default_value = .3; self.edge = mr.inputs[1]
        cr = n.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; e[0].color, e[1].color = (.30, .005, 0, 1), (1, .34, .04, 1); e[0].position, e[1].position = .1, .95; q2 = e.new(.5); q2.color = (1, .07, 0, 1); l.new(mr.outputs[0], cr.inputs[0]); l.new(cr.outputs[0], b.inputs["Emission Color"]); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 0; l.new(mr.outputs[0], mu.inputs[0]); l.new(mu.outputs[0], b.inputs["Emission Strength"]); self.heat = mu.inputs[1]
        R = 1.18; p = .175; holes = []
        for j in range(-8, 9):
            for i in range(-8, 9):
                x, z = p * (i + .5 * (j % 2)), p * .866 * j
                if math.hypot(x, z) < R - .10:
                    holes.append(circle(.084, 6, x, z, math.pi / 6)[::-1])
        cm = plate("comb", [circle(R, 96), *holes], 1.1, k, .008, (0, .30, 0), res=1); q.append(cm); bk = lathe("combb", [(.01, .84), (R, .84), (R, .9), (.01, .9)], k); q.append(bk); q.append(lathe("mat", [(R, -.22), (1.24, -.22), (1.24, .9), (R, .9)], material("dmat", "#D8D2C4", 0, .9, .05, 1.0, 20), n=128, ring=True))
        q += [lathe("shell", [(1.24, -.62), (1.30, -.62), (1.32, -.60), (1.32, -.42), (1.29, -.38), (1.29, .1), (1.32, .13), (1.32, .22), (1.29, .25), (1.29, .5), (1.32, .53), (1.32, .62), (1.29, .65), (1.29, 1.1), (.55, 1.9), (.45, 2.0), (.45, 3.2), (.40, 3.2), (.40, 1.98), (1.24, 1.05)], m.S, n=144, ring=True), lathe("lip", [(1.24, -.66), (1.47, -.66), (1.49, -.64), (1.49, -.52), (1.47, -.50), (1.24, -.50)], m.O, n=144, ring=True)]
        for i in range(8):
            a = 2 * math.pi * (i + .5) / 8; q.append(plate("cbolt", [circle(.075, 6, 1.385 * math.cos(a), 1.385 * math.sin(a))], .10, m.Z, .012, (0, -.70, 0)))
        for o in q:
            o.location = Vector(o.location) + Vector(self.C); o.parent = r
        for y in (-.05, 1.0):
            o = plate("ccrad", [fillet([(-1.35, .0), (1.35, .0), (1.35, 1.35), (-1.35, 1.35)], .08, 4)[0:0] or [(-1.35, 0), (1.35, 0), *[(1.36 * math.cos(math.radians(d)), 1.95 + 1.36 * math.sin(math.radians(d))) for d in range(-35, -146, -5)]]], .22, m.D, .03, (0, y + .1, 0)); o.parent = r
        self.lamp = light("catglow", (0, -.75, 1.95), (0, -3, 1.6), 1.6, 0, "#FF5A14")

    def pose(self, heat=0.0, spread=0.0):
        self.heat.default_value = .95 * heat; self.edge.default_value = .55 + 1.45 * spread; self.lamp.data.energy = 35 * heat * spread


class Soft:
    """A wheel whose tyre goes down: the lower part flattens and bulges, the rim sinks."""
    R0 = 1.215

    def __init__(self, m):
        self.root = r = empty("soft"); self.body = empty("sbody", (0, 0, 0), r); q = wheel(m.R, m.S, m.D, m.O); self.keys = []
        for o in q:
            o.location = Vector(o.location); mw = Matrix.Translation(o.location) @ o.rotation_euler.to_matrix().to_4x4()
            if o.name.startswith(("tread", "tyre")):
                if o.modifiers:
                    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me
                o.data.transform(mw); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.shape_key_add(name="b"); k = o.shape_key_add(name="f"); H = .90
                for v, w in zip(o.data.vertices, k.data):
                    x, y, z = v.co; rr = math.hypot(x, z)
                    if z < -.55 and rr > .80:
                        low = min((-z - .55) / .65, 1); nz = -(.55 + (H - .55) * (1 - (1 - low) ** 1.6)); side = (y - 2.30) / .36; w.co = (x * (1 + .06 * low), 2.30 + (y - 2.30) * (1 + .42 * math.sin(math.pi * min(low, .98) * .8) * min(abs(side), 1)), nz if rr < 1.19 else min(nz, -H + .004) if low > .72 else nz)
                k.value = 0; self.keys.append(k)
            else:
                pass
            o.parent = self.body
        # wheel() faces +y: turn it to the camera
        self.body.location = (0, -2.3, self.R0); self.face = empty("sface", (0, 0, 0), r); self.body.parent = self.face; self.face.rotation_euler = (0, 0, math.pi)
        nail = lathe("nail", [(.01, -.10), (.09, -.10), (.09, -.07), (.03, -.06), (.03, .2), (.005, .3)], m.S, n=24); nail.parent = self.body; nail.rotation_euler = (math.pi / 2, 0, 0); nail.rotation_euler = (0, math.radians(0), math.pi / 2); a = math.radians(38); nail.location = (0, 0, 0); nail.matrix_local = Matrix.Translation((1.24 * math.cos(a), 2.42, 1.24 * math.sin(a))) @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z"); self.nail = nail
        v = lathe("valve", [(.035, 2.55), (.035, 2.72), (.045, 2.72), (.045, 2.80), (.01, 2.80)], m.D, (.0, 0, .66), 24); v.parent = self.body
        hub = lathe("shub", [(.3, 0), (.3, -1.0), (.42, -1.0), (.42, -1.2), (.02, -1.2)], m.A); hub.parent = self.body; hub.location = (0, 2.3, 0)

    def pose(self, flat=0.0, wob=0.0):
        for k in self.keys:
            k.value = flat
        self.body.location = (0, -2.3, self.R0 - .315 * flat); self.body.rotation_euler = (0, wob, 0)


class Dash:
    def __init__(self):
        m = Mats(); self.sets = {"oil": Crank(m), "heat": Radiator(m), "battery": Charge(m), "engine": Cat(m), "tire": Soft(m)}; self.obj = {n: self.tree(s.root) for n, s in self.sets.items()}; self.on = None

    @staticmethod
    def tree(o):
        return [o] + [x for c in o.children for x in Dash.tree(c)]

    def show(self, name):
        if self.on != name:
            for n, q in self.obj.items():
                for o in q:
                    o.hide_render = n != name
            self.sets["engine"].lamp.hide_render = name != "engine"; self.on = name
        return self.sets[name]
