"""Props of the reel "Race 4, part 2": karts cut in half, the button of the gun, tears, the room where two brothers played with
toy cars. Same contract as pkc_render.xmas_props (+Y front, +X right).
"""
from __future__ import annotations
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from pkc_render.kart_template import _blob
from pkc_render.plot_props import _painted
from pkc_render.props import _cone, _cube, _ring
from pkc_render.xmas_props import _mat, tube

HALF = math.pi / 2


def kart_half(name, col, pid, side):
    """The right (+1) or the left (-1) half of kart `pid`, without its driver: everything on that side of the middle, in its paint.
    The origin is that of the kart; names on it are gone."""
    root = f"KART.{pid}."; dg = bpy.context.evaluated_depsgraph_get(); out = bpy.data.objects.new(name, bpy.data.meshes.new(name)); bm = bmesh.new(); mats, paint = [], None; first = None
    hot = _mat("CutHot", "#FF8A2A", .4, 0, 4.0); chassis = bpy.data.objects[f"KART.{pid}.chassis"]
    for o in sorted(chassis.children, key=lambda q: q.name):
        part = o.name[len(root):]
        if o.type != "MESH" or part in ("driver", "helmet", "star") or (part.startswith("wheel") and (o.location.x > 0) != (side > 0)):
            continue
        first = first or o; base = len(mats); names = [s.material for s in o.material_slots]; plain = next((m for m in names if m and "Decal" not in m.name), None); mats += [plain if m and "Decal" in m.name else m for m in names] or [None]
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_local); q = bmesh.new(); q.from_mesh(me)
        for f in q.faces:
            f.material_index += base
        if not part.startswith("wheel"):
            r = bmesh.ops.bisect_plane(q, geom=q.verts[:] + q.edges[:] + q.faces[:], plane_co=(0, 0, 0), plane_no=(-side, 0, 0), clear_outer=True); rim = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            try:
                bmesh.ops.triangle_fill(q, use_beauty=True, use_dissolve=False, edges=rim); new = [f for f in q.faces if abs(f.calc_center_median().x) < 1e-4 and abs(abs(f.normal.x) - 1) < 1e-2]
                for f in new:
                    f.material_index = 999
            except RuntimeError:
                pass
        q.to_mesh(me); q.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    for f in bm.faces:
        if f.material_index >= len(mats):
            f.material_index = len(mats)
    bm.to_mesh(out.data); bm.free()
    for m in mats + [hot]:
        out.data.materials.append(m)
    for k in first.keys():                                     # the colour of this kart, which its materials read from the object
        if k.startswith("pkc_"):
            out[k] = first[k]
    out.pass_index = first.pass_index or 0; out["pkc_kart"] = str(pid); col.objects.link(out); return out


def button(name, col):
    """A red mushroom button in a yellow and black box; the top of the button is at z = .13."""
    y, k, r, s = _mat("BtYellow", "#FFC83A", .4, 0, .3), _mat("BtBlack", "#1C1B2E", .6), _mat("BtRed", "#FF2A2A", .25, 0, 1.1), _mat("BtSteel", "#C6CEEA", .3, .4, .1)
    return _painted(name, [(y, lambda bm: _cube(bm, (.34, .30, .10), (0, 0, -.02))), (k, lambda bm: [_cube(bm, (.05, .302, .102), (-.13 + .087 * i, 0, -.02), (0, .5, 0)) for i in range(4)]), (s, lambda bm: _cone(bm, .105, .095, .03, (0, 0, .045), seg=22)), (k, lambda bm: _cube(bm, (.42, .38, .05), (0, 0, -.085)))], col)


def button_top(name, col):
    r = _mat("BtRed", "#FF2A2A", .25, 0, 1.1); return _painted(name, [(r, lambda bm: (_cone(bm, .080, .080, .05, (0, 0, .015), seg=22), _blob(bm, (0, 0, .040), (.082, .082, .032), segs=20, rings=8)))], col)


def tear(name, col):
    """A drop, 1 unit = its width; the tip is up (+Z)."""
    m = _mat("Tear", "#9FE8FF", .08, 0, 1.0); return _painted(name, [(m, lambda bm: (_blob(bm, (0, 0, 0), (.5, .4, .5), segs=12, rings=8), _cone(bm, .40, .02, .8, (0, 0, .62), seg=10)))], col)


def toy(name, col, base, line, driver):
    """A toy racing car, .36 m long, wheels on the floor."""
    b, w, d, k, g = _mat(f"Toy{base[1:]}", base, .3, 0, .22), _mat(f"Toy{line[1:]}", line, .4, 0, .25), _mat(f"Toy{driver[1:]}", driver, .35, 0, .25), _mat("ToyTyre", "#24223A", .8), _mat("ToyGold", "#FFC83A", .35, .1, .35)
    return _painted(name, [(b, lambda bm: (_cube(bm, (.13, .30, .045), (0, 0, .055)), _cube(bm, (.09, .12, .035), (0, .10, .088), (-.18, 0, 0)), _cube(bm, (.20, .035, .018), (0, .175, .045)), _cube(bm, (.19, .045, .016), (0, -.155, .135)))), (w, lambda bm: (_cube(bm, (.030, .302, .047), (0, 0, .058)), _cube(bm, (.014, .04, .06), (-.06, -.155, .105)), _cube(bm, (.014, .04, .06), (.06, -.155, .105)))),
                           (d, lambda bm: _blob(bm, (0, -.03, .125), (.045, .048, .045), segs=14, rings=9)), (k, lambda bm: [_cone(bm, .046, .046, .045, (sx * .092, y, .046), (0, HALF, 0), 16) for sx in (-1, 1) for y in (-.095, .105)]), (g, lambda bm: [_cone(bm, .024, .024, .050, (sx * .092, y, .046), (0, HALF, 0), 10) for sx in (-1, 1) for y in (-.095, .105)])], col)


def paper_gun(name, col):
    """A cardboard tube on a shoe box: the tank of two children. The mouth is at (0, .42, .27)."""
    c, r, o, k, b = _mat("PgCard", "#C99058", .9, 0, .08), _mat("PgRed", "#E8333A", .7, 0, .2), _mat("PgBox", "#5B6BE0", .8, 0, .12), _mat("PgInk", "#2A2440", .9), _mat("PgTrim", "#FF9A2E", .7, 0, .25); R = (-HALF, 0, 0)
    return _painted(name, [(o, lambda bm: (_cube(bm, (.42, .52, .15), (0, -.10, .10)), _cube(bm, (.28, .28, .12), (0, -.14, .235)))), (b, lambda bm: (_cube(bm, (.44, .54, .025), (0, -.10, .175)), _cube(bm, (.30, .30, .02), (0, -.14, .30)))), (k, lambda bm: [_cone(bm, .062, .062, .04, (s * .22, -.29 + .125 * i, .062), (0, HALF, 0), 14) for s in (-1, 1) for i in range(4)] + [_cone(bm, .088, .088, .004, (0, .418, .27), R, 18)]),
                           (c, lambda bm: (_cone(bm, .100, .100, .50, (0, .17, .27), R, 20), _ring(bm, .096, .010, Matrix.Translation((0, .42, .27)), 20, 6))), (r, lambda bm: [_cone(bm, .1025, .1025, .035, (0, y, .27), R, 20) for y in (.10, .33)])], col)


def toy_line(name, col):
    """A finish line made with blocks, a ribbon of squared paper and a flag; the line is at y = 0, .95 m wide."""
    w, k, r, y, b = _mat("TlWhite", "#FFFFFF", .8, 0, .25), _mat("TlInk", "#2A2440", .8), _mat("TlRed", "#E8333A", .6, 0, .2), _mat("TlYellow", "#FFC83A", .6, 0, .25), _mat("TlBlue", "#2FA8F0", .6, 0, .25)

    def checks(bm, odd):
        for i in range(16):
            for j in range(2):
                if (i + j) % 2 == odd:
                    _cube(bm, (.06, .06, .004), (-.45 + .06 * i, -.03 + .06 * j, .006)); _cube(bm, (.06, .006, .06), (-.45 + .06 * i, 0, .50 + .06 * j))
    return _painted(name, [(w, lambda bm: checks(bm, 0)), (k, lambda bm: checks(bm, 1))] + [(m, lambda bm, i=i: [_cube(bm, (.12, .12, .12), (s * .53, 0, .06 + .122 * z), (0, 0, .12 * ((z * 7 + i) % 3 - 1))) for s in (-1, 1) for z in range(4) if (z + (s > 0)) % 3 == i]) for i, m in enumerate((r, y, b))], col)


def bedroom(name, col):
    """A children's room at the end of an afternoon, 5 m wide, open towards the camera (-Y); a carpet with a race track in the middle."""
    M = dict(floor=_mat("BrFloor", "#B87848", .6, 0, .05), plank=_mat("BrPlank", "#A4683C", .6, 0, .04), wall=_mat("BrWall", "#F2C48A", .9, 0, .10), low=_mat("BrLow", "#E08A5A", .9, 0, .08), trim=_mat("BrTrim", "#FFF0D0", .7, 0, .22), rug=_mat("BrRug", "#4FA05A", 1.0, 0, .08), road=_mat("BrRoad", "#6A6880", 1.0, 0, .05), white=_mat("BrWhite", "#FFFFFF", .9, 0, .25), sun=_mat("BrSun", "#FFD890", .3, 0, 4.0), wood=_mat("BrWood", "#8A5430", .7, 0, .05), red=_mat("BrRed", "#E8333A", .6, 0, .18), blue=_mat("BrBlue", "#3D6BE8", .6, 0, .16), gold=_mat("BrGold", "#FFC83A", .3, .2, .6), ink=_mat("BrInk", "#2A2440", .8), pink=_mat("BrPink", "#FF8FB8", .8, 0, .15)); L = []
    box = lambda k, s, c, r=(0, 0, 0): L.append((M[k], lambda bm: _cube(bm, s, c, r)))                                    # noqa: E731
    box("floor", (7, 6.4, .1), (0, -.6, -.05)); L.append((M["plank"], lambda bm: [_cube(bm, (.02, 6.4, .004), (-3.4 + .4 * i, -.6, .002)) for i in range(18)])); box("wall", (7, .1, 3.0), (0, 2.6, 1.5)); box("low", (7, .03, .8), (0, 2.54, .4)); box("trim", (7, .06, .07), (0, 2.52, .83)); box("trim", (7, .05, .14), (0, 2.52, .07)); box("wall", (.1, 6.4, 3.0), (3.5, -.6, 1.5)); box("low", (.03, 6.4, .8), (3.44, -.6, .4)); box("wall", (.1, 6.4, 3.0), (-3.5, -.6, 1.5)); box("low", (.03, 6.4, .8), (-3.44, -.6, .4))
    # the window and the evening in it
    box("sun", (1.5, .04, 1.2), (-1.35, 2.535, 1.75)); L.append((M["trim"], lambda bm: [_cube(bm, s, c) for s, c in (((1.7, .10, .10), (-1.35, 2.50, 2.38)), ((1.8, .16, .10), (-1.35, 2.48, 1.12)), ((.10, .10, 1.3), (-2.13, 2.50, 1.75)), ((.10, .10, 1.3), (-.57, 2.50, 1.75)), ((.05, .08, 1.2), (-1.35, 2.50, 1.75)), ((1.5, .08, .05), (-1.35, 2.50, 1.75)))])); L.append((M["red"], lambda bm: [_cube(bm, (.34, .08, 1.55), (x, 2.44, 1.72), (0, 0, .12 * (-1) ** i)) for i, x in enumerate((-2.36, -.34))]))
    # a poster with a flag, a shelf with a cup made of paper
    box("trim", (.92, .03, 1.1), (1.0, 2.53, 1.85)); box("blue", (.84, .035, 1.02), (1.0, 2.528, 1.85)); L.append((M["white"], lambda bm: [_cube(bm, (.10, .04, .10), (.75 + .10 * i, 2.52, 1.75 + .10 * j)) for i in range(6) for j in range(5) if (i + j) % 2])); L.append((M["ink"], lambda bm: [_cube(bm, (.10, .04, .10), (.75 + .10 * i, 2.52, 1.75 + .10 * j)) for i in range(6) for j in range(5) if (i + j) % 2 == 0])); box("gold", (.6, .04, .08), (1.0, 2.52, 1.50))
    box("wood", (1.3, .30, .05), (2.5, 2.38, 1.55)); L.append((M["gold"], lambda bm: (_cone(bm, .10, .10, .04, (2.5, 2.36, 1.60), seg=14), _cone(bm, .03, .03, .14, (2.5, 2.36, 1.68), seg=8), _cone(bm, .06, .15, .22, (2.5, 2.36, 1.84), seg=16), _ring(bm, .06, .015, Matrix.Translation((2.36, 2.36, 1.86)), 12, 5), _ring(bm, .06, .015, Matrix.Translation((2.64, 2.36, 1.86)), 12, 5)))); L.append((M["pink"], lambda bm: (_blob(bm, (2.05, 2.36, 1.70), (.10, .10, .12)), _blob(bm, (2.05, 2.34, 1.87), (.08, .08, .08)), _blob(bm, (1.98, 2.34, 1.95), (.03, .03, .03)), _blob(bm, (2.12, 2.34, 1.95), (.03, .03, .03))))); L.append((M["blue"], lambda bm: _cube(bm, (.05, .2, .24), (2.88, 2.36, 1.70)))); L.append((M["red"], lambda bm: _cube(bm, (.05, .2, .22), (2.95, 2.36, 1.69))))
    # a bunk bed
    L.append((M["wood"], lambda bm: [_cube(bm, (.10, .10, 2.1), (x, y, 1.05)) for x in (-3.3, -2.45) for y in (.2, 2.4)] + [_cube(bm, (.95, 2.3, .10), (-2.88, 1.3, z)) for z in (.36, 1.42)])); L.append((M["blue"], lambda bm: _cube(bm, (.86, 2.1, .16), (-2.88, 1.3, .48)))); L.append((M["red"], lambda bm: _cube(bm, (.86, 2.1, .16), (-2.88, 1.3, 1.54)))); L.append((M["white"], lambda bm: [_cube(bm, (.62, .36, .12), (-2.88, 2.1, z)) for z in (.60, 1.66)]))
    # the carpet: grass, a ring of road, dashes
    box("rug", (3.5, 2.7, .02), (.1, .1, .012)); box("trim", (3.62, 2.82, .014), (.1, .1, .008)); E = lambda a, rx, ry: (.1 + rx * math.cos(a), .1 + ry * math.sin(a), .026)                  # noqa: E731

    def ring(bm):
        A = np.linspace(0, 2 * math.pi, 49); a, b = [[bm.verts.new(E(x, rx, ry)) for x in A[:-1]] for rx, ry in ((1.60, 1.20), (1.08, .70))]
        for i in range(48):
            j = (i + 1) % 48; bm.faces.new((a[i], a[j], b[j], b[i]))
    L.append((M["road"], ring)); L.append((M["white"], lambda bm: [_cube(bm, (.12, .025, .004), (E(a, 1.34, .95)[0], E(a, 1.34, .95)[1], .029), (0, 0, math.atan2(.95 * math.cos(a), -1.34 * math.sin(a)))) for a in np.arange(24) * math.pi / 12]))
    # blocks and a ball on the floor
    for i, (x, y, z, k) in enumerate(((2.35, .9, .09, "red"), (2.60, 1.05, .09, "blue"), (2.46, .96, .27, "gold"), (2.75, .3, .09, "pink"), (-2.0, -.9, .09, "blue"), (-2.25, -.6, .09, "gold"))):
        box(k, (.18, .18, .18), (x, y, z), (0, 0, .5 * i))
    L.append((M["red"], lambda bm: _blob(bm, (2.55, -.7, .17), (.17, .17, .17), segs=18, rings=12))); o = _painted(name, L, col); return o


BUILDERS = {"kart_half": kart_half, "button": button, "button_top": button_top, "tear": tear, "toy": toy, "paper_gun": paper_gun, "toy_line": toy_line, "bedroom": bedroom}
