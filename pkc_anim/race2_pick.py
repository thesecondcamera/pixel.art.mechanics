"""Plans of the reel "Pick a kart" (config/race2_pick.yaml): four karts, four accidents, and a fifth kart without a driver.

Helpers are those of the race 1 reels. The clock slows down only where `slow` says so. The white kart is in every shot,
behind the others and never mentioned: whoever plays the reel again finds it.
"""
from __future__ import annotations
import math
import os

import numpy as np
import yaml

from pkc_anim import fx
from pkc_anim.formation import _burst, _trail, bounce, drive, everywhere, heading_at, hump, kart_point, look, obj, rotz, tp_arr, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading, zero_phase
from pkc_anim.race1 import SPARK, TYRE_R, _column, _smoke, blend, drop_to, fly, splice, xyz
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame
from pkc_anim.story import idle, static_rows, u_of

RED, BLUE, YELLOW, GREEN, WHITE = 1, 2, 3, 4, 5


def load_cfg():
    with open(os.path.join(ROOT, "config/race2_pick.yaml")) as f:
        cfg = yaml.safe_load(f)
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        cfg["palette_hex"] = {k: v["hex"] for k, v in yaml.safe_load(f)["kart_colors"].items()}
    cfg["drivers"] = {k: tuple(v) for k, v in cfg["drivers"].items()}
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["path"], ln["parts"] = os.path.join(d, f"take_{ln['group']}.wav"), ln["cut"]
        ln["t1"] = ln["t"] + sum(b - a for a, b in ln["cut"]) / ln.get("tempo", 1.0) - 0.05
    return cfg


CFG = load_cfg()
EV, DRIVERS = CFG["events"], CFG["drivers"]
SHOT = {s["name"]: s for s in CFG["shots"]}
CLOCK = [tuple(x) for x in CFG["slow"]]
PROPS = {"shark": ("shark",), "fin": ("fin",), "ufo": ("ufo",), "giant": ("giant_tyre", TYRE_R), "anvil": ("anvil",), "shade": ("disc",),
         "finish": ("finish",), "wheel": ("part", RED, "wheel_RL"), "pad": ("pad", 2.0, 2.9)}


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t.copy()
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
    if WHITE in karts:                                                          # it never has a driver
        no = np.ones(len(f), bool); props.setdefault("hide_parts", {})[WHITE] = {"driver": no, "helmet": no}
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, rot, preset=preset, props=props)


def after(u, x):
    return np.clip(u - x, 0, None)


# ============================================================================================ shots
def pick_plan():
    """The question: four karts wheel to wheel, flat out at the lens."""
    f, ta, u = shot_frames("k_pick"); s0, v = 4170.0, 21.0; run = s0 + v * u; karts = {}
    for i, pid in enumerate((GREEN, YELLOW, BLUE, RED)):                       # + lat is on the left of a lens that looks back
        lat = (i - 1.5) * 1.46 + 0.07 * np.sin(2 * np.pi * 1.3 * u + (0 if i % 2 else np.pi))
        karts[pid] = drive(u, pid, run + 0.55 * np.sin(2.1 * u + 1.9 * i), lat, roll=0.02 * np.sin(8 * u + i))
    karts[WHITE] = drive(u, WHITE, run - 5.2, 0.0 * u)
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 6.5 - 0.7 * e, 0.35 * np.sin(1.1 * u), 0.95 + 0.25 * e); tgt = tp_arr(run - 1.0, 0.0, 0.78)
    p = make("k_pick", f, ta, karts, look(c, tgt, 20.5), [(0.0, 0.012, 0.2)] + [(au("k_pick", "count") + 0.72 * k, 0.010, 0.10) for k in range(3)], preset=sun_rel(heading_at(s0), 40, 14),
             helmet_yaw={RED: 0.6 * hump((u - 0.9) / 0.7), GREEN: -0.6 * hump((u - 1.5) / 0.7), BLUE: -0.5 * hump((u - 2.2) / 0.6)})
    p.cam_rot[:, 2] += 0.03 * np.sin(1.7 * u); return p


def red_plan():
    """Red leads. The fin overtakes the others through the tarmac; the shark leaps along the road with its mouth open."""
    f, ta, u = shot_frames("k_red"); m = len(u); uf, uc = au("k_red", "fin"), au("k_red", "chomp"); s0, v = 4110.0, 17.0; run = s0 + v * u; z = tp_arr(run, 0.0)[:, 2]
    k = drive(u, RED, run, 0.25 * np.sin(1.9 * u)); tau = u - uc
    yw = np.unwrap(yaw_from_heading(*track_frame(run)[1][:, :2].T))
    # the leap, in the frame of the race: from behind and below red, over it, down in front, a little to the side
    T = 1.05; y = np.clip((tau + 0.20) / T, 0, 1); rel = -2.9 + 7.0 * y; side = 0.1 - 1.5 * y
    centre = tp_arr(run + rel, side); centre[:, 2] = z - 3.3 + 5.5 * hump(y) + 0.5 * y; pt = 1.25 * np.cos(np.pi * np.clip(y * 1.02, 0, 1)); sy = yw - 0.21
    a = u_of(u, uf, uc - 0.12); frel = -13.0 + 11.4 * ease(a, "in"); ph = 3.1 * np.pi * a; flat = 1.55 + 0.85 * np.cos(ph) * (1 - 0.6 * a) - 1.3 * ease(u_of(a, 0.72, 1.0))
    fp = tp_arr(run + frel, flat); fp[:, 2] = z - 0.95 * (1 - ease(u_of(u, uf, uf + 0.2))) - 0.9 * ease(u_of(u, uc - 0.26, uc - 0.12))
    objects = {"shark": obj(m, centre, (pt, 0.0, sy), 1.15, (y > 0) & (y < 1)), "fin": obj(m, fp, (0, 0, yw + 1.15 * np.sin(ph + 0.35)), 1.7, (u > uf) & (u < uc - 0.12))}
    fwd = np.stack([-np.sin(sy), np.cos(sy), 0 * u], 1); nose = centre + (fwd * np.cos(pt)[:, None] + np.stack([0 * u, 0 * u, np.sin(pt)], 1)) * 1.75
    nose += (fwd * np.cos(pt)[:, None] + np.stack([0 * u, 0 * u, np.sin(pt)], 1)) * (1.15 - 1.5 * ease(np.clip((tau - 0.06) / 0.30, 0, 1)))[:, None]      # tossed on the teeth, then down
    g = ease(np.clip((tau + 0.21) / 0.13, 0, 1)); k[:, 0] += g * (nose[:, 0] - k[:, 0]); k[:, 1] += g * (nose[:, 1] - k[:, 1]); k[:, 4] = np.maximum(g * (nose[:, 2] - z - 0.25), 0.0); k[:, 5] = g * 0.35 * np.sin(8 * tau); k[:, 6] = 0.5 * g
    karts = {RED: k}
    for pid, gap, lat in ((BLUE, 5.4, -1.35), (YELLOW, 7.4, 2.5), (GREEN, 11.0, -1.7), (WHITE, 16.0, 0.6)):
        w = ease(np.clip((u - uf - 0.1 * gap / 2) / 0.6, 0, 1)); karts[pid] = drive(u, pid, run - gap, lat + (0.7 * np.sign(lat) * w if pid != WHITE else 0.0) + (weave(u, pid, 0.12) if pid != WHITE else 0.0), roll=0.03 * np.sin(9 * u + pid) * (pid != WHITE))
    tb = after(u, uc + 0.88); q = tp_arr(run, 0.0); up = fly(tb, [0, 0, 0.0], [0, 0, 6.6], 0.14)
    objects["wheel"] = obj(m, tp_arr(run + 3.0 + 0.4 * tb, -1.1 + 0.9 * tb) + np.stack([0 * u, 0 * u, up[:, 2]], 1), (9 * tb, 2.5 * tb, yw), 1.6, tb > 0)
    e = ease(u_of(u, 0, uc)); w = ease(np.clip((tau + 0.25) / 0.5, 0, 1)); w2 = ease(u_of(tau, 0.65, 1.05))
    c = tp_arr(run + 4.7 - 0.5 * e + 3.0 * w, 1.15 - 0.3 * e + 0.5 * w, 0.72 + 0.35 * w); tgt = tp_arr(run - 1.6 * (1 - w) + 0.6 * w, -0.1 - 0.3 * w, 0.70 + 1.0 * w * (1 - w2) + 0.15 * w2)
    p = make("k_red", f, ta, karts, look(c, tgt, 25.0 - 3.0 * w), [(uc - 0.2, 0.020, 0.10), (uc + 0.02, 0.045, 0.14), (uc + 0.85, 0.020, 0.1)], vis={RED: u < uc + 0.42}, preset=sun_rel(heading_at(s0), 42, 15), objects=objects,
             helmet_yaw={RED: 2.4 * ease(u_of(u, uc - 0.55, uc - 0.25)), BLUE: 0.0 * u, YELLOW: -0.9 * ease(u_of(u, uc + 0.7, uc + 0.9))}, spots={"up": uc - 0.2, "down": uc + 0.80}, points={"red": q})
    return p


def blue_plan():
    """Blue, happy, under the sky. The sky takes it."""
    f, ta, u = shot_frames("k_blue"); m = len(u); ul, us, uz = (au("k_blue", k) for k in ("lift", "sucked", "zip")); s0, v = 5390.0, 14.0; run = s0 + v * u
    x = u_of(u, ul, us); rise = 0.35 * ease(x) + 0.65 * x ** 2; top = 5.6
    karts = {BLUE: drive(u, BLUE, run, 0.12 * np.sin(4 * u) * (u < ul), air=top * rise * 0.93, spin=2 * np.pi * 1.4 * x ** 1.6, roll=0.45 * np.sin(5.5 * (u - ul)) * (x > 0) * (1 - 0.3 * x), pitch=0.35 * np.sin(4.1 * (u - ul)) * (x > 0))}
    sc = 1 - 0.70 * ease(u_of(u, us - 0.40, us))
    for pid, gap, lat in ((YELLOW, 6.0, 2.1), (GREEN, 8.0, -2.0), (WHITE, 13.5, 0.7)):
        karts[pid] = drive(u, pid, run - gap, lat + (weave(u, pid, 0.25) if pid != WHITE else 0.0))
    come = 1 - ease(u_of(u, 0.25, 0.80), "out"); tz = after(u, uz)
    pos = tp_arr(run + 14.0 * come + 150.0 * tz ** 2, 0.12 * np.sin(4 * u) + 6.0 * come + 25.0 * tz ** 2, top + 7.0 * come + 60.0 * tz ** 2 + 0.10 * np.sin(6 * u))
    objects = {"ufo": obj(m, pos, (0.05 * np.sin(5 * u) + 0.3 * come, 0.05 * np.cos(4 * u) - 0.35 * ease(np.clip(tz / 0.15, 0, 1)), 4.0 * u), 1.0)}
    beam = np.where((u > ul - 0.30) & (u < us + 0.12), 900.0, 0.0); e = ease(u_of(u, 0, us)); w = ease(u_of(u, 0.25, ul))
    c = tp_arr(run + 5.0 + 2.2 * w, 1.3 - 1.0 * e, 0.62); tgt = tp_arr(run - 0.2, 0.0, 0.9 + 1.9 * w + 0.45 * e); tgt[:, 2] += 1.2 * hump(tz / 0.9)
    return make("k_blue", f, ta, karts, look(c, tgt, 23.0), [(ul, 0.006, 0.3), (us, 0.014, 0.1), (uz, 0.022, 0.1)], preset=sun_rel(heading_at(s0), 60, 13), vis={BLUE: u < us}, kart_scale={BLUE: np.stack([sc] * 3, 1)},
                objects=objects, beam_light=np.concatenate([pos - [0, 0, 0.6], beam[:, None]], 1), helmet_yaw={BLUE: 0.8 * np.sin(9 * u) * (u > ul), YELLOW: 0.8 * hump((u - us) / 0.9), GREEN: -0.8 * hump((u - us - 0.2) / 0.9)},
                points={"ufo": pos, "ground": tp_arr(run, 0.0, 0.05)})


def yellow_plan():
    """A wheel over five metres high comes up behind yellow, and yellow goes round with it."""
    f, ta, u = shot_frames("k_yellow"); m = len(u); uh = au("k_yellow", "hit"); s0, v = 4085.0, 16.0; run = s0 + v * u; R = TYRE_R; z0 = float(track_frame(s0)[0][0, 2])
    rel = zero_phase(np.interp(u, [0.0, 0.5, uh, u[-1] + 0.02], [-19.0, -14.0, 0.0, 1.2]), 1 / FPS, 0.10); rel += 0.0 - np.interp(uh, u, rel); st = run + rel; th = (st - st[0]) / R
    hd, rt = track_frame(st)[1], -track_frame(st)[2]; yw = np.unwrap(yaw_from_heading(hd[:, 0], hd[:, 1])); ctr = tp_arr(st, 0.0, R + bounce((u + 0.12) % 0.62, 0.62, 0.12, 1))
    objects = {"giant": obj(m, ctr, (-th, 0.025 * np.sin(5 * u), yw), 1.0)}
    free = drive(u, YELLOW, run, 0.45 * np.sin(5.2 * u) * ease(u_of(u, 0.5, 1.0)) * (1 - ease(u_of(u, uh - 0.3, uh))), spin=0.10 * np.sin(9 * u))
    a = th - np.interp(uh, u, th); out = np.stack([-np.sin(a), -np.cos(a)], 1)                     # turned with the wheel since it was caught; outward normal (forward, up)
    P = ctr + hd * (out[:, 0] * (R + 0.02))[:, None] + np.stack([0 * u, 0 * u, out[:, 1] * (R + 0.02)], 1)
    stuck = np.zeros((m, 10)); stuck[:, :2] = P[:, :2]; stuck[:, 2] = z0; stuck[:, 3] = yw; stuck[:, 4] = P[:, 2] - z0; stuck[:, 5] = np.pi - a; on = u >= uh
    sq = np.where(on, 0.78, 0.10 * ease(u_of(u, uh - 0.10, uh))); karts = {YELLOW: splice(free, stuck, on)}
    g = ease(u_of(u, 0.7, 1.3)); karts[GREEN] = drive(u, GREEN, run + 3.6 + 1.5 * g, -1.0 - 1.9 * g, spin=-0.25 * hump((u - 0.7) / 0.7))
    karts[WHITE] = drive(u, WHITE, run - 9.0 + 3.1 * after(u, 0.4), 3.45 + 0.0 * u)                # past the whole thing, at its own pace
    front = 7.0 + 2.6 * ease(u_of(u, 0.4, uh)) + 0.9 * ease(u_of(u, uh, uh + 0.7)); c = tp_arr(run + front, 1.0 * np.sin(0.7 * u + 0.4), 0.95); tgt = tp_arr(run + front - 11.0, 0.0, 1.35 + 0.65 * ease(u_of(u, 0.3, 1.4)))
    return make("k_yellow", f, ta, karts, look(c, tgt, 24.0), [(k * 0.62 + 0.5, 0.008, 0.10) for k in range(5)] + [(uh, 0.040, 0.13)], preset=sun_rel(heading_at(s0), 50, 22), objects=objects,
                kart_scale={YELLOW: np.stack([1 + 0.45 * sq, 1 + 0.30 * sq, 1 - sq], 1)}, helmet_yaw={YELLOW: 2.5 * ease(u_of(u, 0.95, 1.2)) * (u < uh), GREEN: 2.0 * hump((u - 1.0) / 1.1)})


CRUSH = LAP - 2.6


def green_plan():
    """The finish is right there. Then one take beyond the line: the anvil, the silence, and somebody who was never in a hurry."""
    f, ta, u = shot_frames("k_green"); m = len(u); uk, uc, un, ux = (au("k_green", k) for k in ("cut", "clang", "notice", "cross")); v = 19.0; late = u >= uk
    sg = CRUSH + v * (u - uc); hit = u >= uc; tau = after(u, uc); P, H, _ = track_frame(CRUSH, 0.0); yw = float(yaw_from_heading(H[0, 0], H[0, 1])); lat = 0.35 * np.sin(4.5 * u) * (1 - ease(u_of(u, uk, uc - 0.3)))
    sq = np.clip(np.where(hit, 0.80 - 0.22 * np.exp(-tau / 0.07) * np.cos(2 * np.pi * tau / 0.16), 0.0), 0, 0.88)
    karts = {GREEN: splice(drive(u, GREEN, np.minimum(sg, CRUSH), lat, spin=0.12 * np.sin(4.5 * u + 1) * (1 - ease(u_of(u, uk, uc - 0.3)))), static_rows(m, P[0], yw), hit)}
    vw = 4.2; sw = LAP - 0.9 + vw * (u - ux); karts[WHITE] = drive(u, WHITE, sw, np.full(m, 2.0) - 0.25 * ease(u_of(sw, LAP - 12, LAP - 4)))
    T = 0.34; top = karts[GREEN][:, :3] + np.stack([0 * u, 0 * u, 0.26 + 9.0 * drop_to(u - uc, T) + 0.16 * hump(tau / 0.16)], 1); grow = ease(u_of(u, uk + 0.05, uc - 0.05)); fy = float(yaw_from_heading(*heading_at(LAP)[:2]))
    objects = {"finish": obj(m, tp_arr(np.full(m, LAP)), (0, 0, fy), 1.0), "anvil": obj(m, top, (0, 0.03 * np.sin(40 * tau) * np.exp(-tau / 0.1) * hit, yw + 0.35), 1.25, u > uc - T),
               "shade": obj(m, karts[GREEN][:, :3] + [0, 0, 0.012], (0, 0, 0), 0.25 + 1.0 * grow, late & ~hit)}
    e = ease(u_of(u, 0, uk)); cA = tp_arr(sg - 4.3 + 0.7 * e, -0.9 + 1.1 * e, 1.05); tA = tp_arr(sg + 5.0, 0.0, 1.15)
    w = ease(np.clip(tau / 0.4, 0, 1), "out"); n = ease(u_of(u, un - 0.2, un + 0.7)); r = ease(u_of(u, ux - 1.0, ux + 0.5))
    cB = tp_arr(LAP + 3.5 + 0.7 * w + 0.5 * n + 5.2 * r, -1.4 + 0.3 * w + 0.7 * n, 0.95 + 0.25 * w - 0.05 * n)
    green = tp_arr(np.maximum(np.minimum(sg, CRUSH), CRUSH - 14.0), 0.0, 0.72 + 0.35 * (1 - w)); white = tp_arr(sw, 1.75, 0.62); tB = blend(green, white, 0.52 * n + 0.48 * r)
    L = late[:, None]; shakes = [(uc, 0.060, 0.15)]
    return make("k_green", f, ta, karts, look(np.where(L, cB, cA), np.where(L, tB, tA), np.where(late, 23.0 + 24.0 * (1 - ease(u_of(u, uk, uc - 0.35))) + 2.0 * r, 23.0)), shakes, preset=sun_rel(heading_at(LAP - 12), 40, 15), kart_scale={GREEN: np.stack([1 + 0.45 * sq, 1 + 0.30 * sq, 1 - sq], 1)},
                objects=objects, helmet_yaw={GREEN: 0.9 * np.sin(5.0 * after(u, uk)) * ~hit})


def empty_plan():
    """Over the line it stops. Round it: a seat, a wheel, nobody; then its wing, with a name on it."""
    f, ta, u = shot_frames("k_empty"); m = len(u); uq, ua = au("k_empty", "seat"), au("k_empty", "cta"); s1 = LAP + 13.0; T = 1.0
    s = s1 - 2.4 * (1 - u_of(u, 0, T)) ** 2; r = drive(u, WHITE, s, np.full(m, 0.0), pitch=-0.05 * hump((u - T + 0.15) / 0.35)); r[:, 4] += 1.5 * idle(ta, WHITE); r[:, 8] = 0.13 * np.sin(2.6 * (u - T)) * (u > T)   # the wheel turns by itself
    p, yw = r[-1, :3].copy(), float(r[-1, 3]); R = rotz(yw); a1 = ease(u_of(u, 0.0, uq + 0.25)); a2 = ease(u_of(u, uq + 0.35, ua + 0.55)); creep = u_of(u, ua, u[-1])
    az = 0.42 + 0.50 * a1 + (math.pi - 0.92 - 0.10) * a2 + 0.12 * creep; dist = 3.5 - 1.0 * a1 + 0.55 * a2 - 0.35 * creep; h = 0.95 + 1.15 * a1 - 0.10 * a2
    off = np.stack([-np.sin(az) * dist, np.cos(az) * dist, h], 1) @ R.T; c = r[:, :3] + off; tgt = r[:, :3] + np.stack([0 * u, 0 * u, 0.40 + 0.10 * a1 - 0.10 * a2], 1)
    glow = ease(u_of(u, uq, uq + 0.2)); pulse = 1.0 + 0.04 * np.sin(7 * u) * glow + 0.25 * np.exp(-after(u, ua) / 0.12) * (u >= ua); bl = np.column_stack([np.broadcast_to(p + [0, 0, 1.7], (m, 3)), 260 * glow + 60 * np.sin(7 * u) * glow])
    objects = {"finish": obj(m, tp_arr(np.full(m, LAP)), (0, 0, float(yaw_from_heading(*heading_at(LAP)[:2]))), 1.0), "pad": obj(m, xyz(m, p), (0, 0, yw), np.maximum(glow * pulse, 0.01), glow > 0.02)}
    return make("k_empty", f, ta, {WHITE: r}, look(c, tgt, 25.0 + 3.0 * a1 - 1.0 * a2), [(uq, 0.008, 0.1), (ua, 0.014, 0.1)], preset=sun_rel(heading_at(s1), 38, 16), objects=objects, beam_light=bl, points={"seat": r[:, :3] + R @ np.array([0.0, -0.25, 0.75])})


PLANS = {"k_pick": pick_plan, "k_red": red_plan, "k_blue": blue_plan, "k_yellow": yellow_plan, "k_green": green_plan, "k_empty": empty_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


# ======================================================================================== particles
CONFETTI = dict(size=(0.05, 0.09, 0.05, 0.08), life=(1.6, 3.2), drag=1.6, grav=2.2, alpha=1.0)


def _hit(rng, q, v, t, k=1.0):
    return [_burst(rng, q, v, t, int(60 * k), "spark", (3, 9), **SPARK), _burst(rng, q, v, t, int(24 * k), "gold", (3, 7), (0.05, 0.09, 0.02, 0.04), (0.4, 0.9), drag=1.0, grav=7.0, alpha=1.0),
            _burst(rng, q, np.asarray(v) * 0.8, t, int(26 * k), "dust", (3, 8), (0.15, 0.28, 0.55, 1.0), (0.4, 0.9), drag=2.8, alpha=0.85)]


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; A = lambda k: float(act(EV[k])); t0, end = p.t[0], p.t[-1]       # noqa: E731
    at = lambda t: int(np.argmin(np.abs(p.t - t))); O = p.props.get("objects", {})                                                          # noqa: E731
    if n == "k_pick":
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0 - 0.3, end, 10)
        for k, (l, r) in enumerate(((RED, BLUE), (BLUE, YELLOW), (YELLOW, GREEN))):                                                            # wheels touch
            for tb in np.arange(t0 + 0.12 + 0.13 * k, end, 0.77):
                a, b = kart_point(p.karts[l], (0, 0, 0.22))[at(tb)], kart_point(p.karts[r], (0, 0, 0.22))[at(tb)]
                out.append(_burst(rng, (a + b) / 2, fx.kart_velocity(p.karts[l], at(tb)) * 0.9, tb, 26, "spark", (1.5, 6), **SPARK))
    elif n == "k_red":
        o = O["fin"]; h = track_frame(4130.0)[1][0]
        for i in np.flatnonzero(o[:, 7] > 0):
            q = o[i, :3].copy(); q[2] = p.karts[BLUE][i, 2] + 0.05
            out += [fx.spawn(rng, rng.poisson(2.2), q, h * 12 + [0, 0, 2.0], p.t[i], (0.3, 0.7), (0.03, 0.06, 0.02, 0.03), "gravel", drag=0.5, grav=9.8, alpha=1.0, spread=0.15, vspread=(1.3, 1.3, 0.8)),
                    fx.spawn(rng, rng.poisson(0.7), q, h * 9 + [0, 0, 0.5], p.t[i], (0.4, 0.8), (0.08, 0.14, 0.3, 0.5), "dust", drag=2.0, grav=0.1, alpha=0.7, spread=0.1, vspread=(0.4, 0.4, 0.2))]
        for tb, rel, lat, k in ((p.t[0] + p.props["spots"]["up"], -1.6, 0.1, 1.0), (p.t[0] + p.props["spots"]["down"], 2.8, -1.2, 0.8)):          # out of the road, back into it
            q = tp_arr(np.array([4110.0 + 17.0 * (tb - t0) + rel]), lat, 0.05)[0]
            out += [_burst(rng, q, h * 13 + [0, 0, 3.0], tb, int(130 * k), "gravel", (2, 8), (0.04, 0.09, 0.03, 0.05), (0.5, 1.2), drag=0.5, grav=9.8, alpha=1.0), _burst(rng, q, h * 11 + [0, 0, 1.0], tb, int(28 * k), "dust", (2, 6), (0.2, 0.4, 0.7, 1.2), (0.4, 0.9), drag=2.4, alpha=0.85)]
        for pid in (BLUE, YELLOW, GREEN):
            out += _smoke(p, pid, rng, A("fin") + 0.2, end, 30)
    elif n == "k_blue":
        out = [_trail(p, BLUE, (0, 0, 0.1), rng, 60, "boost", A("lift") - 0.2, A("sucked"), (0.03, 0.05, 0.02, 0.03), (0.4, 0.8), back=1.0, up=3.0, spread=0.6, vs=(0.6, 0.6, 1.0), drag=0.1, grav=0.0, alpha=1.0)]
        i = at(A("sucked")); out.append(_burst(rng, O["ufo"][i, :3], fx.kart_velocity(p.karts[GREEN], i), A("sucked"), 40, "boost", (1, 5), (0.05, 0.09, 0.02, 0.03), (0.3, 0.6), drag=0.5, alpha=1.0))
        for pid in (YELLOW, GREEN):
            out += _smoke(p, pid, rng, t0, end, 14)
    elif n == "k_yellow":
        o = O["giant"]
        for i in range(0, len(p.t), 2):
            out.append(fx.spawn(rng, 3, o[i, :3] - [0, 0, TYRE_R - 0.1], [0, 0, 0.9], p.t[i], (0.5, 1.1), (0.2, 0.4, 0.8, 1.5), "dust", drag=2.0, grav=0.2, alpha=0.8, spread=0.9, vspread=(1.5, 1.5, 0.5)))
        i = at(A("hit") - 0.03); out += _hit(rng, p.karts[YELLOW][i, :3] + [0, 0, 0.3], fx.kart_velocity(p.karts[YELLOW], i) * 0.85, A("hit"), 1.2) + _smoke(p, GREEN, rng, t0 + 0.6, end, 34) + _smoke(p, YELLOW, rng, t0 + 0.6, A("hit"), 50)
    elif n == "k_green":
        c = A("clang"); q = p.karts[GREEN][-1, :3] + [0, 0, 0.1]
        out = _smoke(p, GREEN, rng, t0, A("cut"), 26) + _hit(rng, q + [0, 0, 0.2], [0, 0, 0], c, 1.4) + _column(rng, q + [0, 0, 0.2], c + 0.3, end, 14)
        for k in range(14):                                                                                                                 # confetti for a winner nobody expected
            x = tp_arr(np.array([LAP + 0.4]), -5.0 + 10.0 * k / 13, 4.4)[0]; out.append(_burst(rng, x, [0, 0, 0.5], A("cross") + 0.012 * k, 9, ("gold", "boost")[k % 2], (0.5, 3.5), **CONFETTI))
    elif n == "k_empty":
        for k in range(22):
            x = tp_arr(np.array([LAP + rng.uniform(1, 8)]), rng.uniform(-5, 5), rng.uniform(3, 6))[0]; out.append(_burst(rng, x, [0, 0, 0], t0 - 1.0 + 0.09 * k, 5, ("gold", "boost")[k % 2], (0.3, 1.5), **CONFETTI))
        c = A("cta"); q = p.karts[WHITE][-1, :3]
        for a in np.linspace(0, 2 * np.pi, 20, endpoint=False):
            d = np.array([math.cos(a), math.sin(a), 0.0]); out.append(fx.spawn(rng, 4, q + d * 1.1, d * 5 + [0, 0, 1.0], c, (0.3, 0.7), (0.03, 0.05, 0.01, 0.02), "boost", drag=2.4, alpha=1.0, spread=0.2, vspread=(1.0, 1.0, 0.6)))
    return fx.Particles.concat(out)
