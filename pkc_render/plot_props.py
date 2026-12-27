"""Props of the reel "Race 4, part 1": drivers on foot and heads with eyes, the garage where they plot, saws on arms, burning
horses, a kart that flies with a rotary gun, a ramp, a road made of clouds.

Same contract as pkc_render.xmas_props (+Y front, +X right). Meshes that move are functions in SHAPES.
"""
from __future__ import annotations
import math

import bmesh
import numpy as np
from mathutils import Matrix, Vector

from pkc_anim.pilot import J
from pkc_render.kart_template import _blob
from pkc_render.passes import CLASS_INDEX
from pkc_render.props import _cone, _cube, _ring
from pkc_render.dev_props import _lathe
from pkc_render.robot_props import Kit, _painted
from pkc_render.xmas_props import SHAPES, _from_table, _mat, _table, tube

HALF = math.pi / 2


# ------------------------------------------------------------------------------------- drivers on foot
def _capsule(seg=9):
    """Unit capsule between two joints: (part 0/1 along, direction x, y, cap) rows and faces."""
    rows = [(0.0, .0, -1.0), (0.0, .72, -.70), (0.0, 1.0, 0.0), (.5, 1.04, 0.0), (1.0, 1.0, 0.0), (1.0, .72, .70), (1.0, .0, 1.0)]; V = np.array([(w, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), c) for w, r, c in rows for k in range(seg)], np.float32)
    F = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(rows) - 1) for k in range(seg)]; return V, np.array(F, np.int32)


# (joint, joint, radius at each, flatness front to back, material)
LIMBS = [("hip", "neck", .150, .185, .72, "suit"), ("hip", "hip", .165, .165, .80, "suit"), ("shr", "elr", .072, .060, 1, "suit"), ("elr", "har", .058, .048, 1, "trim"), ("shl", "ell", .072, .060, 1, "suit"), ("ell", "hal", .058, .048, 1, "trim"), ("har", "har", .066, .066, 1, "glove"), ("hal", "hal", .066, .066, 1, "glove"),
         ("thr", "knr", .098, .074, 1, "suit"), ("knr", "for_", .072, .056, 1, "suit"), ("thl", "knl", .098, .074, 1, "suit"), ("knl", "fol", .072, .056, 1, "suit"), ("for_", "toe", .070, .062, 1, "glove"), ("fol", "toe", .070, .062, 1, "glove"), ("shr", "shl", .090, .090, .9, "suit"), ("neck", "top", .066, .066, 1, "glove"), ("belt", "belt", .158, .158, .80, "trim"), ("chest", "chest", .10, .10, .5, "white")]


def pilot(name, col, suit, trim):
    """Someone in a racing suit; shape parameters: the 14 joints of pkc_anim.pilot."""
    C, F = _capsule(); n = len(C); mats = {"suit": _mat(f"Suit{suit[1:]}", suit, .7, 0, .10), "trim": _mat(f"Suit{trim[1:]}", trim, .7, 0, .10), "glove": _mat("SuitGlove", "#1E1C3A", .7, 0, .02), "white": _mat("SuitPatch", "#F4F4FF", .6, 0, .2)}; names = list(mats)

    def pose(par):
        P = np.asarray(par, float).reshape(-1, 3); q = lambda k: P[J[k]]; out = []; right = q("shr") - q("shl"); right /= max(np.linalg.norm(right), 1e-6); up = q("neck") - q("hip"); up /= max(np.linalg.norm(up), 1e-6); fwd = np.cross(up, right)                # noqa: E731
        for a, b, r0, r1, flat, _ in LIMBS:
            p = q("hip") + .13 * up if a == "belt" else q("hip") + .34 * up + .10 * fwd if a == "chest" else q(a); w = p + 1e-4 * up if a == b else p + .12 * fwd - .035 * up if b == "toe" else p + .14 * up if b == "top" else q(b); d = w - p; L = np.linalg.norm(d); z = d / max(L, 1e-9) if L > 1e-3 else up
            x = right - z * (right @ z); x = x / np.linalg.norm(x) if np.linalg.norm(x) > .2 else np.cross(fwd, z) / max(np.linalg.norm(np.cross(fwd, z)), 1e-9); y = np.cross(z, x); r = r0 + (r1 - r0) * C[:, 0]; out.append(p + d * C[:, :1] + x * (C[:, 1] * r)[:, None] + y * (C[:, 2] * r * flat)[:, None] + z * (C[:, 3] * r)[:, None])
        return np.concatenate(out)
    rest = np.zeros((len(J), 3)); rest[:, 2] = np.linspace(.2, 1.4, len(J)); rest[J["shr"], 0], rest[J["shl"], 0] = .2, -.2; SHAPES[name] = pose; loops = np.concatenate([F.ravel() + n * i for i in range(len(LIMBS))]).astype(np.int32)
    return _from_table(name, col, pose(rest), loops, np.full(len(F) * len(LIMBS), 4, np.int32), np.repeat([names.index(k[5]) for k in LIMBS], len(F)).astype(np.int32), list(mats.values()), True)


EYE, EYE_R = np.array([.051, .098, .004]), .0415


def head(name, col, helmet, stripe, white="#FFFFFF"):
    """A helmet with its visor up; behind it a black balaclava and two eyes. Shape parameters: pkc_anim.pilot.face()."""
    mats = {"shell": _mat(f"Helm{helmet[1:]}", helmet, .28, .05, .10), "stripe": _mat(f"Helm{stripe[1:]}", stripe, .3, 0, .12), "cloth": _mat("Balaclava", "#25233C", .9, 0, .02), "white": _mat("EyeWhite", white, .4, 0, .75), "pupil": _mat("EyeInk", "#06060E", .3), "lid": _mat("EyeLid", "#4C4670", .8, 0, .05), "glass": _mat("VisorUp", "#12122A", .12, .2, .02)}; names = list(mats); V, F, I, part = [], [], [], []

    def add(k, fn, what=0):
        bm = bmesh.new(); fn(bm); bm.verts.index_update(); b = len(V); V.extend(tuple(v.co) for v in bm.verts); F.extend(tuple(q.index + b for q in f.verts) for f in bm.faces); I.extend((k(f) if callable(k) else k) for f in bm.faces); part.extend([what] * len(bm.verts)); bm.free()

    def shell(bm):
        _blob(bm, (0, 0, 0), (.145, .160, .150), segs=40, rings=26); gone = [f for f in bm.faces if (c := f.calc_center_median()).y > .02 and abs(c.x) < .118 and -.052 < c.z < .058]; bmesh.ops.delete(bm, geom=gone, context="FACES")
    add(lambda f: "stripe" if abs(f.calc_center_median().x) < .030 or f.calc_center_median().z < -.098 else "shell", shell); add("cloth", lambda bm: _blob(bm, (0, -.004, 0), (.132, .136, .136), segs=24, rings=16))
    add("stripe", lambda bm: tube(bm, [(.152 * math.sin(a), .163 * math.cos(a), .062) for a in np.linspace(-.95, .95, 13)], .008, 6)); add("stripe", lambda bm: tube(bm, [(.150 * math.sin(a), .161 * math.cos(a), -.056) for a in np.linspace(-.95, .95, 13)], .008, 6))

    def glass(bm):                                                            # the visor, turned up over the forehead
        A = np.linspace(-1.15, 1.15, 14); rows = [[bm.verts.new((.158 * math.sin(a) * k, .170 * math.cos(a) * k, z)) for a in A] for k, z in ((1.0, .070), (.96, .105), (.84, .135))]
        for p, q in zip(rows, rows[1:]):
            for i in range(len(A) - 1):
                bm.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
    add("glass", glass); ball = lambda r, seg=16: (lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=12, radius=r))                                                       # noqa: E731

    def half(r, sg):
        def fn(bm):
            bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=r); bmesh.ops.delete(bm, geom=[v for v in bm.verts if sg * v.co.z < -1e-4], context="VERTS")
        return fn
    for i in (0, 1):
        o = 10 * (i + 1); add("white", ball(EYE_R), o + 1); add("pupil", lambda bm: _cone(bm, .0215, .0215, .006, (0, EYE_R - .0005, 0), (-HALF, 0, 0), 12), o + 2); add("white", lambda bm: _cone(bm, .0060, .0060, .004, (-.007, EYE_R + .0035, .009), (-HALF, 0, 0), 8), o + 2); add("lid", half(EYE_R * 1.075, 1), o + 3); add("lid", half(EYE_R * 1.075, -1), o + 4)
    V0 = np.array(V, np.float32); pt = np.array(part); sel = {k: pt == k for k in set(part) if k}
    rx = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); ry = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); rz = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])                # noqa: E731

    def pose(par):
        gx, gz, lid, scowl, low = (float(x) for x in par); W = V0.copy()
        for i, sg in ((0, 1), (1, -1)):
            c = EYE * [sg, 1, 1]; o = 10 * (i + 1); out = rz(-sg * .22); W[sel[o + 1]] = V0[sel[o + 1]] + c; W[sel[o + 2]] = V0[sel[o + 2]] @ (rz(-.75 * gx) @ rx(.55 * gz)).T + c; W[sel[o + 3]] = V0[sel[o + 3]] @ (out @ ry(-sg * .62 * scowl) @ rx(.62 - 1.02 * (lid + .25 * scowl) * 1.15)).T + c; W[sel[o + 4]] = V0[sel[o + 4]] @ (out @ rx(-.75 + 1.0 * low)).T + c
        return W
    SHAPES[name] = pose; loops = np.concatenate([np.array(f, np.int32) for f in F]); return _from_table(name, col, pose((0, 0, .1, 0, 0)), loops, np.array([len(f) for f in F], np.int32), np.array([names.index(k) for k in I], np.int32), list(mats.values()), True)


# -------------------------------------------------------------------------------------------- the garage
def garage(name, col):
    """A pit garage, 15 m wide (X) and 11 m deep: open on the left end (-X) and towards the camera (-Y); the back wall is at y = 4.6."""
    P = dict(wall=_mat("GrWall", "#4C5490", .8, 0, .04), low=_mat("GrLow", "#C23440", .7, 0, .06), floor=_mat("GrFloor", "#6E6C8C", .45, 0, .02), tile=_mat("GrTile", "#55537A", .45, 0, .02), steel=_mat("GrSteel", "#9CA4C8", .35, .4, .05), dark=_mat("GrDark", "#1C1B2E", .8), red=_mat("GrRed", "#E8333A", .45, 0, .16), gold=_mat("GrGold", "#FFC83A", .4, 0, .25), blue=_mat("GrBlue", "#2F6BFF", .45, 0, .2), lamp=_mat("GrLamp", "#FFF2C8", .3, 0, 5.0), cyan=_mat("GrCyan", "#22E4F0", .3, 0, 1.4), tyre=_mat("GrTyre", "#17161F", .9), wood=_mat("GrWood", "#A8683C", .8, 0, .05), white=_mat("GrWhite", "#F4F4FF", .6, 0, .2)); L = []; rng = np.random.default_rng(3)
    box = lambda k, s, c, r=(0, 0, 0): L.append((P[k], lambda bm: _cube(bm, s, c, r))); cyl = lambda k, r, d, c, rot=(0, 0, 0), seg=16: L.append((P[k], lambda bm: _cone(bm, r, r, d, c, rot, seg)))                # noqa: E731
    box("floor", (15, 13, .2), (0, -1.4, -.1)); L.append((P["tile"], lambda bm: [_cube(bm, (.98, .98, .01), (-7 + i, -7.4 + j, .004)) for i in range(15) for j in range(13) if (i + j) % 2]))
    box("wall", (15, .3, 4.4), (0, 4.75, 2.2)); box("low", (15, .06, .9), (0, 4.57, .45)); box("gold", (15, .07, .07), (0, 4.55, .94)); box("wall", (.3, 9.3, 4.4), (7.6, 0, 2.2)); box("low", (.06, 9.2, .9), (7.42, 0, .45)); box("wall", (.3, 1.6, 4.4), (-7.6, 3.9, 2.2)); box("wall", (.5, 6.5, .8), (-7.6, -.2, 4.0)); box("dark", (.35, 6.0, .28), (-7.55, -.1, 3.5))
    for x in np.arange(-6.5, 7, 2.6):
        box("dark", (.16, 9, .16), (x, 0, 4.28))
    for x in (-4.4, 0, 4.4):
        box("steel", (1.9, .34, .10), (x, .4, 4.02)); box("lamp", (1.7, .22, .05), (x, .4, 3.95)); box("dark", (.03, .03, .3), (x - .7, .4, 4.2)); box("dark", (.03, .03, .3), (x + .7, .4, 4.2))
    # tools on the wall
    box("dark", (3.5, .08, 1.5), (-1.6, 4.55, 2.05)); L.append((P["steel"], lambda bm: [(_cube(bm, (.06, .05, h), (-3.1 + .24 * i, 4.48, 2.45 - h / 2)), _ring(bm, .055, .02, Matrix.Translation((-3.1 + .24 * i, 4.48, 2.50)), 10, 5)) for i, h in enumerate(np.linspace(.75, .3, 7))])); L.append((P["red"], lambda bm: [_cube(bm, (.09, .06, .30), (-1.2 + .22 * i, 4.48, 2.2)) for i in range(5)])); L.append((P["steel"], lambda bm: [_cube(bm, (.035, .04, .26), (-1.2 + .22 * i, 4.48, 2.48)) for i in range(5)])); L.append((P["gold"], lambda bm: [_cube(bm, (.30, .06, .10), (-2.9 + .6 * i, 4.48, 1.5)) for i in range(3)]))
    # bench, drawers
    box("wood", (3.6, .75, .09), (-1.6, 4.15, .98)); box("red", (.9, .65, .92), (-2.9, 4.15, .47)); box("red", (.9, .65, .92), (-.3, 4.15, .47)); L.append((P["steel"], lambda bm: [_cube(bm, (.7, .04, .04), (x, 3.80, z)) for x in (-2.9, -.3) for z in (.25, .5, .75)])); box("blue", (.45, .3, .22), (-2.1, 4.1, 1.14)); cyl("gold", .10, .28, (-1.2, 4.1, 1.17)); cyl("white", .08, .22, (-.9, 4.2, 1.14))
    # shelves with tyres
    for z in (.55, 1.45, 2.35):
        box("steel", (3.4, .8, .07), (4.1, 4.15, z)); L.append((P["tyre"], lambda bm, z=z: [_ring(bm, .27, .12, Matrix.Translation((2.75 + .55 * i, 4.15, z + .43)) @ Matrix.Rotation(HALF, 4, "Z"), 16, 8) for i in range(6)])); L.append((P[("gold", "red", "cyan")[int(z)]], lambda bm, z=z: [_ring(bm, .27, .035, Matrix.Translation((2.86 + .55 * i, 4.15, z + .43)) @ Matrix.Rotation(HALF, 4, "Z"), 16, 6) for i in range(6)]))
    L.append((P["steel"], lambda bm: [_cube(bm, (.07, .07, 3.1), (x, y, 1.55)) for x in (2.4, 5.8) for y in (3.8, 4.5)]))
    # piles of tyres, cones, fuel, a jack
    for x, y, n in ((6.6, 2.6, 4), (6.5, 1.5, 3), (-6.4, 3.7, 4), (6.7, -3.4, 5)):
        L.append((P["tyre"], lambda bm, x=x, y=y, n=n: [_ring(bm, .28, .13, Matrix.Translation((x + rng.uniform(-.04, .04), y, .14 + .25 * i)) @ Matrix.Rotation(HALF, 4, "X"), 18, 8) for i in range(n)])); L.append((P["white"], lambda bm, x=x, y=y, n=n: _ring(bm, .28, .03, Matrix.Translation((x, y, .26 + .25 * (n - 1))) @ Matrix.Rotation(HALF, 4, "X"), 18, 6)))
    for x, y in ((-5.4, 3.9), (-5.0, 3.6)):
        L.append((P["low"], lambda bm, x=x, y=y: _cone(bm, .20, .04, .55, (x, y, .30), (0, 0, 0), 12))); box("low", (.42, .42, .04), (x, y, .03))
    for x, k in ((5.9, "red"), (6.6, "blue")):
        cyl(k, .26, .82, (x, .3, .41)); cyl("steel", .27, .05, (x, .3, .55)); cyl("steel", .27, .05, (x, .3, .25))
    # a screen with the grid, neon
    box("dark", (2.3, .10, 1.3), (1.0, 4.52, 2.95)); L.append((P["cyan"], lambda bm: [_cube(bm, (w, .03, .07), (.05 + w / 2, 4.45, 3.42 - .16 * i)) for i, w in enumerate((1.5, 1.1, 1.7, .9, 1.3, 1.0))])); L.append((P["gold"], lambda bm: [_cube(bm, (.10, .03, .07), (-.05, 4.45, 3.42 - .16 * i)) for i in range(6)])); box("cyan", (14.6, .05, .05), (0, 4.55, 3.95))
    o = _painted(name, L, col); o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons)); return o


def stand_(name, col):
    """The trestle under a kart that is being repaired; its top at z = .62."""
    s, r = _mat("GrSteel", "#9CA4C8", .35, .4, .05), _mat("GrRed", "#E8333A", .45, 0, .16); return _painted(name, [(s, lambda bm: [_cube(bm, (.07, .07, .85), (x * .40, y * .45, .30), (y * .25, 0, 0)) for x in (-1, 1) for y in (-1, 1)]), (r, lambda bm: [_cube(bm, (.10, 1.3, .08), (x * .40, 0, .62)) for x in (-1, 1)])], col)


def cloth(name, col):
    m = _mat("Cloth", "#FFD93B", .9, 0, .2); return _painted(name, [(m, lambda bm: (_cube(bm, (.20, .16, .025), (0, 0, 0), (.1, 0, .3)), _cube(bm, (.10, .12, .025), (.12, .02, .02), (0, .5, 0))))], col)


class Tint(Kit):
    """A Kit whose paints are named after their colour: the liveries of two machines do not overwrite each other."""

    def __init__(self, livery):
        base, line, helmet, ring, rim, tyre, glow = livery; p = lambda k, h, *a: _mat(f"Kit{k}{h[1:]}", h, *a)                # noqa: E731
        self.m = dict(red=p("a", base, .38, .25, .12), white=p("b", line, .45, .1, .16), gold=p("c", helmet, .32, .3, .14), green=p("d", tyre, .6, 0, .16), ring=p("e", ring, .4, 0, .3), yellow=p("f", rim, .35, .2, .22), steel=p("g", "#9CA4C8", .35, .5, .05), gun=p("h", "#4A4C6C", .45, .4, .03), dark=p("i", "#1C1B2E", .7), hot=p("j", glow, .2, 0, 3.2), fire=p("k", "#FF6A1A", .3, 0, 2.4)); self.p = []


# --------------------------------------------------------------------------------------------- the saws
LIV = ("#F4F4F0", "#E8333A", "#2C2940", "#FFC83A", "#FFC83A", "#2C2940", "#FF3A1E")                   # of the arms: base, line, helmet, ring, rim, tyre, glow


def saw_base(name, col):
    """What the arms are bolted to, over the back wheels: shoulders at (+-.62, -.62, .78)."""
    k = Tint(LIV); k.plate("gun", (1.0, .42), (.8, .34), .36, (0, -.66, .46)); k.cyl("steel", .13, .13, 1.42, (0, -.62, .78), (0, HALF, 0)); k.box("yellow", (.7, .05, .08), (0, -.88, .66)); k.box("hot", (.5, .04, .05), (0, -.89, .54))
    for s in (-1, 1):
        k.cyl("red", .17, .17, .16, (s * .62, -.62, .78), (0, HALF, 0), 16); k.cyl("yellow", .08, .08, .20, (s * .62, -.62, .78), (0, HALF, 0), 10); k.hose([(s * .3, -.7, .6), (s * .45, -.95, .8), (s * .6, -.7, .9)], .03)
    return k.done(name, col)


def saw_arm(name, col, fore=False):
    """A length of arm, one unit (1.25 m) along +Z, front +Y."""
    k = Tint(LIV); L = 1.25; k.plate("gun", (.20, .22), (.15, .16), L - .1, (0, 0, .05)); k.plate("white" if not fore else "yellow", (.25, .12), (.18, .10), L * .62, (0, .10, .22)); k.box("red", (.26, .14, .10), (0, .10, .36)); k.box("red", (.23, .13, .10), (0, .10, .62)); k.ram((.0, -.16, .10), (0, -.13, L - .1), .035); k.cyl("steel", .13, .13, .26, (0, 0, L), (0, HALF, 0), 14); k.cyl("red", .07, .07, .30, (0, 0, L), (0, HALF, 0), 10); k.hose([(.10, -.08, .1), (.17, -.2, .5), (.10, -.1, 1.1)], .025, "fire"); return k.done(name, col)


def saw_blade(name, col, r=.72, teeth=18):
    """A circular saw that turns round X; origin at its axle."""
    steel, edge, red, dark = _mat("SawSteel", "#C6CEEA", .22, .5, .14), _mat("SawEdge", "#FFFFFF", .2, .2, .9), _mat("SawRed", "#E8333A", .4, 0, .4), _mat("SawDark", "#24223A", .6)

    def disc(bm):
        _cone(bm, r * .86, r * .86, .035, (0, 0, 0), (0, HALF, 0), 36)

    def tooth(bm):
        for i in range(teeth):
            a, b, c = (2 * math.pi * (i + x) / teeth for x in (0, .95, .15)); p = [(r * .84 * math.cos(a), r * .84 * math.sin(a)), (r * .84 * math.cos(b), r * .84 * math.sin(b)), (r * 1.06 * math.cos(c), r * 1.06 * math.sin(c))]; A, B = ([bm.verts.new((x, y, z)) for y, z in p] for x in (-.022, .022)); bm.faces.new(A[::-1]); bm.faces.new(B); [bm.faces.new((A[k], A[(k + 1) % 3], B[(k + 1) % 3], B[k])) for k in range(3)]
    return _painted(name, [(steel, disc), (edge, tooth), (red, lambda bm: _cone(bm, r * .34, r * .34, .06, (0, 0, 0), (0, HALF, 0), 20)), (dark, lambda bm: [_cone(bm, .055, .055, .05, (0, r * .60 * math.cos(q), r * .60 * math.sin(q)), (0, HALF, 0), 10) for q in np.arange(5) * 2 * math.pi / 5]), (dark, lambda bm: _cone(bm, .08, .08, .12, (0, 0, 0), (0, HALF, 0), 10))], col)


# ------------------------------------------------------------------------------------------- the horses
def fire_horse(name, col):
    """A black horse with a mane, a tail and hooves of fire. Shape: (phase of the gallop, flicker). The gallop is that of the reindeer table."""
    d = _table("reindeer"); v = d["v"].astype(np.float32); names = list(d["names"]); c, mat = d["centre"], d["mat"]; antler = (mat == names.index("Material.001")) & (c[:, 2] > 3.45); start = np.concatenate([[0], np.cumsum(d["size"])[:-1]]); keep = np.flatnonzero(~antler); loops = np.concatenate([d["loops"][start[i]:start[i] + d["size"][i]] for i in keep]); size = d["size"][keep]; mt = np.zeros(len(keep), np.int32)
    low = c[keep][:, 2] < .30; mt[low] = 1; body = keep; used = np.unique(loops); rest = d["rest"]
    # the ears of a horse stand up, its face is longer than a reindeer's
    ears = np.flatnonzero((np.abs(rest[:, 0]) > .385) & (rest[:, 1] > 1.93) & (rest[:, 1] < 2.22) & (rest[:, 2] > 3.84) & (rest[:, 2] < 4.24)); side = np.sign(rest[ears, 0]); roots = np.flatnonzero((np.abs(np.abs(rest[:, 0]) - .37) < .02) & (np.abs(rest[:, 1] - 2.09) < .06) & (np.abs(rest[:, 2] - 3.95) < .08)); face = np.flatnonzero((rest[:, 1] > 2.5) & (rest[:, 2] > 3.2)); far = (rest[face, 1] - 2.5)[None]; v = v.copy()
    for sg in (-1, 1):
        e, b0 = ears[side == sg], roots[rest[roots, 0] * sg > 0]; b = v[:, b0].mean(1, keepdims=True); d_ = v[:, e] - b; out_ = np.abs(d_[..., 0]); v[:, e] = b + np.stack([sg * (.22 * out_ - .10), d_[..., 1], 1.25 * out_ + .4 * d_[..., 2]], -1)
    v[:, face, 1] += .75 * far; v[:, face, 2] -= .38 * far
    # roots of the flames: along the top of the neck, the tail, the hooves
    def near(p):
        return used[np.argmin(((rest[used] - np.asarray(p)) ** 2).sum(1))]
    R = [(near((0, y, z)), L, (0, -.75, .8)) for y, z, L in ((2.5, 4.15, .9), (2.25, 4.0, 1.1), (2.05, 3.8, 1.2), (1.85, 3.6, 1.25), (1.65, 3.4, 1.2), (1.4, 3.25, 1.05), (1.15, 3.2, .9))] + [(near((0, -1.75, 3.0)), L, w) for L, w in ((2.0, (0, -1, .25)), (1.7, (.15, -1, 0)), (1.7, (-.15, -1, .05)), (1.4, (0, -1, -.3)))]
    for sx in (-1, 1):
        for y in (-1.5, 1.2):
            q = [i for i in used if rest[i][2] < .35 and np.sign(rest[i][0]) == sx and abs(rest[i][1] - y) < 1.3]; R.append((q[len(q) // 2] if q else near((sx * .4, y, .1)), .9, (0, -.9, .5)))
    eyes = [near((s * .30, 2.75, 3.75)) for s in (-1, 1)]; nv = v.shape[1]; seg = 5; unit = np.array([(math.cos(2 * math.pi * k / seg), math.sin(2 * math.pi * k / seg)) for k in range(seg)]); L2, S2, M2 = [], [], []; n = nv
    for i in range(len(R)):
        for s in range(2):                                                    # the outer flame, the core
            r0, r1, tip = n, n + seg, n + 2 * seg
            for k in range(seg):
                L2 += [r0 + k, r0 + (k + 1) % seg, r1 + (k + 1) % seg, r1 + k]; S2.append(4); L2 += [r1 + k, r1 + (k + 1) % seg, tip]; S2.append(3); M2 += [2 + s] * 2
            n += 2 * seg + 1
    ico = bmesh.new(); bmesh.ops.create_icosphere(ico, subdivisions=1, radius=.13); iv = np.array([p.co[:] for p in ico.verts], np.float32); jf = [[q.index for q in f.verts] for f in ico.faces]; ico.free()
    for _ in eyes:
        for f in jf:
            L2 += [n + q for q in f]; S2.append(3); M2.append(4)
        n += len(iv)
    mats = [_flat("HorseBlack", "#0E0B18"), _mat("HorseHoof", "#FF7A1E", .4, 0, 2.5), _mat("HorseFire", "#FF5A14", .5, 0, 3.0), _mat("HorseCore", "#FFD24A", .5, 0, 5.0), _mat("HorseEye", "#FF2A12", .3, 0, 6.0)]; rng = np.random.default_rng(2); ph = rng.uniform(0, 6.28, len(R))

    def pose(par):
        a = (par[0] % 1.0) * len(v); i = int(a) % len(v); f = a - int(a); b = v[i] * (1 - f) + v[(i + 1) % len(v)] * f; t = float(par[1]); out = [b]
        for j, (r, L, w) in enumerate(R):
            p = b[r]; d_ = np.asarray(w, float); wob = .28 * math.sin(17 * t + ph[j]); d_ = d_ / np.linalg.norm(d_); s = np.array([1.0, 0, 0]); q = np.cross(d_, s); l_ = L * (1 + .30 * math.sin(23 * t + 2 * ph[j]))
            for sc in (1.0, .58):
                R0 = .20 * sc; mid = p + d_ * l_ * .45 * sc + s * wob * .25; tip = p + d_ * l_ * sc + s * wob; out += [p + (unit[:, :1] * s + unit[:, 1:] * q) * R0, mid + (unit[:, :1] * s + unit[:, 1:] * q) * R0 * 1.15, tip[None]]
        for e in eyes:
            out.append(iv + b[e] + [0, .02, 0])
        return np.concatenate(out).astype(np.float32) * .44
    SHAPES[name] = pose; o = _from_table(name, col, pose((0, 0)), np.concatenate([loops, np.array(L2, np.int32)]), np.concatenate([size, np.array(S2, np.int32)]), np.concatenate([mt, np.array(M2, np.int32)]), mats, False); return o


def _flat(name, col):
    """A paint without shine."""
    m = _mat(name, col, 1.0, 0, 0); m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0; return m


# ------------------------------------------------------------------------------------- the flying kart
def hover(name, col):
    """Four jet pods where the wheels were, on short arms; the flames are props of their own (plume)."""
    k = Tint(("#1A1A22", "#2F6BFF", "#FFC83A", "#2FE0F0", "#FFC83A", "#2C2940", "#2FE0F0"))
    for sx in (-1, 1):
        for y in (.52, -.52):
            x = sx * .72; k.cyl("steel", .20, .25, .34, (x, y, .24), seg=18); k.cyl("yellow", .265, .265, .07, (x, y, .40), seg=18); k.cyl("dark", .19, .19, .02, (x, y, .435), seg=16); k.cyl("hot", .15, .15, .02, (x, y, .065), seg=14); k.box("gun", (.36, .14, .09), (sx * .46, y, .26))
    for s in (-1, 1):
        k.plate("white", (.62, .34), (.30, .20), .05, (s * 1.02, -.25, .33), (0, s * .18, s * -.25)); k.box("hot", (.05, .30, .04), (s * 1.30, -.30, .30))
    return k.done(name, col)


def minigun(name, col, what):
    """"body" or "drum" (the barrels, which turn round Y); origin on the axis, the mouths at y = 1.12."""
    k = Tint(("#1A1A22", "#FFC83A", "#FFC83A", "#2FE0F0", "#FFC83A", "#2C2940", "#FF6A1E")); R = (-HALF, 0, 0)
    if what == "drum":
        for i in range(6):
            a = 2 * math.pi * i / 6; k.cyl("steel", .036, .036, .92, (.115 * math.cos(a), .66, .115 * math.sin(a)), R, 8); k.cyl("dark", .024, .024, .02, (.115 * math.cos(a), 1.125, .115 * math.sin(a)), R, 8)
        for y in (.34, .74, 1.02):
            k.cyl("yellow" if y > .9 else "gun", .165, .165, .06, (0, y, 0), R, 18)
        return k.done(name, col)
    k.cyl("gun", .19, .19, .42, (0, .02, 0), R, 18); k.cyl("yellow", .20, .20, .06, (0, .20, 0), R, 18); k.box("red", (.24, .36, .16), (0, -.05, .20)); k.box("white", (.12, .16, .34), (0, .0, .26)); k.hose([(.18, -.05, 0), (.36, -.2, .1), (.34, -.5, .3)], .05, "yellow"); return k.done(name, col)


# --------------------------------------------------------------------------------- the ramp and the clouds
def deck(name, col, L=9.0, W=11.0, arrows=True):
    """A piece of road that can stand in the air: L long (Y), its top at z = 0, kerbs, a truss under it, neon on its sides."""
    top, rail, white, red, steel, neon, gold = _mat("DkTop", "#5E5C7E", .85, 0, .03), _mat("DkRail", "#2A2A5A", .6, 0, .05), _mat("DrWhite", "#F4F4FF", .5, 0, .24), _mat("DrRed", "#E8333A", .5, 0, .22), _mat("DkSteel", "#8E9AD0", .4, .3, .06), _mat("DkNeon", "#FF9A2E", .3, 0, 2.4), _mat("DkGold", "#FFC83A", .4, 0, 1.2); n = max(int(L / 1.5), 2)
    parts = [(top, lambda bm: _cube(bm, (W, L + .02, .22), (0, 0, -.11))), (rail, lambda bm: [_cube(bm, (.5, L, .5), (s * (W / 2 + .1), 0, -.25)) for s in (-1, 1)]), (neon, lambda bm: [_cube(bm, (.06, L - .3, .12), (s * (W / 2 + .38), 0, -.2)) for s in (-1, 1)])]
    for c, odd in ((white, 0), (red, 1)):
        parts.append((c, lambda bm, odd=odd: [_cube(bm, (.62, L / n, .05), (s * (W / 2 - .33), -L / 2 + L / n * (i + .5), .02)) for s in (-1, 1) for i in range(n) if i % 2 == odd]))
    parts.append((steel, lambda bm: [(_cube(bm, (.12, L, .12), (x, 0, -1.3)), *[_cube(bm, (.09, 1.55, .09), (x, -L / 2 + L / n * (i + .5), -.75), (.85 * (-1) ** i, 0, 0)) for i in range(n)]) for x in (-W / 2 + .8, 0, W / 2 - .8)]))
    if arrows:
        parts.append((gold, lambda bm: [_cube(bm, (.30, 1.6, .02), (s * .50, y, .012), (0, 0, s * .75)) for y in (-L / 4, L / 4) for s in (-1, 1)]))
    return _painted(name, parts, col)


BANDS = ("#6E6C86", "#7A7892", "#8C8AA4", "#A3A2BA", "#BDBCD2", "#D6D6E8", "#EBEBF6", "#FFFFFF")


def _puffs(bm, pts, seg=9):
    for x, y, z, r in pts:
        _blob(bm, (x, y, z), (r * 1.15, r * 1.15, r * .72), segs=seg, rings=6)


def cloud_road(name, col, L=6.0, seed=0, half=5.4):
    """A length of the road in the sky: grey in the middle, lighter towards the edges, where it turns into cloud."""
    rng = np.random.default_rng(seed); n = len(BANDS); parts = []; mats = [_mat("Sky" + h[1:], h, .95, 0, .10 + .05 * i) for i, h in enumerate(BANDS)]; w = half / n

    def band(i):
        def fn(bm):
            for s in (-1, 1):
                for q in range(6):                                            # ragged borders between the greys
                    a, b = s * (i * w + (rng.uniform(-.16, .16) if i else 0)), s * ((i + 1) * w + .20); y = -L / 2 + L / 6 * q; _cube(bm, (abs(b - a), L / 6 + .03, .30), ((a + b) / 2, y + L / 12, -.15 - .004 * i))
        return fn
    for i in range(n):
        parts.append((mats[i], band(i)))
    white, pale = _mat("CloudWhite", "#FFFFFF", 1.0, 0, .16), _mat("CloudPale", "#E4E2F6", 1.0, 0, .12); edge = lambda k, lo, hi, z: [(s * rng.uniform(lo, hi), rng.uniform(-L / 2, L / 2), z + rng.uniform(-.25, .2), rng.uniform(.55, 1.35)) for s in (-1, 1) for _ in range(k)]                # noqa: E731
    parts += [(white, lambda bm: _puffs(bm, edge(7, half - .1, half + 1.6, -.35))), (pale, lambda bm: _puffs(bm, edge(6, 1.0, half + .6, -1.0)))]; o = _painted(name, parts, col); o.data.set_sharp_from_angle(angle=math.radians(38)); return o


def cloud_sea(name, col, s0, s1, up, seed=5):
    """The top of the clouds round the road between s0 and s1 (world coordinates), `up` m over the track: heaps of round heads."""
    from pkc_anim.shots import track_frame
    rng = np.random.default_rng(seed); P, H, _ = track_frame(.5 * (s0 + s1)); c, h = P[0], H[0]; X, Y = np.meshgrid(np.concatenate([np.arange(-620, -90, 26), np.arange(-90, 90.1, 1.5), np.arange(116, 621, 26)]), np.concatenate([np.arange(-900, -170, 30), np.arange(-170, 170.1, 1.7), np.arange(200, 901, 30)]), indexing="ij"); Z = np.full(X.shape, -9.0)
    for _ in range(2600):
        x, y = rng.uniform(-88, 88), rng.uniform(-170, 170); r = rng.uniform(3.0, 10.0); top = -1.2 + .42 * r * min((abs(x) - 5.0) / 14.0, 1.0) if abs(x) > 5 else -2.6; d = ((X - x) ** 2 + (Y - y) ** 2) / r ** 2; k = d < 1; Z[k] = np.maximum(Z[k], top - .75 * r * (1 - np.sqrt(1 - d[k])))
    for _ in range(420):
        x, y = rng.uniform(-620, 620), rng.uniform(-900, 900); r = rng.uniform(30, 80); d = ((X - x) ** 2 + (Y - y) ** 2) / r ** 2; k = (d < 1) & ((np.abs(X) > 92) | (np.abs(Y) > 172)); Z[k] = np.maximum(Z[k], -2 + .20 * r * np.sqrt(1 - d[k]) - 5)
    mid = np.abs(Y) < 172; Z -= 9.0 * np.clip((10.5 - np.abs(X)) / 3.0, 0, 1) * mid                         # a gorge under the road: where the road melts, the ground is down there
    right = np.array([h[1], -h[0], 0.0]); V = c + X[..., None] * right + Y[..., None] * h; V[..., 2] = c[2] + up + Z; a, b = X.shape; q = np.arange(a * b).reshape(a, b); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4).astype(np.int32); F = F[~((np.abs(X) < 7.6) & mid).ravel()[F].all(1)]
    o = _from_table(name, col, V.reshape(-1, 3), F.ravel(), np.full(len(F), 4, np.int32), np.zeros(len(F), np.int32), [_mat("CloudSea", "#F4F2FF", 1.0, 0, .10)], True); return o


def cloud(name, col, r=3.0, seed=0, n=14):
    """A loose cloud."""
    rng = np.random.default_rng(seed); w, p = _mat("CloudWhite", "#FFFFFF", 1.0, 0, .16), _mat("CloudPale", "#E4E2F6", 1.0, 0, .12); pts = [(r * rng.normal(0, .55), r * rng.normal(0, .55), r * rng.uniform(-.15, .30), r * rng.uniform(.30, .60)) for _ in range(n)]; return _painted(name, [(w, lambda bm: _puffs(bm, pts[:n * 2 // 3], 12)), (p, lambda bm: _puffs(bm, [(x, y, z - .3 * r, q) for x, y, z, q in pts[n * 2 // 3:]], 12))], col)


BUILDERS = {"pilot": pilot, "head": head, "garage": garage, "trestle": stand_, "cloth": cloth, "saw_base": saw_base, "saw_arm": saw_arm, "saw_blade": saw_blade, "fire_horse": fire_horse, "hover": hover, "minigun": minigun, "deck": deck, "cloud_road": cloud_road, "cloud_sea": cloud_sea, "cloud": cloud}
