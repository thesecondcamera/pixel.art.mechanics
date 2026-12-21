"""Plans of the "Formation lap" reel (config/formation.yaml): slapstick on the way to the grid.

Same Plan format and renderer as the trailer, plus:
  * freeze frames: inside a card window the action clock stops. The held frames are not rendered (the
    compositor shows the last rendered frame), so a freeze costs nothing. plan.t is ACTION time; the
    global frame index is output time.
  * props (pkc_render.props) in plan.props["objects"], kart parts that come off in plan.props["hide_parts"].
  * particles per shot in particles(plan), used by pkc_anim.fx.FX through its `builder` argument.

Karts are known by number; usernames come from the local roster (never committed: the repository is public).
"""
from __future__ import annotations
import json
import math
import os

import numpy as np
import yaml

from pkc_anim import fx
from pkc_anim.motion import body_motion, ease, impact_shake, yaw_from_heading
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame, track_value, wheel_display
from pkc_anim.story import (camera, chase_offset, fall, grid_slot, idle, lerp, look_around, slot_pose, squash_scale,
                            static_rows, tp, u_of)

NUMBER = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen"]
COM = 0.34                      # m: height of a kart's centre of mass (tumbling karts turn about it)


# ------------------------------------------------------------------------------------------- config
def load_cfg(path=os.path.join(ROOT, "config/formation.yaml")):
    """The reel config with the roster merged in: cfg["drivers"] = {kart: (username, colour)}, voice texts filled."""
    with open(path) as f:
        cfg = yaml.safe_load(f)
    rp = os.path.join(ROOT, cfg["roster"])
    if os.path.exists(rp):
        with open(rp) as f:
            drivers = {k["kart"]: (k["username"], k["color"]) for k in json.load(f)["karts"]}
    else:                                       # no roster on this machine (tests, a fresh clone): example names
        cols = ["blue", "red", "purple", "cyan", "blue", "pink", "purple", "green", "silver", "red", "black", "blue",
                "purple", "purple"]
        drivers = {i + 1: (f"example-{i + 1}", c) for i, c in enumerate(cols)}
    nk = cfg["new_kart"]
    cfg["real_karts"] = sorted(drivers)
    drivers[nk["pid"]] = (nk["username"], nk["color"])
    cfg["drivers"] = drivers
    nick, np_ = {}, os.path.join(ROOT, cfg["nicknames"])
    if os.path.exists(np_):
        with open(np_) as f:
            nick = yaml.safe_load(f) or {}
    names = {f"n{i}": nick.get(i, f"Kart {NUMBER[i]}") for i in range(1, 15)}
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        cfg["palette_hex"] = {k: v["hex"] for k, v in yaml.safe_load(f)["kart_colors"].items()}
    return cfg


CFG = load_cfg()
EV = CFG["events"]
DRIVERS = CFG["drivers"]
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = sorted(tuple(EV[k]) for k in CFG["cards"] if k.endswith("_card"))
PROPS = {"banana1": ("banana",), "wrench": ("wrench",), "wheel5": ("wheel", 5),
         **{f"tyre{i}": ("tyre", i % 2 == 0) for i in range(21)}}
NEW = CFG["new_kart"]["pid"]


def act(t):
    """Output time -> action time (the clock stops inside a freeze)."""
    t = np.asarray(t, float)
    out = t.copy()
    for a, b in FREEZES:
        out = out - np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    """Rendered frames of a shot: (global frame index, output time, action time, u = action s since the cut)."""
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    keep = np.ones(len(f), bool)
    for a, b in FREEZES:
        first = int(math.ceil(a * FPS - 1e-6))
        keep &= ~((f > first) & (t < b))
    f, t = f[keep], t[keep]
    ta = act(t)
    ta = ta[0] + np.arange(len(ta)) / FPS                      # exactly one frame of action per rendered frame
    return f, t, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    """An event as u of shot `name` (action seconds since its cut)."""
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


# --------------------------------------------------------------------------------------- kart motion
def rot_xyz(rx, ry):
    """Ry @ Rx for arrays (the chassis Euler order): (m, 3, 3)."""
    cx, sx, cy, sy = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry)
    z, o = np.zeros_like(cx), np.ones_like(cx)
    Rx = np.stack([np.stack([o, z, z], -1), np.stack([z, cx, -sx], -1), np.stack([z, sx, cx], -1)], -2)
    Ry = np.stack([np.stack([cy, z, sy], -1), np.stack([z, o, z], -1), np.stack([-sy, z, cy], -1)], -2)
    return Ry @ Rx


def rows_at(u, pid, P, yaw, dist, spin=0.0, air=0.0, pitch=0.0, roll=0.0, buzz=True):
    """Plan rows from world positions and headings. spin (rad, + = left) is added to the yaw; pitch and roll
    of any size turn the kart about its centre of mass."""
    m = len(u)
    full = lambda x: np.broadcast_to(np.asarray(x, float), (m,)).copy()  # noqa: E731
    spin, air, pitch, roll = map(full, (spin, air, pitch, roll))
    v = np.abs(np.gradient(dist, u)) if m > 2 else np.zeros(m)
    bm = body_motion(u, yaw, v, pid)
    r = np.zeros((m, 10))
    r[:, :3] = P
    y = np.unwrap(yaw) + spin
    off = np.array([0, 0, COM]) - rot_xyz(pitch, roll) @ np.array([0, 0, COM])
    c, s = np.cos(y), np.sin(y)
    r[:, 0] += c * off[:, 0] - s * off[:, 1]; r[:, 1] += s * off[:, 0] + c * off[:, 1]
    r[:, 3] = y
    r[:, 4] = air + off[:, 2] + (bm["dz"] if buzz else 0.0)
    r[:, 5] = pitch + bm["pitch"]; r[:, 6] = roll + bm["roll"]
    r[:, 7] = wheel_display(dist); r[:, 8] = np.clip(bm["steer"], -0.5, 0.5); r[:, 9] = bm["lean"]
    return r


def drive(u, pid, s, lat, **kw):
    """A kart following the track: arc length s(u), offset lat(u) (+ = right of travel)."""
    s = np.broadcast_to(np.asarray(s, float), u.shape); lat = np.broadcast_to(np.asarray(lat, float), u.shape)
    P, H, _ = track_frame(s, lat)
    ds = np.gradient(s, u); dl = np.gradient(lat, u)
    yaw = yaw_from_heading(H[:, 0], H[:, 1]) - np.arctan2(dl, np.maximum(np.abs(ds), 3.0))
    return rows_at(u, pid, P, yaw, s, **kw)


def integrate(u, v):
    """Distance from a speed profile, 0 at u = 0."""
    v = np.broadcast_to(np.asarray(v, float), u.shape)
    d = np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(u))])
    return d - np.interp(0.0, u, d)


def weave(u, pid, amp=0.8, hz=0.55):
    """Tyre-warming zigzag, each kart on its own phase."""
    ph = (pid * 2.399) % (2 * math.pi)
    return amp * np.sin(2 * np.pi * hz * u + ph)


def hump(x):
    """Parabola 0-1-0 over x in [0, 1], 0 outside."""
    x = np.asarray(x, float)
    return np.where((x > 0) & (x < 1), 4 * x * (1 - x), 0.0)


def bounce(tau, T=0.42, h=0.35, n=4, k=0.45):
    """Height of a bouncing object after its first touch at tau = 0."""
    out = np.zeros_like(tau); t0 = 0.0
    for _ in range(n):
        out += h * hump((tau - t0) / T)
        t0 += T; T *= math.sqrt(k); h *= k
    return out


def obj(m, pos, rot=(0, 0, 0), scale=1.0, vis=True):
    o = np.zeros((m, 8))
    o[:, :3] = pos
    for k in range(3):
        o[:, 3 + k] = rot[k]
    o[:, 6] = scale; o[:, 7] = vis
    return o


def look(cam_pos, target, lens):
    m = len(cam_pos)
    return np.concatenate([cam_pos, target, np.broadcast_to(np.asarray(lens, float), (m,))[:, None]], 1)


def everywhere(karts, vis=None):
    return {p: (np.ones(len(r), bool) if vis is None or p not in vis else vis[p]) for p, r in karts.items()}


def heading_at(s):
    return track_frame(s)[1][0]


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, **props):
    rot = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name)))
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, rot, preset=preset or "back", props=props)


# ============================================================================================ shots
def hook_plan():
    """Head-on: two karts wheel to wheel, coming at us. They touch on the hit; kart 2 climbs over kart 12's
    wheel, barrel-rolls at the lens (freeze) and lands beside us, still going."""
    f, t, ta, u = shot_frames("fl_hook")
    uh, ul = au("fl_hook", "hit"), au("fl_hook", "land")
    s0, tau = 5545.0, u - uh
    x = np.clip(tau / (ul - uh), 0, 1)
    close = ease(u_of(u, 0.1, uh), "in")
    s2 = s0 + 16.0 * tau
    lat2 = 1.25 - 0.55 * close + 0.75 * np.clip(tau, 0, None)
    s12 = s0 - 0.25 + integrate(u, np.where(tau < 0, 16.0, np.maximum(16.0 - 9.0 * tau, 5.0))) - 16.0 * uh
    lat12 = -1.25 + 0.60 * close - 1.9 * np.clip(tau, 0, None) ** 1.2
    karts = {
        2: drive(u, 2, s2, lat2, air=2.15 * hump(x) + 0.16 * hump((tau - (ul - uh)) / 0.26),
                 roll=2 * np.pi * ease(x) * (tau > 0), pitch=0.30 * hump(x)),
        12: drive(u, 12, s12, lat12, spin=-2 * np.pi * 1.35 * ease(np.clip(tau / 1.5, 0, 1), "out") * (tau > 0)),
    }
    for pid, gap, lat in ((10, 8.0, 0.4), (4, 13.0, -2.4), (1, 17.5, 1.9), (8, 23.0, -0.6), (3, 29.0, 2.2)):
        dodge = np.sign(lat or 1) * 1.6 * ease(u_of(u, uh + 0.15, uh + 0.9))
        karts[pid] = drive(u, pid, s0 + 16.0 * tau - gap, lat + dodge + weave(u, pid, 0.45, 0.7))
    d = np.interp(u, [0, uh, uh + 0.42, ul, u[-1] + 0.01], [5.6, 4.0, 3.5, 3.0, 1.5])
    c = tp_arr(s2 + d, -0.10 + 0.0 * u, 0.46 + 0.18 * ease(u_of(u, uh, uh + 0.3)))
    k2 = karts[2][:, :3] + np.stack([0 * u, 0 * u, COM + 2.15 * hump(x)], 1)
    mid = tp_arr(s2, 0.0, 0.45)
    w = 0.75 * ease(u_of(u, uh + 0.02, uh + 0.30))
    cam = look(c, mid * (1 - w)[:, None] + k2 * w[:, None], 25.0 + 2.0 * ease(u_of(u, 0, uh)))
    return make("fl_hook", f, ta, karts, cam, [(uh, 0.020, 0.10), (ul, 0.014, 0.09)],
                preset=sun_rel(heading_at(s0), 38, 15))


def tp_arr(s, lat=0.0, up=0.0):
    return track_frame(s, lat, up)[0]


FPV = ((12, 5.6, -1.35), (4, 7.6, 1.35), (7, 16.5, 1.25), (8, 19.0, -1.40), (6, 28.0, -1.30), (9, 30.5, 1.40),
       (3, 40.0, 1.25), (1, 42.5, -1.30))


def fpv_plan():
    """A racing drone flies head-on through the oncoming pack: every kart whips past, name first."""
    f, t, ta, u = shot_frames("fl_fpv")
    s0, v = 5330.0, 12.0
    karts = {pid: drive(u, pid, s0 + v * u - gap, lat + weave(u, pid, 0.28, 0.8)) for pid, gap, lat in FPV}
    s_c = s0 - 4.5 * u
    sway = 0.22 * np.sin(2 * np.pi * 0.42 * u)
    c = tp_arr(s_c, sway, 1.10 + 0.25 * np.sin(2 * np.pi * 0.36 * u + 1.0))
    tgt = tp_arr(s_c - 9.0, -0.6 * sway, 0.40)
    p = make("fl_fpv", f, ta, karts, look(c, tgt, 29.0), preset=sun_rel(heading_at(s0), 40, 15))
    p.cam_rot[:, 2] += 0.12 * np.sin(2 * np.pi * 0.42 * u + 0.5)                      # banking like a drone
    return p


CHASE = ((13, 5.2, -0.72), (14, 5.5, 0.72), (10, 11.5, 1.5), (11, 12.5, -1.6), (5, 18.5, -0.9), (2, 20.0, 1.3))


def chase_plan():
    """The same drone from behind: 13 and 14 bang wheels right in front of us, then it climbs over the rest."""
    f, t, ta, u = shot_frames("fl_chase")
    s0, v = 5400.0, 13.0
    bang = 0.20 * np.abs(np.sin(2 * np.pi * 1.35 * u))
    karts = {}
    for pid, gap, lat in CHASE:
        l_ = lat + (np.sign(lat) * (bang - 0.06) if pid in (13, 14) else weave(u, pid, 0.5, 0.7))
        karts[pid] = drive(u, pid, s0 + v * u + gap, l_)
    g = ease(u_of(u, 0.2, u[-1]))
    c = tp_arr(s0 + (v + 0.0) * u + 1.9 + 11.5 * g, 0.55 * np.sin(2.2 * u), 1.25 + 1.0 * g)
    tgt = tp_arr(s0 + v * u + 6.6 + 12.0 * g, 0.0, 0.45)
    return make("fl_chase", f, ta, karts, look(c, tgt, 25.0), preset="back")


def kart_point(rows, local):
    """World positions of a kart-local point (yaw only), plan heights."""
    c, s = np.cos(rows[:, 3]), np.sin(rows[:, 3])
    return np.stack([rows[:, 0] + c * local[0] - s * local[1], rows[:, 1] + s * local[0] + c * local[1],
                     rows[:, 2] + rows[:, 4] + local[2]], 1)


def wheel_plan():
    """Kart 8 pulls alongside with a wrench. Kart 5's rear wheel comes off, rolls ahead and passes the leader."""
    f, t, ta, u = shot_frames("fl_wheel")
    uo, ul = au("fl_wheel", "wheel_off"), au("fl_wheel", "wheel_leads")
    s0, v = 4130.0, 14.0
    tau = np.clip(u - uo, 0, None); off = u >= uo
    lead_gap = 8.6
    s5 = s0 + v * u - 0.9 * tau ** 1.6
    wob = 0.10 * np.sin(2 * np.pi * 3.2 * tau) * np.exp(-tau / 0.7) * off
    drop = ease(np.clip(tau / 0.10, 0, 1)) * off
    s8 = s0 + v * u - 1.3 + 0.9 * ease(u_of(u, 0, uo)) - 1.4 * ease(np.clip(tau / 1.2, 0, 1))
    karts = {
        5: drive(u, 5, s5, 0.95 + 0.25 * np.sin(3.1 * tau) * off, spin=wob,
                 roll=0.13 * drop, pitch=0.085 * drop, air=-0.055 * drop),
        8: drive(u, 8, s8, -0.72 - 0.75 * ease(np.clip(tau / 0.8, 0, 1))),
        1: drive(u, 1, s0 + v * u + lead_gap, -0.5 + weave(u, 1, 0.25, 0.5)),
        3: drive(u, 3, s0 + v * u + lead_gap + 9.0, 1.4 + weave(u, 3, 0.4, 0.6)),
    }
    # the wheel (kart 5's right rear) accelerates away: beside the leader at wheel_leads, then P1
    k = (lead_gap + 0.4) / (ul - uo) ** 1.15
    sw = s0 + v * u - 0.5 + np.minimum(k * tau ** 1.15, lead_gap + 1.6 + 0.5 * tau)
    latw = 1.46 - 0.75 * ease(np.clip(tau / 1.4, 0, 1))
    pw = tp_arr(sw, latw, 0.282 + bounce(tau, 0.30, 0.42, 6, 0.62))
    yw = yaw_from_heading(*track_frame(sw)[1][:, :2].T)
    wheel = obj(len(u), pw, (-wheel_display(sw) / 0.282, 0.10 * np.sin(9 * tau) * np.exp(-tau), yw), 1.3, off)
    # kart 8's wrench: raised beside the helmet, then waved in triumph
    hand = kart_point(karts[8], (0.42, 0.05, 0.62))
    swing = 0.35 + 0.35 * np.sin(2 * np.pi * 2.2 * u)
    wr = obj(len(u), hand, (0.0, swing, karts[8][:, 3]), 1.0)
    g = ease(u_of(u, uo + 0.25, ul + 0.1))
    c = tp_arr(s0 + v * u - 3.9 + 7.6 * g, 0.35 + 0.05 * g, 1.65 - 0.45 * g)
    tgt = tp_arr(s0 + v * u + 1.8 + 7.0 * g, 0.12 - 0.05 * g, 0.42)
    hide = {5: {"wheel_RR": off}}
    helm = {8: -0.9 * ease(u_of(u, 0.15, 0.45)) * (1 - ease(u_of(u, uo + 0.5, uo + 0.9)))}
    return make("fl_wheel", f, ta, karts, look(c, tgt, 25.0), [(uo, 0.008, 0.08)],
                preset=sun_rel(heading_at(s0), 60, 20), objects={"wheel5": wheel, "wrench": wr}, hide_parts=hide,
                helmet_yaw=helm, points={"wheel": pw + [0, 0, 0.42]})


def banana_plan():
    """Low camera on the tarmac: kart 3 lobs a banana over its shoulder, it bounces to a stop in front of us,
    kart 10 finds it. Kart 11 drives past as if nothing had happened."""
    f, t, ta, u = shot_frames("fl_banana")
    ut, us = au("fl_banana", "throw"), au("fl_banana", "slip")
    sb, v = 3905.0, 12.0
    m = len(u)
    s3 = sb - 1.5 + v * (u - ut)
    k3 = drive(u, 3, s3, -0.95 + 0.0 * u)
    i = int(np.argmin(np.abs(u - ut)))
    p0 = kart_point(k3, (0.30, -0.5, 0.95))[i]; pb = tp(sb, 0.10, 0.0)
    T = us - ut - 0.42
    x = np.clip((u - ut) / T, 0, 1)
    fly = p0 * (1 - x)[:, None] + pb * x[:, None]; fly[:, 2] += 1.9 * hump(x)
    fly[:, 2] += bounce(u - ut - T, 0.22, 0.20, 2, 0.4)
    tau = np.clip(u - us, 0, None)
    hit = u >= us
    # squirted out from under the tyre, up and over the camera
    fly = np.where(hit[:, None], pb + (tp(sb + 5.5, 1.7, 0.0) - pb) * tau[:, None] / 1.0
                   + np.stack([0 * u, 0 * u, 4.6 * tau - 4.9 * tau ** 2], 1), fly)
    fly[:, 2] = np.maximum(fly[:, 2], pb[2])
    yb = yaw_from_heading(*heading_at(sb)[:2])
    ban = obj(m, fly, (np.where(hit, 9 * tau, 11.0 * (1 - x)), np.where(hit, 5 * tau, 0), yb + 0.4 + 6 * (1 - x)), 1.5, u >= ut)
    s10 = sb - 0.5 + np.where(hit, v * tau - 3.3 * tau ** 2, v * (u - us))
    spin = 2 * np.pi * 2.25 * ease(np.clip(tau / 1.55, 0, 1), "out")
    karts = {3: k3,
             10: drive(u, 10, s10, 0.10 - 0.95 * ease(np.clip(tau / 0.8, 0, 1)), spin=spin,
                       roll=0.10 * np.sin(spin) * hit, air=0.05 * hump(tau / 0.35)),
             11: drive(u, 11, sb - 1.0 + 13.0 * (u - us - 0.95), 2.7 + 0.0 * u),
             13: drive(u, 13, sb - 1.0 + 14.0 * (u - us - 1.35), -3.6 + 0.0 * u)}
    c = np.broadcast_to(tp(sb + 6.5, 0.80, 0.40), (m, 3)).copy()
    k10 = karts[10][:, :3] + [0, 0, 0.4]
    tgt0 = np.broadcast_to(tp(sb - 2.0, -0.05, 0.75), (m, 3))
    w = 0.95 * ease(u_of(u, us, us + 0.35)) * (1 - ease(u_of(u, us + 0.75, us + 1.1)))
    tgt = tgt0 * (1 - w)[:, None] + k10 * w[:, None]
    lens = 39.0 - 15.0 * ease(u_of(u, us + 0.05, us + 0.35))                          # snap wide on the slip
    # long lens on the thrower, then on the banana in the air: the first two seconds were the flattest of the reel
    w3 = 1 - ease(u_of(u, ut + 0.02, ut + 0.30)); wb = ease(u_of(u, ut + 0.02, ut + 0.30)) * (1 - ease(u_of(u, us - 0.30, us - 0.02)))
    tgt = tgt + (k3[:, :3] + [0, 0, 0.55] - tgt) * w3[:, None] + (fly + [0, 0, 0.10] - tgt) * (0.75 * wb)[:, None]
    lens = lens + (92.0 - 39.0) * (1 - ease(u_of(u, 0.05, ut + 0.12))) + 14.0 * wb
    cam = look(c, tgt, lens)
    vis = {3: s3 < sb + 9.0, 10: s10 < sb + 8.6, 11: s3 > 0, 13: s3 > 0}
    return make("fl_banana", f, ta, karts, cam, [(us, 0.010, 0.08)], vis=vis, preset=sun_rel(heading_at(sb), 40, 16),
                objects={"banana1": ban})


def gravel_path():
    """Straight on at the Parabolica: (origin, heading, right, distance along it to the track edge)."""
    s0, lat0 = 4728.0, 0.8
    P, H, L = track_frame(s0, lat0)
    p, h, r = P[0], H[0], -L[0]
    for d in np.arange(2.0, 120.0, 0.5):
        q = p + h * d
        s = s0 + np.arange(0, 140.0, 1.0)
        Q, _, L2 = track_frame(s)
        j = int(np.argmin(np.linalg.norm(Q[:, :2] - q[:2], axis=1)))
        lat = float(np.dot((q - Q[j])[:2], -L2[j][:2]))
        if -lat > float(track_value("width_right", s[j])) + 0.9 or lat > float(track_value("width_left", s[j])) + 0.9:
            return p, h, r, d
    raise ValueError("the straight never leaves the track")


def gravel_plan():
    """Kart 6 forgets to turn: off the kerb, through the gravel in a cloud, into the tyre wall. The others make
    the corner in the background."""
    f, t, ta, u = shot_frames("fl_gravel")
    ug, ui = au("fl_gravel", "gravel_in"), au("fl_gravel", "tyres")
    p, h, r, edge = gravel_path()
    m = len(u); v0 = 17.0
    v = np.where(u < ug, v0, np.maximum(v0 - 5.0 * (u - ug), 8.0)); v = np.where(u >= ui, 0.0, v)
    d = integrate(u, v); d = d - np.interp(ug, u, d) + edge
    di = float(np.interp(ui, u, d))
    tau = np.clip(u - ui, 0, None)
    d = np.where(u >= ui, di + 0.9 * ease(np.clip(tau / 0.16, 0, 1), "out"), d)
    rough = ((u > ug) & (u < ui)).astype(float)
    side = 0.35 * np.sin(5.0 * (u - ug)) * rough
    P = p + h * d[:, None] + r * side[:, None]
    yaw = np.full(m, float(yaw_from_heading(h[0], h[1])))
    bump = rough * (0.10 * np.abs(np.sin(15 * u)) + 0.05 * np.abs(np.sin(26 * u + 1)))
    k6 = rows_at(u, 6, P, yaw, d, spin=0.16 * np.sin(6.0 * (u - ug)) * rough + 0.35 * ease(np.clip(tau / 0.4, 0, 1)),
                 air=bump + 0.30 * hump(tau / 0.45), pitch=rough * 0.07 * np.sin(17 * u) + 0.34 * hump(tau / 0.5),
                 roll=rough * 0.08 * np.sin(13 * u) + 0.12 * ease(np.clip(tau / 0.4, 0, 1)))
    s_c = 4728.0 + d
    karts = {6: k6}
    for pid, gap, lat in ((14, 7.0, 1.6), (13, 13.0, 2.4), (12, 19.0, 1.8)):
        karts[pid] = drive(u, pid, s_c[0] + gap + 17.0 * u, lat)
    # tyre wall across the path: 7 columns of 3
    rng = np.random.default_rng(6)
    objects = {}
    base = p + h * (di + 1.35)
    for i in range(21):
        col, lay = i % 7, i // 7
        q = base + r * (col - 3) * 0.74 + np.array([0, 0, 0.12 + 0.235 * lay])
        near = math.exp(-((col - 3) / 1.7) ** 2)
        vel = h * rng.uniform(2.0, 5.5) * near + r * ((col - 3) * 1.3 + rng.uniform(-1.0, 1.0)) * near
        up = (3.0 + 2.6 * lay + rng.uniform(0, 1.6)) * near
        Tl = (up + math.sqrt(up ** 2 + 2 * 9.8 * 0.235 * lay)) / 9.8
        tt = np.minimum(tau, Tl)
        pos = q + vel * tt[:, None] + np.stack([0 * u, 0 * u, up * tt - 4.9 * tt ** 2], 1)
        w = rng.uniform(-9, 9, 2) * near
        objects[f"tyre{i}"] = obj(m, pos, (w[0] * tt, w[1] * tt, rng.uniform(0, 6)), 1.0)
    # chase camera that stops short of the crash
    dc = np.minimum(d - 4.6 + 0.9 * ease(u_of(u, 0, ui)), di - 3.6)
    c = p + h * dc[:, None] + r * (-0.75 + 0.5 * ease(u_of(u, 0, ui)))[:, None] + np.array([0, 0, 1.0]) * (1.35 + 0.0 * u)[:, None]
    tgt = p + h * (dc + 6.0)[:, None] + np.array([0, 0, 0.55])
    look6 = k6[:, :3] + [0, 0, 0.55]
    tgt = 0.5 * tgt + 0.5 * look6
    return make("fl_gravel", f, ta, karts, look(c, tgt, 25.0), [(ug, 0.006, 0.12), (ui, 0.022, 0.11)],
                preset=sun_rel(h, -50, 17), objects=objects,
                points={"wall": np.broadcast_to(base, (m, 3))})


def fly_plan():
    """Kart 9 comes over our head and over karts 4 and 13, hanging in the sun (freeze) before it lands."""
    f, t, ta, u = shot_frames("fl_fly")
    uk, ul = au("fl_fly", "takeoff"), au("fl_fly", "fly_land")
    s0, v = 5440.0, 14.0
    x = np.clip((u - uk) / (ul - uk), 0, 1)
    rel = -3.8 + 13.4 * (u - uk) / (ul - uk)
    air = 0.55 * (u < uk) + 0.0
    air = np.where(u < uk, 0.0, 2.75 * hump(x)) + 0.18 * hump((u - ul) / 0.25)
    duck = {4: 0.25 * ease(u_of(u, 0.75, 1.0)), 13: -0.25 * ease(u_of(u, 0.75, 1.0))}
    karts = {4: drive(u, 4, s0 + v * u + 5.4, -1.15 + weave(u, 4, 0.15)),
             13: drive(u, 13, s0 + v * u + 6.4, 1.25 + weave(u, 13, 0.15)),
             9: drive(u, 9, s0 + v * u + rel, 0.05 + 0.0 * u, air=air, pitch=0.42 * np.cos(np.pi * x) * (x > 0) * (x < 1),
                      roll=0.30 * np.sin(2 * np.pi * x) * (x < 1)),
             14: drive(u, 14, s0 + v * u + 17.0, 2.0 + weave(u, 14, 0.4)),
             1: drive(u, 1, s0 + v * u + 21.0, -1.7 + weave(u, 1, 0.4))}
    c = tp_arr(s0 + v * u, 0.0, 0.62)
    zt = 1.0 + 1.15 * np.exp(-((u - 1.15) / 0.42) ** 2)
    tgt = tp_arr(s0 + v * u + 5.0, 0.0, zt)
    return make("fl_fly", f, ta, karts, look(c, tgt, 22.0), [(ul, 0.012, 0.10)], preset="back",
                helmet_yaw={4: duck[4], 13: duck[13]})


def calm_plan():
    """The music stops. Kart 11, indicating nothing, driving normally; it looks at us, then at the road."""
    f, t, ta, u = shot_frames("fl_calm")
    s0, v = 5600.0, 8.0
    karts = {11: drive(u, 11, s0 + v * u, 0.0 * u)}
    c = tp_arr(s0 + v * u + 1.75, 1.95, 0.62); tgt = tp_arr(s0 + v * u + 0.05, 0.0, 0.50)
    helm = {11: -0.75 * ease(u_of(u, 0.12, 0.30)) * (1 - ease(u_of(u, 0.55, 0.72)))}
    return make("fl_calm", f, ta, karts, look(c, tgt, 30.0), preset=sun_rel(heading_at(s0), 60, 14), helmet_yaw=helm)


SLOT = 14                                                     # the new kart's grid slot (0-based): P15


def grid_karts(t, n=14):
    out = {}
    for k in range(n):
        p, yw = slot_pose(k)
        r = static_rows(len(t), p, yw); r[:, 4] = idle(t, k + 1)
        out[k + 1] = r
    return out


def glow_rows(t, e=12.0):
    p, y = slot_pose(SLOT)
    pulse = e * (1 + 0.45 * np.cos(2 * np.pi * (t - EV["phone_in"]) / 0.77))
    return np.concatenate([np.broadcast_to(np.r_[p, y], (len(t), 4)), pulse[:, None]], 1)


def grid_plan():
    """Behind the comment demo: the grid, engines idling, and one glowing empty slot in the foreground."""
    f, t, ta, u = shot_frames("fl_grid")
    s, lat = grid_slot(SLOT)
    karts = grid_karts(ta)
    e = ease(u_of(u, 0, u[-1]))
    c = lerp(tp(s - 9.5, 0.4, 2.6), tp(s - 7.8, 0.6, 2.2), e)
    tgt = np.broadcast_to(tp(s + 14.0, 0.6, 0.4), (len(u), 3))
    p = slot_pose(SLOT)[0]
    beam = 600.0 * ease(u_of(t, EV["phone_out"] - 0.1, SHOT["fl_grid"]["t1"]))
    bl = np.concatenate([np.broadcast_to(p + [0, 0, 1.0], (len(u), 3)), beam[:, None]], 1)
    return make("fl_grid", f, ta, karts, look(c, tgt, 26.0), slot_glow=glow_rows(ta), beam_light=bl,
                helmet_yaw={q: look_around(ta, q) for q in karts}, points={"slot": np.broadcast_to(p, (len(u), 3))})


def drop_plan():
    """The gold kart falls onto the slot, on the beat; we swing round to its wing (YOUR-NAME). Then a banana
    lands on it: welcome to the championship."""
    f, t, ta, u = shot_frames("fl_drop")
    m = len(u)
    td, tl, tb = (float(act(EV[k])) for k in ("kart_drop", "kart_land", "banana_bonk"))
    p, yw = slot_pose(SLOT)
    h, sq, x = fall(ta, td, tl)
    r = static_rows(m, p, yw)
    r[:, 3] += math.radians(8) * (1 - x) * (ta < tl); r[:, 5] = math.radians(-10) * (1 - x) * (ta < tl)
    bonk = np.clip(ta - tb, 0, None)
    r[:, 4] = h + idle(ta, NEW) * (ta > tl + 0.4); r[:, 5] -= 0.05 * np.exp(-bonk / 0.10) * (ta >= tb)
    karts = grid_karts(ta); karts[NEW] = r
    c_off, t_off = chase_offset(yw, 2.15, 32, 14)
    c_off2, _ = chase_offset(yw, 1.75, 30, 6)
    b = ease(u_of(ta, tl + 0.05, tl + 0.75)); push = ease(u_of(ta, tl + 0.75, ta[-1]))
    s, lat = grid_slot(SLOT)
    a_loc = tp(s - 6.8, lat - 1.6, 0.8)
    c = lerp(np.broadcast_to(a_loc, (m, 3)), lerp(p + c_off, p + c_off2, push), b)
    drop_look = p + np.stack([0 * u, 0 * u, 0.5 + 0.42 * h], 1)
    tgt = drop_look * (1 - b)[:, None] + (p + t_off)[None] * b[:, None]
    # banana: off the helmet, onto the ground
    T = 0.62
    xb = np.clip((ta - (tb - T)) / T, 0, 1)
    head = p + rotz(yw) @ np.array([0.0, -0.22, 1.02]); start = p + rotz(yw) @ np.array([1.6, 5.0, 2.2])
    pos = start * (1 - xb)[:, None] + head * xb[:, None]; pos[:, 2] += 1.3 * hump(xb)
    out = head + (rotz(yw) @ np.array([-1.6, -0.5, 0.0])) * bonk[:, None] + np.stack([0 * u, 0 * u, 2.0 * bonk - 4.9 * bonk ** 2], 1)
    pos = np.where((ta >= tb)[:, None], out, pos); pos[:, 2] = np.maximum(pos[:, 2], p[2])
    ban = obj(m, pos, (10 * ta, 4 * bonk, yw), 0.85, ta > tb - T)
    be = np.where(ta < tl, 700 + 700 * x, 2600 * np.exp(-np.clip(ta - tl, 0, None) / 0.18))
    bl = np.concatenate([np.broadcast_to(p + [0, 0, 1.0], (m, 3)), be[:, None]], 1)
    plan = make("fl_drop", f, ta, karts, look(c, tgt, 26.0 + 12.0 * b), [(tl - ta[0], 0.014, 0.09), (tb - ta[0], 0.005, 0.06)],
                vis={NEW: ta >= td - 0.02}, kart_scale={NEW: squash_scale(sq)}, beam_light=bl, objects={"banana1": ban},
                points={"slot": np.broadcast_to(p, (m, 3))})
    return plan


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def code_plan():
    """Slow orbit behind the kart on pole: its owner's name on the wing under the secret-code ticket."""
    f, t, ta, u = shot_frames("fl_code")
    karts = grid_karts(ta)
    p, yw = slot_pose(0)
    e = u / u[-1]
    cs, tg = [], []
    for k in range(len(u)):
        co, to = chase_offset(yw, 3.05 - 0.35 * e[k], 20, -20 + 34 * float(ease(e[k])))
        cs.append(p + co); tg.append(p + to + np.array([0, 0, 0.62]))
    helm = {1: 1.1 * ease(u_of(u, 0.3, 0.7)) * (1 - ease(u_of(u, 1.6, 2.0))) - 1.1 * ease(u_of(u, 2.3, 2.7))}
    return make("fl_code", f, ta, karts, look(np.array(cs), np.array(tg), 27.0), preset="back", helmet_yaw=helm)


def boost_plan():
    """Kart 7 sits behind five karts; the friend's code lands; it lights up and goes through all of them."""
    f, t, ta, u = shot_frames("fl_boost")
    ub = au("fl_boost", "boost")
    s0, v = 5290.0, 14.0
    tau = np.clip(u - ub, 0, None)
    extra = np.minimum(16.0 * tau ** 1.35, 200.0) * 1.05
    s7 = s0 + v * u + extra
    field = ((12, 6.5, -0.9), (4, 13.0, 1.2), (10, 20.0, -1.3), (3, 27.5, 1.1), (1, 35.0, -1.0))
    lat7 = np.interp(extra, [0, 5, 10, 13, 17, 20, 24, 27, 31, 35, 45], [0.2, 0.9, 0.6, -0.9, -0.7, 0.9, 0.7, -0.9, -0.6, 1.0, 0.4])
    from pkc_anim.motion import zero_phase
    lat7 = zero_phase(lat7, 1 / FPS, 0.07)
    karts = {7: drive(u, 7, s7, lat7, pitch=0.16 * np.exp(-tau / 0.25) * (u >= ub), air=0.05 * np.exp(-tau / 0.25) * (u >= ub))}
    for pid, gap, lat in field:
        flinch = 0.55 * np.sign(lat) * ease(np.clip((extra - gap + 3.0) / 6.0, 0, 1))
        karts[pid] = drive(u, pid, s0 + v * u + gap, lat + flinch)
    lag = 1.5 * ease(np.clip(tau / 0.45, 0, 1))
    c = tp_arr(s7 - 3.3 - lag, 0.55 * lat7, 1.12)
    tgt = tp_arr(s7 + 3.0, 0.75 * lat7, 0.50)
    lens = 27.0 - 8.0 * ease(np.clip(tau / 0.35, 0, 1))
    return make("fl_boost", f, ta, karts, look(c, tgt, lens), [(ub, 0.016, 0.12)], preset="back")


def final_plan():
    """What reached the grid. Wrecks under the damage report; the lost wheel rolls in, wobbles, falls over."""
    f, t, ta, u = shot_frames("fl_final")
    m = len(u)
    uf = au("fl_final", "wheel_falls")
    karts = grid_karts(ta)
    P = {k: slot_pose(k - 1) for k in range(1, 16)}
    wreck = {2: dict(roll=np.pi, air=0.12), 5: dict(roll=0.13, pitch=0.085, air=-0.055), 6: dict(spin=0.5, pitch=-0.05),
             9: dict(pitch=-0.42, air=0.20), 10: dict(spin=1.75), 13: dict(spin=np.pi), 3: dict(spin=-0.35)}
    for pid, kw in wreck.items():
        p, yw = P[pid]
        r = rows_at(ta, pid, np.broadcast_to(p, (m, 3)), np.full(m, yw), np.zeros(m), buzz=False, **kw)
        r[:, 4] += idle(ta, pid); karts[pid] = r
    karts[12][:, 3] += 2.2 * u                                             # still spinning
    p, yw = P[15]
    karts[NEW] = static_rows(m, p, yw); karts[NEW][:, 4] = idle(ta, NEW)
    scale = {4: np.broadcast_to([1.12, 1.08, 0.55], (m, 3))}
    objects = {}
    rng = np.random.default_rng(3)
    p6 = P[6][0]
    for i in range(8):
        a = i * 2.4; rr = 0.0 if i < 1 else rng.uniform(1.0, 1.5)
        z = 0.98 if i < 1 else 0.12
        objects[f"tyre{i}"] = obj(m, p6 + np.array([rr * math.cos(a), rr * math.sin(a), z]),
                                  (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), a), 1.0)
    p8, y8 = P[8]
    objects["wrench"] = obj(m, kart_point(karts[8], (0.42, 0.05, 0.62)), (0.0, 0.35 + 0.3 * np.sin(9 * u), y8), 1.0)
    # the wheel: rolls across the start line in front of the grid, wobbles down like a coin
    s_l = LAP - 8.6
    tau = u - uf
    x = np.clip(u / uf, 0, 1)
    lat = 6.0 - 6.6 * (1 - (1 - x) ** 1.8)
    tilt = 0.10 * np.sin(7 * u) * (tau < 0) + (np.pi / 2) * np.clip(tau / 0.42, 0, 1) ** 2 * (tau >= 0)
    tilt = np.minimum(tilt, np.pi / 2) - 0.16 * np.abs(np.sin(20 * tau)) * np.exp(-np.clip(tau - 0.42, 0, None) / 0.18) * (tau > 0.42)
    hw = yaw_from_heading(*heading_at(LAP)[:2])
    z = 0.217 * np.cos(np.clip(tilt, -1, np.pi / 2)) + 0.07 * np.abs(np.sin(np.clip(tilt, -1, np.pi / 2)))
    pos = tp_arr(np.full(m, s_l), lat, z)
    objects["wheel5"] = obj(m, pos, (-(6.0 - lat) / 0.217, tilt, hw + np.pi / 2), 1.0)
    e = ease(u_of(u, 0, u[-1]))
    c = lerp(tp(LAP - 4.6, 0.4, 1.05), tp(LAP - 3.6, 0.2, 1.55), e)
    tgt = np.broadcast_to(tp(LAP - 24.0, 0.0, 1.9), (m, 3))
    return make("fl_final", f, ta, karts, look(c, tgt, 25.0), [(uf + 0.42, 0.004, 0.05)], preset=sun_rel(heading_at(LAP - 4), 38, 14),
                kart_scale=scale, objects=objects, hide_parts={5: {"wheel_RR": np.ones(m, bool)}},
                helmet_yaw={q: look_around(ta, q, 0.5) for q in karts if q not in (2,)})


PLANS = {"fl_hook": hook_plan, "fl_fpv": fpv_plan, "fl_chase": chase_plan, "fl_wheel": wheel_plan,
         "fl_banana": banana_plan, "fl_gravel": gravel_plan, "fl_fly": fly_plan, "fl_calm": calm_plan,
         "fl_grid": grid_plan, "fl_drop": drop_plan, "fl_code": code_plan, "fl_boost": boost_plan,
         "fl_final": final_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


# ======================================================================================== particles
def _burst(rng, pos, vel, t, n, kind, speed, size, life, **kw):
    out = []
    for _ in range(n):
        d = rng.normal(0, 1, 3); d /= np.linalg.norm(d); d[2] = abs(d[2])
        out.append(fx.spawn(rng, 1, pos, np.asarray(vel) + d * rng.uniform(*speed), t, life, size, kind, **kw))
    return fx.Particles.concat(out)


def _trail(plan_, pid, local, rng, rate, kind, t0, t1, size, life, back=0.2, up=0.4, spread=0.05, vs=(0.5, 0.5, 0.3), **kw):
    """Particles from a kart-local point between action times t0 and t1."""
    rows = plan_.karts[pid]; out = []
    for i in np.flatnonzero((plan_.t >= t0) & (plan_.t <= t1)):
        n = rng.poisson(rate / FPS)
        p = fx.local_point(rows[i], local); p[2] += rows[i, 4]
        out.append(fx.spawn(rng, n, p, fx.kart_velocity(rows, i) * back + [0, 0, up], plan_.t[i], life, size, kind,
                            spread=spread, vspread=vs, **kw))
    return fx.Particles.concat(out)


def _at(plan_, pid, t, local=(0, 0, 0.3)):
    i = int(np.argmin(np.abs(plan_.t - t))); rows = plan_.karts[pid]
    p = fx.local_point(rows[i], local); p[2] += rows[i, 4]
    return p, fx.kart_velocity(rows, i)


SMOKE = dict(size=(0.10, 0.18, 0.5, 0.95), life=(0.6, 1.2), drag=1.4, grav=-0.35, alpha=0.8)
DUST = dict(size=(0.10, 0.20, 0.45, 0.95), life=(0.5, 1.1), drag=2.0, grav=0.2, alpha=0.85)
FLAME = dict(size=(0.10, 0.17, 0.02, 0.05), life=(0.10, 0.24), drag=1.0, grav=0.0, alpha=1.0)


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name)))
    n = p.name; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i]))  # noqa: E731
    end = p.t[-1]
    if n == "fl_hook":
        h, l_ = A("hit"), A("land")
        pos, v = _at(p, 2, h, (-0.6, 0.3, 0.25))
        q, vq = _at(p, 2, l_, (0, 0, 0.05))
        return fx.Particles.concat([
            _burst(rng, pos, v * 0.8, h, 46, "spark", (2, 8), (.01,) * 4, (0.25, 0.6), drag=0.8, grav=9.8, alpha=1.0),
            _trail(p, 12, (0.5, -0.5, 0.05), rng, 90, "smoke", h, end, **SMOKE),
            _trail(p, 12, (-0.5, -0.5, 0.05), rng, 90, "smoke", h, end, **SMOKE),
            _burst(rng, q, vq * 0.7, l_, 34, "spark", (2, 7), (.01,) * 4, (0.2, 0.5), drag=0.8, grav=9.8, alpha=1.0),
            _burst(rng, q, vq * 0.5, l_, 16, "dust", (1, 3), (0.1, 0.16, 0.4, 0.8), (0.4, 0.9), drag=2.4, alpha=0.7)])
    if n == "fl_chase":
        out = []
        for k in range(8):                                             # each bang of 13 and 14
            tb = p.t[0] + k * 0.5 / 1.35
            if tb < end:
                pos, v = _at(p, 13, tb, (0.68, 0.0, 0.2))
                out.append(_burst(rng, pos, v * 0.85, tb, 14, "spark", (1, 5), (.01,) * 4, (0.2, 0.45), drag=0.8, grav=9.8, alpha=1.0))
        return fx.Particles.concat(out)
    if n == "fl_wheel":
        o = A("wheel_off"); pos, v = _at(p, 5, o, (0.5, -0.5, 0.2))
        return fx.Particles.concat([
            _burst(rng, pos, v * 0.9, o, 26, "spark", (1.5, 5), (.01,) * 4, (0.2, 0.5), drag=0.8, grav=9.8, alpha=1.0),
            _trail(p, 5, (0.45, -0.5, 0.03), rng, 170, "spark", o, end, (.01,) * 4, (0.15, 0.4), back=0.35, up=1.6,
                   vs=(1.2, 1.2, 0.8), drag=0.8, grav=9.8, alpha=1.0),
            _trail(p, 5, (0.45, -0.5, 0.05), rng, 26, "smoke", o, end, (0.06, 0.1, 0.25, 0.45), (0.4, 0.8), drag=1.6, grav=-0.3, alpha=0.6)])
    if n == "fl_banana":
        s = A("slip")
        return fx.Particles.concat([_trail(p, 10, (sx, -0.5, 0.05), rng, 120, "smoke", s, s + 1.1, **SMOKE) for sx in (-0.5, 0.5)]
                                   + [_burst(rng, _at(p, 10, s)[0], [0, 0, 1], s, 14, "gold", (2, 5), (0.03, 0.05, 0.02, 0.03),
                                             (0.3, 0.6), drag=1.0, grav=7.0, alpha=1.0)])
    if n == "fl_gravel":
        g, i_ = A("gravel_in"), A("tyres")
        pos, v = _at(p, 6, i_, (0, 0.9, 0.3))
        return fx.Particles.concat(
            [_trail(p, 6, (sx, -0.5, 0.05), rng, 75, "dust", g, i_ - 0.12, back=0.10, up=0.5, vs=(0.9, 0.9, 0.3), **DUST) for sx in (-0.5, 0.5)]
            + [_trail(p, 6, (sx, -0.5, 0.05), rng, 130, "gravel", g, i_ + 0.05, (0.025, 0.045, 0.02, 0.03), (0.35, 0.7), back=0.3,
                      up=3.0, vs=(1.6, 1.6, 1.2), drag=0.5, grav=9.8, alpha=1.0) for sx in (-0.5, 0.5)]
            + [_burst(rng, pos, [0, 0, 1], i_, 20, "dust", (3, 7), (0.12, 0.22, 0.45, 0.8), (0.4, 0.9), drag=2.6, alpha=0.6)])
    if n == "fl_fly":
        l_ = A("fly_land"); q, vq = _at(p, 9, l_, (0, 0, 0.05))
        return fx.Particles.concat([
            _burst(rng, q, vq * 0.8, l_, 40, "spark", (2, 7), (.01,) * 4, (0.2, 0.5), drag=0.8, grav=9.8, alpha=1.0),
            _burst(rng, q, vq * 0.6, l_, 18, "dust", (1, 3), (0.1, 0.2, 0.5, 0.9), (0.4, 0.8), drag=2.4, alpha=0.75)])
    if n in ("fl_grid", "fl_code"):
        return fx.exhaust(p, rng)
    if n == "fl_drop":
        pos = p.karts[NEW][-1, :3]
        return fx.Particles.concat([fx.impact(rng, pos, A("kart_land"))])
    if n == "fl_boost":
        b = A("boost"); out = []
        for sx in (-0.30, 0.30):
            for k, kind in ((190, "flame"), (90, "boost")):
                out.append(_trail(p, 7, (sx, -0.98, 0.34), rng, k * 2, kind, b, end, back=0.80, up=0.05, spread=0.03, vs=(0.35, 0.35, 0.25), **FLAME))
        pos, v = _at(p, 7, b, (0, -1.0, 0.3))
        out.append(_burst(rng, pos, v * 0.6, b, 40, "boost", (2, 6), (0.05, 0.10, 0.02, 0.04), (0.2, 0.5), drag=1.5, alpha=1.0))
        out += [_trail(p, 7, (sx, -0.5, 0.05), rng, 70, "smoke", b, b + 0.7, **SMOKE) for sx in (-0.5, 0.5)]
        return fx.Particles.concat(out)
    if n == "fl_final":
        out = [fx.exhaust(p, rng)]
        for pid, rate in ((2, 26), (9, 18), (10, 14), (6, 14)):                 # columns of smoke from the wrecks
            pos = p.karts[pid][0, :3]
            for tk in np.arange(p.t[0] - 2.0, end, 1 / 30):
                out.append(fx.spawn(rng, rng.poisson(rate / 30), pos + [0, 0, 0.5], [0.2, 0.1, 1.1], tk, (1.4, 2.4),
                                    (0.10, 0.18, 0.6, 1.1), "smoke", drag=0.5, grav=-0.15, alpha=0.65, spread=0.12, vspread=(0.2, 0.2, 0.2)))
        return fx.Particles.concat(out)
    return None
