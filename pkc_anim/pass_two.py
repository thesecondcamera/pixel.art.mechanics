"""Reel "How do you pass both?": two rivals side by side before the hairpin. A inside, B between them, C outside. No official answer.
Method of pkc_anim/rain_line.py (chase, then one plate and one mask). Lines: pkc_trailer/pass_two.py.

    .venv/bin/python -I pkc_anim/pass_two.py [--times 0,3 | --part 0/2] [--threads 2] [--samples 10] [--out dir]"""
from __future__ import annotations
import math, os, random, sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC, rain_line as RL  # noqa: E402
from pkc_anim.pass_choice import ss  # noqa: E402

T_RISE, T_TOP = 1.5, 2.1; YOU_Y, FOE_Y = -14.0, -7.6                                 # where they are when the world stops
PTS = {
    "A": [(4.3, -90), (4.3, -40), (4.1, -26), (3.9, -16), (3.75, -9), (3.7, -3), (3.5, 1), (2.2, 4.4), (-1.6, 7.2), (-6.0, 6.8), (-9.0, 2.6), (-9.8, -4), (-9.9, -45)],
    "B": [(7.1, -90), (7.1, -40), (7.1, -16), (7.1, -9), (7.0, -4), (6.4, 1), (4.4, 4.8), (.8, 6.2), (-3.2, 5.0), (-5.6, 1.4), (-6.3, -4), (-6.5, -45)],
    "C": [(9.9, -90), (9.9, -40), (10.0, -26), (10.1, -16), (10.1, -9), (10.0, -3), (9.3, 2.6), (6.8, 7.0), (2.0, 9.4), (-2.6, 8.0), (-4.2, 4.0), (-4.5, -4), (-4.6, -45)],
}
PC.LINES = {k: PC.spline(v) for k, v in PTS.items()}


def dist(t):
    d = T_TOP - T_RISE; u = min(max(t - T_RISE, 0), d); return min(t, T_RISE) + u - u * u / (2 * d) - T_RISE - d / 2          # seconds of race left, negative before the stop


def foes_at(t, q):
    """Two rivals who fight side by side and lean on each other's line."""
    w = .22 * math.sin(t * 5.1); return (5.55 + w, FOE_Y + 9.6 * q + .35 * math.sin(t * 2.6), .10 * math.cos(t * 5.1)), (8.65 + .22 * math.sin(t * 4.3 + 1), FOE_Y + .9 + 9.6 * q, -.10 * math.cos(t * 4.3 + 1))


def build():
    from pkc_render.kart_factory import make_kart
    S = PC.build(); return (*S, make_kart(S[0], 3, "RIVAL", "yellow"))


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines, foe2 = S; q = dist(t); y = YOU_Y + 10.4 * q; up = ss((t - T_RISE) / (T_TOP - T_RISE)); sl = 1 - up; big = 1 + .40 * up; bump = .008 * math.sin(t * 61) * sl; P1, P2 = foes_at(t, q)
    place(you, (7.1, y, abs(bump)), math.sin(t * 9) * .02 * sl, roll=bump)
    for k, (x, fy, yaw) in ((foe, P1), (foe2, P2)):
        place(k, (x, fy, 0), -yaw * sl, roll=-bump); pose_wheels(k, fy, -yaw * 2 * sl); k.scale = (big,) * 3
    pose_wheels(you, y, 0); you.scale = (big,) * 3
    c0, l0 = Vector((7.1 + .10 * math.sin(t * 2), y - 3.6 - .10 * t, 2.35)), Vector((7.1, y + 6, .8)); c1, l1 = Vector((5.0, -27, 33)), Vector((.4, -.2, 0)); cam.location = c0.lerp(c1, up) + Vector((0, 0, 5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25 + 25 * up
    for k, obs in lines.items():
        P, s = PC.LINES[k]; n = P[:, 1].argmax(); at = lambda v: float(np.interp(v, P[:n, 1], s[:n]))         # noqa: E731
        for o in obs:
            o.hide_render = t >= T_TOP; o["head"], o["tail"], o["flow"], o["power"] = at(-10.0), at(y - 9) * sl, t * 4.0, 1.0; o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"t": t, "you": W((7.1, y, 1.2)), "foe": W((P1[0], P1[1], 1.2)), "foe2": W((P2[0], P2[1], 1.2)), "ground": [[p, W((*p, 0))[:2]] for p in ((-10, -10), (10, -10), (10, 9), (-10, 9))]}


if __name__ == "__main__":
    RL.main(build, pose, T_TOP, "renders/pass_two", -.05, (2, 3, 5))
