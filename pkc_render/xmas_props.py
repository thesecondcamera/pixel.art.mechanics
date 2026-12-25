"""Props of the reel "Race 2, part 1": Santa and his sleigh, the reindeer, the T-Rex, the tank made of two karts, the
portable toilet and its customer, and the Christmas decorations of the circuit.

Same contract as pkc_render.props (BUILDERS, posed from plan.props["objects"]). New here: meshes that change shape.
A builder may register a function in SHAPES; `reshape(object, parameters)` is called by the Stage for every frame with
the row of plan.props["shape"][name]. The animals come from data/creatures (tools/bake_creatures.py).
"""
from __future__ import annotations
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from pkc_anim.creatures import trex_verts
from pkc_render.kart_template import _blob, _limb
from pkc_render.passes import CLASS_INDEX
from pkc_render.props import _cone, _cube, _glow, _painted, _ring
from pkc_render.storyboard import principled

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHAPES = {}                          # object name -> function(parameters) -> (vertices, 3)


def reshape(o, par):
    o.data.vertices.foreach_set("co", np.asarray(SHAPES[o.name](par), np.float32).ravel()); o.data.update()


def _mat(name, hexstr, rough=0.55, metal=0.0, glow=0.0):
    """A paint that still reads at night: `glow` is a little of its own colour given back."""
    m = principled("PKC_X" + name, hexstr, metal, rough); i = m.node_tree.nodes["Principled BSDF"].inputs
    i["Emission Color"].default_value = i["Base Color"].default_value; i["Emission Strength"].default_value = glow
    m.cycles.emission_sampling = "NONE"                 # colour, not a lamp: no noise from it
    return m


def tube(bm, pts, r, seg=7):
    """A closed tube through any points; r one radius or one per point."""
    pts = [Vector(p) for p in pts]; r = np.broadcast_to(np.asarray(r, float), (len(pts),)); rings, a = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if a is None:
            a = d.orthogonal().normalized()
        a = (a - d * a.dot(d)).normalized(); b = d.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r[i]) for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


# ------------------------------------------------------------------------------------------ animals
def _table(kind):
    return np.load(os.path.join(ROOT, "data/creatures", kind + ".npz"))


def _from_table(name, col, v, loops, size, mat, mats, smooth):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops); start = np.concatenate([[0], np.cumsum(size)[:-1]])
    me.polygons.add(len(size)); me.polygons.foreach_set("loop_start", start.astype(np.int32)); me.polygons.foreach_set("loop_total", size)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", mat); me.polygons.foreach_set("use_smooth", np.full(len(size), smooth)); me.update(calc_edges=True); me.validate()
    o = bpy.data.objects.new(name, me); o.pass_index = CLASS_INDEX["signs"]; col.objects.link(o)
    return o


def trex(name, col):
    d = _table("trex"); tab = d["v"].astype(np.float32)
    c = {"Green": _mat("RexSkin", "#3E9A44", 0.7, glow=0.05), "Black": _mat("RexClaw", "#1B1A2A", 0.4), "LightGreen": _mat("RexBelly", "#D0CE70", 0.7, glow=0.16), "Red": _mat("RexMouth", "#CE2C38", 0.5, glow=0.25), "LightYellow": _mat("RexTeeth", "#FFF4DC", 0.4, glow=0.35)}
    SHAPES[name] = lambda par: trex_verts(tab, par)
    return _from_table(name, col, tab[0, 1, 0], d["loops"], d["size"], d["mat"], [c[n] for n in d["names"]], False)


def rex_hat(name, col):
    """A Santa hat for something very large; origin where it sits on the head."""
    red, fur = _mat("HatRed", "#CE2C38", glow=0.12), _mat("Fur", "#F4F4FF", 0.9, glow=0.10)
    return _painted(name, [(red, lambda bm: tube(bm, [(0, 0, 0), (0, -.1, .45), (0, -.45, .95), (0, -1.05, 1.15), (0, -1.45, .95)], [.62, .52, .36, .2, .1], 14)),
                           (fur, lambda bm: (_ring(bm, .62, .16, Matrix.Rotation(math.pi / 2, 4, "X"), 20, 8), _blob(bm, (0, -1.5, .85), (.24,) * 3)))], col)


def reindeer(name, col, lead=False):
    d = _table("reindeer"); v = d["v"].astype(np.float32); c, mat, body = d["centre"], d["mat"].copy(), d["body"]; names = list(d["names"]); k, h = names.index("Nose"), names.index("Harness")
    up = body & (c[:, 2] > 1.75) & (c[:, 1] < 1.2)
    mat[up & ((np.abs(c[:, 1] - .80) < .16) | (np.abs(c[:, 1] + .15) < .13))] = h
    mats = {"Material": _mat("Deer", "#BE7A3C", 0.8, glow=0.06), "Material.001": _mat("Antler", "#FFE2A8", 0.6, glow=0.12), "Material.003": _mat("DeerPale", "#FFF0DC", 0.8, glow=0.08), "Material.010": _mat("DeerDark", "#80341C", 0.8, glow=0.05),
            "Material.011": _mat("Hoof", "#1B1A2A", 0.4), "Harness": _mat("Harness", "#CE2C38", 0.5, glow=0.18), "Nose": _mat("RedNose", "#F2503E", 0.3, glow=2.6)}
    loops, size, rest = d["loops"], d["size"], d["rest"]
    if lead:                                                    # a glowing ball on the tip of the nose, carried by its vertex
        ball = bmesh.new(); bmesh.ops.create_icosphere(ball, subdivisions=1, radius=.17); bv = np.array([p.co[:] for p in ball.verts], np.float32); bf = np.array([[q.index for q in f.verts] for f in ball.faces], np.int32); ball.free()
        n = v.shape[1]; at = v[:, int(d["nose"])][:, None] + bv[None] + np.array([0, .06, 0], np.float32)
        v = np.concatenate([v, at], 1); loops = np.concatenate([loops, bf.ravel() + n]); size = np.concatenate([size, np.full(len(bf), 3, np.int32)]); mat = np.concatenate([mat, np.full(len(bf), k, np.int32)])
    v = v * 0.40

    def pose(par):
        a = (par[0] % 1.0) * len(v); i = int(a) % len(v); f = a - int(a)
        return v[i] * (1 - f) + v[(i + 1) % len(v)] * f
    SHAPES[name] = pose
    return _from_table(name, col, v[0], loops, size, mat, [mats[n] for n in names], False)


# ------------------------------------------------------------------------------------ Santa, sleigh
def _santa_mats():
    return dict(red=_mat("SantaRed", "#D8303A", 0.7, glow=0.12), fur=_mat("Fur", "#F4F4FF", 0.9, glow=0.10), skin=_mat("SantaSkin", "#FFC49A", 0.6, glow=0.10), pink=_mat("SantaPink", "#FF8458", 0.6, glow=0.12),
                ink=_mat("SantaInk", "#14142A", 0.35), gold=_mat("Gold", "#FFD93B", 0.3, 0.3, 0.25), beard=_mat("Beard", "#FFFFFF", 0.9, glow=0.14))


def santa_body(name, col):
    """Seated: origin on the seat, chest towards +Y. Neck at (0, 0, .92), shoulders at (+-.29, 0, .78)."""
    m = _santa_mats()

    def coat(bm):
        _blob(bm, (0, .03, .33), (.38, .36, .36), segs=20, rings=12); _blob(bm, (0, -.02, .66), (.32, .27, .28), segs=18, rings=10)
        for s in (-1, 1):
            _limb(bm, Vector((.16 * s, .10, .12)), Vector((.21 * s, .52, .17)), .125); _limb(bm, Vector((.21 * s, .52, .17)), Vector((.21 * s, .60, -.10)), .105)

    def fur(bm):
        for z, y in ((.80, .245), (.68, .275), (.56, .33), (.22, .375), (.12, .33)):
            _blob(bm, (0, y, z), (.06, .05, .08))
        _ring(bm, .19, .075, Matrix.Translation((0, 0, .90)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 18, 8)
        for s in (-1, 1):
            _blob(bm, (.21 * s, .60, -.12), (.135, .135, .055))

    def black(bm):
        for s in (-1, 1):
            _limb(bm, Vector((.21 * s, .60, -.14)), Vector((.21 * s, .61, -.34)), .095); _blob(bm, (.21 * s, .69, -.36), (.095, .17, .075))
        _ring(bm, .345, .055, Matrix.Translation((0, .03, .42)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 28, 6)

    def buckle(bm):
        _cube(bm, (.17, .05, .14), (0, .425, .42))
    return _painted(name, [(m["red"], coat), (m["fur"], fur), (m["ink"], black), (m["gold"], buckle)], col)


def santa_head(name, col):
    """Origin at the neck; the face looks along +Y."""
    m = _santa_mats()

    def beard(bm):
        for c, r in (((0, .10, .04), (.185, .12, .14)), ((0, .13, -.09), (.14, .095, .14)), ((0, .13, -.21), (.075, .06, .10)), ((.13, .05, .10), (.07, .10, .15)), ((-.13, .05, .10), (.07, .10, .15)), ((.075, .205, .105), (.095, .045, .040)), ((-.075, .205, .105), (.095, .045, .040))):
            _blob(bm, c, r, segs=12, rings=8)
        for s in (-1, 1):
            _blob(bm, (.075 * s, .175, .265), (.055, .025, .022))
        _blob(bm, (0, -.09, .13), (.17, .12, .14))

    def hat(bm):
        tube(bm, [(0, -.01, .28), (0, -.03, .42), (.02, -.10, .54), (.06, -.22, .60), (.09, -.33, .54)], [.195, .165, .115, .07, .04], 14)

    def trim(bm):
        _ring(bm, .185, .058, Matrix.Translation((0, -.005, .30)) @ Matrix.Rotation(math.pi / 2 + .08, 4, "X"), 20, 8); _blob(bm, (.10, -.37, .50), (.075,) * 3)

    def eyes(bm):
        for s in (-1, 1):
            _blob(bm, (.068 * s, .182, .205), (.027, .018, .034), segs=8, rings=6)

    def pink(bm):
        _blob(bm, (0, .225, .155), (.045, .045, .04), segs=10, rings=6)
        for s in (-1, 1):
            _blob(bm, (.115 * s, .165, .145), (.04, .02, .03), segs=8, rings=6)
    return _painted(name, [(m["skin"], lambda bm: _blob(bm, (0, .02, .18), (.18, .18, .20), segs=18, rings=12)), (m["beard"], beard), (m["red"], hat), (m["fur"], trim), (m["ink"], eyes), (m["pink"], pink)], col)


ARM = (.33, .32)                     # upper arm, forearm to the middle of the hand


def santa_arm(name, col, part):
    """One bone along +Z from its joint: "upper" or "fore" (with cuff and mitten)."""
    m = _santa_mats(); z = Vector((0, 0, 1))
    if part == "upper":
        return _painted(name, [(m["red"], lambda bm: (_blob(bm, (0, 0, 0), (.125,) * 3), _limb(bm, z * 0, z * ARM[0], .105)))], col)
    return _painted(name, [(m["red"], lambda bm: _limb(bm, z * 0, z * .22, .095)), (m["fur"], lambda bm: _blob(bm, (0, 0, .22), (.12, .12, .05))),
                           (m["ink"], lambda bm: (_blob(bm, (0, 0, .33), (.085, .075, .10)), _blob(bm, (.07, 0, .30), (.035, .035, .06))))], col)


def _hull(y):
    """Floor and rim of the sleigh along its length (y -1.35 .. 1.35)."""
    u = (y + 1.35) / 2.7
    return .06 + .30 * max(u - .72, 0) ** 1.5 * 6 + .10 * max(.15 - u, 0) * 4, np.interp(u, [0, .12, .30, .50, .72, .88, 1], [1.30, 1.28, 1.00, .72, .74, .98, 1.12])


def sleigh(name, col):
    """2.7 m long, facing +Y, floor at z = .06, runners down to z = -.34. Seat at (0, .10, .52), sack at (0, -.80, .30)."""
    m = _santa_mats(); ys = np.linspace(-1.35, 1.35, 19); W = .66

    def shell(bm):
        rows = []
        for y in ys:
            f, t = _hull(y); w = W * (1 - .22 * max((y - .8) / .55, 0) ** 2)
            rows.append([bm.verts.new(p) for p in ((-w - .06, y, t), (-w, y, f + .18), (-w + .14, y, f), (w - .14, y, f), (w, y, f + .18), (w + .06, y, t), (w, y, t), (w - .05, y, f + .20), (w - .17, y, f + .05), (-w + .17, y, f + .05), (-w + .05, y, f + .20), (-w, y, t))])
        for a, b in zip(rows, rows[1:]):
            for k in range(12):
                bm.faces.new((a[k], b[k], b[(k + 1) % 12], a[(k + 1) % 12]))
        for q in (rows[0], rows[-1]):                                                      # end walls
            bm.faces.new([q[k] for k in (0, 1, 2, 3, 4, 5)])

    def gold(bm):
        for s in (-1, 1):
            tube(bm, [(s * (W * (1 - .22 * max((y - .8) / .55, 0) ** 2) + .03), y, _hull(y)[1] + .02) for y in ys], .042)
            tube(bm, [(s * .56, y, -.34) for y in np.linspace(-1.45, 1.15, 9)] + [(s * .56, 1.15 + .42 * math.sin(a), -.34 + .42 * (1 - math.cos(a))) for a in np.linspace(.3, 3.6, 11)], .042)
            for y in (-1.0, -.1, .8):
                tube(bm, [(s * .56, y, -.34), (s * .52, y, .12)], .032)
            _cone(bm, .17, .17, .03, (s * (W + .03), -.35, .50), (0, math.pi / 2, 0), 20)
            for k in range(5):                                                             # a star on the medallion
                a = 2 * math.pi * k / 5; tube(bm, [(s * (W + .05), -.35, .50), (s * (W + .05), -.35 + .27 * math.sin(a), .50 + .27 * math.cos(a))], [.05, .008], 5)
        tube(bm, [(x, 1.35, _hull(1.35)[1] + .02) for x in (-.52, 0, .52)], .042); tube(bm, [(x, -1.35, _hull(-1.35)[1] + .02) for x in (-.70, 0, .70)], .042)

    def seat(bm):
        _cube(bm, (1.20, .50, .30), (0, .02, .36)); _cube(bm, (1.20, .14, .62), (0, -.26, .66))
    return _painted(name, [(_mat("SleighRed", "#CE2C38", 0.3, 0.1, 0.10), shell), (m["gold"], gold), (_mat("Seat", "#2E763C", 0.8, glow=0.08), seat)], col)


def reins(name, col, noses):
    """Two straps from the driver's hands along the team; `noses`: y of every pair, in the frame of the sleigh."""
    def straps(bm):
        for s in (-1, 1):
            tube(bm, [(s * .22, .75, 1.15), (s * .40, 1.6, 1.00)] + [(s * (.17 if y == noses[-1] else .92), y, .98) for y in noses], .018, 5)
            for y in noses[:-1]:
                tube(bm, [(s * .92, y, .98), (s * .20, y + .1, 1.05)], .018, 5)
        tube(bm, [(0, 1.5, .35)] + [(0, y, .85) for y in noses], .030, 6)
    return _painted(name, [(_santa_mats()["gold"], straps)], col)


def sack(name, col):
    """Santa's sack, open: origin at its foot, mouth at z = 1.12."""
    cloth, dark = _mat("Sack", "#BE7A3C", 0.95, glow=0.08), _mat("SackIn", "#33180F", 1.0)

    def bag(bm):
        tube(bm, [(0, 0, 0), (0, 0, .10), (0, 0, .35), (0, 0, .62), (0, 0, .84), (0, 0, .96), (0, 0, 1.10)], [.30, .50, .62, .60, .46, .36, .47], 16)

    def patch(bm):
        _ring(bm, .37, .045, Matrix.Translation((0, 0, .95)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 20, 6)
        for s in (-1, 1):
            _cube(bm, (.03, .26, .26), (s * .61, 0, .46))
    return _painted(name, [(cloth, bag), (_santa_mats()["gold"], patch), (dark, lambda bm: _cone(bm, .43, .43, .01, (0, 0, 1.108)))], col)


# -------------------------------------------------------------------------------------- tank of two karts
def tank_hull(name, col):
    """The lower half: armour round the driver's kart (at y = +.45), road wheels, a tower at the back for the gunner's kart."""
    dark, trim, steel = _mat("TankDark", "#505090", 0.45, 0.1, 0.06), _mat("TankTrim", "#FF8A1F", 0.4, glow=0.18), _mat("TankSteel", "#9090D0", 0.4, 0.3, 0.05)

    def armour(bm):
        _cube(bm, (1.74, 2.9, .20), (0, -.1, .34))
        for s in (-1, 1):
            _cube(bm, (.10, 2.5, .34), (s * .82, -.15, .58)); _cube(bm, (.60, 3.1, .10), (s * 1.17, -.05, .98)); _cube(bm, (.60, .55, .09), (s * 1.17, 1.62, .84), (-.55, 0, 0))
        _cube(bm, (1.74, .95, .75), (0, -1.15, .80)); _cone(bm, .74, .58, .42, (0, -.95, 1.36), seg=20)

    def orange(bm):
        for s in (-1, 1):
            _cube(bm, (.62, 3.12, .035), (s * 1.17, -.05, 1.035)); _cube(bm, (.04, 2.4, .09), (s * .88, -.15, .76))
        _cube(bm, (1.76, .06, .16), (0, 1.36, .42)); _ring(bm, .66, .05, Matrix.Translation((0, -.95, 1.56)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 24, 6)

    def wheels(bm):
        for s in (-1, 1):
            for y in (-1.25, -.65, -.05, .55, 1.15):
                _cone(bm, .27, .27, .44, (s * 1.17, y, .36), (0, math.pi / 2, 0), 14)
    return _painted(name, [(dark, armour), (trim, orange), (steel, wheels)], col)


def tread(name, col, side):
    """One track that really runs: shape parameter = metres travelled."""
    L, R, n = 2.55, .40, 24; per = 2 * L + 2 * math.pi * R
    base = np.array([(x, y, z) for x in (-.27, .27) for y in (-.085, .085) for z in (-.045, .045)], np.float32)
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    def pose(par):
        q = (np.arange(n) / n * per + par[0]) % per; out = []
        for u in q:                                                          # along the bottom (backwards), round the back, along the top, round the front
            if u < L:
                y, z, a = L / 2 - u, -R, math.pi
            elif u < L + math.pi * R:
                b = (u - L) / R; y, z, a = -L / 2 - R * math.sin(b), -R * math.cos(b), math.pi - b
            elif u < 2 * L + math.pi * R:
                y, z, a = -L / 2 + (u - L - math.pi * R), R, 0.0
            else:
                b = (u - 2 * L - math.pi * R) / R; y, z, a = L / 2 + R * math.sin(b), R * math.cos(b), -b
            c, s = math.cos(a), math.sin(a); p = base.copy(); p[:, 1], p[:, 2] = y + c * base[:, 1] - s * base[:, 2], z + s * base[:, 1] + c * base[:, 2]
            out.append(p + (side * 1.17, -.05, .46))
        return np.concatenate(out)
    loops = np.concatenate([np.array(F, np.int32).ravel() + 8 * k for k in range(n)]).astype(np.int32); SHAPES[name] = pose
    return _from_table(name, col, pose([0.0]), loops, np.full(6 * n, 4, np.int32), (np.repeat(np.arange(n), 6) % 2).astype(np.int32), [_mat("Track", "#56506C", 0.6, glow=0.03), _mat("TrackB", "#1E1C2E", 0.6)], False)


def cannon(name, col):
    """The gun under the gunner's kart; origin at the middle of the turret ring, muzzle at (0, 2.55, .30)."""
    red, steel, dark = _mat("GunRed", "#CE2C38", 0.35, 0.2, 0.10), _mat("TankSteel", "#9090D0", 0.4, 0.3, 0.05), _mat("GunHole", "#08080E", 0.9)
    rot = (-math.pi / 2, 0, 0)

    def base(bm):
        _cone(bm, .62, .55, .16, (0, 0, .06), seg=22); _cube(bm, (.62, 1.5, .24), (0, .30, .12)); _cone(bm, .27, .27, .34, (0, 2.36, .30), rot, 16)

    def tube_(bm):
        _cone(bm, .24, .19, 1.5, (0, 1.55, .30), rot, 16)
        for y in (1.05, 1.5, 1.95):
            _ring(bm, .22, .035, Matrix.Translation((0, y, .30)), 16, 6)
    return _painted(name, [(red, base), (steel, tube_), (dark, lambda bm: _cone(bm, .18, .18, .02, (0, 2.535, .30), rot, 14))], col)


def bauble(name, col, r=.24):
    """What the cannon fires: a Christmas ball."""
    red, gold = _mat("Bauble", "#F2503E", 0.2, 0.1, 0.9), _santa_mats()["gold"]
    return _painted(name, [(red, lambda bm: _blob(bm, (0, 0, 0), (r,) * 3, segs=16, rings=10)), (gold, lambda bm: (_ring(bm, r * 1.0, r * .13, Matrix.Rotation(math.pi / 2, 4, "X"), 20, 6), _cone(bm, r * .3, r * .3, r * .4, (0, 0, r * 1.1))))], col)


# ------------------------------------------------------------------------------------ the emergency
def _letters(bm, word, x0, y, z0, u):
    """Block letters W and C on a wall that faces -Y; u = size of one block."""
    art = {"W": ("#...#", "#...#", "#.#.#", "##.##", "#...#"), "C": ("#####", "#....", "#....", "#....", "#####")}
    for k, ch in enumerate(word):
        for r, row in enumerate(art[ch]):
            for c, on in enumerate(row):
                if on == "#":
                    _cube(bm, (u, .03, u), (x0 + (k * 6 + c) * u, y, z0 - r * u))


def toilet(name, col):
    """A portable toilet, 1.15 x 1.15 x 2.35 m; the open side faces -Y."""
    blue, white, dark = _mat("LooBlue", "#2F6BFF", 0.6, glow=0.12), _mat("LooWhite", "#F4F4FF", 0.6, glow=0.15), _mat("LooDark", "#0B1030", 0.9)

    def walls(bm):
        for s in (-1, 1):
            _cube(bm, (.07, 1.15, 2.1), (s * .54, 0, 1.05))
        _cube(bm, (1.15, .07, 2.1), (0, .54, 1.05)); _cube(bm, (1.15, 1.15, .08), (0, 0, .04)); _cube(bm, (1.15, .07, .22), (0, -.54, 2.0))

    def top(bm):
        _cube(bm, (1.27, 1.27, .10), (0, 0, 2.15)); _cube(bm, (.9, .9, .10), (0, 0, 2.24)); _cone(bm, .05, .05, .7, (.42, .35, 2.45)); _cube(bm, (.55, .45, .42), (0, .28, .29))
        _letters(bm, "WC", -.25, -.585, 2.085, .045)
    return _painted(name, [(blue, walls), (white, top), (dark, lambda bm: _cube(bm, (.40, .30, .02), (0, .26, .51)))], col)


def toilet_door(name, col):
    """Origin on the hinge (left, seen from outside); closed at angle 0."""
    blue, white = _mat("LooDoor", "#5E98FF", 0.6, glow=0.12), _mat("LooWhite", "#F4F4FF", 0.6, glow=0.15)

    def moon(bm):
        for a in np.linspace(-1.9, 1.9, 9):
            _cube(bm, (.09, .03, .09), (.50 - .15 * math.cos(a) + .05, -.045, 1.50 + .17 * math.sin(a)))
        _cube(bm, (.05, .10, .16), (.90, -.06, 1.0))
    return _painted(name, [(blue, lambda bm: _cube(bm, (1.0, .06, 1.80), (.50, 0, .98))), (white, moon)], col)


RUN_POSES = 8


def runner(name, col, pose, helmet="#CE2C38"):
    """The driver who ate too much: tiny quick steps, knees together, both hands holding the seat of the trousers."""
    from pkc_render.props import _bend
    v = lambda *p: np.array(p, float); a = 2 * math.pi * pose / RUN_POSES                                 # noqa: E731
    suit, dark, shell, visor = _mat("RunSuit", "#F4F4FF", 0.7, glow=0.08), _mat("RunDark", "#2A2A5A", 0.6), _mat("RunHelmet", helmet, 0.3, glow=0.10), _mat("RunVisor", "#101028", 0.2)
    hip = v(0, 0, .74 + .035 * abs(math.sin(a))); neck = hip + v(0, .20, .44); head = neck + v(0, .05, .20); J = {}
    for s in (-1, 1):
        q = a + (0 if s > 0 else math.pi); th = hip + v(.085 * s, 0, -.03); fo = v(.07 * s, .30 * math.sin(q) - .03, .07 + .17 * max(math.cos(q), 0)); kn = _bend(th, fo, v(-.35 * s, 1, .1), .37, .37)
        sh = neck + v(.17 * s, -.01, -.04); ha = hip + v(.085 * s, -.17, -.02); J[s] = (sh, _bend(sh, ha, v(1.0 * s, -.8, .1), .29, .26), ha, th, kn, fo)

    def body(bm):
        _blob(bm, hip * .35 + neck * .65, (.185, .135, .20), tilt_x=-.40); _blob(bm, hip * .72 + neck * .28, (.17, .165, .17), tilt_x=-.40); _blob(bm, hip + v(0, -.04, 0), (.17, .16, .13))
        for sh, el, ha, th, kn, fo in J.values():
            for p, q, r in ((sh, el, .052), (el, ha, .044), (th, kn, .080), (kn, fo, .058)):
                _limb(bm, Vector(p), Vector(q), r)

    def ends(bm):
        for sh, el, ha, th, kn, fo in J.values():
            _blob(bm, ha, (.055,) * 3); _limb(bm, Vector(fo + v(0, -.04, -.02)), Vector(fo + v(0, .13, -.02)), .055)
        _limb(bm, Vector(neck), Vector(head), .058)
    return _painted(name, [(suit, body), (dark, ends), (shell, lambda bm: _blob(bm, head, (.140, .150, .142), segs=16, rings=10)), (visor, lambda bm: _blob(bm, head + v(0, .075, .01), (.115, .080, .058)))], col)


# ---------------------------------------------------------------------------------------- decorations
BULBS = ("#F2503E", "#FFD93B", "#10F0F0", "#5E98FF", "#FF7EC2", "#A2E052")


def decorations(name, col, s0, s1, seed=0, over=True, trees=True, side=6.3):
    """Fairy lights on poles along both sides of the track from station s0 to s1, over it too if asked, and snowy
    Christmas trees behind them. World coordinates: pose it at the origin."""
    from pkc_anim.shots import track_frame
    rng = np.random.default_rng(seed); P = lambda s, lat, up: track_frame(s, lat, up)[0][0]                      # noqa: E731
    lamps = [[] for _ in BULBS]; wires, poles, firs, snow, stars, trunks = [], [], [], [], [], []

    def string(a, b, sag, step):
        n = max(int(np.linalg.norm(b - a) / step), 2); u = np.linspace(0, 1, n + 1); q = a + (b - a) * u[:, None]; q[:, 2] -= sag * 4 * u * (1 - u); wires.append(q)
        for k, p in enumerate(q[1:-1]):
            lamps[(k + int(rng.integers(6)) * 0 + len(wires)) % 6].append(p - [0, 0, .10])
    S = np.arange(s0, s1 + .1, 12.0)
    for lat in (-side, side):
        tops = [P(s, lat, 3.4) for s in S]
        for s, t in zip(S, tops):
            poles.append((P(s, lat, -.2), t))
        for a, b in zip(tops, tops[1:]):
            string(a, b, .55, .75)
        if trees:
            for s in np.arange(s0 + 5, s1, 11.0):
                p = P(s + rng.uniform(-3, 3), lat * 1.0 + math.copysign(rng.uniform(2.2, 5.0), lat), 0.0); h = rng.uniform(3.4, 6.2); trunks.append((p, h))
                for k in range(3):
                    r, z, d = h * (.30 - .075 * k), h * (.16 + .25 * k), h * .42; firs.append((p + [0, 0, z + d / 2], r, d)); snow.append((p + [0, 0, z + d * .80], r * .42, d * .42))
                    for j in range(9 - 2 * k):
                        a = 2 * math.pi * (j + .3 * k) / (9 - 2 * k); lamps[int(rng.integers(6))].append(p + [r * .93 * math.cos(a), r * .93 * math.sin(a), z + .10])
                stars.append(p + [0, 0, h * 1.10])
    if over:
        for s in S[1::2]:
            string(P(s, -side, 3.4), P(s, side, 3.4) + [0, 0, .001], -1.1, .62)

    def shape(fn):
        bm = bmesh.new(); fn(bm); v = np.array([p.co[:] for p in bm.verts]); bm.verts.index_update(); f = [[q.index for q in x.verts] for x in bm.faces]; bm.free()
        return v, f
    ball, cone = shape(lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.085)), shape(lambda bm: _cone(bm, 1.0, .03, 1.0, (0, 0, 0), seg=11))
    star = shape(lambda bm: [tube(bm, [(0, 0, 0), (.30 * math.cos(a) * w[0], .30 * math.cos(a) * w[1], .30 * math.sin(a))], [.09, .01], 5) for w in ((1, 0), (0, 1)) for a in np.arange(5) * 2 * math.pi / 5 + math.pi / 2])
    V, L, Z, M, base = [], [], [], [], 0                      # thousands of copies: assembled as tables, bmesh takes minutes for this

    def add(tpl, at, k=(1, 1, 1), mat=0):
        nonlocal base
        v, f = tpl; V.append(v * np.asarray(k, float) + at); L.extend(q + base for x in f for q in x); Z.extend(len(x) for x in f); M.extend([mat] * len(f)); base += len(v)

    for k in range(6):
        for p in lamps[k]:
            add(ball, p, mat=k)
    for a, b in poles:
        add(shape(lambda bm: tube(bm, [a, b], .05, 6)), 0, mat=6)
    for q in wires:
        add(shape(lambda bm: tube(bm, q[::3] if len(q) > 9 else q, .014, 3)), 0, mat=6)
    for p, h in trunks:
        add(cone, p + [0, 0, h * .09], (.13, .13, h * .2), 6)
    for p, r, d in firs:
        add(cone, p, (r, r, d), 7)
    for p, r, d in snow:
        add(cone, p + [0, 0, .02], (r, r, d), 8)
    for p in stars:
        add(star, p, mat=9)
    mats = [_mat(f"Bulb{k}", BULBS[k], 0.4, glow=1.5) for k in range(6)] + [_mat("Pole", "#3C3C74", 0.6, glow=0.05), _mat("Fir", "#1F6039", 0.9, glow=0.04), _mat("Snow", "#F4F4FF", 0.9, glow=0.10), _mat("Star", "#FFEC88", 0.4, glow=1.6)]
    return _from_table(name, col, np.concatenate(V), np.array(L, np.int32), np.array(Z, np.int32), np.array(M, np.int32), mats, False)


def xmas_tree(name, col, h=4.9):
    """The tree somebody drives into: bigger, with garlands and a star, origin at its foot."""
    green, snow, gold = _mat("BigFir", "#2E763C", 0.9, glow=0.06), _mat("Snow", "#F4F4FF", 0.9, glow=0.10), _mat("Star", "#FFEC88", 0.4, glow=1.6); tiers = [(h * (.30 - .062 * k), h * (.10 + .19 * k), h * .34) for k in range(4)]

    def balls(j):
        def fn(bm):
            for k, (r, z, d) in enumerate(tiers):
                for q in range(10 - 2 * k):
                    if (q + k) % 4 == j:
                        a = 2 * math.pi * (q + .4 * k) / (10 - 2 * k); _blob(bm, (r * .95 * math.cos(a), r * .95 * math.sin(a), z + .06), (.12,) * 3, segs=10, rings=6)
        return fn
    parts = [(green, lambda bm: [_cone(bm, r, .03, d, (0, 0, z + d / 2), seg=16) for r, z, d in tiers]), (snow, lambda bm: [_cone(bm, r * .45, .02, d * .45, (0, 0, z + d * .80), seg=16) for r, z, d in tiers]),
             (_mat("Pole", "#80341C", 0.9), lambda bm: _cone(bm, .17, .17, h * .2, (0, 0, h * .07))),
             (gold, lambda bm: [tube(bm, [(0, 0, h * 1.06), (.42 * math.cos(a) * w[0], .42 * math.cos(a) * w[1], h * 1.06 + .42 * math.sin(a))], [.13, .01], 5) for w in ((1, 0), (0, 1)) for a in np.arange(5) * 2 * math.pi / 5 + math.pi / 2])]
    return _painted(name, parts + [(_mat(f"Bulb{j}", BULBS[j], 0.4, glow=1.5), balls(j)) for j in range(4)], col)


BUILDERS = {"xmas_tree": xmas_tree, "trex": trex, "rex_hat": rex_hat, "reindeer": reindeer, "santa_body": santa_body, "santa_head": santa_head, "santa_arm": santa_arm, "sleigh": sleigh, "reins": reins, "sack": sack, "tank_hull": tank_hull, "tread": tread,
            "cannon": cannon, "bauble": bauble, "toilet": toilet, "toilet_door": toilet_door, "runner": runner, "decorations": decorations}
