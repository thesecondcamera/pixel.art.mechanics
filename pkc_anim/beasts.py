"""The animals of "Race 3, part 2": a panther, monkeys, parrots, the bear of race 2 gone wild. Parts: pkc_render.jungle_props.

Every function takes the frame of the animal (pkc_anim.race2_part1.Frame, its scale k included) and a few targets in that
frame, and gives the rows of its parts. +Y is in front, +X on the right.
"""
from __future__ import annotations

import numpy as np

from pkc_anim import race2_part2 as R2
from pkc_anim.formation import obj
from pkc_anim.race2_part1 import Frame, aim, euler, rot
from pkc_anim.race2_part2 import _joint

SPEC = {**{f"p_{n}": ("panther", n) for n in ("body", "head", "jaw")}, **{f"p_{n}_{c}": ("panther", n) for n in ("fup", "flo", "hup", "hlo") for c in "rl"}, "p_tail": ("cord", 14, .055, False, "#3A3568"),
        **{f"b_{n}": ("wild_bear", n) for n in ("body", "head", "jaw")}, **{f"b_{n}_{c}": ("wild_bear", n) for n in ("upper", "fore", "thigh", "shin", "foot") for c in "rl"}}
FUR = {"m1": ("#9A5A2C", "#F4C48A"), "m2": ("#C8842E", "#FFE0B0")}
SPEC |= {f"{m}_{n}": ("monkey", n, *c) for m, c in FUR.items() for n in ("body", "head")} | {f"{m}_{n}_{c}": ("monkey", n, *q) for m, q in FUR.items() for n in ("arm", "hand", "leg", "foot") for c in "rl"} | {f"{m}_tail": ("cord", 12, .05, False, c[0]) for m, c in FUR.items()}
PLUMES = (("#E8333A", "#2F6BFF"), ("#2F8CFF", "#FFC83A"), ("#FF7A2A", "#2FCB5A"), ("#2FCB5A", "#E8333A"), ("#FF5FB2", "#22E4F0"))
SPEC |= {f"bird{i}_{n}": ("bird", n, *c) for i, c in enumerate(PLUMES) for n in ("body", "wing_r", "wing_l")}


def _col(*c):
    return np.stack(np.broadcast_arrays(*c), 1).astype(float)


def _bone(F, p, q):
    return obj(len(F.P), F.at(p), euler(F.R @ aim(q - p)), F.k)


def _rows(m, p):
    return np.broadcast_to(np.asarray(p, float), (m, 3))


def _cord(P):
    return np.stack(P, 1).reshape(len(P[0]), -1)


def panther(F, ph, stretch=1.0, head=(0.0, 0.0), jaw=0.0, reach=None):
    """ph: phase of the gallop (turns); stretch: size of its strides. reach 0..1: paws thrown forward, as in a leap. The ground is
    .74 k under the origin."""
    m = len(F.P); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); ph, st, re = full(ph), full(stretch), full(0 if reach is None else reach); a = 2 * np.pi * ph; O, S = {}, {}                      # noqa: E731
    H = Frame(F.at(np.stack([0 * a, 0 * a, .07 * st * np.sin(a)], 1)), F.R @ rot(.16 * st * np.cos(a), 0 * a, 0 * a), F.k); O["p_body"] = H.put(); N = Frame(H.at((0, .86, .24)), F.R @ rot(-.10 + full(head[1]), 0 * a, full(head[0])), F.k); O["p_head"] = N.put(); O["p_jaw"] = N.put((0, .16, -.06), (-.7 * full(jaw), 0, 0))
    inv = lambda p: np.einsum("mji,mj->mi", F.R, p - F.P) / F.k                                          # noqa: E731
    for c, sg in (("r", 1), ("l", -1)):
        for part, y, lead, bend in (("f", .55, .0 + .06 * sg, -1.0), ("h", -.60, .42 + .06 * sg, 1.0)):
            q = a + 2 * np.pi * lead; foot = np.stack([0 * a + sg * .15, y + .52 * st * np.cos(q), -.70 + .34 * st * np.clip(-np.sin(q), 0, 1)], 1); leap = np.stack([0 * a + sg * (.20 if part == "f" else .16), 0 * a + (y + .70 if part == "f" else y - .62), 0 * a + (.12 if part == "f" else -.38)], 1); foot = foot * (1 - re)[:, None] + leap * re[:, None]
            top = inv(H.at((sg * .15, y, -.02))); kn, an = _joint(top, foot, (0, bend, .1), *((.40, .42) if part == "f" else (.44, .46))); O[f"p_{part}up_{c}"], O[f"p_{part}lo_{c}"] = _bone(F, top, kn), _bone(F, kn, an)
    O["p_tail"] = obj(m, np.zeros((m, 3))); S["p_tail"] = _cord([H.at(_col(.22 * x * np.sin(a + 3 * x), -.82 - 1.15 * x + .1 * np.sin(2 * x), .12 + .10 * x + .55 * x * x + .12 * x * np.sin(a - 4 * x))) for x in np.linspace(0, 1, 14)]); return O, S, N


def monkey(n, F, hands, feet, head=(0.0, 0.0), lean=0.0, tail=0.0):
    """n: "m1" or "m2". F: at its hips. hands, feet: right and left targets; the reach of a limb is .60."""
    m = len(F.P); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); lean = full(lean); H = Frame(F.P, F.R @ rot(-lean, 0 * lean, 0 * lean), F.k); O = {f"{n}_body": H.put()}; N = Frame(H.at((0, .02, .39)), F.R @ rot(full(head[1]), 0 * lean, full(head[0])), F.k); O[f"{n}_head"] = N.put(); inv = lambda p: np.einsum("mji,mj->mi", F.R, p - F.P) / F.k                      # noqa: E731
    for (c, sg), h, f in zip((("r", 1), ("l", -1)), hands, feet):
        a = inv(H.at((sg * .165, 0, .33))); el, wr = _joint(a, _rows(m, h), (.7 * sg, -.6, -.4), .30, .30); O[f"{n}_arm_{c}"], O[f"{n}_hand_{c}"] = _bone(F, a, el), _bone(F, el, wr); a = np.broadcast_to([sg * .10, .0, -.03], (m, 3)); kn, an = _joint(a, _rows(m, f), (.7 * sg, .9, .3), .30, .30); O[f"{n}_leg_{c}"], O[f"{n}_foot_{c}"] = _bone(F, a, kn), _bone(F, kn, an)
    w = full(tail); O[f"{n}_tail"] = obj(m, np.zeros((m, 3))); return O, {f"{n}_tail": _cord([H.at(_col(.28 * x * np.sin(w + 4 * x), -.15 - .55 * x + .30 * x * x, -.02 + .75 * x * x + .12 * np.sin(w + 6 * x) * x)) for x in np.linspace(0, 1, 12)])}


def bird(i, F, flap):
    """flap: angle of the wings (rad, + = up)."""
    a = np.broadcast_to(np.asarray(flap, float), (len(F.P),)); return {f"bird{i}_body": F.put((0, 0, -.05 * 0)), f"bird{i}_wing_r": F.put((.09, .05, .06), (0 * a, -a, 0 * a)), f"bird{i}_wing_l": F.put((-.09, .05, .06), (0 * a, a, 0 * a))}


bear = R2.bear                                           # hips .84 standing, NECK .68 over them
