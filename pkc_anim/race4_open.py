"""Plans of the reel "Race 4: entries open" (config/race4_open.yaml): the maker of the game, almost last on their own board,
bolts a rocket and two turbojets onto their kart and does a lap of two seconds through the infield. Then the entries, the gold
name and the gold star of who wins.

Real time, no slow motion: the clock of the lap is the clock of the video. The start line of the reel is L0.
"""
from __future__ import annotations
import json
import math
import os

import numpy as np
import soundfile as sf
import yaml
from scipy.interpolate import PchipInterpolator

from pkc_anim import fx
from pkc_anim.formation import _at, _burst, _trail, chase_offset, drive, everywhere, heading_at, hump, look, obj, rotz, rows_at, tp_arr, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading
from pkc_anim.race1 import SPARK, _smoke, blend, xyz
from pkc_anim.race1_part2 import path
from pkc_anim.race2_open import pop, _ring
from pkc_anim.race2_part1 import rot
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame
from pkc_anim.story import fall, grid_slot, idle, look_around, slot_pose, squash_scale, static_rows, tp, u_of
from pkc_look import garage

STAR_AT, STAR_TILT = (0, .632, .418), .59                 # on the nose, as in pkc_render.dev_props
DEV, YOU, WON = 100, 101, 102                              # the page's own kart; the viewer's, before and after the win


def load_cfg():
    with open(os.path.join(ROOT, "config/race4_open.yaml")) as f:
        cfg = yaml.safe_load(f)
    S = cfg["shots"]; ends = [s["t0"] for s in S[1:]] + [cfg["duration"]]
    for s, b in zip(S, ends):
        s["t1"] = b
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["path"] = os.path.join(d, ln["file"] + ".wav"); ln["t1"] = ln["t"] + (sf.info(ln["path"]).duration - .08) / ln.get("tempo", 1.0)
    cfg["drivers"] = garage.use(cfg["grid"]); cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
    with open(os.path.join(ROOT, cfg["board"])) as f:
        cfg["times"] = json.load(f)
    return cfg


CFG = load_cfg()
EV, DRIVERS = CFG["events"], CFG["drivers"]
SHOT = {s["name"]: s for s in CFG["shots"]}
RIVALS = [p for p, _ in sorted(((k, next(i for i, (n, _) in enumerate(CFG["times"]) if n == u)) for k, (u, _) in DRIVERS.items() if k < DEV), key=lambda x: x[1])]          # the fastest first
L0 = LAP - 6.0                                             # the line
S1, LAT1 = grid_slot(0)                                    # the box of the maker's kart
SLOTS = 22
PROPS = {"rocket": ("rocket",), "jet_l": ("turbojet", -1), "jet_r": ("turbojet", 1), "fan_l": ("fan",), "fan_r": ("fan",), "fire_r": ("plume", 2.1, .24), "fire_a": ("plume", 1.6, .19), "fire_b": ("plume", 1.6, .19),
         "scorch": ("scorch", 60.0), "finish": ("finish", 7.2), "star": ("star", 4), "glow": ("glow_lamp", "#FF8A2A"), "glow2": ("glow_lamp", "#FFC060"), **{f"pad{k}": ("pad",) for k in range(SLOTS)}}
ROCKET_AT, JET_AT = np.array([0, -.62, 1.27]), np.array([.98, -.10, .40])          # on the chassis
NOZZLE = {"fire_r": ROCKET_AT + [0, -.96, -.10], "fire_a": JET_AT * [-1, 1, 1] + [0, -.62, 0], "fire_b": JET_AT + [0, -.62, 0]}


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"]); return f, t, t - SHOT[name]["t0"]


def au(name, ev, k=None):
    return (EV[ev] if k is None else EV[ev][k]) - SHOT[name]["t0"]


after = lambda u, x: np.clip(u - x, 0, None)                                                                # noqa: E731
sun = lambda s, side=40, el=14: sun_rel(heading_at(s), side, el)                                            # noqa: E731


def make(name, f, t, karts, cam, shakes=(), vis=None, preset=None, objects=None, bank=0.0, jitter=0.0, **props):
    r = impact_shake(t - t[0], shakes, seed=sum(map(ord, name))); u = t - t[0]; r[:, 2] += bank; r[:, 0] += jitter * np.sin(2 * np.pi * 13 * u); r[:, 1] += jitter * np.sin(2 * np.pi * 17 * u + 1)
    O = {"finish": line(len(f))} if name[0] not in "pg" else {}; O.update(objects or {})
    return Plan(name, f, t, karts, everywhere(karts, vis), cam, r, preset=preset or sun(S1), props=dict(objects=O, **props))


def line(m):
    P, H, _ = track_frame(L0); return obj(m, P[0], (0, 0, float(yaw_from_heading(H[0, 0], H[0, 1]))))


# ------------------------------------------------------------------------------------------- the machine
class Body:
    """The frame of a kart's chassis along the shot, for what is bolted on."""

    def __init__(self, r):
        self.P = r[:, :3] + np.stack([0 * r[:, 0], 0 * r[:, 0], r[:, 4]], 1); self.R = rot(r[:, 5], r[:, 6], r[:, 3]); self.e = (r[:, 5], r[:, 6], r[:, 3])

    def at(self, q):
        return self.P + np.einsum("mij,mj->mi", self.R, np.broadcast_to(np.asarray(q, float), self.P.shape))


def gear(r, u, rocket=True, jets=True, power=None, spin=None):
    """Rocket, jets and flames on the kart rows r. power: length of the flames, 0..1+ (m,)."""
    m = len(u); B = Body(r); p, q, y = B.e; O, S = {}, {}; on = lambda v: np.broadcast_to(np.asarray(v, bool), (m,))                                # noqa: E731
    O["rocket"] = obj(m, B.at(ROCKET_AT), (p + .06, q, y), 1.0, on(rocket)); w = 30 * u if spin is None else spin
    for n, sg in (("l", -1), ("r", 1)):
        a = JET_AT * [sg, 1, 1]; O["jet_" + n] = obj(m, B.at(a), (p, q, y), 1.0, on(jets)); O["fan_" + n] = obj(m, B.at(a + [0, .36, 0]), (p, q + sg * w, y), 1.0, on(jets))
    if power is not None:
        k = np.broadcast_to(np.asarray(power, float), (m,))
        for i, (n, a) in enumerate(NOZZLE.items()):
            fl = k * (1 + .16 * np.sin(57 * u + 2 * i) + .10 * np.sin(91 * u + i)); O[n] = obj(m, B.at(a), (p + (.06 if i == 0 else 0), q, y), 1.0, k > .02); S[n] = np.stack([.75 + .35 * np.minimum(k, 1), np.maximum(fl, .02), .75 + .35 * np.minimum(k, 1)], 1)
        e = 260.0 * k * (1 + .3 * np.sin(43 * u)); L = B.at([0, -1.9, .75]); beam = np.concatenate([L, e[:, None]], 1); return O, dict(object_scale=S, beam_light=beam)
    return O, {}


def others(u, t, jump=None, blown=None, slots=range(1, 21), stare=None):
    """The drivers of the board in their boxes. jump: the time at which the ground throws them up; blown: how far a blast pushes them back (m,)."""
    K, helm = {}, {}
    for k, pid in zip(slots, RIVALS):
        p, yw = slot_pose(k); r = static_rows(len(u), p, yw); r[:, 4] = 1.5 * idle(t, pid)
        if jump is not None:
            x = after(u, jump + .018 * k); T = .42 - .008 * k; r[:, 4] += (.62 - .018 * k) * hump(x / T) + .10 * hump((x - T) / .16); r[:, 6] += (.22 if k % 2 else -.20) * hump(x / T); r[:, 5] += .16 * np.sin(2 * np.pi * np.clip(x / T, 0, 1))
        if blown is not None:
            d = np.asarray(blown) * (1.0 / (1 + .16 * k)); q = drive(u, pid, grid_slot(k)[0] - d, np.full(len(u), grid_slot(k)[1]), pitch=.05 * np.minimum(d, 1) * np.abs(np.sin(31 * u + k)), spin=(.9 if k % 2 else -.8) * (1 - np.exp(-d / 6)))
            r = q
        K[pid] = r; helm[pid] = look_around(t, pid, .5) if stare is None else stare(k, p, yw)
    return K, helm


def parked(u, t, amp=1.0, slot=0):
    p, yw = slot_pose(slot); r = static_rows(len(u), p, yw); r[:, 4] = amp * idle(t, DEV); return r


def around(yaw, dist, side_deg, up):
    """Offset from a kart: side_deg 0 = straight in front of it, 90 = on its right."""
    a = np.radians(side_deg); d = np.stack(np.broadcast_arrays(np.sin(a) * dist, np.cos(a) * dist, up), -1); return d @ rotz(yaw).T


# ============================================================================================ enough
def enough_plan():
    """Nose to nose with the helmet; the kart comes down so hard that the whole grid jumps."""
    f, t, u = shot_frames("e_enough"); a, b = au("e_enough", "scream"), au("e_enough", "slam"); r = parked(u, t, 4.0); y = r[0, 3]; x = u_of(u, a, b); r[:, 4] += .42 * hump(x) + .07 * hump((u - b) / .16); r[:, 5] += -.20 * np.sin(np.pi * x) * (x < 1); sq = .30 * np.exp(-after(u, b) / .07) * (u >= b)
    K, helm = others(u, t, b); K[DEV] = r; rage = .22 * np.sin(2 * np.pi * 9 * u) * (u > a) * np.exp(-after(u, .75) / .3); helm[DEV] = rage; w = ease(u_of(u, .16, .62), "out"); p = r[0, :3]
    c = p + around(y, 1.55 + 3.3 * w, 10 + 14 * w, .98 - .28 * w); tgt = p + np.stack([0 * u, 0 * u, .86 - .10 * w + .5 * r[:, 4]], 1)
    return make("e_enough", f, t, K, look(c, tgt, 25.0), [(a, .020, .15), (b, .060, .20)], preset=sun(S1, 45, 13), bank=.10 * (1 - w), kart_scale={DEV: squash_scale(sq)}, helmet_yaw=helm, fill_light=np.full(len(u), .25))


PASS_S = 4560.0


def pass_plan():
    """The maker drives as fast as they can. Everybody else comes past, on the left, on the right."""
    f, t, u = shot_frames("p_pass"); v, w_ = 13.0, 27.0; run = PASS_S + v * u; K = {DEV: drive(u, DEV, run, .35 * np.sin(1.9 * u), spin=.05 * np.sin(7 * u))}; helm = {DEV: 0 * u}
    for i, pid in enumerate(RIVALS[:18]):
        x = .15 + .30 * i; sg = 1 if i % 2 else -1; lat = sg * (1.75 + .5 * (i % 3) / 2); K[pid] = drive(u, pid, run - 1.0 + (w_ - v) * (u - x), lat + weave(u, pid, .12)); helm[DEV] += sg * .8 * hump((u - x + .06) / .30)
    c = tp_arr(run + 4.3 - .5 * ease(u / u[-1]), -.5 + .7 * np.sin(.6 * u), 1.55); tgt = tp_arr(run + .2, .1, 1.35)
    return make("p_pass", f, t, K, look(c, tgt, 22.0), [(.15 + .30 * i, .006, .08) for i in range(18)], vis={p: (np.linalg.norm(r[:, :2] - c[:, :2], axis=1) > .9) for p, r in K.items()}, preset=sun(PASS_S, 40, 13), helmet_yaw=helm)


def dev_plan():
    """The name first, from behind; then round to the visor, low, like a villain."""
    f, t, u = shot_frames("d_dev"); r = parked(u, t, 2.0); y = r[0, 3]; p = r[0, :3]; K, helm = others(u, t); K[DEV] = r; e = ease(u_of(u, .75, 2.35)); helm[DEV] = -.55 * hump(u_of(u, .5, 2.3)) + .10 * e
    c = p + around(y, 2.05 + .45 * hump(e) + .25 * e - .15 * ease(u_of(u, 0, .8)), 180 - 158 * e, .80 + .35 * hump(e) - .12 * e); tgt = p + np.stack([0 * u, 0 * u, .48 + .24 * e], 1)
    return make("d_dev", f, t, K, look(c, tgt, 25.0 + 3 * e), preset=sun(S1, 70, 12), bank=.07 * np.sin(1.5 * u), helmet_yaw=helm, fill_light=np.full(len(u), .3))


# ============================================================================================ the machine is built
def rocket_plan():
    """Everything is quiet. Then something comes down from the sky, and stays."""
    f, t, u = shot_frames("r_rocket"); m = len(u); h = au("r_rocket", "clang"); r = parked(u, t, 1.5); y = r[0, 3]; p = r[0, :3]; x = after(u, h); r[:, 4] += -.05 * np.exp(-x / .07) * (u >= h) + .16 * hump(x / .24) + .04 * hump((x - .24) / .14); r[:, 5] += .10 * np.exp(-x / .12) * np.sin(24 * x)
    K, helm = others(u, t); K[DEV] = r; helm[DEV] = .35 * np.sin(2.4 * u) * (1 - ease(u_of(u, h - .7, h - .45))); O, _ = gear(r, u, rocket=u >= h, jets=False)
    w = u_of(u, h - .95, h); B = Body(r); land = B.at(ROCKET_AT); far = np.array([*(rotz(y) @ np.array([2.0, -6.0, 0]))[:2], 21.0]); pos = land + far * (1 - w ** 1.15)[:, None]; q = O["rocket"]; fly = u < h; turn = ease(u_of(w, .72, 1.0))
    q[fly, :3] = pos[fly]; q[fly, 3] = (1.45 * (1 - turn) + .06)[fly]; q[fly, 4] = (9 * (1 - w) * (1 - turn))[fly]; q[fly, 7] = (w > 0)[fly]; up = ease(u_of(u, h - .98, h - .62)) * (1 - ease(u_of(u, h - .26, h + .02)))
    sway = ease(u / u[-1]); c = p + around(y, 3.3 - .3 * sway, 138 - 16 * sway, .75 + .30 * sway); tgt = blend(p + np.stack([0 * u, 0 * u, .85 + .15 * ease(u_of(u, h - .2, h))], 1), pos * .55 + (p + [0, 0, 1]) * .45, up)
    return make("r_rocket", f, t, K, look(c, tgt, 25.0), [(h, .055, .20)], preset=sun(S1, 60, 13), objects=O, helmet_yaw=helm, kart_scale={DEV: squash_scale(.28 * np.exp(-x / .06) * (u >= h) * np.cos(30 * x))}, fill_light=np.full(m, .3))


def jets_plan():
    """One from the left, one from the right: clack, clack."""
    f, t, u = shot_frames("j_jets"); m = len(u); A = [au("j_jets", "jets", k) for k in (0, 1)]; r = parked(u, t, 1.5); y = r[0, 3]; p = r[0, :3]
    for a, sg in zip(A, (1, -1)):
        x = after(u, a); k = np.exp(-x / .11) * (u >= a); r[:, 6] += sg * .13 * k * np.cos(20 * x); r[:, 4] += .07 * hump(x / .18); r[:, :3] += np.outer(.07 * sg * (1 - np.exp(-x / .04)) * np.exp(-x / .10) * (u >= a), rotz(y)[:, 0])
    K, helm = others(u, t); K[DEV] = r; helm[DEV] = .75 * hump((u - A[0] + .5) / .75) - .8 * hump((u - A[1] + .12) / .6); O, _ = gear(r, u, jets=True, spin=26 * after(u, A[1] + .1) ** 1.5); B = Body(r)
    for n, sg, a in (("l", -1, A[0]), ("r", 1, A[1])):
        w = u_of(u, a - .62, a); go = 1 - w ** 1.6; off = np.stack([sg * 8.5 * go, 3.2 * go, 2.6 * go + 1.1 * hump(w)], 1); base = JET_AT * [sg, 1, 1]
        for part, d in (("jet_", 0), ("fan_", .36)):
            q = O[part + n]; q[:, :3] = B.at(base + [0, d, 0] + off); q[:, 7] = w > 0; q[:, 4] += -sg * 7.0 * go
    e = ease(u / u[-1]); c = p + around(y, 3.7 - .5 * e, -8 + 14 * e, 1.05 - .25 * e); tgt = p + np.stack([0 * u, 0 * u, .72 + 0 * u], 1)
    return make("j_jets", f, t, K, look(c, tgt, 23.5), [(A[0], .035, .14), (A[1], .042, .16)], preset=sun(S1, 45, 13), objects=O, helmet_yaw=helm, bank=-.05 + .10 * e, fill_light=np.full(m, .3))


def fire_plan():
    """Behind the three nozzles. They cough, and then they do not cough any more."""
    f, t, u = shot_frames("f_fire"); m = len(u); g = au("f_fire", "ignite"); r = parked(u, t, 1.5); y = r[0, 3]; p = r[0, :3]; x = after(u, g); r[:, 4] += .012 * np.abs(np.sin(83 * u)) * (u >= g); r[:, 5] += -.03 * ease(x / .1)
    cough = .28 * hump((u - g + .62) / .12) + .34 * hump((u - g + .34) / .13); pw = np.where(u < g, cough, 1.25 * ease(x / .10, "out") + .55 * np.exp(-x / .12)); O, E = gear(r, u, power=pw, spin=8 * u + 60 * after(u, g - .5) ** 2); helm = {DEV: .5 * hump((u - .2) / .6)}
    K = {DEV: r}; back = ease(x / .30, "out"); e = ease(u_of(u, 0, g)); c = p + around(y, 3.7 - .5 * e + 1.7 * back + .4 * ease(x), 180 + 30 - 8 * e + 24 * back + 6 * ease(x), .95 - .2 * e + .1 * back); tgt = p + np.outer(.75 * back, -_H) + np.stack([0 * u, 0 * u, .85 + .1 * back], 1); O["glow"] = obj(m, Body(r).at([0, -1.5, .8]), vis=False)
    return make("f_fire", f, t, K, look(c, tgt, 23.0), [(g, .060, .22)], preset=sun(S1, 20, 11), objects=O, helmet_yaw=helm, jitter=.006 * (u >= g), bank=.06 * (1 - e), **E)


def want_plan():
    """From in front, on the ground: fire behind it, and behind the fire the whole grid is blown backwards."""
    f, t, u = shot_frames("w_want"); m = len(u); r = parked(u, t, 1.5); y = r[0, 3]; p = r[0, :3]; k = ease(u / 1.4); r[:, 4] += (.012 + .022 * k) * np.abs(np.sin(83 * u)); r[:, 6] += (.010 + .02 * k) * np.sin(71 * u); r[:, 7] = 60 * u ** 1.5
    K, helm = others(u, t, blown=9.0 * ease(u_of(u, .05, 1.6), "in") + 4.5 * u); K[DEV] = r; helm[DEV] = .05 * np.sin(60 * u); O, E = gear(r, u, power=1.2 + .5 * k)
    c = p + around(y, 3.6 - 1.25 * k, -17 + 9 * k, .42 + .12 * k); tgt = p + np.stack([0 * u, 0 * u, .78 + 0 * u], 1)
    return make("w_want", f, t, K, look(c, tgt, 23.0), [(.1, .02, .15)], preset=sun(S1, 25, 10), objects=O, helmet_yaw=helm, jitter=.003 + .007 * k, bank=-.09, fill_light=np.full(m, .35), **E)


# ============================================================================================ a lap of two seconds
_O, _H = track_frame(L0)[0][0], track_frame(L0)[1][0]; _R = -track_frame(L0)[2][0]
#            along the road, to the right of it (metres from the line)
WAY = np.array([[S1 - L0, LAT1], [18, 3.4], [58, 8], [92, 34], [100, 72], [72, 108], [18, 122], [-48, 120], [-104, 104], [-136, 66], [-128, 22], [-96, 2.0], [-60, 0], [-20, 0], [0, 0], [40, 0], [120, 0]], float)
_q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(WAY, axis=0), axis=1))]; _f = np.linspace(0, _q[-1], 6000); _xy = np.stack([PchipInterpolator(_q, WAY[:, k])(_f) for k in (0, 1)], 1)
_xy = np.stack([np.convolve(np.pad(_xy[:, k], 150, "edge"), np.ones(301) / 301, "valid") for k in (0, 1)], 1); _d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_xy, axis=0), axis=1))]
D_LINE = float(_d[np.flatnonzero((_xy[:, 0] >= 0) & (_d > .6 * _d[-1]))[0]])
_run = PchipInterpolator([-9, 0, .12, .30, .54, 1.52, 2.0, 2.35], [0, 0, 3.0, 24, 92, D_LINE - 78, D_LINE, D_LINE + 72])
GO = EV["go"]


def lap_xyz(t):
    d = _run(np.clip(np.asarray(t, float) - GO, -9, 2.35)); a = np.stack([np.interp(d, _d, _xy[:, k]) for k in (0, 1)], -1); return _O + a[..., :1] * _H + a[..., 1:] * _R, d


def lap_rows(u, t, pid=DEV):
    P, d = lap_xyz(t); Q, _ = lap_xyz(t + .02); w = Q - P; still = np.linalg.norm(w, axis=1) < 1e-3; w[still] = _H; yaw = yaw_from_heading(w[:, 0], w[:, 1]); r = rows_at(u, pid, P, np.unwrap(yaw), d); return r


def launch_plan():
    """Gone before the lens has understood. It leaves two burning lines, and they do not follow the road."""
    f, t, u = shot_frames("l_launch"); m = len(u); r = lap_rows(u, t); r[:, 5] += .16 * hump((u + .02) / .30); K = {DEV: r}; O, E = gear(r, u, power=np.full(m, 2.0)); p, yw = slot_pose(0); O["scorch"] = obj(m, p, (0, 0, yw)); d = np.clip(_run(t - GO), .3, 60) / 60
    E["object_scale"]["scorch"] = np.stack([0 * u + 1, d, 0 * u + 1], 1); c = tp_arr(S1 - 4.6 - .6 * u, LAT1 - 1.4, 1.75); a = r[:, :3] + [0, 0, .8]; near = tp_arr(np.full(m, S1 + 20.0), LAT1 + 1.0, .8); tgt = blend(a, near, .55 * ease(u / .4))
    return make("l_launch", f, t, K, look(c, tgt, 21.0), [(0, .05, .25)], preset=sun(S1, 20, 11), objects=O, jitter=.006, **E)


def air_plan():
    """From above: the road goes left. The line of fire does not care."""
    f, t, u = shot_frames("a_air"); r = lap_rows(u, t); O, E = gear(r, u, power=np.full(len(u), 2.0)); mid = _O + _H * -14 + _R * 56; e = ease(u / u[-1]); c = mid - np.outer(150 - 24 * e, _H) + np.outer(-20 + 30 * e, _R) + np.outer(250.0 - 24 * e, [0, 0, 1.0]); tgt = np.broadcast_to(mid, c.shape).copy()
    return make("a_air", f, t, {DEV: r}, look(c, tgt, 33.0), preset=(38.0, sun(S1, 20)[1], 9.0, .6), objects=O, bank=.05 - .12 * e, points={"me": r[:, :3] + [0, 0, 1.0]}, **E)


def fin_plan():
    """The others are still at the start. Something goes through them, and over the line."""
    f, t, u = shot_frames("z_fin"); m = len(u); r = lap_rows(u, t); l_ = au("z_fin", "line"); x = after(u, l_ - .10)

    def stare(k, p, yw):
        return (1 if k % 2 else -1) * .9 * np.sin(9 * after(u, l_ + .15)) * np.exp(-after(u, l_ + .15) / .5) + look_around(t, k, .2)
    K, helm = others(u, t, blown=3.0 + 1.6 * (1 - np.exp(-x / .3)), stare=stare)
    for k, pid in zip(range(1, 21), RIVALS):                                                   # the wind of it
        q = after(u, l_ - .02 - .012 * k); K[pid][:, 4] += .55 * hump(q / .5) / (1 + .1 * k); K[pid][:, 3] += (1 if k % 2 else -1) * 5.6 * ease(q / .85, "out") / (1 + .08 * k)
    K[DEV] = r; O, E = gear(r, u, power=np.full(m, 2.0)); w = ease(u_of(u, l_ + .02, l_ + .24)); c = tp_arr(np.full(m, L0 + 5.2), -1.75, .75 + .6 * w); tgt = tp_arr(np.full(m, L0 - 6.0), .3 - .2 * w, 1.6 - .4 * w)
    return make("z_fin", f, t, K, look(c, tgt, 20.0), [(l_ + .03, .080, .22)], vis={DEV: np.linalg.norm(r[:, :2] - c[:, :2], axis=1) > 1.6}, preset=sun(S1, 25, 11), objects=O, helmet_yaw=helm, jitter=.004 * (u < l_ + .3), **E)


def btw_plan():
    """Smoke, a small flame, a driver who has all the time in the world. One of the jets lets go."""
    f, t, u = shot_frames("t_btw"); m = len(u); s = 42.0; r = drive(u, DEV, np.full(m, s), np.full(m, .6)); r[:, 3] += .42; y = r[0, 3]; p = r[0, :3]; j = au("t_btw", "jet_off"); x = after(u, j); r[:, 6] += .05 * np.exp(-x / .1) * (u >= j) * np.cos(25 * x)
    O, E = gear(r, u, power=np.maximum(.22 - .3 * u, 0), spin=4 * u); drop = np.minimum(4.9 * x ** 2, .13)
    for part in ("jet_r", "fan_r"):
        O[part][:, 2] -= drop; O[part][:, 4] += .35 * ease(x / .16); O[part][:, 3] += .10 * ease(x / .16)
    e = ease(u / u[-1]); c = p + around(y, 3.1 - .35 * e, 24 - 8 * e, .92); tgt = p + np.stack([0 * u, 0 * u, .74 + 0 * u], 1); helm = {DEV: -.36 * ease(u_of(u, .12, .38)) + .3 * hump((u - j - .1) / .5)}
    return make("t_btw", f, t, {DEV: r}, look(c, tgt, 25.0), [(j + .16, .012, .1)], preset=sun(s, 45, 13), objects=O, helmet_yaw=helm, fill_light=np.full(m, .35), **E)


# ============================================================================================ race 4
def pads(m, on):
    out = {}
    for k, s in on.items():
        p, yw = slot_pose(k); s = np.broadcast_to(np.asarray(s, float), (m,)); out[f"pad{k}"] = obj(m, p, (0, 0, yw), np.maximum(s, .01), s > .02)
    return out


def open_plan():
    """The empty grid lights up, box after box. In the first one the maker's machine is already there."""
    f, t, u = shot_frames("o_open"); m = len(u); a = au("o_open", "open"); x = after(u, a); r = parked(u, t, 1.5); e = ease(u_of(u, 0, 1.1)); O, E = gear(r, u, power=.30 + .06 * np.sin(20 * u)); O.pop("finish", None)
    O.update(pads(m, {k: pop((x - .035 * k) / .20) * (x > .035 * k) for k in range(SLOTS)})); c = tp_arr(S1 + 8.5 - 3.9 * e, LAT1 - 1.9 + .5 * e, 2.6 - 1.05 * e); tgt = tp_arr(np.full(m, S1 - 3.0), LAT1 - .10 + 0 * u, 1.35 - .1 * e)
    p = make("o_open", f, t, {DEV: r}, look(c, tgt, 23.0), [(a, .022, .12)], preset=sun(S1, 40, 14), objects=O, helmet_yaw={DEV: .25 * np.sin(3 * u)}, **E); p.props["objects"].pop("finish"); return p


MY_SLOT = 3


def drop_plan():
    """The viewer's kart falls into its box."""
    f, t, u = shot_frames("o_drop"); m = len(u); td, tl = EV["kart_drop"], EV["kart_land"]; p, yw = slot_pose(MY_SLOT); h, sq, x = fall(t, td, tl); r = static_rows(m, p, yw); r[:, 3] += math.radians(8) * (1 - x) * (t < tl); r[:, 5] = math.radians(-10) * (1 - x) * (t < tl); r[:, 4] = h + 1.5 * idle(t, YOU) * (t > tl + .4)
    b = ease(u_of(t, tl - .15, tl + .55)); s, lat = grid_slot(MY_SLOT); push = ease(u_of(t, tl + .5, t[-1])); near = p + around(yw, 3.0 - .45 * push, -24 + 40 * push, .95 - .1 * push); wide = tp_arr(s + 6.8 - .8 * ease(u_of(t, t[0], td)), lat + 1.5, 1.5)
    c = blend(wide, near, b); tgt = p + np.stack([0 * u, 0 * u, .75 + .30 * np.minimum(h, 3.0) * (1 - b) + .25 * (1 - b)], 1); be = np.where(t < tl, 700 + 700 * x, 2600 * np.exp(-np.clip(t - tl, 0, None) / .18)); bl = np.concatenate([np.broadcast_to(p + [0, 0, 1.0], (m, 3)), be[:, None]], 1)
    q = make("o_drop", f, t, {YOU: r}, look(c, tgt, 25.0), [(tl - t[0], .035, .14)], vis={YOU: t >= td - .02}, kart_scale={YOU: squash_scale(sq)}, beam_light=bl, objects=pads(m, {k: 1.0 for k in range(SLOTS)}), preset=sun(S1, 40, 14), helmet_yaw={YOU: .5 * hump((t - tl - .3) / .8)}, points={"slot": np.broadcast_to(p, (m, 3))}); q.props["objects"].pop("finish"); return q


GOLD_S = 4300.0


def _mine(u, t, run, lat):
    """The viewer's kart: white name before the win, gold after it (two karts, one at a time)."""
    r = drive(u, YOU, run, lat, spin=.07 * np.sin(2.3 * u)); on = t >= EV["gold"]; return r, {YOU: r, WON: r.copy()}, {YOU: ~on, WON: on}


def name_plan():
    """Behind the kart, near its name, on the way to the line. White; then gold."""
    f, t, u = shot_frames("g_name"); m = len(u); g = au("g_name", "gold"); v = 22.0; run = GOLD_S + v * u; lat = .25 * np.sin(1.4 * u); r, K, vis = _mine(u, t, run, lat)
    for i, pid in enumerate(RIVALS[3:11]):
        gap = 5.5 + 3.6 * i - (1.5 + .10 * i) * 3.1 * u; sg = 1 if i % 2 else -1; K[pid] = drive(u, pid, run + gap, sg * (1.7 + .25 * (i % 3)) + weave(u, pid, .15))
    e = ease(u_of(u, .2, g - .2)); k = np.exp(-after(u, g) / .25) * (u >= g); c = tp_arr(run - 3.0 + .95 * e - .25 * k, .5 * lat + .55 * np.cos(.9 * u), 1.05 - .22 * e); tgt = tp_arr(run - .2, lat, .62)
    q = make("g_name", f, t, K, look(c, tgt, 25.0), [(g, .030, .15)], vis=vis | {p: np.linalg.norm(a[:, :2] - c[:, :2], axis=1) > 1.4 for p, a in K.items() if p < 100}, preset=sun(GOLD_S, 150, 16), fill_light=np.full(m, .35), beam_light=np.concatenate([c + (r[:, :3] - c) * .55 + [0, 0, .6], (900 * k)[:, None]], 1))
    return _star_hidden(q, np.zeros(m, bool))


def _star_hidden(p, on):
    p.props["hide_parts"] = {WON: {"star": ~on}}; return p


def star_plan():
    """The star comes in turning, sits down on the nose, and stays there."""
    f, t, u = shot_frames("g_star"); m = len(u); a = au("g_star", "star"); v = 20.0; run = GOLD_S + 110 + v * u; r = drive(u, WON, run, .15 * np.sin(1.2 * u)); x = after(u, a); r[:, 5] += -.05 * np.exp(-x / .1) * (u >= a) * np.cos(22 * x); y = r[:, 3]; B = Body(r); K = {WON: r}
    for i, pid in enumerate(RIVALS[:6]):
        K[pid] = drive(u, pid, run - 6.0 - 3.6 * i - .8 * u, (1.7 if i % 2 else -1.6) + weave(u, pid, .2))
    w = u_of(u, a - .60, a); go = 1 - ease(w, "in"); off = np.stack([-1.5 * go, 1.1 * go, 1.5 * go + .35 * hump(w)], 1); st = obj(m, B.at(np.asarray(STAR_AT) + off), (STAR_TILT * (1 - go) + 1.2 * go, 0 * u, y + np.pi + 11 * go), 1.0 + 1.6 * go, (w > 0) & (u < a))
    e, z = ease(u_of(u, 0, a)), ease(u_of(u, a + .55, u[-1])); c = r[:, :3] + np.stack([around(yy, dd, sd, uu) for yy, dd, sd, uu in zip(y, 3.2 - 1.15 * e + 1.1 * z, 34 - 18 * e - 22 * z, 1.25 + .05 * e - .15 * z)]); tgt = B.at([0, .40, 0]) + np.stack([0 * u, 0 * u, .48 + .30 * z], 1)
    return _star_hidden(make("g_star", f, t, K, look(c, tgt, 25.0), [(a, .030, .14)], preset=sun(GOLD_S + 110, 45, 15), objects={"star": st}, fill_light=np.full(m, .35)), u >= a)


def end_plan():
    """The maker, very pleased. Then the engines again, straight over the lens."""
    f, t, u = shot_frames("y_end"); m = len(u); g = au("y_end", "blast"); x = after(u, g); r = parked(u, t, 1.5); K, helm = others(u, t); d = 30.0 * x ** 1.7; q = drive(u, DEV, S1 + d, np.full(m, LAT1), pitch=.12 * hump(x / .5)); q[:, 4] += r[:, 4]; y = q[0, 3]; p = r[0, :3]; K[DEV] = q; O, E = gear(q, u, power=np.where(u < g, .24 + .05 * np.sin(19 * u) + .5 * hump((u - g + .35) / .2), 1.8), spin=6 * u + 80 * x)
    helm[DEV] = .30 * np.sin(1.7 * u) * (1 - ease(u_of(u, 1.6, 1.9))) - .22 * ease(u_of(u, 1.6, 1.9)); e = ease(u_of(u, 0, g)); c = p + around(y, 4.1 - 1.2 * e, 26 - 14 * e, .95 - .28 * e); tgt = p + np.stack([0 * u, 0 * u, .95 + .25 * ease(x / .3)], 1)
    return make("y_end", f, t, K, look(c, tgt, 23.0), [(g, .05, .25)], vis={DEV: np.linalg.norm(q[:, :2] - c[:, :2], axis=1) > 1.3}, preset=sun(S1, 45, 13), objects=O, helmet_yaw=helm, bank=.05 * np.sin(1.3 * u), fill_light=np.full(m, .3), **E)


PLANS = {"e_enough": enough_plan, "p_pass": pass_plan, "d_dev": dev_plan, "r_rocket": rocket_plan, "j_jets": jets_plan, "f_fire": fire_plan, "w_want": want_plan, "l_launch": launch_plan, "a_air": air_plan, "z_fin": fin_plan, "t_btw": btw_plan, "o_open": open_plan, "o_drop": drop_plan, "g_name": name_plan, "g_star": star_plan, "y_end": end_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


# ======================================================================================== particles
BIG = dict(drag=2.6, grav=-1.4, alpha=1.0)


def burning(rng, pts, t0s, end, every=.10, size=(.16, .30, .05, .10), n=1, life=(.35, .8), up=1.3):
    """Ground that burns: at every point flames again and again, from the time it was touched."""
    out = []
    for q, a in zip(pts, t0s):
        for t in np.arange(a + rng.uniform(0, every), end, every):
            out.append(fx.spawn(rng, n, q, [0, 0, up], t, life, size, "flame", spread=.10 * size[1] / .30, vspread=(.35, .35, .5), drag=1.2, grav=-.9, alpha=1.0))
    return out


def tracks(rng, end, d0, d1, step, **kw):
    """The two burning lines of the lap between the distances d0 and d1."""
    d = np.arange(d0, d1, step); tt = np.linspace(0, 2.35, 3000); when = np.interp(d, _run(tt), tt) + GO; P, _ = lap_xyz(when); out = []
    for sx in (-.51, .51):
        out += burning(rng, P + sx * _R + [0, 0, .08], when, end, **kw)
    return out


def engines(p, rng, t0, t1, k=1.0):
    out = []
    for a, r in (((0, -1.65, 1.15), 1.0), ((-.98, -.85, .40), .8), ((.98, -.85, .40), .8)):
        for kind, n in (("flame", 130), ("smoke", 34)):
            out.append(_trail(p, DEV, a, rng, n * k * r, kind, t0, t1, (.10, .18, .02, .05) if kind == "flame" else (.10, .2, .5, .9), (.12, .34) if kind == "flame" else (.5, 1.1), back=.25, up=.2, spread=.05, vs=(.9, 1.6, .5), drag=1.5, grav=-.8, alpha=1.0 if kind == "flame" else .7))
    return out


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; O = p.props["objects"]; back = -_H
    if n == "e_enough":
        q = p.karts[DEV][0, :3]; out = _ring(rng, q, EV["slam"], 24, 8.0) + [_burst(rng, q + [0, 0, .1], [0, 0, 1], EV["slam"], 60, "spark", (3, 9), **SPARK)]
        for pid in RIVALS[:6]:
            c, _ = _at(p, pid, EV["slam"] + .45); out.append(_burst(rng, c, [0, 0, .3], EV["slam"] + .45, 12, "dust", (1, 3), (.10, .2, .4, .7), (.3, .7), drag=2.6, alpha=.8))
    elif n == "p_pass":
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0 - .3, end, 16)
    elif n == "r_rocket":
        q = O["rocket"]; h = EV["clang"]
        for i in np.flatnonzero((p.t < h) & (q[:, 7] > 0)):
            out += [fx.spawn(rng, 5, q[i, :3] + [0, 0, .9], [0, 0, 5.0], p.t[i], (.5, 1.2), (.15, .28, .6, 1.1), "smoke", spread=.10, vspread=(.6, .6, .8), drag=1.6, alpha=.9), fx.spawn(rng, 5, q[i, :3] + [0, 0, .9], [0, 0, 6.0], p.t[i], (.12, .3), (.12, .2, .03, .06), "flame", spread=.08, vspread=(.6, .6, .8), drag=1.6, alpha=1.0)]
        c, _ = _at(p, DEV, h, (0, -.5, 1.0)); out += [_burst(rng, c, [0, 0, 1], h, 70, "spark", (3, 9), **SPARK), _burst(rng, c - [0, 0, .8], [0, 0, .4], h, 26, "dust", (2, 5), (.12, .24, .5, .9), (.4, .9), drag=2.6, alpha=.8)]
    elif n == "j_jets":
        for a, sg in zip(EV["jets"], (-1, 1)):
            c, _ = _at(p, DEV, a, (sg * .7, 0, .4)); out += [_burst(rng, c, [0, 0, 1], a, 60, "spark", (2, 8), **SPARK), _burst(rng, c, [0, 0, 1], a, 10, "gold", (2, 5), (.04, .07, .02, .03), (.3, .6), drag=1.0, grav=7.0, alpha=1.0)]
    elif n == "f_fire":
        g = EV["ignite"]; out = engines(p, rng, g, end, 1.2)
        for d in (-.62, -.34):
            for a in ((0, -1.65, 1.15), (-.98, -.85, .4), (.98, -.85, .4)):
                c, _ = _at(p, DEV, g + d, a); out.append(_burst(rng, c, back * 2, g + d + .06, 7, "smoke", (.3, 1.2), (.10, .18, .35, .6), (.4, .9), drag=2.0, grav=-.6, alpha=.9))
        q = p.karts[DEV][0, :3]; out += [_burst(rng, q + back * 1.6 + [0, 0, .5], back * 5, g, 50, "flame", (1, 5), (.2, .4, .05, .12), (.2, .5), **BIG), _burst(rng, q + back * 1.8 + [0, 0, .1], back * 5, g, 34, "smoke", (1, 4), (.25, .45, .8, 1.5), (.6, 1.4), drag=2.2, grav=-.6, alpha=.85)]
        ps = [q + back * (1.2 + .35 * k) + _R * rng.uniform(-1.3, 1.3) + [0, 0, .05] for k in range(9)]; out += burning(rng, ps, [g + .08 + .05 * k for k in range(9)], end)
    elif n == "w_want":
        q = p.karts[DEV][0, :3]; out = engines(p, rng, t0 - .3, end, 1.2); ps = [q + back * rng.uniform(.9, 5.0) + _R * rng.uniform(-2.2, 2.2) + [0, 0, .05] for _ in range(46)]; out += burning(rng, ps, [t0 - .3 + .018 * k for k in range(46)], end, size=(.18, .36, .05, .12))
        for sx in (-.52, .52):
            out.append(_trail(p, DEV, (sx, -.5, .05), rng, 130, "smoke", t0 - .2, end, (.15, .28, .7, 1.3), (.5, 1.2), back=0, up=.7, spread=.1, vs=(1.0, 1.0, .4), drag=1.4, grav=-.4, alpha=.85))
        out.append(_burst(rng, q + [0, 0, .3], [0, 0, 1], t0 + .5, 60, "spark", (2, 7), **SPARK))
    elif n == "l_launch":
        q = p.karts[DEV][0, :3]; out = tracks(rng, end, 0, 110, .8, every=.07, size=(.22, .42, .06, .14)) + engines(p, rng, t0, end, 2.0) + [_burst(rng, q + [0, 0, .4], [0, 0, 1], t0, 60, "flame", (2, 7), (.25, .5, .08, .15), (.2, .5), **BIG), _burst(rng, q + [0, 0, .2], [0, 0, .5], t0, 34, "smoke", (1, 4), (.3, .5, .9, 1.6), (.7, 1.4), drag=2.2, grav=-.5, alpha=.85)]
    elif n == "a_air":
        out = tracks(rng, end, 0, D_LINE - 10, 2.2, every=.13, size=(2.8, 4.8, 1.2, 2.2), up=5.0, life=(.4, .8)); d = np.arange(0, D_LINE - 10, 5.0); tt = np.linspace(0, 2.35, 3000); when = np.interp(d, _run(tt), tt) + GO; P, _ = lap_xyz(when)
        for q, a in zip(P, when):
            out.append(fx.spawn(rng, 3, q + [0, 0, 2], [0, 0, 7.0], a + .1, (.9, 1.8), (1.5, 2.5, 4.0, 7.0), "smoke", spread=1.0, vspread=(2, 2, 2), drag=.8, grav=-1.0, alpha=.55))
        tr = p.karts[DEV]
        for i in range(0, len(tr), 1):
            out.append(fx.spawn(rng, 5, tr[i, :3] + [0, 0, 1.5], [0, 0, 1], p.t[i], (.06, .16), (4.0, 6.0, 2.0, 3.0), "flame", spread=.8, drag=1.0, alpha=1.0))
    elif n == "z_fin":
        l_ = EV["line"]; out = tracks(rng, end, D_LINE - 60, D_LINE + 12, .8, every=.09, size=(.22, .40, .06, .14)) + engines(p, rng, t0, l_ + .1, 2.0); q = tp(L0 - 1, 0, .3)
        out += [_burst(rng, q, _H * 8, l_, 70, "flame", (3, 10), (.3, .55, .08, .16), (.25, .6), **BIG), _burst(rng, q, _H * 5, l_, 80, "spark", (4, 13), **SPARK), _burst(rng, q, _H * 3, l_ + .05, 30, "smoke", (1, 6), (.3, .5, 1.0, 1.8), (.7, 1.5), drag=2.0, grav=-.5, alpha=.8)]
        for pid in RIVALS[:8]:
            out += _smoke(p, pid, rng, l_, l_ + .7, 46)
    elif n == "t_btw":
        for a in ((0, -1.6, 1.2), (-.98, -.8, .4), (0, .2, .6)):
            out.append(_trail(p, DEV, a, rng, 26 if a[1] < 0 else 7, "smoke", t0 - 1.2, end, (.06, .12, .35, .65), (.8, 1.6), back=0, up=.9, spread=.05, vs=(.2, .2, .2), drag=.8, grav=-.5, alpha=.75))
        q = p.karts[DEV][0]; f_ = rotz(q[3]); ps = [q[:3] + f_ @ np.array([sx, -1.1 - .45 * k, .05]) for k in range(16) for sx in (-.51, .51)]; out += burning(rng, ps, [t0 - .8] * len(ps), end, every=.13, size=(.10, .20, .03, .07))
        j = EV["jet_off"] + .16; c, _ = _at(p, DEV, j, (1.0, .1, .1)); out += [_burst(rng, c, [0, 0, 1], j, 34, "spark", (2, 6), **SPARK), _burst(rng, c, [0, 0, .3], j, 12, "dust", (1, 3), (.1, .2, .4, .6), (.4, .8), drag=2.6, alpha=.8)]
    elif n == "o_open":
        out = _ring(rng, slot_pose(0)[0], EV["open"], 18, 6.0, "boost", (.07, .12, .02, .04)) + engines(p, rng, t0 - .3, end, .20)
    elif n == "o_drop":
        c = EV["kart_land"]; q = slot_pose(MY_SLOT)[0]; out = _ring(rng, q, c, 22, 6.0) + [_burst(rng, q + [0, 0, .2], [0, 0, 1], c, 46, "boost", (2, 7), (.05, .09, .02, .04), (.3, .8), drag=1.0, grav=4.0, alpha=1.0)]
    elif n == "g_name":
        g = EV["gold"]; c, v = _at(p, WON, g, (0, -.7, .6)); c = c + v / np.linalg.norm(v) * .9 + [0, 0, .5]; out = [_burst(rng, c, v * 1.06 + [0, 0, 1.6], g, 60, "gold", (.8, 2.6), (.015, .035, .01, .02), (.4, .9), drag=.05, grav=2.0, alpha=1.0), _trail(p, WON, (0, .3, 1.1), rng, 40, "gold", g, end, (.02, .04, .01, .02), (.3, .7), back=.8, up=.3, spread=.25, vs=(.4, .4, .4), drag=.8, grav=.6, alpha=1.0)]
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 14 if pid != WON else 0)
    elif n == "g_star":
        a = EV["star"]; c, v = _at(p, WON, a, (0, .65, .5)); out = [_burst(rng, c, v * .97, a, 80, "gold", (1.0, 4.0), (.03, .06, .01, .03), (.5, 1.2), drag=.8, grav=2.0, alpha=1.0)]; q = O["star"]
        for i in np.flatnonzero(q[:, 7] > 0):
            out.append(fx.spawn(rng, 3, q[i, :3], v * .8, p.t[i], (.3, .6), (.02, .05, .01, .02), "gold", spread=.06, vspread=(.4, .4, .4), drag=.8, grav=1.0, alpha=1.0))
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 14)
    elif n == "y_end":
        g = EV["blast"]; q = p.karts[DEV][0, :3]; out = engines(p, rng, t0 - .3, g, .16) + engines(p, rng, g, end, 2.0) + [_burst(rng, q + back * 1.2 + [0, 0, .4], back * 3, g, 60, "flame", (2, 7), (.25, .5, .08, .15), (.2, .5), **BIG), _burst(rng, q + [0, 0, .2], [0, 0, .5], g, 30, "smoke", (1, 4), (.3, .5, .9, 1.6), (.7, 1.4), drag=2.2, grav=-.5, alpha=.85)]
    return fx.Particles.concat(out)
