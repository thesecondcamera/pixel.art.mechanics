"""Reel "How do you pass all three?": three rivals in a staggered row before the hairpin. A inside, B weaves through, C outside. No official answer.
Method of pkc_anim/rain_line.py (chase, then one plate and one mask). Lines: pkc_trailer/pass_three.py.

    .venv/bin/python -I pkc_anim/pass_three.py [--times 0,3 | --part 0/2] [--threads 2] [--samples 10] [--out dir]"""
from __future__ import annotations
import math, os, random, sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC, rain_line as RL  # noqa: E402
from pkc_anim.pass_choice import ss  # noqa: E402

T_RISE, T_TOP = 1.5, 2.1; YOU_Y = -15.6                                 # where they are when the world stops
PTS = {
    "A": [(4.3, -90), (4.3, -40), (4.0, -26), (3.7, -16), (3.55, -9), (3.5, -3), (3.3, 1), (2.1, 4.3), (-1.6, 7.2), (-6.0, 6.8), (-9.0, 2.6), (-9.8, -4), (-9.9, -45)],
    "B": [(7.1, -90), (7.1, -40), (7.1, -16), (7.5, -12), (7.75, -9.9), (7.1, -7.8), (6.45, -5.6), (7.1, -3.5), (7.75, -1.4), (7.0, 1.6), (4.6, 4.9), (.8, 6.2), (-3.2, 5.0), (-5.6, 1.4), (-6.3, -4), (-6.5, -45)],
    "C": [(9.9, -90), (9.9, -40), (10.1, -26), (10.3, -16), (10.35, -9), (10.3, -3), (9.5, 2.6), (6.9, 7.1), (2.0, 9.4), (-2.6, 8.0), (-4.2, 4.0), (-4.5, -4), (-4.6, -45)],
}
PC.LINES = {k: PC.spline(v) for k, v in PTS.items()}


def dist(t):
    d = T_TOP - T_RISE; u = min(max(t - T_RISE, 0), d); return min(t, T_RISE) + u - u * u / (2 * d) - T_RISE - d / 2          # seconds of race left, negative before the stop


ROW = ((5.5, -9.9, 5.1, 0), (8.65, -5.6, 4.3, 1), (5.55, -1.4, 4.7, 2))                                          # where the three stop: left, right, left, so B has to weave


def foes_at(t, q):
    """Three rivals one after the other, each on its own side, leaning on each other's line."""
    return [(x + .2 * math.sin(t * w + p), y + 9.6 * q + .3 * math.sin(t * 2.6 + p), .09 * math.cos(t * w + p)) for x, y, w, p in ROW]


def build():
    from pkc_render.kart_factory import make_kart
    S = PC.build(); return (*S, make_kart(S[0], 3, "RIVAL", "yellow"), make_kart(S[0], 4, "RIVAL", "white"))


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines, foe2, foe3 = S; q = dist(t); y = YOU_Y + 10.4 * q; up = ss((t - T_RISE) / (T_TOP - T_RISE)); sl = 1 - up; big = 1 + .40 * up; bump = .008 * math.sin(t * 61) * sl; P = foes_at(t, q)
    place(you, (7.1, y, abs(bump)), math.sin(t * 9) * .02 * sl, roll=bump)
    for k, (x, fy, yaw) in zip((foe, foe2, foe3), P):
        place(k, (x, fy, 0), -yaw * sl, roll=-bump); pose_wheels(k, fy, -yaw * 2 * sl); k.scale = (big,) * 3
    pose_wheels(you, y, 0); you.scale = (big,) * 3
    c0, l0 = Vector((7.1 + .10 * math.sin(t * 2), y - 3.6 - .10 * t, 2.35)), Vector((7.1, y + 6, .8)); c1, l1 = Vector((5.0, -27, 33)), Vector((.4, -.2, 0)); cam.location = c0.lerp(c1, up) + Vector((0, 0, 5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25 + 25 * up
    for k, obs in lines.items():
        L, s = PC.LINES[k]; n = L[:, 1].argmax(); at = lambda v: float(np.interp(v, L[:n, 1], s[:n]))         # noqa: E731
        for o in obs:
            o.hide_render = t >= T_TOP; o["head"], o["tail"], o["flow"], o["power"] = at(-10.0), at(y - 9) * sl, t * 4.0, 1.0; o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"t": t, "you": W((7.1, y, 1.2)), "foe": W((P[0][0], P[0][1], 1.2)), "ground": [[p, W((*p, 0))[:2]] for p in ((-10, -10), (10, -10), (10, 9), (-10, 9))]}


if __name__ == "__main__":
    RL.main(build, pose, T_TOP, "renders/pass_three", -.05, (2, 3, 5, 6))
