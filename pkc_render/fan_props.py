"""Props of the reel "Race 2, part 2": the biggest fan (a bear, in parts, posed by pkc_anim.race2_part2.bear), a grandstand
full of people with a banner, and a bank of snow a kart can drive up. Same contract as pkc_render.xmas_props.
"""
from __future__ import annotations
import math

import bmesh
import numpy as np
from mathutils import Matrix, Vector

from pkc_render.kart_template import _blob, _limb
from pkc_render.props import _cone, _cube, _painted, _ring
from pkc_render.xmas_props import _from_table, _mat, tube

ARM, LEG = (.34, .36), (.40, .42)                        # upper and fore, thigh and shin
SHOULDER, HIP, NECK = (.31, .0, .50), (.155, .0, -.02), (0, .02, .68)      # in the frame of the hips
BANK = dict(lat=3.3, R=2.5, top=1.30)                    # the snow bank: where its curve begins, radius, angle at its rim


def _bear_mats():
    return dict(fur=_mat("BearFur", "#A8622E", 0.9, glow=0.10), pale=_mat("BearPale", "#E8B87C", 0.9, glow=0.12), dark=_mat("BearDark", "#241420", 0.4), scarf=_mat("BearScarf", "#2FCB5A", 0.8, glow=0.22),
                white=_mat("Fur", "#F4F4FF", 0.9, glow=0.10), red=_mat("SantaRed", "#D8303A", 0.7, glow=0.12), tongue=_mat("BearTongue", "#F2607A", 0.5, glow=0.25))


def bear_body(name, col):
    """Origin at the hips, chest towards +Y, neck at NECK."""
    m = _bear_mats()

    def fur(bm):
        _blob(bm, (0, 0, .06), (.265, .225, .24), segs=20, rings=12); _blob(bm, (0, .015, .27), (.285, .235, .27), segs=20, rings=12); _blob(bm, (0, 0, .49), (.275, .185, .19), segs=20, rings=12)
        _blob(bm, (0, -.23, .02), (.07, .07, .07))

    def scarf(bm):
        _ring(bm, .150, .062, Matrix.Translation((0, .015, .665)) @ Matrix.Rotation(math.pi / 2 - .12, 4, "X"), 20, 8)
        tube(bm, [(.10, .17, .64), (.13, .235, .50), (.14, .275, .32), (.15, .285, .16)], [.055, .062, .066, .07], 8)
    return _painted(name, [(m["fur"], fur), (m["pale"], lambda bm: _blob(bm, (0, .085, .24), (.20, .185, .235), segs=18, rings=12)), (m["scarf"], scarf),
                           (m["white"], lambda bm: tube(bm, [(.146, .285, .24), (.150, .288, .19)], .071, 8))], col)


def bear_head(name, col):
    """Origin at the neck; the face looks along +Y. The lower jaw is a part of its own."""
    m = _bear_mats()

    def fur(bm):
        _blob(bm, (0, .02, .21), (.225, .205, .205), segs=20, rings=14)
        for s in (-1, 1):
            _blob(bm, (.165 * s, -.01, .375), (.078, .045, .078)); _blob(bm, (.075 * s, .185, .318), (.050, .024, .016))

    def pale(bm):
        _blob(bm, (0, .195, .175), (.108, .105, .068), segs=16, rings=10)
        for s in (-1, 1):
            _blob(bm, (.165 * s, .018, .372), (.046, .030, .046))

    def dark(bm):
        _blob(bm, (0, .295, .212), (.044, .030, .030)); _blob(bm, (0, .165, .115), (.085, .085, .045))
        for s in (-1, 1):
            _blob(bm, (.083 * s, .196, .262), (.027, .020, .035))

    def hat(bm):
        tube(bm, [(0, .0, .37), (0, -.02, .47), (.03, -.08, .56), (.09, -.17, .58), (.13, -.25, .50)], [.135, .115, .08, .05, .03], 14)
    return _painted(name, [(m["fur"], fur), (m["pale"], pale), (m["dark"], dark), (m["red"], hat),
                           (m["white"], lambda bm: (_ring(bm, .130, .040, Matrix.Translation((0, 0, .385)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 20, 8), _blob(bm, (.14, -.28, .465), (.055,) * 3),
                                                    [_blob(bm, (.090 * s, .213, .275), (.009, .008, .011), segs=6, rings=4) for s in (-1, 1)]))], col)


def bear_jaw(name, col):
    """Origin at its hinge (0, .06, .135 from the neck); shut at angle 0, opens by turning down about X."""
    m = _bear_mats()
    return _painted(name, [(m["pale"], lambda bm: _blob(bm, (0, .125, -.025), (.082, .100, .036), segs=14, rings=8)), (m["tongue"], lambda bm: _blob(bm, (0, .120, .002), (.052, .080, .018), segs=12, rings=6))], col)


def bear_limb(name, col, part):
    """One bone along +Z from its joint: "upper", "fore" (paw at the end), "thigh", "shin" (its foot is `bear_foot`)."""
    m = _bear_mats(); L, r0, r1 = {"upper": (ARM[0], .100, .084), "fore": (ARM[1], .084, .072), "thigh": (LEG[0], .135, .108), "shin": (LEG[1], .108, .088)}[part]; z = Vector((0, 0, 1))
    parts = [(m["fur"], lambda bm: (_blob(bm, (0, 0, 0), (r0,) * 3), tube(bm, [z * 0, z * L * .5, z * L], [r0, (r0 + r1) / 2 + .008, r1], 12), _blob(bm, z * L, (r1 * 1.02,) * 3)))]
    if part == "fore":
        parts += [(m["fur"], lambda bm: _blob(bm, (0, 0, L + .04), (.088, .080, .095))), (m["pale"], lambda bm: _blob(bm, (0, .050, L + .05), (.055, .036, .058)))]
    return _painted(name, parts, col)


def bear_foot(name, col):
    m = _bear_mats()
    return _painted(name, [(m["fur"], lambda bm: _blob(bm, (0, .065, -.02), (.100, .165, .075)))], col)


# -------------------------------------------------------------------------------------- the grandstand
ROWS, DEEP, RISE, WIDE = 6, .95, .52, 11.0
FLOOR = 1.05                                             # height of the first row


def stand(name, col, banner):
    """Steps, rail and roof lights. x along the track, the audience looks along -Y; the front edge is y = 0. `banner`: text on the rail."""
    from pkc_trailer.overlays import text_img
    steel, step, white, gold, ink = _mat("StandSteel", "#5058A8", 0.5, 0.2, 0.06), _mat("StandStep", "#34386E", 0.8, glow=0.05), _mat("StandWhite", "#F4F4FF", 0.7, glow=0.35), _mat("Star", "#FFEC88", 0.4, glow=1.6), _mat("StandInk", "#143C22", 0.7, glow=0.15)
    a = np.asarray(text_img(banner, (255, 255, 255), fnt="ps2p", outline=None))[..., 3] > 0; xs = np.flatnonzero(a.any(0)); a = a[a.any(1)][:, xs[0]:xs[-1] + 1]; h, w = a.shape; k = min(.62 / h, 2.35 / w)

    def steps(bm):
        for i in range(ROWS):
            z = FLOOR + i * RISE; _cube(bm, (WIDE, DEEP, z), (0, .1 + DEEP * (i + .5), z / 2))

    def rail(bm):
        for z in (FLOOR + .95, FLOOR + .06):
            tube(bm, [(-WIDE / 2, 0, z), (WIDE / 2, 0, z)], .035, 6)
        for x in np.linspace(-WIDE / 2, WIDE / 2, 12):
            tube(bm, [(x, 0, 0), (x, 0, FLOOR + .95)], .03, 6)
        for s in (-1, 1):
            tube(bm, [(s * WIDE / 2, DEEP * ROWS, 0), (s * WIDE / 2, DEEP * ROWS, 7.4)], .07, 6); tube(bm, [(s * WIDE / 2, DEEP * ROWS, 7.4), (s * WIDE / 2, .6, 7.0)], .06, 6)
        _cube(bm, (WIDE + .3, DEEP * ROWS - .4, .10), (0, DEEP * ROWS / 2 + .4, 7.2))

    def letters(bm):
        for y in range(h):
            for x in range(w):
                if a[y, x]:
                    _cube(bm, (k, .03, k), ((x + .5 - w / 2) * k, -.085, FLOOR + .48 + (h / 2 - y - .5) * k))
    return _painted(name, [(step, steps), (steel, rail), (ink, lambda bm: _cube(bm, (w * k + .4, .05, .84), (0, -.045, FLOOR + .48))), (white, letters),
                           (gold, lambda bm: [_blob(bm, (x, .55, 7.0), (.10,) * 3, segs=8, rings=6) for x in np.linspace(-WIDE / 2, WIDE / 2, 16)])], col)


COATS = ("#CE2C38", "#2F6BFF", "#FFD93B", "#2FCB5A", "#8B3CFF", "#F4F4F0", "#FF8A1F", "#FF5FB2")


def crowd(name, col, group, groups=3, gap=(-.75, .75)):
    """Every third person of the audience (each group jumps on its own beat). `gap`: x left free in the front row for the bear."""
    rng = np.random.default_rng(90 + group); base = 0; V, L, Z, M = [], [], [], []

    def shape(fn):
        bm = bmesh.new(); fn(bm); bm.verts.index_update(); v = np.array([p.co[:] for p in bm.verts]); f = [[q.index for q in x.verts] for x in bm.faces]; bm.free(); return v, f
    B = lambda c, r, s=10, g=6: shape(lambda bm: _blob(bm, c, r, segs=s, rings=g))                       # noqa: E731
    torso, head, hat, brim, bob = B((0, 0, .62), (.20, .15, .30)), B((0, .0, 1.06), (.115, .115, .13)), shape(lambda bm: _cone(bm, .115, .02, .24, (0, 0, 1.24), seg=9)), B((0, 0, 1.14), (.128, .128, .035)), B((0, 0, 1.37), (.045,) * 3, 6, 4)
    legs = B((0, 0, .22), (.17, .14, .28)); eyes = [B((s * .042, -.108, 1.07), (.016, .012, .022), 6, 4) for s in (-1, 1)]
    up = [shape(lambda bm, s=s: (_limb(bm, Vector((s * .19, 0, .80)), Vector((s * .33, -.04, 1.05)), .052, 7), _limb(bm, Vector((s * .33, -.04, 1.05)), Vector((s * .27, -.06, 1.34)), .045, 7))) for s in (-1, 1)]
    down = [shape(lambda bm, s=s: (_limb(bm, Vector((s * .19, 0, .80)), Vector((s * .27, -.06, .58)), .052, 7), _limb(bm, Vector((s * .27, -.06, .58)), Vector((s * .08, -.22, .66)), .045, 7))) for s in (-1, 1)]

    def add(tpl, at, mat):
        nonlocal base
        v, f = tpl; V.append(v + at); L.extend(q + base for x in f for q in x); Z.extend(len(x) for x in f); M.extend([mat] * len(f)); base += len(v)
    n = 0
    for i in range(ROWS):
        for x in np.arange(-WIDE / 2 + .4, WIDE / 2 - .3, .62):
            n += 1; x += rng.uniform(-.08, .08)
            if n % groups != group or (i == 0 and gap[0] < x < gap[1]):
                continue
            p = np.array([x, .1 + DEEP * i + .45, FLOOR + RISE * i]); c = int(rng.integers(8)); add(torso, p, c); add(legs, p, 9); add(head, p, 8)
            for e in eyes:
                add(e, p, 9)
            if rng.random() < .7:
                add(hat, p, 0); add(brim, p, 5); add(bob, p, 5)
            for q in (up if rng.random() < .55 else down):
                add(q, p, c)
    mats = [_mat(f"Coat{k}", h, 0.8, glow=0.10) for k, h in enumerate(COATS)] + [_mat("SantaSkin", "#FFC49A", 0.6, glow=0.10), _mat("SantaInk", "#14142A", 0.35)]
    return _from_table(name, col, np.concatenate(V), np.array(L, np.int32), np.array(Z, np.int32), np.array(M, np.int32), mats, False)


def snow_bank(name, col, s0, s1, side=1):
    """A quarter pipe of ploughed snow along the edge of the road (world coordinates; pose it at the origin). Curve: BANK."""
    from pkc_anim.shots import track_frame
    S = np.arange(s0, s1 + .1, 1.0); fade = np.clip(np.minimum(S - s0, s1 - S) / 9.0, 0, 1); fade = fade * fade * (3 - 2 * fade); rng = np.random.default_rng(6); n = 9
    phi = np.linspace(0, BANK["top"], n); rows = []
    for s, k in zip(S, fade):
        lat = [BANK["lat"] + BANK["R"] * math.sin(p) for p in phi]; z = [BANK["R"] * (1 - math.cos(p)) * k + .015 for p in phi]; lat += [lat[-1] + .5, lat[-1] + 1.0]; z += [z[-1] + (.12 + rng.uniform(0, .10)) * k, -.3]
        rows.append(np.concatenate([track_frame(s, side * a, b)[0] for a, b in zip(lat, z)]))
    V = np.concatenate(rows); w = n + 2; L, M = [], []
    for i in range(len(S) - 1):
        for j in range(w - 1):
            a = i * w + j; L += [a, a + 1, a + w + 1, a + w] if side > 0 else [a, a + w, a + w + 1, a + 1]; M.append(1 if (i % 6 < 3) and j == n - 1 else 0)
    return _from_table(name, col, V, np.array(L, np.int32), np.full(len(M), 4, np.int32), np.array(M, np.int32), [_mat("BankSnow", "#8E9AD8", 0.9, glow=0.0), _mat("BankRim", "#F2503E", 0.6, glow=0.5)], False)


BUILDERS = {"bear_body": bear_body, "bear_head": bear_head, "bear_jaw": bear_jaw, "bear_limb": bear_limb, "bear_foot": bear_foot, "stand": stand, "crowd": crowd, "snow_bank": snow_bank}
