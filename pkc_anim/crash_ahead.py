"""Reel "Where do you go?": the kart in front spins before the hairpin. A inside, B outside, C straight at the crash. No official answer.
Method of pkc_anim/rain_line.py (chase, then one plate and one mask). Lines: pkc_trailer/crash_ahead.py.

    .venv/bin/python -I pkc_anim/crash_ahead.py [--times 0,3 | --part 0/2] [--threads 2] [--samples 10] [--out dir]"""
from __future__ import annotations
import math, os, random, sys
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import pass_choice as PC, rain_line as RL  # noqa: E402
from pkc_anim.pass_choice import ss  # noqa: E402

T_RISE, T_TOP = 1.3, 1.9; YOU_Y, FOE_Y = -13.5, -6.4                                # where both are when the world stops
PTS = {
    "A": [(5.7, -90), (5.7, -40), (5.6, -26), (5.0, -16), (3.9, -9), (3.65, -3), (3.6, 1), (2.2, 4.6), (-1.6, 7.0), (-5.8, 6.6), (-8.6, 2.6), (-9.4, -4), (-9.5, -45)],
    "B": [(7.9, -90), (7.9, -40), (8.0, -26), (8.7, -16), (9.8, -9), (9.9, -3), (9.3, 2.4), (6.8, 6.8), (2.0, 8.8), (-3.4, 7.8), (-7.0, 4.2), (-8.0, -3), (-8.1, -45)],
    "C": [(6.8, -90), (6.8, -40), (6.8, -16), (6.9, -9), (6.9, -4), (6.5, 1), (4.6, 5.0), (.8, 6.4), (-3.2, 5.2), (-5.6, 1.6), (-6.3, -4), (-6.5, -45)],
}
PC.LINES = {k: PC.spline(v) for k, v in PTS.items()}; PUFFS = []


def dist(t):
    d = T_TOP - T_RISE; u = min(max(t - T_RISE, 0), d); return min(t, T_RISE) + u - u * u / (2 * d) - T_RISE - d / 2          # seconds of race left, negative before the stop


def foe_at(q):
    """The spin: it slides from the inside to the outside of the track."""
    return 6.95 + .95 * math.tanh(q * 1.3) + .0, FOE_Y + 9.4 * q, 1.95 + 3.6 * q


def build():
    S = PC.build(); rnd = random.Random(8); m = PC.mat("smoke", "#C9CCD6", .9, emit=.12); mk = PC.mat("mark", "#0E1015", .5)
    for i in range(60):
        PUFFS.append((PC.cubes(f"puff{i}", [(0, 0, 0, 1, 1, 1, 0)], [m]), i / 60, rnd.choice((-1, 1)) * rnd.uniform(.9, 1.7), rnd.uniform(-.3, .3), rnd.uniform(.10, .24), rnd.uniform(0, 6)))
        PUFFS[-1][0].parent = S[3]
    P = np.array([foe_at(q)[:2] for q in np.linspace(-1.7, 0, 60)]); yaw = np.array([foe_at(q)[2] for q in np.linspace(-1.7, 0, 60)])
    for s in (-1, 1):                                                                                      # tyre marks that cross while it turns
        off = np.stack([np.cos(yaw) * .75 * s, np.sin(yaw) * .75 * s], 1); C = P + off; t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-6; n = np.stack([-t[:, 1], t[:, 0]], 1); PC.strip("marks", C + n * .11, C - n * .11, .008, [mk])
    return S


def pose(S, t):
    from pkc_render.kart_factory import place, pose_wheels
    sc, cam, you, foe, lines = S; q = dist(t); y = YOU_Y + 10.4 * q; up = ss((t - T_RISE) / (T_TOP - T_RISE)); sl = 1 - up; big = 1 + .45 * up; bump = .008 * math.sin(t * 61) * sl; fx, fy, yaw = foe_at(q)
    place(you, (6.8, y, abs(bump)), math.sin(t * 9) * .02 * sl, roll=bump); place(foe, (fx, fy, 0), yaw, roll=.05 * math.sin(q * 9)); pose_wheels(you, y, 0); pose_wheels(foe, 0, .5); you.scale = (big,) * 3; foe.scale = (1.3 + .15 * up,) * 3; bpy.context.view_layer.update()
    for o, ph, dx, dy, s, r in PUFFS:                                                                      # tyre smoke left along the slide
        age = ph * .6; px, py, _ = foe_at(q - age); k = s * (.6 + 1.3 * age) * min(1, (1 - ph) * 3) * (1 + .2 * up); o.matrix_world = Matrix.LocRotScale(Vector((px + dx * (.5 + age), py + dy - .2, .12 + .45 * age)), Euler((r + age, r, r * 2)), Vector((k, k, k)))
    c0, l0 = Vector((6.8 + .10 * math.sin(t * 2), y - 3.6 - .10 * t, 2.35)), Vector((6.8, y + 6, .8)); c1, l1 = Vector((5.0, -27, 33)), Vector((.4, -.2, 0)); cam.location = c0.lerp(c1, up) + Vector((0, 0, 5 * math.sin(math.pi * up))); look = l0.lerp(l1, up); cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 25 + 25 * up
    for k, obs in lines.items():
        P, s = PC.LINES[k]; n = P[:, 1].argmax(); at = lambda v: float(np.interp(v, P[:n, 1], s[:n]))         # noqa: E731
        for o in obs:
            o.hide_render = t >= T_TOP; o["head"], o["tail"], o["flow"], o["power"] = at(-10.0), at(y - 9) * sl, t * 4.0, 1.0; o.update_tag()
    bpy.context.view_layer.update(); W = lambda p: [round(v, 6) for v in (lambda q: (q.x, 1 - q.y, q.z))(world_to_camera_view(sc, cam, Vector(p)))]            # noqa: E731
    return {"t": t, "you": W((6.8, y, 1.2)), "foe": W((fx + 1.2, fy, 1.2)), "ground": [[p, W((*p, 0))[:2]] for p in ((-10, -10), (10, -10), (10, 9), (-10, 9))]}


if __name__ == "__main__":
    RL.main(build, pose, T_TOP, "renders/crash_ahead", -.05, (2, 3))
