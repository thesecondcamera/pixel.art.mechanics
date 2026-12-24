"""Plans of the reel "Race 1, part 2" (config/race1_part2.yaml): 15 karts, 12 eliminations, a duel, a photo finish.

Helpers and Plan format are those of pkc_anim.race1. The clock is one step more general: the action runs at the speed
given by `slow` in the config (0 inside the freeze cards, whose frames are not rendered), so slow motion is made of real
in-between frames. plan.t is ACTION time, the frame index is output time. Karts are known by number only; 0 is the friend.
"""
from __future__ import annotations
import json
import math
import os

import numpy as np
import yaml
from scipy.interpolate import PchipInterpolator

from pkc_anim import fx
from pkc_anim.formation import COM, DUST, FLAME, _at, _burst, _trail, bounce, drive, everywhere, heading_at, hump, integrate, kart_point, look, obj, rotz, rows_at, tp_arr, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading, zero_phase
from pkc_anim.race1 import (COLORS, SPARK, TYRE_R, _column, _nitro, _smoke, bangs, blend, drop_to, explosion, fly, link_rot, ndir, splice, standing as standing_part1,
                            tumbling, xyz)
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame
from pkc_anim.story import lerp, static_rows, tp, u_of

LEFT = [1, 2, 4, 5, 7, 11, 12, 13, 14, 15, 22, 23, 27, 28, 31]          # who starts part 2
WINNER, RIVAL, NORMAL, FRIEND = 23, 22, 11, 0


# ------------------------------------------------------------------------------------------- config
def _yaml(path, default):
    path = os.path.join(ROOT, path)
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return yaml.safe_load(f) or default


def load_cfg():
    cfg = _yaml("config/race1_part2.yaml", {})
    rp = os.path.join(ROOT, cfg["roster"])
    if os.path.exists(rp):
        with open(rp) as f:
            cfg["drivers"] = {k["kart"]: (k["username"], k["color"]) for k in json.load(f)["karts"]}
    else:                                                 # a fresh clone, tests: example names
        cfg["drivers"] = {i: (f"example-{i}", COLORS[i % len(COLORS)]) for i in range(1, 33)}
    nick = _yaml(cfg["nicknames"], {})
    cfg["friend"] = _yaml(cfg["friend"], {"spoken": "A friend", "username": "your-friend", "code": "PKC-??????"})
    cfg["drivers"][FRIEND] = (cfg["friend"]["username"], "cyan")
    names = {f"n{i}": nick.get(i, f"Kart {i}") for i in LEFT} | {"friend": cfg["friend"]["spoken"]}
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
        ln["path"], ln["parts"] = os.path.join(d, f"take_{ln['group']}.wav"), ln["cut"]
        ln["t1"] = ln["t"] + sum(b - a for a, b in ln["cut"]) - 0.10
    cfg["palette_hex"] = {k: v["hex"] for k, v in _yaml("config/palette.yaml", {})["kart_colors"].items()}
    return cfg


CFG = load_cfg()
EV, OUT_AT = CFG["events"], CFG["out_at"]
DRIVERS = {k: CFG["drivers"][k] for k in LEFT}
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = sorted(tuple(EV[k]) for k in CFG["cards"])
CLOCK = [(a, b, 0.0) for a, b in FREEZES] + [tuple(x) for x in CFG["slow"]]
BANANAS = ("banana1", "banana2", "banana3")
PROPS = {"giant": ("giant_tyre", TYRE_R), "shark": ("shark",), "fin": ("fin",), "ufo": ("ufo",), "anvil": ("anvil",), "shade": ("disc",),
         "arm0": ("link", 0.55, 0.15), "arm1": ("link", 1.25, 0.11), "arm2": ("link", 1.25, 0.09), "claw": ("claw",),
         "driver31": ("part", 31, "driver"), "helmet31": ("part", 31, "helmet"), **{b: ("banana",) for b in BANANAS},
         **{f"faller{k}": ("friend", f"fall{k}") for k in range(8)}, "clinger": ("friend", "cling"), "finish": ("finish",), "museum": ("museum",), "plaque": ("plaque",),
         "piston_gold": ("piston", "gold"), "piston_dark": ("piston", "dark"), "piston_orbit": ("piston", "orbit")}


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t.copy()
    for a, b, v in CLOCK:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    keep = np.ones(len(f), bool)
    for a, b in FREEZES:
        keep &= ~((f > int(math.ceil(a * FPS - 1e-6))) & (t < b))
    f, t = f[keep], t[keep]
    ta = act(t)
    new = np.concatenate([[True], np.diff(ta) > 1e-6])          # the first frame after a card is the one before it
    f, ta = f[new], ta[new]
    return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    """An event as u of the shot (action seconds since its cut)."""
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset="back", **props):
    rot = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name)))
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, rot, preset=preset, props=props)


def path(u, ts, pts):
    """A smooth curve through points at given times, without overshoot."""
    return PchipInterpolator(ts, np.asarray(pts, float))(np.clip(u, ts[0], ts[-1]))


def smooth(x, s=0.10):
    return zero_phase(np.asarray(x, float), 1 / FPS, s)


def right(s):
    return -track_frame(s)[2][0]


def after(u, x):
    return np.clip(u - x, 0, None)


# ============================================================================================ shots
PACK = {23: (0.0, 0.1), 28: (2.2, -1.9), 5: (2.6, 2.0), 22: (5.4, -0.9), 1: (6.4, 2.9), 12: (7.4, -3.2), 15: (9.6, 1.9), 13: (10.4, -1.7), 14: (12.8, 3.0),
        31: (15.9, -3.4), 27: (12.2, -3.3), 11: (18.5, 3.7), 7: (17.6, -1.1), 4: (17.2, 1.2), 2: (19.6, 0.05)}
FLAT = (7, 4, 2)


def tyre_plan():
    """The camera falls back through the pack to the tyre that hunts it. The shark bites the tyre, not a kart; the tyre
    goes off like a balloon, and comes down flat."""
    f, ta, u = shot_frames("p2_tyre"); m = len(u)
    ub, ul = au("p2_tyre", "bite"), au("p2_tyre", "flop"); R = TYRE_R
    s0, v = 4075.0, 17.0; run = s0 + v * u
    stop = after(u, ul); brake = np.where(u < ul, 0.0, v * stop - v * 0.28 * (1 - np.exp(-stop / 0.28)))     # what the squashed ones lose
    karts, scale = {}, {}
    for pid, (gap, lat) in PACK.items():
        sw = weave(u, pid, 0.22, 0.6)
        if pid in FLAT:
            karts[pid] = drive(u, pid, run - gap - brake, lat + sw * (u < ul) * (1 - ease(u_of(u, ul - 0.4, ul))), spin=0.16 * np.sin(9 * u + pid) * ease(u_of(u, 1.6, 2.2)) * (u < ul))
            sq = 0.80 * (u >= ul) + 0.10 * np.exp(-stop / 0.1) * np.cos(30 * stop) * (u >= ul)
            scale[pid] = np.stack([1 + 0.65 * sq, 1 + 0.75 * sq, 1 - sq], 1)
        else:
            karts[pid] = drive(u, pid, run - gap + 5.0 * ease(u_of(u, ub - 0.5, ul)) * (gap > 11), lat + sw)
    # the tyre behind the pack: every bounce brings it closer; then the bite, the flight, the landing
    gap0 = path(u, [0, 1.6, 3.4, ub], [24.4, 23.6, 23.0, 22.4]); z0 = R + bounce((u + 0.1) % 0.62, 0.62, 1.5 - 0.9 * ease(u_of(u, 1.2, 3.0)), 1)
    # after the bite it is a projectile: one parabola, the roll it had, and a steady topple away from the shark
    q = u_of(u, ub, ul); tail = q > 0; T = ul - ub; g = 12.0; air = np.clip(u - ub, 0, T)
    zb, lb = float(np.interp(ub, u, z0)), 0.25 * math.sin(1.6 * ub); rest = 0.34 + 0.40 * R * 0.36
    gap = np.where(tail, 22.4 + (18.1 - 22.4) * q, gap0); lat = np.where(tail, lb + (0.05 - lb) * q, 0.25 * np.sin(1.6 * u))
    deflate = 0.35 * ease(u_of(u, ub, ub + 0.5)) + 0.65 * ease(np.clip(stop / 0.10, 0, 1))
    z = np.where(tail, zb + ((rest - zb) / T + 0.5 * g * T) * air - 0.5 * g * air ** 2, z0)
    after_ = u >= ul
    z = np.where(after_, rest + bounce(stop, 0.26, 0.16, 2, 0.3), z)
    st = run - gap - brake; hd = track_frame(st)[1]; yw = yaw_from_heading(hd[:, 0], hd[:, 1])
    rx = -integrate(u, np.where(after_, v / R * np.exp(-stop / 0.30), v / R))                # on its side the roll is a spin, and rubs off
    ry = np.pi / 2 * q ** 1.15 + 0.07 * np.exp(-stop / 0.18) * np.sin(22 * stop) * after_
    objects = {"giant": obj(m, tp_arr(st, lat, z), (rx, ry, yw), 1.0)}
    squeeze = np.stack([1 - 0.62 * deflate, 1 + 0.06 * deflate, 1 + 0.06 * deflate], 1)
    # the shark: up out of the tarmac beside the tyre, jaws first, a bite, and down again
    y = np.clip((u - ub + 0.34) / 0.95, 0, 1); rt = right(s0); h0 = heading_at(s0); side = ndir((-rt * 0.93 - h0 * 0.37)[None])[0]
    tyre_at = tp_arr(run - 22.4, 0.0, 0.0)
    ctr = tyre_at - side * (4.9 - 1.6 * np.sin(np.pi * np.clip(y * 1.35, 0, 1)))[:, None]; ctr[:, 2] += -3.2 + 5.9 * hump(y) ** 0.8
    pitch = 1.15 * np.cos(np.pi * y)
    objects["shark"] = obj(m, ctr, (pitch, 0.0, float(yaw_from_heading(side[0], side[1]))), 1.20, (y > 0) & (y < 1))
    gone = after(u, ul + 0.15); fs = st + 1.0
    objects["fin"] = obj(m, tp_arr(fs + 2.8, 4.6 - 5.5 * gone, -0.95 * (1 - ease(np.clip(gone / 0.2, 0, 1)))), (0, 0, yw + np.pi / 2), 1.4, gone > 0)
    # the camera: over the leaders, back to the victims, up with the tyre, down with it
    back = path(u, [0, 0.5, 1.6, 3.2, ub, ul, u[-1]], [3.6, 3.1, -1.5, -7.6, -8.6, -8.0, -7.2])
    hgt = path(u, [0, 0.35, 1.0, 2.6, 3.4, ub, ul, u[-1]], [0.50, 0.75, 1.75, 1.75, 1.15, 1.05, 2.30, 2.70])
    lc = path(u, [0, 0.7, 1.7, 3.2, u[-1]], [0.9, 0.5, 0.9, 0.35, 0.6])
    s_c = run + back - brake
    c = tp_arr(s_c, lc, hgt)
    up = path(u, [0, 1.0, 3.0, ub, ub + 0.45, ul - 0.25, ul + 0.02, u[-1]], [1.75, 1.8, 2.0, 2.35, 3.1, 3.2, 0.7, 0.3])
    tgt = tp_arr(s_c - 10.0, 0.0 * u + 0.4 * lat * tail, up)
    lens = 23.0 + 0.0 * u
    roar = [(k_ * 0.62 + 0.52, 0.006, 0.10) for k_ in range(int(ub / 0.62))]
    helm = {p_: 2.5 * hump((u - 1.7 - 0.2 * i) / 1.0) for i, p_ in enumerate((7, 4, 2, 27))}
    return make("p2_tyre", f, ta, karts, look(c, tgt, lens), roar + [(ub, 0.022, 0.12), (ul, 0.050, 0.16)], preset=sun_rel(heading_at(s0), 48, 16), objects=objects,
                object_scale={"giant": squeeze}, kart_scale=scale, helmet_yaw=helm, points={"valve": tp_arr(st, lat, z)})


def alien_plan():
    """Kart 5 lifts kart 15 with the arm and throws it at the saucer. The saucer keeps it for two seconds."""
    f, ta, u = shot_frames("p2_alien"); m = len(u)
    ug, uw, uh, us, ub = (au("p2_alien", k) for k in ("grab", "throw", "hit_ufo", "spit", "back"))
    s0, v = 4120.0, 15.0; run = s0 + v * u; h, rt = heading_at(s0), right(s0); yw = float(yaw_from_heading(h[0], h[1])); z0 = track_frame(s0)[0][0, 2]
    s5 = run - 0.4; lat5 = -0.95 + 0.7 * ease(u_of(u, uh, uh + 0.6))
    k5 = drive(u, 5, s5, lat5, spin=0.22 * np.sin(7 * u) * (u > uh + 0.5))
    U = np.array([0, 0, 1.0])
    # the saucer: lazy ahead of them, staggers when it is hit, leans over for the shot, and leaves
    sag = after(u, uh); aim = ease(u_of(u, us - 0.55, us - 0.1)); go = after(u, ub + 0.25)
    pu = tp_arr(run + 8.6 - 1.2 * aim + 60 * go ** 2, 0.55 + 0.5 * np.sin(1.3 * u) * (u < uh) + 0.45 * np.sin(11 * sag) * np.exp(-sag / 0.5), 4.7 + 0.15 * np.sin(5 * u) - 0.8 * np.sin(5.5 * sag) * np.exp(-sag / 0.6) * (sag > 0) + 30 * go ** 2)
    tilt = 0.55 * np.sin(12 * sag) * np.exp(-sag / 0.45)
    objects = {"ufo": obj(m, pu, (0.06 * np.sin(4 * u) + 0.55 * aim + 0.5 * tilt + 0.25 * np.exp(-after(u, us) / 0.1) * (u >= us), tilt, yw + 0.0 * u), 1.0)}
    # --- the arm, with kart 15 hanging from the claw
    base = kart_point(k5, (0.0, -0.62, 0.50)); top = base + [0, 0, 0.55]
    side = tp_arr(run + 0.2, 0.95 + 0.06 * np.sin(5 * u))
    roof = side + U * 1.12
    folded = kart_point(k5, (0.10, -0.95, 1.45)); ready = kart_point(k5, (0.75, 0.1, 2.05))
    wind = kart_point(k5, (0.35, -1.75, 2.35)); fling = kart_point(k5, (0.55, 1.45, 2.55))
    tip = blend(folded, ready, ease(u_of(u, 0.12, 0.50))); tip = blend(tip, roof, ease(u_of(u, 0.52, ug)))
    tip = blend(tip, ready + U * 0.35, ease(u_of(u, ug + 0.05, ug + 0.62))); tip = blend(tip, wind, ease(u_of(u, ug + 0.62, uw - 0.16)))
    tip = blend(tip, fling, ease(u_of(u, uw - 0.15, uw + 0.02), "in")); tip = blend(tip, folded, ease(u_of(u, uw + 0.5, uw + 1.0)))
    L = 1.25; dv = tip - top; dd = np.linalg.norm(dv, axis=1); reach = np.minimum(dd, 2 * L * 0.985); tip = top + dv * (reach / dd)[:, None]
    mid = (top + tip) / 2; hh = np.sqrt(np.maximum(L ** 2 - (reach / 2) ** 2, 0)); n = ndir(tip - top)
    bend = ndir((U - h * 0.35) - n * (n @ (U - h * 0.35))[:, None]); elbow = mid + bend * hh[:, None]; grip = ndir(tip - elbow)
    alive = u < ub
    objects |= {"arm0": obj(m, base, (0, 0, k5[:, 3]), 1.0, alive), "arm1": obj(m, top, link_rot(elbow - top), 1.0, alive), "arm2": obj(m, elbow, link_rot(tip - elbow), 1.0, alive),
                "claw": obj(m, tip, link_rot(np.where((u < uw)[:, None], blend(grip, xyz(m, -U), 0.75 * ease(u_of(u, 0.3, ug))), grip)), 1.35, alive)}
    # --- kart 15: beside, in the claw, in the air, in the saucer, and back
    held = (u >= ug) & (u < uw); free = drive(u, 15, run + 0.2, 0.95 + 0.06 * np.sin(5 * u))
    hang = tip - U * 1.12; swing = 0.30 * np.sin(6.5 * (u - ug)) * held
    i0 = int(np.argmin(np.abs(u - uw))); p0 = hang[i0] - h * v * uw
    drag = h * (v * u)[:, None]                                                 # everything flies in the frame of the race
    goal = pu - drag; ih, is_ = int(np.argmin(np.abs(u - uh))), int(np.argmin(np.abs(u - us))); x = u_of(u, uw, uh)
    out = lerp(p0, goal[ih] - U * 0.1, x); out[:, 2] += 0.7 * hump(x)
    y = u_of(u, us, ub); target = k5[:, :3] - drag + U * 0.45; ib = int(np.argmin(np.abs(u - ub)))
    ret = lerp(goal[is_] - U * 0.5, target[ib], y)
    pos = np.where((u >= us)[:, None], ret, out) + drag
    pos = np.where(held[:, None], hang, pos)
    P = pos.copy(); P[:, 2] = z0
    flying = rows_at(u, 15, P, np.full(m, yw), run, air=pos[:, 2] - z0, roll=np.where(u >= uw, 13.0 * (u - uw), swing), pitch=np.where(u >= uw, -5.0 * (u - uw), 0.10 * held), buzz=False)
    k15 = splice(free, flying, u >= ug)
    q5 = k5[ib, :3]; tb = u - ub
    kk5 = splice(k5, tumbling(u, 5, tb, q5, yw, h * 13.0 - rt * 2.2 + U * 6.0, (2.0, -12.0, 1.0), z0), u >= ub)
    k15 = splice(k15, tumbling(u, 15, tb, q5 + rt * 0.8, yw, h * 12.0 + rt * 2.4 + U * 7.6, (-2.0, 13.0, -1.0), z0), u >= ub)
    karts = {5: kk5, 15: k15}
    for pid, gap, lat in ((22, 13.0, -2.3), (12, 17.0, 2.4), (23, 21.0, -0.8), (11, -4.0, 3.6)):
        karts[pid] = drive(u, pid, run + gap, lat + (weave(u, pid, 0.3) if pid != NORMAL else 0.0))
    lift = ease(u_of(u, uw - 0.45, uh)) * (1 - ease(u_of(u, us + 0.05, ub + 0.10)))
    lag = 5.0 * after(u, ub + 0.1) ** 1.6
    c = tp_arr(run - 5.0 - 0.9 * lift - lag, 0.10 + 0.25 * np.sin(1.4 * u), 1.45 - 0.35 * lift)
    tgt = tp_arr(run + 2.0 + 1.5 * lift, 0.10 + 0.15 * lift, 1.15 + 1.65 * lift)
    helm = {5: -0.9 * ease(u_of(u, 0.2, 0.5)) * (1 - ease(u_of(u, ug, ug + 0.3))), 15: 0.9 * ease(u_of(u, 0.45, 0.7)) * (u < ug) + 0.8 * np.sin(14 * u) * held}
    return make("p2_alien", f, ta, karts, look(c, tgt, 23.0), [(ug, 0.006, 0.08), (uh, 0.030, 0.14), (us, 0.012, 0.08), (ub, 0.050, 0.15)], vis={15: (u < uh) | (u >= us)},
                preset=sun_rel(h, 60, 18), objects=objects, helmet_yaw=helm, points={"ufo": pu})


def nitro_plan():
    """Kart 31 presses the button. The kart leaves. The driver, still in driving position, slides to a halt."""
    f, ta, u = shot_frames("p2_nitro"); m = len(u)
    un = au("p2_nitro", "nitro"); s0, v = 4160.0, 17.0; tau = after(u, un)
    sk = s0 + v * u + 0.5 * 62.0 * tau ** 2
    T = 1.95; slide = np.where(tau < T, v * tau - v * tau ** 2 / (2 * T), v * T / 2); sd = np.where(u < un, s0 + v * u, s0 + v * un + slide)
    rattle = ease(u_of(u, un - 0.45, un)) * (u < un)
    karts = {31: drive(u, 31, sk, 0.0 * u, pitch=0.18 * np.exp(-tau / 0.3) * (tau > 0), air=0.02 * rattle * np.abs(np.sin(90 * u)), roll=0.025 * rattle * np.sin(110 * u))}
    out = u >= un
    P = tp_arr(sd, 0.10 * np.sin(3 * tau)); hd = track_frame(sd)[1]; yw = yaw_from_heading(hd[:, 0], hd[:, 1])
    spin = 2 * np.pi * 1.0 * ease(np.clip(tau / T, 0, 1), "out"); yaw = yw + spin
    sit = P + np.stack([0 * u, 0 * u, -0.17 + 0.20 * hump(tau / 0.28) + 0.05 * hump((tau - 0.28) / 0.2)], 1)
    lean = -0.22 * np.exp(-tau / 0.8) * out
    look_ = 1.0 * np.sin(4.2 * after(tau, T + 0.05)) * (tau > T)                                         # left, right: where is it?
    neck = np.stack([0.34 * np.sin(yaw), -0.34 * np.cos(yaw), np.full(m, 0.78)], 1)
    objects = {"driver31": obj(m, sit, (lean, 0, yaw), 1.0, out), "helmet31": obj(m, sit + neck, (lean, 0, yaw + look_), 1.0, out)}
    karts[NORMAL] = drive(u, NORMAL, s0 + v * un + v * T / 2 + 13.0 * (u - un - T - 0.35), -2.1 + 0.0 * u)        # drives past, normally
    e = ease(u_of(u, 0, un)); w = ease(np.clip(tau / T, 0, 1))
    c = tp_arr(sd + 3.9 - 0.5 * e - 0.35 * w, 1.75 - 0.4 * w, 0.95 - 0.12 * w); tgt = P + np.stack([0 * u, 0 * u, 0.55 - 0.02 * w], 1)
    return make("p2_nitro", f, ta, karts, look(c, tgt, 25.0 + 3.0 * w), [(un, 0.030, 0.18)], preset=sun_rel(heading_at(s0), 45, 16), objects=objects,
                hide_parts={31: {"driver": out, "helmet": out}}, helmet_yaw={31: 0.0 * u, NORMAL: 0.0 * u}, points={"sitter": sit + [0, 0, 1.12]})


def ghost_plan():
    """Kart 27, head-on. Something is coming up behind it very fast, with nobody in it."""
    f, ta, u = shot_frames("p2_ghost"); m = len(u)
    ur = au("p2_ghost", "rammed"); s0, v = 4250.0, 16.0; run = s0 + v * u; h, rt = heading_at(s0), right(s0); z0 = track_frame(s0)[0][0, 2]
    s31 = run - 1.85 - 24.0 * np.clip(1 - u / ur, 0, 1) ** 1.25
    k27 = drive(u, 27, run, 0.12 * np.sin(3 * u)); k31 = drive(u, 31, s31, 0.10 * np.sin(8 * u), spin=0.06 * np.sin(21 * u))
    ih = int(np.argmin(np.abs(u - ur))); yw = float(yaw_from_heading(h[0], h[1])); tb = u - ur; U = np.array([0, 0, 1.0])
    karts = {27: splice(k27, tumbling(u, 27, tb, k27[ih, :3], yw, h * 17.0 + rt * 0.9 + U * 7.5, (2.5, -13.0, 1.0), z0), tb >= 0),
             31: splice(k31, tumbling(u, 31, tb, k31[ih, :3], yw, h * 15.0 - rt * 2.0 + U * 5.2, (-2.0, 12.0, -1.0), z0), tb >= 0)}
    empty = np.ones(m, bool); e = ease(u_of(u, 0, ur)); w = ease(np.clip(tb / 0.4, 0, 1))
    c = tp_arr(run + 3.6 - 0.4 * e + 2.0 * w, -2.0 + 0.5 * e, 1.15 + 0.15 * e); tgt = tp_arr(run - 1.2 + 1.0 * w, 0.0, 0.72 + 0.75 * w)
    helm = {27: 2.3 * ease(u_of(u, 0.45, 0.75)) * (1 - ease(u_of(u, 0.95, 1.1)))}
    return make("p2_ghost", f, ta, karts, look(c, tgt, 25.0), [(ur, 0.050, 0.15)], preset=sun_rel(h, 38, 15), hide_parts={31: {"driver": empty, "helmet": empty}}, helmet_yaw=helm)


DANCERS = (12, 13, 14)


def ballet_plan():
    """Three bananas, three karts. Each loses its grip on its own banana, spins along the line it was on, slows down as a
    sliding kart does and drifts inwards; the later it slipped the faster it still is, so they all meet."""
    f, ta, u = shot_frames("p2_ballet"); m = len(u)
    us = [au("p2_ballet", "slip", k) for k in range(3)]; uc = au("p2_ballet", "tutu"); s0, v = 4222.0, 14.0
    mu, T, ends = 1.7, [uc - x for x in us], (0.55, -0.75, 0.35)                          # braking of a slide, how long it lasts, where in the heap
    gaps = [0.6 + ends[k] - ends[0] + 0.5 * mu * (T[k] ** 2 - T[0] ** 2) for k in range(3)]     # so that they arrive together
    go = [s0 + gaps[k] + v * u - 0.5 * mu * after(u, us[k]) ** 2 for k in range(3)]; hit = after(u, uc); ic = int(np.argmin(np.abs(u - uc)))
    roll_on = lambda s: np.where(u < uc, s, s[ic] + 2.4 * (1 - np.exp(-hit / 0.45)))      # noqa: E731
    centre, front = roll_on(np.mean(go, 0)), roll_on(smooth(np.max(go, 0), 0.15)); h, rt = heading_at(s0), right(s0); z0 = track_frame(s0)[0][0, 2]
    lanes = (-2.1, 0.0, 2.1); karts, objects = {}, {}
    yw = float(yaw_from_heading(h[0], h[1]))
    for k, pid in enumerate(DANCERS):
        t_ = after(u, us[k]); lat = lanes[k] * (1 - 0.51 * (t_ / T[k]) ** 2)
        rate = 6.4 * (1 - np.exp(-t_ / 0.14)) * np.exp(-t_ / 3.2)                          # the tail steps out, then round and round, slower
        r = drive(u, pid, go[k], lat, spin=integrate(u, rate), roll=0.07 * rate / 6.4, air=0.07 * hump(t_ / 0.22))
        d = h * math.cos(2 * np.pi * k / 3) + rt * math.sin(2 * np.pi * k / 3)
        karts[pid] = splice(r, tumbling(u, pid, u - uc, r[ic, :3], r[ic, 3], d * 2.6 + h * 5.4 + np.array([0, 0, 7.6 + 0.8 * k]), (2.0, 12.5 * (-1) ** k, 1.5), z0), u >= uc)
        sb = float(np.interp(us[k], u, go[k])) + 0.75                                     # its banana lies there, then shoots out from under the wheel
        q = tp(sb, lanes[k], 0.0) + (h * 5.0 + rt * (2.6 * (k - 1) + 1.0)) * np.minimum(t_, 0.86)[:, None]; q[:, 2] = np.maximum(q[:, 2] + 4.2 * t_ - 4.9 * t_ ** 2, z0)
        objects[BANANAS[k]] = obj(m, q, (7 * np.minimum(t_, 0.86), 4 * np.minimum(t_, 0.86), yw + 0.5 + k), 1.5)
    for pid, gap, lat in ((23, -9.0, 4.0), (22, -11.0, -4.1), (28, -14.5, 4.0)):                       # the wise ones go round
        karts[pid] = drive(u, pid, s0 + gap + v * 1.12 * u, lat + 0.0 * u)
    e = ease(u_of(u, us[2], uc - 0.2))
    near = tp(s0 + v * us[0] + 4.1, -1.15, 0.50)
    orbit = tp_arr(front + 6.4 - 0.9 * e + 1.2 * ease(np.clip(hit / 0.5, 0, 1)), -1.5 * (1 - e) + 1.0 * np.sin(1.0 * after(u, us[2])), 1.55 + 0.75 * e)
    w = ease(u_of(u, us[0] - 0.45, us[0] + 0.40)); c = blend(xyz(m, near), orbit, w); c[:, 2] = np.maximum(c[:, 2], z0 + 0.40)
    tgt = tp_arr(np.maximum(centre, s0 + v * us[0] - 6.0) * w + (1 - w) * (s0 + v * us[0] - 2.0), -1.3 * (1 - 0.6 * w - 0.4 * e), 0.30 + 0.25 * w + 0.9 * ease(np.clip(hit / 0.3, 0, 1)))
    return make("p2_ballet", f, ta, karts, look(c, tgt, 24.0), [(x, 0.007, 0.08) for x in us] + [(uc, 0.045, 0.15)], preset=sun_rel(h, 35, 15), objects=objects,
                points={"centre": tp_arr(centre, 0.0, 1.2)})


def anvil_plan():
    """Karts 28 and 1, one in the other's slipstream. The anvil of part 1 has not moved."""
    f, ta, u = shot_frames("p2_anvil"); m = len(u)
    uc, u2 = au("p2_anvil", "clang"), au("p2_anvil", "clang2"); cut = 1.62
    sa, v = 4440.0, 27.0; h, rt = heading_at(sa), right(sa); z0 = track_frame(sa)[0][0, 2]; yw = float(yaw_from_heading(h[0], h[1]))
    face = sa - 0.42; karts, scale = {}, {}
    for pid, uh, stopat in ((28, uc, face - 0.44), (1, u2, face - 1.24)):
        t_ = after(u, uh); boing = 0.30 * np.exp(-t_ / 0.22) * np.cos(24 * t_)
        sy = np.where(u >= uh, 0.40 + boing * 0.5, 1.0); s = np.where(u < uh, stopat - 0.55 + v * (u - uh), stopat)
        karts[pid] = drive(u, pid, s, 0.03 * np.sin(6 * u + pid) * (u < uh), air=0.10 * hump(t_ / 0.25) * (u >= uh))
        scale[pid] = np.stack([1 + 0.18 * (u >= uh), sy, 1 + (0.22 + boing * 0.5) * (u >= uh)], 1)
    for pid, gap, lat in ((22, -13.0, 3.4), (23, -17.0, -3.5)):
        karts[pid] = drive(u, pid, sa + gap + 20.0 * (u - uc - 0.15), lat + 0.0 * u)
    ring = np.exp(-after(u, uc) / 0.12) * np.sin(90 * after(u, uc)) * (u >= uc)
    objects = {"anvil": obj(m, tp_arr(np.full(m, sa), 0.0, 0.0), (0.05 * ring, 0.0, yw + np.pi), 1.25)}
    run = karts[28][:, :3]; s28 = sa + v * (u - uc) - 1.4; e = ease(u_of(u, 0, cut)); late = u >= cut
    cA = tp_arr(s28 + 3.7 - 0.5 * e, 1.7 - 2.6 * e, 0.62); tA = tp_arr(s28 - 1.1, 0.0, 0.58)
    k = ease(u_of(u, cut, uc)); w = ease(np.clip(after(u, uc) / 0.5, 0, 1))
    cB = tp_arr(np.full(m, sa + 1.0) - 1.0 * k - 0.3 * w, 4.7 - 0.4 * w, 0.95 + 0.25 * w); tB = tp_arr(np.full(m, sa - 0.8) + 0.05 * k, 0.0, 0.72)
    cam = look(np.where(late[:, None], cB, cA), np.where(late[:, None], tB, tA), np.where(late, 25.0 + 2.0 * w, 25.0))
    return make("p2_anvil", f, ta, karts, cam, [(uc, 0.055, 0.14), (u2, 0.030, 0.12)], preset=sun_rel(h, -55, 18), objects=objects, kart_scale=scale)


def three_plan():
    """Kart 23 and kart 22, door to door. The camera falls back between them, and there is kart 11, at the speed limit."""
    f, ta, u = shot_frames("p2_three"); m = len(u)
    s0, v = 4150.0, 19.0; run = s0 + v * u; g = 0.10 * bangs(u, 1.3); w = ease(u_of(u, 1.75, 3.15)); part = 0.42 * ease(u_of(u, 1.5, 2.3))
    karts = {23: drive(u, 23, run + 0.25 * np.sin(2.2 * u), 0.72 + g + part), 22: drive(u, 22, run - 0.25 * np.sin(2.2 * u), -0.72 - g - part), NORMAL: drive(u, NORMAL, run - 15.0, 0.0 * u)}
    s_c = run + 4.3 - 0.7 * ease(u_of(u, 0, 1.7)) - 14.6 * w - 0.75 * ease(u_of(u, 3.15, u[-1]))
    c = tp_arr(s_c, 0.8 * np.cos(1.3 * u) * (1 - w), 0.62 + 0.75 * hump(np.clip(w, 0, 1)) + 0.12 * w); tgt = tp_arr(s_c - 5.0, 0.0, 0.62)
    p = make("p2_three", f, ta, karts, look(c, tgt, 26.0), [(k / 2.6, 0.005, 0.06) for k in range(4)], preset=sun_rel(heading_at(s0), 42, 14),
             helmet_yaw={22: -0.8 * hump((u - 0.7) / 0.8), 23: 0.8 * hump((u - 0.9) / 0.8), NORMAL: 0.0 * u})
    p.cam_rot[:, 2] += 0.07 * np.sin(2.1 * u) * (1 - w)
    return p


def duel_plan():
    """The lead changes on every name."""
    f, ta, u = shot_frames("p2_duel"); m = len(u)
    sw = [au("p2_duel", "swap", k) for k in range(3)]; s0, v = 4190.0, 22.0; run = s0 + v * u
    d = smooth(np.interp(u, [0, sw[0], sw[1] - 0.25, sw[1] + 0.1, sw[2] - 0.25, sw[2] + 0.1, u[-1]], [-0.6, -1.15, -0.95, 1.15, 0.95, -1.15, -1.0]), 0.09)      # > 0: 23 leads
    g = 0.14 * bangs(u, 1.8); sway = 0.45 * np.sin(1.9 * u)
    karts = {23: drive(u, 23, run + d, 0.70 + g + sway, spin=0.10 * np.sin(5 * u)), 22: drive(u, 22, run - d, -0.70 - g + sway, spin=-0.10 * np.sin(5 * u + 1))}
    a = 0.95 * np.cos(np.pi * u / u[-1])                                          # the camera crosses in front of them
    c = tp_arr(run + 4.1 * np.cos(a), 3.7 * np.sin(a) + 0.3 * sway, 0.50 + 0.25 * np.abs(np.sin(a))); tgt = tp_arr(run + 0.1, 0.6 * sway, 0.52)
    p = make("p2_duel", f, ta, karts, look(c, tgt, 24.0), [(x, 0.012, 0.08) for x in sw] + [(k / 3.6, 0.005, 0.05) for k in range(10)], preset=sun_rel(heading_at(s0), 45, 15),
             helmet_yaw={22: -0.8 * np.sin(2.4 * u) ** 2, 23: 0.8 * np.cos(2.4 * u) ** 2})
    p.cam_rot[:, 2] += 0.12 * np.sin(2.6 * u)
    return p


def corner_plan():
    """The last corner, both sideways, close enough to share the smoke."""
    f, ta, u = shot_frames("p2_corner"); m = len(u)
    s0, v = 4775.0, 19.0; run = s0 + v * u; sl = 0.55 + 0.10 * np.sin(5 * u); d = 0.45 * np.sin(3.4 * u)
    karts = {23: drive(u, 23, run + d, 0.95 + 0.12 * np.sin(4 * u), spin=-sl), 22: drive(u, 22, run - d, -0.75 - 0.12 * np.sin(4 * u + 1), spin=-sl - 0.06)}
    e = ease(u_of(u, 0, u[-1]))
    c = tp_arr(run + 5.0 - 0.9 * e, 0.9 - 1.6 * e, 0.42 + 0.30 * e); tgt = tp_arr(run - 0.2, 0.1, 0.50)
    p = make("p2_corner", f, ta, karts, look(c, tgt, 24.0), [(k / 3.0, 0.007, 0.07) for k in range(6)], preset=sun_rel(heading_at(4800.0), 25, 14))
    p.cam_rot[:, 2] += 0.14 * np.cos(2.0 * u)
    return p


def code_plan():
    """Down the last straight. The friend's comment lands, the boost is announced ... and the kart just drives on."""
    f, ta, u = shot_frames("p2_code"); m = len(u)
    uc, ush = au("p2_code", "cut_face"), au("p2_code", "shade"); s0, v = 5480.0, 20.0; run = s0 + v * u
    d = 0.18 * np.sin(2.6 * u); karts = {23: drive(u, 23, run + d, 0.75 + 0.05 * np.sin(5 * u)), 22: drive(u, 22, run + 0.35 - d, -0.80 - 0.05 * np.sin(4 * u))}
    late = u >= uc; e = ease(u_of(u, 0, uc)); k = ease(u_of(u, uc, u[-1]))
    cA = tp_arr(run - 3.7 + 0.3 * e, 0.55 + 0.3 * np.sin(1.2 * u), 1.35 - 0.15 * e); tA = tp_arr(run + 2.6, 0.15, 0.62)
    cB = tp_arr(run + 3.3 - 0.35 * k, 0.95 - 0.3 * k, 0.78 + 0.25 * k); tB = tp_arr(run, 0.55, 0.70 + 0.10 * k)
    cam = look(np.where(late[:, None], cB, cA), np.where(late[:, None], tB, tA), np.where(late, 27.0, 25.0))
    grow = ease(u_of(u, ush, u[-1])); objects = {"shade": obj(m, karts[23][:, :3] + heading_at(s0) * 1.25 + [0, 0, 0.03], (0, 0, 0), 0.10 + 0.52 * grow, u > ush)}
    helm = {23: np.where(late, 1.15 * np.sin(5.2 * after(u, uc + 0.1)), 0.0), 22: 0.9 * ease(u_of(u, uc + 0.3, uc + 0.6))}
    return make("p2_code", f, ta, karts, cam, preset=sun_rel(heading_at(s0), 35, 14), objects=objects, helmet_yaw=helm)


def cling(rows, u, t0, m):
    """The friend on the nose of a kart: thrown about a little by the landing and by the wind."""
    t_ = after(u, t0); c, s = np.cos(rows[:, 3]), np.sin(rows[:, 3])
    p = rows[:, :3].copy(); p[:, 2] += rows[:, 4] + 0.01 * np.sin(23 * u) + 0.10 * np.exp(-t_ / 0.16) * np.abs(np.sin(14 * t_))
    return obj(m, p, (rows[:, 5] + 0.03 * np.sin(9 * u), 0.05 * np.sin(13 * u) * np.exp(-t_ / 1.2) + 0.02 * np.sin(17 * u), rows[:, 3] + 0.03 * np.sin(11 * u)), 1.0, u >= t0)


def flail(u, q, rot, scale, vis=True):
    """The falling friend: eight poses of one loop of arms and legs, shown in turn, 14 a second."""
    k = np.floor(np.asarray(u) * 14.0 + 1e-6).astype(int) % 8
    return {f"faller{i}": obj(len(u), q, rot, scale, vis & (k == i)) for i in range(8)}


def sky_plan():
    """From the front bumper, looking up: a helmet, a lot of sky, and the friend."""
    f, ta, u = shot_frames("p2_sky"); m = len(u)
    s0, v = 5600.0, 20.0; run = s0 + v * u
    karts = {23: drive(u, 23, run, 0.75 + 0.0 * u), 22: drive(u, 22, run + 0.3, -0.85 + 0.0 * u)}
    x = u_of(u, 0, u[-1] + 0.06); far = 2.9 + 27.0 * (1 - x) ** 1.35; el = math.radians(56.0)        # straight down the line of sight
    q = tp_arr(run + 2.55 - far * math.cos(el), 0.72 + 0.5 * np.sin(2.6 * u) * (1 - x), 0.42 + far * math.sin(el))
    yw = float(yaw_from_heading(*heading_at(s0)[:2]))
    objects = flail(u, q, (-0.95 + 0.40 * np.sin(2.6 * u), 0.30 * np.sin(3.1 * u + 1), yw + 0.35 * np.sin(2.2 * u)), 1.25)
    c = tp_arr(run + 2.55, 1.05, 0.42); tgt = tp_arr(run + 0.2, 0.72, 2.35 + 0.0 * u)
    return make("p2_sky", f, ta, karts, look(c, tgt, 20.0), preset=sun_rel(heading_at(s0), 50, 20), objects=objects, helmet_yaw={23: 0.35 * np.sin(5 * u), 22: 0.9 + 0.0 * u}, points={"kart:0": q - np.stack([0 * u, 0 * u, 1.2 + 0.13 * far], 1)})


def land_plan():
    """On the nose. Both arms round the bodywork. The backside is now the front of the kart."""
    f, ta, u = shot_frames("p2_land"); m = len(u)
    ul = au("p2_land", "land"); s0, v = 5640.0, 20.0; run = s0 + v * u; t_ = after(u, ul); hit = u >= ul
    dip = -0.20 * np.exp(-t_ / 0.16) * np.cos(17 * t_) * hit
    karts = {23: drive(u, 23, run, 0.75 + 0.10 * np.exp(-t_ / 0.4) * np.sin(12 * t_) * hit, pitch=dip, air=0.10 * hump((t_ - 0.12) / 0.3)), 22: drive(u, 22, run + 0.30, -0.95 + 0.0 * u)}
    x = np.clip(u / ul, 0, 1); q = tp_arr(run + 1.0, 0.75, 0.75 + 4.2 * (1 - x ** 1.4)); yw = float(yaw_from_heading(*heading_at(s0)[:2]))
    objects = {**flail(u, q, (-1.35, 0.3 * (1 - x), yw + np.pi), 1.0, ~hit), "clinger": cling(karts[23], u, ul, m)}
    e = ease(u_of(u, 0, u[-1])); near = ease(u_of(u, ul + 0.05, u[-1]))
    c = tp_arr(run + 5.0 - 0.9 * near, 2.3 - 1.0 * e, 1.20 - 0.30 * e); tgt = tp_arr(run + 0.55, 0.42 + 0.2 * near, 0.72)
    return make("p2_land", f, ta, karts, look(c, tgt, 26.0), [(ul, 0.045, 0.14)], preset=sun_rel(heading_at(s0), 40, 16), objects=objects,
                helmet_yaw={22: 1.2 * ease(u_of(u, ul + 0.1, ul + 0.3)), 23: 0.25 * np.sin(20 * t_) * np.exp(-t_ / 0.4) * hit}, points={"kart:0": kart_point(karts[23], (0, 1.2, 0.95))})


REACH = 1.45                    # m from the centre of kart 23 to the seat of the friend's trousers
NOSE = 1.05                     # m from the centre of a kart to its nose
LEAD = 0.20                     # m by which kart 22's nose is ahead


def line_plan():
    """Seen along the line. Kart 22 is ahead. The backside is further ahead."""
    f, ta, u = shot_frames("p2_line"); m = len(u)
    ux = au("p2_line", "cross"); v = 20.0
    s23 = LAP - REACH + v * (u - ux); s22 = s23 + LEAD
    karts = {23: drive(u, 23, s23, 0.80 + 0.0 * u), 22: drive(u, 22, s22, -0.95 + 0.0 * u)}
    objects = {"clinger": cling(karts[23], u, u[0] - 3.0, m), "finish": obj(m, tp_arr(np.full(m, LAP)), (0, 0, float(yaw_from_heading(*heading_at(LAP)[:2]))), 1.0)}
    w = ease(u_of(u, 0.0, ux - 0.12))
    gap = LAP - (s23 + REACH); s_c = LAP + 0.12 - 0.5 * (gap + np.sqrt(gap ** 2 + 0.05))          # abreast of the seat, until both reach the line
    c = tp_arr(s_c, 5.0 - 0.4 * w, 1.55 - 0.15 * w); tgt = tp_arr(s_c - 0.75 + 0.15 * w, 0.0, 0.52)
    return make("p2_line", f, ta, karts, look(c, tgt, 23.0 + 3.0 * w), preset=sun_rel(heading_at(LAP), 40, 15), objects=objects,
                helmet_yaw={22: 0.9 * ease(u_of(u, ux - 0.35, ux - 0.1)), 23: 0.0 * u},
                points={"seat": tp_arr(s23 + REACH, 0.80, 0.60), "nose": tp_arr(s22 + NOSE, -0.95, 0.30), "line0": tp_arr(np.full(m, LAP), 0.8, 0.0), "line1": tp_arr(np.full(m, LAP), 0.8, 1.8)})


def win_plan():
    """Over the line, confetti, the passenger still attached."""
    f, ta, u = shot_frames("p2_win"); m = len(u)
    v = 13.0; s0 = LAP + 7.0; run = s0 + v * u
    karts = {23: drive(u, 23, run, 0.5 + 0.5 * np.sin(2.2 * u), spin=0.28 * np.sin(4.4 * u)), 22: drive(u, 22, run - 4.6 - 1.4 * u, -1.8 + 0.0 * u), NORMAL: drive(u, NORMAL, run - 19.0, 2.6 + 0.0 * u)}
    objects = {"clinger": cling(karts[23], u, u[0] - 3.0, m), "finish": obj(m, tp_arr(np.full(m, LAP)), (0, 0, float(yaw_from_heading(*heading_at(LAP)[:2]))), 1.0)}
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 4.7 - 0.9 * e, 1.3 - 1.7 * e, 0.62 + 0.2 * e); tgt = tp_arr(run + 0.2, 0.35, 0.95)
    return make("p2_win", f, ta, karts, look(c, tgt, 25.0), [(0.0, 0.015, 0.2)], preset=sun_rel(heading_at(s0), 40, 14), objects=objects,
                helmet_yaw={23: 0.5 * np.sin(6 * u), 22: 0.35 * np.sin(5 * u), NORMAL: 0.0 * u}, points={"kart:0": kart_point(karts[23], (0, 1.2, 0.95))})


def tp0(m, x, y, z):
    return np.stack([np.broadcast_to(np.asarray(v, float), (m,)) for v in (x, y, z)], 1)


HALL = np.array([0.0, 0.0, 400.0])        # the museum hangs in the air above the circuit, out of everybody's sight


def museum_plan():
    """The trophy of race 1 in its case, the winner's name on the plaque: the background of the two last cards."""
    f, ta, u = shot_frames("p2_museum"); m = len(u); e = ease(u_of(u, 0.0, 0.7)); S = lambda p, rz=0.0, sc=1.0: obj(m, np.asarray(p, float) + HALL, (0, 0, rz), sc)        # noqa: E731
    objects = {"museum": S((0, 0, 0)), "plaque": S((0, -0.78, 0.80)), **{f"piston_{k}": S((0, 0, 1.25), 0.55 * u, 1.75) for k in ("gold", "dark", "orbit")}}
    c = tp0(m, 0.0, -4.3 - 0.7 * e - 0.10 * u, 1.45 + 0.20 * e); t = tp0(m, 0.0, 0.0, 1.45 + 0.10 * e)
    return make("p2_museum", f, ta, {}, look(c + HALL, t + HALL, 25.0), [(au("p2_museum", "soon"), 0.010, 0.12)], preset=(13.0, -108.0, 3.2, 0.16), objects=objects, points={"plaque": xyz(m, HALL + [0, -0.80, 0.80])})


PLANS = {"p2_tyre": tyre_plan, "p2_alien": alien_plan, "p2_nitro": nitro_plan, "p2_ghost": ghost_plan, "p2_ballet": ballet_plan, "p2_anvil": anvil_plan, "p2_three": three_plan,
         "p2_duel": duel_plan, "p2_corner": corner_plan, "p2_code": code_plan, "p2_sky": sky_plan, "p2_land": land_plan, "p2_line": line_plan, "p2_win": win_plan, "p2_museum": museum_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


def standing():
    """All 32: [(kart, what the timing screen says)]. The three that finished, then the last one out first."""
    order = {5: 1, 15: 0, 14: 2, 13: 1, 12: 0, 2: 2, 4: 1, 7: 0}                  # out in the same moment: the one named first goes last
    out = sorted(OUT_AT, key=lambda p: (-OUT_AT[p], -order.get(p, 0)))
    return [(WINNER, "WINNER"), (RIVAL, "+0.003"), (NORMAL, "+48.211")] + [(p, "OUT") for p in out] + [(p, "PART 1") for p, gap in standing_part1() if gap is None]


# ======================================================================================== particles
def _confetti(rng, pos, vel, t, n, spread=2.2):
    return [fx.spawn(rng, n, pos, vel, t, (1.2, 2.6), (0.035, 0.06, 0.03, 0.05), k, drag=1.6, grav=1.6, alpha=1.0, spread=spread, vspread=(2.2, 2.2, 1.6)) for k in ("gold", "boost", "gold")]


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []
    A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); t0, end = p.t[0], p.t[-1]        # noqa: E731
    O = p.props.get("objects", {})
    if n == "p2_tyre":
        b, l_ = A("bite"), A("flop"); o = O["giant"]
        for i in range(0, len(p.t), 2):
            q = o[i, :3]
            if p.t[i] < b:
                out.append(fx.spawn(rng, 3, q - [0, 0, TYRE_R - 0.1], [0, 0, 0.9], p.t[i], (0.5, 1.1), (0.2, 0.4, 0.8, 1.5), "dust", drag=2.0, grav=0.2, alpha=0.8, spread=0.9, vspread=(1.5, 1.5, 0.5)))
            elif p.t[i] < l_:                                                       # the air going out of it
                j = min(i + 1, len(p.t) - 1); d = (o[j, :3] - o[max(i - 1, 0), :3]) / max(p.t[j] - p.t[max(i - 1, 0)], 1e-6)
                out.append(fx.spawn(rng, 5, q, d * 0.25, p.t[i], (0.35, 0.8), (0.25, 0.4, 0.6, 1.1), "smoke", drag=1.6, grav=-0.2, alpha=0.8, spread=0.5, vspread=(1.5, 1.5, 1.5)))
        i = int(np.argmin(np.abs(p.t - b))); w = O["shark"][i, :3].copy(); w[2] = track_frame(4075.0)[0][0, 2] + 0.05; vel = fx.kart_velocity(p.karts[23], i)
        out += [_burst(rng, w, vel * 0.9 + [0, 0, 2.5], b - 0.30, 90, "gravel", (2, 8), (0.03, 0.06, 0.02, 0.04), (0.4, 0.9), drag=0.5, grav=9.8, alpha=1.0),
                _burst(rng, w, vel * 0.9 + [0, 0, 1.0], b - 0.30, 24, "dust", (2, 6), (0.2, 0.4, 0.7, 1.3), (0.4, 0.9), drag=2.4, alpha=0.85),
                _burst(rng, o[i, :3], vel * 0.9, b, 34, "smoke", (3, 9), (0.2, 0.35, 0.6, 1.1), (0.3, 0.7), drag=2.4, alpha=0.9)]
        i = int(np.argmin(np.abs(p.t - l_))); q = o[i, :3] * [1, 1, 0] + [0, 0, w[2]]
        for a in np.linspace(0, 2 * np.pi, 22, endpoint=False):
            d = np.array([math.cos(a), math.sin(a), 0.0]); out.append(fx.spawn(rng, 4, q + d * 1.6, d * 9 + vel * 0.35 + [0, 0, 0.8], l_, (0.5, 1.1), (0.25, 0.45, 0.9, 1.7), "dust", drag=2.6, alpha=0.9, spread=0.3, vspread=(1.5, 1.5, 0.8)))
        out += [_burst(rng, q, vel * 0.5, l_, 60, "spark", (4, 11), **SPARK), _burst(rng, q, vel * 0.5, l_, 30, "gold", (4, 9), (0.05, 0.09, 0.02, 0.04), (0.4, 1.0), drag=1.0, grav=7.0, alpha=1.0)]
    elif n == "p2_alien":
        h, s, b = A("hit_ufo"), A("spit"), A("back"); i = int(np.argmin(np.abs(p.t - h))); vel = fx.kart_velocity(p.karts[5], i)
        out = explosion(rng, O["ufo"][i, :3] + [0, 0, 0.3], vel, h, 0.9)
        for k in range(i, len(p.t)):                                                # it smokes from then on
            if p.t[k] < b + 0.3:
                out.append(fx.spawn(rng, rng.poisson(0.8), O["ufo"][k, :3] + [0, 0, 0.9], vel * 0.6 + [0, 0, 1.2], p.t[k], (0.6, 1.2), (0.12, 0.2, 0.5, 0.9), "smoke", drag=0.9, grav=-0.3, alpha=0.8, spread=0.3, vspread=(0.4, 0.4, 0.3)))
        j = int(np.argmin(np.abs(p.t - s))); out.append(_burst(rng, O["ufo"][j, :3] - [0, 0, 0.4], vel, s, 46, "boost", (2, 8), (0.06, 0.11, 0.02, 0.04), (0.25, 0.6), drag=1.2, alpha=1.0))
        out.append(_trail(p, 15, (0, 0, 0.3), rng, 160, "boost", s, b, (0.08, 0.13, 0.02, 0.04), (0.2, 0.45), back=0.2, up=0.0, spread=0.15, vs=(0.5, 0.5, 0.5), drag=1.0, alpha=1.0))
        pos, v = _at(p, 5, b - 0.02, (0, 0, 0.5)); out += explosion(rng, pos, v * 0.8, b, 1.2)
        for pid in (5, 15):
            out.append(_trail(p, pid, (0, -0.4, 0.3), rng, 50, "smoke", b, end, size=(0.12, 0.2, 0.5, 0.9), life=(0.5, 1.0), drag=1.4, grav=-0.3, alpha=0.8))
        pos, v = _at(p, 15, A("grab"), (0, 0, 1.0)); out.append(_burst(rng, pos, v * 0.9, A("grab"), 30, "spark", (2, 6), **SPARK))
    elif n == "p2_nitro":
        k = A("nitro"); out = _nitro(p, 31, rng, k - 0.35, k, 0.5) + _nitro(p, 31, rng, k, end, 1.6) + _smoke(p, 31, rng, k - 0.3, k + 0.5, 110)
        o = O["driver31"]; g = track_frame(4160.0)[0][0, 2]
        for i in np.flatnonzero((p.t >= k + 0.05) & (p.t < k + 1.95)):              # two trouser legs on tarmac
            left = 1 - (p.t[i] - k) / 1.95; q = o[i, :3] * [1, 1, 0] + [0, 0, g + 0.06]
            out.append(fx.spawn(rng, rng.poisson(1.1 * left), q, [0, 0, 0.5], p.t[i], (0.5, 1.1), (0.08, 0.14, 0.35, 0.65), "smoke", drag=1.4, grav=-0.2, alpha=0.8, spread=0.15, vspread=(0.4, 0.4, 0.2)))
            out.append(fx.spawn(rng, rng.poisson(1.6 * left), q, [0, 0, 1.4], p.t[i], (0.15, 0.4), (.01,) * 4, "spark", drag=0.8, grav=9.8, alpha=1.0, spread=0.1, vspread=(1.6, 1.6, 0.8)))
        out += _column(rng, o[-1, :3] + [0, 0, 0.35], k + 1.7, end, 14, (0.03, 0.05, 0.14, 0.26))
    elif n == "p2_ghost":
        r_ = A("rammed"); out = _nitro(p, 31, rng, t0, r_, 1.2); pos, v = _at(p, 27, r_ - 0.02, (0, -0.9, 0.4)); out += explosion(rng, pos, v * 0.85, r_, 1.3)
        out += [_burst(rng, pos, v * 0.9, r_, 50, "spark", (3, 9), **SPARK)] + _smoke(p, 27, rng, t0, r_, 14)
    elif n == "p2_ballet":
        c = A("tutu")
        for k, pid in enumerate(DANCERS):
            s = A("slip", k); out += _smoke(p, pid, rng, s, c, 55)
            out.append(_trail(p, pid, (0, 0, 0.7), rng, 46, "gold", s + 0.5, c, (0.04, 0.07, 0.03, 0.05), (0.5, 1.1), back=0.15, up=0.5, spread=0.4, vs=(0.5, 0.5, 0.4), drag=1.0, grav=0.6, alpha=1.0))
            out += _column(rng, p.karts[pid][-1, :3] + [0, 0, 0.4], c + 1.0, end, 18)
        i = int(np.argmin(np.abs(p.t - c))); q = np.mean([p.karts[k][i, :3] for k in DANCERS], 0) + [0, 0, 0.4]; out += explosion(rng, q, np.zeros(3), c, 1.5) + _confetti(rng, q + [0, 0, 0.5], np.array([0, 0, 5.0]), c, 26, 0.4)
    elif n == "p2_anvil":
        c = A("clang"); pos, _ = _at(p, 28, c + 0.02, (0, 0.6, 0.4))
        out = [_burst(rng, pos, [0, 0, 0], c, 110, "spark", (3, 11), **SPARK), _burst(rng, pos, [0, 0, 0], c, 16, "dust", (4, 9), (0.10, 0.20, 0.3, 0.6), (0.4, 0.9), drag=3.0, alpha=0.85),
               _burst(rng, pos, [0, 0, 1], c, 30, "gold", (3, 8), (0.05, 0.09, 0.02, 0.04), (0.5, 1.1), drag=1.0, grav=6.0, alpha=1.0), _burst(rng, pos - heading_at(4440.0) * 0.6, [0, 0, 1], A("clang2"), 60, "spark", (3, 9), **SPARK)]
        out += _nitro(p, 28, rng, t0, c, 0.9) + _nitro(p, 1, rng, t0, A("clang2"), 0.9) + _column(rng, pos + [0, 0, 0.2], c + 0.35, end, 20)
    elif n in ("p2_three", "p2_duel", "p2_corner"):
        hz = {"p2_three": 2.6, "p2_duel": 3.6, "p2_corner": 3.0}[n]
        for k in np.arange(t0, end, 1 / hz):
            if n != "p2_three" or k < t0 + 1.4:
                a, v = _at(p, 22, k, (0, 0, 0.22)); b, _ = _at(p, 23, k, (0, 0, 0.22)); out.append(_burst(rng, (a + b) / 2, v * 0.85, k, 30, "spark", (1.5, 6), **SPARK))
        for pid in (22, 23):
            out += _smoke(p, pid, rng, t0, end, {"p2_three": 16, "p2_duel": 30, "p2_corner": 95}[n])
    elif n == "p2_code":
        for pid in (22, 23):
            out += _smoke(p, pid, rng, t0, end, 14)
        b = A("boost"); pos, v = _at(p, WINNER, b, (0, -0.95, 0.35)); out.append(_burst(rng, pos, v * 0.95, b + 0.45, 5, "smoke", (0.2, 0.7), (0.08, 0.12, 0.2, 0.3), (0.5, 0.9), drag=1.5, alpha=0.9))   # pff
    elif n == "p2_sky":
        for pid in (22, 23):
            out += _smoke(p, pid, rng, t0, end, 14)
    elif n == "p2_land":
        l_ = A("land"); pos, v = _at(p, WINNER, l_, (0, 1.1, 0.5))
        out = [_burst(rng, pos, v * 0.95, l_, 34, "dust", (2, 6), (0.12, 0.22, 0.4, 0.8), (0.3, 0.8), drag=2.4, alpha=0.85), _burst(rng, pos, v * 0.95, l_, 34, "gold", (2, 7), (0.05, 0.09, 0.02, 0.04), (0.4, 1.0), drag=1.0, grav=6.0, alpha=1.0),
               _burst(rng, pos - [0, 0, 0.35], v * 0.9, l_, 60, "spark", (2, 8), **SPARK)]
        for pid in (22, 23):
            out += _smoke(p, pid, rng, t0, end, 18)
    elif n == "p2_line":
        for pid in (22, 23):
            out += _smoke(p, pid, rng, t0, end, 60)
        c = A("cross"); q = tp(LAP + 0.4, 0.0, 3.6)
        out += _confetti(rng, q, np.zeros(3), c, 90)
    elif n == "p2_win":
        for k in np.arange(t0 - 0.5, end, 0.10):
            i = int(np.argmin(np.abs(p.t - k))); q = p.karts[WINNER][i, :3] + heading_at(LAP + 10) * rng.uniform(-3, 5) + [0, 0, rng.uniform(1.5, 4.0)]
            out += _confetti(rng, q, fx.kart_velocity(p.karts[WINNER], i) * 0.8, k, 11)
        out += _smoke(p, WINNER, rng, t0, end, 60)
    elif n == "p2_museum":
        q = HALL + [0, -0.4, 2.2]; out = [fx.spawn(rng, 70, q, [0, 0, 0.05], t0 - 1.0, (6.0, 9.0), (0.012, 0.018, 0.012, 0.018), "gold", drag=0.2, grav=0.0, alpha=1.0, spread=1.3, vspread=(0.06, 0.06, 0.05))]
    return fx.Particles.concat(out)
