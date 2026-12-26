"""The war robot of "Race 3, part 1: the robot": its joints, how it walks, and how it unfolds out of a kart.

Parts: pkc_render.robot_props.BOT. Everything is solved per frame from a few numbers (hips, lean, twist) and four targets
(ankles, wrists), so that feet stay where they were put down. Metres, standing height 9.6.
"""
from __future__ import annotations

import numpy as np

from pkc_anim.formation import hump, obj, rows_at
from pkc_anim.motion import ease
from pkc_anim.race1_part2 import path
from pkc_anim.race2_part1 import Frame, euler, rot
from pkc_anim.race2_part2 import _joint
from pkc_anim.shots import track_frame
from pkc_anim.story import u_of

THIGH, SHIN, UPPER, FORE = 2.0, 2.2, 1.55, 1.75
ANKLE, STAND = .75, 4.72                                 # height of the ankle over the sole; of the hips, standing
HIP, WAIST, NECK, SHOULDER = (.85, 0, -.10), 1.35, (0, .05, 2.25), (1.92, 0, 1.65)
PARTS = ("pelvis", "waist", "chest", "head", "gun", "pod", "pack", *(f"{n}_{c}" for n in ("pauldron", "upper", "fore", "thigh", "shin", "foot", "claw", "fist") for c in "rl"))
SPEC = {f"bot_{p}": ("bot", p) for p in PARTS}


def props(look, line="#F4F4F0"):
    """The spec of its parts in the livery of a kart (garage look)."""
    c = lambda k, d: look.get(k) or d                                                               # noqa: E731
    liv = (c("base", "#E8333A"), c("lineColor", line), c("helmet", "#E0A82E"), c("helmetColor", "#2FCB5A"), c("rim", "#FFD93B"), c("tyre", "#2FCB5A"), c("glow", "#ffd11a"))
    return {n: (*s, *liv) for n, s in SPEC.items()}


def bone(a, b, front):
    """Rotations that turn +Z along b - a and +Y towards `front`."""
    z = b - a; z = z / np.linalg.norm(z, axis=1, keepdims=True); y = np.broadcast_to(np.asarray(front, float), z.shape); y = y - z * (y * z).sum(1)[:, None]; y = y / np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-9)
    return np.stack([np.cross(y, z), y, z], 2)


class Bot:
    """O: object rows; kart: rows of the kart in its chest; frames and points of use to the shots."""


def pose(F, u, pid, hips=STAND, lean=0.0, twist=0.0, sway=0.0, roll=0.0, feet=None, toes=(0.0, 0.0), hands=None, head=(0.0, 0.0), fists=(True, True), dist=None, aim_r=None, up=0.0):
    """F: the ground under it. feet: ankles (right, left) as world points; hands: wrists, points in the frame of the chest (or
    world points when `hands` holds arrays (m, 3) flagged by a third entry "world"); head: (yaw + left, pitch + up); aim_r: a world
    point at which the right forearm looks."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); z = 0 * full(0); B = Bot(); O = {}                # noqa: E731
    hips, lean, twist, sway, roll = map(full, (hips, lean, twist, sway, roll)); fwd, right, upv = F.R[:, :, 1], F.R[:, :, 0], F.R[:, :, 2]
    H = Frame(F.at(np.stack([sway, z, hips], 1)), F.R @ rot(-.30 * lean, roll, .35 * twist), F.k); W = Frame(H.P, F.R @ rot(-.75 * lean, .5 * roll, .6 * twist), F.k); C = Frame(W.at((0, 0, WAIST)), F.R @ rot(-lean, 0 * roll, twist), F.k)
    O["pelvis"], O["waist"], O["chest"] = H.put(), W.put(), C.put(); N = Frame(C.at(NECK), F.R @ rot(-.25 * lean + full(head[1]), z, .3 * twist + full(head[0])), F.k); O["head"] = N.put()
    O["gun"] = C.put((1.02, -.30, 2.18), (.85 * lean, 0, 0)); O["pod"] = C.put((-1.05, -.30, 2.12), (.85 * lean, 0, 0)); O["pack"] = C.put((0, -1.28, 1.35)); ends = {}
    for j, (c, sg) in enumerate((("r", 1), ("l", -1))):
        a = H.at(np.array(HIP) * [sg, 1, 1]); b = F.at((sg * 1.05, .05, ANKLE)) if feet is None else feet[j]; pole = fwd + .12 * sg * right; kn, an = _joint(a, b, pole, THIGH * F.k, SHIN * F.k)
        O[f"thigh_{c}"] = obj(m, a, euler(bone(a, kn, fwd + .3 * upv)), F.k); O[f"shin_{c}"] = obj(m, kn, euler(bone(kn, an, fwd + .3 * upv)), F.k); O[f"foot_{c}"] = obj(m, an, euler(F.R @ rot(full(toes[j]), z, z)), F.k); ends["foot_" + c] = an
        a = C.at(np.array(SHOULDER) * [sg, 1, 1])
        if hands is None:
            h = C.at((sg * 2.35, .75, -.75))
        elif len(hands) == 3:
            h = hands[j]
        else:
            h = C.at(hands[j])
        pole = -.75 * C.R[:, :, 1] - .35 * upv + .75 * sg * C.R[:, :, 0]; el, wr = _joint(a, h, pole, UPPER * F.k, FORE * F.k); front = -pole; O[f"pauldron_{c}"] = obj(m, a, euler(C.R @ rot(z, -sg * (.10 + .25 * np.clip((el - a) @ [0, 0, 1.0] / UPPER + .4, 0, 1)), z)), F.k)
        RF = bone(el, wr, front); O[f"upper_{c}"] = obj(m, a, euler(bone(a, el, front)), F.k); O[f"fore_{c}"] = obj(m, el, euler(RF), F.k); shut = np.broadcast_to(np.asarray(fists[j]), (m,)).astype(bool)
        O[f"fist_{c}"] = obj(m, wr, euler(RF), F.k, shut); O[f"claw_{c}"] = obj(m, wr, euler(RF), F.k, ~shut); ends["hand_" + c] = wr + .75 * F.k * RF[:, :, 2]; ends["mouth_" + c] = el + F.k * (RF @ np.array([0, .56, 1.9])); ends["dir_" + c] = RF[:, :, 2]
    P = C.at((0, .60, 1.02)); g = track_frame_z(F); yaw = np.unwrap(np.arctan2(-F.R[:, 0, 1], F.R[:, 1, 1])) + twist; K = rows_at(u, pid, np.column_stack([P[:, :2], g]), yaw, np.zeros(m) if dist is None else dist, pitch=-lean - .92, air=P[:, 2] - g - .25, buzz=False)
    B.O = {f"bot_{k}": v for k, v in O.items()}; B.kart = K; B.F, B.H, B.C, B.N = F, H, C, N; B.ends = ends; B.eyes = N.at((0, .6, .68)); B.pipes = [C.at((x * 1.05, -1.28 - .62, 1.35 + 1.55)) for x in (-.78, -.42, .42, .78)]
    return B


def track_frame_z(F):
    return F.P[:, 2].copy()


KART_K = 1.38                                            # size of the kart once it is the breastplate


def wear(m, k=1.0):
    """What the kart leaves off once it is in the chest: wheels and driver (its helmet is the head)."""
    on = np.broadcast_to(np.asarray(k, bool), (m,)); return {w: on for w in ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR", "driver", "helmet", "steer")}


def gait(u, T, S, half=1.05, lat=0.0, lift=.9, lag=1.0, width=None):
    """Steps: foot (right first) k comes down at time T[k] at the place S[k] (m along the track), stays until the other one is down
    and swings to its next place. Returns body s(u), ankles (right, left), pitch of the feet, phase, and the height the hips should have."""
    T, S = np.asarray(T, float), np.asarray(S, float); lat = np.broadcast_to(np.asarray(lat, float), u.shape); side = [0, 1]; body = path(u, T, S - lag); feet, toes = [], []; P = lambda s, l_, h: track_frame(s, l_, h)[0]                           # noqa: E731
    L = np.broadcast_to(np.asarray(0.0 if width is None else width, float), T.shape)
    for f in side:
        idx = np.arange(f, len(T), 2); s = np.full(len(u), S[idx[0]]); h = np.zeros(len(u)); t = np.zeros(len(u)); w = np.full(len(u), L[idx[0]]); 
        for a, b in zip(idx, idx[1:]):
            x = u_of(u, T[a + 1] if a + 1 < len(T) else T[a], T[b]); on = u >= T[a]; e = ease(x); s = np.where(on, S[a] + (S[b] - S[a]) * e, s); h = np.where(on, lift * hump(x) ** .8, h); t = np.where(on, -.55 * np.sin(np.pi * np.clip(x * 1.6, 0, 1)) + .30 * np.sin(np.pi * np.clip(x * 1.8 - .8, 0, 1)), t); w = np.where(on, L[a] + (L[b] - L[a]) * e, w)
        feet.append(P(s, lat + w + (half if f == 0 else -half), ANKLE + h)); toes.append(t)
    k = np.interp(u, T, np.arange(len(T))); return body, feet, toes, k


ORDER = {"thigh": 0, "shin": 0, "foot": 0, "pelvis": 0, "waist": 1, "upper": 1, "fore": 1, "claw": 1, "fist": 1, "pauldron": 2, "chest": 2, "pack": 2, "gun": 3, "pod": 3, "head": 4}


def unfold(O, u, core, clanks, seed=8):
    """The parts come out of the point `core` (m, 3): small and folded, out sideways, two quarter turns, then into place with a jolt.
    clanks: when each group (ORDER) locks."""
    from scipy.spatial.transform import Rotation as Q
    rng = np.random.default_rng(seed); out, scale = {}, {}
    for n, r in O.items():
        p = n[4:].split("_"); g = ORDER[p[0]]; sg = {"r": 1, "l": -1}.get(p[1] if len(p) > 1 else "", 0); D = .95; lag = {"thigh": -.30, "shin": -.15, "upper": -.25, "fore": -.10}.get(p[0], 0.0); t1 = clanks[g] + lag * .6; x = u_of(u, t1 - D, t1); a, b, c = ease(np.clip(x / .40, 0, 1), "out"), ease(np.clip((x - .30) / .35, 0, 1)), ease(np.clip((x - .62) / .38, 0, 1), "in"); q = r.copy(); jolt = np.exp(-np.clip(u - t1, 0, None) / .09) * np.sin(40 * np.clip(u - t1, 0, None)) * (u > t1)
        side = np.array([sg * rng.uniform(1.0, 1.8) if sg else rng.uniform(-.6, .6), rng.uniform(.4, 1.4), rng.uniform(.2, 1.0)]); way = core + a[:, None] * side; mid = way * (1 - .55 * b)[:, None] + r[:, :3] * (.55 * b)[:, None]; q[:, :3] = mid * (1 - c)[:, None] + r[:, :3] * c[:, None] + np.outer(.10 * jolt, [0, 0, 1])
        R = Q.from_euler("xyz", r[:, 3:6]); turn = Q.from_euler("xyz", np.column_stack([np.pi * rng.choice([-1, 1]) * (1 - b), np.pi / 2 * (sg or 1) * (1 - c), np.pi / 2 * rng.choice([-1, 1]) * (1 - a)])); q[:, 3:6] = (R * turn).as_euler("xyz"); q[:, 7] = r[:, 7] * (x > 0); out[n] = q; k = .16 + .34 * a + .30 * b + .20 * c + .05 * jolt; scale[n] = np.stack([k] * 3, 1)
    return out, scale
