"""Plans of the reel "Race 3: entries open" (config/race3_open.yaml): what is new on the website.

The grid and the friend code are the plans of pkc_anim.race2_open, run on this
reel's script. New here: the hook, the row of four karts that explains the points, and their start. Karts carry made-up
names ("your-boss") and looks made of the website's garage options: no participant appears in this reel.
"""
from __future__ import annotations
import os

import numpy as np
import yaml

from pkc_anim import fx
from pkc_anim import race2_open as O
from pkc_anim.formation import _trail, drive, heading_at, hump, look, tp_arr, weave
from pkc_anim.motion import ease
from pkc_anim.race1 import _nitro, _smoke, blend
from pkc_anim.shots import ROOT, sun_rel
from pkc_anim.story import idle, u_of
from pkc_look import garage

EX, BOSS, BESTIE, PLAIN, MINE = O.EX, O.BOSS, O.BESTIE, O.PLAIN, O.MINE


def load_cfg():
    with open(os.path.join(ROOT, "config/race3_open.yaml")) as f:
        cfg = yaml.safe_load(f)
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        colors = yaml.safe_load(f)["kart_colors"]
    who = [dict(kart=k, name=n, color=c, look=garage.default_look(c, colors) | look_) for k, (n, c, look_) in cfg["drivers"].items()]
    cfg["drivers"] = garage.use({"drivers": who}); cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
    d = os.path.join(ROOT, "cache/vo_gemini", "Orus", cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        import soundfile as sf
        i = sf.info(os.path.join(d, ln.get("piece", ln["id"]) + ".wav")); sec = sum(b - a for a, b in ln["keep"]) if ln.get("keep") else i.duration - 0.10
        ln["t1"] = ln["t"] + sec / ln.get("tempo", 1.0)
    return cfg


CFG = load_cfg()
O.configure(CFG)
EV, DRIVERS, SHOT, PROPS, SLOTS = CFG["events"], CFG["drivers"], O.SHOT, O.PROPS, O.SLOTS
act, shot_frames, au, make, after = O.act, O.shot_frames, O.au, O.make, O.after


# ============================================================================================ shots
def hook_plan():
    """The kart of the game, sideways, comes through two others; at "HERE!" its nitro throws it past the lens."""
    f, ta, u = shot_frames("r_hook"); s0, v = 4775.0, 19.0; run = s0 + v * u; ub = au("r_hook", "here"); tau = after(u, ub - 0.10)
    rel = -2.6 + 1.7 * ease(u_of(u, 0.0, ub - 0.2)) + 2.9 * tau ** 1.5; lat = 0.45 * np.sin(2.6 * u + 0.2) * (1 - ease(u_of(u, 1.1, 1.8)))
    sl = 0.80 * np.cos(2.6 * u - 0.1) * (1 - ease(u_of(u, 1.5, ub)))
    k = drive(u, MINE, run + rel, lat, spin=sl, roll=0.05 * np.sin(5 * u), pitch=0.10 * np.exp(-tau / 0.25) * (tau > 0)); karts = {MINE: k}
    part = 0.55 * ease(u_of(u, 1.2, 2.1))
    for pid, gap, la in ((EX, 1.6, -1.70), (BOSS, 0.8, 1.70), (8, 11.5, -1.2), (6, 14.5, 1.3), (11, 18.0, 0.1), (14, 21.5, -1.6)):
        karts[pid] = drive(u, pid, run - gap - (0.7 * tau if gap < 5 else 0), la + (np.sign(la) * part if gap < 5 else 0) + weave(u, pid, 0.15), spin=-0.22 * np.sign(la) * hump((u - 1.6) / 1.2) * (gap < 5))
    cs = run + 2.9 + 0.5 * ease(u_of(u, 1.2, ub)); c = tp_arr(cs, 1.0 - 2.1 * ease(u_of(u, 0, ub)), 0.62 + 0.10 * np.sin(2 * u)); tgt = tp_arr(run - 1.6, 0.45 * lat, 0.52)
    p = make("r_hook", f, ta, karts, look(c, tgt, 25.0 - 4.0 * ease(np.clip(tau / 0.3, 0, 1))), [(ub, 0.024, 0.12)], preset=sun_rel(heading_at(s0 + 20), 45, 14),
             objects={"neon": O.neon_under(k)}, beam_light=O.neon_light(k), helmet_yaw={EX: 0.8 * hump((u - 1.5) / 1.0), BOSS: -0.8 * hump((u - 1.6) / 1.0)})
    p.cam_rot[:, 2] += 0.08 * np.sin(2.1 * u); return p


ROW = [(row[0], lat) for row, lat in zip(CFG["points"], (-3.0, -1.0, 1.0, 3.0))]          # who, and where across the road
ROW_S = 4560.0
SHAKE = {EX: 0.0, BOSS: 1.0, BESTIE: 2.2, MINE: 4.5}                                       # how much each engine wants to go


def _parked(u, ta, pid, lat):
    r = drive(u, pid, np.full(len(u), ROW_S), np.full(len(u), lat)); k = SHAKE[pid]
    r[:, 4] = k * idle(ta, pid) + 0.0022 * k * np.abs(np.sin(61 * u + pid)); r[:, 6] = 0.003 * k * np.sin(47 * u + pid); return r


def row_plan():
    """All four first; then one at a time, from who never played to the fastest."""
    f, ta, u = shot_frames("r_row"); karts = {pid: _parked(u, ta, pid, lat) for pid, lat in ROW}
    at = [au("r_row", "count0") - 0.45, au("r_row", "count1") - 1.00, au("r_row", "count2") - 0.35, au("r_row", "count3") - 1.10]; w = ease(u_of(u, 0.15, at[0]))
    lat = np.full(len(u), ROW[0][1]); swing = np.zeros(len(u))
    for i in (1, 2, 3):
        lat += (ROW[i][1] - ROW[i - 1][1]) * ease(u_of(u, at[i] - 0.15, at[i] + 0.42)); swing += hump((u - at[i] + 0.15) / 0.57)
    push = 0.7 * ease(u_of(u, at[3] + 0.4, u[-1])); d = 2.95 + 0.35 * swing - 0.7 * push
    near, far = tp_arr(ROW_S + d, lat - 0.95, 0.90 - 0.25 * push), tp_arr(ROW_S + 9.6 - 1.4 * u, -1.6 + 0.6 * u, 1.7)
    c = blend(far, near, w); tgt = blend(tp_arr(np.full(len(u), ROW_S), 0 * u, 0.9), tp_arr(np.full(len(u), ROW_S), lat, 0.72), w)
    helm = {EX: -0.9 * hump((u - at[0] - 0.6) / 1.3), BOSS: 0.4 * np.sin(1.4 * u), BESTIE: 0.5 * hump((u - at[2]) / 1.2), MINE: 0.35 * hump((u - at[3] - 0.3) / 1.0)}
    k = karts[MINE]; return make("r_row", f, ta, karts, look(c, tgt, 26.0 - 2.0 * push), preset=sun_rel(heading_at(ROW_S), 40, 15), objects={"neon": O.neon_under(k)}, beam_light=O.neon_light(k), helmet_yaw=helm)


def launch_plan():
    """Seen from behind and above: three fire away in the order of their points, one coughs and stays."""
    f, ta, u = shot_frames("r_launch"); ul = au("r_launch", "launch"); tau = after(u, ul); karts = {}; go = {EX: 0.0, BOSS: 3.6, BESTIE: 6.4, MINE: 11.5}
    for pid, lat in ROW:
        r = _parked(u, ta, pid, lat); s = go[pid] * tau ** 1.45
        if pid == EX:
            s = 0.45 * ease(np.clip(tau / 0.22, 0, 1)); q = drive(u, pid, ROW_S + s, np.full(len(u), lat), pitch=-0.07 * hump((tau - 0.18) / 0.35))
        else:
            q = drive(u, pid, ROW_S + s, np.full(len(u), lat) * (1 - 0.25 * ease(np.clip(tau / 1.8, 0, 1))), pitch=0.09 * np.exp(-tau / 0.3) * (tau > 0), spin=0.05 * go[pid] / 6 * np.sin(11 * tau) * np.exp(-tau / 0.5))
        q[:, 4] += r[:, 4] * (tau <= 0); karts[pid] = q
    fwd = 1.6 * ease(np.clip(tau / 1.6, 0, 1)); c = tp_arr(ROW_S - 7.8 + fwd, -0.35 - 0.2 * u, 2.7 - 0.3 * ease(np.clip(tau, 0, 1))); tgt = tp_arr(ROW_S + 3.0 + 2.5 * fwd, 0 * u, 0.5)
    k = karts[MINE]; return make("r_launch", f, ta, karts, look(c, tgt, 23.0), [(ul, 0.022, 0.12)], preset=sun_rel(heading_at(ROW_S), 24, 14), objects={"neon": O.neon_under(k)}, beam_light=O.neon_light(k),
                                helmet_yaw={EX: 0.9 * hump((tau - 0.6) / 1.2)})


PLANS = {"r_hook": hook_plan, "o_open": O.open_plan, "r_row": row_plan, "r_launch": launch_plan, "o_code": O.code_plan, "o_final": O.final_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


# ======================================================================================== particles
def _exhaust(p, pid, rng, rate, t0, t1, big=1.0):
    return _trail(p, pid, (0.28, -0.88, 0.36), rng, rate, "exhaust", t0, t1, tuple(big * x for x in (0.04, 0.07, 0.16, 0.30)), (0.4, 1.0), back=0.6, up=0.3, spread=0.03, vs=(0.2, 0.2, 0.15), drag=1.2, grav=-0.2, alpha=0.7)


def particles(p, ev=None):
    if p.name not in ("r_hook", "r_row", "r_launch"):
        return O.particles(p, ev)
    rng = np.random.default_rng(sum(map(ord, p.name))); out = []; t0, end = p.t[0], p.t[-1]; A = lambda k: float(act(EV[k]))            # noqa: E731
    if p.name == "r_hook":
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0 - 0.4, end, 95 if pid == MINE else 14)
        out += _nitro(p, MINE, rng, A("here") - 0.10, end, 1.4)
    elif p.name == "r_row":
        for pid, _ in ROW:
            if SHAKE[pid]:
                out.append(_exhaust(p, pid, rng, 5 + 6 * SHAKE[pid], t0 - 0.8, end))
        out += _smoke(p, MINE, rng, A("count3") - 1.0, end, 40)
    else:
        b = A("launch")
        for pid, _ in ROW:
            if pid == EX:
                out += [_exhaust(p, pid, rng, 60, b + 0.10, b + 0.40, 2.2), _exhaust(p, pid, rng, 50, b + 0.75, b + 0.95, 2.0)]
            else:
                out += [_exhaust(p, pid, rng, 8 * SHAKE[pid], t0 - 0.6, b)] + _smoke(p, pid, rng, b, b + 0.7, 60) + _nitro(p, pid, rng, b, end, {BOSS: 0.35, BESTIE: 0.7, MINE: 1.5}[pid])
    return fx.Particles.concat(out)
