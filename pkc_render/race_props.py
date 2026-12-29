"""Props of the reels "Race 5": a coin, a road sign that turns, a fence with two holes shaped like karts, water, a die, a harpoon,
a lamp post, a mirror, a wall of tyres, the planet and its stars. Same contract as pkc_render.xmas_props: +Y is the front.
"""
from __future__ import annotations
import math

import bmesh
import numpy as np
from mathutils import Matrix, Vector

from pkc_render.dev_props import _lathe
from pkc_render.passes import CLASS_INDEX
from pkc_render.props import _cone, _cube, _painted, _ring
from pkc_render.xmas_props import _mat

HALF = math.pi / 2


def coin(name, col, r=.62):
    """A gold coin that stands on its edge, faces along Y; origin at its centre."""
    gold, rim = _mat("CoinGold", "#FFC21E", .25, .2, .7), _mat("CoinRim", "#C87A0E", .35, .2, .4)

    def star(bm):
        for y in (-.085, .085):
            v = [bm.verts.new((math.sin(i * math.pi / 5) * q, y, math.cos(i * math.pi / 5) * q)) for i in range(10) for q in ((.17 if i % 2 else .38),)]; bm.faces.new(v)
    o = _painted(name, [(gold, lambda bm: _lathe(bm, [(-.07, r * .86), (.07, r * .86)], 28)), (rim, lambda bm: _lathe(bm, [(-.09, r * .84), (-.09, r), (.09, r), (.09, r * .84)], 28, False)), (rim, star)], col); o.pass_index = CLASS_INDEX["prize"]; return o


def arrow_sign(name, col, what):
    """A road sign in two objects: the "post", and the "arrow" that spins on it (points to +X, origin at its middle)."""
    post, yellow, ink = _mat("SgPost", "#8F97B4", .4, .4, .1), _mat("SgYellow", "#FFC83A", .5, 0, .8), _mat("SgInk", "#17131C", .8)

    def arrow(k, t):
        def fn(bm):
            P = [(-1.25, -.27), (.25, -.27), (.25, -.68), (1.35, 0), (.25, .68), (.25, .27), (-1.25, .27)]; a, b = ([bm.verts.new((x * k, y, z * k)) for x, z in P] for y in (-t, t)); bm.faces.new(a[::-1]); bm.faces.new(b)
            for i in range(7):
                j = (i + 1) % 7; bm.faces.new((a[i], a[j], b[j], b[i]))
        return fn
    return _painted(name, [(post, lambda bm: _cone(bm, .07, .07, 2.3, (0, 0, 1.15), seg=10))] if what == "post" else [(ink, arrow(1.12, .05)), (yellow, arrow(1.0, .075))], col)


def _hole(x, z, cs):
    """Is this point inside the outline of a kart seen from the front?"""
    for c in cs:
        d = abs(x - c)
        if (d < .78 and z < .52) or (d < .46 and z < .92) or math.hypot(d, z - 1.12) < .30:
            return True
    return False


def fence(name, col, holes=(), w=6.0, h=2.7):
    """A fence of boards across half of the road, stripes on both sides; holes: where karts went through."""
    red, white, wood = _mat("FnRed", "#E8333A", .6, 0, .25), _mat("FnWhite", "#F4F4FF", .6, 0, .25), _mat("FnWood", "#8A5A34", .8, 0, .08); dx = .10; n = int(w / dx); dz = .10

    def boards(odd):
        def fn(bm):
            for i in range(n):
                x = -w / 2 + (i + .5) * dx; z = 0.0
                while z < h - 1e-6:
                    z1, k = z, (int((x + z + 50) / .62) % 2, _hole(x, z + dz / 2, holes))
                    while z1 < h - 1e-6 and (int((x + z1 + 50) / .62) % 2, _hole(x, z1 + dz / 2, holes)) == k:
                        z1 += dz
                    if not k[1] and k[0] == odd:
                        _cube(bm, (dx * 1.01, .07, z1 - z), (x, 0, .12 + (z + z1) / 2))
                    z = z1
        return fn
    return _painted(name, [(red, boards(0)), (white, boards(1)), (wood, lambda bm: [_cube(bm, (.16, .16, h + .4), (x, .0, h / 2 + .1)) for x in (-w / 2 - .08, w / 2 + .08)])], col)


def puddle(name, col, rx=1.9, ry=3.6):
    blue, pale = _mat("PdBlue", "#1F6FD8", .55, 0, .30), _mat("PdPale", "#9FE4FF", .6, 0, .5); rng = np.random.default_rng(3); a = 2 * np.pi * np.arange(40) / 40; r = 1 + .10 * np.sin(3 * a + 1) + .06 * np.sin(7 * a)

    def blob(k, z):
        return lambda bm: bm.faces.new([bm.verts.new((rx * k * q * math.cos(t), ry * k * q * math.sin(t), z)) for t, q in zip(a, r)])
    return _painted(name, [(blue, blob(1, .02)), (pale, lambda bm: [_cube(bm, (.7, .06, .01), (rng.uniform(-1.1, 1.1), rng.uniform(-2.4, 2.4), .025)) for _ in range(9)])], col)


def wave(name, col, L=7.0):
    """A breaking wave, L long along Y, that runs towards -X; origin on the road under its crest."""
    deep, mid, foam = _mat("WvDeep", "#1F6FD8", .15, .1, .35), _mat("WvMid", "#39B4F2", .15, 0, .5), _mat("WvFoam", "#F4FBFF", .8, 0, .5); prof = [(1.9, 0), (1.35, .55), (.95, 1.25), (.55, 1.95), (0, 2.45), (-.65, 2.55), (-1.10, 2.20), (-1.18, 1.85), (-.80, 2.02), (-.40, 1.85), (-.22, 1.2), (-.30, .5), (-.5, 0)]; m = 22

    def skin(a, b, off):
        def fn(bm):
            V = [[bm.verts.new((x * (.55 + .45 * math.sin(math.pi * j / m) ** .5) + .16 * math.sin(1.7 * j + i) * off, -L / 2 + L * j / m, z * (.35 + .65 * math.sin(math.pi * j / m) ** .6) + .05 * off * math.sin(2.3 * j))) for i, (x, z) in enumerate(prof[a:b + 1])] for j in range(m + 1)]
            for p, q in zip(V, V[1:]):
                for i in range(len(p) - 1):
                    bm.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
        return fn

    def balls(bm):
        rng = np.random.default_rng(5)
        for j in range(46):
            y = -L / 2 + L * rng.uniform(.06, .94); k = math.sin(math.pi * (y / L + .5)) ** .6; bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(.13, .30), matrix=Matrix.Translation(((-1.05 + rng.uniform(-.2, .5)) * k, y, 2.35 * (.35 + .65 * k) + rng.uniform(-.25, .2))))
    return _painted(name, [(deep, skin(0, 3, 1)), (mid, skin(3, 6, 1)), (mid, skin(8, 12, 0)), (foam, skin(6, 8, 1)), (foam, balls)], col)


def die(name, col, a=1.7):
    """A die, edge a, origin at its centre; 4 looks up at rest."""
    white, ink = _mat("DiWhite", "#FBFAFF", .35, 0, .35), _mat("DiInk", "#E8203A", .6, 0, .35); g = a * .27; P = {1: [(0, 0)], 2: [(-g, -g), (g, g)], 3: [(-g, -g), (0, 0), (g, g)], 4: [(-g, -g), (-g, g), (g, -g), (g, g)], 5: [(-g, -g), (-g, g), (g, -g), (g, g), (0, 0)], 6: [(-g, y) for y in (-g, 0, g)] + [(g, y) for y in (-g, 0, g)]}
    F = {4: (0, 0, 0), 3: (math.pi, 0, 0), 1: (0, HALF, 0), 6: (0, -HALF, 0), 2: (-HALF, 0, 0), 5: (HALF, 0, 0)}

    def body(bm):
        r = bmesh.ops.create_cube(bm, size=a); bmesh.ops.bevel(bm, geom=list({e for v in r["verts"] for e in v.link_edges}), offset=a * .10, segments=2, affect="EDGES", profile=.5)

    def pips(bm):
        from mathutils import Euler
        for n, rot in F.items():
            M = Euler(rot).to_matrix().to_4x4()
            for x, y in P[n]:
                bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=a * .105, radius2=a * .105, depth=.03, matrix=M @ Matrix.Translation((x, y, a / 2 + .004)))
    return _painted(name, [(ink, pips), (white, body)], col)


def harpoon(name, col):
    """The bolt: 1.2 m along +Y, origin at its tail, where the rope is tied."""
    steel, red = _mat("HpSteel", "#D5DBEE", .25, .5, .25), _mat("HpRed", "#E8333A", .5, 0, .3)
    return _painted(name, [(steel, lambda bm: _lathe(bm, [(0, .045), (.95, .045)], 10)), (steel, lambda bm: _lathe(bm, [(.90, .15), (1.30, .005)], 4)), (steel, lambda bm: [_cube(bm, (.05, .42, .07), (s * .15, .80, 0), (0, 0, s * .75)) for s in (-1, 1)]), (red, lambda bm: _lathe(bm, [(.02, .085), (.22, .085)], 10))], col)


def launcher(name, col):
    """What shoots it, on the right shoulder of a kart (frame of the kart)."""
    dark, gold, red = _mat("LnDark", "#2B2F4A", .4, .4, .1), _mat("LnGold", "#FFC83A", .3, .2, .5), _mat("LnRed", "#E8333A", .5, 0, .3)

    def drum(bm):
        _cone(bm, .24, .24, .26, (.56, -.62, .80), (0, HALF, 0), 16)
    M = Matrix.Translation((.56, 0, 1.08))
    return _painted(name, [(dark, lambda bm: (_lathe(bm, [(-.55, .13), (.55, .13)], 14), bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:]))), (gold, lambda bm: [_ring(bm, .15, .045, M @ Matrix.Translation((0, y, 0)), 14, 6) for y in (-.45, .55)]), (red, drum), (dark, lambda bm: _cube(bm, (.10, .12, .62), (.56, -.25, .72)))], col)


def lamp_post(name, col):
    """A street lamp, 6.2 m; its arm points to -X."""
    iron, lamp = _mat("LpIron", "#3A4166", .5, .4, .15), _mat("LpLamp", "#FFF1B0", .3, 0, 4.0)
    return _painted(name, [(iron, lambda bm: [_cone(bm, .24, .16, .7, (0, 0, .35), seg=12), _cone(bm, .11, .08, 6.2, (0, 0, 3.1), seg=12), _cube(bm, (1.7, .10, .10), (-.8, 0, 6.15)), _cone(bm, .34, .16, .22, (-1.5, 0, 6.08), seg=14)]), (lamp, lambda bm: _cone(bm, .27, .27, .08, (-1.5, 0, 5.95), seg=14))], col)


def mirror(name, col, r=.40):
    """A hand mirror, its face looks along +Y; origin at the grip."""
    pink, glass = _mat("MrPink", "#FF5AA8", .4, 0, .35), _mat("MrGlass", "#F2FCFF", .05, .2, 2.2); T = Matrix.Translation((0, 0, .62))
    return _painted(name, [(pink, lambda bm: (_lathe(bm, [(-.05, r * 1.16), (.03, r * 1.16)], 24), bmesh.ops.transform(bm, matrix=T, verts=bm.verts[:]))), (pink, lambda bm: _cube(bm, (.10, .07, .5), (0, 0, .05))), (glass, lambda bm: _cone(bm, r, r, .02, (0, .05, .62), (HALF, 0, 0), 24))], col)


def tyre_wall(name, col, n=5, rows=3):
    """n stacks of tyres side by side along X, red and white."""
    red, white = _mat("TwRed", "#E8333A", .7, 0, .2), _mat("TwWhite", "#F4F4FF", .7, 0, .2)
    return _painted(name, [(m, lambda bm, o=o: [_ring(bm, .25, .13, Matrix.Translation(((i - (n - 1) / 2) * .76, 0, .14 + .27 * k)) @ Matrix.Rotation(HALF, 4, "X"), 14, 7) for i in range(n) for k in range(rows) if (i + k) % 2 == o]) for o, m in ((0, red), (1, white))], col)


def planet(name, col, R=60.0):
    """The Earth, for a race that got out of hand."""
    sea, land, sand, ice, cloud = _mat("PlSea", "#2466E0", .4, 0, .35), _mat("PlLand", "#3FA84E", .9, 0, .30), _mat("PlSand", "#E0B860", .9, 0, .30), _mat("PlIce", "#F6FAFF", .8, 0, .45), _mat("PlCloud", "#FFFFFF", .9, 0, .5); rng = np.random.default_rng(12); K = rng.normal(0, 1, (7, 3)); ph = rng.uniform(0, 6.28, 7); bm0 = bmesh.new(); bmesh.ops.create_icosphere(bm0, subdivisions=5, radius=R); bm0.faces.ensure_lookup_table()
    tri = [[tuple(v.co) for v in f.verts] for f in bm0.faces]; cls = []
    for t in tri:
        c = np.mean(t, 0) / R; h = sum(math.sin(1.9 * float(K[i] @ c) + ph[i]) for i in range(7)); cls.append(3 if abs(c[2]) > .88 else 1 if h > 1.2 else 2 if h > .85 else 0)
    bm0.free()

    def part(k):
        def fn(bm):
            seen = {}
            for t, q in zip(tri, cls):
                if q == k:
                    bm.faces.new([seen.setdefault(p, None) or seen.__setitem__(p, bm.verts.new(p)) or seen[p] for p in t])
        return fn

    def clouds(bm):
        for i in range(34):
            d = rng.normal(0, 1, 3); d[2] *= .7; d /= np.linalg.norm(d); a = np.cross(d, [0, 0, 1.0]); a /= np.linalg.norm(a)
            for j in range(5):
                p = d * R * 1.015 + a * (j - 2) * R * .055 + rng.normal(0, R * .012, 3); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=R * rng.uniform(.03, .06), matrix=Matrix.Translation(p) @ Matrix.Diagonal((1, 1, .6, 1)))
    return _painted(name, [(sea, part(0)), (land, part(1)), (sand, part(2)), (ice, part(3)), (cloud, clouds)], col)


def stars(name, col, R=900.0, n=520):
    """Little squares of light on a big sphere round the origin."""
    w, c = _mat("StWhite", "#FFFFFF", .5, 0, 6.0), _mat("StCyan", "#9FE4FF", .5, 0, 5.0); rng = np.random.default_rng(8); D = rng.normal(0, 1, (n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)

    def some(o):
        def fn(bm):
            for i in range(o, n, 2):
                d = Vector(D[i]); a = d.orthogonal().normalized(); b = d.cross(a); s = R * rng.choice([.0016, .0024, .0036], p=[.5, .35, .15]); bm.faces.new([bm.verts.new(d * R + a * x * s + b * y * s) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        return fn
    return _painted(name, [(w, some(0)), (c, some(1))], col)


BUILDERS = {"coin": coin, "arrow_sign": arrow_sign, "fence": fence, "puddle": puddle, "wave": wave, "die": die, "harpoon": harpoon, "launcher": launcher, "lamp_post": lamp_post, "mirror": mirror, "tyre_wall": tyre_wall, "planet": planet, "stars": stars}
