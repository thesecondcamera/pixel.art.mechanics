"""Reel "How do you defend?": the hairpin of pkc_anim/pass_choice.py seen from behind the rival. A block the inside, B racing line, C let them dive, cut back.
Same method as pkc_anim/rain_line.py: the chase is rendered, then one plate and the mask of the karts. Lines: pkc_trailer/defend.py.

    .venv/bin/python -I pkc_anim/defend.py [--times 0,3 | --part 0/2] [--threads 2] [--samples 10] [--out dir]"""
from __future__ import annotations
import math, os, sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC, rain_line as RL  # noqa: E402
from pkc_anim.pass_choice import ss  # noqa: E402

T_RISE, T_TOP = 2.05, 2.75
PTS = {
    "A": [(5.6, -90), (5.6, -40), (5.5, -30), (5.0, -22), (4.1, -14), (3.7, -6), (3.6, 0), (2.4, 4.0), (-1.2, 7.2), (-5.6, 7.4), (-8.8, 3.6), (-9.9, -3), (-10.0, -10), (-10.0, -45)],
    "B": [(6.8, -90), (6.8, -34), (7.2, -26), (8.2, -14), (7.5, -3.5), (4.9, 3.2), (0, 4.6), (-4.7, 3.4), (-7.3, -3.0), (-8.1, -14), (-8.1, -45)],
    "C": [(8.0, -90), (8.0, -40), (8.0, -30), (8.6, -23), (10.0, -14), (10.1, -5), (9.6, 2.0), (7.0, 6.9), (2.6, 7.9), (-1.6, 6.0), (-3.7, 2.0), (-4.2, -4), (-4.6, -12), (-4.8, -45)],
}
PC.LINES = {k: PC.spline(v) for k, v in PTS.items()}
START = -10.6 - 9.6 * T_RISE - 9.6 * (T_TOP - T_RISE) / 2


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines = S; d = T_TOP - T_RISE; u = min(max(t - T_RISE, 0), d); y = START + 9.6 * min(t, T_RISE) + 9.6 * u - 9.6 * u * u / (2 * d); up = ss((t - T_RISE) / d); sl = 1 - up; big = 1 + .45 * up; bump = .008 * math.sin(t * 61) * sl
    w = math.sin(t * 4.2 + .4); fx = 6.8 + .62 * w * sl - .75 * up; fy = y - 2.35 - .85 * up + .15 * math.sin(t * 3); fw = -.10 * math.cos(t * 4.2 + .4) * sl                      # the rival looks left, looks right
    place(you, (6.8, y, abs(bump)), math.sin(t * 5.3) * .012 * sl, roll=bump); place(foe, (fx, fy, 0), fw, roll=-bump - .05 * w * sl); pose_wheels(you, y, 0); pose_wheels(foe, fy, fw * 2); you.scale = foe.scale = (big,) * 3
    c0, l0 = Vector((5.95 + .10 * math.sin(t * 2), y - 5.0 - .12 * t, 1.95)), Vector((6.6, y + 5, .75)); c1, l1 = Vector((5.0, -27, 33)), Vector((.4, -.2, 0)); cam.location = c0.lerp(c1, up) + Vector((0, 0, 5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 26 + 24 * up
    for k, obs in lines.items():
        P, s = PC.LINES[k]; n = P[:, 1].argmax(); at = lambda v: float(np.interp(v, P[:n, 1], s[:n]))         # noqa: E731
        for o in obs:
            o.hide_render = t >= T_TOP; o["head"], o["tail"], o["flow"], o["power"] = at(-10.0), at(y - .6) * sl, t * 4.0, 1.0; o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"t": t, "you": W((6.8, y + 3.1, 0)), "foe": W((fx, fy, 1.2)), "ground": [[p, W((*p, 0))[:2]] for p in ((-10, -10), (10, -10), (10, 9), (-10, 9))]}


if __name__ == "__main__":
    RL.main(PC.build, pose, T_TOP, "renders/defend", -.05, (2, 3))
