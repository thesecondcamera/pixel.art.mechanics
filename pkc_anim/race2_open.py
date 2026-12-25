"""Plans of the reel "Race 2: entries open" (config/race2_open.yaml): the wildest moments of the track, then the rules.

Helpers are those of pkc_anim.race1 and race1_part2; the clock is part 2's without freezes (`slow` in the config), so slow
motion is made of real in-between frames. Karts carry made-up names ("your-boss"): no participant appears in this reel.
"""
from __future__ import annotations
import math
import os

import numpy as np
import yaml

from pkc_anim import fx
from pkc_anim.formation import _at, _burst, _trail, chase_offset, drive, hump, kart_point, look, obj, rotz, rows_at, tp_arr, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading, zero_phase
from pkc_anim.race1 import SPARK, _column, _nitro, _smoke, blend, explosion, fly, ndir, splice, xyz
from pkc_anim.formation import everywhere, heading_at
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame
from pkc_anim.story import fall, grid_slot, idle, look_around, slot_pose, squash_scale, static_rows, tp, u_of

BOSS, EX, BESTIE, PLAIN, MINE, OLD = 1, 2, 3, 4, 5, 8         # PLAIN: the kart as it is given; MINE: after the garage


def load_cfg():
    with open(os.path.join(ROOT, "config/race2_open.yaml")) as f:
        cfg = yaml.safe_load(f)
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        cfg["palette_hex"] = {k: v["hex"] for k, v in yaml.safe_load(f)["kart_colors"].items()}
    cfg["drivers"] = {k: tuple(v) for k, v in cfg["drivers"].items()}
    d = os.path.join(ROOT, "cache/vo_gemini", "Orus", "fl_race2_open")
    for ln in cfg.get("voice", {}).get("lines", []):
        ln["path"], ln["parts"] = os.path.join(d, f"take_{ln['group']}.wav"), ln["cut"]
        ln["t1"] = ln["t"] + sum(b - a for a, b in ln["cut"]) / ln.get("tempo", 1.0) - 0.05
    return cfg


CFG = load_cfg()
EV, DRIVERS = CFG["events"], CFG["drivers"]
SHOT = {s["name"]: s for s in CFG["shots"]}
CLOCK = [tuple(x) for x in CFG["slow"]]
SLOTS = 22
PROPS = {"neon": ("underglow",),
         "driver8": ("part", OLD, "driver"), "helmet8": ("part", OLD, "helmet"), **{f"pad{k}": ("pad",) for k in range(SLOTS)}}


def configure(cfg):
    """Run these plans on the script of another reel that has the same shots and events (pkc_anim/race3_open.py)."""
    global CFG, EV, DRIVERS, SHOT, CLOCK
    CFG, EV, DRIVERS = cfg, cfg["events"], cfg["drivers"]
    SHOT, CLOCK = {s["name"]: s for s in cfg["shots"]}, [tuple(x) for x in cfg["slow"]]; _CACHE.clear()


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t + CFG["clock0"]
    for a, b, v in CLOCK:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"]); ta = act(t)
    return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev):
    return float(act(EV[ev]) - act(SHOT[name]["t0"]))


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset="back", **props):
    rot = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name)))
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, rot, preset=preset, props=props)


def after(u, x):
    return np.clip(u - x, 0, None)


def right(s):
    return -track_frame(s)[2][0]


# ============================================================================================ shots
def charge_plan():
    """The lens a hand above the tarmac, the whole pack coming at it: karts skim past on both sides."""
    f, ta, u = shot_frames("o_charge"); s0, v = 4215.0, 27.0; run = s0 + v * u; karts = {}
    for pid, gap, lat in ((EX, 0.0, 1.00), (BOSS, 3.6, -1.02), (BESTIE, 7.0, 1.02), (6, 10.2, -0.98), (8, 12.0, 2.6), (7, 13.8, 1.00), (11, 15.6, -2.6), (9, 17.4, -1.00), (14, 21.0, 1.02), (13, 24.2, -1.00), (18, 26.0, 2.5), (20, 28.5, 1.0), (17, 31.5, -1.1)):
        l_ = lat + weave(u, pid, 0.10, 0.9); karts[pid] = drive(u, pid, run - gap, l_, roll=0.03 * np.sin(9 * u + pid), pitch=0.02 * np.sin(13 * u + pid))
    sc = s0 + 2.9 + 5.5 * u; sway = 0.05 * np.sin(4.2 * u); c = tp_arr(sc, sway, 0.30 + 0.05 * np.sin(6 * u)); tgt = tp_arr(sc - 6.0, 0.5 * sway, 0.62)
    p = make("o_charge", f, ta, karts, look(c, tgt, 20.0), [(x, 0.016, 0.10) for x in (0.13, 0.30, 0.46, 0.61, 0.78, 0.95, 1.11, 1.27)], preset=sun_rel(heading_at(s0), 38, 13))
    p.cam_rot[:, 2] += 0.10 * np.sin(4.2 * u + 0.6); return p


def drift_plan():
    """Two karts sideways through the corner, banging wheels; the lens hangs in front of them and swings across."""
    f, ta, u = shot_frames("o_drift"); s0, v = 4795.0, 21.0; run = s0 + v * u; b1, b2 = au("o_drift", "bang1"), au("o_drift", "bang2")
    kick = sum(np.exp(-after(u, b) / 0.12) * (u >= b) for b in (b1, b2)); near = 0.74 + 0.30 * np.abs(np.cos(np.pi * (u - b1) / (b2 - b1) / 1.0 + np.pi / 2)) * 1.2
    sl = 0.62 + 0.14 * np.sin(5 * u)
    karts = {EX: drive(u, EX, run + 0.3, near, spin=-sl - 0.10 * kick, roll=0.05 + 0.07 * kick), BOSS: drive(u, BOSS, run - 0.2 + 0.5 * u, -near, spin=-sl * 0.9 + 0.14 * kick, roll=0.04 - 0.06 * kick)}
    for pid, gap, lat in ((8, 7.0, 0.4), (6, 10.5, -1.5), (7, 14.5, 1.3), (11, 19.0, -0.4)):
        karts[pid] = drive(u, pid, run - gap, lat + weave(u, pid, 0.25), spin=-0.40 + 0.10 * np.sin(4 * u + pid))
    a = 0.62 - 1.30 * ease(u_of(u, 0, u[-1])); r = 3.9 - 0.5 * u; c = tp_arr(run + r * np.cos(a), r * np.sin(a), 0.48 + 0.25 * u); tgt = tp_arr(run, 0.0, 0.46)
    p = make("o_drift", f, ta, karts, look(c, tgt, 22.0), [(b1, 0.020, 0.10), (b2, 0.024, 0.10)], preset=sun_rel(heading_at(4830.0), 50, 14), helmet_yaw={EX: 0.7 * hump((u - 0.35) / 0.5), BOSS: -0.7 * hump((u - 0.45) / 0.5)})
    p.cam_rot[:, 2] += 0.14 * np.cos(2.2 * u); return p


def leap_plan():
    """Behind two karts, very low: a third comes over our head, lands between them and fires its nitro."""
    f, ta, u = shot_frames("o_leap"); s0, v = 4130.0, 23.0; run = s0 + v * u; uk, ul = au("o_leap", "takeoff"), au("o_leap", "touch"); tau = after(u, ul)
    x = np.clip((u - uk) / (ul - uk), 0, 1); rel = -4.2 + 9.6 * (u - uk) / (ul - uk); rel = np.where(u > ul, 5.4 + 1.5 * tau + 20.0 * after(tau, 0.10) ** 1.5, rel); go = 1.6 * ease(np.clip(tau / 0.3, 0, 1)) + 1.5 * tau + 17.0 * after(tau, 0.14) ** 1.5
    air = 2.5 * hump(x) + 0.22 * hump(tau / 0.26) + 0.07 * hump((tau - 0.26) / 0.18)
    k = drive(u, BESTIE, run + rel, 0.0 * u, air=air, pitch=0.38 * np.cos(np.pi * x) * (x > 0) * (x < 1) + 0.12 * np.exp(-after(tau, 0.1) / 0.25) * (tau > 0.1), roll=0.34 * np.sin(2 * np.pi * x) * (x < 1))
    part = 0.45 * ease(np.clip((u - ul + 0.35) / 0.4, 0, 1)); karts = {BESTIE: k}
    for pid, gap, lat in ((8, 4.6, -1.05), (EX, 5.4, 1.10), (6, 12.5, -1.6), (11, 15.0, 1.5), (7, 21.0, 0.2)):
        karts[pid] = drive(u, pid, run + gap, lat + np.sign(lat) * part + weave(u, pid, 0.10))
    c = tp_arr(run + go, 0.12 * np.sin(3 * u) * (u < ul), 0.52 + 0.2 * ease(np.clip(tau / 0.3, 0, 1))); up = np.exp(-((u - 0.55 * (uk + ul)) / 0.30) ** 2); tgt = tp_arr(run + 5.0 + go, 0.0, 0.62 + 1.25 * up)
    p = make("o_leap", f, ta, karts, look(c, tgt, 21.0 - 3.0 * ease(np.clip(after(tau, 0.1) / 0.3, 0, 1))), [(ul, 0.026, 0.12), (ul + 0.12, 0.010, 0.10)], preset=sun_rel(heading_at(s0), 24, 14), helmet_yaw={8: -0.5 * hump((u - 0.5) / 0.7), EX: 0.5 * hump((u - 0.5) / 0.7)})
    p.cam_rot[:, 2] += 0.07 * np.sin(3 * u); return p


def pads(m, on, size=None):
    """on: {slot: (m,) scale}."""
    out = {}
    for k, s in on.items():
        p, yw = slot_pose(k); s = np.broadcast_to(np.asarray(s, float), (m,)); out[f"pad{k}"] = obj(m, p, (0, 0, yw), np.maximum(s, 0.01), s > 0.02)
    return out


def pop(x):
    """0 -> 1 with a little overshoot."""
    x = np.clip(x, 0, 1); return ease(x, "out") + 0.18 * np.sin(np.pi * x) * (1 - x) * 2


def open_plan():
    """A dive over the empty grid; at the bottom of it the boxes light up, all the way to the back."""
    f, ta, u = shot_frames("o_open"); m = len(u); uc = au("o_open", "open"); tau = after(u, uc)
    s1, lat1 = grid_slot(0); p, yw = slot_pose(0); e = ease(u_of(u, 0.0, uc)); w = ease(np.clip((tau - 0.02) / 2.1, 0, 1))
    c = tp_arr(s1 + 24.0 - 17.6 * e + 1.2 * w, 0.4 + 0.45 * lat1 * e + 1.2 * (1 - e), 5.2 - 3.9 * e + 2.5 * w); tgt = tp_arr(s1 + 2.0 - 4.0 * e - 9.0 * w, 0.5 * lat1 * e * (1 - w), 1.1 * e * (1 - w) + 0.1)
    objects = pads(m, {k: pop((tau - 0.045 * k) / 0.22) * (tau > 0.045 * k) for k in range(SLOTS)})
    return make("o_open", f, ta, {}, look(c, tgt, 24.0), [(uc, 0.022, 0.12)], preset=sun_rel(heading_at(s1), 40, 14), objects=objects, points={"slot": np.broadcast_to(p, (m, 3))})


MY_SLOT = 3


def drop_plan():
    """The kart falls into a lit box; the camera swings to its wing."""
    f, ta, u = shot_frames("o_drop"); m = len(u); td, tl = float(act(EV["kart_drop"])), float(act(EV["kart_land"])); p, yw = slot_pose(MY_SLOT)
    h, sq, x = fall(ta, td, tl); r = static_rows(m, p, yw); r[:, 3] += math.radians(8) * (1 - x) * (ta < tl); r[:, 5] = math.radians(-10) * (1 - x) * (ta < tl); r[:, 4] = h + idle(ta, PLAIN) * (ta > tl + 0.4)
    karts = {PLAIN: r}; c_off, t_off = chase_offset(yw, 2.35, 30, 16); c2, _ = chase_offset(yw, 1.95, 27, -6)
    b = ease(u_of(ta, tl + 0.02, tl + 0.70)); push = ease(u_of(ta, tl + 0.60, ta[-1])); s, lat = grid_slot(MY_SLOT)
    c = blend(xyz(m, tp(s - 6.8, lat - 1.6, 0.8)), blend(p + xyz(m, c_off), p + xyz(m, c2), push), b)
    tgt = blend(p + np.stack([0 * u, 0 * u, 0.5 + 0.42 * h], 1), xyz(m, p + t_off), b)
    be = np.where(ta < tl, 700 + 700 * x, 2600 * np.exp(-np.clip(ta - tl, 0, None) / 0.18)); bl = np.concatenate([np.broadcast_to(p + [0, 0, 1.0], (m, 3)), be[:, None]], 1)
    return make("o_drop", f, ta, karts, look(c, tgt, 26.0 + 9.0 * b), [(tl - ta[0], 0.016, 0.09)], vis={PLAIN: ta >= td - 0.02}, kart_scale={PLAIN: squash_scale(sq)}, beam_light=bl,
                objects=pads(m, {k: 1.0 for k in range(SLOTS)}), points={"slot": np.broadcast_to(p, (m, 3))})


def neon_under(rows):
    m = len(rows); return obj(m, rows[:, :3] + [0, 0, 0.015], (0, 0, rows[:, 3]), 1.0)


def neon_light(rows, e=170.0):
    m = len(rows); return np.column_stack([rows[:, :2], rows[:, 2] + 0.22, np.full(m, e)])


def live_plan():
    """The kart of the garage, flat out. It starts at the angle at which the website shows it."""
    f, ta, u = shot_frames("o_live"); m = len(u); s0, v = 4110.0, 21.0; run = s0 + v * u; U = u[-1]
    lat = 0.55 * np.sin(2.1 * u); k = drive(u, MINE, run, lat, spin=0.16 * np.sin(2.1 * u + 1.2)); karts = {MINE: k}
    for pid, gap, la in ((8, 7.0, 2.6), (6, 9.5, -2.5), (11, 14.0, 1.2), (14, 18.0, -1.6)):
        karts[pid] = drive(u, pid, run - gap + 0.8 * np.sin(1.3 * u + pid), la + weave(u, pid, 0.2))
    a = 0.55 - 2.05 * ease(u_of(u, 0.25, U)); r = 3.7 - 0.5 * ease(u_of(u, 0, 0.6 * U))                          # round the front to the other side
    c = tp_arr(run + r * np.cos(a), 0.7 * lat + r * np.sin(a), 1.35 - 0.75 * ease(u_of(u, 0, 1.0))); tgt = tp_arr(run + 0.05, 0.85 * lat, 0.50)
    p = make("o_live", f, ta, karts, look(c, tgt, 25.0), preset=sun_rel(heading_at(s0), 60, 16), objects={"neon": neon_under(k)}, beam_light=neon_light(k), helmet_yaw={MINE: -0.8 * hump((u - 0.35) / 1.3)})
    p.cam_rot[:, 2] += 0.08 * np.sin(2.2 * u); return p


def code_plan():
    """Stuck behind five karts, until a friend's comment lands."""
    f, ta, u = shot_frames("o_code"); m = len(u); ub = au("o_code", "boost"); s0, v = 4690.0, 15.0
    tau = after(u, ub); extra = 13.0 * tau ** 1.25; s = s0 + v * u + extra
    lat = zero_phase(np.interp(extra, [0, 3, 6, 9, 12.5, 16, 19.5, 23, 27, 31, 40], [0.0, 0.9, 1.5, 0.3, -1.6, -0.6, 1.4, 0.6, -1.5, -0.2, 0.6]), 1 / FPS, 0.08) + 0.5 * np.sin(1.7 * u) * (u < ub)
    slide = zero_phase(0.42 * ease(np.clip(tau / 0.5, 0, 1)) + 0.75 * np.gradient(lat, u) / v * (tau > 0), 1 / FPS, 0.05)
    k = drive(u, MINE, s, lat, spin=-slide, pitch=0.14 * np.exp(-tau / 0.25) * (u >= ub), roll=0.05 * np.sin(6 * u) * (u >= ub)); karts = {MINE: k}
    for pid, gap, la in ((8, 5.8, -0.9), (14, 12.2, 1.1), (6, 19.2, -0.9), (11, 26.0, 1.2), (18, 33.0, -0.8)):
        flinch = 0.6 * np.sign(la) * ease(np.clip((extra - gap + 3.0) / 5.0, 0, 1)); karts[pid] = drive(u, pid, s0 + v * u + gap, la + flinch + weave(u, pid, 0.2) * (u < ub), spin=0.12 * np.sin(8 * u + pid) * hump((extra - gap + 2) / 5))
    lag = 1.2 * ease(np.clip(tau / 0.45, 0, 1)); c = tp_arr(s - 3.5 - lag, 0.55 * lat - 0.3 + 0.5 * np.sin(0.8 * u) * (u < ub), 1.22); tgt = tp_arr(s + 2.4, 0.8 * lat, 0.66)
    p = make("o_code", f, ta, karts, look(c, tgt, 26.0 - 6.0 * ease(np.clip(tau / 0.35, 0, 1))), [(ub, 0.022, 0.12)], preset=sun_rel(heading_at(4760.0), 20, 14), objects={"neon": neon_under(k)}, beam_light=neon_light(k))
    p.cam_rot[:, 2] += 0.13 * ease(np.clip(tau / 0.6, 0, 1)) * np.cos(1.7 * tau); return p


def again_plan():
    """Race 1 left somebody sitting on the grid without a kart. The new one arrives from above."""
    f, ta, u = shot_frames("o_again"); m = len(u); td, tl = float(act(EV["kart2_drop"])), float(act(EV["kart2_land"])); p, yw = slot_pose(1); R = rotz(yw)
    h, sq, x = fall(ta, td, tl); r = static_rows(m, p, yw); r[:, 4] = h + idle(ta, OLD) * (ta > tl + 0.4); r[:, 5] = 0.07 * (1 - x) * (ta < tl); land = ta >= tl; ul = tl - ta[0]
    up = ease(u_of(ta, td - 0.25, td)); no = 0.6 * np.sin(4.4 * u) * hump((u - 0.15) / 1.3)
    sit = np.stack([np.full(m, p[0]), np.full(m, p[1]), np.full(m, p[2] - 0.17)], 1); lean = -0.10 * up; neck = xyz(m, R @ np.array([0.0, -0.34, 0.78]))
    objects = pads(m, {k: 1.0 for k in range(SLOTS)}) | {"driver8": obj(m, sit, (lean, 0, yw), 1.0, ~land), "helmet8": obj(m, sit + neck, (lean + 0.55 * up, 0, yw + no), 1.0, ~land)}
    karts = {OLD: r}
    for k, pid in ((0, 6), (3, 11), (4, 14), (5, 7), (7, 20), (8, 13)):
        a, y2 = slot_pose(k); q = static_rows(m, a, y2); q[:, 4] = idle(ta, pid); karts[pid] = q
    stare = {}
    for k, pid in ((0, 6), (3, 11), (5, 7)):
        a, y2 = slot_pose(k); d = rotz(y2).T @ (p - a); stare[pid] = float(np.clip(math.atan2(-d[0], d[1]), -1.5, 1.5)) * ease(u_of(u, 0.1, 0.5))
    e = ease(u_of(u, 0, ul)); w = ease(u_of(ta, tl, tl + 0.8))
    c = p + (R @ np.array([0.50, 3.25, 0.95])) + (R @ np.array([-0.4, -0.75, -0.10])) * e[:, None] + (R @ np.array([0.6, 0.75, 0.2])) * w[:, None]
    tgt = p + np.stack([0 * u, 0 * u, 0.74 + 0.0 * u], 1)
    hide = {OLD: {"driver": ~land, "helmet": ~land}}
    return make("o_again", f, ta, karts, look(c, tgt, 26.0), [(ul, 0.022, 0.10)], vis={OLD: ta >= td - 0.02}, preset=sun_rel(R @ np.array([0, 1, 0.0]), 42, 15), hide_parts=hide, objects=objects,
                kart_scale={OLD: squash_scale(sq)}, helmet_yaw=stare | {OLD: 0.5 * np.sin(9 * after(ta, tl)) * np.exp(-after(ta, tl) / 0.5)}, points={"sitter": xyz(m, p + [0, 0, 1.12])})


FREE = 0                                                                    # the box that is still empty


def final_plan():
    """Everybody is there, engines running. Only one box is free."""
    f, ta, u = shot_frames("o_final"); m = len(u); uc, uk = au("o_final", "click9"), au("o_final", "look"); karts, helm = {}, {}
    order = [None, EX, BOSS, BESTIE, 6, 9, 8, 7, 11, 10, 14, 13, 15, 12, 17, 16, 18, 19, 20, 21, 22]
    p, yw = slot_pose(FREE); s, lat = grid_slot(FREE); e = ease(u_of(u, 0, 2.0)); w = ease(u_of(u, uk - 0.2, u[-1]))
    c = tp_arr(s + 14.0 - 7.2 * e - 0.6 * w, 0.30 * lat * e, 2.9 - 1.45 * e - 0.15 * w); tgt = tp_arr(np.full(m, s - 3.5) + 1.0 * e, 0.62 * lat * e, 0.35 + 0.25 * w)
    for k, pid in enumerate(order):
        if pid is None:
            continue
        a, y2 = slot_pose(k); r = static_rows(m, a, y2); rev = np.maximum(np.sin(2.2 * u + 1.3 * k), 0) ** 6; r[:, 4] = 1.6 * idle(ta, pid) + 0.006 * rev * np.abs(np.sin(70 * u)); karts[pid] = r
        d = rotz(y2).T @ (c[-1] - a); there = float(np.clip(math.atan2(-d[0], d[1]), -1.2, 1.2))
        helm[pid] = look_around(ta, pid, 0.6) * (1 - ease(u_of(u, uk - 0.1, uk + 0.12))) + there * ease(u_of(u, uk - 0.1 + 0.012 * k, uk + 0.12 + 0.012 * k))
    tau = after(u, uc); pulse = 1.0 + 0.07 * np.sin(9 * u) + 0.25 * np.exp(-tau / 0.12) * (u >= uc); objects = pads(m, {FREE: pulse})
    bl = np.concatenate([np.broadcast_to(p + [0, 0, 1.0], (m, 3)), (420 + 260 * np.sin(9 * u) + 1500 * np.exp(-tau / 0.2) * (u >= uc))[:, None]], 1)
    return make("o_final", f, ta, karts, look(c, tgt, 26.0), [(uc, 0.014, 0.10)], preset=sun_rel(heading_at(s), 38, 14), objects=objects, helmet_yaw=helm, beam_light=bl, points={"slot": np.broadcast_to(p, (m, 3))})


PLANS = {"o_charge": charge_plan, "o_drift": drift_plan, "o_leap": leap_plan, "o_open": open_plan, "o_drop": drop_plan, "o_live": live_plan, "o_code": code_plan, "o_again": again_plan, "o_final": final_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


# ======================================================================================== particles
def _ring(rng, q, t, n=20, speed=7.0, kind="dust", size=(0.2, 0.4, 0.8, 1.4), vel=(0, 0, 0)):
    out = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        d = np.array([math.cos(a), math.sin(a), 0.0]); out.append(fx.spawn(rng, 4, q + d * 0.8, d * speed + np.asarray(vel) + [0, 0, 0.7], t, (0.4, 0.9), size, kind, drag=2.8, alpha=0.9, spread=0.2, vspread=(1.2, 1.2, 0.6)))
    return out


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; A = lambda k: float(act(EV[k])); t0, end = p.t[0], p.t[-1]       # noqa: E731
    O = p.props.get("objects", {})
    if n == "o_charge":
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0 - 0.3, end, 9)
            out.append(_trail(p, pid, (0, -0.9, 0.06), rng, 26, "spark", t0, end, (0.02, 0.03, 0.01, 0.01), (0.15, 0.35), back=0.5, up=0.8, spread=0.3, vs=(0.8, 0.8, 0.6), drag=0.8, grav=9.8, alpha=1.0))
    elif n == "o_drift":
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0 - 0.3, end, 130 if pid in (BOSS, EX) else 40)
        for k in ("bang1", "bang2"):
            q, v = _at(p, EX, A(k), (0.6, 0.0, 0.22)); w, _ = _at(p, BOSS, A(k), (-0.6, 0.0, 0.22)); out += [_burst(rng, (q + w) / 2, v * 0.85, A(k), 70, "spark", (2, 8), **SPARK), _burst(rng, (q + w) / 2, v * 0.85, A(k), 16, "gold", (2, 6), (0.05, 0.08, 0.02, 0.03), (0.3, 0.7), drag=1.0, grav=7.0, alpha=1.0)]
    elif n == "o_leap":
        c = A("touch"); q, v = _at(p, BESTIE, c, (0, 0, 0.05)); out = [_burst(rng, q, v * 0.8, c, 90, "spark", (3, 10), **SPARK), _burst(rng, q, v * 0.7, c, 30, "dust", (2, 5), (0.15, 0.3, 0.6, 1.1), (0.4, 0.9), drag=2.4, alpha=0.8)] + _nitro(p, BESTIE, rng, c + 0.10, end, 1.4)
        for pid in p.karts:
            out += _smoke(p, pid, rng, c if pid == BESTIE else t0, end, 40 if pid == BESTIE else 18)
    elif n in ("o_open", "o_final"):
        c = A("open" if n == "o_open" else "click9"); q = slot_pose(0 if n == "o_open" else FREE)[0]; out = _ring(rng, q, c, 18, 6.0, "boost", (0.07, 0.12, 0.02, 0.04))
        if n == "o_final":
            for pid in p.karts:
                out.append(_trail(p, pid, (0.28, -0.88, 0.36), rng, 7, "exhaust", t0 - 0.8, end, (0.04, 0.07, 0.16, 0.30), (0.5, 1.1), back=0.4, up=0.3, spread=0.03, vs=(0.15, 0.15, 0.1), drag=1.2, grav=-0.2, alpha=0.6))
    elif n in ("o_drop", "o_again"):
        c, slot = (A("kart_land"), MY_SLOT) if n == "o_drop" else (A("kart2_land"), 1); q = slot_pose(slot)[0]
        out = _ring(rng, q, c, 22, 6.0) + [_burst(rng, q + [0, 0, 0.2], [0, 0, 1], c, 46, "boost", (2, 7), (0.05, 0.09, 0.02, 0.04), (0.3, 0.8), drag=1.0, grav=4.0, alpha=1.0)]
        if n == "o_again":
            out += _column(rng, q + [0, 0, 0.9], t0 - 1.0, A("kart2_drop"), 12, (0.03, 0.05, 0.14, 0.26))
    elif n == "o_live":
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 34 if pid == MINE else 16)
        out.append(_trail(p, MINE, (0, -1.0, 0.2), rng, 70, "boost", t0, end, (0.04, 0.07, 0.02, 0.03), (0.2, 0.5), back=0.3, up=0.3, spread=0.35, vs=(0.5, 0.5, 0.5), drag=1.0, grav=1.0, alpha=1.0))
    elif n == "o_code":
        b = A("boost"); out = _nitro(p, MINE, rng, b, end, 1.4) + _smoke(p, MINE, rng, b, end, 80)
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, b if pid == MINE else end, 14)
    return fx.Particles.concat(out)
