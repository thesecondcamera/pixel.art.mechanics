"""Props of the reel "Race 4: entries open": the rocket and the two turbojets the maker of the game bolts on, their flames, the
burnt road, and the gold star of who has won a race (the same star as starMesh() in the website's src/kart.js).

Same contract as pkc_render.xmas_props: +Y is the front, +X the right; a flame hangs from its nozzle towards -Y.
"""
from __future__ import annotations
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from pkc_render.passes import CLASS_INDEX
from pkc_render.props import _cone, _cube
from pkc_render.robot_props import _painted
from pkc_render.xmas_props import _mat

HALF = math.pi / 2
STAR_AT, STAR_TILT = Vector((0, .632, .418)), .59          # on the slope of the nose; the face looks up and forward


def _lathe(bm, rows, seg=18, caps=True):
    """(y, radius) rows turned round the Y axis."""
    R = [[bm.verts.new((r * math.cos(2 * math.pi * k / seg), y, r * math.sin(2 * math.pi * k / seg))) for k in range(seg)] for y, r in rows]
    for a, b in zip(R, R[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if caps:
        bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])


def _fin(bm, pts, t, M):
    a = [bm.verts.new(M @ Vector((-t / 2, y, z))) for y, z in pts]; b = [bm.verts.new(M @ Vector((t / 2, y, z))) for y, z in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for k in range(len(pts)):
        j = (k + 1) % len(pts); bm.faces.new((a[k], a[j], b[j], b[k]))


def rocket(name, col):
    """A comic-book rocket, 2 m long, with the two straps that hold it."""
    white, red, steel, dark, blue = _mat("RkWhite", "#F6F4EC", .35, .05, .12), _mat("RkRed", "#E8333A", .35, .05, .2), _mat("RkSteel", "#A9B0C8", .3, .6, .05), _mat("RkDark", "#1C1B2E", .7), _mat("RkBlue", "#2F6BFF", .25, 0, .4)

    def fins(bm):
        for k in range(4):
            _fin(bm, [(-.42, .20), (-.80, .20), (-1.02, .52), (-.80, .50)], .045, Matrix.Rotation(k * HALF + math.pi / 4, 4, "Y"))
    return _painted(name, [(white, lambda bm: _lathe(bm, [(-.72, .19), (-.40, .245), (.10, .25), (.46, .225)])), (red, lambda bm: _lathe(bm, [(.46, .228), (.70, .165), (.92, .07), (1.0, .012)])), (red, fins),
                           (red, lambda bm: _lathe(bm, [(-.30, .256), (-.18, .258)])), (steel, lambda bm: _lathe(bm, [(-.98, .235), (-.86, .19), (-.72, .15)])), (dark, lambda bm: _lathe(bm, [(-.985, .205), (-.97, .20)])),
                           (steel, lambda bm: [_lathe(bm, [(y - .035, .272), (y + .035, .272)]) for y in (-.05, .32)]), (blue, lambda bm: [_cone(bm, .085, .085, .03, (s * .235, .16, .05), (0, HALF, 0), 14) for s in (-1, 1)])], col)


def turbojet(name, col, side):
    """A jet engine on an arm; `side` +1 hangs on the right of the kart. The fan is an object of its own."""
    white, steel, dark, gold = _mat("TjShell", "#DDE2F2", .28, .35, .10), _mat("TjSteel", "#8F97B4", .3, .6, .04), _mat("TjDark", "#191827", .7), _mat("TjGold", "#FFC83A", .3, .2, .35)

    def ring(bm):                                                         # the lip of the intake, open in the middle
        _lathe(bm, [(.34, .262), (.44, .285), (.52, .275), (.535, .245), (.50, .215), (.30, .205)], 20, False)
    return _painted(name, [(white, lambda bm: _lathe(bm, [(-.30, .215), (-.05, .262), (.34, .262)], 20, False)), (gold, ring), (dark, lambda bm: _lathe(bm, [(.28, .206), (.30, .206)], 20)), (steel, lambda bm: _lathe(bm, [(-.66, .150), (-.46, .185), (-.30, .215)], 20, False)),
                           (dark, lambda bm: _lathe(bm, [(-.60, .150), (-.58, .150)], 20)), (gold, lambda bm: _lathe(bm, [(-.10, .262), (-.02, .270)], 20, False)), (steel, lambda bm: [_cube(bm, (.42, .10, .07), (-side * .36, y, -.02)) for y in (-.12, .16)])], col)


def fan(name, col):
    steel, red = _mat("TjBlade", "#C9D0E6", .3, .5, .1), _mat("TjSpin", "#E8333A", .4, 0, .3)
    return _painted(name, [(steel, lambda bm: [_cube(bm, (.055, .02, .19), Matrix.Rotation(k * math.pi / 4, 3, "Y") @ Vector((0, 0, .10)), (0, k * math.pi / 4, 0)) for k in range(8)]), (red, lambda bm: _lathe(bm, [(-.01, .06), (.05, .045), (.09, .008)], 12))], col)


def plume(name, col, L=1.5, R=.20):
    """A flame in three skins, from its nozzle at the origin along -Y; its length is animated with object_scale."""
    out, mid, core = _mat("PlOut", "#FF6A1E", .5, 0, 3.0), _mat("PlMid", "#FFB22E", .5, 0, 4.0), _mat("PlCore", "#FFF6C8", .5, 0, 7.0)
    skin = lambda a, l, r, dy: (lambda bm: _lathe(bm, [(-l, .01), (-.72 * l, .42 * r), (-.38 * l, .92 * r), (-.14 * l, r), (dy, .72 * r)], 9))                  # noqa: E731
    o = _painted(name, [(out, skin(0, L, R, 0)), (mid, skin(0, .62 * L, .82 * R, .01)), (core, skin(0, .36 * L, .62 * R, .02))], col); o.pass_index = CLASS_INDEX["prize"]; return o              # the palette of the prizes has the fire in it


def scorch(name, col, L=60.0):
    """Two burnt tracks with embers in them, from y = 0 forwards to L (scaled along Y while the kart leaves)."""
    black, ember = _mat("ScBlack", "#17131C", .95), _mat("ScEmber", "#FF7A1E", .5, 0, 3.2); rng = np.random.default_rng(4)

    def tracks(bm):
        for sx in (-.51, .51):
            for k in range(int(L / 1.5)):
                _cube(bm, (rng.uniform(.26, .38), 1.52, .012), (sx + rng.uniform(-.02, .02), .75 + 1.5 * k, .012))

    def embers(bm):
        for sx in (-.51, .51):
            for k in range(int(L * 3)):
                _cube(bm, (rng.uniform(.03, .08), rng.uniform(.10, .34), .012), (sx + rng.uniform(-.15, .15), rng.uniform(0, L), .020), (0, 0, rng.uniform(-.3, .3)))
    return _painted(name, [(black, tracks), (ember, embers)], col)


def star_mesh(no):
    """Gold star with a number, flat in XY, +Z out of its face."""
    from pkc_trailer.overlays import text_img
    gold, ink = _mat("StarGold", "#FFC21E", .25, .25, .55), _mat("StarInk", "#241204", .8)
    pts = [(math.sin(i * math.pi / 5) * r, math.cos(i * math.pi / 5) * r) for i in range(10) for r in (.098 if i % 2 else .175,)]

    def body(bm):
        a, b, c = ([bm.verts.new((x * k, y * k, z)) for x, y in pts] for k, z in ((1.0, 0), (1.0, .022), (.90, .034))); bm.faces.new(a[::-1]); bm.faces.new(c)
        for p, q in ((a, b), (b, c)):
            for i in range(10):
                bm.faces.new((p[i - 1], p[i], q[i], q[i - 1]))
    m = np.asarray(text_img(str(no), (255, 255, 255), fnt="ps2p", outline=None))[..., 3] > 0; ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0)); m = m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; h, w = m.shape; k = min(.125 / h, .15 / w)

    def digit(bm):
        for y, x in zip(*np.nonzero(m)):
            _cube(bm, (k * 1.03, k * 1.03, .010), ((x - w / 2 + .5) * k, (h / 2 - y - .5) * k - .004, .037))
    tmp = bpy.data.collections.new("tmp_star"); o = _painted(f"StarMesh{no}", [(gold, body), (ink, digit)], tmp); me = o.data; me.polygons.foreach_set("use_smooth", [False] * len(me.polygons)); bpy.data.objects.remove(o); bpy.data.collections.remove(tmp)
    return me


def star(name, col, no):
    """The star on its own, free to fly to a kart."""
    o = bpy.data.objects.new(name, star_mesh(no)); o.pass_index = CLASS_INDEX["prize"]; col.objects.link(o); return o


def wear_star(root, no):
    """Fixes the star on the nose of a kart, as in the garage."""
    o = bpy.data.objects.new(f"{root.name}.star", star_mesh(no)); o.parent = bpy.data.objects[f"{root.name}.chassis"]; o.matrix_parent_inverse = Matrix.Identity(4)
    o.location = STAR_AT; o.rotation_euler = (STAR_TILT, 0, math.pi); root.users_collection[0].objects.link(o); return o


BUILDERS = {"rocket": rocket, "turbojet": turbojet, "fan": fan, "plume": plume, "scorch": scorch, "star": star}
