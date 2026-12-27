"""Props of the reel "Race 3, part 2": a jungle that closes over the road, its animals, and the arch at the end.

Same contract as pkc_render.xmas_props. The jungle is two still objects in world coordinates (plants in the palette of the
vegetation, trunks and flowers in that of the props). Animals are stiff parts posed by pkc_anim.beasts: a body looks along +Y,
a bone runs from its joint along +Z with its front along +Y.
"""
from __future__ import annotations
import math

import bpy
import numpy as np

from pkc_render.fan_props import bear_foot, bear_jaw, bear_limb, _bear_mats
from pkc_render.kart_template import _blob
from pkc_render.passes import CLASS_INDEX
from pkc_render.props import _cone, _cube
from pkc_render.robot_props import _painted
from pkc_render.xmas_props import _mat, tube

HALF = math.pi / 2


# ==================================================================================================== plants
class Heap:
    """Vertices and faces per material, as arrays: thousands of leaves in one mesh."""

    def __init__(self):
        self.d = {}

    def add(self, m, V, F):
        q = self.d.setdefault(m, [[], [], 0]); q[0].append(np.asarray(V, float)); q[1] += [tuple(int(a) + q[2] for a in f) for f in F]; q[2] += len(V)

    def leaf(self, m, base, way, up, L, w, droop=.5, n=5):
        """A big leaf: folded along its middle, wide in the first half, hanging at its end."""
        way = np.asarray(way, float) / np.linalg.norm(way); up = np.asarray(up, float); side = np.cross(way, up); side /= max(np.linalg.norm(side), 1e-6); nrm = np.cross(side, way); V = []
        for i in range(n + 1):
            x = i / n; c = np.asarray(base) + way * L * x * (1 - .25 * droop * x) - np.array([0, 0, 1.0]) * droop * L * x * x * .8; b = w * math.sin(math.pi * min(x * .92 + .06, 1.0)) ** .7
            V += [c - side * b + nrm * b * .35, c, c + side * b + nrm * b * .35]
        self.add(m, V, [f for i in range(n) for f in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))])

    def pipe(self, m, P, r, k=7):
        """A tube through the points P, one radius per point."""
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); ref = np.array([1.0, .2, .1]) if abs(T[0, 2]) > .8 else np.array([0, 0, 1.0]); A = np.cross(T, ref); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A); a = 2 * np.pi * np.arange(k) / k
        V = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3); self.add(m, V, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(P) - 1) for j in range(k)])

    def clump(self, m, c, r, rng, k=7, n=5):
        """A mass of leaves: a rough ball."""
        th = np.linspace(0, np.pi, n + 1); a = 2 * np.pi * np.arange(k) / k; V = np.array([[math.sin(t) * math.cos(b), math.sin(t) * math.sin(b), math.cos(t)] for t in th for b in a]) * np.asarray(r) * rng.uniform(.72, 1.18, (len(th) * k, 1)) + c
        self.add(m, V, [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)])

    def build(self, name, mats, cls, col):
        V, F, I, base, M = [], [], [], 0, []
        for m, (v, f, n) in self.d.items():
            V += v; F += [tuple(a + base for a in q) for q in f]; I += [len(M)] * len(f); base += n; M.append(mats[m])
        me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(V).tolist(), [], F)
        for m in M:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", I); me.update(); o = bpy.data.objects.new(name, me); o.pass_index = CLASS_INDEX[cls]; col.objects.link(o)
        return o


def _plan_jungle(s0, s1, seed):
    """Where the trees stand: (s, side, distance from the road, height, radius)."""
    rng = np.random.default_rng(seed); T = []
    for side in (-1, 1):
        for row, (d0, d1, gap) in enumerate(((1.7, 2.6, 6.4), (5.0, 7.5, 5.2), (10.0, 14.0, 6.0), (17.0, 24.0, 7.0))):
            for s in np.arange(s0 + (2.0 if side > 0 else 5.0) + 1.3 * row, s1, gap):
                T.append((s + rng.uniform(-1.2, 1.2), side, rng.uniform(d0, d1), rng.uniform(13.0, 17.0) + 1.8 * row, rng.uniform(.42, .78)))
    return rng, T


def jungle(name, col, s0, s1, what, seed=5):
    """The road from s0 to s1 under trees (world coordinates; pose it at the origin). what: "plants" or "wood"."""
    from pkc_anim.shots import track_frame, track_value
    rng, T = _plan_jungle(s0, s1, seed); G, W = Heap(), Heap(); greens = ("g0", "g1", "g2", "g3"); up = np.array([0, 0, 1.0])

    def at(s, lat, z=0.0):
        return track_frame(s, lat, z)[0][0]
    edge = lambda s, side: side * float(track_value("width_left" if side > 0 else "width_right", s))        # noqa: E731
    H = track_frame((s0 + s1) / 2)[1][0]; R = -track_frame((s0 + s1) / 2)[2][0]; crowns = []
    for k, (s, side, d, h, r) in enumerate(T):
        lat = edge(s, side) + side * d; b = at(s, lat); lean = -side * R * rng.uniform(.2, 1.5) + H * rng.uniform(-.8, .8); z = np.linspace(0, 1, 7); P = b + np.outer(z * h, up) + np.outer(z ** 2, lean) + np.outer(.25 * np.sin(5 * z + k), H); W.pipe(("w0", "w1", "w2")[k % 3], P, r * (1.25 - .62 * z), 8); top = P[-1]; crowns.append((s, side, d, top))
        if d < 9:
            for a in rng.uniform(0, 6.28, 4):                                              # roots
                q = np.array([math.cos(a), math.sin(a), 0]); W.pipe(("w0", "w1", "w2")[k % 3], [b + up * 1.5 + q * r * .6, b + up * .55 + q * r * 1.5, b + q * r * 2.6 - up * .1], [r * .42, r * .34, r * .14], 5)
            W.pipe("v0", [P[0] + [r * 1.4 * math.cos(6 * q), r * 1.4 * math.sin(6 * q), h * .75 * q] + lean * (.75 * q) ** 2 for q in np.linspace(0, 1, 26)], .075, 5)       # a vine round it
        for _ in range(3 if d < 9 else 2):                                               # crown
            G.clump(greens[rng.integers(0, 3)], top + rng.normal(0, 1, 3) * [1.9, 1.9, .9], rng.uniform(1.7, 3.0) * np.array([1.15, 1.15, .72]), rng)
        if d > 4:                                                                        # leaves half way up: no gaps in the wall
            for zz in (.30, .55, .78):
                G.clump(greens[rng.integers(0, 3)], b + up * h * (zz + rng.uniform(-.08, .08)) + rng.normal(0, 1, 3) * [1.4, 1.4, .4], rng.uniform(1.3, 2.3) * np.array([1.1, 1.1, .85]), rng)
        for _ in range(16 if d < 9 else 5):
            a = rng.uniform(0, 6.28); q = np.array([math.cos(a), math.sin(a), rng.uniform(-.1, .7)]); G.leaf(greens[rng.integers(1, 4)], top + q * rng.uniform(.8, 2.2), q, up, rng.uniform(2.2, 3.8), rng.uniform(.32, .55), rng.uniform(.5, 1.0))
    for side in (-1, 1):                                                                 # the wall of leaves beside the road, and the ground
        for s in np.arange(s0, s1, .62):
            d = rng.uniform(.9, 7.5); b = at(s, edge(s, side) + side * d); big = rng.random() < .55; n = 5 if big else 8; a0 = rng.uniform(0, 6.28); L = rng.uniform(1.5, 2.9) * (1 if d > 1.6 else .55) if big else rng.uniform(.7, 1.3)
            for i in range(n):
                a = a0 + 2 * np.pi * i / n; q = np.array([math.cos(a), math.sin(a), rng.uniform(.8, 1.7) if big else .8]); G.leaf(greens[rng.integers(0, 4)], b, q, up, L, L * (.19 if big else .09), rng.uniform(.4, .9))
            if rng.random() < .22:
                c = b + up * rng.uniform(.6, 1.5); m = ("f0", "f1", "f2")[rng.integers(0, 3)]; [W.leaf(m, c, [math.cos(a), math.sin(a), .7], up, .42, .15, .5, 3) for a in np.linspace(0, 5.03, 5)]; W.clump("f1", c + up * .1, (.09,) * 3, rng, 5, 3)
        S = np.arange(s0 - 3, s1 + 3.1, 3.0); V = [at(s, edge(s, side) + side * x + (rng.uniform(-.35, .25) if j == 0 else 0), .05 if j == 0 else .10 + .5 * rng.random() * (j > 1)) for s in S for j, x in enumerate((-.15, 3.0, 9.0, 30.0))]; G.add("soil", V, [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(len(S) - 1) for j in range(3)])
    for s in np.arange(s0 + 2, s1, 1.5):                                                 # moss and fallen leaves on the tarmac
        side = rng.choice([-1, 1]); w = abs(edge(s, side)); c, r = (s, side * (w - rng.uniform(0, .8))), rng.uniform(.35, 1.0); V = [at(c[0], c[1], .022)] + [at(c[0] + r * 1.7 * math.cos(a) * rng.uniform(.7, 1.2), np.clip(c[1] + r * math.sin(a) * rng.uniform(.7, 1.2), -w, w), .022) for a in np.linspace(0, 6.28, 9)[:-1]]; G.add("g1", V, [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)])
        q = at(s + rng.uniform(-1, 1), rng.uniform(-4.4, 4.4), .035); a = rng.uniform(0, 6.28); G.leaf(greens[rng.integers(1, 4)], q, [math.cos(a), math.sin(a), .05], up, .45, .12, .05, 2)
    near = [c for c in crowns if c[2] < 9]
    for i, (s, side, d, top) in enumerate(near):                                         # lianas: strands, and swings across the road
        for _ in range(2):
            lat = side * rng.uniform(3.6, 7.0); z = rng.uniform(1.6, 5.2) if abs(lat) > 5.2 else rng.uniform(4.6, 7.5); x = s + rng.uniform(-2.5, 2.5); hi = rng.uniform(10.5, 13.0); W.pipe("v0" if rng.random() < .6 else "v1", [at(x + .25 * math.sin(3 * q + i), lat + .25 * math.cos(4 * q + i), hi + (z - hi) * q) for q in np.linspace(0, 1, 8)], rng.uniform(.05, .10), 5)
            for q in np.linspace(.35, 1, 5):
                a = rng.uniform(0, 6.28); G.leaf(greens[rng.integers(1, 4)], at(x + .25 * math.sin(3 * q + i), lat + .25 * math.cos(4 * q + i), hi + (z - hi) * q), [math.cos(a), math.sin(a), 0], up, .55, .16, .6, 3)
        if i % 5 == 0:
            q = np.linspace(-1, 1, 15); sag = rng.uniform(2.0, 3.6); x = s + rng.uniform(-2, 2); z = rng.uniform(11.2, 12.6); W.pipe("v1", [at(x + 2.0 * a, 8.0 * a * side, z - sag * (1 - a * a)) for a in q], .11, 6); [G.leaf(greens[rng.integers(1, 4)], at(x + 2.0 * a, 8.0 * a * side, z - sag * (1 - a * a)), [rng.normal(), rng.normal(), -.6], up, 1.0, .22, .8, 3) for a in np.linspace(-.9, .9, 14)]
    for s in np.arange(s0 + 1, s1, 2.3):                                                 # the roof, with holes for the sun
        lat = rng.choice([-1, 1]) * rng.uniform(2.4, 7.0); c = at(s, lat, rng.uniform(13.2, 15.5)); G.clump(greens[rng.integers(0, 3)], c, np.array([2.6, 2.4, .9]) * rng.uniform(.7, 1.1), rng); [G.leaf(greens[rng.integers(1, 4)], c - up * .4, [math.cos(a), math.sin(a), -.1], up, 2.6, .42, .9) for a in rng.uniform(0, 6.28, 5)]
    if what == "plants":
        return G.build(name, dict(g0=_mat("JgA", "#1E6A3A", .8, 0, .05), g1=_mat("JgB", "#2F8C3C", .7, 0, .07), g2=_mat("JgC", "#57A83C", .6, 0, .09), g3=_mat("JgD", "#96C444", .55, 0, .11), soil=_mat("JgSoil", "#1C4A30", .95, 0, .02)), "vegetation", col)
    return W.build(name, dict(w0=_mat("JwA", "#8A5230", .9, 0, .05), w1=_mat("JwB", "#6E4230", .9, 0, .05), w2=_mat("JwC", "#A86C3C", .9, 0, .05), v0=_mat("JvA", "#5C9A3C", .8, 0, .10), v1=_mat("JvB", "#B08A3C", .8, 0, .10), f0=_mat("JfA", "#FF4FA8", .5, 0, .5), f1=_mat("JfB", "#FFC83A", .5, 0, .5), f2=_mat("JfC", "#FF7A2A", .5, 0, .5)), "signs", col)


def branch(name, col, L=7.0):
    """A thick branch along +X from the origin, with leaves: a seat for a monkey."""
    rng = np.random.default_rng(3); W = Heap(); x = np.linspace(0, 1, 9); W.pipe("w", np.column_stack([L * x, .25 * np.sin(4 * x), .5 * x * x]), .34 - .16 * x, 9)
    for q in (.35, .62, .85, 1.0):
        for a in rng.uniform(0, 6.28, 6):
            W.leaf("g" if rng.random() < .5 else "h", [L * q, .25 * math.sin(4 * q), .5 * q * q - .15], [rng.uniform(-.2, .8), math.cos(a), math.sin(a) * .7 - .2], (0, 0, 1), rng.uniform(.8, 1.5), rng.uniform(.18, .3), .7)
    return W.build(name, dict(w=_mat("JwC", "#A86C3C", .9, 0, .05), g=_mat("JgC", "#57A83C", .6, 0, .09), h=_mat("JgB", "#2F8C3C", .7, 0, .07)), "signs", col)


# ==================================================================================================== animals
def _cat():
    return dict(fur=_mat("PanFur", "#2B2848", .45, 0, .10), hi=_mat("PanHi", "#4A4480", .5, 0, .16), eye=_mat("PanEye", "#FFE23A", .2, 0, 4.0), nose=_mat("PanNose", "#E04A7A", .5, 0, .4), teeth=_mat("PanTeeth", "#FFF8E8", .4, 0, .6), dark=_mat("PanDark", "#0C0B18", .5))


def panther(name, col, part):
    """Body 1.5 m, hips at (0, -.62, 0), shoulders at (0, .55, .02), neck at (0, .80, .20); the origin is between them."""
    m = _cat(); f, h, e, d = m["fur"], m["hi"], m["eye"], m["dark"]
    if part == "body":
        return _painted(name, [(f, lambda bm: (_blob(bm, (0, .48, .02), (.27, .40, .31), segs=16, rings=10), _blob(bm, (0, -.02, .02), (.225, .55, .24), segs=16, rings=10), _blob(bm, (0, -.55, .04), (.25, .34, .28), segs=16, rings=10), tube(bm, [(0, .62, .08), (0, .80, .20), (0, .94, .28)], [.20, .17, .15], 12))), (h, lambda bm: [_blob(bm, (s * .20, .50, .14), (.11, .24, .16)) for s in (-1, 1)] + [_blob(bm, (s * .18, -.55, .12), (.11, .24, .17)) for s in (-1, 1)])], col)
    if part == "head":                                                                   # origin at the neck, looks along +Y
        return _painted(name, [(f, lambda bm: (_blob(bm, (0, .14, .06), (.205, .22, .185), segs=18, rings=12), _blob(bm, (0, .33, .00), (.115, .12, .085)), [_cone(bm, .085, .015, .16, (s * .135, .08, .26), (0, s * .30, 0), 8) for s in (-1, 1)])), (h, lambda bm: [_blob(bm, (s * .06, .40, -.02), (.062, .06, .050)) for s in (-1, 1)]), (e, lambda bm: [_blob(bm, (s * .095, .305, .115), (.048, .030, .034)) for s in (-1, 1)]),
                               (d, lambda bm: [_blob(bm, (s * .095, .334, .115), (.012, .008, .030)) for s in (-1, 1)]), (m["nose"], lambda bm: _blob(bm, (0, .452, .035), (.035, .025, .025))), (m["teeth"], lambda bm: [_cone(bm, .020, .002, .10, (s * .055, .40, -.095), (math.pi, 0, 0), 6) for s in (-1, 1)])], col)
    if part == "jaw":                                                                    # hinge at (0, .16, -.06) of the head
        return _painted(name, [(f, lambda bm: _blob(bm, (0, .14, -.03), (.085, .15, .04))), (m["nose"], lambda bm: _blob(bm, (0, .14, .003), (.058, .12, .016))), (m["teeth"], lambda bm: [_cone(bm, .016, .002, .07, (s * .05, .24, .03), (0, 0, 0), 6) for s in (-1, 1)])], col)
    L, r0, r1 = {"fup": (.40, .115, .085), "flo": (.42, .080, .058), "hup": (.44, .150, .095), "hlo": (.46, .088, .055)}[part]; paw = part in ("flo", "hlo")
    return _painted(name, [(f, lambda bm: (tube(bm, [(0, 0, 0), (0, 0, L * .5), (0, 0, L)], [r0, (r0 + r1) / 2, r1], 10), _blob(bm, (0, 0, 0), (r0,) * 3), _blob(bm, (0, 0, L), (r1,) * 3)))] + ([(h, lambda bm: _blob(bm, (0, .06, L + .02), (.085, .12, .055))), (m["teeth"], lambda bm: [_cone(bm, .014, .002, .07, (x, .18, L + .03), (-HALF, 0, 0), 5) for x in (-.045, 0, .045)])] if paw else []), col)


def monkey(name, col, part, fur="#9A5A2C", face="#F4C48A"):
    """0.95 m of monkey: hips at the origin, neck at (0, .02, .40), shoulders (+-.17, 0, .33), bones .30 long."""
    a, b, d, w, r = _mat("Mk" + fur[1:], fur, .85, 0, .12), _mat("Mf" + face[1:], face, .7, 0, .22), _mat("MkDark", "#1C1220", .4), _mat("MkWhite", "#FFFFFF", .4, 0, .5), _mat("MkMouth", "#B02848", .5, 0, .3)
    if part == "body":
        return _painted(name, [(a, lambda bm: (_blob(bm, (0, 0, .05), (.17, .15, .16)), _blob(bm, (0, 0, .23), (.175, .145, .20)), _blob(bm, (0, -.14, -.02), (.05, .05, .05)))), (b, lambda bm: _blob(bm, (0, .055, .16), (.125, .115, .17)))], col)
    if part == "head":
        return _painted(name, [(a, lambda bm: (_blob(bm, (0, .0, .17), (.20, .18, .185), segs=18, rings=12), _cone(bm, .05, .0, .13, (0, .02, .38), (-.3, 0, 0), 7), [_blob(bm, (s * .215, -.01, .17), (.075, .035, .085)) for s in (-1, 1)])), (b, lambda bm: (_blob(bm, (0, .115, .10), (.135, .10, .085), segs=16, rings=10), [_blob(bm, (s * .070, .110, .215), (.085, .075, .085)) for s in (-1, 1)], [_blob(bm, (s * .222, .012, .17), (.048, .028, .056)) for s in (-1, 1)])),
                               (w, lambda bm: ([_blob(bm, (s * .070, .160, .225), (.048, .034, .054)) for s in (-1, 1)], _cube(bm, (.15, .03, .035), (0, .198, .075)))), (d, lambda bm: ([_blob(bm, (s * .064, .188, .222), (.022, .014, .027)) for s in (-1, 1)], [_blob(bm, (s * .022, .213, .138), (.010, .008, .008)) for s in (-1, 1)])), (r, lambda bm: _blob(bm, (0, .172, .055), (.085, .035, .022)))], col)
    L, r0, r1 = (.30, .062, .048) if part in ("arm", "hand") else (.30, .078, .055); end = part in ("hand", "foot")
    return _painted(name, [(a, lambda bm: (tube(bm, [(0, 0, 0), (0, 0, L)], [r0, r1], 9), _blob(bm, (0, 0, 0), (r0,) * 3), _blob(bm, (0, 0, L), (r1,) * 3)))] + ([(b, lambda bm: (_blob(bm, (0, .02 if part == "hand" else .07, L + .04), (.062, .062 if part == "hand" else .11, .062))))] if end else []), col)


def bird(name, col, part, body="#E8333A", wing="#2F6BFF"):
    """A parrot, 1 m from beak to tail; the wings turn about its length (+Y) at (+-.09, .05, .06)."""
    a, b, c, d, w = _mat("Bd" + body[1:], body, .6, 0, .25), _mat("Bw" + wing[1:], wing, .6, 0, .3), _mat("BdYellow", "#FFC83A", .5, 0, .5), _mat("BdDark", "#14121E", .5), _mat("BdWhite", "#FFFFFF", .5, 0, .5)
    if part == "body":
        return _painted(name, [(a, lambda bm: (_blob(bm, (0, .0, 0), (.13, .27, .125)), _blob(bm, (0, .29, .09), (.105, .115, .11)))), (c, lambda bm: (_cone(bm, .062, .008, .20, (0, .44, .07), (-HALF - .35, 0, 0), 8), [_blob(bm, (s * .05, -.03, -.13), (.018, .05, .018)) for s in (-1, 1)])), (w, lambda bm: [_blob(bm, (s * .068, .345, .125), (.032, .034, .036)) for s in (-1, 1)]), (d, lambda bm: [_blob(bm, (s * .090, .362, .128), (.014, .016, .018)) for s in (-1, 1)]), (b, lambda bm: [_cube(bm, (.07, .50, .02), (x, -.46, -.03), (.10, 0, x * -1.6)) for x in (-.05, 0, .05)])], col)
    s = 1 if part == "wing_r" else -1
    return _painted(name, [(a, lambda bm: _cube(bm, (.30, .30, .035), (s * .15, .04, 0))), (b, lambda bm: [_cube(bm, (.40, .085, .028), (s * (.42 - .025 * i), .14 - .088 * i, 0), (0, 0, s * (-.10 - .10 * i))) for i in range(4)]), (c, lambda bm: _cube(bm, (.30, .05, .04), (s * .27, .18, 0)))], col)


def poop(name, col, splat=False):
    """What falls from the birds; and what is left of it."""
    w, g = _mat("PoopWhite", "#FFFFFF", .4, 0, .75), _mat("PoopGreen", "#C8D86A", .5, 0, .4)
    if not splat:
        return _painted(name, [(w, lambda bm: (_blob(bm, (0, 0, 0), (.16, .16, .20)), _cone(bm, .13, .0, .34, (0, 0, .26), (0, 0, 0), 9))), (g, lambda bm: _blob(bm, (.06, .08, -.05), (.07, .07, .07)))], col)
    rng = np.random.default_rng(6)

    def star(bm, k=1.0, z=.0):
        n = 22; r = [(.62 if i % 2 else 1.0) * rng.uniform(.8, 1.25) * k for i in range(n)]; c = bm.verts.new((0, 0, .055 + z)); v = [bm.verts.new((r[i] * math.cos(2 * math.pi * i / n), r[i] * math.sin(2 * math.pi * i / n), .03 + z)) for i in range(n)]; [bm.faces.new((c, v[i], v[(i + 1) % n])) for i in range(n)]
    return _painted(name, [(w, star), (w, lambda bm: [_blob(bm, (1.45 * math.cos(a), 1.45 * math.sin(a), .03), (.14, .14, .03)) for a in (0.3, 1.9, 3.0, 4.4, 5.5)]), (g, lambda bm: _blob(bm, (.08, .05, .06), (.30, .22, .035)))], col)


def wild_bear(name, col, part):
    """The bear of race 2 without its winter clothes: a body and a head of its own, darker brows; the limbs are the same."""
    m = _bear_mats()
    if part == "body":
        return _painted(name, [(m["fur"], lambda bm: (_blob(bm, (0, 0, .06), (.275, .235, .24), segs=20, rings=12), _blob(bm, (0, .015, .27), (.300, .245, .27), segs=20, rings=12), _blob(bm, (0, 0, .49), (.300, .200, .19), segs=20, rings=12), _blob(bm, (0, -.03, .62), (.19, .16, .13)), _blob(bm, (0, -.23, .02), (.07, .07, .07)))), (m["pale"], lambda bm: _blob(bm, (0, .095, .24), (.20, .185, .235), segs=18, rings=12))], col)
    if part == "jaw":
        return bear_jaw(name, col)
    if part == "foot":
        return bear_foot(name, col)
    if part != "head":
        return bear_limb(name, col, part)
    t = _mat("PanTeeth", "#FFF8E8", .4, 0, .6)

    def fur(bm):
        _blob(bm, (0, .02, .21), (.225, .205, .205), segs=20, rings=14)
        for s in (-1, 1):
            _blob(bm, (.165 * s, -.01, .385), (.078, .045, .078))
    return _painted(name, [(m["fur"], fur), (m["pale"], lambda bm: (_blob(bm, (0, .195, .175), (.108, .105, .068), segs=16, rings=10), [_blob(bm, (.165 * s, .018, .382), (.046, .030, .046)) for s in (-1, 1)])),
                           (m["dark"], lambda bm: (_blob(bm, (0, .295, .212), (.044, .030, .030)), _blob(bm, (0, .165, .115), (.085, .085, .045)), [_blob(bm, (.083 * s, .196, .262), (.030, .022, .036)) for s in (-1, 1)], [_cube(bm, (.10, .03, .028), (.085 * s, .205, .318), (0, s * .35, 0)) for s in (-1, 1)])),
                           (t, lambda bm: ([_blob(bm, (.090 * s, .215, .275), (.010, .009, .012), segs=6, rings=4) for s in (-1, 1)], [_cone(bm, .016, .002, .06, (s * .05, .26, .118), (math.pi, 0, 0), 6) for s in (-1, 1)]))], col)


# ==================================================================================================== the end
def arch(name, col, half=11.0, h=12.5):
    """The finish: a chequered line whose front edge is local y = 0, and an arch so high that a robot goes under it."""
    from pkc_trailer.overlays import text_img
    ink, white, red, gold, lamp = _mat("ArInk", "#0B1030", .7), _mat("ArWhite", "#FFFFFF", .6, 0, .35), _mat("ArRed", "#E8333A", .5, 0, .25), _mat("ArGold", "#FFC83A", .3, 0, 1.0), _mat("DrLamp", "#FFF2C8", .2, 0, 5.0)
    a = np.asarray(text_img("FINISH", (255, 255, 255), fnt="ps2p", outline=None))[..., 3] > 0; xs = np.flatnonzero(a.any(0)); a = a[a.any(1)][:, xs[0]:xs[-1] + 1]; hh, ww = a.shape; k = min(1.7 / hh, 13.0 / ww)

    def flags(odd):
        def fn(bm):
            n = 28
            for i in range(n):
                for j in range(3):
                    if (i + j) % 2 == odd:
                        _cube(bm, (2 * half / n, .7, .02), (-half + (i + .5) * 2 * half / n, .35 + .7 * j, .028))
                for j in (0, 1):
                    if (i + j) % 2 == odd:
                        for z in (h - .35, h + 2.95):
                            _cube(bm, (2 * half / n, .42, .45), (-half + (i + .5) * 2 * half / n, .6, z + .45 * j))
        return fn

    def letters(bm):
        for y, x in zip(*np.nonzero(a)):
            for s, yy in ((1, .36), (-1, .84)):                                         # both ways: some cameras look back
                _cube(bm, (k * 1.02, .10, k * 1.02), (s * (x - ww / 2 + .5) * k, yy, h + 2.75 - (y + .5) * k))
    return _painted(name, [(ink, flags(0)), (white, flags(1)), (red, lambda bm: ([_cube(bm, (.9, .9, h + 3.4), (s * (half + .45), .6, (h + 3.4) / 2)) for s in (-1, 1)], _cube(bm, (2 * half, .34, 2.3), (0, .6, h + 1.75)))), (gold, letters), (lamp, lambda bm: [_cube(bm, (.12, .95, .42), (s * (half - .02), .6, 1.2 + 1.3 * i)) for s in (-1, 1) for i in range(9)])], col)


BUILDERS = {"jungle": jungle, "branch": branch, "panther": panther, "monkey": monkey, "bird": bird, "poop": poop, "wild_bear": wild_bear, "arch": arch}
