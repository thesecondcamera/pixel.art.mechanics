"""Props of the reel "Race 3, part 1: the robot": a war robot that unfolds out of a kart and wears its colours, the engine
of the kart cut open, a road that breaks up over lava, a lasso, the shell of the tank, what stands beside the track.

Same contract as pkc_render.xmas_props. The robot is a set of stiff parts, posed by pkc_anim.robot: body parts have +Y in
front and +X on its right; a bone runs from its joint along +Z, its front along +Y (so its local +X is the robot's LEFT for a
bone that hangs down: `out` is the sign of the outer side).
"""
from __future__ import annotations
import math

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from pkc_render.kart_template import _blob
from pkc_render.passes import CLASS_INDEX
from pkc_render.props import _cone, _cube, _ring
from pkc_render.xmas_props import SHAPES, _mat, tube

HALF = math.pi / 2


def _painted(name, parts, col):
    """parts: [(material, fn(bm))] -> one object. Every part is made in a mesh of its own: in a shared one the freed slots are
    reused, and the order of the faces does not tell which part they belong to."""
    V, F, I, mats = [], [], [], []
    for m, fn in parts:
        bm = bmesh.new(); fn(bm); bm.verts.index_update(); base = len(V)
        if m not in mats:
            mats.append(m)
        V += [tuple(v.co) for v in bm.verts]; F += [tuple(v.index + base for v in f.verts) for f in bm.faces]; I += [mats.index(m)] * len(bm.faces); bm.free()
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", I); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.update()
    o = bpy.data.objects.new(name, me); o.pass_index = CLASS_INDEX["signs"]; col.objects.link(o)
    return o


class Kit:
    """Collects shapes per material, then makes one object with crisp edges."""

    def __init__(self, livery):
        base, line, helmet, ring, rim, tyre, glow = livery
        self.m = dict(red=_mat("BotRed", base, .38, .25, .12), white=_mat("BotWhite", line, .45, .1, .16), gold=_mat("BotGold", helmet, .32, .3, .14), green=_mat("BotGreen", tyre, .6, 0, .16), ring=_mat("BotRing", ring, .4, 0, .3),
                      yellow=_mat("BotYellow", rim, .35, .2, .22), steel=_mat("BotSteel", "#9CA4C8", .35, .5, .05), gun=_mat("BotGun", "#4A4C6C", .45, .4, .03), dark=_mat("BotDark", "#1C1B2E", .7), hot=_mat("BotHot", glow, .2, 0, 3.2), fire=_mat("BotFire", "#FF6A1A", .3, 0, 2.4))
        self.p = []

    def add(self, m, fn):
        self.p.append((self.m[m], fn))

    def box(self, m, size, loc, rot=(0, 0, 0)):
        self.add(m, lambda bm: _cube(bm, size, loc, rot))

    def cyl(self, m, r1, r2, d, loc, rot=(0, 0, 0), seg=14):
        self.add(m, lambda bm: _cone(bm, r1, r2, d, loc, rot, seg))

    def plate(self, m, a, b, h, loc, rot=(0, 0, 0), shift=(0, 0), cut=.18):
        """Armour: an eight-sided slab from the size a = (x, y) to b over the height h, along local Z."""
        def fn(bm):
            M = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4(); rows = []
            for (x, y), z, (dx, dy) in ((a, 0, (0, 0)), (b, h, shift)):
                x, y = x / 2, y / 2; c = min(x, y) * 2 * cut
                rows.append([bm.verts.new(M @ Vector((px + dx, py + dy, z))) for px, py in ((x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y))])
            for k in range(8):
                bm.faces.new((rows[0][k], rows[0][(k + 1) % 8], rows[1][(k + 1) % 8], rows[1][k]))
            bm.faces.new(rows[0][::-1]); bm.faces.new(rows[1])
        self.add(m, fn)

    def bolts(self, m, pts, r=.035, axis="y"):
        rot = {"y": (HALF, 0, 0), "x": (0, HALF, 0), "z": (0, 0, 0)}[axis]
        self.add(m, lambda bm: [_cone(bm, r, r * .8, .05, p, rot, 6) for p in pts])

    def vents(self, loc, w, h, n, axis="y", m="dark"):
        """Slats; the opening looks along +-axis."""
        x, y, z = loc
        for k in range(n):
            q = z + h * ((k + .5) / n - .5); self.box(m, (w, .05, h / n * .55) if axis == "y" else (.05, w, h / n * .55), (x, y, q))

    def zig(self, loc, w, h, n, axis="y", t=.05, m="white", thick=.12):
        """The zigzag of the kart, on a face that looks along `axis`."""
        x, y, z = loc; L = w / n; a = math.atan2(h, L); d = math.hypot(h, L) + thick * .5
        for k in range(n):
            q = -w / 2 + L * (k + .5); s = 1 if k % 2 else -1
            if axis == "y":
                self.box(m, (d, t, thick), (x + q, y, z), (0, s * a, 0))
            else:
                self.box(m, (t, d, thick), (x, y + q, z), (-s * a, 0, 0))

    def ram(self, p, q, r=.055):
        """A hydraulic cylinder from p to q."""
        p, q = Vector(p), Vector(q); mid = p.lerp(q, .55); self.add("gun", lambda bm: tube(bm, [p, mid], r * 1.5, 8)); self.add("steel", lambda bm: tube(bm, [mid, q], r * .8, 8))

    def hose(self, pts, r=.035, m="dark"):
        self.add(m, lambda bm: tube(bm, pts, r, 6))

    def wheel(self, loc, R=.42, w=.34):
        """One of the kart's wheels, axle along X."""
        rot = (0, HALF, 0); self.cyl("green", R, R, w, loc, rot, 20); self.cyl("dark", R * .86, R * .86, w + .02, loc, rot, 20); self.cyl("yellow", R * .62, R * .62, w + .05, loc, rot, 14); self.cyl("dark", R * .22, R * .22, w + .09, loc, rot, 10)
        for k in range(5):
            a = 2 * math.pi * k / 5; self.box("dark", (w + .07, R * .13, R * .34), (loc[0], loc[1] + R * .40 * math.sin(a), loc[2] + R * .40 * math.cos(a)), (-a, 0, 0))

    def done(self, name, col):
        o = _painted(name, self.p, col); o.data.set_sharp_from_angle(angle=math.radians(38)); return o


# ================================================================================================ the robot
def pelvis(name, col, liv):
    k = Kit(liv); k.plate("gun", (1.5, .9), (1.1, .8), .55, (0, 0, -.25)); k.cyl("steel", .34, .34, 2.1, (0, 0, -.1), (0, HALF, 0), 16)
    k.plate("red", (.42, .30), (.86, .42), .95, (0, .42, -.72)); k.zig((0, .66, .02), .66, .16, 4, thick=.09); k.box("hot", (.22, .05, .10), (0, .62, -.30)); k.plate("red", (.7, .3), (1.0, .4), .7, (0, -.45, -.5))
    for s in (-1, 1):
        k.plate("red", (.24, .72), (.20, .95), .85, (s * 1.02, 0, -.62), (0, s * .16, 0)); k.box("white", (.05, .5, .10), (s * 1.16, 0, -.25)); k.bolts("steel", [(s * 1.12, y, .10) for y in (-.3, 0, .3)], axis="x"); k.box("yellow", (.30, .08, .34), (s * .48, .44, .02), (0, 0, 0)); k.hose([(s * .3, -.5, .2), (s * .55, -.66, 0), (s * .8, -.5, -.3)])
    return k.done(name, col)


def waist(name, col, liv):
    """From the pelvis (0) up to the chest (1.35)."""
    k = Kit(liv)
    for i in range(4):
        k.plate("gun" if i % 2 else "steel", (.86 - .04 * i, .66), (.92 - .04 * i, .70), .26, (0, 0, .22 + .29 * i))
    for s in (-1, 1):
        k.ram((s * .52, .25, .15), (s * .62, .30, 1.45)); k.ram((s * .52, -.28, .15), (s * .62, -.32, 1.45)); k.hose([(s * .30, .36, .3), (s * .42, .50, .75), (s * .30, .40, 1.3)], .045, "fire" if s > 0 else "dark")
    k.plate("red", (.46, .12), (.62, .14), .42, (0, .36, .40)); k.plate("red", (.62, .12), (.78, .14), .40, (0, .38, .88)); k.box("hot", (.30, .04, .06), (0, .46, .84))
    return k.done(name, col)


def chest(name, col, liv):
    """The body behind the kart, which is its breastplate. Neck at (0, .05, 2.25), shoulders at (+-1.75, 0, 1.65)."""
    k = Kit(liv); k.plate("gun", (1.3, .95), (2.5, 1.25), 1.25, (0, -.1, .15)); k.plate("red", (2.6, 1.3), (1.7, .95), .75, (0, -.1, 1.40)); k.cyl("steel", .40, .40, 3.3, (0, 0, 1.65), (0, HALF, 0), 18); k.cyl("gun", .36, .30, .4, (0, .05, 2.25), seg=16)
    for s in (-1, 1):
        k.plate("red", (.78, .34), (1.05, .42), .95, (s * .98, .58, .95), (-.12, 0, 0)); k.plate("red", (.60, .30), (.80, .34), .62, (s * .86, .52, .30), (.10, 0, 0)); k.zig((s * 1.02, .84, 1.42), .80, .20, 4, thick=.11); k.vents((s * .88, .73, .58), .46, .40, 4)
        k.bolts("steel", [(s * (.62 + .22 * i), .83, 1.08) for i in range(4)]); k.box("yellow", (.60, .10, .08), (s * .98, .82, 1.84), (0, s * .16, 0)); k.box("hot", (.34, .05, .07), (s * 1.06, .86, 1.20))
        k.ram((s * .42, .5, .10), (s * 1.0, .45, .95)); k.hose([(s * .45, .30, 2.15), (s * .75, .42, 2.25), (s * 1.0, .20, 2.0)], .05); k.box("white", (.10, 1.0, .10), (s * 1.27, -.1, 1.36))
        k.plate("red", (.62, .30), (.80, .30), 1.5, (s * .72, -.82, .35)); k.vents((s * .72, -1.0, 1.0), .5, .9, 6)
    k.cyl("gun", .52, .46, .16, (0, .62, .78), (HALF, 0, 0), 20); k.cyl("hot", .36, .36, .20, (0, .64, .78), (HALF, 0, 0), 20); k.box("gun", (.34, .5, 1.7), (0, -.85, 1.1))
    for i in range(5):
        k.box("steel", (.5, .16, .12), (0, -1.10, .5 + .3 * i))
    return k.done(name, col)


def head(name, col, liv):
    """The driver's helmet, grown up: gold with the rings of the kart's helmet, a visor that burns, a guard for the jaw. Origin at the neck."""
    k = Kit(liv); k.cyl("gun", .26, .24, .4, (0, 0, .1), seg=14); k.add("gold", lambda bm: _blob(bm, (0, -.02, .66), (.48, .56, .52), segs=22, rings=14)); k.box("dark", (.80, .30, .24), (0, .40, .66)); k.box("hot", (.66, .10, .10), (0, .545, .68)); k.box("hot", (.20, .10, .16), (-.23, .545, .69), (0, -.35, 0)); k.box("hot", (.20, .10, .16), (.23, .545, .69), (0, .35, 0))
    for i, (r, z) in enumerate(((.50, .86), (.40, 1.02), (.26, 1.13))):
        k.add("ring" if i % 2 == 0 else "white", lambda bm, r=r, z=z: _ring(bm, r, .035, Matrix.Translation((0, -.02, z)) @ Matrix.Diagonal((1, 1.14, 1, 1)) @ Matrix.Rotation(HALF, 4, "X"), 26, 6))
    k.plate("red", (.50, .30), (.66, .36), .34, (0, .34, .20)); k.vents((0, .54, .36), .34, .20, 3); k.plate("red", (.16, .62), (.06, .30), .46, (0, .05, 1.02), (.35, 0, 0))
    for s in (-1, 1):
        k.plate("red", (.16, .46), (.12, .56), .55, (s * .50, .04, .34)); k.cyl("steel", .17, .17, .14, (s * .58, -.02, .66), (0, HALF, 0), 14); k.cyl("hot", .08, .08, .17, (s * .59, -.02, .66), (0, HALF, 0), 10); k.box("steel", (.05, .07, .95), (s * .60, -.16, 1.08), (.28, s * .14, 0)); k.box("fire", (.07, .09, .10), (s * .67, -.30, 1.55), (.28, s * .14, 0)); k.box("yellow", (.30, .05, .06), (s * .25, .53, .86), (0, s * -.30, 0))
    return k.done(name, col)


def pauldron(name, col, liv, s):
    """The shoulder: origin in its joint; a wheel of the kart on the outside, plates above it, spikes."""
    k = Kit(liv); k.add("steel", lambda bm: _blob(bm, (0, 0, 0), (.46,) * 3, segs=16, rings=10)); k.plate("red", (1.05, 1.25), (.62, .80), .62, (s * .34, 0, .28), (0, s * .30, 0)); k.plate("gun", (1.15, 1.35), (1.05, 1.25), .14, (s * .30, 0, .17), (0, s * .30, 0)); k.plate("red", (.24, 1.15), (.20, .95), .95, (s * .70, 0, -.62), (0, s * -.10, 0))
    k.wheel((s * .92, 0, -.10), .46, .30); k.zig((s * .38, .60, .50), .72, .20, 4, thick=.10); k.zig((s * .38, -.60, .50), .72, .20, 4, thick=.10); k.bolts("steel", [(s * (.05 + .2 * i), .68, .24 - .06 * i) for i in range(4)])
    for y in (-.36, 0, .36):
        k.cyl("yellow", .10, .01, .42, (s * .72, y, .92), (0, s * .55, 0), 8)
    return k.done(name, col)


def upper_arm(name, col, liv, s):
    L, o = 1.55, -s; k = Kit(liv); k.cyl("gun", .24, .22, L, (0, 0, L / 2), seg=12); k.plate("red", (.56, .62), (.48, .52), .82, (0, 0, .38)); k.box("white", (.60, .12, .12), (0, .27, .82)); k.box("white", (.60, .12, .12), (0, .26, 1.02)); k.box("steel", (.10, .30, .46), (o * .30, 0, .78)); k.bolts("yellow", [(o * .36, y, z) for y in (-.1, .1) for z in (.62, .94)], axis="x")
    k.ram((0, -.30, .30), (0, -.34, 1.50)); k.hose([(o * -.2, .30, .2), (o * -.3, .42, .8), (o * -.2, .30, 1.5)], .04); k.cyl("steel", .31, .31, .62, (0, 0, L), (0, HALF, 0), 16); k.cyl("yellow", .16, .16, .68, (0, 0, L), (0, HALF, 0), 12)
    return k.done(name, col)


def forearm(name, col, liv, s):
    """The right one carries the launcher (its tube on the front, mouth at (0, .56, 1.85)), the left one a gun with six barrels."""
    L, o = 1.75, -s; k = Kit(liv); k.cyl("gun", .24, .20, L, (0, 0, L / 2), seg=12); k.plate("red", (.66, .70), (.84, .86), 1.05, (0, 0, .34)); k.plate("gun", (.88, .90), (.70, .72), .18, (0, 0, 1.40)); k.zig((0, -.42, .90), .60, .16, 4, thick=.09); k.plate("red", (.16, .50), (.10, .30), 1.2, (o * .44, 0, .10)); k.box("white", (.06, .16, .9), (o * .54, 0, .85)); k.vents((o * -.44, 0, .85), .5, .7, 5, "x")
    k.cyl("yellow", .12, .01, .5, (o * .52, 0, .02), (math.pi, o * .3, 0), 8); k.bolts("steel", [(x, -.44, z) for x in (-.26, .26) for z in (.5, 1.28)])
    if s > 0:
        k.cyl("gun", .36, .36, 1.55, (0, .56, .95), seg=18); k.cyl("red", .40, .40, .30, (0, .56, 1.52), seg=18); k.cyl("yellow", .41, .41, .08, (0, .56, 1.30), seg=18); k.cyl("dark", .29, .29, .04, (0, .56, 1.725), seg=18); k.cyl("steel", .30, .22, .3, (0, .56, .08), seg=16); k.box("hot", (.10, .06, .5), (o * .34, .72, .8))
        for z in (.45, .85):
            k.add("steel", lambda bm, z=z: _ring(bm, .37, .04, Matrix.Translation((0, .56, z)) @ Matrix.Rotation(HALF, 4, "X"), 20, 6))
    else:
        k.box("gun", (.50, .40, .90), (0, .52, .55)); k.cyl("steel", .30, .30, .12, (0, .60, 1.05), seg=16); k.cyl("yellow", .27, .27, .10, (0, .60, 1.72), seg=16)
        for i in range(6):
            a = 2 * math.pi * i / 6; k.cyl("steel", .065, .065, 1.15, (.18 * math.cos(a), .60 + .18 * math.sin(a), 1.45), seg=8); k.cyl("dark", .045, .045, .02, (.18 * math.cos(a), .60 + .18 * math.sin(a), 2.03), seg=8)
        k.hose([(o * .2, .50, .2), (o * .55, .55, .5), (o * .40, .60, .95)], .06, "yellow")
    return k.done(name, col)


def hand(name, col, liv, s, shut):
    """Origin at the wrist, fingers along +Z, the palm looks along -Y. shut 0 open claw .. 1 fist."""
    o = -s; k = Kit(liv); k.cyl("steel", .22, .22, .22, (0, 0, .02), seg=12); k.plate("gun", (.56, .30), (.72, .34), .52, (0, 0, .10)); k.plate("red", (.52, .12), (.66, .14), .46, (0, .20, .13)); k.box("white", (.40, .06, .08), (0, .29, .36)); k.bolts("yellow", [(x, .29, .52) for x in (-.24, 0, .24)])
    a0, a1, a2 = (.28, .55, .60) if shut < .5 else (1.25, 1.60, 1.30)
    for x in (-.27, -.09, .09, .27):
        p, a = Vector((x, .02, .60)), a0 * .5
        for ln, da, w in ((.32, a0, .15), (.26, a1, .13), (.24, a2, .11)):
            a += da * .5; d = Vector((0, -math.sin(a), math.cos(a))); q = p + d * ln; mid = (p + q) / 2; k.box("gun", (w, w, ln), mid, (a, 0, 0)); k.box("red", (w * 1.02, w * .4, ln * .7), mid + Vector((0, math.cos(a), math.sin(a))) * w * .55, (a, 0, 0)); k.add("steel", lambda bm, p=p, w=w: _cone(bm, w * .55, w * .55, w * 1.15, p, (0, HALF, 0), 8)); p, a = q, a + da * .5
        k.cyl("yellow", .055, .005, .16, p + Vector((0, -math.sin(a), math.cos(a))) * .06, (a, 0, 0), 6)
    p, a = Vector((-o * .36, -.05, .22)), (.5 if shut < .5 else 1.3)
    for ln, w in ((.30, .16), (.28, .13)):
        d = Vector((-o * (.55 if shut < .5 else .05), -math.sin(a), math.cos(a))).normalized(); q = p + d * ln; k.add("gun", lambda bm, p=p, q=q, w=w: tube(bm, [p, q], w * .6, 8)); k.add("steel", lambda bm, p=p, w=w: _blob(bm, p, (w * .62,) * 3, segs=8, rings=6)); p = q; a += .5
    return k.done(name, col)


def thigh(name, col, liv, s):
    L, o = 2.0, -s; k = Kit(liv); k.cyl("gun", .32, .28, L, (0, 0, L / 2), seg=14); k.plate("red", (.86, .92), (.70, .74), 1.15, (0, .04, .34)); k.zig((0, .47, .92), .62, .22, 4, thick=.11); k.plate("red", (.20, .62), (.14, .46), .95, (o * .45, 0, .40)); k.box("white", (.06, .14, .7), (o * .56, 0, .86)); k.vents((0, -.44, .85), .50, .60, 5); k.bolts("steel", [(x, .50, z) for x in (-.26, .26) for z in (.46, 1.38)])
    k.ram((o * -.34, -.34, .25), (o * -.34, -.36, 1.95), .065); k.ram((o * .30, -.34, .25), (o * .30, -.36, 1.95), .065); k.cyl("steel", .42, .42, .74, (0, 0, L), (0, HALF, 0), 18); k.cyl("yellow", .24, .24, .82, (0, 0, L), (0, HALF, 0), 14); k.cyl("dark", .10, .10, .86, (0, 0, L), (0, HALF, 0), 10)
    return k.done(name, col)


def shin(name, col, liv, s):
    """With a wheel of the kart behind the calf, and the guard of the knee."""
    L, o = 2.2, -s; k = Kit(liv); k.cyl("gun", .28, .24, L, (0, 0, L / 2), seg=14); k.plate("red", (.78, .86), (1.04, 1.12), 1.45, (0, .04, .30)); k.plate("gun", (1.08, 1.16), (.86, .92), .20, (0, .04, 1.77)); k.plate("red", (.56, .26), (.70, .36), .78, (0, .46, -.34), (-.10, 0, 0)); k.cyl("yellow", .13, .01, .46, (0, .74, -.02), (-HALF, 0, 0), 8)
    k.zig((0, .60, 1.02), .74, .24, 4, thick=.12); k.zig((0, .66, 1.42), .80, .24, 4, thick=.12); k.box("hot", (.44, .06, .08), (0, .55, .62)); k.wheel((o * .62, -.18, 1.00), .52, .34); k.vents((0, -.56, 1.15), .60, .80, 6)
    k.ram((0, -.36, -.05), (0, -.50, .75), .07); k.hose([(o * -.40, .30, .2), (o * -.62, .36, .8), (o * -.50, .30, 1.7)], .05); k.bolts("steel", [(x, .60, z) for x in (-.34, .34) for z in (.44, 1.62)])
    return k.done(name, col)


def foot(name, col, liv, s):
    """Origin at the ankle, .75 above the sole; 2.5 m long. The sole looks down with teeth."""
    k = Kit(liv); k.cyl("steel", .30, .30, .70, (0, 0, 0), (0, HALF, 0), 16); k.plate("gun", (1.35, 2.35), (1.15, 1.95), .24, (0, .28, -.75)); k.plate("red", (1.20, 1.30), (.70, .55), .52, (0, .52, -.52), shift=(0, -.25)); k.plate("red", (.95, .70), (.60, .40), .60, (0, -.40, -.52)); k.box("white", (.80, .10, .10), (0, 1.02, -.34), (.5, 0, 0)); k.box("white", (.66, .10, .10), (0, .78, -.16), (.5, 0, 0)); k.box("hot", (.70, .05, .06), (0, 1.36, -.60))
    for x in (-.42, 0, .42):
        k.plate("yellow", (.34, .50), (.24, .20), .30, (x, 1.34, -.75), shift=(0, -.12)); k.cyl("steel", .06, .06, .5, (x * .7, .10, -.12), (.7, 0, 0), 8)
    for y in (-.6, -.2, .2, .6, 1.0):
        k.box("dark", (1.38, .12, .10), (0, y, -.72))
    k.bolts("steel", [(s * .56, y, -.38) for y in (.3, .55, .8)], axis="x")
    return k.done(name, col)


def big_gun(name, col, liv):
    """On the right shoulder; origin at its mount, barrel along +Y, mouth at (0, 2.3, .35)."""
    k = Kit(liv); k.cyl("steel", .20, .24, .3, (0, 0, .05), seg=12); k.plate("red", (.62, 1.5), (.46, 1.2), .52, (0, .10, .12)); k.cyl("gun", .20, .17, 1.7, (0, 1.35, .35), (-HALF, 0, 0), 16); k.cyl("red", .25, .25, .34, (0, 2.10, .35), (-HALF, 0, 0), 16); k.cyl("dark", .13, .13, .04, (0, 2.27, .35), (-HALF, 0, 0), 14); k.zig((.29, .1, .38), .9, .16, 4, "x", thick=.08); k.zig((-.29, .1, .38), .9, .16, 4, "x", thick=.08)
    for y in (.95, 1.25, 1.55):
        k.cyl("yellow", .22, .22, .07, (0, y, .35), (-HALF, 0, 0), 16)
    k.box("hot", (.12, .30, .06), (0, .4, .66)); k.hose([(.2, -.6, .4), (.3, -.95, .1), (.1, -1.0, -.4)], .06, "yellow")
    return k.done(name, col)


def pod(name, col, liv):
    """On the left shoulder: nine missiles, looking along +Y."""
    k = Kit(liv); k.cyl("steel", .20, .24, .3, (0, 0, .05), seg=12); k.box("gun", (1.05, 1.10, .92), (0, .05, .62)); k.box("red", (1.12, .90, .20), (0, .0, 1.05)); k.box("red", (1.14, .90, .16), (0, .0, .18)); k.zig((.54, .0, .62), .8, .24, 4, "x", thick=.10); k.zig((-.54, .0, .62), .8, .24, 4, "x", thick=.10)
    for x in (-.31, 0, .31):
        for z in (.34, .63, .92):
            k.cyl("dark", .135, .135, .05, (x, .60, z), (HALF, 0, 0), 12); k.cyl("fire", .10, .015, .22, (x, .70, z), (-HALF, 0, 0), 10)
    return k.done(name, col)


def pack_(name, col, liv):
    """The kart's engine on its back: four exhausts, mouths at (+-.42 / +-.78, -.62, 1.55)."""
    k = Kit(liv); k.box("gun", (1.7, .62, 1.2), (0, 0, 0)); k.box("red", (1.2, .20, .80), (0, -.34, .05)); k.zig((0, -.46, .05), 1.0, .30, 4, thick=.13)
    for i in range(6):
        k.box("steel", (1.76, .66, .05), (0, 0, -.5 + .2 * i))
    for x in (-.78, -.42, .42, .78):
        k.add("steel", lambda bm, x=x: tube(bm, [(x, -.20, .3), (x, -.50, .75), (x, -.55, 1.10), (x * 1.05, -.62, 1.55)], [.13, .13, .14, .17], 12)); k.cyl("dark", .13, .13, .02, (x * 1.05, -.625, 1.56), seg=12); k.cyl("yellow", .19, .19, .08, (x, -.54, 1.05), seg=12)
    return k.done(name, col)


BOT = {"pelvis": (pelvis,), "waist": (waist,), "chest": (chest,), "head": (head,), "gun": (big_gun,), "pod": (pod,), "pack": (pack_,), **{f"{n}_{c}": (fn, s) for n, fn in (("pauldron", pauldron), ("upper", upper_arm), ("fore", forearm), ("thigh", thigh), ("shin", shin), ("foot", foot)) for c, s in (("r", 1), ("l", -1))},
       **{f"{n}_{c}": (hand, s, v) for n, v in (("claw", 0.0), ("fist", 1.0)) for c, s in (("r", 1), ("l", -1))}}


def bot(name, col, part, *livery):
    fn, *args = BOT[part]; return fn(name, col, livery, *args)


# ================================================================================================ the engine, cut open
BORE, PITCH, THROW, ROD = .30, .40, .17, .62             # units of the model; crank along Y, pistons go up


def _metal():
    return dict(steel=_mat("EngSteel", "#C4CCE8", .25, .6, .06), iron=_mat("EngIron", "#5C5E82", .5, .4, .04), dark=_mat("EngDark", "#1A1A2C", .7), gold=_mat("EngGold", "#F2B53A", .3, .4, .16), red=_mat("EngRed", "#E8333A", .4, .1, .16), hot=_mat("EngHot", "#FFB02E", .2, 0, 3.0), blue=_mat("EngBlue", "#3C8CFF", .2, 0, 1.2))


def engine_block(name, col, n=4):
    """The half behind the pistons, a tray for the crank, the head with its plugs, and the exhaust, whose mouth is at (.55, -1.75, .55)."""
    m = _metal(); L = n * PITCH + .16

    def iron(bm):
        _cube(bm, (.10, L, 1.35), (-.26, 0, .62)); _cube(bm, (.62, L, .10), (0, 0, -.32)); _cube(bm, (.62, .07, .55), (0, -L / 2, -.08)); _cube(bm, (.62, .07, .55), (0, L / 2, -.08))
        for i in range(n + 1):
            _cube(bm, (.30, .06, .95), (-.12, (i - n / 2) * PITCH, .75))
        for i in range(7):                                                             # cooling fins
            _cube(bm, (.20, L + .08, .035), (-.40, 0, .22 + .14 * i))

    def pipe(bm):
        for i in range(n):
            y = (i - (n - 1) / 2) * PITCH; tube(bm, [(-.05, y, 1.36), (.05, y, 1.62), (.02, y - .25, 1.70), (0, -L / 2 - .1, 1.62)], .075, 8)
        tube(bm, [(0, -L / 2 - .05, 1.62), (.2, -L / 2 - .35, 1.4), (.45, -L / 2 - .55, .85), (.55, -1.60, .60), (.55, -1.75, .55)], [.10, .11, .14, .16, .13], 12)

    def plugs(bm):
        for i in range(n):
            y = (i - (n - 1) / 2) * PITCH; _cone(bm, .05, .04, .22, (.02, y, 1.50), seg=8)
    return _painted(name, [(m["iron"], iron), (m["red"], lambda bm: _cube(bm, (.60, L, .20), (0, 0, 1.30))), (m["gold"], pipe), (m["steel"], plugs), (m["dark"], lambda bm: _cone(bm, .10, .10, .02, (.55, -1.76, .55), (HALF, 0, 0), 12))], col)


def crank(name, col, n=4):
    """Turns about its Y axis; the pin of cylinder i is up for i = 0, 3 and down for 1, 2 at angle 0."""
    m = _metal(); L = n * PITCH; pin = lambda i: 1 if i in (0, 3) else -1                              # noqa: E731

    def shaft(bm):
        for i in range(n + 1):
            _cone(bm, .075, .075, .13, (0, (i - n / 2) * PITCH, 0), (HALF, 0, 0), 14)
        for i in range(n):
            _cone(bm, .06, .06, .22, (0, (i - (n - 1) / 2) * PITCH, pin(i) * THROW), (HALF, 0, 0), 12)

    def webs(bm):
        for i in range(n):
            for d in (-.10, .10):
                y = (i - (n - 1) / 2) * PITCH + d; _cube(bm, (.15, .055, .36), (0, y, pin(i) * .06)); _cone(bm, .17, .17, .055, (0, y, -pin(i) * .13), (HALF, 0, 0), 16)

    def fly(bm):
        _cone(bm, .40, .40, .09, (0, L / 2 + .22, 0), (HALF, 0, 0), 28)
        for k in range(20):
            a = 2 * math.pi * k / 20; _cube(bm, (.06, .09, .06), (.41 * math.cos(a), L / 2 + .22, .41 * math.sin(a)), (0, -a, 0))
    return _painted(name, [(m["steel"], shaft), (m["gold"], webs), (m["red"], fly), (m["dark"], lambda bm: [_cone(bm, .08, .08, .10, (.24 * math.cos(a), L / 2 + .22, .24 * math.sin(a)), (HALF, 0, 0), 12) for a in (0, 2.1, 4.2)])], col)


def piston_top(name, col):
    """Origin at the pin of the rod."""
    m = _metal(); return _painted(name, [(m["steel"], lambda bm: _cone(bm, .165, .165, .24, (0, 0, .03), seg=22)), (m["dark"], lambda bm: [_cone(bm, .170, .170, .018, (0, 0, z), seg=22) for z in (.05, .085, .12)]), (m["gold"], lambda bm: _cone(bm, .05, .05, .34, (0, 0, -.02), (HALF, 0, 0), 12))], col)


def con_rod(name, col):
    """From the pin of the piston (origin) along +Z to the crank, ROD long."""
    m = _metal(); return _painted(name, [(m["gold"], lambda bm: (_cube(bm, (.07, .05, ROD), (0, 0, ROD / 2)), _cone(bm, .10, .10, .09, (0, 0, ROD), (HALF, 0, 0), 14), _cone(bm, .07, .07, .08, (0, 0, 0), (HALF, 0, 0), 12)))], col)


def bang(name, col):
    """The fire over a piston: a burning star, scaled by the plan."""
    a, b = _mat("BangA", "#FF7A1A", .3, 0, 4.0), _mat("BangB", "#FFF2B0", .3, 0, 7.0)

    def star(bm):
        for k in range(9):
            q = 2 * math.pi * k / 9; _cone(bm, .05, .0, .17, (.10 * math.cos(q), .10 * math.sin(q), .02 * (k % 3)), (HALF, 0, q + HALF), 6)
        _blob(bm, (0, 0, 0), (.13, .13, .07), segs=12, rings=8)
    return _painted(name, [(a, star), (b, lambda bm: _blob(bm, (0, 0, .02), (.08, .08, .07), segs=10, rings=7))], col)


# ================================================================================================ the start
def gantry(name, col):
    """Over the road, 12 m wide, 5.6 m high, looks along -Y (at those who wait). Its lamps are props of their own (LAMPS)."""
    m = _metal(); w = _mat("GanWhite", "#F4F4FF", .5, 0, .20)

    def frame(bm):
        for s in (-1, 1):
            for dx in (-.25, .25):
                _cube(bm, (.12, .12, 6.4), (s * 6.4 + dx, 0, 3.2))
            for k in range(9):
                _cube(bm, (.62, .07, .07), (s * 6.4, 0, .4 + .7 * k), (0, .7 * (-1) ** k, 0))
        for z in (5.4, 6.3):
            _cube(bm, (12.8, .14, .12), (0, 0, z))
        for k in range(18):
            _cube(bm, (1.05, .07, .07), (-6.0 + .706 * k, 0, 5.85), (0, .95 * (-1) ** k, 0))

    def checks(bm, odd):
        for i in range(32):
            for j in range(2):
                if (i + j) % 2 == odd:
                    _cube(bm, (.40, .05, .30), (-6.2 + .40 * i, -.10, 6.62 + .30 * j))
    return _painted(name, [(m["iron"], frame), (w, lambda bm: checks(bm, 0)), (m["dark"], lambda bm: checks(bm, 1)), (m["dark"], lambda bm: _cube(bm, (5.4, .30, 1.35), (0, -.22, 5.0))), (m["red"], lambda bm: (_cube(bm, (5.6, .34, .10), (0, -.22, 5.70)), _cube(bm, (5.6, .34, .10), (0, -.22, 4.30)))),
                           (_mat("LampOff", "#4A1420", .5), lambda bm: [_cone(bm, .36, .36, .06, (x, -.39, z), (HALF, 0, 0), 18) for x in LAMPS for z in (4.68, 5.34)])], col)


LAMPS = (-2.1, -1.05, 0.0, 1.05, 2.1)


def lamp(name, col, i, hexstr="#FF2838"):
    """One column of the start lights, lit. Same origin as the gantry."""
    a, b = _mat("Lamp" + hexstr[1:], hexstr, .3, 0, 1.5), _mat("Lamc" + hexstr[1:], "#FF7A70", .3, 0, 1.6)
    return _painted(name, [(a, lambda bm: [_cone(bm, .37, .37, .08, (LAMPS[i], -.41, z), (HALF, 0, 0), 20) for z in (4.68, 5.34)]), (b, lambda bm: [_cone(bm, .16, .16, .10, (LAMPS[i], -.42, z), (HALF, 0, 0), 14) for z in (4.68, 5.34)])], col)


def dress(name, col, s0, s1, seed=1):
    """What stands beside the road from s0 to s1 (world coordinates; pose it at the origin): boards with running arrows, flags, light towers, tyres."""
    from pkc_anim.shots import track_frame, track_value
    m = dict(navy=_mat("DrNavy", "#23256A", .5, 0, .16), cyan=_mat("DrCyan", "#22E4F0", .3, 0, 1.3), gold=_mat("DrGold", "#FFC83A", .3, 0, .9), red=_mat("DrRed", "#E8333A", .5, 0, .22), white=_mat("DrWhite", "#F4F4FF", .5, 0, .24), steel=_mat("DrSteel", "#8E9AD0", .4, .3, .06), dark=_mat("DrDark", "#20203A", .8), lamp=_mat("DrLamp", "#FFF2C8", .2, 0, 5.0), pink=_mat("DrPink", "#FF5FB2", .5, 0, .4), green=_mat("DrGreen", "#2FCB5A", .5, 0, .3)); parts = {k: [] for k in m}
    n = int((s1 - s0) / 4.0); fx = ("cyan", "gold", "pink", "green")

    def frame(s, lat):
        P, H, L = track_frame(s, lat); return Matrix.Translation(Vector(P[0])) @ Matrix.Rotation(math.atan2(H[0, 1], H[0, 0]) - HALF, 4, "Z")

    def cube(k, M, size, loc, rot=(0, 0, 0)):
        def fn(bm):
            old = set(bm.verts); _cube(bm, size, loc, rot); bmesh.ops.transform(bm, matrix=M, verts=[v for v in bm.verts if v not in old])
        parts[k].append(fn)
    for side in (-1, 1):
        for i in range(n):
            s = s0 + 4.0 * i; w = float(track_value("width_left" if side > 0 else "width_right", s)); M = frame(s, side * (w + 2.5)); f = -side; cube("navy", M, (.16, 3.9, .95), (0, 0, .62)); cube("red" if i % 2 else "white", M, (.20, 3.95, .12), (0, 0, 1.12)); cube("red" if i % 2 else "white", M, (.20, 3.95, .12), (0, 0, .10))
            for j in range(3):                                                         # arrows that point where the race goes
                for q in (-1, 1):
                    cube(fx[(i // 6) % 4], M, (.05, .52, .13), (f * .10, -1.2 + 1.2 * j, .62 + q * .16), (q * .72, 0, 0))
            if i % 5 == 2:                                                             # a flag
                M = frame(s, side * (w + 3.5)); cube("steel", M, (.08, .08, 5.2), (0, 0, 2.6))
                for j in range(4):
                    cube(fx[(i // 5 + (j % 2)) % 4] if j % 2 else "white", M, (.05, .34, 2.6 - .25 * j), (0, -.22 - .34 * j, 3.7 + .1 * j), (.06 * j, 0, .10 * (-1) ** j))
            if i % 12 == 6:                                                            # a tower with lamps
                M = frame(s, side * (w + 6.4)); cube("steel", M, (.30, .30, 11.0), (0, 0, 5.5)); cube("dark", M, (.35, 3.0, 1.5), (0, 0, 11.4), (0, -f * .35, 0))
                for a in (-1.05, -.35, .35, 1.05):
                    for b in (-.36, .36):
                        cube("lamp", M, (.10, .52, .52), (f * .24 + (-.12 * b * f), a, 11.4 + b), (0, -f * .35, 0))
            if i % 9 == 4:                                                             # tyres
                M = frame(s, side * (w + 1.8))
                for a in range(4):
                    for z in range(2):
                        cube("red" if (a + z) % 2 else "white", M, (.48, .48, .26), (0, -.75 + .5 * a, .15 + .28 * z))
    return _painted(name, [(m[k], lambda bm, v=v: [f(bm) for f in v]) for k, v in parts.items() if v], col)


# ================================================================================================ the road breaks up
def _lava_mat():
    """Crust, orange, yellow: it glows by itself and flows with the clock of the scene."""
    m = _mat("Lava", "#FF6A14", .5, 0, 2.0); nt = m.node_tree
    if nt.nodes.get("LavaRamp"):
        return m
    N, K = nt.nodes, nt.links; co = N.new("ShaderNodeTexCoord"); a = N.new("ShaderNodeTexNoise"); a.noise_dimensions = "4D"; a.inputs["Scale"].default_value = .55; a.inputs["Detail"].default_value = 3.0; a.inputs["Distortion"].default_value = 1.2; r = N.new("ShaderNodeValToRGB"); r.name = "LavaRamp"; e = r.color_ramp
    e.elements[0].position, e.elements[0].color = .40, (.05, .005, .004, 1); e.elements[1].position, e.elements[1].color = .70, (1.0, .62, .10, 1)
    for p, c in ((.47, (.42, .022, .006, 1)), (.55, (1.0, .11, .008, 1)), (.63, (1.0, .30, .015, 1))):
        e.elements.new(p).color = c
    d = a.inputs["W"].driver_add("default_value").driver; d.type = "SCRIPTED"; d.expression = "frame * 0.008"
    b = N["Principled BSDF"]; K.new(co.outputs["Object"], a.inputs["Vector"]); K.new(a.outputs["Fac"], r.inputs["Fac"]); b.inputs["Base Color"].default_value = (.03, .004, .003, 1); b.inputs["Specular IOR Level"].default_value = 0.0; K.new(r.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.35
    return m


def lava(name, col, s0, s1, half=8.4, up=.10):
    """A river of lava along the road, over it (world coordinates; pose it at the origin)."""
    from pkc_anim.shots import track_frame

    def fn(bm):
        S = np.arange(s0, s1 + .1, 2.0); X = np.linspace(-half, half, 9); rows = []
        for i, s in enumerate(S):
            t = min(i, len(S) - 1 - i); w = min(1.0, .35 + .22 * t) * (1 + .06 * math.sin(3.1 * i)); P = track_frame(np.full(9, s), X * w, up)[0]; rows.append([bm.verts.new(p) for p in P])
        for a, b in zip(rows, rows[1:]):
            for k in range(8):
                bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
        bm.normal_update()
        for f in bm.faces:
            if f.normal.z < 0:
                f.normal_flip()
    return _painted(name, [(_lava_mat(), fn)], col)


def slab(name, col, L, W, seed, kerb=0, thick=1.1):
    """A piece of road, L along the race (Y) and W across, with a broken edge; origin in the middle of its top. kerb: -1 / 1 a kerb on that side."""
    rng = np.random.default_rng(seed); top, rock, hot, white, red = _mat("SlabTop", "#5E5C7E", .85, 0, .03), _mat("SlabRock", "#3A2A3E", .9), _mat("SlabHot", "#FF6A14", .5, 0, 2.2), _mat("DrWhite", "#F4F4FF", .5, 0, .24), _mat("DrRed", "#E8333A", .5, 0, .22); edge = []
    for (x0, y0), (x1, y1), n in (((-1, -1), (1, -1), 4), ((1, -1), (1, 1), 6), ((1, 1), (-1, 1), 4), ((-1, 1), (-1, -1), 6)):
        for k in range(n):
            t = k / n; j = rng.uniform(-.20, .05, 2) if k else (-.05, -.05); x, y = (x0 + (x1 - x0) * t) * W / 2, (y0 + (y1 - y0) * t) * L / 2; edge.append((x + np.sign(x0 if x0 == x1 else 0) * j[0], y + np.sign(y0 if y0 == y1 else 0) * j[1]))
    low = [(x * rng.uniform(.80, .94), y * rng.uniform(.84, .95)) for x, y in edge]; n = len(edge)

    def cap(bm):
        bm.faces.new([bm.verts.new((x, y, 0)) for x, y in edge])

    def side(bm, z0, z1, a0, a1):
        p = [[bm.verts.new((x + (q - x) * a, y + (w - y) * a, z)) for (x, y), (q, w) in zip(edge, low)] for z, a in ((z0, a0), (z1, a1))]
        for k in range(n):
            bm.faces.new((p[1][k], p[1][(k + 1) % n], p[0][(k + 1) % n], p[0][k]))

    def paint(bm, odd=None):
        if odd is None:
            _cube(bm, (.14, L * .55, .02), (0, 0, .005))
        if kerb:
            c = max(2, int(L / .8))
            for k in range(c):
                if odd is None or k % 2 == odd:
                    _cube(bm, (.55, L * .90 / c, .06), (kerb * (W / 2 - .42), (-.45 + .90 * (k + .5) / c) * L, .02))
    o = _painted(name, [(top, cap), (rock, lambda bm: side(bm, 0, -thick * .72, 0, .8)), (hot, lambda bm: side(bm, -thick * .72, -thick, .8, 1)), (white, lambda bm: paint(bm)), *([(red, lambda bm: paint(bm, 0))] if kerb else [])], col); o.data.set_sharp_from_angle(angle=math.radians(30))
    return o


def crack(name, col, seed, L=9.0):
    """A crack that glows, on the road: along +Y from the origin, with branches."""
    rng = np.random.default_rng(seed)

    def fn(bm):
        def run(p, a, ln, w, deep):
            pts = [np.array(p, float)]
            while ln > 0:
                st = rng.uniform(.5, .9); a2 = a + rng.uniform(-.75, .75); pts.append(pts[-1] + st * np.array([math.sin(a2), math.cos(a2)])); ln -= st
                if deep and rng.random() < .38:
                    run(pts[-1], a + rng.choice([-1, 1]) * rng.uniform(.6, 1.2), rng.uniform(1.0, 2.6), w * .55, deep - 1)
            m = len(pts); V = []
            for i, q in enumerate(pts):
                d = pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]; d = d / max(np.linalg.norm(d), 1e-6); h = w * (1 - .85 * i / (m - 1)) * rng.uniform(.7, 1.3); V.append((bm.verts.new((q[0] + d[1] * h, q[1] - d[0] * h, .03)), bm.verts.new((q[0] - d[1] * h, q[1] + d[0] * h, .03))))
            for (a_, b_), (c_, d_) in zip(V, V[1:]):
                bm.faces.new((a_, c_, d_, b_))
        run((0, 0), 0.0, L, .22, 2)
    return _painted(name, [(_mat("CrackHot", "#FF7414", .4, 0, 1.5), fn)], col)


def spike(name, col, seed, h=5.0):
    """Rock that comes out of the ground beside the road; glows at its foot. Origin at the ground."""
    rng = np.random.default_rng(seed); rock, hot = _mat("SlabRock", "#3A2A3E", .9), _mat("SlabHot", "#FF6A14", .5, 0, 2.2)

    def rocks(bm):
        for k in range(5):
            a, q = rng.uniform(0, 6.3), rng.uniform(.5, 1.0) if k else 1.0; _cone(bm, .95 * q, .08, h * q, (1.0 * math.cos(a) * (k > 0), 1.0 * math.sin(a) * (k > 0), h * q / 2 - .3), (rng.uniform(-.22, .22), rng.uniform(-.22, .22), a), 6)
    return _painted(name, [(rock, rocks), (hot, lambda bm: _ring(bm, 1.55, .22, Matrix.Translation((0, 0, .05)) @ Matrix.Rotation(HALF, 4, "X"), 14, 6))], col)


# ================================================================================================ rope, hat, shell
def cord(name, col, n, r=.035, closed=False, hexstr="#F2C46A"):
    """A rope through n points; its shape parameters are the points themselves (3 n numbers), in world coordinates."""
    k = 6; ang = 2 * np.pi * np.arange(k) / k

    def pose(par):
        P = np.asarray(par, float).reshape(n, 3); T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); up = np.where(np.abs(T[:, 2:]) > .95, [[1.0, 0, 0]], [[0, 0, 1.0]]); A = np.cross(T, up); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A)
        return (P[:, None] + r * (np.cos(ang)[None, :, None] * A[:, None] + np.sin(ang)[None, :, None] * B[:, None])).reshape(-1, 3)

    def fn(bm):
        P = np.column_stack([np.cos(np.arange(n)), np.sin(np.arange(n)), np.arange(n) * .1]); V = [bm.verts.new(p) for p in pose(P)]
        for i in range(n if closed else n - 1):
            for j in range(k):
                a, b = i * k, ((i + 1) % n) * k; bm.faces.new((V[a + j], V[a + (j + 1) % k], V[b + (j + 1) % k], V[b + j]))
    SHAPES[name] = pose
    return _painted(name, [(_mat("Rope" + hexstr[1:], hexstr, .8, 0, .35), fn)], col)


def hat(name, col):
    """A cowboy hat for a helmet; origin at the brim."""
    a, b = _mat("HatBrown", "#A8622E", .8, 0, .14), _mat("HatBand", "#E8333A", .6, 0, .2)

    def felt(bm):
        n = 28; rows = [[bm.verts.new((r * math.cos(q) * 1.0, r * math.sin(q) * 1.15, .13 * abs(math.cos(q)) ** 2 * (r / .36) ** 2 - .02 * abs(math.sin(q)))) for q in np.linspace(0, 2 * np.pi, n, endpoint=False)] for r in (.12, .24, .36)]
        for p, q in zip(rows, rows[1:]):
            for k in range(n):
                bm.faces.new((p[k], q[k], q[(k + 1) % n], p[(k + 1) % n]))
        _cone(bm, .185, .135, .20, (0, 0, .10), seg=20); _blob(bm, (-.055, 0, .20), (.075, .13, .05)); _blob(bm, (.055, 0, .20), (.075, .13, .05))
    return _painted(name, [(a, felt), (b, lambda bm: _cone(bm, .190, .182, .05, (0, 0, .035), seg=20))], col)


def shell(name, col):
    """What the tank fires; nose along +Y."""
    g, r, h = _mat("ShellGold", "#FFC83A", .25, .4, .6), _mat("ShellRed", "#E8333A", .4, 0, .5), _mat("ShellHot", "#FFF2B0", .3, 0, 5.0); R = (-HALF, 0, 0)
    return _painted(name, [(g, lambda bm: _cone(bm, .20, .20, .62, (0, 0, 0), R, 16)), (r, lambda bm: _cone(bm, .20, .02, .40, (0, .50, 0), R, 16)), (h, lambda bm: _cone(bm, .17, .05, .30, (0, -.44, 0), (HALF, 0, 0), 12))], col)


def thrown_driver(name, col, pose, suit, helmet):
    """A driver without a kart, in the colours of theirs."""
    from pkc_render.props import friend
    o = friend(name, col, pose)
    for i, h in ((n, {"PKC_FriendSuit": suit, "PKC_FriendHelmet": helmet}.get(m.name)) for n, m in enumerate(o.data.materials)):
        if h:
            o.data.materials[i] = _mat(f"Thr{h[1:]}", h, .5, 0, .12)
    return o


def glow_lamp(name, col, hexstr, size=.6):
    """A point light; its power comes from plan.props["lights"][name]."""
    li = bpy.data.lights.new(name, "POINT"); li.color = [(int(hexstr[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]; li.shadow_soft_size = size; li.energy = 0.0
    o = bpy.data.objects.new(name, li); col.objects.link(o); return o


BUILDERS = {"glow_lamp": glow_lamp, "bot": bot, "engine_block": engine_block, "crank": crank, "piston_top": piston_top, "con_rod": con_rod, "bang": bang, "gantry": gantry, "lamp": lamp, "dress": dress, "lava": lava, "slab": slab, "crack": crack, "spike": spike, "cord": cord, "hat": hat, "shell": shell, "thrown_driver": thrown_driver}
