"""Plans of the reel "Race 3, part 1" (config/race3_part1.yaml): 59 karts, 34 out, because other games break into the race.

A bowling ball, a mouse cursor with a trash can, a snake of cubes, falling blocks, a lost connection; then we see who is
playing: a cat as big as a house, which goes on with its paws. Who is safe comes from the lap times and the friend codes.
Clock and helpers as in race2_part1.
"""
from __future__ import annotations
import json
import math
import os

import numpy as np

from pkc_anim import fx
from pkc_anim.formation import COM, _at, _burst, _trail, drive, everywhere, heading_at, hump, look, obj, rows_at, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion, splice, tumbling, xyz
from pkc_anim.race1_part2 import _confetti, _yaml, path
from pkc_anim.race2_part1 import Frame, aim, euler, on_track, rot
from pkc_anim.race2_part2 import _joint
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame
from pkc_anim.story import tp, u_of
from pkc_look import garage

N = 59


# ------------------------------------------------------------------------------------------- config
def laps(drivers, times):
    """Kart -> its best lap, ms."""
    ms = {t["name"].lower(): t["ms"] for t in times}
    return {k: ms[n.lower()] for k, (n, _) in drivers.items() if n.lower() in ms}


def points(drivers, times, boosts):
    """Kart -> points. No lap 0, the slowest lap 1, the next 2 ... the fastest most; every friend who comments the code 2 more."""
    lap = laps(drivers, times); order = sorted(set(lap.values()), reverse=True)
    return {k: (order.index(lap[k]) + 1 if k in lap else 0) + 2 * len(boosts.get(k, ())) for k in drivers}


def load_cfg():
    cfg = _yaml("config/race3_part1.yaml", {}); gp = os.path.join(ROOT, cfg["grid"]); G = cfg["groups"]
    if os.path.exists(gp):
        cfg["drivers"] = garage.use(cfg["grid"])
        with open(os.path.join(ROOT, cfg["times"])) as f:
            times = json.load(f)["times"]
    else:                                                 # a fresh clone, tests: example names, plain karts, made-up laps
        cols = ("red", "blue", "yellow", "green", "orange", "purple", "cyan", "pink"); out = {k for g in G.values() for k in g}
        cfg["drivers"] = garage.use({"drivers": [dict(kart=i, name=f"example-{i}", color=cols[i % 8]) for i in range(1, N + 1)]}); times = [dict(name=f"example-{k}", ms=80000 + k) for k in range(1, N + 1) if k not in out]
    cfg["friends"] = _yaml(cfg["boosts"], {cfg["hero"]: [f"friend-{i}" for i in range(1, 5)]}); cfg["points"] = points(cfg["drivers"], times, cfg["friends"])
    cfg["laps"] = laps(cfg["drivers"], times); nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, N + 1)}; names["hero"] = names[f"n{cfg['hero']}"]
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
        ln["path"] = os.path.join(d, ln.get("piece", ln["id"]) + ".wav")
    ev = cfg["events"]; out = {k: ev["hit"] for k in G["bowl"]}
    for g, e, lag in (("trash", ev["drop"], .10), ("snake", ev["eat"], 0), ("blocks", [ev["gone"]] * 8, 0), ("lag", [ev["dis"]], 0), ("swat", ev["swat"], 0), ("push", [ev["crash"]], 0)):
        out |= {k: t + lag for k, t in zip(G[g], e)}
    cfg["out_at"] = out; cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
    return cfg


CFG = load_cfg()
EV, OUT_AT, DRIVERS, POINTS, G = CFG["events"], CFG["out_at"], CFG["drivers"], CFG["points"], CFG["groups"]
HERO, RIVALS, LAPS = CFG["hero"], CFG["rivals"], CFG["laps"]
LEFT = sorted((k for k in DRIVERS if k not in OUT_AT), key=lambda k: (-POINTS[k], k))          # the classification: the points are the advantage
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = sorted(tuple(EV[k]) for k, c in CFG["cards"].items() if not c.get("live"))
CLOCK = [(a, b, 0.0) for a, b in FREEZES] + [tuple(x) for x in CFG["slow"]]
LOOKS = {p: garage.ENTRIES[DRIVERS[p][1]] for p in DRIVERS}
BASE = 5                                                 # cubes of the snake before it eats
SNAKE = [f"snake{i}" for i in range(BASE + len(G["snake"]))]
BALL_R = 1.7
C = 1.80                                                 # m, a cell of the falling blocks (pkc_render.game_props.CELL)
WALL = {"w0": ("piece", "o", "#FFD93B"), "w1": ("piece", "l", "#FF8A1F"), "w2": ("piece", "s", "#2FCB5A"), "w3": ("piece", "i", "#2FE0F0"), "w4": ("piece", "t", "#8B3CFF"), "w5": ("piece", "o", "#E8333A")}
PROPS = {"ball": ("bowling_ball", BALL_R), "bin": ("bin_body",), "lid": ("bin_lid",), "s_head": ("snake_head",), "s_jaw": ("snake_jaw",),
         **{n: ("snake_block", "#2FCB5A" if i % 2 else "#1FA84A") if i < BASE else ("snake_block", LOOKS[G["snake"][i - BASE]]["hex"], (LOOKS[G["snake"][i - BASE]]["extra"] or [None])[0]) for i, n in enumerate(SNAKE)}, **WALL,
         "cat_body": ("cat_body",), "cat_head": ("cat_head",), "cat_pu_l": ("cat_pupil",), "cat_pu_r": ("cat_pupil",), "cat_lids": ("cat_lids",), **{f"cat_{p}_{s}": ("cat_arm", p) for p in ("upper", "fore") for s in "lr"},
         **{f"cat_tail{k}": ("cat_tail", k) for k in range(6)}, "pad": ("gamepad",),
         "ring_in": ("portal", "#23B8FF"), "ring_out": ("portal", "#FF8A1F"), "rocket_l": ("rocket",), "rocket_r": ("rocket",)}


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t.copy()
    for a, b, v in CLOCK:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"]); keep = np.ones(len(f), bool)
    for a, b in FREEZES:
        keep &= ~((f > int(math.ceil(a * FPS - 1e-6))) & (t < b))
    if name == "h_end":
        keep &= t < EV["standing"] + .10                                                   # the standings cover the rest
    f, t = f[keep], t[keep]; ta = act(t); new = np.concatenate([[True], np.diff(ta) > 1e-6]); f, ta = f[new], ta[new]
    return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


def tp_arr(s, lat, up):
    """Points of the track; any of the three may vary along the shot."""
    s, lat, up = np.broadcast_arrays(np.atleast_1d(np.asarray(s, float)), lat, up)
    return track_frame(s, lat, up)[0]


def sunset(s, side=150, el=16.0, strength=7.0, sky=.34):
    return sun_rel(heading_at(s), side, el, strength, sky)


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, **props):
    r = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name)))
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, r, preset=preset, props=props)


def after(u, x):
    return np.clip(u - x, 0, None)


def kick(u, t, T=.16):
    return np.exp(-after(u, t) / T) * (u >= t)


def pack(u, run, who, v=.22, hz=.6):
    """who: (kart, metres behind, lat)."""
    return {pid: drive(u, pid, run - gap + .5 * np.sin(1.3 * u + pid), lat + weave(u, pid, v, hz)) for pid, gap, lat in who}


def alive(t):
    return [k for k in DRIVERS if OUT_AT.get(k, 1e9) > t]


# ============================================================================================ bowling
def roll_plan():
    """From in front of ten karts that keep a perfect triangle. What comes behind them is taller than all of them."""
    f, ta, u = shot_frames("b_roll"); m = len(u); s0, v = 4190.0, 13.0; run = s0 + v * u; uh = au("b_roll", "hit"); who = G["bowl"]; karts, helm = {}, {}; k = 0
    for i in range(4):
        for j in range(i + 1):
            pid = who[k]; k += 1; lat = (j - i / 2) * 1.85; ds = 1.95 * i; th = uh + .045 * i; road = drive(u, pid, run + ds, lat + weave(u, pid, .05, .9)); n = int(np.argmin(np.abs(u - th))); rng = np.random.default_rng(pid)
            vel = heading_at(s0) * (v + rng.uniform(3.0, 7.0)) - track_frame(s0)[2][0] * (lat * 2.6 + rng.uniform(-1.5, 1.5)) + [0, 0, rng.uniform(6.5, 11.0)]
            karts[pid] = splice(road, tumbling(u, pid, after(u, th), road[n, :3], road[n, 3], vel, (rng.uniform(-9, 9), rng.choice([7.0, 13.0, -7.0, -13.0]), rng.uniform(-4, 4)), road[n, 2], np.pi), u > th)
            helm[pid] = 2.7 * ease(u_of(u, .15 + .05 * k, .45 + .05 * k)) * (1 if j % 2 else -1) + .25 * np.sin(14 * u + pid)
    x = -.95 - BALL_R - 11.0 * np.clip(uh - u, 0, None) / uh * (1 + .15 * np.clip(uh - u, 0, None)) + 8.0 * after(u, uh); P = tp_arr(run + x, .12 * np.sin(2.2 * u), 0.0); hop = .10 * np.abs(np.sin(9 * u)) * (u < uh)
    P[:, 2] += BALL_R + hop; yaw = float(yaw_from_heading(*heading_at(s0)[:2])); O = {"ball": obj(m, P, (-(v * u + x) / BALL_R, 0, yaw), 1.0)}
    e = ease(u_of(u, 0, uh)); w = ease(np.clip(after(u, uh) / .5, 0, 1)); c = tp_arr(run + 16.0 - 1.6 * e + 1.8 * w, -1.3 + 1.0 * e, 1.05 + .45 * e); tgt = tp_arr(run + 1.0, 0.0, 1.55 + .75 * w)
    return make("b_roll", f, ta, karts, look(c, tgt, 26.0 + 2.0 * e), [(t, .010, .10) for t in np.arange(.15, uh, .35)] + [(uh, .06, .22)], preset=sunset(s0, 165, 13.0), objects=O, helmet_yaw=helm)


# ============================================================================================ the race
FIELD = [k for k in LEFT if k != HERO] + [HERO]                                         # by points; the hero is in the pack for now


def lead_plan():
    """The fastest lap of all: kart 50 comes past its brother as if it were parked, and is gone."""
    f, ta, u = shot_frames("p_lead"); s0, v = 4100.0, 19.0; run = s0 + v * u; rel = path(u, [0, .55, 1.5, 2.6, u[-1]], [-9.0, -4.0, 1.6, 4.6, 6.4]); lat = path(u, [0, .5, 1.3, u[-1]], [.5, -1.15, -1.05, -.25])
    karts = {50: drive(u, 50, run + rel, lat, roll=-.05 * np.gradient(lat, u) / 3), 48: drive(u, 48, run - .3, .95 + .10 * np.sin(4 * u))}
    rest = [k for k in alive(5.0) if k not in karts]; karts.update(pack(u, run, [(k, 9.5 + 2.1 * i, (1.9, -.3, 1.0)[i % 3] + 1.2) for i, k in enumerate([51, 23, 26, 59, 49, 40, 12, 35, 44, 42, 54, *[q for q in rest if q in G["snake"]]])], .3, .7))
    e = ease(u_of(u, .2, u[-1] - .6)); c = tp_arr(run + 5.2 + 6.0 * e, -2.1 + 1.9 * e, .50 + .55 * e); tgt = tp_arr(run + .2 + .72 * (rel - .2) * e, .1 + .45 * lat * e, .66)
    p = make("p_lead", f, ta, karts, look(c, tgt, 30.0), [(k / 3.0, .007, .06) for k in range(8)] + [(1.05, .02, .15)], preset=sunset(s0, 150), beam_light=np.column_stack([tp_arr(run + rel - 1.0, lat, .8), 120.0 + 0 * u]), helmet_yaw={48: 1.2 * hump((u - .75) / 1.0), 50: .7 * hump((u - 2.7) / .9)})
    p.cam_rot[:, 2] += .05 * np.cos(1.8 * u)
    return p


BEHIND = ((23, 5.0, -1.05), (26, 11.2, 1.10), (59, 16.8, -1.10), (HERO, 76.0, .2))


def pack_plan():
    """The camera lets them all come past: three names, everybody else, and after a gap the hero, last."""
    f, ta, u = shot_frames("p_pack"); s0, v = 4150.0, 17.0; run = s0 + v * u; rest = [k for k in alive(9.0) if k not in {b[0] for b in BEHIND} | {48, 50}]
    who = list(BEHIND) + [(k, 21.0 + .98 * i, (-2.6, .3, 2.7, -1.2, 1.6)[i % 5]) for i, k in enumerate(rest)]; karts = pack(u, run, who, .18, .6)
    back = path(u, [0, .9, 1.9, 2.95, u[-1]], [2.0, -8.0, -20.0, -66.0, -71.5]); c = tp_arr(run + back, .9 * np.sin(2.0 * u + .4), 1.05 + .9 * ease(u_of(u, 2.2, u[-1]))); tgt = tp_arr(run + back - 6.0, .2 * np.sin(2.0 * u), .80)
    p = make("p_pack", f, ta, karts, look(c, tgt, 23.0), preset=sunset(s0, 160), helmet_yaw={k: .5 * np.sin(1.5 * u + k) for k in karts})
    p.cam_rot[:, 2] += .10 * np.sin(2.0 * u)
    return p


# ============================================================================================ the mouse
def see_plan():
    """Kart 32 in the middle of the picture, and over it something that does not belong here (drawn by the compositor at the point `cursor`)."""
    f, ta, u = shot_frames("m_see"); s0, v = 4095.0, 16.0; run = s0 + v * u; k = G["trash"][0]; uc = au("m_see", "cursor"); lat = .25 * np.sin(2 * u)
    karts = {k: drive(u, k, run, lat), **pack(u, run, [(G["trash"][1], 4.2, 1.6), (G["trash"][2], 5.2, -1.7), (45, 9.0, .3), (54, 12.0, -1.9), (9, 13.5, 1.9), (55, 17.0, 0.2), (25, 20.0, -1.6), (34, 22.0, 1.7), (46, 26.0, 0.0)])}
    w = ease(u_of(u, uc, uc + 1.0)); a = 2 * np.pi * .8 * after(u, uc + .7); z = ease(u_of(u, uc + 1.1, u[-1])); r = .75 * (1 - z)
    P = blend(tp_arr(run - 1.0, 4.4, 5.8), tp_arr(run + r * np.cos(a), lat + r * np.sin(a), 1.75 - .75 * z), w); e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 5.6 - .9 * e, -1.0 + .8 * e, .85 + .55 * e); tgt = tp_arr(run - .4, .1, 1.35 - .35 * e)
    return make("m_see", f, ta, karts, look(c, tgt, 31.0), preset=sunset(s0, 160), points={"cursor": P}, helmet_yaw={k: .9 * np.sin(3.2 * after(u, uc + .4)) * u_of(u, uc + .4, uc + .7), G["trash"][1]: .7 * np.sin(2.6 * u), G["trash"][2]: -.7 * np.sin(2.2 * u)})


BIN = (3.2, 2.75)                                        # where the can floats: metres ahead, lat


def bin_plan():
    """Drag, drop. The can floats beside the race like an icon."""
    f, ta, u = shot_frames("m_bin"); m = len(u); s0, v = 4130.0, 14.0; run = s0 + v * u; T = [au("m_bin", "click", i) for i in range(3)]; T[0] = max(T[0], .06); T[2] = au("m_bin", "confirm") + .04; D = [au("m_bin", "drop", i) for i in range(3)]; karts, helm, vis, scale = {}, {}, {}, {}
    bob = .45 + .10 * np.sin(2.4 * u); sq = sum(kick(u, d + .10, .12) * np.cos(22 * after(u, d + .10)) for d in D); F = Frame(tp_arr(run + BIN[0], BIN[1], bob), on_track(run, BIN[1], 0.0).R @ rot(0 * u, 0 * u, np.full(m, .35)))
    mouth = F.at((0, 0, 3.3)); inside = F.at((0, 0, 1.3)); cur = tp_arr(run + 1.0, -1.2, 1.2); op = 0 * u; ends = [T[0], T[1], au("m_bin", "click", 2)]
    for i, pid in enumerate(G["trash"]):
        t, d = T[i], D[i]; ds, lat = (2.1, 1.5, 1.9)[i], (-1.35, -1.55, -1.25)[i]; come = -9.0 * (1 - ease(u_of(u, ends[i] - 1.4, ends[i] - .1))) if i else 0 * u; road = drive(u, pid, run + ds + come, lat + weave(u, pid, .10, .8)); g = track_frame(run + ds, lat)[0]
        x = u_of(u, t, d - .16); fall = u_of(u, d - .16, d + .10); a = road[:, :3]; b = mouth; h = a * (1 - ease(x))[:, None] + b * ease(x)[:, None]; h[:, 2] += 1.5 * hump(x) + .25 * u_of(u, t, t + .1) * (1 - x); q = h * (1 - fall ** 2)[:, None] + inside * (fall ** 2)[:, None]; hang = u_of(u, t, t + .08)
        air = rows_at(u, pid, np.column_stack([q[:, :2], g[:, 2]]), road[:, 3], run, air=q[:, 2] - g[:, 2], pitch=-1.25 * ease(fall) + .35 * hang * (1 - fall), roll=.28 * np.sin(17 * u) * hang * (1 - fall), spin=.35 * np.sin(6 * u) * hang, buzz=False)
        karts[pid] = splice(road, air, u > t); vis[pid] = u < d + .10; s_ = 1 - .30 * ease(x); scale[pid] = np.stack([s_] * 3, 1); helm[pid] = 1.1 * np.sin(19 * u) * (u > t) + .6 * np.sin(5 * u) * (u <= t); op = np.maximum(op, ease(u_of(u, t - .05, t + .25)) * (1 - ease(u_of(u, d + .12, d + .26), "in")))
        reach = ease(u_of(u, (ends[i - 1] + .9) if i else -1, ends[i] - .05)); hold = (u < d - .10); grab = q + [0, 0, .55]; cur = np.where((u > ((D[i - 1] - .10) if i else -1))[:, None], cur * (1 - reach)[:, None] + grab * reach[:, None], cur); cur = np.where((hold | (reach < 1))[:, None], cur, mouth + [0, 0, .9])
    O = {"bin": F.put(), "lid": F.put((0, 1.15, 2.72), (-1.75 * op, 0, 0))}; sc = {"bin": np.stack([1 + .16 * sq, 1 + .16 * sq, 1 - .16 * sq], 1)}
    for pid, gap, lat in ((45, -13.0, -.6), (54, -17.0, 1.2), (41, -20.0, -1.9), (38, -24.0, .2), (44, -10.0, -2.9)):
        karts[pid] = drive(u, pid, run - gap, lat + weave(u, pid, .3, .6)); helm[pid] = 0 * u
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run - 6.6 + .6 * e, .1 - .5 * np.sin(.5 * u), 2.15 + .25 * np.sin(.8 * u)); tgt = tp_arr(run + 3.0, .75, 1.75)
    return make("m_bin", f, ta, karts, look(c, tgt, 24.0), [(d + .10, .018, .12) for d in D], vis=vis, preset=sunset(s0, 170, 15.0), objects=O, object_scale=sc, kart_scale=scale, points={"cursor": cur, "bin": F.at((0, 0, 3.6)), **{f"k{i}": karts[p][:, :3] + np.stack([0 * u, 0 * u, karts[p][:, 4] + .5], 1) for i, p in enumerate(G["trash"])}}, helmet_yaw=helm)


# ============================================================================================ the snake
STEP = 1.76                                              # m from one cube to the next


class Track2D:
    """A path of right angles in (metres ahead, lat), walked by arc length."""

    def __init__(self, pts):
        self.p = np.array(pts, float); d = np.linalg.norm(np.diff(self.p, axis=0), axis=1); self.s = np.r_[0, np.cumsum(d)]; self.L = self.s[-1]

    def at(self, w):
        w = np.asarray(w, float); return np.stack([np.interp(w, self.s, self.p[:, 0]), np.interp(w, self.s, self.p[:, 1])], -1)

    def dir(self, w):
        d = self.at(np.clip(w, .02, self.L) + .001) - self.at(np.clip(w, .02, self.L) - .02); return np.arctan2(-d[..., 1], d[..., 0])      # turn to the left of the road


def snake(u, run, way, w, n0, eats=(), jaw=0.0, cube=.86):
    """Objects of the snake: head at arc length w (m,) of `way`, laid on the road at the moving station `run`. n0 cubes, one more
    after each of the times in `eats`; every bite travels down the body as a bulge."""
    m = len(u); O, S = {}, {}; full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy()                      # noqa: E731
    q = way.at(w); turn = np.unwrap(way.dir(w)); k = np.exp(-np.arange(9) / 2.5); k /= k.sum(); turn = np.convolve(np.r_[np.full(8, turn[0]), turn], k, "valid")[:m]; wag = .10 * np.sin(11 * u)
    F = on_track(full(run) + q[:, 0], q[:, 1], cube + .12, turn=turn + wag); j = full(jaw); O["s_head"] = F.put((0, 0, 0), (.42 * j, 0, 0)); O["s_jaw"] = F.put((0, -1.05, .02), (-.62 * j, 0, 0))
    for i, n in enumerate(SNAKE):
        x = way.at(w - STEP * (i + 1) - .25); on = np.ones(m, bool) if i < n0 else np.zeros(m, bool); g = np.ones(m)
        if i >= n0 and i - n0 < len(eats):
            t = eats[i - n0] + .22; on = u >= t; g = np.clip(1 + 1.9 * (u_of(u, t, t + .3) - 1) ** 3 + .9 * (u_of(u, t, t + .3) - 1) ** 2, .05, None)
        for t in eats:
            g = g + .34 * hump((u - t - .055 * i) / .26)
        B = on_track(full(run) + x[:, 0], x[:, 1], cube + .05 * np.abs(np.sin(8 * u - .7 * i))); O[n] = B.put(vis=on); S[n] = np.stack([g, g, 1 + (g - 1) * .7], 1)
    return O, S, F


def enter_plan():
    """Out of the trees on the right, across the road, and round towards us."""
    f, ta, u = shot_frames("s_enter"); s0, v = 4240.0, 9.0; run = s0 + v * u; us = au("s_enter", "snake"); way = Track2D([(-4.0, 34.0), (-4.0, -2.2), (3.4, -2.2), (3.4, .6), (30, .6)]); w = path(u, [0, us, u[-1]], [11.5, 38.4, 45.6])
    O, S, F = snake(u, run, way, w, BASE, jaw=.35 + .30 * np.sin(6 * u) ** 2 + .75 * ease(u_of(u, us - .15, us + .08))); karts = {}
    for pid, ds, lat in ((21, 5.5, 2.6), (30, 1.5, 3.4), (15, 10.0, -2.9), (G["snake"][0], -9.0, .8), (G["snake"][1], -11.5, -1.6), (G["snake"][2], -14.0, 1.9), (46, -17.0, -.2)):
        karts[pid] = drive(u, pid, run + ds + (4.0 * u if ds > 0 else -.4 * u), lat + weave(u, pid, .2, .9), spin=.20 * np.sin(9 * u + pid) * (ds < 0) * u_of(u, .7, 1.1))
    e = ease(u_of(u, 0, us)); c = tp_arr(run + 12.4 - 1.5 * e, -.8 + 1.2 * e, 1.0 + .3 * e); tgt = blend(tp_arr(run - 2.0, 1.6, 1.5), F.P + [0, 0, .35], .75 * e)
    return make("s_enter", f, ta, karts, look(c, tgt, 24.0), [(us, .03, .3)], preset=sunset(s0, 165), objects=O, object_scale=S, points={"head": F.P}, helmet_yaw={p: 1.6 * ease(u_of(u, .3, .7)) * (1 if p % 2 else -1) for p in karts if p in (21, 30, 15)})


def eat_plan():
    """The old game, from above: rows across the road, a kart in each, and every kart becomes a cube of it."""
    f, ta, u = shot_frames("s_eat"); s0, v = 4170.0, 13.0; run = s0 + v * u; E = [au("s_eat", "eat", i) for i in range(7)]; W, row = 3.55, 3.55; pts = [(-9.0, -W - 9), (-9.0, W)]; x = -9.0
    for i in range(5):
        x += row; side = W if i % 2 == 0 else -W; pts += [(x, side), (x, -side)]
    way = Track2D(pts); sp = 8.6; w0 = 10.6; w = w0 + sp * u; karts, vis, helm = {}, {}, {}; jaw = .30 + 0 * u
    for i, pid in enumerate(G["snake"]):
        q = way.at(w0 + sp * E[i] + 1.15); wob = .22 * np.sin(9 * u + pid) * (u < E[i]); near = u_of(u, E[i] - .8, E[i] - .1); karts[pid] = drive(u, pid, run + q[0] + .25 * np.sin(4 * u + pid), q[1] + wob, spin=.35 * np.sin(12 * u + pid) * near); vis[pid] = u < E[i] + .03
        helm[pid] = 2.0 * near * np.sin(7 * u + pid); jaw = np.maximum(jaw, 1.15 * ease(u_of(u, E[i] - .24, E[i] - .06)) * (1 - ease(u_of(u, E[i] + .02, E[i] + .12))))
    O, S, F = snake(u, run, way, w, BASE, E, jaw)
    for pid, ds, lat in ((17, 14.0, 1.0), (21, 16.5, -2.2), (15, 19.0, 2.4), (30, 21.0, -.4)):
        karts[pid] = drive(u, pid, run + ds + .9 * u, lat + weave(u, pid, .4, .7)); vis[pid] = np.ones(len(u), bool); helm[pid] = 0 * u
    e = ease(u_of(u, 0, u[-1])); mid = path(u, [0, u[-1] * .5, u[-1]], [-6.4, -1.2, 3.8]); c = tp_arr(run + mid - 7.6, .9 * np.sin(.7 * u), 11.2 - .8 * e); tgt = tp_arr(run + mid + .2, 0.0, 0.3)
    return make("s_eat", f, ta, karts, look(c, tgt, 23.5), [(t, .012, .1) for t in E], vis=vis, preset=sunset(s0, 120, 30.0, 6.0, .42), objects=O, object_scale=S, points={"head": F.P + [0, 0, 1.6]}, helmet_yaw=helm)


def over_back_plan():
    """The body lies across the whole road. Kart 17 has points to spend."""
    f, ta, u = shot_frames("s_jump"); m = len(u); s0 = 4260.0; uj = au("s_jump", "jump"); v = 16.0; way = Track2D([(0, -40.0), (0, 40.0)]); O, S, F = snake(u, np.full(m, s0), way, 47.5 + 5.0 * u, BASE + 7, jaw=.5 + .3 * np.sin(8 * u))
    for i in range(BASE + 7, len(SNAKE)):
        O.pop(SNAKE[i], None)
    s = s0 + v * (u - uj); T = 1.02; h = 3.15 * hump((u - uj + T / 2) / T); pit = .55 * np.cos(np.pi * np.clip((u - uj + T / 2) / T, 0, 1)) * (h > 0); land = after(u, uj + T / 2)
    karts = {17: drive(u, 17, s, .35, air=h + .10 * hump(land / .22), pitch=pit, roll=.22 * np.sin(3 * u) * (h > 0))}
    for pid, gap, lat in ((21, 17.0, -1.6), (30, 20.0, 1.6), (15, 24.0, -.2)):
        karts[pid] = drive(u, pid, s0 - gap + 6.0 * u, lat, spin=.35 * np.sin(8 * u + pid))
    e = ease(u_of(u, 0, uj)); w = ease(u_of(u, uj, u[-1])); c = tp_arr(s0 + 7.2 + .6 * e + 3.6 * w, -2.6 + .7 * e, .75 + .15 * e); tgt = tp_arr(s0 - 1.5 + .55 * np.clip(s - s0 + 1.5, 0, None), .15, 1.55 + .75 * e - 1.3 * w)
    return make("s_jump", f, ta, karts, look(c, tgt, 29.0 - 3.0 * e), [(uj + T / 2, .035, .16)], preset=sunset(s0, 170, 14.0), objects=O, object_scale=S, beam_light=np.column_stack([tp_arr(s - 1.0, .35, h + .8), 160.0 + 0 * u]), helmet_yaw={17: .7 * hump((u - uj + .4) / .8)})


def tail_plan():
    """Round in a square, too long by one cube. It bites itself; then it is only cubes."""
    f, ta, u = shot_frames("s_over"); m = len(u); s0, v = 4200.0, 12.0; run = s0 + v * u; ub, ug = au("s_over", "bite"), au("s_over", "game_over"); n = BASE + 7; a = STEP * 1.5 + .28; loop = [(a, -a), (a, a), (-a, a), (-a, -a)]
    way = Track2D([(-a - 30, -a)] + [(-a, -a)] + loop * 3); end = way.s[1] + 8 * a + 6.0; k = 7.6; w = end - k * np.clip(ub - u, 0, None); jaw = .35 + .9 * ease(u_of(u, ub - .35, ub - .05)) * (1 - ease(u_of(u, ub, ub + .08)))
    O, S, F = snake(u, run, way, w, n, jaw=jaw); dead = u > ug; bad = after(u, ub)
    for i, nm in enumerate(["s_head", "s_jaw", *SNAKE[:n]]):
        t = ug + .035 * max(i - 1, 0); O[nm][:, 7] = np.where(u < ug, (bad == 0) | (np.floor(bad / .06) % 2 == 0), u < t + .02)
    karts = {}
    for pid, ds, lat in ((21, 3.6, -4.1), (15, -.6, 4.25), (30, -4.4, -4.0), (17, 9.0, 1.0), (45, -8.0, 2.4), (54, -10.0, -1.4)):
        karts[pid] = drive(u, pid, run + ds + (1.6 * u if abs(lat) > 4 else 0), lat + weave(u, pid, .1, .8))
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run - 8.8 + .8 * e, .4 * np.sin(u), 9.4 - .6 * e); tgt = tp_arr(run + .4, 0.0, .5)
    return make("s_over", f, ta, karts, look(c, tgt, 22.0), [(ub, .035, .2)], preset=sunset(s0, 120, 30.0, 6.0, .42), objects=O, object_scale=S, points={"head": F.P + [0, 0, 1.2]}, helmet_yaw={p: 1.2 * np.sign(q) * u_of(u, .1, .4) for p, q in ((21, -1), (15, 1), (30, -1))})


# ============================================================================================ the blocks
def drop(u, t, top=5, every=.115, lead=0.0):
    """Height of the foot of a piece that comes down a cell at a time and lands at t."""
    k = np.ceil(np.clip(t - u, 0, None) / every - 1e-6); return C * np.minimum(k, 14) * (1 if top else 1) + lead


def block(u, s, x, z, turn=0.0):
    """x: lat of the centre of cell (0, 0); it lies across the road (its +X is the right of the road)."""
    m = len(u); return on_track(np.full(m, float(s)), x, z, turn=turn).put()


def rain_plan():
    """The road from behind the pack; what falls does not fall like things do."""
    f, ta, u = shot_frames("k_rain"); m = len(u); s0, v = 4290.0, 15.0; run = s0 + v * u; T = [au("k_rain", "slam", i) for i in range(3)]; O = {}
    for n, t, ds, x in (("w1", T[0], 17.0, -3.0), ("w4", T[1], 27.5, .4), ("w0", T[2], 37.0, -2.6), ("w3", T[2] + .55, 45.0, 2.4)):
        O[n] = block(u, s0 + ds, x, drop(u, t)); O[n][:, 7] = u > t - 1.0
    karts = {35: drive(u, 35, run + 1.0, 1.0 + .9 * ease(u_of(u, .3, .8)) - 2.6 * ease(u_of(u, 1.0, 1.6))), 38: drive(u, 38, run - .8, -.9 + 2.2 * ease(u_of(u, .1, .65)) - 1.4 * ease(u_of(u, 1.15, 1.7)))}
    karts.update({p: drive(u, p, run + d, l_ + weave(u, p, .2)) for p, d, l_ in ((49, 9.0, 2.7), (40, 12.0, 1.2), (12, 7.0, 3.2))}); e = ease(u_of(u, 0, u[-1])); c = tp_arr(run - 5.8, .5 - .3 * e, 1.75); tgt = tp_arr(run + 8.0, .1, 2.9 - .7 * e)
    return make("k_rain", f, ta, karts, look(c, tgt, 21.0), [(t, .04, .15) for t in T], preset=sunset(s0, 30, 15.0), objects=O, helmet_yaw={35: .5 * np.sin(6 * u), 38: -.5 * np.sin(6 * u)})


GATE = 4340.0                                            # where the wall stands
GAP = -.90                                               # lat of the open cell
LAID = (("w0", -4.50, 0), ("w5", .90, 0), ("w1", 4.50, 0))      # left: two cells; right: two cells; the last one stands on the kerb


def wall(u):
    O = {n: block(u, GATE, x, 0 * u) for n, x, _ in LAID}; O["w4"] = block(u, GATE, .90, 2 * C + 0 * u); O["w2"] = block(u, GATE, -6.30, 2 * C + 0 * u)
    return O


def gate_plan():
    """From the far side: one cell is still open, and something long is coming down over it."""
    f, ta, u = shot_frames("k_gate"); m = len(u); T = [au("k_gate", "through", i) for i in range(3)]; uc = au("k_gate", "close"); v = 15.0; O = wall(u); z = path(u, [0, T[0], T[1], T[2], uc], [5.2 * C, 3.6 * C, 2.1 * C, 1.05 * C, 0]); z = np.ceil(z / (C / 2) - 1e-6) * C / 2; z = np.where(u > uc, 0, z); O["w3"] = block(u, GATE, GAP, z); karts = {}
    for pid, t, l_ in zip((49, 40, 12), T, (1.6, -1.9, .9)):
        x = v * (u - t); karts[pid] = drive(u, pid, GATE + x, GAP + (l_ - GAP) * ease(u_of(x, 2.0, 11.0)) + .9 * np.sign(l_) * (1 - ease(u_of(x, -14, -3))), roll=.10 * np.sin(8 * u), air=.16 * hump(u_of(x, 1.2, 4.2)))
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(GATE + 10.6 - 1.4 * e, .5 - .8 * e, .85); tgt = tp_arr(GATE + .5, GAP * .6, 1.90 - .35 * e)
    return make("k_gate", f, ta, karts, look(c, tgt, 31.0), [(uc, .05, .2)] + [(t, .010, .1) for t in T], preset=sunset(GATE, 165, 14.0), objects=O, helmet_yaw={p: 2.2 * hump((u - t - .1) / .6) for p, t in zip((49, 40, 12), T)})


SLOTS = [-4.62 + 1.32 * i for i in range(8)]
ORDER8 = (0, 7, 2, 4, 6, 1, 5, 3)                        # the slot of each of the eight; the last one takes the hole in the middle


def row_plan():
    """Seven karts nose to the wall, one place left, and here comes the eighth."""
    f, ta, u = shot_frames("k_row"); m = len(u); u8, ul, ug = au("k_row", "eighth"), au("k_row", "line"), au("k_row", "gone"); O = wall(u); O["w3"] = block(u, GATE, GAP, 0 * u); karts, vis, helm = {}, {}, {}
    for i, pid in enumerate(G["blocks"]):
        lat = SLOTS[ORDER8[i]]; stop = GATE - 2.15; t = u8 if i == 7 else -.6 + .28 * i; T = 1.15; x = np.clip((u - t + T) / T, 0, 1); s = stop - (7.5 * T) * (1 - x) ** 2 - np.clip(t - T - u, 0, None) * 15.0; tau = after(u, t)
        shake = .02 * np.sin(31 * u + pid) * (u > t); karts[pid] = drive(u, pid, s, lat + (0 if i < 7 else .8 * np.sin(5 * u) * (1 - x)), pitch=-.10 * np.sin(20 * tau) * np.exp(-tau / .14) * (tau > 0), air=.05 * hump(tau / .16)); karts[pid][:, 3] = karts[pid][-1, 3] + shake
        look_ = 1.5 * np.sin(2.1 * u + 1.7 * i) * u_of(u, .5, 1.0); see = ease(u_of(u, u8 - 1.2, u8 - .8)) * (1 - ease(u_of(u, u8 + .1, u8 + .4))); side = np.sign(lat - SLOTS[3]) * 2.0; helm[pid] = look_ * (1 - see) + (side if i < 7 else 0) * see
        gone = ug + .035 * abs(ORDER8[i] - 3.5); flash = (u > ul) & (np.floor(after(u, ul) / .075) % 2 == 0); vis[pid] = (u < gone) & ~(flash & (u > ul))
    for n in list(O):
        x0 = {"w0": -3.6, "w5": 1.8, "w1": 5.4, "w3": GAP, "w4": 2.7, "w2": -4.5}[n]; flash = (u > ul) & (np.floor(after(u, ul) / .075) % 2 == 0); O[n][:, 7] = (u < ug + .035 * abs(x0) / 1.32) & ~flash
    a = ease(u_of(u, .1, u8 - .9)); b = ease(u_of(u, u8 - 1.1, u8 - .1)); c = blend(tp_arr(GATE - 4.6 + 0 * u, -4.2 + 6.4 * a, 1.55 + .25 * a), tp_arr(GATE - 11.4 + 0 * u, .3 + 0 * u, 6.2 + 0 * u), b); tgt = blend(tp_arr(GATE - 1.6 + 0 * u, -3.4 + 5.6 * a, .85 + 0 * u), tp_arr(GATE - .5 + 0 * u, 0 * u, .9 + 0 * u), b)
    e = ease(u_of(u, ug, u[-1])); c = c + (tp(GATE, 0) - tp(GATE - 1, 0)) * (2.5 * e)[:, None]; run = GATE + 3.0 + 13.0 * after(u, ug - .3)
    for pid, d, l_ in ((44, 6.0, -1.4), (42, 9.0, 1.3), (29, 13.0, 0.0)):
        karts[pid] = drive(u, pid, run + d, l_); helm[pid] = 0 * u; vis[pid] = np.ones(m, bool)
    return make("k_row", f, ta, karts, look(c, tgt, 24.0 - 5.0 * b), [(u8, .02, .12), (ul, .03, .25), (ug, .05, .22)], vis=vis, preset=sunset(GATE, 150, 18.0), objects=O, helmet_yaw=helm, points={"row": tp_arr(np.full(m, GATE - 2.1), 0, .6)})


# ============================================================================================ the connection
def lag_plan():
    """In front of everybody. Then its world stops, and ours does not."""
    f, ta, u = shot_frames("l_lag"); m = len(u); s0, v = 4090.0, 15.0; run = s0 + v * u; ul, ud = au("l_lag", "lag"), au("l_lag", "dis"); k = G["lag"][0]; ahead = 1.2 + 2.0 * ease(u_of(u, 0, .8)); q = ul + .34 * np.floor(after(u, ul) / .34); rng = np.random.default_rng(3); jit = rng.uniform(-1, 1, (40, 3))
    i = np.clip(np.floor(after(u, ul) / .34).astype(int), 0, 39); st = u > ul; rel = np.where(st, 3.2 - v * .42 * (u - q) * 1.0 + .75 * jit[i, 0], ahead); lat = np.where(st, .1 + .75 * jit[i, 1], .1 + .15 * np.sin(3 * u)); r = drive(u, k, run + ahead, .1 + 0 * u); P, H, _ = track_frame(run + rel, lat)
    r2 = rows_at(u, k, P, yaw_from_heading(H[:, 0], H[:, 1]), run * 0 + s0 + v * q, spin=.45 * jit[i, 2] * st, buzz=False); karts = {k: splice(r, r2, st)}; others = ((44, 1.6, -1.75), (42, 2.6, 1.85), (54, 6.0, -.6), (45, 8.5, 1.0), (9, 11.5, -1.5), (25, 13.0, 1.9), (41, 16.0, .2), (46, 19.0, -1.8), (29, 21.0, 1.2), (30, 24.0, -.3))
    for pid, gap, l_ in others:
        go = 1.25 * np.clip(u - ul - .5 - .10 * gap / 3, 0, None) ** 1.25; karts[pid] = drive(u, pid, run - gap + go * 1.25, l_ + np.sign(l_) * .25 * u_of(u, ul, ul + .6) + weave(u, pid, .12, .7))
    e = ease(u_of(u, 0, ul)); c = tp_arr(run + 7.6 - .5 * e, -.9 + 1.0 * e, 1.05 + .15 * e); tgt = tp_arr(run + 1.6, .1, .95)
    p = make("l_lag", f, ta, karts, look(c, tgt, 29.0), vis={k: u < ud + .30}, preset=sunset(s0, 165), helmet_yaw={44: -1.2 * hump((u - ul - 1.0) / 1.2), 42: 1.2 * hump((u - ul - 1.4) / 1.2), k: 0 * u}, points={"lag": karts[k][:, :3] + [0, 0, 1.75]})
    return p


# ============================================================================================ four friends
def friends_plan():
    """The hero, alone behind everybody. Four comments (drawn by the compositor), four boosts."""
    f, ta, u = shot_frames("f_boost"); s0, v = 4110.0, 12.0; cam = s0 + v * u; ul = au("f_boost", "launch"); tau = after(u, ul); T = [au("f_boost", "codes", i) for i in range(4)]; on = sum(u_of(u, t, t + .08) for t in T) / 4; run = cam - 3.7 + .5 * 40.0 * tau ** 2
    hop = sum(hump(after(u, t) / .22) * .10 for t in T); wh = .40 * ease(u_of(u, ul - .04, ul + .12)) * (1 - ease(u_of(u, ul + .4, ul + .7))); k = drive(u, HERO, run, .25 + .035 * np.sin(2 * np.pi * 14 * u) * on, air=hop + .04 * on * np.abs(np.sin(2 * np.pi * 11 * u)) + .5 * np.sin(wh), pitch=wh)
    e = ease(u_of(u, 0, ul)); by = ease(u_of(u, ul + .10, ul + .45)); c = tp_arr(cam - .5 * e, -1.30 + .15 * e, .72 + .12 * e); tgt = blend(tp_arr(run + .1, .25, 1.05), tp_arr(cam + 1.5, .3, 1.0), .6 * by)
    return make("f_boost", f, ta, {HERO: k}, look(c, tgt, 25.0 - 3.0 * by), [(t, .010, .10) for t in T] + [(ul, .04, .2)], preset=sunset(s0, 165), beam_light=np.column_stack([tp_arr(run - .9, .25, .9), 260.0 * on]), helmet_yaw={HERO: .3 * np.sin(8 * u) * (on < 1)})


GIANT = 3.4


def giant_plan():
    """Friend 1. Nobody overtakes like a kart as wide as the road: the two in front become carpets for a moment."""
    f, ta, u = shot_frames("f_giant"); s0, v = 4130.0, 15.0; run = s0 + v * u; ug = au("f_giant", "giant"); T = [au("f_giant", "passes", k) for k in (0, 1)]; x = after(u, ug); step = np.floor(x / .07); grow = np.where(x <= 0, 0.0, np.where(x > .36, 1.0, np.where(step % 2 == 0, (step + 2) / 7, (step - .5) / 7)))
    k = 1 + (GIANT - 1) * np.clip(grow, 0, 1); rel = path(u, [0, ug, T[0], T[1], u[-1]], [-9.0, -7.5, 0.0, 5.5, 12.0]); thud = sum(kick(u, t - .20, .10) * np.abs(np.sin(26 * after(u, t - .20))) for t in T)
    karts = {HERO: drive(u, HERO, run + rel, .1, air=.22 * thud, pitch=.05 * thud)}; S = {HERO: np.stack([k] * 3, 1)}; helm = {HERO: .6 * np.sin(3 * u) * (u > ug + .4)}
    for pid, g, l_, t in ((9, 0.0, -.85, T[0]), (25, 5.5, .95, T[1])):
        flat = ease(u_of(u, t - .22, t - .12)) * (1 - ease(u_of(u, t + .28, t + .34))); pop = kick(u, t + .32, .16) * np.cos(24 * after(u, t + .32)); karts[pid] = drive(u, pid, run + g - 1.5 * after(u, t), l_ + weave(u, pid, .06), air=.5 * hump(after(u, t + .30) / .35)); z = 1 - .84 * flat + .35 * pop; w = 1 + .38 * flat - .16 * pop; S[pid] = np.stack([w, w, z], 1); helm[pid] = 2.4 * ease(u_of(u, ug + .1, t - .25)) * (u < t) + 3 * np.sin(12 * u) * kick(u, t + .32, .3)
    for pid, g, l_ in ((45, 15.0, -2.4), (54, 17.5, 2.3), (38, 21.0, -.4)):
        karts[pid] = drive(u, pid, run + g + 1.2 * u, l_ + weave(u, pid, .2)); helm[pid] = 2.2 * ease(u_of(u, ug + .4, ug + .8)) * np.sign(l_)
    e = ease(u_of(u, 0, ug + .3)); w = ease(u_of(u, T[0] - .2, u[-1])); c = tp_arr(run + 9.4 + 6.4 * w, -1.9 + .5 * e, .60 + .35 * w); tgt = tp_arr(run - 2.2 + 4.8 * w, 0.0, 1.0 + 1.1 * e)
    return make("f_giant", f, ta, karts, look(c, tgt, 29.0 - 7.0 * w), [(ug, .02, .3)] + [(t - .2, .045, .16) for t in T], preset=sunset(s0, 160, 14.0), kart_scale=S, helmet_yaw=helm)


HOLE = 21.0                                              # m between the two rings


def portal_plan():
    """Friend 2. The camera follows it in, and comes out with it at the other end, in front of everybody."""
    f, ta, u = shot_frames("f_portal"); m = len(u); s0, v = 4150.0, 17.0; run = s0 + v * u; t = au("f_portal", "portal"); out = u > t; end = u[-1]; rel = path(u, [0, t, end], [-11.5, 0.0, 6.5]); la, lb = -1.5, 1.35; lat = np.where(out, lb + (-.9 - lb) * ease(u_of(u, t + .2, end)), la); R = run + rel + HOLE * out
    r = drive(u, HERO, R, np.where(out, lat, la)); r[:, 3] = yaw_from_heading(*heading_at(s0)[:2]); near = np.exp(-np.abs(u - t) / .05); karts = {HERO: r}; S = {HERO: np.stack([1 - .35 * near, 1 + .5 * near, 1 - .35 * near], 1)}; helm = {HERO: 1.0 * hump((u - t - .35) / .6)}
    for pid, g, l_ in ((41, 12.5, 1.2), (45, 9.0, .2), (54, 6.0, 2.3), (38, 15.5, -.8), (35, 4.0, .8), (12, 17.5, 2.3)):
        karts[pid] = drive(u, pid, run + g, l_ + weave(u, pid, .12)); helm[pid] = 1.6 * hump((u - t - .1) / .8) * np.sign(l_)
    grow = lambda a: np.clip(1 + 1.9 * (u_of(u, a, a + .3) - 1) ** 3 + .9 * (u_of(u, a, a + .3) - 1) ** 2, .02, None)                # noqa: E731
    O = {"ring_in": on_track(run, la, 1.45, roll=5 * u).put(vis=u < t + .25), "ring_out": on_track(run + HOLE, lb, 1.45, roll=-5 * u).put(vis=u > t - .5)}; P = {n: np.stack([grow(a) * (1 + .12 * near)] * 3, 1) for n, a in (("ring_in", .12), ("ring_out", t - .45))}
    front = ease(u_of(u, t + .14, t + .62)); a = np.pi * (1 - front); D = path(u, [0, t, t + .5, end], [5.2, 3.6, 5.2, 5.0]); c = tp_arr(R + D * np.cos(a), np.where(out, lat, la) * .8 + D * .8 * np.sin(a) * -1, 1.55 - .45 * front); tgt = tp_arr(R + 2.6 * (1 - front) - 1.6 * front, np.where(out, lat, la) * .85, .95)
    return make("f_portal", f, ta, karts, look(c, tgt, 22.0), [(t, .04, .18)], preset=sunset(s0, 20, 15.0), objects=O, object_scale=P, kart_scale=S, helmet_yaw=helm, beam_light=np.column_stack([tp_arr(R + 1.0 - 2.0 * out, np.where(out, lat, la), 1.2), 240.0 * np.exp(-np.abs(u - t) / .2)]))


def rocket_plan():
    """Friend 3. Two rockets that are bigger than the kart, and the second of the race goes by."""
    f, ta, u = shot_frames("f_rocket"); s0, v = 4110.0, 19.0; run = s0 + v * u; ur, t = au("f_rocket", "rockets"), au("f_rocket", "passes", 3); end = u[-1]; rel = path(u, [0, ur, ur + .45, t, end], [-13.0, -12.2, -8.6, 0.0, 6.5]); lat = path(u, [0, ur, t, end], [.9, .7, -1.0, -.3]); on = ease(u_of(u, ur, ur + .10)); wh = .20 * hump(after(u, ur) / .8)
    H = drive(u, HERO, run + rel, lat + .03 * np.sin(2 * np.pi * 13 * u) * on, pitch=wh, air=.30 * np.sin(wh) + .03 * on * np.abs(np.sin(2 * np.pi * 11 * u))); karts = {HERO: H, 48: drive(u, 48, run, 1.0 + .5 * hump((u - t) / .9), spin=.2 * np.sin(13 * after(u, t)) * kick(u, t, .5))}
    for pid, g, l_ in ((12, -7.5, 2.7), (49, -4.5, -2.9), (40, -16.0, 1.8), (59, -19.0, -1.6), (26, -21.0, .6), (23, -10.5, -2.8)):
        karts[pid] = drive(u, pid, run + g, l_ + weave(u, pid, .12))
    F = on_track(run + rel, lat, .42 + H[:, 4] * 0 + .30 * np.sin(wh), pitch=wh); come = 1 - ease(u_of(u, .05, ur - .10), "out"); O = {f"rocket_{n}": F.put(np.stack([sg * (.86 + 2.2 * come), 0 * u - .35, .12 + 2.6 * come], 1)) for sg, n in ((1, "r"), (-1, "l"))}
    front = ease(u_of(u, t + .02, t + .42)); a = np.pi * (1 - front); D = path(u, [0, ur, ur + .5, t, end], [4.2, 4.0, 6.0, 5.6, 5.0]); c = tp_arr(run + rel + D * np.cos(a), .6 * lat - D * .8 * np.sin(a), 1.65 - .75 * front); tgt = tp_arr(run + rel + 3.0 * (1 - front) - 1.2 * front, .8 * lat, .78)
    p = make("f_rocket", f, ta, karts, look(c, tgt, 21.0 + 4.0 * on * (1 - front)), [(ur, .05, .2), (t, .02, .12)] + [(x, .008, .08) for x in np.arange(ur + .2, end, .2)], preset=sunset(s0, 12, 15.0), objects=O, beam_light=np.column_stack([tp_arr(run + rel - 1.9, lat, .8), 420.0 * on]), helmet_yaw={48: -1.4 * hump((u - t + .2) / .9)})
    return p


def pause_plan():
    """Kart 50 is still the fastest: it pulls away. Friend 4 stops the world, not the hero, who drives past at walking pace."""
    f, ta, u = shot_frames("f_pause"); s0, v = 4120.0, 20.0; up, t, ur = au("f_pause", "pause"), au("f_pause", "passes", 4), au("f_pause", "resume"); w = u - (np.clip(u, up, ur) - up); end = u[-1]; run = s0 + v * w; gap = path(w, [0, .5, up, w[-1]], [-2.0, -2.4, -9.0, -9.0])
    hr = path(u, [up, up + .3, t, ur, end], [-9.0, -5.4, 0.0, 2.6, 3.6]); rel = np.where(u < up, gap, hr); lat = np.where(u < up, .9, .9 + .15 * ease(u_of(u, up, t))) - 1.0 * ease(u_of(u, t + .2, end)); l50 = -.85 + .10 * np.sin(3 * w)
    karts = {50: drive(u, 50, run, l50, pitch=.03 * np.sin(9 * w), roll=.05 * np.sin(6 * w)), HERO: drive(u, HERO, run + rel, lat)}; yaw = float(yaw_from_heading(*heading_at(s0)[:2])); karts[50][:, 3] = yaw + .05 * np.sin(3 * w); karts[HERO][:, 3] = yaw - .12 * hump((u - t - .1) / .9)
    if (u > up).any():                                    # the wheels, the engine and the bumps of the frozen one stay as they are
        z = (u > up) & (u < ur); karts[50][z] = karts[50][int(np.argmax(z))]
    for pid, g, l_ in ((48, 13.5, -.4), (51, 17.0, 1.9), (23, 20.0, -2.0), (26, 23.0, .4), (59, 26.0, 2.2)):
        k = drive(u, pid, run - g, l_ + weave(w, pid, .12)); z = (u > up) & (u < ur); k[z] = k[int(np.argmax(z))]; karts[pid] = k
    e = ease(u_of(u, 0, up - .3)); q = ease(u_of(u, up + .15, t + .25)); c = tp_arr(run + 5.0 + 1.2 * e + 2.8 * q, -2.0 + 1.1 * e + 1.6 * q, .80 + .45 * e); tgt = tp_arr(run - .6 - 1.6 * e + 3.0 * q, -.2 + .3 * e, .78)
    helm = {HERO: 1.5 * hump((u - t + .45) / .9), 50: 1.5 * ease(u_of(u, ur + .02, ur + .16)) * np.cos(16 * after(u, ur)) * kick(u, ur, .5)}
    return make("f_pause", f, ta, karts, look(c, tgt, 30.0), [(x, .007, .06) for x in np.arange(.2, up, .3)] + [(ur, .025, .15)], preset=sunset(s0, 160, 14.0), helmet_yaw=helm, points={"fast": karts[50][:, :3] + [0, 0, 1.6]}, beam_light=np.column_stack([tp_arr(run - 1.0, l50, .8), 120.0 + 0 * u]))


# ============================================================================================ the cat
ARM, SHOULDER, NECK, EYES = (.42, .46), (.24, .16, .52), (0, .10, .74), (.142, .250, .283)     # as in pkc_render/game_props.py
BIG = 9.0                                                # the cat: m per unit (it is eleven metres tall, sitting)


def cat(F, u, hands, head=(0.0, 0.0, 0.0), pupil=.45, blink=None, pad=None, tail=.35):
    """Every part of the cat in the frame F of its seat. hands: right and left targets in that frame; head: (yaw + left, pitch + up,
    tilt); pupil 0 slit .. 1 round; blink: per frame on or off; pad: True when it holds the gamepad."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); z = 0 * full(0); O, S = {"cat_body": F.put()}, {}                      # noqa: E731
    H = Frame(F.at(NECK), F.R @ rot(full(head[1]), full(head[2]), full(head[0])), F.k); O["cat_head"] = H.put(); shut = np.zeros(m, bool) if blink is None else np.asarray(blink, bool); O["cat_lids"] = H.put(vis=shut)
    for sg, s in ((1, "r"), (-1, "l")):
        O[f"cat_pu_{s}"] = H.put((EYES[0] * sg, EYES[1], EYES[2]), vis=~shut); w = .30 + .85 * full(pupil); S[f"cat_pu_{s}"] = np.stack([w, z + 1, .95 + .15 * full(pupil)], 1)
    inv = lambda p: np.einsum("mji,mj->mi", F.R, (p - F.P)) / F.k                                                                                               # noqa: E731
    for sg, s, hand in ((1, "r", hands[0]), (-1, "l", hands[1])):
        a = np.broadcast_to(np.array([SHOULDER[0] * sg, *SHOULDER[1:]]), (m, 3)); b = np.broadcast_to(np.asarray(hand, float), (m, 3)); el, ha = _joint(a, b, (.75 * sg, .1, -.6), *ARM)
        for part, p, q in (("upper", a, el), ("fore", el, ha)):
            O[f"cat_{part}_{s}"] = obj(m, F.at(p), euler(F.R @ aim(q - p)), F.k)
    ph = np.round(3 * (1 + np.sin(2 * np.pi * tail * u))).astype(int) % 6
    for k in range(6):
        O[f"cat_tail{k}"] = F.put(vis=ph == k)
    if pad is not None:
        O["pad"] = F.put((0, .74, .47), (-1.0, 0, 0), vis=np.broadcast_to(np.asarray(pad, bool), (m,)))
    assert inv is not None
    return O, S, H


def seat(u, s, lat, k=BIG, up=0.0, turn=np.pi / 2):
    """Beside the road at the right, looking across it."""
    F = on_track(np.broadcast_to(np.asarray(s, float), u.shape), lat, up, turn=turn); F.k = k
    return F


def who_plan():
    """The pack from in front. Nobody looks behind. Over the road, far too big, two ears."""
    f, ta, u = shot_frames("c_who"); s0, v = 4130.0, 15.0; run = s0 + v * u; ue = au("c_who", "ears"); up = ease(u_of(u, ue, u[-1] - .25)); karts = pack(u, run, [(42, 0.0, -1.3), (46, .9, 1.3), (29, 4.0, 0.0), (9, 7.0, -2.0), (25, 8.0, 1.9), (41, 11.0, .2), (45, 14.0, -1.8), (54, 15.5, 1.6), (15, 19.0, 0.0), (21, 22.0, 2.0), (30, 24.0, -2.0)])
    F = seat(u, run - 40.0, 1.0, 17.0, -17.0 + 12.4 * up, turn=0.0); blink = (u > u[-1] - .55) & (u < u[-1] - .43); O, S, H = cat(F, u, ((.35, .2, .1), (-.35, .2, .1)), (.10 * np.sin(1.5 * u), -.12, 0), .25 + .75 * u_of(u, u[-1] - .4, u[-1] - .2), blink)
    c = tp_arr(run + 6.2, .5 - .5 * u_of(u, 0, 2), 1.0 + .25 * up); tgt = tp_arr(run - 2.0, .1, .9 + 1.7 * up)
    return make("c_who", f, ta, karts, look(c, tgt, 23.0), [(ue + .3 * k, .006, .1) for k in range(6)], preset=sunset(s0, 150, 14.0), objects=O, object_scale=S, helmet_yaw={29: 2.6 * ease(u_of(u, ue + .9, ue + 1.3)), 42: .2 * np.sin(2 * u)})


CAT_S, CAT_LAT = 4215.0, 9.4


def cat_plan():
    """The whole of it, beside the road, a gamepad between its paws, very concentrated. It notices us."""
    f, ta, u = shot_frames("c_cat"); m = len(u); s0 = CAT_S; ur = au("c_cat", "cat"); F = seat(u, s0, CAT_LAT); a = 2 * np.pi * 3.4 * u; busy = 1 - ease(u_of(u, ur - .30, ur - .10)); see = ease(u_of(u, ur - .12, ur + .08))
    hr = np.stack([.20 + 0 * u, .64 + 0 * u, .47 + .035 * np.sin(a) * busy], 1); hl = np.stack([-.20 + 0 * u, .64 + 0 * u, .47 + .035 * np.sin(a + 2) * busy], 1); O, S, H = cat(F, u, (hr, hl), (.30 * np.sin(2.6 * u) * busy + .16 * see, -.42 * (1 - see) - .22 * see, .10 * np.sin(2.6 * u) * busy + .16 * see), .30 + .70 * see, pad=True, tail=.5)
    karts = {p: drive(u, p, s0 - 14.0 + 15.0 * u - g, l_ + weave(u, p, .2)) for p, g, l_ in ((42, -6.0, 1.2), (46, -2.0, -1.0), (9, 5.0, .6), (25, 11.0, -1.2), (45, 16.0, 1.0), (54, 21.0, -.4))}
    e = ease(u_of(u, 0, ur)); z = ease(u_of(u, ur - .05, ur + .22), "out"); c = tp_arr(s0 + 5.0 - 5.0 * e, -7.2 + 1.6 * z, 1.9 + 1.3 * e); tgt = blend(F.at((0, .3, .62)), H.at((0, .2, .20)), .85 * z)
    return make("c_cat", f, ta, karts, look(c, tgt, 21.5 + 13.0 * z), [(ur, .02, .2)], preset=sunset(s0, 95, 20.0), objects=O, object_scale=S, points={"cat": H.at((0, .3, .55))})


PAWS = (("l", -2.4), ("r", 2.0), ("l", -1.6), ("r", 2.6))      # which paw, and where along the road


def swat_plan():
    """It puts the gamepad away. Every kart that comes by is a toy."""
    f, ta, u = shot_frames("c_swat"); m = len(u); s0 = CAT_S + 60.0; T = [au("c_swat", "swat", i) for i in range(4)]; F = seat(u, s0, CAT_LAT - 1.6); inv = lambda p: np.einsum("mji,mj->mi", F.R, (p - F.P)) / F.k; v = 15.0; karts, helm = {}, {}      # noqa: E731
    H, r = heading_at(s0), -track_frame(s0)[2][0]; hand = {"r": np.broadcast_to([.24, .46, .34], (m, 3)).copy(), "l": np.broadcast_to([-.24, .46, .34], (m, 3)).copy()}; yaw = 0 * u
    for i, (pid, t) in enumerate(zip(G["swat"], T)):
        s_, ds = PAWS[i]; lat = 1.7; hit = tp(s0 + ds, lat); road = drive(u, pid, s0 + ds + v * (u - t) - .3, lat + weave(u, pid, .15) * (u < t - .3)); n = int(np.argmin(np.abs(u - t))); rng = np.random.default_rng(pid)
        karts[pid] = splice(road, tumbling(u, pid, after(u, t), road[n, :3], road[n, 3], -r * 12.5 + H * rng.uniform(3, 6) + [0, 0, rng.uniform(6.0, 8.5)], (rng.uniform(-6, 6), 13.0 * (-1) ** i, 4.0), road[n, 2], np.pi), u > t); helm[pid] = -1.3 * ease(u_of(u, t - .5, t - .2))
        rest = hand[s_][0]; high = inv(np.broadcast_to(hit + r * 2.4 + [0, 0, 5.4], (m, 3))); low = inv(np.broadcast_to(hit + r * .5 + [0, 0, 1.15], (m, 3))); far = inv(np.broadcast_to(hit - r * 2.6 + [0, 0, 1.7], (m, 3)))
        up, dn, sw, bk = ease(u_of(u, t - .62, t - .22)), ease(u_of(u, t - .15, t), "in"), ease(u_of(u, t, t + .12), "out"), ease(u_of(u, t + .22, t + .52)); q = np.broadcast_to(rest, (m, 3)).copy(); q = blend(q, high, up); q = blend(q, low, dn); q = blend(q, far, sw); q = blend(q, np.broadcast_to(rest, (m, 3)), bk)
        on = (u > t - .62) & (u < t + .55); hand[s_] = np.where(on[:, None], q, hand[s_]); yaw += .28 * np.sign(-ds) * hump((u - t + .5) / 1.0)
    O, S, HD = cat(F, u, (hand["r"], hand["l"]), (yaw, -.52, .12 * np.sin(5 * u)), 1.0, tail=.9)
    for pid, d, l_ in ((44, 9.0, -2.6), (35, 13.0, -1.6), (38, -16.0, -2.9), (12, -30.0, -2.7)):
        karts[pid] = drive(u, pid, s0 + d + 15.0 * u, l_)
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(s0 - 10.6 + 1.2 * e, -3.9 + .4 * e, 1.7 + .3 * e); tgt = tp_arr(s0 + .4, 2.3, 4.1 - .3 * e)
    return make("c_swat", f, ta, karts, look(c, tgt, 20.5), [(t, .045, .16) for t in T], preset=sunset(s0, 140, 18.0), objects=O, object_scale=S, helmet_yaw=helm)


TOWER = 4 * C


def push_plan():
    """Two columns are still standing, one kart is on top of them, and the cat looks us in the eyes."""
    f, ta, u = shot_frames("c_push"); m = len(u); s0 = CAT_S + 110.0; F = seat(u, s0 - .6, CAT_LAT - .3); N_ = [au("c_push", "nudge", i) for i in range(3)]; up, ux, ub = au("c_push", "push"), au("c_push", "crash"), au("c_push", "blink"); lat = 2.0
    inv = lambda p: np.einsum("mji,mj->mi", F.R, (p - F.P)) / F.k; x = sum(d * ease(u_of(u, t, t + .22)) for t, d in zip(N_, (.34, .34, .42))) + .85 * ease(u_of(u, up - .10, up + .16), "in"); tip = ease(u_of(u, up + .02, up + .34), "in"); fall = after(u, up + .20)      # noqa: E731
    k = drive(u, 13, s0 - .35 + x + 1.6 * fall, lat + 0 * u); g = k[:, 2].copy(); P = k[:, :3].copy(); yaw = float(yaw_from_heading(*heading_at(s0)[:2])); kart = rows_at(u, 13, P, np.full(m, yaw - .0), 0 * u, air=np.maximum(TOWER - .5 * 14.0 * fall ** 2, .2) + .012 * np.abs(np.sin(23 * u)) * (u < up), pitch=-1.2 * tip - 1.9 * after(u, up + .34), buzz=False)
    O = {"w3": on_track(np.full(m, s0 - C / 2), lat, 0.0).put(), "w2": on_track(np.full(m, s0 + C / 2 - .0), lat, 0.0).put()}; O.pop("w2"); O["w1"] = on_track(np.full(m, s0 + C / 2), lat, 0.0, turn=np.pi / 2).put(); O.pop("w1")
    touch = P + [0, 0, 0]; touch[:, 2] = g + TOWER + .75; H = heading_at(s0); r = -track_frame(s0)[2][0]; con = touch - H * 1.75 + r * .5; away = con - H * 1.5 + r * 1.2 + [0, 0, .9]
    on = sum(ease(u_of(u, t - .30, t)) * (1 - ease(u_of(u, t + .26, t + .50))) for t in N_) + ease(u_of(u, up - .38, up - .10)) * (1 - ease(u_of(u, up + .30, up + .70))); con[u > up + .16] = con[int(np.argmin(np.abs(u - up - .16)))]; away[u > up + .16] = away[int(np.argmin(np.abs(u - up - .16)))]
    hl = inv(blend(away, con, np.clip(on, 0, 1))); down = ease(u_of(u, up + .25, up + .50)) * (1 - ease(u_of(u, ux + .02, ux + .25))); cam_yaw = .10; blink = ((u > ub) & (u < ub + .34)) | ((u > N_[1] - .5) & (u < N_[1] - .36))
    C2, S, HD = cat(F, u, (np.broadcast_to([.24, .46, .34], (m, 3)), hl), (cam_yaw * (1 - down) - .35 * down, -.10 - .55 * down, .13 * np.sin(1.3 * u) * (1 - down)), .55 + .45 * u_of(u, N_[2], up), blink, tail=.6); O.update(C2)
    e = ease(u_of(u, 0, up)); c = tp_arr(s0 + .55 - .2 * e, -7.0 + 1.5 * e, TOWER + 1.2 + .15 * e); tgt = blend(tp_arr(np.full(m, s0 - .1), lat + 2.0, TOWER + 1.35 + 0 * u), tp_arr(np.full(m, s0 + .5), lat, TOWER - .4 + 0 * u), .55 * down)
    return make("c_push", f, ta, {13: kart}, look(c, tgt, 24.0 + 2.0 * e), [(ux, .05, .22)], preset=sunset(s0, 95, 22.0), objects=O, object_scale=S, helmet_yaw={13: np.where(u < up, 1.45 * np.sin(2.4 * u) + .4 * np.sin(13 * u), 1.5 * np.sin(20 * u))}, points={"crash": tp_arr(np.full(m, s0 + 3.4), lat, .3)})


# ============================================================================================ the end
def end_plan():
    """The twenty-five, the hero in front; behind them, over the trees, somebody who is not tired at all."""
    f, ta, u = shot_frames("h_end"); s0, v = 4110.0, 16.0; run = s0 + v * u; karts = pack(u, run, [(k, 2.7 * (i // 3) + .9 * (i % 3), ((0.0, -2.2, 2.2)[i % 3])) for i, k in enumerate(LEFT)], .15, .6); F = seat(u, run - 36.0, .5, 15.0, -5.2, turn=0.0); a = 2 * np.pi * 1.1 * u
    hr = np.stack([.42 + 0 * u, .62 + 0 * u, .50 + .16 * np.sin(a)], 1); hl = np.stack([-.42 + 0 * u, .62 + 0 * u, .50 - .16 * np.sin(a)], 1); O, S, H = cat(F, u, (hr, hl), (.16 * np.sin(1.6 * u), -.22, .12 * np.sin(1.6 * u)), 1.0, (u > 1.2) & (u < 1.32), tail=.8)
    e = ease(u_of(u, 0, 2.2)); c = tp_arr(run + 5.4 + 1.6 * e, .9 * np.cos(.9 * u), .85 + 1.5 * e); tgt = tp_arr(run - 6.0, 0.0, 2.2 + .4 * e)
    return make("h_end", f, ta, karts, look(c, tgt, 21.0), preset=sunset(s0, 150, 14.0), objects=O, object_scale=S)


def standing():
    """All 59: [(kart, points or None)], the 25 by points, then the last one out first."""
    return [(p, POINTS[p]) for p in LEFT] + [(p, None) for p in sorted(OUT_AT, key=lambda p: -OUT_AT[p])]


# ======================================================================================== particles
CHIP = dict(size=(.05, .09, .02, .04), life=(.4, 1.0), drag=1.0, grav=7.0, alpha=1.0)
CUBE = dict(size=(.09, .16, .05, .09), life=(.5, 1.1), drag=1.2, grav=6.0, alpha=1.0)


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]
    A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); O = p.props.get("objects", {}); P = p.props.get("points", {}); at = lambda t: int(np.argmin(np.abs(p.t - t))); fwd = heading_at(4200.0)        # noqa: E731
    if n == "b_roll":
        t = A("hit"); q = O["ball"][at(t), :3] + fwd * 1.7 - [0, 0, .9]; w = fwd * 13.0; out += [_burst(rng, q, w, t, 130, "spark", (4, 14), **SPARK), _burst(rng, q, w, t, 60, "gold", (3, 10), **CHIP), _burst(rng, q, w * .9, t, 34, "dust", (2, 8), (.2, .4, .8, 1.6), (.4, 1.0), drag=2.4, alpha=.85)]
        for pid in G["bowl"]:
            out += _smoke(p, pid, rng, t0, t, 14)
        for i in range(0, at(t), 2):
            b = O["ball"][i]; out.append(fx.spawn(rng, 3, b[:3] - [0, 0, BALL_R - .1], w * .3 + [0, 0, 1.0], p.t[i], (.4, .9), (.12, .2, .5, .9), "dust", drag=2.0, alpha=.6, spread=.7, vspread=(1.2, 1.2, .4)))
    elif n in ("p_lead", "f_boost", "s_jump"):
        for pid in {"p_lead": (50,), "s_jump": (17,)}.get(n, (HERO,)):
            a = A("launch") if n == "f_boost" else t0; out += _nitro(p, pid, rng, a, end, 1.0 if n == "f_boost" else .8) + _smoke(p, pid, rng, t0, end, 18)
        if n == "f_boost":
            for t in [A("codes", i) for i in range(4)] + [A("launch")]:
                i = at(t); out.append(_burst(rng, p.karts[HERO][i, :3] + [0, 0, .5], fx.kart_velocity(p.karts[HERO], i), t, 55, "boost", (2, 7), **CHIP))
        elif n == "s_jump":
            t = A("jump") + .51; a, v = _at(p, 17, t); out += [_burst(rng, a - [0, 0, .2], v * .8, t, 90, "spark", (3, 9), **SPARK), _burst(rng, a - [0, 0, .2], v * .7, t, 20, "dust", (2, 5), (.2, .3, .7, 1.3), (.4, .8), drag=2.4, alpha=.8)]
    elif n == "f_giant":
        a = A("giant"); i = at(a); out += [_burst(rng, p.karts[HERO][i, :3] + [0, 0, .8], fwd * 15, a, 70, "gold", (2, 8), **CHIP), _burst(rng, p.karts[HERO][i, :3] + [0, 0, .4], fwd * 13, a, 40, "dust", (3, 8), (.2, .5, 1.0, 1.9), (.4, 1.0), drag=2.2, alpha=.85)]
        for k in (0, 1):
            t = A("passes", k); q, v = _at(p, RIVALS[k], t - .2); out += [_burst(rng, q, v * .9, t - .2, 46, "dust", (3, 8), (.2, .4, .8, 1.5), (.4, .9), drag=2.4, alpha=.85), _burst(rng, q + [0, 0, .5], v, t + .32, 26, "spark", (2, 7), **SPARK)]
    elif n == "f_portal":
        t = A("portal"); out += _smoke(p, HERO, rng, t0, t - .05, 20)
        for nm, tt, kind in (("ring_in", t, "boost"), ("ring_out", t, "flame")):
            q = O[nm][at(tt), :3]; out += [_burst(rng, q, fwd * 17, tt, 90, kind, (3, 10), **CHIP), _burst(rng, q, fwd * 17, tt, 50, "spark", (4, 11), **SPARK)]
        out += _nitro(p, HERO, rng, t + .08, end, .8)
    elif n == "f_rocket":
        t = A("rockets"); out += _nitro(p, HERO, rng, t, end, 1.0); q, v = _at(p, HERO, t); out += [_burst(rng, q, v * .4, t, 60, "smoke", (2, 8), (.3, .6, 1.0, 2.0), (.5, 1.2), drag=2.0, alpha=.85), _burst(rng, q, v * .6, t, 80, "spark", (4, 12), **SPARK)]
        for sg in (-.86, .86):
            out += [_trail(p, HERO, (sg, -1.5, .5), rng, 420, "flame", t, end, size=(.16, .26, .03, .07), life=(.10, .24), drag=1.5, grav=0, alpha=1.0, back=9.0), _trail(p, HERO, (sg, -1.9, .5), rng, 130, "smoke", t, end, size=(.14, .24, .6, 1.1), life=(.4, .9), drag=2.0, grav=-.3, alpha=.8, back=4.0)]
        a, v = _at(p, 48, A("passes", 3)); b, _ = _at(p, HERO, A("passes", 3)); out.append(_burst(rng, (a + b) / 2, v * .95, A("passes", 3), 70, "spark", (2, 9), **SPARK))
    elif n == "f_pause":
        out += _nitro(p, 50, rng, t0, A("pause") - .25, 1.0) + _smoke(p, HERO, rng, t0, A("pause"), 14) + _nitro(p, 50, rng, A("resume") + .05, end, .8); t = A("resume"); a, v = _at(p, HERO, t + .1); out += _confetti(rng, a + [0, 0, 1.6] + fwd * 5, fwd * 18, t, 46, 1.4)
    elif n == "m_bin":
        for i, pid in enumerate(G["trash"]):
            t = A("drop", i) + .10; q = P["bin"][at(t)] - [0, 0, .7]; w = fwd * 13.5; out += [_burst(rng, q, w + [0, 0, 2], t, 26, "dust", (1, 4), (.15, .3, .5, 1.0), (.4, .9), drag=2.0, alpha=.85), _burst(rng, q, w + [0, 0, 3], t, 40, "gold", (1, 5), **CHIP)]
        for pid in (45, 54, 41, 38, 44):
            out += _smoke(p, pid, rng, t0, end, 6)
    elif n == "s_enter":
        for i in range(0, len(p.t), 2):
            b = O["s_head"][i]; out.append(fx.spawn(rng, 5, b[:3] - [0, 0, .8], [0, 0, 1.4], p.t[i], (.4, 1.0), (.12, .2, .5, 1.0), "dust", drag=2.0, alpha=.7, spread=.7, vspread=(1.6, 1.6, .6)))
    elif n == "s_eat":
        for i, pid in enumerate(G["snake"]):
            t = A("eat", i); q = p.karts[pid][at(t), :3] + [0, 0, .7]; out += [_burst(rng, q, fwd * 12, t, 46, "gold", (2, 7), **CUBE), _burst(rng, q, fwd * 12, t, 30, "spark", (2, 8), **SPARK)]
        for pid in G["snake"]:
            out += _smoke(p, pid, rng, t0, min(end, A("eat", G["snake"].index(pid))), 16)
    elif n == "s_over":
        g = A("game_over")
        for i, nm in enumerate(["s_head", *SNAKE]):
            t = g + .035 * i + .02
            if t < end and O[nm][at(g) - 1, 7] >= 0:
                q = O[nm][at(t), :3]; out.append(_burst(rng, q, fwd * 11, t, 22, ("needle", "gold", "boost")[i % 3] if i > BASE else "needle", (2, 7), **CUBE))
        q = O["s_head"][at(A("bite")), :3]; out.append(_burst(rng, q, fwd * 12, A("bite"), 60, "gold", (2, 7), **CHIP))
    elif n in ("k_rain", "k_gate"):
        for t, nm in (zip([A("slam", i) for i in range(3)], ("w1", "w4", "w0")) if n == "k_rain" else ((A("close"), "w3"),)):
            q = O[nm][at(t + .02), :3] + [0, 0, .1]; out += [_burst(rng, q, [0, 0, 0], t, 46, "dust", (3, 8), (.2, .4, .8, 1.6), (.5, 1.1), drag=2.6, alpha=.85), _burst(rng, q, [0, 0, 1], t, 46, "spark", (3, 9), **SPARK)]
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 14)
    elif n == "k_row":
        g = A("gone")
        for i, pid in enumerate(G["blocks"]):
            t = g + .035 * abs(ORDER8[i] - 3.5); q = p.karts[pid][at(t), :3] + [0, 0, .5]; out += [_burst(rng, q, [0, 0, 1], t, 26, "boost", (2, 7), **CUBE), _burst(rng, q, [0, 0, 1], t, 18, "gold", (2, 8), **CUBE)]
        for nm in ("w0", "w5", "w1", "w3", "w4", "w2"):
            for z in (.9, 2.7):
                q = O[nm][0, :3] + [0, 0, z]; out.append(_burst(rng, q, [0, 0, 1], g + .05, 26, ("gold", "flame", "needle", "boost", "smoke", "gold")[int(nm[1])], (2, 7), **CUBE))
        a, v = _at(p, G["blocks"][7], A("eighth")); out += _smoke(p, G["blocks"][7], rng, t0, A("eighth"), 90); out.append(_burst(rng, a, v, A("eighth"), 40, "spark", (2, 7), **SPARK))
    elif n == "l_lag":
        for pid in p.karts:
            if pid != G["lag"][0]:
                out += _smoke(p, pid, rng, t0, end, 7)
        out += _nitro(p, G["lag"][0], rng, t0, A("lag"), .7)
    elif n == "c_swat":
        for i, pid in enumerate(G["swat"]):
            t = A("swat", i); a, v = _at(p, pid, t); out += [_burst(rng, a, v * .4 , t, 70, "spark", (3, 11), **SPARK), _burst(rng, a, v * .4, t, 40, "gold", (3, 9), **CHIP), _burst(rng, a - [0, 0, .2], v * .3, t, 22, "dust", (2, 6), (.2, .4, .8, 1.5), (.4, .9), drag=2.4, alpha=.85)]
            out.append(_trail(p, pid, (0, -.4, .3), rng, 60, "smoke", t, end, size=(.12, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8, back=.4))
    elif n == "c_push":
        q = P["crash"][0]; out += explosion(rng, q, np.zeros(3), A("crash"), 1.5)
        for t in [A("nudge", i) for i in range(3)] + [A("push")]:
            a, _ = _at(p, 13, t, (0, 0, .0)); out.append(_burst(rng, a, [0, 0, .3], t, 14, "dust", (.6, 2.2), (.06, .1, .2, .4), (.3, .6), drag=2.0, alpha=.8))
    elif n in ("c_who", "h_end", "c_cat", "p_pack", "m_see"):
        for pid in list(p.karts)[:14]:
            out += _smoke(p, pid, rng, t0, end, 7)
    return fx.Particles.concat(out) if out else None


PLANS = {"b_roll": roll_plan, "p_lead": lead_plan, "p_pack": pack_plan, "m_see": see_plan, "m_bin": bin_plan, "s_enter": enter_plan, "s_eat": eat_plan, "s_jump": over_back_plan, "s_over": tail_plan, "k_rain": rain_plan, "k_gate": gate_plan, "k_row": row_plan,
         "l_lag": lag_plan, "f_boost": friends_plan, "f_giant": giant_plan, "f_portal": portal_plan, "f_rocket": rocket_plan, "f_pause": pause_plan, "c_who": who_plan, "c_cat": cat_plan, "c_swat": swat_plan, "c_push": push_plan, "h_end": end_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
