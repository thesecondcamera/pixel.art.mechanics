"""Plans of the reel "Race 2, part 2" (config/race2_part2.yaml): 25 karts, a tank that shoots backwards, and kart 37, last.

The tank takes five out; a friend gets up in the stands; kart 37 goes from last to third, dodges three shots, is blown over
the tank by the fourth (two others are out) and wins. The night, the tank and the clock's helpers are those of part 1.
"""
from __future__ import annotations
import math
import os

import numpy as np

from pkc_anim import fx
from pkc_anim import race2_part1 as P1
from pkc_anim.formation import COM, _at, _burst, _trail, bounce, drive, heading_at, hump, idle, look, obj, rows_at, tp_arr, weave
from pkc_anim.motion import ease, yaw_from_heading
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion, splice, tumbling, xyz
from pkc_anim.race1_part2 import _confetti, _yaml, path
from pkc_anim.race2_part1 import ALL_WHEELS, DRIVER, GUNNER, Frame, aim, deco, euler, line, moon, no_wheels, pack, rot, tank
from pkc_anim.race2_part1 import make as _make
from pkc_anim.shots import FPS, LAP, ROOT, frames_of, sun_rel, track_frame
from pkc_anim.story import tp, u_of
from pkc_look import garage

HERO = 37
HIT1, HIT2, FLIPPED = (32, 31, 7), (9, 15), (23, 20)


# ------------------------------------------------------------------------------------------- config
def load_cfg():
    cfg = _yaml("config/race2_part2.yaml", {}); every = P1.DRIVERS                      # the grid and the looks of part 1, already in use
    cfg["drivers"] = {k: every[k] for k in P1.LEFT}; cfg["everybody"] = every
    cfg["fan"] = _yaml(cfg["friend"], {"username": "your-friend", "spoken": "Your friend"})
    nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in P1.LEFT} | {"friend": cfg["fan"]["spoken"]}
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
        ln["path"] = os.path.join(d, ln.get("piece", ln["id"]) + ".wav")
    cfg["hero"] = names[f"n{HERO}"].upper(); cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
    return cfg


CFG = load_cfg()
EV, OUT_AT, DRIVERS = CFG["events"], CFG["out_at"], CFG["drivers"]
LEFT = [k for k in sorted(DRIVERS) if k not in OUT_AT]
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = sorted(tuple(EV[k]) for k in CFG["cards"])
CLOCK = [(a, b, 0.0) for a, b in FREEZES] + [tuple(x) for x in CFG["slow"]]
BANK_S = (4236.0, 4318.0)
BEAR = {"b_body": ("bear_body",), "b_head": ("bear_head",), "b_jaw": ("bear_jaw",), **{f"b_{p}_{s}": ("bear_limb", p) for p in ("upper", "fore", "thigh", "shin") for s in "lr"}, "b_foot_l": ("bear_foot",), "b_foot_r": ("bear_foot",)}
PROPS = {"deco_grid": ("decorations", LAP - 168.0, LAP + 96.0, 1), "deco_back": ("decorations", 4056.0, 4452.0, 2, False), "hull": ("tank_hull",), "tread_l": ("tread", -1), "tread_r": ("tread", 1), "cannon": ("cannon",), "bauble": ("bauble",),
         "finish": ("finish", 8.6), "bank": ("snow_bank", *BANK_S), "stand": ("stand", f"GO {CFG['hero']}!"), **{f"crowd{k}": ("crowd", k) for k in range(3)}, **BEAR}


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
    if name == "b_end":
        keep &= t < EV["standing"] + .10                                                   # the standings cover the rest
    f, t = f[keep], t[keep]; ta = act(t); new = np.concatenate([[True], np.diff(ta) > 1e-6]); f, ta = f[new], ta[new]
    return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


def make(name, f, ta, karts, cam, shakes=(), **kw):
    p = _make(name, f, ta, karts, cam, shakes, **kw)
    return p


def after(u, x):
    return np.clip(u - x, 0, None)


def kick(u, t, T=.16):
    return np.exp(-after(u, t) / T) * (u >= t)


# ----------------------------------------------------------------------------------------- the biggest fan
ARM, LEG, SHOULDER, HIP, NECK = (.34, .36), (.40, .42), (.31, .0, .50), (.155, .0, -.02), (0, .02, .68)     # as in pkc_render/fan_props.py


def _joint(a, b, pole, l1, l2):
    """The joint of a two-bone limb from a to b (as far as it reaches) for arrays (m, 3), and where its end really is."""
    d = b - a; D = np.linalg.norm(d, axis=1); d = d / D[:, None]; D = np.clip(D, .10, l1 + l2 - .004); x = (D * D + l1 * l1 - l2 * l2) / (2 * D)
    pole = np.broadcast_to(np.asarray(pole, float), a.shape); p = pole - d * (pole * d).sum(1)[:, None]; p = p / np.linalg.norm(p, axis=1, keepdims=True)
    return a + d * x[:, None] + p * np.sqrt(np.maximum(l1 * l1 - x * x, 0))[:, None], a + d * D[:, None]


def bear(F, hips, hands, head=(0.0, 0.0), jaw=0.0, lean=0.0, lift=0.0):
    """Every part of the bear in the frame F of the place where it stands. hips: height of the hips (standing .84); hands: right
    and left targets in the frame of F; head: (yaw + left, pitch + up); lean: chest forward; lift: how high the feet are."""
    m = len(F.P); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); z = 0 * full(0); O = {}                          # noqa: E731
    H = Frame(F.at(np.stack([z, z, full(hips)], 1)), F.R @ rot(-full(lean), z, z), F.k); O["b_body"] = H.put()
    N = Frame(H.at(NECK), F.R @ rot(full(head[1]), z, full(head[0])), F.k); O["b_head"] = N.put(); O["b_jaw"] = N.put((0, .06, .135), (-.75 * full(jaw), 0, 0))
    inv = lambda p: np.einsum("mji,mj->mi", F.R, (p - F.P)) / F.k                                                                      # noqa: E731
    for sg, s, hand in ((1, "r", hands[0]), (-1, "l", hands[1])):
        a = inv(H.at((SHOULDER[0] * sg, *SHOULDER[1:]))); b = np.broadcast_to(np.asarray(hand, float), (m, 3)); el, ha = _joint(a, b, (.8 * sg, -.15, -.7), *ARM)
        th = inv(H.at((HIP[0] * sg, *HIP[1:]))); fo = np.stack([z + .19 * sg, z + .02, full(lift) + .10], 1); kn, an = _joint(th, fo, (.25 * sg, 1, 0), *LEG)
        for part, p, q in (("upper", a, el), ("fore", el, ha), ("thigh", th, kn), ("shin", kn, an)):
            O[f"b_{part}_{s}"] = obj(m, F.at(p), euler(F.R @ aim(q - p)), F.k)
        O[f"b_foot_{s}"] = F.put(an, (-.5 * np.clip(full(lift), 0, .5), 0, 0))
    return O


STAND_S, STAND_LAT = 4205.0, 7.6                       # on the grass, right of the road


def stands(m, u, wild):
    """The grandstand and its people (world), and the frame of the bear's place at the rail. wild 0..1: how high they jump."""
    P, H, L = track_frame(STAND_S, STAND_LAT); face = float(yaw_from_heading(*L[0][:2]))              # +Y of the bear looks at the road
    B = Frame(xyz(m, P[0]), rot(np.zeros(m), np.zeros(m), np.full(m, face + np.pi))); O = {"stand": B.put()}
    for k in range(3):
        O[f"crowd{k}"] = B.put(np.stack([0 * u, 0 * u, wild * .26 * np.abs(np.sin(np.pi * (1.9 + .23 * k) * u + 1.1 * k)) + .02 * np.abs(np.sin(3 * u + k))], 1))
    return O, Frame(B.at((0, .62, 1.05)), rot(np.zeros(m), np.zeros(m), np.full(m, face)), 1.22), B


def say(u, spans, hz=6.0):
    """An open mouth while something is shouted."""
    out = 0 * u
    for a, b in spans:
        out = np.maximum(out, u_of(u, a, a + .06) * (1 - u_of(u, b - .08, b)) * (.62 + .38 * np.abs(np.sin(np.pi * hz * (u - a)))))
    return out


# ----------------------------------------------------------------------------------------------- the shots of the tank
def ball(u, T, tgt, fire, near, on=2.4):
    """The Christmas ball in the frame of the race: from the muzzle past tgt (m, 3), reached at `near`; it flies on for `on` times that way."""
    a = T.at((0, 2.7, .30)); w = after(u, fire) / (near - fire); p = a + (np.asarray(tgt) - a) * w[:, None]; p[:, 2] += .55 * hump(np.clip(w, 0, 1))
    return obj(len(u), p, (9 * u, 7 * u, 0), 1.5, (u >= fire) & (w < on)), w


def _thrown(u, pid, road, hit, at, vel, spin, rest=np.pi, lag=0.0, push=3.0):
    """On the road until the blast at `at`, then in the air. vel: (right, forward, up) added to the push away from it."""
    i = int(np.argmin(np.abs(u - hit - lag))); p = road[i, :3]; h = heading_at(4200.0); r = np.array([h[1], -h[0], 0]); away = (p - at) * [1, 1, 0]; away = away / max(np.linalg.norm(away), .3)
    return splice(road, tumbling(u, pid, after(u, hit + lag), p, road[i, 3], away * push + r * vel[0] + h * vel[1] + [0, 0, vel[2]], spin, p[2], rest), u > hit + lag)


# ============================================================================================ five go
def gun_plan():
    """Three karts chase a tank. The turret comes round until it points at us."""
    f, ta, u = shot_frames("h_gun"); m = len(u); s0, v = 4200.0, 13.0; run = s0 + v * u; uf, uh = au("h_gun", "fire", 0), au("h_gun", "boom", 0); rc = kick(u, uf)
    tw = 1.9 + (np.pi - 1.9) * ease(u_of(u, .15, uf - .35)); karts, O, S, sc, T = tank(u, run, .05, 1.0, turret=tw, recoil=rc); sh = s0 - 8.0 + v * uh; at = tp(sh, .1, .2); road = {}
    for pid, ds, lat in zip(HIT1, (-.6, .3, -1.5), (-1.30, 1.40, .10)):
        road[pid] = drive(u, pid, s0 - 8.0 + ds + v * u - .8 * ease(u_of(u, uf - .2, uh)), lat + weave(u, pid, .12, .8))
    for pid, vel, spin, rest, lag in ((32, (1.1, 9.0, 6.4), (3.0, 7.0, 2.0), np.pi, 0), (31, (-1.1, 9.0, 7.0), (4.0, -7.0, -2.0), np.pi, .03), (7, (.1, 11.0, 7.4), (-9.0, 13.0, 1.0), np.pi, .02)):
        karts[pid] = _thrown(u, pid, road[pid], uh, at, vel, spin, rest, lag)
    O["bauble"] = P1._shot(u, T, at + [0, 0, .3], uf, uh); w = ease(np.clip((u - uh) / .7, 0, 1)); hold = np.minimum(run, s0 + v * uh) + 5.0 * after(u, uh); e = ease(u_of(u, 0, uf))
    c = tp_arr(hold - 15.3 + 1.2 * e - 1.4 * w, .75 - .6 * e, 1.55 + .1 * w); tgt = tp_arr(hold - 2.0, 0.0, 1.45 + .55 * w)
    return make("h_gun", f, ta, karts, look(c, tgt, 25.0 + 4.0 * e - 5.0 * w), [(uf, .03, .14), (uh, .055, .2)], preset=moon(s0, 22, 17.0, 3.6, 1.3), fill=1.8, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m),
                helmet_yaw={q: .5 * np.sin(9 * u + q) * (u > .5) for q in road})


def two_plan():
    """From the air: two more, side by side, and one ball for both."""
    f, ta, u = shot_frames("h_two"); m = len(u); s0, v = 4260.0, 14.0; run = s0 + v * u; uf, uh = au("h_two", "fire", 1), au("h_two", "boom", 1); rc = kick(u, uf)
    tw = np.pi + .30 * (1 - ease(u_of(u, 0, uf - .08))); karts, O, S, sc, T = tank(u, run, -.9, 1.0, turret=tw + .10, recoil=rc); sh = s0 - 8.4 + v * uh; at = tp(sh, .1, .2); road = {}
    for pid, ds, lat in zip(HIT2, (.2, -.5), (-1.0, 1.25)):
        road[pid] = drive(u, pid, s0 - 8.4 + ds + v * u, lat + .5 * np.sin(4.2 * u) * (u < uh))
    for pid, vel, spin, rest, lag in ((9, (-.1, 9.0, 7.6), (3.0, -13.0, 2.0), np.pi, 0), (15, (-.1, 10.5, 6.8), (4.0, 7.0, -2.0), np.pi, .03)):
        karts[pid] = _thrown(u, pid, road[pid], uh, at, vel, spin, rest, lag)
    O["bauble"] = P1._shot(u, T, at + [0, 0, .3], uf, uh); karts.update(pack(u, run, ((23, 17.5, -2.6), (20, 20.0, 2.6), (6, 25.0, .4)))); w = ease(np.clip((u - uh) / .8, 0, 1)); hold = np.minimum(run, s0 + v * uh) + 7.0 * (1 - np.exp(-after(u, uh) / .9))
    c = tp_arr(hold - 14.2 + .4 * w, 1.9 - .9 * w, 3.9 - 1.2 * w); tgt = tp_arr(hold - 6.4 + .8 * w, 0.0, .8 + .5 * w)
    return make("h_two", f, ta, karts, look(c, tgt, 26.0), [(uf, .014, .12), (uh, .045, .18)], preset=moon(s0, 30, 22.0, 4.4, 1.2), fill=1.4, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={q: .8 * np.sin(8 * u + q) for q in road})


# ============================================================================================ last
def last_plan():
    """Kart 37. Everybody else is somewhere ahead. It trembles."""
    f, ta, u = shot_frames("w_last"); m = len(u); s0, v = 4165.0, 8.0; run = s0 + v * u; b = np.sin(2 * np.pi * 11 * u)
    karts = {HERO: drive(u, HERO, run - .6 * ease(u), .25 + .03 * np.sin(31 * u), air=.014 * np.abs(b), roll=.022 * np.sin(2 * np.pi * 9 * u), spin=.05 * np.sin(3.1 * u))}
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 3.5 - 1.3 * e, -.9 + .5 * e, .95 - .05 * e); tgt = tp_arr(run - .3, .2, .72 + .05 * e)
    return make("w_last", f, ta, karts, look(c, tgt, 25.0), preset=moon(s0, 160, 26.0), fill=2.0, objects=deco(m, "back"), helmet_yaw={HERO: .55 * np.sin(2 * np.pi * 1.05 * u) + .10 * np.sin(2 * np.pi * 10 * u)})


def bear_plan():
    """The stands. One of them gets up, and is much bigger than the others."""
    f, ta, u = shot_frames("w_bear"); m = len(u); up, y1, y2 = au("w_bear", "spot"), au("w_bear", "shout"), au("w_bear", "shout2"); g = ease(u_of(u, up - .10, up + .30)); over = .10 * hump((u - up - .15) / .45)
    O, F, B = stands(m, u, .35 + .65 * u_of(u, y2, y2 + .4)); cup = ease(u_of(u, y1 - .30, y1 - .02)) * (1 - ease(u_of(u, y2 - .10, y2 + .12))); pump = u_of(u, y2 - .1, y2 + .1); hop = .22 * np.abs(np.sin(np.pi * 2.2 * (u - y2))) * pump
    wave = u_of(u, up + .1, up + .3) * (1 - ease(u_of(u, y1 - .35, y1 - .1))); a = 2 * np.pi * 2.4 * u; rest = np.array([.34, .20, .82]); hands = []
    for sg in (1, -1):
        h = np.broadcast_to(rest * [sg, 1, 1], (m, 3)).copy(); h[:, 2] += g * .20; w_ = np.stack([sg * (.42 + .16 * np.sin(a)), .10 + 0 * u, 1.98 + .05 * np.cos(a)], 1); h = blend(h, w_, wave)
        h = blend(h, np.stack([sg * .17 + 0 * u, .43 + 0 * u, 1.64 + 0 * u], 1), cup); q = np.pi * 2.2 * (u - y2) + (0 if sg > 0 else 1.3); h = blend(h, np.stack([sg * .40 + 0 * u, .26 + .1 * np.sin(q), 1.62 + .36 * np.abs(np.sin(q))], 1), pump); hands.append(h)
    hips = .50 + .34 * g + over + hop; look_up = .10 + .12 * cup; O.update(bear(F, hips, hands, (.10 * np.sin(2 * u) * (1 - cup), look_up), say(u, ((y1, y1 + .74), (y2, y2 + 1.32))), lean=.16 * cup + .06 * g, lift=np.maximum(hop - .04, 0)))
    e = ease(u_of(u, up - .25, up + .35)); z = ease(u_of(u, y1 - .2, u[-1])); c = B.at(np.stack([-2.4 + 1.7 * e + .4 * z, -7.0 + 2.9 * e + .7 * z, 2.0 + .3 * e], 1)); tgt = B.at(np.stack([.7 - .7 * e, 1.4 - .8 * e, 3.1 - .10 * e + .20 * z], 1))
    return make("w_bear", f, ta, {}, look(c, tgt, 23.0 + 5.0 * e), [(y1, .010, .3), (y2, .010, .3)], preset=("night", 34.0, sun_rel(heading_at(STAND_S), 90, 0)[1], 3.0, 1.2), fill=.8, objects=O, points={"fan": F.at(np.stack([0 * u, 0 * u, hips + 1.32], 1))})


def boost_plan():
    """Kart 37 hears it, looks up, and stops being afraid."""
    f, ta, u = shot_frames("w_boost"); m = len(u); s0, v = 4180.0, 10.0; ub, ul = au("w_boost", "boosts"), au("w_boost", "launch"); cam = s0 + v * u; tau = after(u, ul); run = cam - 3.5 + .5 * 17.0 * tau ** 2
    on = u_of(u, ub, ub + .12); shiver = (1 - on); buzz = .035 * np.sin(2 * np.pi * 14 * u) * on * (u < ul); wheelie = .42 * ease(u_of(u, ul - .05, ul + .16)) * (1 - ease(u_of(u, ul + .55, ul + .95)))
    k = drive(u, HERO, run, .35 + buzz, pitch=wheelie, air=.045 * on * np.abs(np.sin(2 * np.pi * 11 * u)) + .55 * np.sin(wheelie), roll=.02 * np.sin(2 * np.pi * 9 * u) * shiver)
    e = ease(u_of(u, 0, ul)); by = ease(u_of(u, ul + .35, ul + .75)); c = tp_arr(cam - .4 * e, -.95 + .35 * e, .78 + .12 * e); tgt = blend(tp_arr(run + .1, .3, .78), tp_arr(run + 2.0, .3, 1.0), by)
    return make("w_boost", f, ta, {HERO: k}, look(c, tgt, 25.0 + 2.0 * e - 5.0 * by), [(ub, .022, .25), (ul, .03, .2)], preset=moon(s0, 150, 26.0), fill=2.4, objects=deco(m, "back"), beam_light=np.column_stack([tp_arr(run - .9, .3, .9), 240.0 * on]),
                helmet_yaw={HERO: .25 * np.sin(9 * u) * (u < .3) - 1.05 * ease(u_of(u, .28, .55)) * (1 - ease(u_of(u, ub + .30, ub + .55)))})


# ============================================================================================ from twentieth to third
def _carve(u, times, gaps, lats, end, lead_in=-4.6):
    """Kart 37 in the frame of the others: level with kart i (gaps[i]) at times[i], on the free side of it (lats[i])."""
    rel = path(u, [0, *times, u[-1]], [lead_in, *gaps, end[0]]); lat = path(u, [0, *times, u[-1]], [lats[0] * .2, *lats, end[1]])
    return rel, lat


def four_plan():
    """The camera hangs on its bumper: right, left, right, left."""
    f, ta, u = shot_frames("c_four"); m = len(u); s0, v = 4090.0, 17.0; run = s0 + v * u; T = [au("c_four", "passes", k) for k in range(4)]; gaps, who = (3.0, 9.5, 16.0, 22.5), (11, 35, 13, 12); karts = {}
    lane = (1.25, -1.25, 1.30, -1.25); rel, lat = _carve(u, T, gaps, [-.72 * np.sign(x) * 1.55 for x in lane], (30.5, .1), -5.5); karts[HERO] = drive(u, HERO, run + rel, lat, roll=-.055 * np.gradient(lat, u) / 3)
    for k, pid in enumerate(who):
        scare = np.exp(-after(u, T[k]) / .5) * (u > T[k]); karts[pid] = drive(u, pid, run + gaps[k] + .3 * np.sin(2 * u + pid) - .8 * after(u, T[k]), lane[k] + weave(u, pid, .16, .8) + .55 * np.sign(lane[k]) * hump(after(u, T[k] - .05) / .9), spin=.20 * np.sin(13 * after(u, T[k])) * scare)
    lag = path(u, [0, .5, u[-1]], [4.2, 4.5, 4.9]); cl = np.interp(u - .10, u, lat); c = tp_arr(run + rel - lag, .55 * cl, 1.62 + .10 * np.sin(2 * u)); tgt = tp_arr(run + rel + 3.2, .72 * lat, .72)
    p = make("c_four", f, ta, karts, look(c, tgt, 21.0), [(t, .008, .08) for t in T], preset=moon(s0, 12, 15.0, 3.8, 1.3), fill=1.6, objects=deco(m, "back"), beam_light=np.column_stack([tp_arr(run + rel - 1.0, lat, .9), 140.0 + 0 * u]),
             helmet_yaw={who[k]: -1.3 * np.sign(lane[k]) * -1 * hump((u - T[k] + .15) / .9) for k in range(4)})
    p.cam_rot[:, 2] -= .055 * np.gradient(lat, u) / 3
    return p


def war_plan():
    """The race of the others, from in front: 22 goes round 34; the camera drops back between them; 10 goes inside 17."""
    f, ta, u = shot_frames("c_war"); m = len(u); s0, v = 4110.0, 17.0; run = s0 + v * u; a, b = au("c_war", "war", 0), au("c_war", "war", 1); w = ease(u_of(u, a + .35, b - .15))
    d1 = path(u, [0, a - .5, a, a + .5, u[-1]], [-1.7, -.9, 0, 1.7, 4.0]); d2 = path(u, [0, b - .7, b, b + .45, u[-1]], [-1.8, -1.2, 0, 1.6, 2.6]); sq = hump((u - a + .5) / 1.0); sq2 = hump((u - b + .5) / 1.0); part = 1.1 * w; B = -10.5
    karts = {34: drive(u, 34, run - .5 * d1, .78 + .10 * np.sin(5 * u) + part + .25 * sq, spin=.12 * np.sin(15 * after(u, a)) * kick(u, a, .4)), 22: drive(u, 22, run + .5 * d1, -.78 - part + .22 * sq, roll=.05 * sq),
             17: drive(u, 17, run + B - .5 * d2, -.80 + .08 * np.sin(4 * u) - .2 * sq2, spin=-.12 * np.sin(15 * after(u, b)) * kick(u, b, .4)), 10: drive(u, 10, run + B + .5 * d2, .85 - .25 * sq2, roll=-.05 * sq2),
             **pack(u, run, ((8, 21.0, -1.6), (28, 23.5, 1.4), (36, 27.0, -.4), (27, 30.0, 1.8)))}
    s_c = run + 5.1 - .5 * ease(u_of(u, 0, a)) - 10.4 * w; c = tp_arr(s_c, 1.0 * np.cos(1.5 * u) * (1 - w) - .5 * w, .70 + .55 * hump(w) + .15 * w); tgt = tp_arr(s_c - 5.0, 0.0, .68)
    p = make("c_war", f, ta, karts, look(c, tgt, 25.0), [(a, .02, .12), (b, .02, .12)] + [(k / 2.4, .005, .06) for k in range(10)], preset=moon(s0, 155, 24.0), fill=1.8, objects=deco(m, "back"), helmet_yaw={22: -.8 * hump((u - a + .6) / 1.0), 34: .8 * hump((u - a + .1) / .9), 10: .8 * hump((u - b + .6) / 1.0) * -1, 17: -.8 * hump((u - b + .1) / .9) * -1})
    p.cam_rot[:, 2] += .07 * np.sin(2.0 * u)
    return p


def tilted(w, half=.62):
    """Extra height that keeps the lower wheels on the road when a kart is tipped by the angle w."""
    a = np.abs(w); return half * np.sin(a) + COM * (np.cos(a) - 1)


def two_wheels_plan():
    """There is no room between 36 and 27. There is if you are thin."""
    f, ta, u = shot_frames("c_two"); m = len(u); s0, v = 4310.0, 17.0; run = s0 + v * u; t0, t1, um = au("c_two", "tilt", 0), au("c_two", "tilt", 1), au("c_two", "between")
    tip = 1.02 * ease(u_of(u, t0 - .25, t0 + .35)) * (1 - ease(u_of(u, t1 - .22, t1), "in")); wob = .045 * np.sin(17 * u) * (tip > .5); land = after(u, t1); rel = path(u, [0, t0, um, t1, u[-1]], [-6.6, -4.6, -.1, 3.1, 4.4])
    karts = {HERO: drive(u, HERO, run + rel, -.05 + .05 * np.sin(6 * u), roll=tip + wob, air=tilted(tip + wob) + .07 * hump(land / .20)), 36: drive(u, 36, run + .1 * np.sin(3 * u), -1.12 - .10 * hump((u - um + .3) / .8)), 27: drive(u, 27, run - .35, 1.22 + .10 * hump((u - um + .3) / .8)),
             **pack(u, run, ((8, -13.0, 1.6), (34, 11.5, -1.8), (12, 16.0, 1.2), (13, 20.0, -.6)))}
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 7.0 + .3 * e, .75 - 1.3 * e, .48 + .25 * e); tgt = tp_arr(run + .25 * rel, 0.0, .80)
    p = make("c_two", f, ta, karts, look(c, tgt, 30.0), [(t1, .03, .14)], preset=moon(s0, 150, 24.0), fill=2.0, objects=deco(m, "back"), beam_light=np.column_stack([tp_arr(run + rel - 1.0, 0, .9), 120.0 + 0 * u]),
             helmet_yaw={36: -1.1 * hump((u - um + .35) / 1.0), 27: 1.1 * hump((u - um + .35) / 1.0)})
    return p


BANK = dict(lat=3.3, R=2.5)                       # as in pkc_render/fan_props.py
WALLED = ((28, -2.2, -1.6), (34, 2.4, 1.1), (8, 6.8, -.6), (22, 11.2, 1.2), (10, 15.6, -1.7), (17, 20.0, .8))


def wall_plan():
    """The bank of snow at the edge of the road, taken like the wall of a velodrome, past six karts."""
    f, ta, u = shot_frames("c_wall"); m = len(u); s0, v = 4232.0, 15.0; run = s0 + v * u; a, b = au("c_wall", "wall", 0), au("c_wall", "wall", 1); k = ease(u_of(u, a - .28, a + .30)) * (1 - ease(u_of(u, b - .30, b + .22))); phi = 1.12 * k + .05 * np.sin(5 * u) * k
    rel = path(u, [0, a, b, u[-1]], [-6.0, -4.2, 22.0, 25.5]); flat = 2.6 * ease(u_of(u, 0, a)) + (BANK["lat"] - 2.6) * k; flat = flat * (1 - ease(u_of(u, b + .05, u[-1] + .3))); lat = np.where(phi > 0, flat, flat) + BANK["R"] * np.sin(phi) - COM * np.sin(phi)
    karts = {HERO: drive(u, HERO, run + rel, lat, roll=-phi, air=BANK["R"] * (1 - np.cos(phi)) + COM * (np.cos(phi) - 1) + .015)}
    for pid, g, l_ in WALLED:
        karts[pid] = drive(u, pid, run + g, l_ + weave(u, pid, .15, .7))
    e = ease(u_of(u, a - .3, b)); c = tp_arr(run + rel + 5.8 - .8 * e, .3 - .2 * e, 1.25 + .35 * e); tgt = tp_arr(run + rel - 1.0, .84 * lat - .25 * k, .75 + .40 * k)
    p = make("c_wall", f, ta, karts, look(c, tgt, 21.5), [(a, .012, .1), (b + .2, .025, .14)], preset=moon(s0, 165, 24.0, 4.4, 1.2), fill=2.2, objects={**deco(m, "back"), "bank": obj(m, np.zeros((m, 3)))}, beam_light=np.column_stack([tp_arr(run + rel - 1.0, lat - .5, 1.0), 120.0 + 0 * u]),
             helmet_yaw={pid: -1.3 * hump((u - a - (g + 4.2) / 26.2 * (b - a) + .1) / .9) for pid, g, _ in WALLED})
    p.cam_rot[:, 2] += .16 * k
    return p


def curve_plan():
    """The last corner, everybody sideways. 6 goes inside 45 and 3; then 37 goes inside all of them."""
    f, ta, u = shot_frames("c_curve"); m = len(u); s0, v = 4768.0, 16.0; run = s0 + v * u; a, b = au("c_curve", "dive", 0), au("c_curve", "dive", 1); sl = .52 + .08 * np.sin(5 * u)
    n6 = path(u, [0, a - .55, a, a + .35, u[-1]], [-3.4, -2.6, -.2, 1.9, 2.5]); me = path(u, [0, a + .2, b, u[-1]], [-9.5, -5.2, .9, 4.6]); up = 0 * u
    karts = {45: drive(u, 45, run + .5 + .2 * np.sin(3 * u), -1.9 + .12 * np.sin(4 * u), spin=-sl), 3: drive(u, 3, run + 1.0 - .2 * np.sin(3 * u), -.15 + .12 * np.sin(4 * u + 2), spin=-sl - .05), 6: drive(u, 6, run + n6, 1.45 + .1 * np.sin(5 * u) - .15 * ease(u_of(u, a, b)), spin=-sl - .08),
             HERO: drive(u, HERO, run + me, 2.95 - .5 * ease(u_of(u, b, u[-1])), spin=-sl - .16, roll=.04 + up)}
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 7.8 - .1 * e, .4 + 1.0 * e, .85 + .45 * e); tgt = tp_arr(run - .2, .55 + 1.15 * e, .55)
    p = make("c_curve", f, ta, karts, look(c, tgt, 26.0), [(k / 3.0, .006, .07) for k in range(9)], preset=moon(4800.0, 155, 24.0, 4.6, 1.25), fill=2.0, objects={}, beam_light=np.column_stack([tp_arr(run + me - 1.0, 2.9, .9), 120.0 + 0 * u]))
    p.cam_rot[:, 2] += .12 * np.cos(1.7 * u)
    return p


# ============================================================================================ the tank
def face_plan():
    """Between the last two, and then there is nobody left but the tank. It turns round to look."""
    f, ta, u = shot_frames("f_face"); m = len(u); s0, v = 4120.0, 15.0; run = s0 + v * u; ut = au("f_face", "through"); w = ease(u_of(u, ut + .15, u[-1])); rel = path(u, [0, ut, ut + .7, u[-1]], [-4.0, 0, 3.4, 4.0])
    gap = 17.0 - 4.4 * w; tw = np.pi * ease(u_of(u, ut + .15, u[-1] - .55)); karts, O, S, sc, T = tank(u, run + 3.4 + gap, 0.0, 1.0, turret=tw)
    karts.update({HERO: drive(u, HERO, run + rel, .02 * np.sin(20 * u)), 23: drive(u, 23, run + .15 * np.sin(2 * u) - .5 * w, -1.45 - .15 * hump((u - ut + .3) / .7)), 20: drive(u, 20, run - .4 - .5 * w, 1.50 + .15 * hump((u - ut + .3) / .7))})
    c = tp_arr(run + rel - 4.6 + 1.3 * w, .50 * w, 1.50 - .12 * w); tgt = blend(tp_arr(run + rel + 3.0, 0.0, .9), T.at((0, 0, .1)), .85 * w)
    return make("f_face", f, ta, karts, look(c, tgt, 22.0 + 15.0 * w), [(u[-1] - .5, .012, .2)], preset=moon(s0, 14, 17.0, 3.8, 1.3), fill=1.8, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={23: -1.2 * hump((u - ut + .2) / .8), 20: 1.2 * hump((u - ut + .2) / .8)})


def left_plan():
    """The first ball, seen from behind kart 37: it swerves, the ball goes by."""
    f, ta, u = shot_frames("f_left"); m = len(u); s0, v = 4190.0, 15.0; run = s0 + v * u; uf, un = au("f_left", "fire", 2), au("f_left", "near", 0); sw = ease(u_of(u, uf + .06, un + .02)); lat = -.45 + 1.95 * sw - .7 * ease(u_of(u, un + .2, u[-1] + .2))
    karts, O, S, sc, T = tank(u, run + 12.5, -.3, 1.0, turret=np.pi + .02, recoil=kick(u, uf)); O["bauble"], w = ball(u, T, tp_arr(run, -.42, .62), uf, un, 1.5)
    karts[HERO] = drive(u, HERO, run, lat, roll=-.20 * hump((u - uf) / (un - uf + .25)), spin=.12 * np.sin(9 * after(u, un)) * kick(u, un, .3))
    c = tp_arr(run - 4.3, .35 + .35 * sw, 1.40); tgt = tp_arr(run + 4.0, -.05 + .25 * sw, .95)
    return make("f_left", f, ta, karts, look(c, tgt, 24.0), [(uf, .014, .12), (un + .07, .035, .16)], preset=moon(s0, 14, 17.0, 3.8, 1.3), fill=1.8, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={HERO: .9 * hump((u - un + .1) / .5)})


def hair_plan():
    """The second one, seen from the front bumper: it goes past the helmet, close enough to read the label."""
    f, ta, u = shot_frames("f_hair"); m = len(u); s0, v = 4235.0, 15.0; run = s0 + v * u; uf, un = au("f_hair", "fire", 3), au("f_hair", "near", 1); d = ease(u_of(u, uf + .10, un)); back = ease(u_of(u, un + .25, u[-1])); lat = .45 - 1.02 * d + .5 * back
    karts, O, S, sc, T = tank(u, run + 13.0, .35, 1.0, turret=np.pi, recoil=kick(u, uf)); O["bauble"], w = ball(u, T, tp_arr(run - .15, .30, 1.04), uf, un, 1.75)
    karts[HERO] = drive(u, HERO, run, lat, roll=-.30 * d * (1 - back), air=tilted(.30 * d * (1 - back), .5) * .8); karts.update(pack(u, run, ((23, 15.0, -1.8), (20, 17.5, 1.9))))
    e = ease(u_of(u, 0, un)); c = tp_arr(run + 3.0 - .35 * e, -1.05 + .15 * e, .98 + .10 * e); tgt = tp_arr(run - .3, .05, .84)
    p = make("f_hair", f, ta, karts, look(c, tgt, 26.0), [(uf, .008, .1), (un + .12, .035, .18)], preset=moon(s0, 150, 24.0), fill=2.4, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={HERO: -.9 * ease(u_of(u, un - .10, un + .10)) * (1 - back)})
    return p


def under_plan():
    """The third is low. So the wheels on that side are not there."""
    f, ta, u = shot_frames("f_under"); m = len(u); s0, v = 4285.0, 15.0; run = s0 + v * u; uf, un = au("f_under", "fire", 4), au("f_under", "near", 2); tip = 1.0 * ease(u_of(u, uf + .02, un - .05)) * (1 - ease(u_of(u, un + .28, un + .62), "in")); hit = after(u, un + .62)
    karts, O, S, sc, T = tank(u, run + 13.0, .1, 1.0, turret=np.pi, recoil=kick(u, uf)); lat = .35 + .35 * ease(u_of(u, uf, un)); O["bauble"], w = ball(u, T, tp_arr(run + .1, -.22, .30), uf, un, 1.8)
    karts[HERO] = drive(u, HERO, run, lat, roll=tip, air=tilted(tip) + .08 * hump(hit / .2), spin=.10 * np.sin(14 * hit) * np.exp(-hit / .3)); karts.update(pack(u, run, ((23, 12.0, 1.8), (20, 14.5, -1.9))))
    e = ease(u_of(u, 0, un)); c = tp_arr(run + 4.0 - .5 * e, -1.75 + .25 * e, .42); tgt = tp_arr(run - .1, .15, .80 - .10 * e)
    return make("f_under", f, ta, karts, look(c, tgt, 25.0), [(uf, .008, .1), (un + .13, .035, .18), (un + .62, .02, .12)], preset=moon(s0, 160, 24.0), fill=2.4, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={HERO: .5 * np.sin(5 * u)})


FLY = dict(up=8.6, v=20.5)                         # how kart 37 leaves the ground


def hit_plan():
    """The fourth, over the gunner's shoulder. Three karts, one ball between them."""
    f, ta, u = shot_frames("f_hit"); m = len(u); s0, v = 4330.0, 14.0; run = s0 + v * u; uf, uh = au("f_hit", "fire", 5), au("f_hit", "boom", 5); sh = s0 - 8.2 + v * uh; at = tp(sh - .9, .15, .2); road = {}
    karts, O, S, sc, T = tank(u, run, 0.0, 1.0, turret=np.pi + .16 * np.sin(5.5 * u) * (1 - ease(u_of(u, .4, uf - .1))), recoil=kick(u, uf))
    for pid, ds, lat in ((HERO, .5, .15), (23, -.9, -1.7), (20, -1.1, 1.85)):
        road[pid] = drive(u, pid, s0 - 8.2 + ds + v * u, lat + weave(u, pid, .25, 1.1) * (1 - ease(u_of(u, uf - .3, uh))))
    karts[23] = _thrown(u, 23, road[23], uh, at, (.7, 9.0, 6.6), (3.0, 7.0, 2.0)); karts[20] = _thrown(u, 20, road[20], uh, at, (-.7, 9.5, 7.4), (4.0, -13.0, -2.0), lag=.03)
    i = int(np.argmin(np.abs(u - uh))); t = after(u, uh); p = road[HERO][i, :3] + (heading_at(s0) * FLY["v"])[None] * t[:, None]; r = rows_at(u, HERO, p, np.full(m, road[HERO][i, 3]), run, air=FLY["up"] * t - 4.9 * t * t, pitch=.55 * (1 - np.exp(-t / .2)), roll=.35 * np.sin(5 * t), buzz=False); karts[HERO] = splice(road[HERO], r, u > uh)
    w = ease(np.clip((u - uh) / .7, 0, 1)); c = tp_arr(run + 2.9, 1.95 - .3 * w, 3.75 + .1 * w); tgt = tp_arr(run - 7.5 + .5 * w, -.1, .7 + 1.0 * w); near = ease(u_of(u, uh, uh + .16)) * (1 - ease(u_of(u, uh + .26, uh + .70)))      # the lens closes in for the freeze
    return make("f_hit", f, ta, karts, look(c, tgt, 24.0 + 13.0 * near), [(uf, .025, .14), (uh, .055, .2)], preset=moon(s0, 160, 22.0, 4.6, 1.25), fill=1.5, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={q: .6 * np.sin(8 * u + q) for q in (23, 20)})


def moon_plan():
    """Slow. From the ditch: the tank below, kart 37 above it, the whole moon behind."""
    f, ta, u = shot_frames("f_moon"); m = len(u); s0, v = 4160.0, 13.0; run = s0 + v * u; uo, end = au("f_moon", "over"), u[-1]; x = (u - uo) / end; rel = 11.5 * x + .5; h = 4.35 - 5.2 * x ** 2
    karts, O, S, sc, T = tank(u, run, .3, 1.0, turret=np.pi * (1 - ease(u_of(u, uo - .55, uo + .75))))
    P = tp_arr(run + rel, .3); H = track_frame(run)[1]; yaw = yaw_from_heading(H[:, 0], H[:, 1]); karts[HERO] = rows_at(u, HERO, P, yaw, run, air=h, pitch=.42 - .62 * u_of(u, 0, end), roll=.16 * np.sin(2.4 * u), spin=.22 * np.sin(1.9 * u + .4), buzz=False)
    e = ease(u_of(u, 0, end)); c = tp_arr(run + 1.6 - 1.2 * e, -6.6 + .5 * e, .75 + .10 * e); tgt = tp_arr(run + .15 + .35 * rel * .6, .3, 3.15 - .1 * e)
    # the moon stands exactly where the camera meets the kart over the tank
    i = int(np.argmin(np.abs(u - uo))); d = karts[HERO][i, :3] + [0, 0, h[i] + .3] - c[i]; el = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
    pre = ("night", el, math.degrees(math.atan2(d[1], d[0])), 3.4, 1.35)
    return make("f_moon", f, ta, karts, look(c, tgt, 23.0), preset=pre, sky={"sun_disc": {"color": "#FFF4DC", "radius_deg": 15.0, "halo": "#D0D0F0", "halo_deg": 16.2}, "sun_glow": {"color": "#7A78C8", "sigma_deg": 24.0, "strength": 0.6}}, fill=1.5, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc,
                hide_parts=no_wheels(m), helmet_yaw={HERO: 1.2 * hump((u - uo + .55) / 1.2)}, beam_light=np.column_stack([P + np.stack([0 * u, 0 * u, h + .1], 1) - H * 1.1, 90.0 + 0 * u]))


def land_plan():
    """Down on four wheels in front of the tank, which has nothing left to say."""
    f, ta, u = shot_frames("f_land"); m = len(u); s0, v = 4100.0, 15.0; run = s0 + v * u; ul, uc = au("f_land", "land"), au("f_land", "click"); t = u - ul; fall = np.where(t < 0, -t * 7.5 - 4.9 * t * t * 0, 0); hop = bounce(after(u, ul), .30, .32, 3, .35) * (u >= ul)
    karts, O, S, sc, T = tank(u, run - 7.4, -.35, 1.0, turret=.04 * np.sin(9 * u), recoil=.25 * kick(u, uc, .06)); karts[HERO] = drive(u, HERO, run + 1.2 * ease(u_of(u, ul, u[-1])), .55 + .25 * np.sin(4 * after(u, ul)), air=fall + hop, pitch=-.16 * (t < 0) + .10 * np.sin(20 * after(u, ul)) * np.exp(-after(u, ul) / .15), spin=.22 * np.sin(8 * after(u, ul)) * np.exp(-after(u, ul) / .4))
    i = int(np.argmin(np.abs(u - uc))); a = T.at((0, 2.75, .30)); q = after(u, uc); g = track_frame(run)[0][:, 2] + .30; p = a + np.stack([0 * u, 0 * u, -4.9 * q ** 2], 1); p[:, 2] = np.maximum(p[:, 2], g) + bounce(after(q, .55), .28, .22, 2, .4) * (q > .55); assert i
    O["bauble"] = obj(m, p, (4 * q, 0, 0), 1.5, u >= uc); e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 5.0 - .3 * e, -.9 + .5 * e, .75 + .25 * e); tgt = tp_arr(run - 1.0, .05, 1.15)
    return make("f_land", f, ta, karts, look(c, tgt, 25.0), [(ul, .05, .16)], preset=moon(s0, 155, 22.0, 4.6, 1.25), fill=2.2, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={HERO: .9 * hump((u - uc - .05) / .6)})


def line_plan():
    """The line. Then, from the same place, the tank."""
    f, ta, u = shot_frames("f_line"); m = len(u); ux, ut = au("f_line", "cross"), au("f_line", "cross_tank"); v = 12.0; s = LAP + v * (u - ux) - .95; run = LAP + v * (u - ut) - 2.2; lt = 1.75; karts, O, S, sc, T = tank(u, run, lt, 1.0, turret=.35 * np.sin(3 * u))
    karts[HERO] = drive(u, HERO, s, -.05 - .25 * np.sin(2 * after(u, ux)), pitch=.24 * hump((u - ux + .1) / 1.0), air=.24 * .5 * hump((u - ux + .1) / 1.0)); karts.update(pack(u, run, ((6, 10.0, .2), (3, 13.0, 2.6), (45, 15.5, 1.0), (17, 19.0, 2.8), (10, 22.0, .2), (22, 25.0, 1.6)), .2, .6))
    O["finish"] = obj(m, tp_arr(np.full(m, LAP)), (0, 0, float(yaw_from_heading(*heading_at(LAP)[:2]))), 1.0); w = ease(u_of(u, ux + .15, ux + .75)); e = ease(u_of(u, 0, ux))
    c = tp_arr(LAP + 7.0 - 2.0 * e + 1.8 * w, -1.75 - .7 * w, .95 + .5 * w); tgt = blend(tp_arr(np.minimum(s, LAP + .8), .15, 1.75 - .35 * e), tp_arr(np.minimum(run + 2.0, LAP + 1.0), .7, 1.6), w)
    return make("f_line", f, ta, karts, look(c, tgt, 33.0 - 10.0 * e), [(ux, .02, .2), (ut, .02, .25)], preset=moon(LAP - 60, 178, 15.0, 4.2, 1.35), sky={"sun_disc": {"color": "#FFF4DC", "radius_deg": 6.5, "halo": "#D0D0F0", "halo_deg": 7.4}}, fill=1.8, objects={**deco(m, "grid"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={HERO: .5 * np.sin(8 * u) * (u > ux)})


def end_plan():
    """The stands again. Nobody is sitting."""
    f, ta, u = shot_frames("b_end"); m = len(u); y = au("b_end", "proud"); O, F, B = stands(m, u, 1.0 + 0 * u); j = np.pi * 2.0 * u; hop = .30 * np.abs(np.sin(j)); hands = []
    for sg in (1, -1):
        up = np.stack([sg * (.36 + .10 * np.sin(2 * j)), .10 + 0 * u, 1.92 + hop + .08 * np.cos(2 * j)], 1); chest = np.stack([sg * .10 + 0 * u, .30 + .05 * np.abs(np.sin(2 * j)), 1.22 + hop], 1); k = ease(u_of(u, y + 1.9, y + 2.2)) * (sg < 0); hands.append(blend(up, chest, k * 1.0 + 0 * u))
    O.update(bear(F, .82 + hop, hands, (.28 * np.sin(j), .14), say(u, ((y, y + 1.5), (y + 2.2, y + 3.2)), 5.0), lean=.05 * np.sin(j), lift=np.maximum(hop - .05, 0)))
    e = ease(u_of(u, 0, u[-1])); c = B.at(np.stack([.9 - .7 * e, -4.0 + .6 * e, 2.3 + .1 * e], 1)); tgt = B.at(np.stack([.10 - .1 * e, .6 + 0 * u, 2.95 + 0 * u], 1))
    return make("b_end", f, ta, {}, look(c, tgt, 27.0), preset=("night", 34.0, sun_rel(heading_at(STAND_S), 90, 0)[1], 3.0, 1.2), fill=.8, objects=O, points={"fan": F.at(np.stack([0 * u, 0 * u, 2.18 + hop], 1))})


def standing():
    """This part's 25 as [(kart, place or None)]: the winner, the brothers, the order drawn by lot, then the last one out first."""
    run = [HERO, DRIVER, GUNNER, *CFG["order"]]; return [(p, i + 1) for i, p in enumerate(run)] + [(p, None) for p in (*FLIPPED, *HIT2, *reversed(HIT1))]


# ======================================================================================== particles
CHIP = dict(size=(.05, .09, .02, .04), life=(.4, 1.0), drag=1.0, grav=7.0, alpha=1.0)


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]
    A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); O = p.props.get("objects", {}); at = lambda t: int(np.argmin(np.abs(p.t - t)))        # noqa: E731

    def muzzle(k, v=14.0):
        t = A("fire", k); c = O["cannon"][at(t)]; F = Frame(c[None, :3], rot(*c[None, 3:6].T)); q = F.at((0, 2.9, .30))[0]; d = F.R[0][:, 1]; w = heading_at(4200.0) * v
        return [_burst(rng, q, w + d * 6, t, 40, "flame", (1, 5), (.20, .42, .06, .14), (.15, .35), drag=3.0, alpha=1.0), _burst(rng, q, w * .9 + d * 3, t, 12, "smoke", (1, 4), (.2, .35, .7, 1.3), (.5, 1.1), drag=2.0, alpha=.9), _burst(rng, q, w + d * 8, t, 50, "spark", (2, 8), **SPARK)]

    def boom(k, who, v=8.0, size=1.25):
        t = A("boom", k); q = np.mean([p.karts[x][at(t), :3] for x in who], 0) + [0, 0, .5]; w = heading_at(4200.0) * v
        return explosion(rng, q, w, t, size) + [_burst(rng, q, w, t, 40, "boost", (3, 9), **CHIP), _burst(rng, q, w, t, 40, "gold", (3, 9), **CHIP)]
    if n in ("h_gun", "h_two", "f_hit"):
        k, who = {"h_gun": (0, HIT1), "h_two": (1, HIT2), "f_hit": (5, (HERO, *FLIPPED))}[n]; out += muzzle(k) + boom(k, who)
        for pid in who:
            out.append(_trail(p, pid, (0, -.4, .3), rng, 60, "smoke", A("boom", k), end, size=(.12, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8, back=.4))
        for pid in who:
            out += _smoke(p, pid, rng, t0, A("boom", k), 10)
    elif n == "w_bear":
        q = p.props["points"]["fan"]; t = A("spot"); out += [_burst(rng, q[at(t + .2)] - [0, 0, .5], [0, 0, 1], t + .1, 40, "gold", (1, 4), **CHIP)]
        for t in np.arange(A("shout2"), end, .3):
            out += _confetti(rng, q[at(t)] + [0, 0, .8], np.zeros(3), t, 5, 1.6)
    elif n == "w_boost":
        out += _nitro(p, HERO, rng, A("boosts"), end, 1.0) + _smoke(p, HERO, rng, A("boosts") - .1, end, 70); i = at(A("boosts")); out.append(_burst(rng, p.karts[HERO][i, :3] + [0, 0, .5], fx.kart_velocity(p.karts[HERO], i), A("boosts"), 70, "boost", (2, 7), **CHIP))
    elif n in ("c_four", "c_two", "c_wall", "c_curve", "c_war"):
        if HERO in p.karts:
            out += _nitro(p, HERO, rng, t0, end, .8)
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 50 if n == "c_curve" else 9)
        if n == "c_four":
            for k, pid in enumerate((11, 35, 13, 12)):
                a, v = _at(p, pid, A("passes", k)); b, _ = _at(p, HERO, A("passes", k)); out.append(_burst(rng, (a + b) / 2, v * .95, A("passes", k), 50, "spark", (2, 8), **SPARK))
        elif n == "c_war":
            for t, x, y in ((A("war", 0), 22, 34), (A("war", 0) - .35, 22, 34), (A("war", 1), 10, 17), (A("war", 1) - .3, 10, 17)):
                a, v = _at(p, x, t); b, _ = _at(p, y, t); out.append(_burst(rng, (a + b) / 2, v * .95, t, 90, "spark", (2, 9), **SPARK))
        elif n == "c_two":
            for t in np.arange(A("tilt", 0), A("tilt", 1), .05):                                       # what the lower side scrapes off the road
                a, v = _at(p, HERO, t, (.45, -.1, -.1)); out.append(_burst(rng, a * [1, 1, 0] + [0, 0, p.karts[HERO][at(t), 2] + .06], v * .8, t, 9, "spark", (1, 5), **SPARK))
            a, v = _at(p, HERO, A("tilt", 1)); out.append(_burst(rng, a, v * .8, A("tilt", 1), 60, "spark", (2, 8), **SPARK))
        elif n == "c_wall":
            for i in range(0, len(p.t), 2):
                if A("wall", 0) - .1 < p.t[i] < A("wall", 1) + .1:
                    q = p.karts[HERO][i]; out.append(fx.spawn(rng, 7, q[:3] + [0, 0, q[4] + .15] - heading_at(4270.0) * .9, fx.kart_velocity(p.karts[HERO], i) * .45 + [0, 0, 1.6], p.t[i], (.5, 1.1), (.05, .12, .08, .2), "snow", drag=1.6, grav=4.0, alpha=1.0, spread=.25, vspread=(1.3, 1.3, .9)))
    elif n == "f_face":
        out += _nitro(p, HERO, rng, t0, end, .7) + _smoke(p, HERO, rng, t0, end, 8)
    elif n in ("f_left", "f_hair", "f_under"):
        k = ("f_left", "f_hair", "f_under").index(n); t = A("near", k) + (.09, .12, .13)[k]; b = O["bauble"]; vis = np.flatnonzero(b[:, 7] > .5); i = vis[-1]; out += muzzle(k + 2, 15.0) + _smoke(p, HERO, rng, t0, end, 26)
        q = b[i, :3].copy(); q[2] = p.karts[HERO][i, 2] + .5; out += explosion(rng, q, heading_at(4200.0) * 6.0, max(t, p.t[i]), 1.1)
        for j in vis[::2]:                                                                             # a little smoke and glitter behind the ball
            out += [fx.spawn(rng, 2, b[j, :3], heading_at(4200.0) * 13, p.t[j], (.25, .5), (.06, .10, .16, .28), "smoke", drag=1.0, alpha=.7, spread=.05, vspread=(.3, .3, .3)), fx.spawn(rng, 2, b[j, :3], heading_at(4200.0) * 13, p.t[j], (.2, .5), (.02, .04, .01, .02), "gold", drag=.8, grav=1.0, alpha=1.0, spread=.12, vspread=(.6, .6, .6))]
        if n == "f_hair":
            a, v = _at(p, HERO, A("near", 1), (.30, 0, 1.0)); out.append(_burst(rng, a, v, A("near", 1), 40, "spark", (1, 5), **SPARK))
    elif n == "f_moon":
        for i in np.flatnonzero(p.t > t0):
            q = p.karts[HERO][i]; out += [fx.spawn(rng, 2, q[:3] + [0, 0, q[4] + .25] - heading_at(4160.0) * .9, fx.kart_velocity(p.karts[HERO], i) * .75, p.t[i], (.5, 1.2), (.03, .06, .015, .03), "gold", drag=.6, grav=1.2, alpha=1.0, spread=.18, vspread=(.5, .5, .5)),
                                         fx.spawn(rng, 1, q[:3] + [0, 0, q[4] + .25] - heading_at(4160.0) * .9, fx.kart_velocity(p.karts[HERO], i) * .8, p.t[i], (.4, .8), (.10, .16, .3, .5), "smoke", drag=1.0, alpha=.6, spread=.1, vspread=(.3, .3, .3))]
    elif n == "f_land":
        t = A("land"); i = at(t); q = p.karts[HERO][i, :3]; v = fx.kart_velocity(p.karts[HERO], i); out += [_burst(rng, q + [0, 0, .1], v * .85, t, 130, "spark", (3, 11), **SPARK), _burst(rng, q + [0, 0, .1], v * .85, t, 40, "gold", (2, 7), **CHIP), _burst(rng, q, v * .7, t, 26, "dust", (2, 6), (.2, .4, .8, 1.5), (.4, .9), drag=2.4, alpha=.85)]
        out += _smoke(p, HERO, rng, t, end, 60); c = A("click"); b = O["bauble"][at(c + .02), :3]; out.append(_burst(rng, b, v, c, 9, "smoke", (.3, 1.4), (.08, .14, .25, .4), (.4, .8), drag=1.2, alpha=.8))
    elif n == "f_line":
        out += _nitro(p, HERO, rng, t0, end, .8) + _smoke(p, HERO, rng, t0, end, 30)
        for t, k in ((A("cross"), 70), (A("cross") + .15, 50), (A("cross_tank"), 50)):
            for l_ in (-3.0, 0.0, 3.0):
                out += _confetti(rng, tp(LAP + .8, l_, 4.2), np.array([0, 0, .5]), t, k // 3, 1.4)
    elif n == "b_end":
        q = p.props["points"]["fan"]
        for t in np.arange(t0 - 1.0, end, .12):
            out += _confetti(rng, q[at(t)] + [rng.uniform(-2.5, 2.5), rng.uniform(-2, 1), 1.4], np.zeros(3), t, 7, 1.4)
    return fx.Particles.concat(out) if out else None


PLANS = {"h_gun": gun_plan, "h_two": two_plan, "w_last": last_plan, "w_bear": bear_plan, "w_boost": boost_plan, "c_four": four_plan, "c_war": war_plan, "c_two": two_wheels_plan, "c_wall": wall_plan, "c_curve": curve_plan,
         "f_face": face_plan, "f_left": left_plan, "f_hair": hair_plan, "f_under": under_plan, "f_hit": hit_plan, "f_moon": moon_plan, "f_land": land_plan, "f_line": line_plan, "b_end": end_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
