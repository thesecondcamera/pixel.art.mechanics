"""Plans of the reel "Race 1, part 1" (config/race1.yaml): 32 karts start, 17 go out in 15 shots.

Same Plan format, helpers and freeze-frame clock as pkc_anim.formation: inside a card window the action stops
and nothing is rendered, plan.t is ACTION time, the frame index is output time. Karts are known by number;
usernames come from the local roster (never committed: the repository is public).
"""
from __future__ import annotations
import json
import math
import os

import numpy as np
import yaml

from pkc_anim import fx
from pkc_anim.formation import (COM, DUST, FLAME, SMOKE, _at, _burst, _trail, bounce, drive, everywhere, gravel_path,
                                heading_at, hump, integrate, kart_point, look, obj, rotz, rows_at, tp_arr, weave)
from pkc_anim.motion import ease, impact_shake, yaw_from_heading, zero_phase
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame, wheel_display
from pkc_anim.story import idle, lerp, look_around, slot_pose, static_rows, tp, u_of

COLORS = ["blue", "red", "purple", "cyan", "pink", "green", "silver", "black", "gold", "white", "yellow"]


# ------------------------------------------------------------------------------------------- config
def load_cfg(path=os.path.join(ROOT, "config/race1.yaml")):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    rp, np_ = os.path.join(ROOT, cfg["roster"]), os.path.join(ROOT, cfg["nicknames"])
    if os.path.exists(rp):
        with open(rp) as f:
            cfg["drivers"] = {k["kart"]: (k["username"], k["color"]) for k in json.load(f)["karts"]}
    else:                                                 # a fresh clone, tests: example names
        cfg["drivers"] = {i: (f"example-{i}", COLORS[i % len(COLORS)]) for i in range(1, 33)}
    nick = {}
    if os.path.exists(np_):
        with open(np_) as f:
            nick = yaml.safe_load(f) or {}
    cfg["spoken"] = {i: nick.get(i, f"Kart {i}") for i in range(1, 33)}
    names = {f"n{i}": n for i, n in cfg["spoken"].items()}
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        cfg["palette_hex"] = {k: v["hex"] for k, v in yaml.safe_load(f)["kart_colors"].items()}
    return cfg


CFG = load_cfg()
EV, DRIVERS, OUT_AT = CFG["events"], CFG["drivers"], CFG["out_at"]
NICK = CFG["spoken"]
BOOSTED = 7            # the kart of the friend boost scene; the second cut sets the driver whose code was really commented
LEFT = [k for k in sorted(DRIVERS) if k not in OUT_AT]                 # still racing after part 1
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = sorted(tuple(EV[k]) for k in CFG["cards"])
WHEELS = ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR")
TYRE_R = 2.7
PROPS = {"body25": ("part", 25, "body"), **{f"w25_{i}": ("part", 25, w) for i, w in enumerate(WHEELS)},
         **{f"tyre{i}": ("tyre", i % 2 == 0) for i in range(27)},
         "arm0": ("link", 0.55, 0.15), "arm1": ("link", 1.25, 0.11), "arm2": ("link", 1.25, 0.09), "claw": ("claw",),
         "wheel8": ("part", 8, "wheel_RL"), "anvil": ("anvil",), "shade": ("disc",), "giant": ("giant_tyre", TYRE_R),
         "ramp": ("ramp",), "ufo": ("ufo",), "shark": ("shark",), "fin": ("fin",)}


def act(t):
    """Output time -> action time (the clock stops inside a freeze)."""
    t = np.asarray(t, float); out = t.copy()
    for a, b in FREEZES:
        out = out - np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    keep = np.ones(len(f), bool)
    for a, b in FREEZES:
        keep &= ~((f > int(math.ceil(a * FPS - 1e-6))) & (t < b))
    f, t = f[keep], t[keep]
    ta = act(t); ta = ta[0] + np.arange(len(ta)) / FPS
    return f, t, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset="back", **props):
    rot = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name)))
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, rot, preset=preset, props=props)


# ----------------------------------------------------------------------------------------- helpers
def blend(a, b, w):
    w = np.asarray(w, float)[:, None]
    return a * (1 - w) + b * w


def xyz(m, p):
    return np.broadcast_to(np.asarray(p, float), (m, 3)).copy()


def fly(tau, p0, v0, floor, g=9.8, k=0.42, n=4):
    """Ballistic flight with bounces on z = floor. tau (m,) seconds since launch (< 0: at p0)."""
    tau = np.clip(np.asarray(tau, float), 0, None)
    p0, v0 = np.asarray(p0, float), np.asarray(v0, float)
    z = np.full(len(tau), floor); x = np.zeros(len(tau))                     # x: effective time for ground travel
    t0, h, vz, slow, done = 0.0, max(p0[2] - floor, 0.0), v0[2], 1.0, 0.0
    for _ in range(n + 1):
        T = (vz + math.sqrt(max(vz * vz + 2 * g * h, 0))) / g
        u = tau - t0; on = (u >= 0) & (u < T)
        z = np.where(on, floor + h + vz * u - 0.5 * g * u * u, z)
        x = np.where(u >= 0, done + slow * np.minimum(u, T), x)
        done += slow * T; slow *= 0.55
        t0 += T; vz = k * math.sqrt(max(vz * vz + 2 * g * h, 0)); h = 0.0
    out = p0[None] + v0[None] * x[:, None]
    out[:, 2] = z
    return out


def tumbling(u, pid, tau, P0, yaw0, vel, spin, floor, rest_roll=np.pi, dist=None):
    """A kart thrown through the air: rows with ballistic centre, tumbling, coming to rest on its roof (or side)."""
    m = len(u); c0 = np.asarray(P0, float) + [0, 0, COM]
    p = fly(tau, c0, vel, floor + 0.30)
    T = (vel[2] + math.sqrt(vel[2] ** 2 + 2 * 9.8 * max(c0[2] - floor - 0.30, 0))) / 9.8
    x = np.clip(tau / (T * 1.55), 0, 1); e = 1 - (1 - x) ** 1.7
    turns = np.round(spin[1] / (2 * np.pi)) * 2 * np.pi + rest_roll
    base = np.column_stack([p[:, 0], p[:, 1], np.full(m, floor)])
    r = rows_at(u, pid, base, np.full(m, yaw0), np.zeros(m), spin=spin[2] * e, pitch=spin[0] * np.sin(np.pi * x) * (x < 1),
                roll=turns * e, air=p[:, 2] - floor - COM, buzz=False)
    return r


def splice(a, b, on):
    return np.where(np.asarray(on, bool)[:, None], b, a)


def ndir(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def link_rot(d):
    """XYZ Euler angles that turn local +Z onto the directions d (m, 3)."""
    d = ndir(d)
    return np.zeros(len(d)), np.arccos(np.clip(d[:, 2], -1, 1)), np.arctan2(d[:, 1], d[:, 0])


def drop_to(tau, T):
    """1 -> 0 accelerating fall that ends at tau = 0."""
    x = np.clip(1 + tau / T, 0, 1)
    return 1 - x ** 2


# ============================================================================================ shots
BLOWN = 25


def grid_rows(ta, skip=(), n=32, amp=1.0):
    out = {}
    for k in range(n):
        if k + 1 in skip:
            continue
        p, yw = slot_pose(k)
        r = static_rows(len(ta), p, yw); r[:, 4] = amp * idle(ta, k + 1)
        out[k + 1] = r
    return out


def dive_plan():
    """One take: from above the front row, down between the two columns, past every name, to kart 25. It starts. It
    is gone."""
    f, t, ta, u = shot_frames("r1_dive"); m = len(u)
    ui, ub = au("r1_dive", "ignite"), au("r1_dive", "boom")
    karts = grid_rows(ta); p, yw = slot_pose(BLOWN - 1)
    s25 = LAP - 12.0 - (BLOWN - 1) // 2 * 8.0
    r = karts[BLOWN]
    shiver = ease(u_of(u, ui, ub)) * (u < ub)
    r[:, 4] += 0.022 * shiver * np.abs(np.sin(2 * np.pi * 13 * u)); r[:, 6] += 0.030 * shiver * np.sin(2 * np.pi * 17 * u)
    boom = u >= ub
    # camera: distance along the track eased out, height and side settle in front of the kart
    x = u_of(u, 0.0, 2.0); e = 1 - (1 - x) ** 2.1
    s_c = (LAP - 3.0) + (s25 + 3.6 - LAP + 3.0) * e
    lat = 2.55 * ease(u_of(u, 0.0, 0.5)) - 0.80 * ease(u_of(u, 1.25, 2.0)); z = 0.62 + 0.80 * (1 - ease(u_of(u, 1.2, 1.8))) + 1.3 * (1 - ease(u_of(u, 0, 0.5)))
    back = 2.2 * ease(np.clip((u - ub) / 0.55, 0, 1), "out")
    c = tp_arr(s_c + back, lat - 0.35 * back / 2.2, z + 0.35 * back)
    far = tp_arr(s_c - 8.0, 2.5 * ease(u_of(u, 0.0, 0.35)), 0.55)
    tgt = blend(far, xyz(m, p + [0, 0, 0.62]), ease(u_of(u, 1.15, 1.85)))
    tau = np.clip(u - ub, 0, None)
    tgt[:, 2] += 1.0 * ease(np.clip(tau / 0.35, 0, 1))
    lens = 21.0 + 9.0 * ease(u_of(u, 1.3, 2.4)) - 7.0 * ease(np.clip(tau / 0.2, 0, 1), "out")
    R = rotz(yw); objects = {}
    b = fly(tau, p, R @ np.array([0.5, 0.6, 12.5]), p[2])
    objects["body25"] = obj(m, b, (5.2 * tau, 3.1 * tau, yw + 2.0 * tau), 1.0, boom)
    for i, (wx, wy) in enumerate(((-.51, .50), (.51, .50), (-.51, -.50), (.51, -.50))):
        w = fly(tau, p + R @ np.array([wx, wy, 0.2]), R @ np.array([wx * 8.0, wy * 6.5 + 1.0, 6.0 + 1.1 * i]), p[2] + 0.2)
        objects[f"w25_{i}"] = obj(m, w, (9 * tau, (4 + i) * tau, yw), 1.0, boom)
    gone = {q: boom for q in ("body", "steer") + WHEELS}
    r[:, 4] += np.where(boom, 0.30 * hump(tau / 0.45) - 0.05, 0)
    helm = {q: look_around(ta, q) for q in karts}
    helm[BLOWN] = 0.15 * np.sin(3 * u)
    return make("r1_dive", f, ta, karts, look(c, tgt, lens), [(ui, 0.004, 0.25), (ub, 0.050, 0.16)],
                preset=sun_rel(heading_at(s25), 42, 15), hide_parts={BLOWN: gone}, objects=objects, helmet_yaw=helm)


def sit_plan():
    """Quiet. The driver still sits there, hands on a wheel that no longer exists. The bodywork comes back down."""
    f, t, ta, u = shot_frames("r1_sit"); m = len(u)
    uf, uw = au("r1_sit", "body_falls"), au("r1_sit", "wheel_falls")
    karts = grid_rows(ta); p, yw = slot_pose(BLOWN - 1); R = rotz(yw)
    r = karts[BLOWN]; r[:, 4] = -0.20 + 0.05 * hump((u - uf) / 0.25) + 0.03 * hump((u - uw) / 0.2)
    always = np.ones(m, bool)
    q = p + R @ np.array([-1.0, -2.7, 0.0])
    h = 9.0 * drop_to(u - uf, 0.42) + bounce(u - uf, 0.36, 0.55, 3, 0.35)
    objects = {"body25": obj(m, q + np.stack([0 * u, 0 * u, h + 0.02], 1),
                             (0.14 * np.sin(20 * u) * np.exp(-np.clip(u - uf, 0, None) / 0.2) * (u > uf), 3.1 + 2.5 * drop_to(u - uf, 0.42) * 0, yw + 0.5), 1.0, u > uf - 0.42)}
    objects["body25"][:, 2] += 0.46                                             # it lands upside down
    a = p + R @ np.array([1.05, 1.0, 0.0])
    hw = 7.0 * drop_to(u - uw, 0.35)
    tau = np.clip(u - uw, 0, None)
    objects["w25_1"] = obj(m, a + np.stack([0 * u, 0 * u, hw + 0.19 + bounce(tau, 0.24, 0.30, 4, 0.5) * (u > uw)], 1), (4 * u, 0.0, yw + 1.0), 1.0, u > uw - 0.35)
    objects["w25_2"] = obj(m, xyz(m, p + R @ np.array([-1.3, 0.6, 0.09])), (0.0, 1.5, yw), 1.0)
    objects["w25_3"] = obj(m, xyz(m, p + R @ np.array([1.5, -0.8, 0.09])), (0.0, 1.55, yw), 1.0)
    e = ease(u_of(u, 0, u[-1]))
    c = p + (R @ np.array([0.95, 3.5, 0.95])) + (R @ np.array([-0.35, -0.9, -0.12])) * e[:, None]
    tgt = xyz(m, p + [0, 0, 0.62])
    helm = {k: look_around(ta, k) for k in karts}
    helm[BLOWN] = -0.55 * ease(u_of(u, 0.75, 0.95)) * (1 - ease(u_of(u, uf + 0.08, uf + 0.2))) + 2.2 * ease(u_of(u, uf + 0.08, uf + 0.25)) * (1 - ease(u_of(u, uf + 0.62, uf + 0.8)))
    for k in (23, 24, 26, 27, 28):                                              # the neighbours stare
        px = slot_pose(k - 1)[0]; loc = R.T @ (p - px)
        helm[k] = float(np.clip(math.atan2(-loc[0], loc[1]), -1.6, 1.6)) * ease(u_of(u, 0.1, 0.5))
    return make("r1_sit", f, ta, karts, look(c, tgt, 27.0), [(uf, 0.012, 0.09), (uw, 0.004, 0.06)], preset=sun_rel(R @ np.array([0, 1, 0.0]), 42, 15),
                hide_parts={BLOWN: {k: always for k in ("body", "steer") + WHEELS}}, objects=objects, helmet_yaw=helm)


def go_plan():
    """Lights out: the field leaps at a camera on the tarmac. Kart 6 stays where it is, then goes the other way."""
    f, t, ta, u = shot_frames("r1_go")
    ug = au("r1_go", "go"); karts = {}
    for k in range(1, 33):
        if k == BLOWN:
            continue
        p, yw = slot_pose(k - 1); row, col = divmod(k - 1, 2)
        s = LAP - 12.0 - row * 8.0 - col * 4.0; lat = 2.8 if col == 0 else -2.8
        tau = np.clip(u - ug - 0.012 * (k % 5), 0, None)
        d = 0.5 * 46.0 * tau ** 2 * (-0.8 if k == 6 else 1.0)
        rev = ease(u_of(u, 0.2, ug)) * (u < ug)
        karts[k] = drive(u, k, s + d, lat, pitch=0.13 * np.exp(-tau / 0.35) * (tau > 0) * (-1 if k == 6 else 1), air=0.012 * rev * np.abs(np.sin(2 * np.pi * 15 * u + k)))
        if k == 6:                                                              # drive() turns a reversing kart round: keep it facing forward
            karts[k][:, 3] = yw
    e = ease(u_of(u, 0, ug))
    c = tp_arr(LAP - 5.0 - 1.2 * e, 2.0 + 0.0 * u, 0.40 + 0.0 * u); tgt = tp_arr(np.full(len(u), LAP - 26.0), 2.3, 0.95)
    lens = 34.0 + 6.0 * e - 14.0 * ease(np.clip((u - ug) / 0.35, 0, 1), "out")
    return make("r1_go", f, ta, karts, look(c, tgt, lens), [(ug, 0.016, 0.20)], preset=sun_rel(heading_at(LAP - 12), 38, 14))


PINS = (29, 26, 32)


def strike_plan():
    """Kart 6, foot down, in reverse, looking the wrong way; three karts wait behind it like pins."""
    f, t, ta, u = shot_frames("r1_strike"); m = len(u)
    us = au("r1_strike", "strike"); s0 = 5480.0
    v = np.where(u < us, -(9.0 + 6.0 * u), -np.maximum(13.0 - 11.0 * (u - us), 0.0))
    s6 = s0 + integrate(u, v) - np.interp(us, u, integrate(u, v))
    tau = np.clip(u - us, 0, None); hit = u >= us
    P, H, _ = track_frame(s6, 0.12 * np.sin(5 * u) * (u < us) + 0.9 * ease(np.clip(tau / 0.9, 0, 1)))
    yaw = yaw_from_heading(H[:, 0], H[:, 1])
    karts = {6: rows_at(u, 6, P, yaw, s6, spin=0.07 * np.sin(7 * u) * (u < us) + 2 * np.pi * 1.5 * ease(np.clip(tau / 1.6, 0, 1), "out"),
                        air=0.35 * hump(tau / 0.5), pitch=-0.05 * (u < us) + 0.35 * hump(tau / 0.5))}
    h, rt = heading_at(s0), -track_frame(s0)[2][0]
    launch = {29: (-2.6, 0.5, 9.6, (2.0, 13.0, 1.0)), 26: (-1.6, -2.0, 7.4, (1.0, -7.0, 2.0)), 32: (-1.4, 2.1, 6.8, (1.0, 7.0, -2.0))}
    for pid, (ds, lat, lag) in zip(PINS, ((-1.75, 0.0, 0.0), (-3.6, -0.95, 0.07), (-3.6, 0.95, 0.09))):
        p, yw = track_frame(s0 + ds, lat)[0][0], float(yaw_from_heading(*heading_at(s0)[:2]))
        stat = static_rows(m, p, yw); stat[:, 4] = idle(ta, pid) * 3
        vf, vl, vz, sp = launch[pid]
        t_ = tau - lag
        karts[pid] = splice(stat, tumbling(u, pid, t_, p, yw, h * vf + rt * vl + np.array([0, 0, vz]), sp, p[2]), t_ > 0)
    for k, (gap, lat) in enumerate(((-9, 3.6), (-13, -3.4), (-22, 3.3), (-27, -3.6), (-37, 3.5), (-44, -3.3))):   # the rest go the right way
        pid = (1, 4, 13, 14, 15, 27)[k]
        karts[pid] = drive(u, pid, s0 + 20.0 + gap + 15.0 * u, lat + weave(u, pid, 0.2))
    w = ease(np.clip(tau / 0.5, 0, 1), "out")
    dist = 3.5 + 1.2 * w
    s_c = np.where(hit, s0 + dist - 1.6 * w, s6 + dist)
    c = tp_arr(s_c, -0.75 + 0.5 * w, 1.30 - 0.45 * w)
    k6 = karts[6][:, :3] + [0, 0, 0.55]
    behind = tp_arr(np.minimum(s6 - 4.0, s0 + 9.0), 0.0, 0.70)
    air = xyz(m, track_frame(s0 - 6.0, 0.0, 2.0)[0][0])
    air[:, 2] -= 1.35 * ease(u_of(tau, 0.9, 1.6))
    tgt = blend(blend(k6, behind, 0.45 + 0 * u), air, w)
    helm = {6: 0.35 * np.sin(6.0 * u) * (u < us), **{q: 0.6 * np.sin(8 * u + q) * (u < us) for q in PINS}}
    return make("r1_strike", f, ta, karts, look(c, tgt, 24.0 - 3.0 * w), [(us, 0.040, 0.15), (us + 0.09, 0.02, 0.1)],
                preset=sun_rel(h, 38, 15), helmet_yaw=helm)


def bangs(u, hz=1.55):
    return np.abs(np.sin(2 * np.pi * hz * u))


def door_plan():
    """Karts 22 and 23, head-on, wheel to wheel, sparks on every touch."""
    f, t, ta, u = shot_frames("r1_door")
    s0, v = 4240.0, 21.0; g = 0.16 * bangs(u); sway = 0.35 * np.sin(2.6 * u)
    karts = {22: drive(u, 22, s0 + v * u + 0.35 * np.sin(4 * u), -0.70 - g + sway), 23: drive(u, 23, s0 + v * u - 0.35 * np.sin(4 * u), 0.70 + g + sway)}
    for pid, gap, lat in ((28, 9.5, 0.1), (31, 14.0, -2.2), (5, 17.0, 2.0), (11, 24.0, 0.5)):
        karts[pid] = drive(u, pid, s0 + v * u - gap, lat + weave(u, pid, 0.3))
    e = ease(u_of(u, 0, u[-1]))
    c = tp_arr(s0 + v * u + 4.7 - 1.5 * e, 1.5 - 2.6 * e, 0.36 + 0.1 * e); tgt = tp_arr(s0 + v * u - 0.2, 0.7 * sway, 0.52)
    p = make("r1_door", f, ta, karts, look(c, tgt, 27.0), [(k / 3.1, 0.006, 0.06) for k in range(5)], preset=sun_rel(heading_at(s0), 45, 14),
             helmet_yaw={22: -0.7 * hump((u - 0.35) / 0.6), 23: 0.7 * hump((u - 0.55) / 0.6)})
    p.cam_rot[:, 2] += 0.10 * np.sin(2.4 * u)
    return p


def split_plan():
    """From behind kart 28: nitro, the gap opens, straight through."""
    f, t, ta, u = shot_frames("r1_split")
    ut = au("r1_split", "through"); s0, v = 4170.0, 20.0
    tau = u - ut
    gap = 6.2                                                   # 28 starts this far behind, level with them on THROUGH
    s28 = s0 + v * u + np.where(tau < 0, -gap * (np.clip(-tau / ut, 0, 1)) ** 1.6, 15.0 * np.clip(tau, 0, None) ** 1.25)
    open_ = 0.62 * ease(u_of(u, ut - 0.55, ut - 0.10)); g = 0.14 * bangs(u) * (1 - open_ / 0.62)
    wob = 0.30 * np.sin(20 * tau) * np.exp(-np.clip(tau, 0, None) / 0.3) * (tau > 0)
    karts = {28: drive(u, 28, s28, 0.10 * np.sin(5 * u) * (tau < -0.3), pitch=0.05 * (tau < 0)),
             22: drive(u, 22, s0 + v * u - 1.6 * np.clip(tau, 0, None), -0.70 - g - open_, spin=wob, roll=-0.20 * hump((tau + 0.15) / 0.55)),
             23: drive(u, 23, s0 + v * u - 1.6 * np.clip(tau, 0, None), 0.70 + g + open_, spin=-wob, roll=0.20 * hump((tau + 0.15) / 0.55))}
    for pid, gp, lat in ((31, 15.0, -1.6), (12, 21.0, 1.5)):
        karts[pid] = drive(u, pid, s0 + v * u + gp, lat + weave(u, pid, 0.3))
    s_c = s28 - 3.3 - 0.9 * ease(np.clip((tau + 0.5) / 0.5, 0, 1))
    c = tp_arr(s_c, 0.45 * np.cos(2.0 * u), 1.05 - 0.35 * ease(u_of(u, 0, ut)))
    tgt = tp_arr(s28 + 3.0, 0.0, 0.62)
    lens = 27.0 - 8.0 * ease(u_of(u, 0.3, ut))
    return make("r1_split", f, ta, karts, look(c, tgt, lens), [(0.25, 0.010, 0.2), (ut, 0.022, 0.14)], preset="back",
                helmet_yaw={22: -1.0 * ease(u_of(tau, -0.1, 0.1)), 23: 1.0 * ease(u_of(tau, -0.1, 0.1))})


def stare_plan():
    """Karts 3 and 30, side by side, looking only at each other. The corner comes. They do not."""
    f, t, ta, u = shot_frames("r1_stare"); m = len(u)
    uc, ux = au("r1_stare", "road_cut"), au("r1_stare", "crash")
    p, h, r, edge = gravel_path(); v = 19.0
    di = edge + 15.0
    d = di + integrate(u, np.where(u < ux, v, 0.0)) - np.interp(ux, u, integrate(u, np.where(u < ux, v, 0.0)))
    yaw = np.full(m, float(yaw_from_heading(h[0], h[1]))); tau = np.clip(u - ux, 0, None); hit = u >= ux
    karts = {}
    for pid, sd, vl, sp in ((3, -0.78, -2.4, (1.5, -12.0, 2.0)), (30, 0.78, 2.8, (-1.5, 11.0, -2.0))):
        side = sd + 0.10 * np.sin(3 * u) * np.sign(sd)
        P = p + h * d[:, None] + r * side[:, None]
        rough = (d > edge) & ~hit
        a = rows_at(u, pid, P, yaw, d, air=0.10 * np.abs(np.sin(16 * u + pid)) * rough, pitch=0.06 * np.sin(17 * u) * rough)
        q = p + h * di + r * sd
        karts[pid] = splice(a, tumbling(u, pid, tau, q, yaw[0], h * 3.5 + r * vl + np.array([0, 0, 9.5 - 0.2 * (pid == 30)]), sp, p[2]), hit)
    s_c = 4728.0 + d
    for pid, gap, lat in ((2, -7.0, -1.6), (31, -11.0, 1.5), (12, -17.0, -1.0)):
        karts[pid] = drive(u, pid, s_c[0] + gap + v * u, lat)
    rng = np.random.default_rng(30); objects = {}; base = p + h * (di + 1.4)
    for i in range(27):
        col, lay = i % 9, i // 9
        q = base + r * (col - 4) * 0.74 + np.array([0, 0, 0.12 + 0.235 * lay])
        near = max(math.exp(-((col - 4 - k) / 1.5) ** 2) for k in (-1.05, 1.05))
        vel = h * rng.uniform(1.0, 6.0) * near + r * ((col - 4) * 1.2 + rng.uniform(-1.5, 1.5)) * near + np.array([0, 0, (4.0 + 2.4 * lay + rng.uniform(0, 3)) * near])
        w = rng.uniform(-9, 9, 2) * near
        objects[f"tyre{i}"] = obj(m, fly(tau, q, vel, p[2] + 0.12, n=2) if near > 0.02 else q, (w[0] * tau, w[1] * tau, rng.uniform(0, 6)), 1.0)
    # A: in front of their faces; B: from behind, everything they are not looking at
    late = u >= uc; e = ease(u_of(u, 0, uc))
    mid = p + h * d[:, None]
    cA = mid + h * (3.9 - 0.55 * e)[:, None] + r * (0.25 * np.sin(1.5 * u))[:, None] + [0, 0, 0.80]
    tA = mid + [0, 0, 0.72] - h * 0.3
    dc = np.minimum(d - 4.6, di - 4.8)
    cB = p + h * dc[:, None] + r * -0.15 + [0, 0, 1.45]; tB = p + h * (dc + 7.0)[:, None] + np.array([0, 0, 0.80 + 0.0])
    tB[:, 2] += 1.1 * ease(np.clip(tau / 0.3, 0, 1)) * (1 - 0.7 * ease(u_of(tau, 0.8, 1.3)))
    cam = look(np.where(late[:, None], cB, cA), np.where(late[:, None], tB, tA), np.where(late, 24.0, 28.0 + 4.0 * e))
    st = ease(u_of(u, 0.45, 0.8)) * (1 - ease(u_of(u, ux - 0.22, ux - 0.12)))
    return make("r1_stare", f, ta, karts, cam, [(uc, 0.008, 0.1), (ux, 0.050, 0.15)], preset=sun_rel(h, -50, 17), objects=objects,
                helmet_yaw={3: -1.25 * st, 30: 1.25 * st})


def arm_plan():
    """Kart 5 unfolds a mechanical arm, unscrews kart 8's rear wheel, and throws it: 19, 20, done."""
    f, t, ta, u = shot_frames("r1_arm"); m = len(u)
    ug, ur, uw, u1, u2 = (au("r1_arm", k) for k in ("grab", "rip", "throw", "hit1", "hit2"))
    s0, v = 4100.0, 15.0; run = s0 + v * u
    t8 = np.clip(u - ur, 0, None); off = u >= ur
    s5 = run - 0.6 + 0.5 * ease(u_of(u, 0.0, ug))
    s8 = run + 0.55 - 3.2 * t8 ** 1.7
    drop = ease(np.clip(t8 / 0.10, 0, 1)) * off
    karts = {5: drive(u, 5, s5, -0.92 + 0.0 * u),
             8: drive(u, 8, s8, 0.95 + 0.9 * ease(np.clip(t8 / 0.8, 0, 1)), roll=-0.13 * drop, pitch=0.085 * drop, air=-0.055 * drop,
                      spin=-2 * np.pi * 1.5 * ease(np.clip((t8 - 0.15) / 1.4, 0, 1)))}
    g19, g20 = 6.6, 10.6; h, rt = heading_at(s0), -track_frame(s0)[2][0]; yw = float(yaw_from_heading(h[0], h[1]))
    for pid, gap, lat, uh, vl, sp in ((19, g19, 0.85, u1, 0.1, (-2.0, 12.0, 1.0)), (20, g20, -0.75, u2, -0.5, (2.0, -12.0, -1.0))):
        a = drive(u, pid, run + gap, lat + weave(u, pid, 0.12))
        P0 = track_frame(s0 + v * uh + gap, lat)[0][0]
        karts[pid] = splice(a, tumbling(u, pid, u - uh, P0, yw, h * 14.0 + rt * vl + np.array([0, 0, 6.2]), sp, P0[2]), u >= uh)
    for pid, gap, lat in ((23, 24.0, 1.4), (1, 29.0, -1.2)):
        karts[pid] = drive(u, pid, run + gap, lat + weave(u, pid, 0.4))
    # --- the arm: base on kart 5's tail, two links and a claw, elbow up
    base = kart_point(karts[5], (0.0, -0.62, 0.50)); top = base + [0, 0, 0.55]
    folded = kart_point(karts[5], (0.10, -0.95, 1.45))
    hub8 = kart_point(karts[8], (-0.62, -0.50, 0.26))
    over = kart_point(karts[5], (0.30, -1.25, 2.55)); fling = kart_point(karts[5], (0.55, 1.35, 2.15))
    hub_rip = np.where(off[:, None], kart_point(karts[5], (0.92 + 0.0, 0.4, 0.45)), hub8)
    tip = blend(folded, kart_point(karts[5], (0.35, 0.05, 1.75)), ease(u_of(u, 0.55, 1.05)))
    tip = blend(tip, hub_rip, ease(u_of(u, 1.25, ug)))
    tip[(u > ug) & ~off] += (0.03 * np.sin(2 * np.pi * 14 * u[(u > ug) & ~off]))[:, None] * np.array([1, 1, 0.6])
    tip = blend(tip, over, ease(u_of(u, ur, uw - 0.28))); tip = blend(tip, fling, ease(u_of(u, uw - 0.14, uw + 0.03), "in"))
    tip = blend(tip, folded, ease(u_of(u, uw + 0.45, uw + 0.95)))
    L = 1.25; dv = tip - top; dd = np.linalg.norm(dv, axis=1); reach = np.minimum(dd, 2 * L * 0.985)
    tip = top + dv * (reach / dd)[:, None]
    mid = (top + tip) / 2; hh = np.sqrt(np.maximum(L ** 2 - (reach / 2) ** 2, 0)); n = ndir(tip - top)
    up = np.array([0, 0, 1.0]) - h * 0.35; bend = ndir(up - n * (n @ up)[:, None])
    elbow = mid + bend * hh[:, None]
    grip = ndir(tip - elbow)
    objects = {"arm0": obj(m, base, (0, 0, karts[5][:, 3])), "arm1": obj(m, top, link_rot(elbow - top)),
               "arm2": obj(m, elbow, link_rot(tip - elbow)), "claw": obj(m, tip, link_rot(grip), 1.25)}
    # --- the wheel: in the claw, then through two karts, then away
    held = tip + grip * 0.36
    i1 = int(np.argmin(np.abs(u - uw))); pw = held[i1]
    p1 = karts[19][int(np.argmin(np.abs(u - u1))), :3] + [0, 0, 0.55]; p2 = karts[20][int(np.argmin(np.abs(u - u2))), :3] + [0, 0, 0.60]
    x1 = u_of(u, uw, u1); x2 = u_of(u, u1, u2); t2 = np.clip(u - u2, 0, None)
    fl = lerp(pw, p1, x1); fl[:, 2] += 0.9 * hump(x1)
    fl = np.where((u >= u1)[:, None], lerp(p1, p2, x2) + np.stack([0 * u, 0 * u, 1.1 * hump(x2)], 1), fl)
    fl = np.where((u >= u2)[:, None], p2 + (h * 17.0 + rt * 2.5) * t2[:, None] + np.stack([0 * u, 0 * u, 9.0 * t2 - 4.9 * t2 ** 2], 1), fl)
    fl[:, 2] = np.maximum(fl[:, 2], p1[2] - 0.30)
    pos = np.where((u >= uw)[:, None], fl, held)
    objects["wheel8"] = obj(m, pos, (np.where(u >= uw, -26 * (u - uw), 0), 0.0, yw), 1.35, off)
    # --- camera: close behind the crime, then after the wheel
    g = ease(u_of(u, uw - 0.10, u2 + 0.05)); a = ease(u_of(u, 0.2, ug))
    lag = 8.0 * np.clip((u - u2 - 0.15) / 1.2, 0, 1.2) ** 1.7; run = run - lag
    c = tp_arr(run - 4.9 + 0.4 * a + 5.2 * g, -1.15 + 1.25 * ease(u_of(u, 0.0, ug + 0.3)) + 0.12 * np.sin(5 * u), 1.35 + 0.35 * a - 0.55 * g)
    tgt = tp_arr(run + 1.4 + 7.0 * g, 0.05 - 0.05 * g, 0.95 + 0.55 * g)
    helm = {5: -0.9 * ease(u_of(u, 0.9, 1.2)) * (1 - ease(u_of(u, ur, ur + 0.3))), 8: 0.9 * ease(u_of(u, ug - 0.1, ug + 0.1)) * (1 - ease(u_of(u, ur + 0.2, ur + 0.4)))}
    return make("r1_arm", f, ta, karts, look(c, tgt, 25.0 + 1.0 * g), [(ur, 0.010, 0.09), (u1, 0.030, 0.10), (u2, 0.034, 0.12)],
                preset=sun_rel(heading_at(s0), 60, 20), objects=objects, hide_parts={8: {"wheel_RL": off}}, helmet_yaw=helm,
                points={"wheel": pos + [0, 0, 0.42]})


def anvil_plan():
    """Kart 17 drives the perfect lap. Its shadow is growing."""
    f, t, ta, u = shot_frames("r1_anvil"); m = len(u)
    uc = au("r1_anvil", "clang"); s0, v = 4180.0, 16.0
    tau = np.clip(u - uc, 0, None); hit = u >= uc
    sc = s0 + v * uc
    s17 = np.where(hit, sc, s0 + v * u)
    karts = {17: drive(u, 17, s0 + v * u, 0.25 * np.sin(1.6 * u))}
    P, H, _ = track_frame(sc, 0.25 * math.sin(1.6 * uc)); yw = float(yaw_from_heading(H[0, 0], H[0, 1]))
    karts[17] = splice(karts[17], static_rows(m, P[0], yw), hit)
    sq = np.where(hit, 0.80 + 0.22 * np.exp(-tau / 0.07) * np.cos(2 * np.pi * tau / 0.16) * -1, 0.0); sq = np.clip(sq, 0, 0.88)
    scale = np.stack([1 + 0.45 * sq, 1 + 0.30 * sq, 1 - sq], 1)
    karts[11] = drive(u, 11, sc - 4.0 + 13.0 * (u - uc - 0.65), -2.35 + 0.0 * u)       # drives past, normally
    T = 0.34; drop = drop_to(u - uc, T)
    top = karts[17][:, :3] + np.stack([0 * u, 0 * u, 0.26 + 9.0 * drop + 0.16 * hump(tau / 0.16)], 1)
    objects = {"anvil": obj(m, top, (0, 0.03 * np.sin(40 * tau) * np.exp(-tau / 0.1) * hit, yw + 0.35), 1.18, u > uc - T)}
    grow = ease(u_of(u, 0.35, uc - 0.05))
    objects["shade"] = obj(m, karts[17][:, :3] + [0, 0, 0.012], (0, 0, 0), 0.25 + 0.95 * grow, (u > 0.35) & ~hit)
    e = ease(u_of(u, 0, uc)); w = ease(np.clip(tau / 0.35, 0, 1), "out")
    s_c = np.where(hit, sc, s0 + v * u) + 3.7 - 0.7 * e + 0.8 * w
    c = tp_arr(s_c, 1.75 - 0.35 * e, 1.0 + 0.55 * w); tgt = karts[17][:, :3] + np.stack([0 * u, 0 * u, 0.55 + 0.0 * u], 1)
    helm = {17: 0.0 * u, 11: 0.9 * ease(u_of(u, uc + 0.5, uc + 0.7)) * (1 - ease(u_of(u, uc + 0.95, uc + 1.1)))}
    return make("r1_anvil", f, ta, karts, look(c, tgt, 27.0 + 3.0 * e - 4.0 * w), [(uc, 0.055, 0.14)], preset=sun_rel(heading_at(s0), 48, 20),
                kart_scale={17: scale}, objects=objects, helmet_yaw=helm)


FLAT = ((18, "flat1", 0.42, 6.0), (24, "flat2", -0.40, 9.2), (21, "flat3", 0.10, 15.5))


def tyre_plan():
    """A tyre six metres high comes down the straight. Whoever it catches stays on it."""
    f, t, ta, u = shot_frames("r1_tyre"); m = len(u)
    s0, v = 4085.0, 17.0; run = s0 + v * u; R = TYRE_R; z0 = float(track_frame(s0)[0][0, 2])
    ue = [au("r1_tyre", k) for _, k, _, _ in FLAT]
    # tyre position relative to the pack: it reaches each victim on its name
    rel = np.interp(u, [0.0, 0.9] + ue + [u[-1] + 0.02], [-14.0, -5.0] + [g for *_, g in FLAT] + [16.4])
    rel = zero_phase(rel, 1 / FPS, 0.05); st = run + rel
    th = (st - st[0]) / R; hd, rt = track_frame(st)[1], -track_frame(st)[2]
    hit_t = bounce((u + 0.12) % 0.62, 0.62, 0.10, 1)
    ctr = tp_arr(st, 0.0, R + hit_t)
    yw = yaw_from_heading(hd[:, 0], hd[:, 1])
    objects = {"giant": obj(m, ctr, (-th, 0.025 * np.sin(5 * u), yw), 1.0)}
    karts, scale, vis = {}, {}, {}
    for (pid, _, lat, g), uh in zip(FLAT, ue):
        free = drive(u, pid, run + g + 0.5 * np.sin(2.2 * u + pid) * (u < uh - 0.3), lat + 0.35 * np.sin(4.2 * u + pid) * (1 - ease(u_of(u, uh - 0.35, uh))),
                     spin=0.10 * np.sin(9 * u + pid))
        a = th - np.interp(uh, u, th)                                       # turned with the tyre since it was caught
        out = np.stack([-np.sin(a), -np.cos(a)], 1)                         # outward normal: (forward, up)
        P = ctr + hd * (out[:, 0] * (R + 0.02))[:, None] + rt * (lat * 0.9) + np.stack([0 * u, 0 * u, out[:, 1] * (R + 0.02)], 1)
        stuck = np.zeros((m, 10)); stuck[:, :2] = P[:, :2]; stuck[:, 2] = z0; stuck[:, 3] = np.unwrap(yw)
        stuck[:, 4] = P[:, 2] - z0; stuck[:, 5] = np.pi - a
        on = u >= uh
        karts[pid] = splice(free, stuck, on)
        sq = np.clip(np.where(on, 0.78, 0.0) + 0.10 * ease(u_of(u, uh - 0.10, uh)) * ~on, 0, 0.85)
        scale[pid] = np.stack([1 + 0.45 * sq, 1 + 0.30 * sq, 1 - sq], 1)
    dodge = {15: (3.2, -1.5, -3.6, 0.55), 4: (11.0, 1.55, 3.5, 1.75), 13: (13.0, -1.5, -3.5, 2.0)}
    for pid, (g, l0, l1, td) in dodge.items():                              # out of the way, just
        w = ease(u_of(u, td, td + 0.6))
        karts[pid] = drive(u, pid, run + g + 2.0 * w, l0 + (l1 - l0) * w, spin=0.25 * hump((u - td) / 0.7) * np.sign(l0))
    front = zero_phase(np.interp(u, [0, 0.9, ue[1], ue[2] - 0.5, ue[2], u[-1]], [14.0, 15.5, 18.0, 21.0, 21.8, 23.5]), 1 / FPS, 0.12)
    c = tp_arr(run + front, 1.0 * np.sin(0.7 * u + 0.4), 0.95 + 0.0 * u)
    tgt = tp_arr(run + front - 12.0, 0.0, 1.95 + 0.0 * u)
    roar = [(k * 0.62 + 0.5, 0.008, 0.10) for k in range(8)]
    return make("r1_tyre", f, ta, karts, look(c, tgt, 25.0), roar + [(x, 0.022, 0.10) for x in ue], preset=sun_rel(heading_at(s0), 50, 24),
                kart_scale=scale, objects=objects, helmet_yaw={p_: 2.4 * hump((u - 0.7 - 0.25 * i) / 0.7) for i, p_ in enumerate((18, 24, 21, 15))})


def boost_plan():
    """The code lands, the boosted kart ignites and slides through the whole field on the inside of the Parabolica."""
    f, t, ta, u = shot_frames("r1_boost"); m = len(u)
    ub = au("r1_boost", "boost"); s0, v = 4752.0, 17.0
    tau = np.clip(u - ub, 0, None); extra = 11.0 * tau ** 1.22
    s7 = s0 + v * u + extra
    lat7 = zero_phase(np.interp(extra, [0, 3, 6, 9, 12.5, 16, 19.5, 23, 27, 31, 40], [0.0, 0.9, 1.5, 0.3, -1.6, -0.6, 1.4, 0.6, -1.5, -0.2, 0.6]), 1 / FPS, 0.08)
    slide = zero_phase(0.42 * ease(np.clip(tau / 0.5, 0, 1)) + 0.75 * np.gradient(lat7, u) / v, 1 / FPS, 0.05)
    karts = {BOOSTED: drive(u, BOOSTED, s7, lat7, spin=-slide, pitch=0.14 * np.exp(-tau / 0.25) * (u >= ub), roll=0.05 * np.sin(6 * u))}
    for pid, gap, lat in ((12, 5.6, -0.9), (27, 12.2, 1.1), (2, 19.2, -0.9), (4, 26.0, 1.2), (1, 33.0, -0.8)):
        flinch = 0.6 * np.sign(lat) * ease(np.clip((extra - gap + 3.0) / 5.0, 0, 1))
        karts[pid] = drive(u, pid, s0 + v * u + gap, lat + flinch, spin=-0.10 + 0.12 * np.sin(8 * u + pid) * hump((extra - gap + 2) / 5))
    lag = 1.2 * ease(np.clip(tau / 0.45, 0, 1))
    c = tp_arr(s7 - 3.4 - lag, 0.55 * lat7 - 0.3, 1.10); tgt = tp_arr(s7 + 2.4, 0.8 * lat7, 0.52)
    lens = 27.0 - 7.0 * ease(np.clip(tau / 0.35, 0, 1))
    p = make("r1_boost", f, ta, karts, look(c, tgt, lens), [(ub, 0.020, 0.12)], preset=sun_rel(heading_at(4800.0), 20, 14))
    p.cam_rot[:, 2] += 0.13 * ease(np.clip(tau / 0.6, 0, 1)) * np.cos(1.7 * tau)
    return p


def ramp_plan():
    """Kart 9 again. Last time it could fly. Nobody taught it to stop."""
    f, t, ta, u = shot_frames("r1_ramp"); m = len(u)
    uk, uz = au("r1_ramp", "takeoff"), au("r1_ramp", "gone")
    sr, v = 5330.0, 22.0; L = 4.2
    tau = np.clip(u - uk, 0, None); x = np.clip(tau / (uz - uk), 0, 1)
    s9 = sr + L + v * (u - uk) - 3.5 * tau ** 2
    y = np.clip((s9 - sr) / L, 0, 1); onr = (s9 > sr) & (u < uk)
    air = np.where(u < uk, 1.35 * y ** 1.6 * (s9 > sr), 1.35 + 8.0 * tau + 5.0 * tau ** 2 + 2600.0 * np.clip(tau - 1.22, 0, None) ** 3)
    pitch = np.where(onr, 0.42 * y, 0.0) + np.where(u >= uk, 0.42 + 0.75 * ease(np.clip(tau / 0.7, 0, 1)), 0)
    karts = {9: drive(u, 9, s9, 0.0 * u, air=air, pitch=pitch, roll=2 * np.pi * 1.0 * ease(np.clip((tau - 0.25) / 0.8, 0, 1)))}
    for pid, gap, lat in ((14, 6.0, -3.0), (22, 10.5, 3.1), (28, 17.0, -3.2)):
        karts[pid] = drive(u, pid, sr - 6 + v * (u - uk) * 0.8 + 14 - gap, lat + weave(u, pid, 0.2))
    p, H, _ = track_frame(sr, 0.0); yw = float(yaw_from_heading(H[0, 0], H[0, 1]))
    objects = {"ramp": obj(m, xyz(m, p[0]), (0, 0, yw), 1.0)}
    k9 = karts[9][:, :3].copy(); k9[:, 2] += karts[9][:, 4] + 0.4
    e = ease(u_of(u, 0, uk))
    s_c = zero_phase(np.where(u < uk + 0.1, s9 - 4.0 - 0.8 * e, sr + 2.0), 1 / FPS, 0.05); s_c = np.minimum(s_c, sr + 1.4)
    c = tp_arr(s_c, 1.5 - 0.3 * e, 1.05 + 1.2 * ease(u_of(u, uk - 0.35, uk)))
    wide = tp_arr(s_c + 9.0, 0.0, 0.9)
    tgt = blend(blend(wide, k9, 0.45 + 0 * u), k9, ease(u_of(u, uk - 0.10, uk + 0.25)))
    lens = 24.0 + 66.0 * ease(u_of(u, uk + 0.10, uz - 0.25))
    karts9 = {q: 0.0 * u for q in (14, 22, 28)}
    return make("r1_ramp", f, ta, karts, look(c, tgt, lens), [(uk, 0.016, 0.15)], preset=sun_rel(H[0], 35, 14), vis={9: u < uz},
                objects=objects, helmet_yaw=karts9, points={"star": k9})


def ufo_plan():
    """Kart 16, white, alone under the sky. The sky takes it."""
    f, t, ta, u = shot_frames("r1_ufo"); m = len(u)
    ul, us, uz = (au("r1_ufo", k) for k in ("lift", "sucked", "zip"))
    s0, v = 5400.0, 13.0; run = s0 + v * u
    x = u_of(u, ul, us); rise = ease(x) * 0.35 + 0.65 * x ** 2
    H_ = 5.6
    karts = {16: drive(u, 16, run, 0.0 * u, air=H_ * rise * 0.93, spin=2 * np.pi * 1.6 * x ** 1.6, roll=0.45 * np.sin(5.5 * (u - ul)) * (x > 0) * (1 - 0.3 * x),
                       pitch=0.35 * np.sin(4.1 * (u - ul)) * (x > 0))}
    sc = 1 - 0.72 * ease(u_of(u, us - 0.45, us))
    for pid, gap, lat in ((5, -6.0, -2.0), (15, -9.5, 2.0), (27, 14.0, 1.8)):
        karts[pid] = drive(u, pid, run + gap, lat + weave(u, pid, 0.3))
    come = 1 - ease(u_of(u, 0.0, 0.42), "out"); tz = np.clip(u - uz, 0, None)
    pos = tp_arr(run + 9.0 * come + 150.0 * tz ** 2, 0.12 * np.sin(4 * u) + 5.0 * come + 25.0 * tz ** 2, H_ + 5.0 * come + 60.0 * tz ** 2 + 0.10 * np.sin(6 * u))
    objects = {"ufo": obj(m, pos, (0.05 * np.sin(5 * u) + 0.3 * come, 0.05 * np.cos(4 * u) - 0.35 * ease(np.clip(tz / 0.15, 0, 1)), 4.0 * u), 1.0)}
    beam = np.where((u > ul - 0.30) & (u < us + 0.12), 900.0, 0.0)
    e = ease(u_of(u, 0, us))
    c = tp_arr(run + 7.4 - 0.9 * e, 1.3 - 1.0 * e, 0.60 + 0.0 * u)
    tgt = tp_arr(run - 0.2, 0.0, 2.45 + 0.75 * e); tgt[:, 2] += 1.5 * ease(np.clip(tz / 0.3, 0, 1))
    ground = tp_arr(run, 0.0, 0.05)
    return make("r1_ufo", f, ta, karts, look(c, tgt, 23.0), [(ul, 0.006, 0.3), (us, 0.012, 0.1), (uz, 0.02, 0.1)], preset=sun_rel(heading_at(s0), 60, 13),
                vis={16: u < us}, kart_scale={16: np.stack([sc] * 3, 1)}, objects=objects,
                beam_light=np.concatenate([pos - [0, 0, 0.6], beam[:, None]], 1), helmet_yaw={16: 0.8 * np.sin(9 * u) * (u > ul)},
                points={"ufo": pos, "ground": ground})


def shark_plan():
    """Kart 10 runs wide into the gravel and stops, safe. Something is moving under the stones."""
    f, t, ta, u = shot_frames("r1_shark"); m = len(u)
    ust, uf, uc = (au("r1_shark", k) for k in ("stop", "fin", "chomp"))
    p, h, r, edge = gravel_path(); q = p + h * (edge + 15.0) + r * -1.0; z = p[2]
    brake = np.clip(1 - u / ust, 0, 1); d = -9.5 * brake ** 2
    P = q + h * d[:, None]; yaw = np.full(m, float(yaw_from_heading(h[0], h[1])))
    spin = 1.9 * (1 - brake ** 1.7)
    karts = {10: rows_at(u, 10, P, yaw, d, spin=spin, air=0.06 * np.abs(np.sin(18 * u)) * (brake > 0), roll=0.09 * brake * np.sin(9 * u))}
    vis = {10: u < uc + 0.40}
    # the fin: a wide circle, then straight at it
    a = u_of(u, uf, uc - 0.05); ang = 2.5 - 3.4 * a; rad = 4.4 - 3.3 * a ** 1.5
    fp = q + (r * np.cos(ang)[:, None] + h * np.sin(ang)[:, None]) * rad[:, None]; fd = np.gradient(fp, axis=0)
    fp[:, 2] = z + 0.02 - 0.95 * (1 - ease(u_of(u, uf, uf + 0.18))) - 0.9 * ease(u_of(u, uc - 0.14, uc - 0.06))
    late = u > uc + 0.6                                                          # still hungry: the fin comes back up and leaves
    # the shark: out of the ground, mouth first, swallows the kart at the top of the leap, and back down
    tau = u - uc; T = 1.05; y = np.clip((tau + 0.16) / T, 0, 1)
    side = ndir((r * -0.80 + h * 0.60)[None])[0]
    centre = q + side * (-1.9 + 5.6 * y)[:, None]; centre[:, 2] = z - 3.4 + 5.4 * hump(y) + 0.6 * y
    pt = 1.30 * np.cos(np.pi * np.clip(y * 1.02, 0, 1)); sy = float(yaw_from_heading(side[0], side[1]))
    objects = {}
    objects["shark"] = obj(m, centre, (pt, 0.0, sy), 1.12, (y > 0) & (y < 1))
    tl = np.clip(tau - 0.95, 0, None); back_ = q + side * 3.4 + r * (-1.6 + 5.0 * tl)[:, None]
    back_[:, 2] = z + 0.02 - 0.95 * (1 - ease(np.clip(tl / 0.2, 0, 1)))
    fp = splice(fp, back_, late); fy = np.where(late, float(yaw_from_heading(r[0], r[1])), yaw_from_heading(fd[:, 0], fd[:, 1]))
    objects["fin"] = obj(m, fp, (0, 0, fy), 1.15, ((u > uf - 0.02) & (u < uc - 0.05)) | (tau > 0.95))
    gulp = u >= uc
    nose = centre + (side * np.cos(pt)[:, None] + np.stack([0 * u, 0 * u, np.sin(pt)], 1)) * 1.75
    k = splice(karts[10], karts[10], gulp); hold = gulp
    k[hold, 0] = nose[hold, 0]; k[hold, 1] = nose[hold, 1]; k[hold, 4] = nose[hold, 2] - z - 0.25; k[hold, 5] = 0.5 * np.sin(8 * tau[hold]); k[hold, 6] = 0.6
    karts[10] = k
    for pid, gap, lat in ((11, 1.0, 1.0), (23, -14.0, -1.0)):
        karts[pid] = drive(u, pid, 4728.0 + edge - 38.0 + gap + 13.0 * u, lat)
    # what comes back up: one wheel
    tb = np.clip(u - (uc + 0.84), 0, None)
    objects["w25_3"] = obj(m, fly(tb, q + side * 3.2 + [0, 0, 0.0], -side * 1.5 + np.array([0, 0, 6.6]), z + 0.12), (8 * tb, 3 * tb, 0.4), 1.7, tb > 0)
    e = ease(u_of(u, 0, uc)); w = ease(np.clip((tau + 0.10) / 0.35, 0, 1), "out")
    c = q + r * (2.3 + 1.9 * w)[:, None] - h * (-5.0 + 0.9 * e - 3.4 * w)[:, None] + np.array([0, 0, 1.0]) * (1.0 - 0.1 * e)[:, None]
    tgt = P * 1.0; tgt[:, 2] = z + 0.60
    chase = centre.copy(); chase[:, 2] = np.maximum(centre[:, 2], z - 0.5) + 0.6
    tgt = blend(tgt, chase, 0.92 * w)
    tgt = blend(tgt, xyz(m, q + side * 3.0 + [0, 0, 1.15]), ease(u_of(tau, 0.72, 1.0)))
    helm = {10: 0.9 * np.sin(2.6 * (u - ust)) * (u > ust), 11: 0 * u}
    return make("r1_shark", f, ta, karts, look(c, tgt, 25.0), [(uc - 0.12, 0.020, 0.10), (uc + 0.02, 0.040, 0.14), (uc + 0.95, 0.012, 0.1)], vis=vis,
                preset=sun_rel(h, -50, 17), objects=objects, helmet_yaw=helm, points={"wall": xyz(m, q)}, spots=None or {"q": q, "side": side})


FORMATION = ((7, 0.0, 0.0), (28, 1.9, -1.5), (5, 2.2, 1.55), (22, 5.0, -0.2), (23, 5.6, -2.9), (1, 5.9, 2.8), (12, 8.8, 1.4), (2, 9.2, -1.6),
             (15, 12.4, 0.0), (4, 12.9, -3.0), (13, 13.2, 3.0), (14, 16.4, -1.4), (27, 16.8, 1.5), (31, 20.2, 0.1), (11, 25.0, 3.0))


def formation():
    """The order of the last shot, which is also the standing: whoever got the friend boost leads."""
    swap = {7: BOOSTED, BOOSTED: 7}
    return tuple((swap.get(pid, pid), gap, lat) for pid, gap, lat in FORMATION)


def standing():
    """All 32 after part 1: [(kart, seconds behind the leader, None if out)]. The last one out is 16th, the first 32nd."""
    tie = (30, 3, 29, 32, 26, 6)                                    # out in the same moment: the one that was hit first goes last
    out = sorted(OUT_AT, key=lambda p: (-OUT_AT[p], tie.index(p) if p in tie else 0))
    return [(pid, gap / 17.0) for pid, gap, _ in formation()] + [(pid, None) for pid in out]


def final_plan():
    """The fifteen that are left, flat out at the camera; behind them the tyre, the saucer and a fin."""
    f, t, ta, u = shot_frames("r1_final"); m = len(u)
    s0, v = 4075.0, 17.0; run = s0 + v * u
    karts = {pid: drive(u, pid, run - gap + (0.75 if pid not in (22, 23) else 0.3) * np.sin(1.5 * u + 1.7 * pid), lat + weave(u, pid, 0.24, 0.6)) for pid, gap, lat in formation()}
    R = TYRE_R; st = run - 29.0 + 4.0 * ease(u_of(u, 0, u[-1])); hd = track_frame(st)[1]; yw = yaw_from_heading(hd[:, 0], hd[:, 1])
    objects = {"giant": obj(m, tp_arr(st, -1.3, R + bounce((u + 0.12) % 0.62, 0.62, 0.55, 1)), (-(st - st[0]) / R, 0.04 * np.sin(4 * u), yw), 1.0),
               "ufo": obj(m, tp_arr(run - 21.0, 3.4 * np.sin(1.6 * u + 0.5), 9.6 + 0.4 * np.sin(2 * u)), (0.08 * np.sin(3 * u), 0.10 * np.cos(2.3 * u), 3 * u), 1.0),
               "fin": obj(m, tp_arr(run - 9.5, 4.4 + 0.15 * np.sin(5 * u), 0.0), (0, 0, yw + 0.12 * np.sin(6 * u)), 1.3)}
    e = ease(u_of(u, 0, u[-1])); us = au("r1_final", "stamp"); w = ease(u_of(u, us - 0.12, us + 0.05), "in")
    c = tp_arr(run + 5.2 - 0.9 * e - 0.8 * w, 1.1 * np.cos(0.75 * u), 0.85 + 0.55 * e + 0.25 * np.sin(1.1 * u)); tgt = tp_arr(run - 7.0, 0.0, 2.35 - 0.35 * w)
    return make("r1_final", f, ta, karts, look(c, tgt, 24.0 + 3.0 * w), [(us, 0.02, 0.15)] + [(k * 0.62 + 0.5, 0.003, 0.08) for k in range(12)],
                preset=sun_rel(heading_at(s0), 40, 13), objects=objects,
                helmet_yaw={p_: 2.3 * hump((u - 1.0 - 0.45 * i) / 0.8) for i, p_ in enumerate((28, 22, 12, 5, 15, 7))})


PLANS = {"r1_dive": dive_plan, "r1_sit": sit_plan, "r1_go": go_plan, "r1_strike": strike_plan, "r1_door": door_plan, "r1_split": split_plan,
         "r1_stare": stare_plan, "r1_arm": arm_plan, "r1_anvil": anvil_plan, "r1_tyre": tyre_plan, "r1_boost": boost_plan, "r1_ramp": ramp_plan,
         "r1_ufo": ufo_plan, "r1_shark": shark_plan, "r1_final": final_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


# ======================================================================================== particles
SPARK = dict(size=(.01,) * 4, life=(0.2, 0.55), drag=0.8, grav=9.8, alpha=1.0)


def explosion(rng, pos, vel, t, k=1.0):
    """Fireball, rolling smoke, sparks and burning bits."""
    return [_burst(rng, pos, vel, t, int(46 * k), "flame", (1, 6.5), (0.30, 0.62, 0.08, 0.20), (0.22, 0.60), drag=3.0, grav=-1.5, alpha=1.0),
            _burst(rng, pos + [0, 0, 0.3], vel, t + 0.06, int(30 * k), "smoke", (0.8, 4.0), (0.35, 0.65, 0.9, 1.7), (0.9, 2.0), drag=2.2, grav=-1.0, alpha=0.9),
            _burst(rng, pos, vel, t, int(80 * k), "spark", (4, 13), (.01,) * 4, (0.3, 0.9), drag=0.7, grav=9.8, alpha=1.0),
            _burst(rng, pos, vel, t, int(24 * k), "gold", (4, 10), (0.04, 0.07, 0.02, 0.04), (0.4, 1.0), drag=0.9, grav=9.0, alpha=1.0)]


def _nitro(p, pid, rng, t0, t1, rate=1.0):
    out = []
    for sx in (-0.30, 0.30):
        for k, kind in ((380, "flame"), (180, "boost")):
            out.append(_trail(p, pid, (sx, -0.98, 0.34), rng, k * rate, kind, t0, t1, back=0.80, up=0.05, spread=0.03, vs=(0.35, 0.35, 0.25), **FLAME))
    return out


def _column(rng, pos, t0, t1, rate=26, size=(0.10, 0.18, 0.6, 1.1), vel=(0.2, 0.1, 1.1)):
    return [fx.spawn(rng, rng.poisson(rate / 30), np.asarray(pos), vel, tk, (1.0, 1.9), size, "smoke", drag=0.5, grav=-0.15, alpha=0.7,
                     spread=0.10, vspread=(0.2, 0.2, 0.2)) for tk in np.arange(t0, t1, 1 / 30)]


def _smoke(p, pid, rng, t0, t1, rate=80):
    return [_trail(p, pid, (sx, -0.5, 0.05), rng, rate, "smoke", t0, t1, **SMOKE) for sx in (-0.5, 0.5)]


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []
    A = lambda k: float(act(EV[k])); t0, end = p.t[0], p.t[-1]  # noqa: E731
    if n == "r1_dive":
        pos, b = p.karts[BLOWN][0, :3] + [0, 0, 0.45], A("boom")
        out = [fx.exhaust(p, rng, (0.25, 0.6))] + explosion(rng, pos, np.zeros(3), b, 1.5)
        out.append(_burst(rng, pos - [0, 0, 0.35], [0, 0, 0], b, 40, "dust", (5, 10), (0.15, 0.28, 0.6, 1.1), (0.4, 1.0), drag=3.0, alpha=0.8))
    elif n == "r1_sit":
        pos = p.karts[BLOWN][0, :3]
        out = [fx.exhaust(p, rng)] + _column(rng, pos + [0, 0, 1.12], t0 - 0.8, end, 13, (0.03, 0.05, 0.14, 0.26))
        q = p.props["objects"]["body25"][-1, :3]
        out += [_burst(rng, q - [0, 0, 0.5], [0, 0, 0], A("body_falls"), 26, "dust", (1.5, 4), (0.12, 0.2, 0.4, 0.8), (0.4, 0.9), drag=2.6, alpha=0.8),
                _burst(rng, q - [0, 0, 0.4], [0, 0, 1], A("body_falls"), 36, "spark", (2, 7), **SPARK)]
        out += _column(rng, q, A("body_falls"), end, 22)
    elif n == "r1_go":
        g = A("go")
        for pid in range(1, 13):
            out += _smoke(p, pid, rng, g - 0.12, g + 0.6, 110)
        out.append(fx.exhaust(p, rng, (0.2, 0.5)))
    elif n == "r1_strike":
        s = A("strike"); pos, _ = _at(p, 6, s, (0, -0.9, 0.35))
        out = _smoke(p, 6, rng, t0, s, 60) + _smoke(p, 6, rng, s, s + 1.2, 90)
        out += explosion(rng, pos, np.zeros(3), s, 0.55)
        for pid in PINS:
            q = p.karts[pid][-1, :3]; out += _column(rng, q + [0, 0, 0.4], s + 1.0, end, 20)
        out.append(_burst(rng, pos, [0, 0, 1], s, 30, "gold", (3, 9), (0.04, 0.08, 0.02, 0.04), (0.5, 1.1), drag=0.9, grav=7.0, alpha=1.0))
    elif n in ("r1_door", "r1_split"):
        tb = t0
        while tb < end:                                                         # sparks each time the wheels touch
            if n == "r1_door" or tb < A("through") - 0.5:
                pos, v = _at(p, 22, tb, (0.68, 0.0, 0.22)); out.append(_burst(rng, pos, v * 0.85, tb, 34, "spark", (1.5, 6), **SPARK))
            tb += 1 / 3.1
        for pid in (22, 23):
            out += _smoke(p, pid, rng, t0 if n == "r1_door" else A("through") - 0.2, end if n == "r1_door" else A("through") + 0.5, 26 if n == "r1_door" else 80)
        if n == "r1_split":
            out += _nitro(p, 28, rng, t0 + 0.25, end)
            for sx, pid in ((0.68, 22), (-0.68, 23)):
                pos, v = _at(p, pid, A("through"), (sx, 0, 0.25)); out.append(_burst(rng, pos, v * 0.9, A("through") - 0.05, 50, "spark", (2, 8), **SPARK))
    elif n == "r1_stare":
        x = A("crash"); g = gravel_path(); h = g[1]
        for pid in (3, 30):
            d = (p.karts[pid][:, :3] - g[0]) @ h; ins = np.flatnonzero(d > g[3])
            tg = p.t[ins[0]] if len(ins) else x
            out += [_trail(p, pid, (sx, -0.5, 0.05), rng, 60, "dust", tg, x - 0.1, back=0.10, up=0.5, vs=(0.9, 0.9, 0.3), **DUST) for sx in (-0.5, 0.5)]
            pos, _ = _at(p, pid, x, (0, 0.7, 0.4)); out += explosion(rng, pos, h * 1.5, x, 1.1)
            out += _column(rng, p.karts[pid][-1, :3] + [0, 0, 0.4], x + 0.9, end, 24)
    elif n == "r1_arm":
        r_, h1, h2 = A("rip"), A("hit1"), A("hit2")
        pos, v = _at(p, 8, r_, (-0.5, -0.5, 0.25)); out.append(_burst(rng, pos, v * 0.9, r_ - 0.3, 26, "spark", (1, 4), **SPARK))
        out.append(_burst(rng, pos, v * 0.9, r_, 50, "spark", (2, 7), **SPARK))
        out.append(_trail(p, 8, (-0.45, -0.5, 0.03), rng, 190, "spark", r_, end, (.01,) * 4, (0.15, 0.4), back=0.35, up=1.6, vs=(1.2, 1.2, 0.8), drag=0.8, grav=9.8, alpha=1.0))
        out += _smoke(p, 8, rng, r_ + 0.15, end, 70)
        for pid, hh in ((19, h1), (20, h2)):
            pos, v = _at(p, pid, hh - 0.02, (0, -0.6, 0.5)); out += explosion(rng, pos, v * 0.75, hh, 0.7)
            out.append(_trail(p, pid, (0, -0.5, 0.4), rng, 50, "smoke", hh, end, size=(0.12, 0.2, 0.5, 0.9), life=(0.5, 1.0), drag=1.4, grav=-0.3, alpha=0.8))
    elif n == "r1_anvil":
        c = A("clang"); pos = p.karts[17][-1, :3] + [0, 0, 0.1]
        out = [_burst(rng, pos, [0, 0, 0], c, 44, "dust", (4, 9), (0.15, 0.28, 0.5, 1.0), (0.4, 0.9), drag=3.2, alpha=0.85),
               _burst(rng, pos + [0, 0, 0.3], [0, 0, 0], c, 80, "spark", (3, 10), **SPARK), _burst(rng, pos, [0, 0, 1], c, 20, "gold", (3, 7), (0.04, 0.07, 0.02, 0.03), (0.4, 0.8), drag=1.0, grav=7.0, alpha=1.0)]
        out += _column(rng, pos + [0, 0, 0.2], c + 0.3, end, 16)
    elif n == "r1_tyre":
        o = p.props["objects"]["giant"]
        for i in range(0, len(p.t), 2):                                         # dust from under the big tyre
            q = o[i, :3] - [0, 0, TYRE_R - 0.1]
            out.append(fx.spawn(rng, 3, q, [0, 0, 0.9], p.t[i], (0.5, 1.1), (0.2, 0.4, 0.8, 1.5), "dust", drag=2.0, grav=0.2, alpha=0.8, spread=0.9, vspread=(1.5, 1.5, 0.5)))
        for pid, k, _, _ in FLAT:
            pos, v = _at(p, pid, A(k) - 0.03, (0, 0, 0.3))
            out += [_burst(rng, pos, v * 0.8, A(k), 40, "spark", (3, 9), **SPARK), _burst(rng, pos, v * 0.8, A(k), 22, "gold", (3, 7), (0.05, 0.09, 0.02, 0.04), (0.4, 0.9), drag=1.0, grav=7.0, alpha=1.0),
                    _burst(rng, pos, v * 0.6, A(k), 16, "smoke", (2, 5), (0.2, 0.35, 0.6, 1.1), (0.4, 0.8), drag=2.4, alpha=0.9)]
    elif n == "r1_boost":
        b = A("boost"); out = _nitro(p, BOOSTED, rng, b, end) + _smoke(p, BOOSTED, rng, b, end, 85)
        pos, v = _at(p, BOOSTED, b, (0, -1.0, 0.3)); out.append(_burst(rng, pos, v * 0.6, b, 50, "boost", (2, 7), (0.05, 0.10, 0.02, 0.04), (0.2, 0.5), drag=1.5, alpha=1.0))
    elif n == "r1_ramp":
        k, z = A("takeoff"), A("gone"); out = _nitro(p, 9, rng, k - 0.35, z)
        out.append(_trail(p, 9, (0, -0.9, 0.3), rng, 70, "smoke", k - 0.1, z, size=(0.15, 0.25, 0.7, 1.3), life=(0.8, 1.6), back=0.05, up=0.0, drag=1.5, grav=-0.1, alpha=0.9))
        pos, v = _at(p, 9, k, (0, 0, 0.05)); out.append(_burst(rng, pos, v * 0.6, k, 60, "spark", (2, 8), **SPARK))
    elif n == "r1_ufo":
        out = [_trail(p, 16, (0, 0, 0.1), rng, 60, "boost", A("lift") - 0.2, A("sucked"), (0.03, 0.05, 0.02, 0.03), (0.4, 0.8), back=1.0, up=3.0, spread=0.6, vs=(0.6, 0.6, 1.0), drag=0.1, grav=0.0, alpha=1.0)]
        q = p.props["objects"]["ufo"][int(np.argmin(np.abs(p.t - A("sucked")))), :3]
        out.append(_burst(rng, q, track_vel(p, 5), A("sucked"), 30, "boost", (1, 4), (0.05, 0.09, 0.02, 0.03), (0.3, 0.6), drag=0.5, alpha=1.0))
    elif n == "r1_shark":
        c, st = A("chomp"), A("stop"); sp = p.props["spots"]; q = sp["q"]
        out = [_trail(p, 10, (sx, -0.5, 0.05), rng, 80, "dust", t0, st - 0.1, back=0.10, up=0.5, vs=(0.9, 0.9, 0.3), **DUST) for sx in (-0.5, 0.5)]
        out += [_trail(p, 10, (sx, -0.5, 0.05), rng, 120, "gravel", t0, st - 0.15, (0.025, 0.045, 0.02, 0.03), (0.35, 0.7), back=0.3, up=2.6, vs=(1.6, 1.6, 1.2), drag=0.5, grav=9.8, alpha=1.0) for sx in (-0.5, 0.5)]
        o = p.props["objects"]["fin"]
        for i in np.flatnonzero(o[:, 7] > 0):
            out.append(fx.spawn(rng, rng.poisson(1.2), o[i, :3] * [1, 1, 0] + [0, 0, q[2] + 0.05], [0, 0, 1.6], p.t[i], (0.3, 0.6), (0.03, 0.05, 0.02, 0.03), "gravel", drag=0.5, grav=9.8, alpha=1.0, spread=0.12, vspread=(0.9, 0.9, 0.7)))
            out.append(fx.spawn(rng, rng.poisson(0.5), o[i, :3] * [1, 1, 0] + [0, 0, q[2] + 0.05], [0, 0, 0.4], p.t[i], (0.4, 0.8), (0.08, 0.14, 0.3, 0.5), "dust", drag=2.0, grav=0.1, alpha=0.7, spread=0.1, vspread=(0.4, 0.4, 0.2)))
        for tb, w, k in ((c - 0.12, q - sp["side"] * 0.9, 1.0), (c + 0.86, q + sp["side"] * 3.0, 0.8)):              # breaching, diving
            out += [_burst(rng, w, [0, 0, 2.5], tb, int(150 * k), "gravel", (2, 9), (0.03, 0.06, 0.02, 0.04), (0.5, 1.1), drag=0.5, grav=9.8, alpha=1.0),
                    _burst(rng, w, [0, 0, 1.0], tb, int(36 * k), "dust", (2, 7), (0.2, 0.4, 0.7, 1.3), (0.5, 1.1), drag=2.6, alpha=0.85)]
    elif n == "r1_final":
        for pid, gap, lat in formation()[:3]:
            out += _smoke(p, pid, rng, t0, end, 14)
        out += _nitro(p, BOOSTED, rng, t0, end, 0.4)
        o = p.props["objects"]["giant"]
        for i in range(0, len(p.t), 3):
            out.append(fx.spawn(rng, 3, o[i, :3] - [0, 0, TYRE_R - 0.1], [0, 0, 0.9], p.t[i], (0.5, 1.1), (0.2, 0.4, 0.9, 1.7), "dust", drag=2.0, grav=0.2, alpha=0.8, spread=0.9, vspread=(1.5, 1.5, 0.5)))
    return fx.Particles.concat(out)


def track_vel(p, pid):
    return fx.kart_velocity(p.karts[pid], len(p.t) // 2)
