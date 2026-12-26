"""Props of the reel "Race 3, part 1": things from other games that break into the race (a bowling ball, a trash can, a
snake of cubes, falling blocks) and who is playing them: a cat, in parts, posed by pkc_anim.race3_part1.cat, with its
gamepad. Same contract as pkc_render.xmas_props.
"""
from __future__ import annotations
import math

import numpy as np
from mathutils import Matrix, Vector

from pkc_render.kart_template import _blob
from pkc_render.props import _cone, _cube, _painted, _ring
from pkc_render.xmas_props import _mat, tube

CELL = 1.80                                              # m, one cell of the falling blocks
PIECES = {                                               # cells (x across the road, z up)
    "o": ((0, 0), (1, 0), (0, 1), (1, 1)), "i": ((0, 0), (0, 1), (0, 2), (0, 3)), "l": ((0, 0), (1, 0), (0, 1), (0, 2)),
    "t": ((0, 0), (1, 0), (2, 0), (1, 1)), "s": ((0, 0), (1, 0), (1, 1), (2, 1)), "one": ((0, 0),)}


def _tint(hexstr, k):
    """k < 0 towards black, k > 0 towards white."""
    c = [int(hexstr[i:i + 2], 16) for i in (1, 3, 5)]; to = 255 if k > 0 else 0
    return "#" + "".join(f"{int(round(v + (to - v) * abs(k))):02X}" for v in c)


# ------------------------------------------------------------------------------------ the bowling ball
def bowling_ball(name, col, R=1.7):
    """Origin at its centre; it rolls about its local X."""
    def holes(bm):
        for a, b in ((-.17, .10), (.17, .10), (0, -.24)):
            d = Vector((a, 1.0, b)).normalized(); _blob(bm, d * R * .93, (R * .105,) * 3, segs=12, rings=8)

    def stripes(bm):
        for t in (-.55, .55):
            _ring(bm, R * math.cos(t), R * .035, Matrix.Translation((R * math.sin(t), 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), 48, 8)
    return _painted(name, [(_mat("BowlBlue", "#3A3CE0", .12, .1, .10), lambda bm: _blob(bm, (0, 0, 0), (R,) * 3, segs=48, rings=28)), (_mat("BowlHole", "#0C0C1C", .5), holes),
                           (_mat("BowlStripe", "#FF5FB2", .25, 0, .35), stripes)], col)


# ----------------------------------------------------------------------------------------- the trash can
def bin_body(name, col):
    """2.2 m wide, 2.7 m tall, open at the top; the side with the sign faces -Y."""
    steel, dark, white = _mat("BinSteel", "#8E9AD0", .4, .3, .06), _mat("BinDark", "#1A1C38", .8), _mat("BinSign", "#F4F4FF", .6, 0, .30)

    def ribs(bm):
        _cone(bm, .92, 1.12, 2.6, (0, 0, 1.3), seg=20)
        for k in range(20):
            a = 2 * math.pi * k / 20; b = Vector((math.cos(a), math.sin(a), 0)); tube(bm, [b * .94 + Vector((0, 0, .05)), b * 1.13 + Vector((0, 0, 2.55))], .055, 6)
        for r, z in ((1.16, 2.62), (.97, .06)):
            _ring(bm, r, .09, Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 28, 8)

    def sign(bm):                                        # a big X
        for s in (-1, 1):
            tube(bm, [(-.42 * s, -1.05, 1.02), (.42 * s, -1.13, 1.90)], .10, 6)
    return _painted(name, [(steel, ribs), (dark, lambda bm: _cone(bm, 1.02, 1.02, .03, (0, 0, 2.615), seg=24)), (white, sign)], col)


def bin_lid(name, col):
    """Origin on the hinge at the back (0, 1.15, 2.7 of the can); shut at angle 0, opens by turning up about X."""
    steel = _mat("BinSteel", "#8E9AD0", .4, .3, .06)

    def lid(bm):
        _cone(bm, 1.25, 1.02, .22, (0, -1.15, .11), seg=24); _ring(bm, 1.24, .08, Matrix.Translation((0, -1.15, .03)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 28, 8)
        tube(bm, [(-.32, -1.15, .2), (-.32, -1.15, .46), (.32, -1.15, .46), (.32, -1.15, .2)], .07, 8)
    return _painted(name, [(steel, lid)], col)


# --------------------------------------------------------------------------------------------- the snake
def snake_block(name, col, hexstr, second=None, size=1.7):
    """One cube of its body; `second`: the other colour of the kart it was."""
    s = size; a, b = _mat(name + "A", hexstr, .45, 0, .16), _mat(name + "B", second or _tint(hexstr, .38), .45, 0, .20)

    def plates(bm):
        k, t = s * .56, s * .05
        for ax in range(3):
            for sg in (-1, 1):
                d = [k, k, k]; d[ax] = t; p = [0, 0, 0]; p[ax] = sg * s * .5; _cube(bm, d, p)
    return _painted(name, [(a, lambda bm: _cube(bm, (s, s, s), (0, 0, 0))), (b, plates)], col)


def snake_head(name, col, size=2.1):
    """The upper half of the head, looking along +Y; origin at the centre of the head. The jaw is a part of its own."""
    s = size; g, w, k, p = _mat("SnakeA", "#2FCB5A", .4, 0, .16), _mat("SnakeEye", "#FFFFFF", .3, 0, .5), _mat("SnakeInk", "#10101E", .3), _mat("SnakeMouth", "#D8264A", .6, 0, .25)

    def eyes(bm, r, y, z, dx):
        for sg in (-1, 1):
            _cube(bm, (r, r * .7, r), (sg * dx, y, z))
    return _painted(name, [(g, lambda bm: (_cube(bm, (s, s * 1.15, s * .55), (0, 0, s * .22)), eyes(bm, s * .40, s * .12, s * .60, s * .27))), (w, lambda bm: eyes(bm, s * .32, s * .235, s * .62, s * .27)),
                           (k, lambda bm: (eyes(bm, s * .16, s * .345, s * .60, s * .25), [_cube(bm, (s * .08, s * .05, s * .08), (sg * s * .16, s * .58, s * .32)) for sg in (-1, 1)])),
                           (p, lambda bm: _cube(bm, (s * .84, s * 1.0, s * .05), (0, s * .04, -s * .065))),
                           (w, lambda bm: [_cube(bm, (s * .10, s * .10, s * .17), (sg * s * .33, s * .48, -s * .11)) for sg in (-1, 1)])], col)


def snake_jaw(name, col, size=2.1):
    """Origin on its hinge at the back of the head; shut at angle 0, opens by turning down about X. With the tongue."""
    s = size; g, p, r = _mat("SnakeA", "#2FCB5A", .4, 0, .16), _mat("SnakeMouth", "#D8264A", .6, 0, .25), _mat("SnakeTongue", "#FF5FB2", .4, 0, .4)
    return _painted(name, [(g, lambda bm: _cube(bm, (s * .98, s * 1.10, s * .32), (0, s * .53, -s * .20))), (p, lambda bm: _cube(bm, (s * .80, s * .96, s * .05), (0, s * .53, -s * .03))),
                           (r, lambda bm: (_cube(bm, (s * .20, s * .95, s * .06), (0, s * .80, s * .01)), [_cube(bm, (s * .10, s * .28, s * .06), (sg * s * .09, s * 1.36, s * .01), (0, 0, -sg * .45)) for sg in (-1, 1)]))], col)


# ------------------------------------------------------------------------------------- the falling blocks
def piece(name, col, kind, hexstr, turned=False):
    """A piece of four cubes. Origin at the foot of cell (0, 0), across the road along +X, one cell deep."""
    c = CELL; a, b, d = _mat("Blk" + hexstr[1:], hexstr, .35, 0, .22), _mat("Blh" + hexstr[1:], _tint(hexstr, .45), .35, 0, .30), _mat("Bld" + hexstr[1:], _tint(hexstr, -.35), .5, 0, .10)
    cells = [(z, x) for x, z in PIECES[kind]] if turned else PIECES[kind]; at = [Vector((x * c, 0, (z + .5) * c)) for x, z in cells]

    def light(bm):                                       # the top and left edges of the front, as on an old screen
        for p in at:
            for sg in (-1, 1):
                _cube(bm, (c * .94, .06, c * .12), p + Vector((0, sg * c * .485, c * .40))); _cube(bm, (c * .12, .06, c * .94), p + Vector((-c * .40, sg * c * .485, 0)))

    def dark(bm):
        for p in at:
            for sg in (-1, 1):
                _cube(bm, (c * .94, .05, c * .12), p + Vector((0, sg * c * .485, -c * .40))); _cube(bm, (c * .12, .05, c * .94), p + Vector((c * .40, sg * c * .485, 0)))
    return _painted(name, [(a, lambda bm: [_cube(bm, (c * .97,) * 3, p) for p in at]), (b, light), (d, dark)], col)


# ----------------------------------------------------------------------------------------------- the cat
CAT_ARM, CAT_SHOULDER, CAT_NECK = (.42, .46), (.24, .16, .52), (0, .10, .74)       # in the frame of the seat; the chest looks along +Y
FUR, STRIPE, PALE = "#F08A2C", "#B4501A", "#FFF0DC"


def _cat_mats():
    return dict(fur=_mat("CatFur", FUR, .9, 0, .12), stripe=_mat("CatStripe", STRIPE, .9, 0, .10), pale=_mat("CatPale", PALE, .9, 0, .16), pink=_mat("CatPink", "#FF8FA8", .5, 0, .25), ink=_mat("CatInk", "#16101E", .3),
                eye=_mat("CatEye", "#B8F23C", .2, 0, .9), white=_mat("CatGlint", "#FFFFFF", .2, 0, 1.2))


def cat_body(name, col):
    """Sitting; origin at the seat."""
    m = _cat_mats()

    def fur(bm):
        _blob(bm, (0, -.10, .24), (.40, .44, .30), segs=24, rings=14); _blob(bm, (0, .0, .48), (.29, .27, .34), segs=22, rings=14)
        for s in (-1, 1):
            _blob(bm, (.29 * s, .16, .16), (.16, .30, .17), segs=16, rings=10); _blob(bm, (.30 * s, .44, .06), (.095, .15, .07), segs=14, rings=8)

    def stripes(bm):
        for z, k in ((.36, 1.0), (.50, .97), (.64, .86)):
            for s in (-1, 1):
                pts = [(s * .295 * k * math.cos(a), -.02 + .275 * k * math.sin(a), z + .05 * math.cos(3 * a)) for a in np.linspace(-1.2, .35, 6)]; tube(bm, pts, [.012, .030, .036, .034, .026, .008], 6)
    return _painted(name, [(m["fur"], fur), (m["pale"], lambda bm: (_blob(bm, (0, .14, .44), (.17, .155, .27), segs=18, rings=12), [_blob(bm, (.30 * s, .50, .055), (.085, .10, .06), segs=12, rings=8) for s in (-1, 1)])), (m["stripe"], stripes)], col)


def cat_head(name, col):
    """Origin at the neck; the face looks along +Y. The pupils and the lids are parts of their own."""
    m = _cat_mats()

    def ear(bm, k, dy):
        for s in (-1, 1):
            _cone(bm, .125 * k, .012, .26 * k, (.205 * s, -.01 + dy, .50 - .02 * (1 - k)), (0, .26 * s, 0), 5)

    def fur(bm):
        _blob(bm, (0, .02, .24), (.335, .27, .255), segs=26, rings=16); ear(bm, 1.0, 0)
        for s in (-1, 1):
            _blob(bm, (.21 * s, .08, .16), (.135, .16, .13), segs=14, rings=10)

    def pale(bm):
        for s in (-1, 1):
            _blob(bm, (.070 * s, .275, .150), (.092, .070, .064), segs=14, rings=9)
        _blob(bm, (0, .25, .085), (.075, .065, .050), segs=12, rings=8)

    def stripes(bm):
        for x, a in ((0, 0), (-.095, .20), (.095, -.20)):
            tube(bm, [(x * .6, .262 - abs(x) * .3, .395), (x * .85, .20 - abs(x) * .2, .455), (x, .06, .495)], [.010, .030, .018], 6)
        for s in (-1, 1):
            for z in (.25, .17):
                tube(bm, [(s * .345, .03, z), (s * .315, .13, z - .01), (s * .275, .20, z - .015)], [.022, .026, .006], 6)

    def ink(bm):
        for s in (-1, 1):
            tube(bm, [(0, .337, .128), (.045 * s, .338, .104), (.090 * s, .325, .116)], .0085, 5)
            for k in (-1, 0, 1):
                tube(bm, [(.12 * s, .315, .145 + .016 * k), (.34 * s, .33, .165 + .050 * k), (.50 * s, .28, .155 + .085 * k)], [.006, .0065, .003], 4)
            _blob(bm, (.142 * s, .228, .283), (.092, .050, .092), segs=18, rings=10)
    return _painted(name, [(m["fur"], fur), (m["pale"], pale), (m["pink"], lambda bm: (ear(bm, .66, .050), _blob(bm, (0, .345, .182), (.030, .018, .020), segs=10, rings=6))), (m["stripe"], stripes), (m["ink"], ink),
                           (m["eye"], lambda bm: [_blob(bm, (.142 * s, .243, .283), (.080, .046, .080), segs=18, rings=10) for s in (-1, 1)])], col)


def cat_pupil(name, col):
    """One pupil with its glint; origin at the centre of the eye, scaled across to open and close it."""
    m = _cat_mats()
    return _painted(name, [(m["ink"], lambda bm: _blob(bm, (0, .010, 0), (.052, .042, .064), segs=14, rings=8)), (m["white"], lambda bm: _blob(bm, (.020, .046, .026), (.016, .008, .016), segs=8, rings=6))], col)


def cat_lids(name, col):
    """Both eyes shut: shown for a blink."""
    m = _cat_mats()
    return _painted(name, [(m["fur"], lambda bm: [_blob(bm, (.142 * s, .240, .283), (.094, .056, .094), segs=16, rings=10) for s in (-1, 1)]), (m["ink"], lambda bm: [tube(bm, [(.142 * s - .07, .290, .270), (.142 * s, .300, .255), (.142 * s + .07, .285, .270)], .010, 5) for s in (-1, 1)])], col)


def cat_arm(name, col, part):
    """One bone along +Z from its joint: "upper" or "fore" (its paw at the end, pads towards -Y)."""
    m = _cat_mats(); L = CAT_ARM[0 if part == "upper" else 1]; r0, r1 = (.115, .092) if part == "upper" else (.092, .078)

    def fur(bm):
        _blob(bm, (0, 0, 0), (r0,) * 3); tube(bm, [(0, 0, 0), (0, 0, L * .5), (0, 0, L)], [r0, (r0 + r1) / 2, r1], 14); _blob(bm, (0, 0, L), (r1,) * 3)

    def stripes(bm):
        for z in (.30, .55, .78):
            r = r0 + (r1 - r0) * z; _ring(bm, r * .93, .018, Matrix.Translation((0, 0, L * z)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 18, 6)
    parts = [(m["fur"], fur), (m["stripe"], stripes)]
    if part == "fore":
        def paw(bm):
            _blob(bm, (0, 0, L + .055), (.115, .095, .105), segs=16, rings=10)
            for x in (-.070, 0, .070):
                _blob(bm, (x, .012, L + .135 - abs(x) * .35), (.043, .060, .045), segs=10, rings=7)
        parts += [(m["pale"], paw), (m["pink"], lambda bm: (_blob(bm, (0, -.075, L + .045), (.052, .030, .045), segs=10, rings=7), [_blob(bm, (x, -.055, L + .130 - abs(x) * .3), (.021, .018, .023), segs=8, rings=6) for x in (-.066, 0, .066)]))]
    return _painted(name, parts, col)


def cat_tail(name, col, k, n=6):
    """The tail, one pose of its slow swing (k of n)."""
    m = _cat_mats(); w = math.sin(2 * math.pi * k / n); pts = [(.0, -.48, .12), (.30 + .03 * w, -.62, .14), (.56 + .06 * w, -.56, .34), (.66 + .12 * w, -.48, .62), (.60 + .20 * w, -.44, .90), (.72 + .28 * w, -.42, 1.08)]
    return _painted(name, [(m["fur"], lambda bm: tube(bm, pts[:-1], [.085, .085, .08, .076, .07], 12)), (m["stripe"], lambda bm: (tube(bm, pts[-2:], [.071, .05], 12), _blob(bm, pts[-1], (.052,) * 3)))], col)


def gamepad(name, col):
    """0.62 wide; its buttons look along +Z, its far side along +Y."""
    grey, ink, red, cyan, gold = _mat("PadBody", "#5B3FD6", .5, 0, .18), _mat("PadCross", "#F4F4FF", .5, 0, .3), _mat("PadRed", "#FF3B4E", .3, 0, .6), _mat("PadCyan", "#10F0F0", .3, 0, .6), _mat("PadGold", "#FFD93B", .3, 0, .6)
    return _painted(name, [(grey, lambda bm: (_cube(bm, (.40, .24, .09), (0, 0, 0)), [_blob(bm, (.22 * s, -.03, 0), (.115, .165, .062), segs=16, rings=9) for s in (-1, 1)])),
                           (ink, lambda bm: (_cube(bm, (.13, .042, .03), (-.21, 0, .062)), _cube(bm, (.042, .13, .03), (-.21, 0, .062)), _cube(bm, (.10, .03, .02), (0, .0, .05)))),
                           (red, lambda bm: _blob(bm, (.265, .0, .062), (.032, .032, .022), segs=10, rings=6)), (cyan, lambda bm: _blob(bm, (.21, .055, .062), (.032, .032, .022), segs=10, rings=6)), (gold, lambda bm: _blob(bm, (.21, -.055, .062), (.032, .032, .022), segs=10, rings=6))], col)


# ------------------------------------------------------------------------- what the friends send: a portal, a rocket
def portal(name, col, hexstr):
    """A ring 2.9 m wide with a disc of spiral arms in it; the kart goes through along local Y. Origin at its centre."""
    rim, disc, arm = _mat(name + "Rim", hexstr, .3, 0, .55), _mat(name + "Disc", _tint(hexstr, -.72), .8, 0, .5), _mat(name + "Arm", _tint(hexstr, .35), .5, 0, .6)

    def arms(bm):
        for k in range(4):
            for y in (-.05, .05):
                tube(bm, [((.12 + 1.1 * t) * math.cos(1.57 * k + 2.6 * t), y, (.12 + 1.1 * t) * math.sin(1.57 * k + 2.6 * t)) for t in np.linspace(0, 1, 9)], .07, 6)
    return _painted(name, [(rim, lambda bm: _ring(bm, 1.38, .16, Matrix.Identity(4), 40, 10)), (disc, lambda bm: _ring(bm, .66, .64, Matrix.Diagonal((1, .05, 1, 1)), 40, 8)), (arm, arms)], col)


def rocket(name, col):
    """2.5 m long, nose towards +Y, origin in its middle; bolted to the side of a kart."""
    red, white, dark = _mat("RocketRed", "#E8333A", .4, .1, .16), _mat("RocketWhite", "#F4F4FF", .45, .1, .16), _mat("RocketDark", "#2A2A4A", .5, .4)
    lay = lambda y: (0, y, 0)                                                                  # noqa: E731
    R = (-math.pi / 2, 0, 0)

    def fins(bm):
        _cone(bm, .27, .02, .62, lay(1.14), R)
        for k in range(3):
            a = 2 * math.pi * k / 3 + math.pi / 2; _cube(bm, (.05, .52, .34), (.36 * math.cos(a), -.72, .36 * math.sin(a)), (0, math.pi / 2 - a, 0))
    return _painted(name, [(white, lambda bm: _cone(bm, .27, .27, 1.7, lay(0), R)), (red, fins), (dark, lambda bm: (_cone(bm, .30, .18, .32, lay(-.98), R), _cone(bm, .285, .285, .10, lay(.55), R), _cone(bm, .285, .285, .10, lay(-.40), R)))], col)


BUILDERS = {"portal": portal, "rocket": rocket, "bowling_ball": bowling_ball, "bin_body": bin_body, "bin_lid": bin_lid, "snake_block": snake_block, "snake_head": snake_head, "snake_jaw": snake_jaw, "piece": piece, "cat_body": cat_body, "cat_head": cat_head,
            "cat_pupil": cat_pupil, "cat_lids": cat_lids, "cat_arm": cat_arm, "cat_tail": cat_tail, "gamepad": gamepad}
