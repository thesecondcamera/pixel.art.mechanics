"""How the drivers of "Race 4, part 1" stand, walk, whisper and look: joints of a body on foot and eyes under an open visor
(no Blender here; the meshes are pilot() and head() of pkc_render/plot_props.py).

A body is a row of 14 joints in its own frame (+Y in front, +X on its right, feet on z = 0): the mesh is skinned on them.
A head is a row of 5 numbers: gaze (x + right, z + up), lid (0 open .. 1 shut), scowl (0 .. 1), lower lid.
"""
from __future__ import annotations

import numpy as np

from pkc_anim.formation import obj
from pkc_anim.race2_part1 import Frame, euler, rot

NAMES = ("hip", "neck", "shr", "elr", "har", "shl", "ell", "hal", "thr", "knr", "for_", "thl", "knl", "fol")
J = {n: i for i, n in enumerate(NAMES)}
HEAD_Z = .20                                             # centre of the helmet above the neck
HEAD_K = 1.22                                            # a little larger than life: the eyes have to be seen


def _joint(a, b, pole, l1, l2):
    """Elbow or knee between a and b (m, 3), bent towards the pole."""
    d = b - a; D = np.maximum(np.linalg.norm(d, axis=1), 1e-6); d = d / D[:, None]; D = np.clip(D, .05, l1 + l2 - .004); x = (D * D + l1 * l1 - l2 * l2) / (2 * D); p = pole - d * (pole * d).sum(1)[:, None]; p = p / np.maximum(np.linalg.norm(p, axis=1, keepdims=True), 1e-9)
    return a + d * x[:, None] + p * np.sqrt(np.maximum(l1 * l1 - x * x, 0))[:, None], a + d * D[:, None]


def stand(u, F, name, gaze=(0.0, 0.0), lid=.18, scowl=0.0, low=0.0, look=(0.0, 0.0), lean=0.0, side=0.0, right=None, left=None, walk=None, crouch=0.0, twist=0.0, stride=.36, k=1.0):
    """Objects and shapes of the driver `name` (its props are body<name> and head<name>). F: the frame of the feet. right, left:
    hands, points of the frame (default: hanging). look: (yaw + left, pitch + up) of the head against the body. walk: phase, turns."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); vec = lambda p: np.broadcast_to(np.asarray(p, float), (m, 3)).copy()                # noqa: E731
    lean, side, crouch, twist = map(full, (lean, side, crouch, twist)); ph = full(0 if walk is None else walk) * 2 * np.pi; go = 0.0 if walk is None else 1.0; P = {}
    hip = np.stack([.05 * side + go * .018 * np.sin(ph), -.10 * lean, .93 - .40 * crouch - go * .03 * np.abs(np.sin(ph))], 1); up = np.stack([np.sin(.8 * side), np.sin(lean), np.cos(lean) * np.cos(.8 * side)], 1); P["hip"], P["neck"] = hip, hip + .50 * up; ct, st = np.cos(twist), np.sin(twist); rx = np.stack([ct, st, 0 * ct], 1); fy = np.stack([-st, ct, 0 * ct], 1)
    for c, sg, tgt in (("r", 1, right), ("l", -1, left)):
        a = P["neck"] - .06 * up + sg * .205 * rx; swing = -sg * go * .30 * np.sin(ph); h = a + np.stack([sg * .07 + 0 * swing, .06 + swing, -.52 + .10 * np.abs(swing)], 1) if tgt is None else vec(tgt); P["sh" + c] = a; P["el" + c], P["ha" + c] = _joint(a, h, -fy * .9 + sg * .45 * rx - .5 * up, .29, .27)
        t = hip + sg * .095 * rx + [0, 0, -.04]; q = ph + (0 if sg > 0 else np.pi); f = np.stack([sg * .115 + 0 * q, go * stride * np.sin(q), .075 + go * .12 * np.clip(np.cos(q), 0, 1)], 1); P["th" + c] = t; P["kn" + c], fo = _joint(t, f, fy + .12 * sg * rx, .44, .42); P["for_" if c == "r" else "fol"] = fo
    row = np.stack([P[n] for n in NAMES], 1).reshape(m, -1); N = Frame(F.at(P["neck"] + .10 * up), F.R @ rot(-.5 * lean + full(look[1]), .5 * side, .5 * twist + full(look[0])), F.k); H = Frame(N.at((0, .02, HEAD_Z - .10)), N.R, F.k * HEAD_K)
    out = {f"body{name}": F.put(), f"head{name}": H.put()}; eyes = face(m, gaze, lid, scowl, low); return out, {f"body{name}": row, f"head{name}": eyes}, H


def face(m, gaze=(0.0, 0.0), lid=.18, scowl=0.0, low=0.0):
    return np.stack([np.broadcast_to(np.asarray(a, float), (m,)) for a in (gaze[0], gaze[1], lid, scowl, low)], 1).copy()


def blink(u, at, d=.13):
    """1 while the eyes are shut, at the times `at`."""
    return sum(np.clip(1 - np.abs(u - t) / (d / 2), 0, 1) for t in at)


def kneel(u, F, name, gaze=(0.0, 0.0), lid=.12, scowl=0.0, low=0.0, look=(0.0, 0.0), lean=.35, right=None, left=None, hop=0.0, head=1.0):
    """Somebody who sits on their heels on the floor (a child who plays): objects, shapes and the frame of the head, as stand()."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); vec = lambda p: np.broadcast_to(np.asarray(p, float), (m, 3)).copy()                # noqa: E731
    lean, hop = full(lean), full(hop); hip = np.stack([0 * u, -.24 + 0 * u, .30 + hop], 1); up = np.stack([0 * u, np.sin(lean), np.cos(lean)], 1); P = {"hip": hip, "neck": hip + .50 * up}
    for c, sg, tgt in (("r", 1, right), ("l", -1, left)):
        a = P["neck"] - .06 * up + [sg * .205, 0, 0]; P["sh" + c] = a; P["el" + c], P["ha" + c] = _joint(a, vec((sg * .20, .16, .36)) if tgt is None else vec(tgt), vec((sg * .6, -.6, -.3)), .29, .27); t = hip + [sg * .095, 0, -.04]; P["th" + c] = t; k = vec((sg * .17, .15, .09)); P["kn" + c] = k; P["for_" if c == "r" else "fol"] = vec((sg * .15, -.27, .08))
    row = np.stack([P[n] for n in NAMES], 1).reshape(m, -1); N = Frame(F.at(P["neck"] + .10 * up), F.R @ rot(-.5 * lean + full(look[1]), 0 * u, full(look[0])), F.k); H = Frame(N.at((0, .02, HEAD_Z - .10)), N.R, F.k * HEAD_K * head); return {f"body{name}": F.put(), f"head{name}": H.put()}, {f"body{name}": row, f"head{name}": face(m, gaze, lid, scowl, low)}, H


def flying(u, C, R, name, reach=1.0, kick=0.0, **kw):
    """Through the air head first, arms ahead (reach 1) or along the body (0). C: the middle of the body, R: its rotation (its +Z is the way it flies, +Y its chest)."""
    m = len(u); r = np.broadcast_to(np.asarray(reach, float), (m,))[:, None]; P = C - np.einsum("mij,j->mi", R, np.array([0, 0, .92])); hands = [np.array([sg * .27, .06, .92]) * (1 - r) + np.array([sg * .16, .10, 1.93]) * r for sg in (1, -1)]; return stand(u, Frame(P, R), name, right=hands[0], left=hands[1], walk=.10 * np.sin(6 * u) + kick, stride=.16, **kw)
