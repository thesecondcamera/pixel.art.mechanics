"""New shots for the nine test versions of "Pick a kart" (config/race2_more.yaml).

m_bite: the line-up and the shark in one take. m_shark, m_ufo, m_wheel: the accidents of race2_pick seen from another side
and happening to a kart of another colour, on the same clock (so their sound is the same).
"""
from __future__ import annotations
from dataclasses import replace

import numpy as np

from pkc_anim import race2_pick as P
from pkc_anim.formation import _burst, drive, heading_at, hump, look, obj, tp_arr
from pkc_anim.motion import ease, yaw_from_heading
from pkc_anim.race1 import _smoke, fly
from pkc_anim.shots import frames_of, sun_rel, track_frame
from pkc_anim.story import u_of

RED, BLUE, YELLOW, GREEN, WHITE = P.RED, P.BLUE, P.YELLOW, P.GREEN, P.WHITE
DRIVERS, PROPS = P.DRIVERS, P.PROPS
BITE = 1.50                                                   # m_bite: seconds from the first frame to the bite
SHARK_KART, UFO_KART, WHEEL_KART = YELLOW, GREEN, RED         # who it happens to in the side views


def slow(u):
    """Output time -> action time in m_bite: half speed while the kart is on the teeth."""
    return u - 0.45 * np.clip(u - (BITE - 0.08), 0.0, 0.65)


def swap(p, name, a, b, cam, **props):
    """The same accident for kart `b` instead of `a`, from another camera."""
    who = {a: b, b: a}

    def turn(v):
        return {who.get(k, k) if isinstance(k, int) else k: turn(x) for k, x in v.items()} if isinstance(v, dict) else v
    return replace(p, name=name, karts=turn(p.karts), visible=turn(p.visible), cam=cam, props={**turn(p.props), **props})


def bite_plan():
    """Four abreast, a fin already behind red. No cut: the shark comes up under it and the camera backs away."""
    f, t = frames_of(0.0, 5.0); u = slow(t); m = len(u); s0, v = 4170.0, 19.0; run = s0 + v * u; karts = {}; lr = 1.5 * 1.46; tau = u - BITE; z = tp_arr(run, lr)[:, 2]
    for i, pid in enumerate((GREEN, YELLOW, BLUE, RED)):
        away = -(0.9 - 0.25 * (2 - i)) * ease(u_of(tau, -0.05, 0.6)) if pid != RED else 0.0
        karts[pid] = drive(u, pid, run + 0.45 * np.sin(2.1 * u + 1.9 * i) * (pid != RED), (i - 1.5) * 1.46 + 0.06 * np.sin(8 * u + (0 if i % 2 else np.pi)) + away, roll=0.02 * np.sin(8 * u + i), spin=(0.16 * np.sin(11 * tau) * hump(tau / 1.1) if pid != RED else 0.0))
    karts[WHITE] = drive(u, WHITE, run - 5.2 - 1.0 * ease(u_of(tau, 0, 1)), 0.0 * u); k = karts[RED]
    yw = np.unwrap(yaw_from_heading(*track_frame(run)[1][:, :2].T)); T = 1.05; y = np.clip((tau + 0.20) / T, 0, 1); rel = -2.9 + 6.2 * y; side = lr + 0.1 - 0.7 * y
    centre = tp_arr(run + rel, side); centre[:, 2] = z - 3.3 + 5.5 * hump(y) + 0.5 * y; pt = 1.25 * np.cos(np.pi * np.clip(y * 1.02, 0, 1)); sy = yw - 0.10
    a = u_of(u, 0.0, BITE - 0.14); ph = 2.2 * np.pi * a + 0.6; fp = tp_arr(run - 6.2 + 4.4 * a, lr + 0.55 * np.cos(ph) * (1 - a) + 0.25); fp[:, 2] = z - 0.9 * ease(u_of(u, BITE - 0.26, BITE - 0.12))
    objects = {"shark": obj(m, centre, (pt, 0.0, sy), 1.15, (y > 0) & (y < 1)), "fin": obj(m, fp, (0, 0, yw + 1.0 * np.sin(ph + 0.35)), 1.7, u < BITE - 0.12)}
    axis = np.stack([-np.sin(sy) * np.cos(pt), np.cos(sy) * np.cos(pt), np.sin(pt)], 1); nose = centre + axis * (2.9 - 1.5 * ease(np.clip((tau - 0.06) / 0.30, 0, 1)))[:, None]
    g = ease(np.clip((tau + 0.21) / 0.13, 0, 1)); k[:, 0] += g * (nose[:, 0] - k[:, 0]); k[:, 1] += g * (nose[:, 1] - k[:, 1]); k[:, 4] = np.maximum(g * (nose[:, 2] - z - 0.25), 0.0); k[:, 5] = g * 0.35 * np.sin(8 * tau); k[:, 6] = 0.5 * g
    tb = np.clip(tau - 0.88, 0, None); up = fly(tb, [0, 0, 0.0], [0, 0, 6.6], 0.14)
    objects["wheel"] = obj(m, tp_arr(run + 2.6 + 0.4 * tb, 1.3 - 0.7 * tb) + np.stack([0 * u, 0 * u, up[:, 2]], 1), (9 * tb, 2.5 * tb, yw), 1.6, tb > 0)
    w = ease(np.clip((tau + 0.22) / 0.55, 0, 1)); w2 = ease(u_of(tau, 0.75, 1.3)); e = ease(u_of(u, 0, BITE))
    c = tp_arr(run + 7.3 - 0.6 * e + 1.6 * w * (1 - 0.9 * w2), 0.10 + 0.5 * w * (1 - w2) - 0.9 * w2, 0.85 + 0.30 * w); tgt = tp_arr(run - 1.0 + 0.6 * w, 0.10 + 0.8 * w * (1 - w2) - 0.8 * w2, 0.85 + 0.95 * w * (1 - w2))
    return P.make("m_bite", f, t, karts, look(c, tgt, 20.5), [(0.0, 0.012, 0.2), (BITE - 0.2, 0.020, 0.10), (BITE + 0.02, 0.045, 0.14), (BITE + 1.3, 0.020, 0.1)], vis={RED: u < BITE + 0.42}, preset=sun_rel(heading_at(s0), 40, 14), objects=objects,
                  helmet_yaw={RED: 2.4 * ease(u_of(u, BITE - 0.55, BITE - 0.25)), BLUE: 1.1 * hump(np.clip((tau + 0.1) / 1.4, 0, 1)), YELLOW: 0.9 * hump(np.clip(tau / 1.5, 0, 1))}, at=dict(run=run, lat=lr, t=t, tau=tau))


def clock(name):
    f, ta, u = P.shot_frames(name)
    return u


def shark_plan():
    """Beside the kart, low: the fin closes in from behind, and the whole fish goes over."""
    p = P.red_plan(); u = clock("k_red"); uc = P.au("k_red", "chomp"); run = 4110.0 + 17.0 * u; tau = u - uc; w = ease(np.clip((tau + 0.45) / 0.6, 0, 1)); a = ease(u_of(u, 0.0, uc))
    fin = p.props["objects"]["fin"]; b = u_of(u, 0.0, uc - 0.12); ph = 2.6 * np.pi * b; z = tp_arr(run, 0.0)[:, 2]; fin[:, :3] = tp_arr(run - 4.0 + 2.2 * b, 0.35 + 0.35 * np.cos(ph)); fin[:, 5] = np.unwrap(yaw_from_heading(*track_frame(run)[1][:, :2].T)) + 0.30 * np.sin(ph + 0.35)
    fin[:, 2] = z - 0.95 * (1 - ease(u_of(u, 0.12, 0.45))) - 0.9 * ease(u_of(u, uc - 0.26, uc - 0.12)); fin[:, 7] = (u > 0.12) & (u < uc - 0.12)
    c = tp_arr(run - 1.7 + 0.3 * a + 1.5 * w, 5.2 + 0.7 * w, 0.75 + 0.35 * w); tgt = tp_arr(run - 1.7 + 0.3 * a + 1.5 * w, 0.0, 0.75 + 1.0 * w * (1 - ease(u_of(tau, 0.7, 1.1))))
    return swap(p, "m_shark", RED, SHARK_KART, look(c, tgt, 20.0 - 2.0 * w))


def ufo_plan():
    """From behind the kart: the saucer comes down the straight and stops over it."""
    p = P.blue_plan(); u = clock("k_blue"); ul, us = P.au("k_blue", "lift"), P.au("k_blue", "sucked"); run = 5390.0 + 14.0 * u; w = ease(u_of(u, 0.2, ul)); e = ease(u_of(u, 0, us))
    c = tp_arr(run - 4.2 - 2.6 * w, 0.9 - 0.7 * e, 0.95 - 0.30 * w); tgt = tp_arr(run + 0.6, 0.0, 0.9 + 1.9 * w + 0.45 * e)
    return swap(p, "m_ufo", BLUE, UFO_KART, look(c, tgt, 22.0), points={**p.props["points"]})


def wheel_plan():
    """From the side: a small kart, and five metres of tyre gaining on it."""
    p = P.yellow_plan(); u = clock("k_yellow"); uh = P.au("k_yellow", "hit"); run = 4085.0 + 16.0 * u; e = ease(u_of(u, 0.0, uh)); w = ease(u_of(u, uh, uh + 0.5)); g = p.props["objects"]["giant"][:, :3]
    c = tp_arr(run - 2.4 + 2.2 * e, 6.6, 0.95); tgt = tp_arr(run - 2.4 + 2.2 * e, 0.0, 1.5 + 0.75 * e)
    return swap(p, "m_wheel", YELLOW, WHEEL_KART, look(c, tgt, 18.0 - 0.8 * w), points={"giant": g + [0, 0, 0.9]})


FRIDAY = 3.55                                                 # m_friday: seconds from the first frame to the hit


def friday_plan():
    """m_wheel again, the approach at half speed (there are two sentences to say), rendered at the full frame rate."""
    p = wheel_plan(); f, t = frames_of(0.0, 5.30); a, b = 11.07, P.EV["hit"]; src = np.where(t < FRIDAY, a + (b - a) * t / FRIDAY, b + (t - FRIDAY)); m = len(p.frames); x = src * 60 - p.frames[0]

    def pick(v):
        if isinstance(v, dict):
            return {k: pick(q) for k, q in v.items()}
        if not (isinstance(v, np.ndarray) and v.ndim and len(v) == m):
            return v
        i = np.clip(np.floor(x).astype(int), 0, m - 1); j = np.minimum(i + 1, m - 1); w = np.clip(x - i, 0, 1)
        if v.dtype == bool:
            return v[i]
        gap = np.abs(np.diff(v, axis=0, append=v[-1:]))[i]; w = w.reshape((-1,) + (1,) * (v.ndim - 1)); return np.where(gap > 0.8, v[i], v[i] * (1 - w) + v[j] * w)      # no blending over the splice
    return replace(p, name="m_friday", frames=f, t=pick(p.t), karts=pick(p.karts), visible=pick(p.visible), cam=pick(p.cam), cam_rot=pick(p.cam_rot), props=pick(p.props))


PLANS = {"m_bite": bite_plan, "m_shark": shark_plan, "m_ufo": ufo_plan, "m_wheel": wheel_plan, "m_friday": friday_plan}
BASE = {"m_shark": "k_red", "m_ufo": "k_blue", "m_wheel": "k_yellow", "m_friday": "k_yellow"}
_CACHE = {}


def plan(name):
    if name in P.PLANS:
        return P.plan(name)
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


def particles(p, ev=None):
    if p.name in BASE:                                         # same places, same times
        raw = P.plan(BASE[p.name])
        return P.particles(raw if p.name == "m_friday" else replace(raw, props={**raw.props, "objects": p.props["objects"]}))
    if p.name != "m_bite":
        return P.particles(p)
    from pkc_anim import fx
    rng = np.random.default_rng(7); A = p.props["at"]; out = []; h = track_frame(A["run"][0])[1][0]; t = p.t; i = lambda tau: int(np.argmin(np.abs(A["tau"] - tau)))   # noqa: E731
    fin = p.props["objects"]["fin"]
    for j in np.flatnonzero(fin[:, 7] > 0):
        q = fin[j, :3].copy(); q[2] = p.karts[BLUE][j, 2] + 0.05
        out += [fx.spawn(rng, rng.poisson(2.0), q, h * 13 + [0, 0, 2.0], t[j], (0.3, 0.6), (0.03, 0.06, 0.02, 0.03), "gravel", drag=0.5, grav=9.8, alpha=1.0, spread=0.15, vspread=(1.2, 1.2, 0.8)),
                fx.spawn(rng, rng.poisson(0.6), q, h * 9 + [0, 0, 0.5], t[j], (0.4, 0.8), (0.08, 0.14, 0.3, 0.5), "dust", drag=2.0, grav=0.1, alpha=0.7, spread=0.1, vspread=(0.4, 0.4, 0.2))]
    for tau, rel, lat, k in ((-0.18, -1.6, A["lat"], 1.0), (0.82, 2.4, 1.6, 0.8)):
        j = i(tau); q = tp_arr(np.array([A["run"][j] + rel]), lat, 0.05)[0]
        out += [_burst(rng, q, h * 14 + [0, 0, 3.0], t[j], int(130 * k), "gravel", (2, 8), (0.04, 0.09, 0.03, 0.05), (0.5, 1.2), drag=0.5, grav=9.8, alpha=1.0), _burst(rng, q, h * 12 + [0, 0, 1.0], t[j], int(26 * k), "dust", (2, 6), (0.2, 0.4, 0.7, 1.2), (0.4, 0.9), drag=2.4, alpha=0.85)]
    for pid in (BLUE, YELLOW, GREEN):
        out += _smoke(p, pid, rng, t[0] - 0.3, t[-1], 12)
    return fx.Particles.concat(out)
