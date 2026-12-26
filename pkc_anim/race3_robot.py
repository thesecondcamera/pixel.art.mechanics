"""Plans of the reel "Race 3, part 1", second script (config/race3_robot.yaml): one story, one cause after the other.

The grid and the engine of the first; the start; the last one gets four friends' boosts, turns into a war robot (pkc_anim.robot)
and hunts everybody: under its feet, thrown, over a road that breaks up on lava, with a rocket; the two brothers in front turn
round and become a tank. Clock and helpers as in race3_part1.
"""
from __future__ import annotations
import json
import math
import os

import numpy as np

from pkc_anim import fx, robot
from pkc_anim.formation import _at, _burst, _trail, drive, everywhere, heading_at, hump, obj, rows_at, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion, splice, tumbling
from pkc_anim.race1_part2 import _yaml, path, smooth
from pkc_anim.race2_part1 import Frame, euler, on_track, rot
from pkc_anim.race3_part1 import after, kick, laps, points, sunset, tp_arr
from pkc_anim.robot import KART_K, bone, gait, pose, unfold, wear
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, track_frame
from pkc_anim.story import u_of
from pkc_look import garage

N = 59


# ------------------------------------------------------------------------------------------- config
def load_cfg():
    cfg = _yaml("config/race3_robot.yaml", {}); gp = os.path.join(ROOT, cfg["grid"]); G = cfg["groups"]
    if os.path.exists(gp):
        cfg["drivers"] = garage.use(cfg["grid"])
        with open(os.path.join(ROOT, cfg["times"])) as f:
            times = json.load(f)["times"]
    else:                                                 # a fresh clone, tests: example names, plain karts, made-up laps
        cols = ("red", "blue", "yellow", "green", "orange", "purple", "cyan", "pink"); out = {k for g in G.values() for k in g}
        cfg["drivers"] = garage.use({"drivers": [dict(kart=i, name=f"example-{i}", color=cols[i % 8]) for i in range(1, N + 1)]}); times = [dict(name=f"example-{k}", ms=80000 + k) for k in range(1, N + 1) if k not in out]
    cfg["friends"] = _yaml(cfg["boosts"], {cfg["hero"]: [f"friend-{i}" for i in range(1, 5)]}); cfg["points"] = points(cfg["drivers"], times, cfg["friends"])
    cfg["laps"] = laps(cfg["drivers"], times); nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, N + 1)}; names["nbrothers"] = nick.get("brothers", "two"); names["hero"] = names[f"n{cfg['hero']}"]
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names); ln["path"] = os.path.join(d, ln["id"] + ".wav")
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
    ev = cfg["events"]; out = {}; s1, s2 = ev["slam"]
    for g, e in (("stomp", ev["stomp"]), ("thrown", [*ev["land"], s1, s2]), ("hit", [s1 + .06, s1 + .50, s2 + .06, s2 + .45]), ("pool", ev["sink"]), ("tilt", ev["slide"]), ("jump", ev["splash"]), ("rope", [ev["yank"]]), ("rocket", [ev["boom"]] * 3), ("tank", ev["booms"])):
        out |= dict(zip(G[g], e))
    cfg["out_at"] = out; cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
    return cfg


CFG = load_cfg()
EV, OUT_AT, DRIVERS, POINTS, G = CFG["events"], CFG["out_at"], CFG["drivers"], CFG["points"], CFG["groups"]
HERO, LAPS, COWBOY, GUN, DRV = CFG["hero"], CFG["laps"], CFG["cowboy"], CFG["gunner"], CFG["driver"]
LEFT = sorted((k for k in DRIVERS if k not in OUT_AT), key=lambda k: (-POINTS[k], k))          # the classification: the points are the advantage
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = []
CLOCK = [tuple(x) for x in CFG["slow"]]
LOOKS = {p: garage.ENTRIES[DRIVERS[p][1]] for p in DRIVERS}


def paints():
    """The garage looks as the site gives them (the robot wears the hero's)."""
    gp = os.path.join(ROOT, CFG["grid"])
    if not os.path.exists(gp):
        return {}
    with open(gp) as f:
        return {d["kart"]: d.get("look") or {} for d in json.load(f)["drivers"]}


PAINT = paints(); suit = lambda k: (PAINT.get(k, {}).get("base") or LOOKS[k]["hex"], PAINT.get(k, {}).get("helmet") or "#F4F4FF")            # noqa: E731
# the road that breaks up: rows of three slabs from ROW0 on
ROW0, ROWS, SL, SW = 4204.0, 17, 7.9, 3.72
COLS = (-3.78, 0.0, 3.78)
SLABS = [f"sl{r}_{c}" for r in range(ROWS) for c in range(3)]
CRACKS = [f"cr{i}" for i in range(9)]
ENG = ["eng_block", "eng_crank", *(f"eng_{n}{i}" for n in ("top", "rod", "bang") for i in range(4))]
PROPS = {**robot.props(PAINT.get(HERO, {})), "eng_block": ("engine_block",), "eng_crank": ("crank",), **{f"eng_top{i}": ("piston_top",) for i in range(4)}, **{f"eng_rod{i}": ("con_rod",) for i in range(4)}, **{f"eng_bang{i}": ("bang",) for i in range(4)},
         "gantry": ("gantry",), **{f"lamp{i}": ("lamp", i) for i in range(5)}, "dress": ("dress", 4060.0, 4480.0), "dress0": ("dress", LAP - 120.0, LAP + 96.0),
         "lava": ("lava", ROW0 - 6.0, ROW0 + 8.0 * ROWS + 2.0), **{f"sl{r}_{c}": ("slab", SL, SW, 100 + 3 * r + c, (-1, 0, 1)[c]) for r in range(ROWS) for c in range(3)}, "tilter": ("slab", 17.0, 10.6, 77, 0, 1.6), "ramp": ("slab", 9.0, 10.4, 78, 0, 1.4), "far": ("slab", 26.0, 10.6, 79, 0, 1.4),
         **{n: ("crack", 40 + i) for i, n in enumerate(CRACKS)}, **{f"spike{i}": ("spike", 60 + i, 4.0 + 1.1 * (i % 3)) for i in range(8)},
         "rope": ("cord", 22, .035), "noose": ("cord", 18, .035, True), "arm17": ("cord", 4, .058, False, "#4A4C8C"), "hat": ("hat",), **{f"fly31_{k}": ("thrown_driver", f"fall{k}", *suit(G["rope"][0])) for k in range(8)},
         "rocket": ("rocket",), "shell": ("shell",), "hull": ("tank_hull",), "tread_l": ("tread", -1), "tread_r": ("tread", 1), "cannon": ("cannon",), "glow": ("glow_lamp", "#FF7A2A"), "glow2": ("glow_lamp", "#FFD070")}


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t.copy()
    for a, b, v in CLOCK:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    if name == "e_face":
        k = t < EV["standing"] + .10; f, t = f[k], t[k]                                    # the standings cover the rest
    ta = act(t); return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


# the sky follows the story: gold at the start, embers once the ground opens
EMBER = {"stops": [[-5, "#C0483A"], [0, "#FF8A3C"], [3, "#F2603C"], [8, "#C23E4E"], [16, "#A83A52"], [30, "#6E2C54"], [55, "#38204E"], [90, "#181A44"]], "stops_away": [[-5, "#6E3A54"], [0, "#B4585A"], [3, "#9A4660"], [8, "#74386A"], [16, "#642E58"], [30, "#4A2656"], [55, "#2E2050"], [90, "#181A44"]]}
MOOD = {"y": .45, "r": .6, "l": 1.0, "c": .8, "m": .8, "t": .8, "e": .9}


def _mix(a, b, w):
    p, q = ([int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in (a, b)); return "#" + "".join(f"{int(round(m + (n - m) * w)):02X}" for m, n in zip(p, q))


GOLDEN = {"stops": [[-5, "#E8A27A"], [0, "#FFC48A"], [3, "#FFB07E"], [8, "#F59A78"], [16, "#C77A98"], [30, "#7A66B0"], [55, "#3E3F92"], [90, "#22266A"]], "stops_away": [[-5, "#A88AA8"], [0, "#E2A6A6"], [3, "#D497A8"], [8, "#B487AE"], [16, "#8A78B4"], [30, "#5E62A8"], [55, "#3E4290"], [90, "#22266A"]]}


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, bank=None, objects=None, **props):
    r = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name))); w = MOOD.get(name[0], 0.0); m = len(f)
    if bank is not None:
        r[:, 2] += bank
    O = {("dress0" if name[0] == "g" and name in ("g_grid", "g_engine", "g_flame", "g_go") else "dress"): obj(m, np.zeros((m, 3))), **(objects or {})}
    lo = {"sky": {k: [[e, _mix(a, b, w)] for (e, a), (_, b) in zip(GOLDEN[k], EMBER[k])] for k in GOLDEN}} if w else None
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, r, preset=preset, props=dict(objects=O, **props), look_overrides=lo)


def pack(u, run, who, v=.22, hz=.6):
    """who: (kart, metres behind, lat)."""
    return {pid: drive(u, pid, run - gap + .5 * np.sin(1.3 * u + pid), lat + weave(u, pid, v, hz)) for pid, gap, lat in who}


def alive(t, but=()):
    return [k for k in DRIVERS if OUT_AT.get(k, 1e9) > t and k not in but]


def bot_props(B, m, hide=None):
    """What every plan with the robot passes on."""
    return dict(objects=dict(B.O), kart_scale={HERO: np.full((m, 3), KART_K)}, hide_parts={HERO: wear(m)}, points={"eyes": B.eyes})


def look(c, tgt, lens):
    """Rows of the camera; what does not move may come as one row."""
    m = max(len(c), len(tgt), np.size(lens)); return np.column_stack([np.broadcast_to(c, (m, 3)), np.broadcast_to(tgt, (m, 3)), np.broadcast_to(np.asarray(lens, float), (m,))])


def glow(P, e):
    """An orange lamp: position (m, 3), power."""
    m = max(len(P), np.size(e)); P = np.broadcast_to(P, (m, 3)); return {"glow": obj(m, P)}, {"glow": np.broadcast_to(np.asarray(e, float), (m,)).copy()}


# ============================================================================================ the grid
OUT_ORDER = [k for g in ("tank", "rocket", "rope", "jump", "tilt", "pool", "hit", "thrown", "stomp") for k in G[g]]
GRID = [GUN, DRV] + [k for k in LEFT if k not in (GUN, DRV, HERO)] + OUT_ORDER + [HERO]
FRONT = LAP - 12.0


def slot(i):
    """Four columns; the first alone in front."""
    if i == 0:
        return FRONT, -1.5
    r, c = divmod(i + 2, 4); return FRONT - 4.6 * r - 1.15 * c, (-5.0, -1.7, 1.7, 5.0)[c]


def grid_karts(u, ta, but=()):
    out = {}
    for i, k in enumerate(GRID):
        if k not in but:
            s, lat = slot(i); out[k] = drive(u, k, np.full(len(u), s), lat, air=.012 * np.abs(np.sin(2 * np.pi * 11 * u + k)))
    return out


def gate(u, t):
    """The gantry over the line, with the lamps that are on at output times t."""
    F = on_track(np.full(len(u), LAP + 7.0), 0.0, 0.0); O = {"gantry": F.put()}
    for i, a in enumerate(EV["lights"]):
        O[f"lamp{i}"] = F.put(vis=(t >= a) & (t < EV["go"]))
    k = np.stack([np.full(len(u), 1.75), np.ones(len(u)), np.full(len(u), 1.12)], 1); return O, {n: k for n in O}


def grid_plan():
    """From above the last row, over 59 helmets, down to the nose of the first."""
    f, ta, u = shot_frames("g_grid"); O, sc = gate(u, ta); karts = grid_karts(u, ta); x = u / u[-1]; s0, l0 = slot(0); w = ease(u_of(x, .55, 1))
    k = [0, .50, .66, .80, .92, 1.0]; c = tp_arr(s0 + path(x, k, [-72.0, -20.0, -7.5, -1.5, 2.9, 4.3]), path(x, k, [.3, 1.6, 2.2, l0 + 4.6, l0 + 3.6, l0 + 2.2]), path(x, k, [4.9, 2.6, 1.7, 1.15, .85, .75])); tgt = tp_arr(s0 + path(x, k, [-52.0, -4.0, 0, -.1, -.1, -.1]), path(x, k, [0, l0 * .6, l0, l0, l0, l0]), path(x, k, [2.6, 1.5, .9, .66, .62, .62]))
    helm = {k: .55 * np.sin(1.1 * u + k) * (1 - u_of(u, 3.0, 4.0)) for k in karts}
    return make("g_grid", f, ta, karts, look(c, tgt, 21.0 + 6.0 * w), [(x_, .006, .10) for x_ in np.arange(.2, 4.5, .4)], preset=sunset(LAP - 40.0, 25, 13.0), bank=.10 * np.sin(2 * np.pi * x) * (1 - w), objects=O, object_scale=sc, helmet_yaw=helm, fill_light=1.6 * w)


BORE_UP, THROW, ROD, STEP_ = .62, .17, .62, .40


def engine(E, th):
    """Every part of the open engine in the frame E, crank angle th."""
    m = len(th); O = {"eng_block": E.put(), "eng_crank": E.put(r=(0 * th, th, 0 * th))}; S = {}
    for i in range(4):
        y = (i - 1.5) * STEP_; a = th + (0 if i in (0, 3) else np.pi); xc, zc = THROW * np.sin(a), THROW * np.cos(a); zp = zc + np.sqrt(ROD ** 2 - xc ** 2); p = E.at(np.stack([0 * th, 0 * th + y, zp], 1)); q = E.at(np.stack([xc, 0 * th + y, zc], 1))
        O[f"eng_top{i}"] = obj(m, p, euler(E.R), E.k); O[f"eng_rod{i}"] = obj(m, p, euler(bone(p, q, E.R[:, :, 1])), E.k)
        cyc = (th / (4 * np.pi) + (0, .25, .75, .5)[i] + (0 if i in (0, 3) else .25)) % 1.0; b = np.exp(-cyc / .085) * (cyc < .30); O[f"eng_bang{i}"] = E.put(np.stack([0 * th, 0 * th + y, zp + .22], 1), vis=b > .10); S[f"eng_bang{i}"] = np.stack([.4 + 1.0 * b, .4 + 1.0 * b, .5 + 1.5 * b], 1)
    return O, S


def pole_kart(u):
    s, lat = slot(0); return on_track(np.full(len(u), s), lat, 0.0)


def engine_plan():
    """Inside: the side of the kart is gone, four pistons go up and down, faster and faster."""
    f, ta, u = shot_frames("g_engine"); m = len(u); karts = grid_karts(u, ta); O, sc = gate(u, ta); K = pole_kart(u); E = Frame(K.at((.86, -.10, .36)), K.R, .52); th = 2 * np.pi * (1.7 * u + 1.25 * u ** 2); Q, S = engine(E, th); e = ease(u / u[-1]); O.update(Q); sc.update(S)
    c = E.at(np.stack([3.1 - .75 * e, 1.25 - 1.9 * e, 1.15 - .35 * e], 1)); tgt = E.at(np.stack([0 * u, .12 - .22 * e, .66 + .10 * e], 1)); L, P = glow(E.at((.9, 0, 1.3)), 9.0 + 14.0 * sum(S[f"eng_bang{i}"][:, 2] - .5 for i in range(4)))
    O.update(L); O["glow2"] = obj(m, E.at((1.6, 1.4, 1.6))); P["glow2"] = np.full(m, 26.0)
    return make("g_engine", f, ta, karts, look(c, tgt, 30.0 + 3 * e), [(x, .010, .08) for x in np.arange(.1, u[-1], .16)], preset=sunset(LAP - 40.0, 60, 13.0), bank=.12 - .20 * e, objects=O, object_scale=sc, lights=P)


def flame_plan():
    """Behind the first, on the ground: three flames from the exhaust, five red lights, none, and it is gone."""
    f, ta, u = shot_frames("g_flame"); O, sc = gate(u, ta); ug = au("g_flame", "go"); karts = grid_karts(u, ta); s, lat = slot(0); tau = after(u, ug)
    for i, k in enumerate(GRID[:12]):
        a, b = slot(i); karts[k] = drive(u, k, a + .5 * (13.0 if k == GUN else 9.5) * np.clip(tau - .02 * (i % 4), 0, None) ** 2, b, pitch=.14 * np.exp(-tau / .3) * (tau > 0), air=.02 * np.abs(np.sin(2 * np.pi * 14 * u + k)))
    e = ease(u_of(u, 0, ug)); c = tp_arr(s - 3.3 + .7 * e + 1.2 * tau ** 2, lat + .95 - .35 * e, .34 + .10 * e); tgt = tp_arr(s + 4.0, lat - .25, 1.75 + .35 * e); pf = sum(kick(u, au("g_flame", "puffs", k), .09) for k in range(3)); O["glow"] = obj(len(u), tp_arr(s - 1.2, lat + .3, .45))
    return make("g_flame", f, ta, karts, look(c, tgt, 20.0 - 1.5 * e), [(au("g_flame", "puffs", k), .014, .08) for k in range(3)] + [(ug, .05, .25)], preset=sunset(LAP - 40.0, 25, 13.0), objects=O, object_scale=sc, lights={"glow": 60.0 * pf + 90.0 * (tau > 0)})


def go_plan():
    """All 59, from the front, close to the ground; they come round the camera on both sides."""
    f, ta, u = shot_frames("g_go"); O, sc = gate(u, ta); d0 = SHOT["g_go"]["t0"] - EV["go"]; karts = {}
    for i, k in enumerate(GRID):
        s, lat = slot(i); t = u + d0; a = 15.0 - .05 * i + (k % 5) * .35; side = np.sign(lat) if abs(lat) > .1 else -1; karts[k] = drive(u, k, s + .5 * a * t ** 2 * 1.55, lat * (1 - .15 * ease(u_of(u, .1, 1.2))) + .5 * side * hump(u_of(u, 0, 2.0)) + weave(u, k, .18, 1.1), pitch=.05 * np.exp(-u / .4))
    x = u / u[-1]; c = tp_arr(FRONT + 9.5 + 7.0 * u, .1, .62 + 2.6 * ease(u_of(x, .45, 1))); tgt = tp_arr(FRONT - 9.0 + 9.0 * u, 0.0, .95)
    return make("g_go", f, ta, karts, look(c, tgt, 19.0), [(k * .12, .010, .07) for k in range(14)], preset=sunset(LAP - 40.0, 150, 13.0), bank=.12 * np.sin(3.2 * u), objects=O, object_scale=sc, helmet_yaw={k: .3 * np.sin(3 * u + k) for k in karts})


def field(u, run, skip=(), first=9.0, step=1.15, t=0.0, n=99):
    """Everybody who is still in, by points, behind the given place."""
    return pack(u, run, [(k, first + step * i, (-2.5, .4, 2.7, -1.1, 1.6)[i % 5]) for i, k in enumerate([q for q in GRID if q not in skip and OUT_AT.get(q, 1e9) > t][:n])], .2, .6)


def lead_plan():
    """The camera dives from the side to the nose of the first; its brother is glued to it."""
    f, ta, u = shot_frames("g_lead"); s0, v = 4100.0, 22.0; run = s0 + v * u; x = u / u[-1]; karts = {GUN: drive(u, GUN, run, -.5 + .5 * np.sin(1.7 * u), roll=.05 * np.sin(1.7 * u)), DRV: drive(u, DRV, run - 3.1 + .8 * ease(x), .9 - .7 * np.sin(1.7 * u - .5)), **field(u, run, (GUN, DRV), 9.0, 1.4)}
    a = -1.95 + 2.05 * ease(x); R = 5.4 - 1.3 * np.sin(np.pi * x); c = tp_arr(run - .8 + R * np.cos(a), R * .9 * np.sin(a), .42 + 1.5 * (1 - ease(x)) ** 2); tgt = tp_arr(run - 1.2, .05, .62)
    return make("g_lead", f, ta, karts, look(c, tgt, 27.0), [(k * .3, .008, .06) for k in range(8)], preset=sunset(s0, 150, 13.0), bank=.22 * np.cos(2.2 * x), helmet_yaw={GUN: 1.1 * hump((u - .9) / .9), DRV: -.3 * hump((u - .4) / .9)}, beam_light=np.column_stack([tp_arr(run - 1.0, 0, .8), 90.0 + 0 * u]))


def side_plan():
    """A camera on the kerb: it whips round as three go by, then everybody."""
    f, ta, u = shot_frames("g_side"); s0, v = 4150.0, 24.0; sc_ = s0 + 14.0; run = s0 + v * u; karts = {}
    for k, gap, lat in ((23, 0.0, 1.2), (26, 5.0, -.4), (59, 9.4, 1.4)):
        karts[k] = drive(u, k, run - gap, lat + .25 * np.sin(3 * u + k), roll=.04 * np.sin(3 * u + k))
    karts.update(field(u, run, (GUN, DRV, 23, 26, 59), 14.0, 1.0)); mid = run - 4.6; rel = mid - sc_; c = tp_arr(np.full(len(u), sc_) + 2.5 * u, 3.9 - .5 * u, .38 + .3 * u); tgt = tp_arr(sc_ + np.clip(rel, -30, 16), .5, .70)
    return make("g_side", f, ta, karts, look(c, tgt, 30.0 - 10.0 * np.exp(-(rel / 6.0) ** 2)), [(k * .1, .012 * float(np.exp(-((4.6 + 14 - v * k * .1) / 12.0) ** 2)) + .003, .07) for k in range(16)], preset=sunset(s0, 200, 13.0), bank=-.16 + .2 * u_of(u, 0, 1.5))


def air_plan():
    """From a helicopter, back over the whole race to the last one."""
    f, ta, u = shot_frames("g_air"); s0, v = 4215.0, 20.0; run = s0 + v * u; karts = field(u, run, (HERO,), 0.0, 1.05); last = 62.0 + 9.0; karts[HERO] = drive(u, HERO, run - last, .2 * np.sin(2 * u)); x = ease(u_of(u, .05, u[-1] - .12)); back = -2.0 - (last - 1.0) * x
    c = tp_arr(run + back + 9.0 - 3.6 * x, 3.0 - 2.6 * x, 9.5 - 8.2 * x ** 1.4); tgt = tp_arr(run + back - 3.5 + 3.4 * x, .1, .6)
    return make("g_air", f, ta, karts, look(c, tgt, 24.0), preset=sunset(s0, 160, 13.0), bank=.20 * np.sin(np.pi * x))


# ============================================================================================ the four friends
def boost_plan():
    """The last one. Four comments hit the kart one after the other; it lifts off the ground, and the ground begins to tremble."""
    f, ta, u = shot_frames("y_boost"); m = len(u); s0, v = 4130.0, 15.0; run = s0 + v * u; C = [au("y_boost", "codes", k) for k in range(4)]; q = au("y_boost", "quake"); n = sum(ease(u_of(u, c, c + .12)) for c in C); hop = sum(hump((u - c) / .22) for c in C); buzz = .02 * n * np.sin(2 * np.pi * 17 * u)
    r = drive(u, HERO, run, .05 + buzz, air=.16 * hop + .05 * n * np.abs(np.sin(2 * np.pi * 9 * u)), roll=.05 * n * np.sin(2 * np.pi * 7 * u), pitch=.06 * hop); K = 1 + .05 * n + .05 * hop; far = pack(u, run + 24.0 + 3 * u, [(k, -3.4 * i, (1.9, -1.8, .2)[i % 3]) for i, k in enumerate(G["stomp"])])
    e = ease(u / u[-1]); c = tp_arr(run + 4.6 - .9 * e, -1.5 + 2.6 * e, .52 + .45 * e); tgt = tp_arr(run - .1, 0.0, .80); O = {}
    for i, nme in enumerate(CRACKS[:5]):
        w = ease(u_of(u, q - .9 + .16 * i, q + .15 + .16 * i)); O[nme] = on_track(run - 3.0 - 2.0 * i + 0 * u, (-1.6, 1.5, -.4, 2.6, -2.8)[i], 0.0, turn=(.3, -.4, .1, .5, -.3)[i]).put(vis=w > .02)
    return make("y_boost", f, ta, {HERO: r, **far}, look(c, tgt, 31.0 + 3.0 * e), [(x, .024, .14) for x in C] + [(x, .010 + .03 * float(u_of(x, C[3], q)), .10) for x in np.arange(C[3], u[-1], .09)], preset=sunset(s0, 155, 12.0), bank=.10 * np.sin(1.9 * u), objects=O, kart_scale={HERO: np.stack([K] * 3, 1)}, helmet_yaw={HERO: .5 * np.sin(9 * u) * u_of(u, C[3], C[3] + .3)},
                beam_light=np.column_stack([tp_arr(run - .5, 0.0, .5), 60.0 + 110.0 * n + 500.0 * sum(kick(u, x, .10) for x in C)]))


MORPH_S = 4215.0


def morph_plan():
    """The transformation, one camera all round it: legs, arms, armour, guns, head. The kart rides up and becomes the chest."""
    f, ta, u = shot_frames("y_morph"); m = len(u); K = [au("y_morph", "clanks", k) for k in range(5)]; run = MORPH_S + 10.0 * (1 - np.exp(-u / .5)) * .5; F = on_track(run, 0.0, 0.0); stand = au("y_morph", "up"); h = path(u, [0, K[0] - .15, K[0] + .25, K[1], K[2], K[4], stand + .35, u[-1]], [1.4, 1.5, 2.7, 2.9, 3.2, 3.3, 4.85, 4.72])
    down = 1 - ease(u_of(u, K[4], stand + .3)); open_ = ease(u_of(u, stand, stand + .4)); arm = lambda sg: np.stack([sg * (2.2 + .9 * open_), .9 - .5 * open_, -.9 + .5 * open_ + 0 * u], 1)                 # noqa: E731
    B = pose(F, u, HERO, h, lean=.55 * down, hands=(arm(1), arm(-1)), head=(.25 * np.sin(3 * after(u, K[4])) * (1 - open_), -.5 * down), fists=(u > K[4], u > K[4]), roll=.03 * np.sin(5 * u)); w = ease(u_of(u, .10, K[1])); start = drive(u, HERO, run, 0.0, air=.10 * np.abs(np.sin(2 * np.pi * 9 * u)) + .35 * ease(u_of(u, 0, .4)))
    kr = B.kart.copy(); kr[:, :3] = blend(start[:, :3], kr[:, :3], w); kr[:, 4] = start[:, 4] * (1 - w) + kr[:, 4] * w; kr[:, 3] = start[:, 3] + (np.unwrap(kr[:, 3]) - start[:, 3]) * w; kr[:, 5] = kr[:, 5] * w; core = np.column_stack([kr[:, :2], kr[:, 2] + kr[:, 4] + .5]); O, S = unfold(B.O, u, core, K); k = 1 + (KART_K - 1) * w
    x = u / u[-1]; a = -1.25 + 2.65 * ease(x) + .25 * np.sin(2.2 * x); R = 5.2 + 7.2 * ease(u_of(u, .1, stand + .3)); top = core[:, 2] - F.P[:, 2]; c = tp_arr(run + R * np.cos(a), np.clip(R * np.sin(a), -6.3, 6.3), .75 + .5 * np.sin(np.pi * x) + .25); tgt = tp_arr(run, 0.0, 0.0) + np.outer(.65 * top + .75 * (h / 4.72) ** 2 * 1.4, [0, 0, 1.0])
    L, P = glow(core + F.R[:, :, 1] * 1.2, 260.0 + 900.0 * sum(kick(u, t, .12) for t in K)); O.update(L)
    for i in range(6):
        O[CRACKS[i]] = on_track(run * 0 + MORPH_S + 5.0, 0.0, 0.0, turn=i * np.pi / 3 + .3).put((0, .6, 0), vis=u > .05 * i)
    hide = wear(m, u > K[0] + .1); hide["helmet"] = hide["driver"] = np.asarray(u > K[3] + .2); p = make("y_morph", f, ta, {HERO: kr}, look(c, tgt, 24.0 - 3.5 * ease(x)), [(t, .030, .13) for t in K] + [(stand + .2, .02, .3)] + [(t, .006, .06) for t in np.arange(.1, u[-1], .15)], preset=sunset(MORPH_S, 150, 12.0), bank=.14 * np.sin(2.6 * x + .4), objects=O, object_scale=S, kart_scale={HERO: np.stack([k] * 3, 1)}, hide_parts={HERO: hide}, lights=P, points={"eyes": B.eyes, "core": core})
    p.bot = B; return p


def roar_plan():
    """From its feet to its eyes; it opens its arms and roars at the sky."""
    f, ta, u = shot_frames("y_roar"); m = len(u); F = on_track(np.full(m, MORPH_S + 5.0), 0.0, 0.0); t = au("y_roar", "roar"); w = ease(u_of(u, t - .35, t + .10)); shake = .05 * np.sin(2 * np.pi * 13 * u) * w * (u < t + .9); arm = lambda sg: np.stack([sg * (2.3 + .85 * w), .8 - .2 * w, -.9 + 1.3 * w + shake], 1)                           # noqa: E731
    B = pose(F, u, HERO, 4.72 - .25 * hump(u_of(u, t - .5, t + .1)), lean=.12 - .30 * w, hands=(arm(1), arm(-1)), head=(.35 * np.sin(2.4 * u) * (1 - w), -.35 * (1 - w) + .25 * w + shake), twist=.15 * np.sin(2 * u) * (1 - w)); x = ease(u_of(u, 0, t)); q = ease(u_of(u, t, u[-1]))
    c = tp_arr(MORPH_S + 5.0 + 5.6 + 1.5 * x + 1.8 * q, 2.1 - 1.7 * x, .45 + .9 * x); tgt = tp_arr(MORPH_S + 5.2, .1, 1.4 + 6.3 * x - .7 * q); d = bot_props(B, m); O = d.pop("objects"); L, P = glow(B.eyes + F.R[:, :, 1] * 1.6, 90.0 + 700.0 * w * (u < t + 1.0)); O.update(L)
    for i in range(6):
        O[CRACKS[i]] = on_track(np.full(m, MORPH_S + 5.0), 0.0, 0.0, turn=i * np.pi / 3 + .3).put((0, .6, 0))
    p = make("y_roar", f, ta, {HERO: B.kart}, look(c, tgt, 22.0 + 1.0 * x), [(t + .06 * k, .020, .10) for k in range(14)], preset=sunset(MORPH_S, 150, 12.0), bank=-.10 + .16 * x, objects=O, lights=P, **d); p.bot = B; return p


def stride(u, run_s, T0, dt, st, n=40, **kw):
    """Regular steps so that the body is at run_s(time)."""
    T = T0 + dt * np.arange(n); return gait(u, T, np.interp(T, [T[0], T[-1]], [run_s, run_s + st * (n - 1)]), **kw)


def walker(u, T, S, lat=0.0, hips=4.45, lean=.16, lift=.95, lag=1.0, pump=.9, head=(0.0, -.30), width=None, hands=None, fists=(True, True), twist=0.0, up=0.0, **kw):
    """The robot on foot: steps at T on S (gait), arms against the legs."""
    s, feet, toes, k = gait(u, T, S, lat=lat, lift=lift, lag=lag, width=width); F = on_track(s, lat, up); sw = np.cos(np.pi * k); bob = -.16 * np.abs(np.cos(np.pi * k)) + .10
    if hands is None:
        hands = (np.stack([2.35 + 0 * u, .7 - pump * 1.1 * sw, -.75 + .45 * pump * np.abs(np.minimum(sw, 0)) * 1.2], 1), np.stack([-2.35 + 0 * u, .7 + pump * 1.1 * sw, -.75 + .45 * pump * np.abs(np.maximum(sw, 0)) * 1.2], 1))
    B = pose(F, u, HERO, hips + bob, lean=lean + .04 * np.abs(sw), twist=twist + .16 * sw * pump, sway=.22 * np.sin(np.pi * k), roll=.03 * np.sin(np.pi * k), feet=[q + np.outer(np.broadcast_to(np.asarray(up, float), (len(u),)), [0, 0, 1.0]) for q in feet], toes=toes, hands=hands, head=head, fists=fists, dist=s, **kw)
    B.s, B.T, B.S = s, np.asarray(T, float), np.asarray(S, float); return B


def walk_plan():
    """The pack looks back. Something ten metres tall comes after it."""
    f, ta, u = shot_frames("y_walk"); m = len(u); s0, v = 4205.0, 11.0; run = s0 + v * u; T = -.4 + .5 * np.arange(8); B = walker(u, T, s0 - 21.0 + 6.2 * np.arange(8) * 1.0 - 2.0, hips=4.35, lean=.22, pump=1.0); who = [q for k in zip(G["stomp"], G["thrown"]) for q in k] + G["hit"]
    karts = pack(u, run, [(k, 1.0 + 1.55 * i, (-1.9, 1.7, -.1)[i % 3]) for i, k in enumerate(who[:12])], .35, .9); helm = {k: (2.7 if i % 2 else -2.7) * ease(u_of(u, .1 + .05 * i, .4 + .05 * i)) for i, k in enumerate(karts)}; e = ease(u / u[-1]); d = bot_props(B, m); O = d.pop("objects")
    c = tp_arr(run + 7.6 - .8 * e, -1.6 + 1.5 * e, .70 + .25 * e); tgt = tp_arr(run - 7.0, 0.0, 3.1 + .5 * e); p = make("y_walk", f, ta, {**karts, HERO: B.kart}, look(c, tgt, 26.0), [(t, .030, .14) for t in T if t > 0], preset=sunset(s0, 150, 12.0), bank=.08 * np.sin(2.4 * u), objects=O, helmet_yaw=helm, **d); p.bot = B; return p


# ============================================================================================ hunted
def stomp_plan():
    """At the height of its ankles. Every step comes down on somebody."""
    f, ta, u = shot_frames("r_stomp"); m = len(u); s0 = 4240.0; E = [au("r_stomp", "stomp", k) for k in range(5)]; T = np.array([-.55, 0.0, *E, E[4] + .7, E[4] + 1.4]); st = 5.4; S = s0 + st * np.arange(len(T)); L = np.array([0, .1, .25, -.35, .45, -.2, .3, 0, 0]); B = walker(u, T, S, hips=4.15, lean=.24, lift=1.5, lag=1.4, width=L, head=(.0, -.45)); karts, scale, hide = {}, {}, {}
    for i, pid in enumerate(G["stomp"]):
        t = E[i]; side = 1.05 if (i + 2) % 2 == 0 else -1.05; sp, lp = S[i + 2] + .35, side + L[i + 2]; v = 7.0 - .4 * i; s = np.where(u < t, sp - v * (t - u) * (1 - .35 * u_of(u, t - .9, t)), sp); wob = .35 * np.sin(6 * u + i) * u_of(t - u, 0, .8); flat = ease(u_of(u, t - .03, t + .05)); r = drive(u, pid, s, lp + wob * (u < t)); r[u >= t, 3] = r[max(int(np.argmin(np.abs(u - t))) - 2, 0), 3] + .15 * (-1) ** i
        karts[pid] = r; z = 1 - .86 * flat; w = 1 + .42 * flat; scale[pid] = np.stack([w, w, z], 1); hide[pid] = {"helmet": u > t, "driver": u > t}
    karts.update(pack(u, s0 + 30.0 + 7.4 * u, [(k, 2.4 * i, (2.6, -2.7, 0.2)[i % 3]) for i, k in enumerate(G["thrown"][:3] + [21, 15])])); d = bot_props(B, m); O = d.pop("objects"); d["kart_scale"].update(scale); d["hide_parts"].update(hide); d["points"]["robot"] = B.C.at((0, 1.0, 1.0))
    x = u / u[-1]; a = 1.0 - 1.25 * ease(x) + .12 * np.sin(4 * u); c = tp_arr(B.s + 7.6 * np.cos(a) + 2.4, 6.2 * np.sin(a), .55 + .55 * np.sin(np.pi * x)); tgt = tp_arr(B.s + 2.3, .1, 2.0 + .5 * np.sin(2.2 * u))
    p = make("r_stomp", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 20.0), [(t, .055, .15) for t in E], preset=sunset(s0, 160, 12.0), bank=.12 * np.sin(2.1 * u + .5), objects=O, helmet_yaw={k: 2.6 * ease(u_of(u, E[i] - .8, E[i] - .5)) * (1 if i % 2 else -1) for i, k in enumerate(G["stomp"])}, **d); p.bot = B; return p


def held(u, pid, B, c, m, yaw=0.0, spin=0.0):
    """A kart in the hand c of the robot: rows and where it is."""
    P = B.ends["hand_" + c] + .35 * B.ends["dir_" + c]; g = B.F.P[:, 2]; y = np.unwrap(np.arctan2(-B.F.R[:, 0, 1], B.F.R[:, 1, 1])); return rows_at(u, pid, np.column_stack([P[:, :2], g]), y + yaw, np.zeros(m), pitch=.5 * np.sin(9 * u + pid) * .5, roll=.35 * np.sin(11 * u + pid) + spin, air=P[:, 2] - g - .35, buzz=False)


def grab_plan():
    """Down on one knee, both hands to the road, and up again with two of them."""
    f, ta, u = shot_frames("r_grab"); m = len(u); s0 = 4275.0; F = on_track(np.full(m, s0), 0.0, 0.0); g = [au("r_grab", "grab", k) for k in (0, 1)]; dn = ease(u_of(u, .05, g[0])) * (1 - ease(u_of(u, g[1] + .05, g[1] + .55))); up = ease(u_of(u, g[1] + .10, g[1] + .70)); feet = [F.at((1.35, 1.0, .75)), F.at((-1.35, -1.0, .75))]; H, karts = [], {}
    for k, sg in ((0, 1), (1, -1)):
        low = F.at((sg * 1.75, 3.3, 1.15)); rest = F.at(np.stack([sg * 2.6 + 0 * u, 1.6 + 0 * u, 4.6 + 0 * u], 1)); high = F.at(np.stack([sg * 2.9 + 0 * u, 1.5 + 0 * u, 6.2 + 0 * u], 1)); a = ease(u_of(u, .02, g[k])); H.append(blend(blend(rest, low, a), high, up))
    B = pose(F, u, HERO, 4.45 - 1.75 * dn, lean=.15 + .85 * dn, feet=feet, hands=(H[0], H[1], "world"), head=(.35 * np.sin(2.6 * u) * (1 - dn), -.1 + .15 * up), fists=(u > g[0] + .04, u > g[1] + .04), twist=.10 * np.sin(3 * u))
    for k, (pid, c) in enumerate(zip(G["thrown"][:2], "rl")):
        sg = 1 - 2 * k; road = drive(u, pid, s0 + 3.4 - 9.0 * np.clip(g[k] - u, 0, None) * .0 + 7.0 * np.clip(u - g[k], -9, 0) * .35, sg * 1.75, air=.05 * np.abs(np.sin(30 * u))); hr = held(u, pid, B, c, m, yaw=.3 * sg); karts[pid] = splice(road, hr, u > g[k] + .02)
    karts.update(pack(u, s0 + 15.0 + 9.0 * u, [(k, 2.6 * i, (2.4, -2.5, .1)[i % 3]) for i, k in enumerate(G["thrown"][2:] + [30, 46, 29])])); e = ease(u / u[-1]); d = bot_props(B, m); O = d.pop("objects"); c = tp_arr(s0 + 9.4 - 1.2 * e, -4.0 + 2.6 * e, .85 + .4 * e); tgt = tp_arr(s0 + 1.6 - .6 * up, 0.0, 3.3 - 1.2 * dn + 2.0 * up)
    p = make("r_grab", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 23.0 - 1.5 * up), [(t, .035, .14) for t in g], preset=sunset(s0, 155, 12.0), bank=-.10 + .18 * e, objects=O, helmet_yaw={k: 2.5 * np.sin(5 * u + k) for k in G["thrown"][:2]}, **d); p.bot = B; return p


def throw_plan():
    """Overarm, right, left, right, over the camera."""
    f, ta, u = shot_frames("r_throw"); m = len(u); s0 = 4290.0; E = [au("r_throw", "throw", k) for k in range(3)]; T = np.array([-.6, .05, E[0], E[1], E[2], E[2] + .6, E[2] + 1.2]); S = s0 + 2.9 * np.arange(len(T)); H = [np.zeros((m, 3)), np.zeros((m, 3))]; tw = 0 * u
    for j, sg in ((0, 1), (1, -1)):
        hold = np.array([sg * 2.7, .2, 2.0]); back = np.array([sg * 2.3, -1.7, 2.9]); out = np.array([sg * .9, 3.2, 1.9]); low = np.array([sg * 1.9, 1.9, -.2]); H[j][:] = hold
        for k in range(3):
            if k % 2 == j:
                t = E[k]; b, o, l_ = ease(u_of(u, t - .42, t - .16)), ease(u_of(u, t - .13, t + .04)), ease(u_of(u, t + .08, t + .45)); H[j] = blend(blend(blend(H[j], np.broadcast_to(back, (m, 3)), b), np.broadcast_to(out, (m, 3)), o), np.broadcast_to(low if k < 2 and j == 1 or k == 2 else hold, (m, 3)), l_); tw = tw + sg * (-.55 * b + 1.05 * o - .50 * l_)
    B = walker(u, T, S, hips=4.35, lean=.16 + .28 * sum(hump((u - t + .15) / .5) for t in E), hands=(H[0], H[1]), twist=tw, pump=0.0, fists=(True, True), head=(0.0, -.12)); karts, vis = {}, {}; h = heading_at(s0); r_ = -track_frame(s0)[2][0]
    for k, pid in enumerate(G["thrown"][:3]):
        c = "rlr"[k]; t = E[k]; i = int(np.argmin(np.abs(u - t))); hr = held(u, pid, B, c, m, yaw=.3); P = B.ends["hand_" + c][i]; tau = after(u, t); g = B.F.P[i, 2]; side = (.9, -1.5, .3)[k]; vel = h * (23.0 + 2 * k) + r_ * side + [0, 0, (1.2, 2.2, .6)[k]]; q = P + np.outer(tau, vel) - np.outer(4.9 * tau ** 2, [0, 0, 1.0]); fly_ = rows_at(u, pid, np.column_stack([q[:, :2], np.full(m, g)]), hr[i, 3] + 3.0 * tau, np.zeros(m), pitch=5.0 * tau, roll=7.0 * tau * (-1) ** k, air=q[:, 2] - g - .3, buzz=False); karts[pid] = splice(hr, fly_, u > t); vis[pid] = (tau < .9) & (u > ((-1, -1, E[0] + .33)[k]))
    e = ease(u / u[-1]); d = bot_props(B, m); O = d.pop("objects"); c = tp_arr(s0 + 19.0 + 2.0 * e, -1.1 + 1.6 * e, .75 + .2 * e); tgt = tp_arr(B.s + 1.0, 0.0, 5.0 - .3 * e)
    p = make("r_throw", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 25.0 - 1.0 * e), [(t, .028, .12) for t in E] + [(t + .55, .035, .10) for t in E], vis=vis, preset=sunset(s0, 150, 12.0), bank=.09 * np.sin(4 * u), objects=O, **d); p.bot = B; return p


def dropped(u, pid, t, s, lat, spin, vs=14.0, high=9.0, slide=9.0, rest=np.pi):
    """A kart that comes out of the sky at time t on (s, lat), bounces and slides on along the road."""
    tau = u - t; pre = tau < 0; T = 1.0; q = np.clip(-tau / T, 0, 1.6); after_ = np.clip(tau, 0, None); S = s + np.where(pre, 1.5 * vs * tau, slide * .55 * (1 - np.exp(-after_ / .55))); h = np.where(pre, high * (q ** 1.25), .95 * hump(after_ / .42) + .35 * hump((after_ - .42) / .30)); r = drive(u, pid, S, lat); x = np.clip(after_ / .72, 0, 1); yaw = float(yaw_from_heading(*heading_at(s)[:2]))
    P = np.column_stack([r[:, :2], r[:, 2]]); return rows_at(u, pid, P, np.full(len(u), yaw), np.zeros(len(u)), spin=spin[2] * (1 - .4 * np.exp(-after_)) + 2.0 * tau * pre, pitch=spin[0] * tau * pre + .7 * np.sin(np.pi * x) * ~pre, roll=np.where(pre, rest + spin[1] * tau, rest + 2 * np.pi * np.sign(spin[1]) * ease(x)), air=h + .25, buzz=False)


def dodge_plan():
    """Karts rain down. The first two go left and right of them, in slow motion."""
    f, ta, u = shot_frames("r_dodge"); s0, v = 4110.0, 19.0; run = s0 + v * u; L = [au("r_dodge", "land", k) for k in range(3)]; lat = path(u, [0, L[0] - .30, L[0] + .02, L[1] - .05, L[1] + .3, u[-1]], [.7, .7, -1.9, -1.4, .3, .2]); l2 = path(u, [0, L[0], L[1] - .28, L[1] + .02, L[2], u[-1]], [-1.4, -1.6, -1.2, 1.9, 1.6, .6]); d1, d2 = np.gradient(lat, u), np.gradient(l2, u)
    karts = {GUN: drive(u, GUN, run, lat, roll=.035 * d1, air=.05 * np.abs(d1) / 8), DRV: drive(u, DRV, run - 5.4, l2, roll=.035 * d2, air=.05 * np.abs(d2) / 8)}; th = G["thrown"]
    karts[th[0]] = dropped(u, th[0], L[0], s0 + v * L[0] + 1.3, .75, (3.0, 9.0, .5), slide=20.0); karts[th[1]] = dropped(u, th[1], L[1], s0 + v * L[1] - 4.2, -1.3, (-4.0, -8.0, -.8), slide=20.0); karts[th[2]] = dropped(u, th[2], L[2], s0 + v * L[2] + 1.0, 2.9, (4.0, 7.0, 1.0), slide=22.0)
    karts.update(pack(u, run, [(k, 12.0 + 3.2 * i, (2.0, -2.2, .3)[i % 3]) for i, k in enumerate([51, 23, 26, 59, 49, 40])], .4, .9)); e = ease(u / u[-1]); c = tp_arr(run + 6.2 - .8 * e, 1.3 - 2.3 * e, .50 + .55 * e); tgt = tp_arr(run - 2.0, .5 * lat, 1.15)
    return make("r_dodge", f, ta, karts, look(c, tgt, 25.0), [(x, .045, .14) for x in L], preset=sunset(s0, 150, 12.0), bank=-.045 * smooth(d1, .06) * .6, helmet_yaw={GUN: .7 * np.sign(d1) * np.minimum(np.abs(d1) / 5, 1), DRV: .7 * np.sign(d2) * np.minimum(np.abs(d2) / 5, 1)})


def hit_plan():
    """The last two thrown land in the middle of four others: one pair, then the other."""
    f, ta, u = shot_frames("r_hit"); s0, v = 4160.0, 15.0; run = s0 + v * u; S = [au("r_hit", "slam", k) for k in (0, 1)]; h = G["hit"]; th = G["thrown"][3:]; karts = {}; rel = ((1.2, .95), (-1.9, -.9), (-10.0, -1.1), (-13.4, .8)); road = {k: drive(u, k, run + a, b + weave(u, k, .14, .8)) for k, (a, b) in zip(h, rel)}; helm = {k: 1.6 * np.sin(6 * u + k) for k in h}
    for j, pid in enumerate(th):
        t = S[j]; a, b = rel[2 * j]; karts[pid] = dropped(u, pid, t, s0 + v * t + a + .2, b, ((4.0, 8.0, .6), (-4.0, -9.0, -.7))[j], slide=17.0, high=10.0)
    fly = ((0, S[0] + .02, (1.8, 4.0), 7.0, (3.0, 11.0, 2.0)), (1, S[0] + .46, (-1.8, 6.0), 6.0, (-4.0, -9.0, -3.0)), (2, S[1] + .02, (-2.0, 4.0), 7.5, (4.0, -12.0, -2.0)), (3, S[1] + .42, (1.6, 6.5), 6.4, (5.0, 9.0, 3.0))); H, r_ = heading_at(s0), -track_frame(s0)[2][0]
    for i, t, (a, b), z, spin in fly:
        pid = h[i]; n = int(np.argmin(np.abs(u - t))); karts[pid] = splice(road[pid], tumbling(u, pid, after(u, t), road[pid][n, :3], road[pid][n, 3], r_ * a + H * (b + 6.0) + [0, 0, z], spin, road[pid][n, 2], np.pi), u > t)
    karts.update(pack(u, run + 11.0 + 3 * u, [(k, 3.0 * i, (2.6, -2.6)[i % 2]) for i, k in enumerate([12, 35, 44])])); karts.update(pack(u, run - 25.0, [(k, 2.4 * i, (2.4, -2.4, 0)[i % 3]) for i, k in enumerate([42, 54, 45, 38])]))
    x = u / u[-1]; c = tp_arr(run + 9.5 - 9.5 * ease(u_of(u, S[0] + .35, S[1])), -2.6 + 1.4 * np.sin(1.5 * u), 1.0 + .7 * np.sin(np.pi * x)); tgt = tp_arr(run - 1.0 - 10.0 * ease(u_of(u, S[0] + .35, S[1])), 0.0, 1.30)
    return make("r_hit", f, ta, karts, look(c, tgt, 25.5), [(t, .050, .16) for t in S] + [(S[0] + .46, .02, .1), (S[1] + .42, .02, .1)], preset=sunset(s0, 150, 12.0), bank=.10 * np.sin(2.2 * u), helmet_yaw=helm)


# ============================================================================================ the road breaks up
RNG = np.random.default_rng(12); HEAVE = RNG.uniform(.22, .62, (ROWS, 3)); LEANS = RNG.uniform(-.09, .09, (ROWS, 3, 2)); PHASE = RNG.uniform(0, 6.3, (ROWS, 3))


class Ground:
    """The slabs of the road over the lava at times u. T: when each row breaks (action time of the shot); sunk: {(row, column): time}."""

    def __init__(self, u, T, sunk=(), calm=.9, hide=()):
        self.u, self.sunk, self.hide = u, dict(sunk), set(hide); self.T = np.broadcast_to(np.asarray(T, float), (ROWS,)); self.calm = calm; self.Z = {}
        for r in range(ROWS):
            for c in range(3):
                x = after(u, self.T[r] + .05 * c); on = 1 - np.exp(-x / .10); jolt = np.exp(-x / .28) * np.sin(13 * x); w = PHASE[r, c]; up = .15 + (HEAVE[r, c] * calm) * on + .55 * jolt * (x > 0) + .07 * np.sin(2.1 * u + w) * on; p = LEANS[r, c, 0] * on + .22 * jolt * np.cos(w) + .02 * np.sin(1.7 * u + w) * on; q = LEANS[r, c, 1] * on + .22 * jolt * np.sin(w)
                if (r, c) in self.sunk:
                    y = after(u, self.sunk[r, c]); up = up - 1.9 * ease(u_of(y, 0, .9)) + .12 * hump(y / .25); p = p + .55 * ease(u_of(y, 0, .8)); q = q + .35 * np.sin(w) * ease(u_of(y, 0, .9))
                self.Z[r, c] = (up, p, q, .16 * (c - 1) * on)

    def objects(self):
        m = len(self.u); O = {"lava": obj(m, np.zeros((m, 3)))}
        for (r, c), (up, p, q, dx) in self.Z.items():
            if (r, c) not in self.hide:
                O[f"sl{r}_{c}"] = on_track(np.full(m, ROW0 + 8.0 * r), COLS[c] + dx, up, p, q).put()
        return O

    def under(self, s, lat):
        """Height, pitch and roll of the road under a kart that drives along s, lat."""
        s, lat = np.broadcast_to(np.asarray(s, float), self.u.shape), np.broadcast_to(np.asarray(lat, float), self.u.shape); r = np.clip(np.round((s - ROW0) / 8.0).astype(int), 0, ROWS - 1); c = np.clip(np.round(lat / 3.78).astype(int) + 1, 0, 2); on = (s > ROW0 - 4.2) & (s < ROW0 + 8.0 * ROWS - 3.8); i = np.arange(len(s)); A = np.zeros((3, len(s)))
        for a in range(3):
            tab = np.array([[self.Z[x, y][a] for y in range(3)] for x in range(ROWS)]); A[a] = tab[r, c, i]
        dy, dx = s - (ROW0 + 8.0 * r), lat - np.array(COLS)[c]; up = A[0] + dy * np.tan(A[1]) - dx * np.tan(A[2]); return smooth(np.where(on, up, 0), .045), smooth(np.where(on, A[1], 0), .045), smooth(np.where(on, A[2], 0), .045)

    def drive(self, pid, s, lat, **kw):
        up, p, q = self.under(s, lat); kw = {k: np.asarray(v, float) for k, v in kw.items()}; return drive(self.u, pid, s, lat, air=up + kw.pop("air", 0.0), pitch=p + kw.pop("pitch", 0.0), roll=q + kw.pop("roll", 0.0), **kw)


def spikes(u, t, first=0, n=8, s=None):
    """Rock out of the ground on both sides, one after the other."""
    O, S = {}, {}
    for i in range(n):
        x = u_of(u, t + .12 * i, t + .12 * i + .28); k = ease(x, "out") + .10 * hump(u_of(u, t + .12 * i + .2, t + .12 * i + .5)); O[f"spike{i}"] = on_track(np.full(len(u), (ROW0 + 6.0 if s is None else s) + 13.0 * (i + first)), (-9.0, 9.2)[i % 2] + .6 * np.sin(3 * i), -.2).put(vis=x > .01); S[f"spike{i}"] = np.stack([.5 + .5 * k, .5 + .5 * k, np.maximum(k, .02)], 1)
    return O, S


def run_plan():
    """Flat out in front of a sprinting robot, whose every step opens the road."""
    f, ta, u = shot_frames("l_run"); m = len(u); s0, v = 4110.0, 17.5; run = s0 + v * u; dt = .36; n = 14; T = -.5 + dt * np.arange(n); st = v * dt; B = walker(u, T, s0 - 15.0 + v * T + 2.0, hips=4.05, lean=.42, lift=1.25, lag=.6, pump=1.45, head=(.0, .02)); who = [51, 23, 26, 59] + G["pool"] + G["tilt"] + [49]; karts = pack(u, run, [(k, .4 + 1.05 * i, (-1.9, 1.7, -.2, 2.8)[i % 4]) for i, k in enumerate(who)], .45, 1.0); O = {}
    for i, nme in enumerate(CRACKS):
        k = i + 1; O[nme] = on_track(np.full(m, s0 - 15.0 + v * T[k] + 3.0), (1.2, -1.2)[k % 2] * (1 + .2 * (i % 3)), 0.0, turn=(.5, -.5, .1)[i % 3]).put(vis=u > T[k])
    d = bot_props(B, m); O.update(d.pop("objects")); e = ease(u / u[-1]); c = tp_arr(run + 6.8 + .8 * np.sin(1.4 * u), 1.9 - 3.4 * e, .55 + .35 * e); tgt = tp_arr(run - 6.0, 0.0, 3.3); L, P = glow(tp_arr(run - 13.0, 0.0, .8), 700.0)
    O.update(L); p = make("l_run", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 27.0), [(t, .034, .11) for t in T if t > 0], preset=sunset(s0, 150, 11.0), bank=.13 * np.sin(2.0 * u + .4), objects=O, lights=P, helmet_yaw={k: 2.6 * hump((u - .15 * (i % 6) - .2) / 1.0) * (1 if i % 2 else -1) for i, k in enumerate(who)}, **d); p.bot = B; p.steps = T; return p


def break_plan():
    """From the air behind it: a fist into the ground, and the road comes apart towards the camera's karts."""
    f, ta, u = shot_frames("l_break"); m = len(u); ub = au("l_break", "break"); s0, v = ROW0 - 9.0, 15.0; T = np.array([-.75, -.40, -.05, .30, .65, ub + .05, 9.0]); S = s0 - 14.0 + np.array([0, 5.2, 10.4, 15.6, 19.0, 21.0, 23.0]); fall_ = ease(u_of(u, ub - .22, ub), "in"); rise = ease(u_of(u, ub - .75, ub - .30)); W = np.arange(ROWS) * .085 + ub + .02; Gd = Ground(u, W)
    hr = np.stack([1.9 - .8 * fall_, .8 + 1.6 * fall_ - .6 * rise * (1 - fall_), -.6 + 3.6 * rise * (1 - fall_) - 1.3 * fall_], 1); hl = hr * [-1, 1, 1]; B = walker(u, T, S, hips=4.2 - 1.9 * fall_, lean=.30 + .75 * fall_, lift=1.1, lag=.5, hands=(hr, hl), pump=0.0, head=(0, .1)); run = s0 + 14.0 + v * u; who = [HERO] + G["pool"] + G["tilt"] + G["jump"] + [35, 44, 42, 54, 45, 38, 9, 25, 41]
    karts = {k: Gd.drive(k, run - 2.0 + 2.55 * i, np.clip((-2.9, .3, 2.9)[i % 3] + weave(u, k, .3, .9), -4.6, 4.6)) for i, k in enumerate(who[1:])}; SO, SS = spikes(u, ub + .15); e = ease(u_of(u, ub - .1, u[-1])); d = bot_props(B, m); O = {**d.pop("objects"), **SO, **Gd.objects()}
    c = tp_arr(s0 - 7.0 + 9.0 * u - 1.0 * e, 4.2 - 3.4 * ease(u / u[-1]), 7.0 + 7.5 * e); tgt = tp_arr(s0 + 11.0 + 10.0 * u + 4.0 * e, 0.0, 2.4 - 2.6 * e); L, P = glow(tp_arr(s0 + 10.0 + 14.0 * after(u, ub), 0.0, 1.6), 2600.0 * u_of(u, ub, ub + .3)); O.update(L); p = make("l_break", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 20.5), [(ub, .075, .30)] + [(t, .025, .1) for t in T[2:5]] + [(ub + .2 * k, .016, .1) for k in range(1, 7)], preset=sunset(s0, 25, 11.0), bank=-.16 + .26 * e, objects=O, object_scale=SS, lights=P, **d); p.bot = B; p.Gd = Gd; return p


def ember_light(u, run, k=1.0):
    return glow(tp_arr(run, 0.0, .55), k * (900.0 + 200.0 * np.sin(7 * u)))


def pool_plan():
    """Between the pools: three of them drive onto a slab that goes down."""
    f, ta, u = shot_frames("l_pool"); m = len(u); s0, v = ROW0 + 2.0, 14.5; run = s0 + v * u; K = [au("l_pool", "sink", k) for k in range(3)]; P3 = G["pool"]; lat3 = (2.9, -3.0, .4); at = [s0 + v * t + g for t, g in zip(K, (2.0, -.5, -1.0))]; cell = [(int(round((s - ROW0) / 8.0)), int(np.argmin(np.abs(np.array(COLS) - l_)))) for s, l_ in zip(at, lat3)]; Gd = Ground(u, -9.0, {**{c: t - .08 for c, t in zip(cell, K)}, (1, 2): .1, (2, 0): .3, (4, 1): -.5, (6, 2): .8, (8, 0): 1.4, (10, 1): 2.2}); karts = {}
    path_ = lambda s: 0.0                                                                                   # noqa: E731
    for i, pid in enumerate(P3):
        t = K[i]; tau = after(u, t); s = np.where(u < t, at[i] - v * (t - u), at[i] + 2.2 * (1 - np.exp(-tau / .35))); karts[pid] = Gd.drive(pid, s, lat3[i] + (.25 * np.sin(2.2 * u + i)) * (u < t), pitch=-.25 * ease(u_of(tau, 0, .5)), air=-1.0 * ease(u_of(tau, .45, 1.5)))
    safe = {0: (0, 1), 1: (0, 1), 2: (1, 2), 3: (0, 1, 2), 4: (0, 2)}; who = [21, 15, 30, 46, 29, COWBOY] + G["tilt"] + G["jump"]; lanes = np.array([[(-3.3, 0.0, 3.3)[c] for c in range(3)]] * ROWS)
    for i, pid in enumerate(who):
        gap = (7.0, 4.4, -4.5, -8.5, -11.5, 10.5, 14.0, 16.5, 19.0, 21.0, 23.0, 25.5, 28.0)[i]; s = run + gap; c0 = (0, 1, 2, 0, 1, 1, 0, 2, 1, 0, 2, 1, 0)[i]; way = []
        for r in range(ROWS):
            bad = [c for c in range(3) if (r, c) in Gd.sunk and Gd.sunk[r, c] < np.interp(ROW0 + 8.0 * r, s, u) + .6]; c = c0 if c0 not in bad else min((q for q in range(3) if q not in bad), key=lambda q: abs(q - c0)); way.append(COLS[c] * .88)
        karts[pid] = Gd.drive(pid, s, smooth(np.interp(s, ROW0 + 8.0 * np.arange(ROWS), way), .10) + weave(u, pid, .12, .9))
    x = u / u[-1]; look_k = path(u, [0, K[0] - .3, K[0] + .25, K[1] + .25, K[2] + .3, u[-1]], [2.0, 1.5, -3.5, -5.0, -6.0, -6.5]); c = tp_arr(run + 8.8, -2.6 + 3.9 * ease(x) + .7 * np.sin(2.2 * u), 2.5 + .7 * np.sin(2.6 * u)); tgt = tp_arr(run + look_k, path(u, [0, K[0], K[1], K[2], u[-1]], [.8, 1.6, -1.6, .2, .2]), .75); SO, SS = spikes(u, -9.0, 1); L, E_ = ember_light(u, run - 2.0)
    p = make("l_pool", f, ta, karts, look(c, tgt, 20.0), [(t, .035, .16) for t in K] + [(t, .010, .1) for t in np.arange(.1, u[-1], .25)], preset=sunset(s0, 150, 11.0), bank=.14 * np.sin(1.9 * u), objects={**Gd.objects(), **SO, **L}, object_scale=SS, lights=E_, helmet_yaw={k: 1.5 * np.sin(5 * u + k) * (u > K[i] - .4) for i, k in enumerate(P3)}); p.at = list(zip(P3, K)); return p


TILT_S = ROW0 + 8.0 * 8


def tilt_plan():
    """One big piece of road, as wide as the track, turns over sideways with everybody on it: four slide off, the others get across."""
    f, ta, u = shot_frames("l_tilt"); m = len(u); t0 = au("l_tilt", "tilt"); K = [au("l_tilt", "slide", k) for k in range(4)]; Gd = Ground(u, -9.0, {}, .5, hide={(r, c) for r in (7, 8, 9) for c in range(3)}); a = .02 * np.sin(3 * u) + .60 * ease(u_of(u, t0, K[3] + .1)) + .02 * np.sin(9 * u) * (u > t0); up = .45 + .55 * ease(u_of(u, t0, K[3])); S = on_track(np.full(m, TILT_S), 0.0, up, 0.0, a); karts, helm = {}, {}

    def on_slab(pid, y, x, slip=None, yaw=0.0):
        P = S.at(np.stack([x, y, 0 * u + .02], 1)); g = track_frame(np.full(m, TILT_S) + y, x)[0][:, 2]; r = rows_at(u, pid, np.column_stack([P[:, :2], g]), np.full(m, float(yaw_from_heading(*heading_at(TILT_S)[:2]))) + yaw, 11.0 * u, roll=a, air=P[:, 2] - g, buzz=True); return r
    for i, pid in enumerate(G["tilt"]):
        t = K[i]; y = (-3.5, 1.4, -1.6, 2.0)[i] + .5 * np.sin(1.4 * u + i) + np.clip(t0 - u, 0, None) * -3.0; x0 = (1.8, .9, -.6, -1.7)[i]; w = u_of(u, t0 + .1, t); x = x0 + (5.55 - x0) * w ** 2.4 + 2.2 * after(u, t); r = on_slab(pid, y, np.clip(x, -5, 7.6), yaw=-.9 * w ** 1.5 + .25 * np.sin(8 * u + i) * w); tau = after(u, t); r[:, 4] -= np.minimum(4.9 * tau ** 2 + .8 * tau, 3.4 + 0 * u) * (u > t); r[:, 6] += 1.4 * ease(u_of(tau, 0, .5)); karts[pid] = r; helm[pid] = 1.3 * np.sin(9 * u + i) * w
    for i, pid in enumerate([9, 25, 41, 38]):                                                  # who holds on, high on the slab, and gets off in front
        y = -7.0 - 3.0 * i + 7.5 * u; x = -3.0 - .5 * (i % 2) + 0 * u; r = on_slab(pid, np.clip(y, -8.0, 8.0), x, yaw=.35 * u_of(u, t0, t0 + 1)); flat = Gd.drive(pid, TILT_S + y, x); w = ease(u_of(np.abs(y), 8.0, 9.6)); karts[pid] = r * (1 - w)[:, None] + flat * w[:, None]
    x = u / u[-1]; q = ease(u_of(u, t0 - .2, K[1])); c = tp_arr(TILT_S + 14.5 - 3.0 * ease(x), 6.4 - 1.0 * ease(x), 2.3 + 2.0 * np.sin(np.pi * x)); tgt = tp_arr(TILT_S + .5, 1.3 + .7 * q, .9); SO, SS = spikes(u, -9.0, 3); L, P = glow(tp_arr(TILT_S + 2.0, 6.0, .7), 1300.0 + 200 * np.sin(7 * u)); O = {**Gd.objects(), "tilter": S.put(), **SO, **L}
    p = make("l_tilt", f, ta, karts, look(c, tgt, 26.0), [(t0, .05, .3)] + [(t, .028, .14) for t in K] + [(t0 + .2 * k, .010, .12) for k in range(1, 16)], preset=sunset(TILT_S, 160, 11.0), bank=-.06 - .16 * q, objects=O, object_scale=SS, lights=P, helmet_yaw=helm); p.at = list(zip(G["tilt"], K)); return p


GAP_S, GAP = ROW0 + 8.0 * 8 - 1.0, 13.0                    # where the ramp ends, metres of lava behind it


def leap_plan():
    """A slab stands up like a ramp. Everybody jumps; three do not make it."""
    f, ta, u = shot_frames("l_jump"); m = len(u); t = au("l_jump", "leap"); X = [au("l_jump", "splash", k) for k in range(3)]; Gd = Ground(u, -9.0, {}, .4, hide={(r, c) for r in range(7, 13) for c in range(3)}); v = 15.5; pit, H0, LEN = .20, 1.85, 9.0; R = on_track(np.full(m, GAP_S - LEN / 2 + .1), 0.0, H0 - LEN / 2 * math.sin(pit) + .03 * np.sin(3 * u), pit); D = on_track(np.full(m, GAP_S + GAP + 13.0), 0.0, .75 + .03 * np.sin(2 * u), 0.0); karts = {}; s0 = GAP_S - v * t

    def jump(pid, gap, lat, vz=6.2, vs=v, die=None):
        s = s0 + v * u - gap; tj = t + gap / v; tau = after(u, tj); s = np.where(u < tj, s, GAP_S + vs * tau); top = np.interp(s, [GAP_S - 14, GAP_S - LEN, GAP_S], [.55, .30, H0]); z = H0 + vz * tau - 4.9 * tau ** 2; land = .75; p = np.where(u < tj, pit * u_of(s, GAP_S - LEN - 1, GAP_S - LEN + 1), 0.0)
        if die is None:
            T = (vz + math.sqrt(vz ** 2 + 4 * 4.9 * (H0 - land))) / 9.8; z = np.where(tau > T, land + .30 * hump((tau - T) / .32), z); p = np.where(u >= tj, pit + .12 - .36 * u_of(tau, 0, T), p) * (tau < T)
        else:
            T = die - tj; vv = GAP - 2.6; k = np.clip(tau / T, 0, 1); s = np.where(u < tj, s, GAP_S + (4.5 + vv * .45 + pid % 3) * k); z = np.where(u < tj, z, H0 * (1 - k) + 5.6 * k * (1 - k) + .15 * k - 1.6 * ease(u_of(u, die, die + .9))); p = np.where(u >= tj, pit - .95 * k - .5 * u_of(u, die, die + .8), p)
        return drive(u, pid, s, lat, air=np.where(u < tj, top, z), pitch=smooth(p, .03), roll=.10 * np.sin(6 * tau + pid) * (u >= tj) * (1 if die is None else 2.2))
    for pid, gap, lat in ((COWBOY, -5.5, -2.9), (G["rope"][0], -9.0, -1.4), (21, -2.0, 2.4), (15, .8, -1.2), (30, 3.0, 3.3), (46, 21.0, .5), (29, 31.0, -2.4)):
        karts[pid] = jump(pid, gap, lat)
    for i, (pid, gap, lat) in enumerate(zip(G["jump"], (7.0, 11.5, 16.0), (.9, -2.4, 2.4))):
        karts[pid] = jump(pid, gap, lat, die=X[i])
    near = 1 - ease(u_of(u, .25, t + .1)); x = u / u[-1]; e = ease(u_of(u, t - .6, X[2] + .2)); c = tp_arr(GAP_S + 17.5 - 1.5 * e, 6.3 - .8 * e, 1.7 + 1.5 * np.sin(np.pi * x) + 3.4 * near); tgt = tp_arr(GAP_S + 1.0 - 9.0 * near + 6.5 * ease(u_of(u, t + .3, X[0])), .3, 2.6 - 1.5 * ease(u_of(u, t + .5, X[0]))); SO, SS = spikes(u, -9.0, 2); L, P = glow(tp_arr(GAP_S + 6.0, 1.0, .6), 1700.0 + 200 * np.sin(8 * u)); O = {**Gd.objects(), "ramp": R.put(), "far": D.put(), **SO, **L}; O.pop("spike1", None), O.pop("spike3", None), O.pop("spike5", None)
    tb = X[2] + .25; tau = after(u, tb); sb = GAP_S - 6.0 + 17.0 * tau; hb = .4 + 9.5 * tau - 4.9 * tau ** 2; F = on_track(sb, -1.6, hb); air = (np.stack([2.9 + 0 * u, .6 + .4 * np.sin(6 * u), 2.4 + 0 * u], 1), np.stack([-2.9 + 0 * u, .9 + 0 * u, 2.0 + .4 * np.sin(6 * u)], 1)); B = pose(F, u, HERO, 4.3, lean=.45, hands=air, fists=(False, False), feet=[F.at((1.0, 1.7, 1.9)), F.at((-1.0, -1.6, 1.3))], toes=(.3, -.7), head=(-.2, 0)); d = bot_props(B, m); on = u > tb
    for q, w_ in d.pop("objects").items():
        w_[:, 7] = w_[:, 7] * on; O[q] = w_
    karts[HERO] = B.kart; d.pop("points")
    p = make("l_jump", f, ta, karts, look(c, tgt, 24.0 + 9.0 * near), [(t + .05 * k, .008, .1) for k in range(6)] + [(q, .045, .18) for q in X], preset=sunset(GAP_S, 150, 11.0), bank=.10 * np.sin(2 * np.pi * x), vis={HERO: on}, objects=O, object_scale=SS, lights=P, helmet_yaw={k: .8 * np.sin(4 * u + k) for k in karts}, **d); p.at = list(zip(G["jump"], X)); return p


# ============================================================================================ the rope
def chain(a, b, n, sag):
    """n points from a to b (m, 3) with a sag: rows of the shape of a cord."""
    w = np.linspace(0, 1, n); P = a[:, None] * (1 - w)[None, :, None] + b[:, None] * w[None, :, None]; P[:, :, 2] -= np.asarray(sag)[:, None] * 4 * (w * (1 - w))[None]; return P.reshape(len(a), -1)


def ring(c, r, tilt, n, turn):
    """A loop round c (m, 3), radius r, leaning."""
    q = np.linspace(0, 2 * np.pi, n, endpoint=False); A = q[None] + turn[:, None]; P = np.stack([np.cos(A) * r[:, None], np.sin(A) * r[:, None], np.sin(A - turn[:, None]) * (r * tilt)[:, None]], 2) + c[:, None]; return P.reshape(len(c), -1)


def rope_props(u, F, hand, loop, r, turn, sag, tilt=.18, hat_up=0.0, on=True):
    m = len(u); sh = F.at((.20, -.24, .70)); el = .5 * (sh + hand) + .10 * F.R[:, :, 0]; w0 = obj(m, np.zeros((m, 3)), vis=on); near = loop.copy(); d = hand - loop; near = loop + d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * r[:, None]
    return {"rope": w0, "noose": w0, "arm17": w0}, {"rope": chain(hand, near, 22, sag), "noose": ring(loop, r, tilt, 18, turn), "arm17": np.stack([sh, .5 * (sh + el), el, hand], 1).reshape(m, -1)}


HEAD = (0.0, -.34, .99)                                 # top of the helmet, in the frame of a kart


def rope_plan():
    """The one who came across puts on a hat, and swings a loop over it."""
    f, ta, u = shot_frames("c_rope"); m = len(u); s0, v = 4110.0, 16.0; run = s0 + v * u; F = on_track(run, -.2 + .1 * np.sin(1.8 * u), 0.0); th = au("c_rope", "hat"); w = ease(u_of(u, th - .10, th + .22)); karts = {COWBOY: drive(u, COWBOY, run, -.2 + .1 * np.sin(1.8 * u)), **pack(u, run, [(21, 6.0, 2.2), (15, 9.0, -2.0), (30, 12.0, .6), (46, 15.0, 2.4), (29, 18.0, -2.4), (9, 22.0, 1.0), (25, 25.0, -.8), (41, 28.0, 2.0), (G["rope"][0], -9.5, .4)])}
    a = 2 * np.pi * 1.9 * after(u, th); hand = F.at(np.stack([.42 + .06 * np.cos(a), -.30 + .06 * np.sin(a), 0.85 + .55 * w], 1)); r = .10 + .62 * w; loop = F.at(np.stack([.30 + .22 * np.cos(a), -.30 + .22 * np.sin(a), 1.10 + .80 * w], 1)); O, S = rope_props(u, F, hand, loop, r, a, .05 + 0 * u, .22, on=u > th - .15); drop_ = .9 * (1 - ease(u_of(u, th - .55, th - .20), "in")); O["hat"] = F.put(np.stack([0 * u, 0 * u + HEAD[1], HEAD[2] - .04 + drop_ + .04 * hump(u_of(u, th - .2, th))], 1), (0, .10 * np.sin(5 * u), 0), vis=u > th - .56)
    e = ease(u / u[-1]); c = tp_arr(run + 5.6 - 1.7 * e, 1.9 - 1.5 * e, .70 + .35 * e); tgt = tp_arr(run - .2, -.1, .95 + .35 * w); return make("c_rope", f, ta, karts, look(c, tgt, 23.0 + 3.0 * e), [(th, .02, .14)], preset=sunset(s0, 150, 12.0), bank=.10 * np.cos(1.6 * u), objects=O, shape=S, helmet_yaw={COWBOY: .5 * hump((u - .3) / .9)}, fill_light=np.full(m, 1.0))


def yank_plan():
    """The loop flies, closes round the driver in front, and pulls them out over the camera. The kart drives on alone, for a moment."""
    f, ta, u = shot_frames("c_yank"); m = len(u); s0, v = 4150.0, 16.0; run = s0 + v * u; tl, tc, ty, tx = au("c_yank", "loop"), au("c_yank", "catch"), au("c_yank", "yank"), au("c_yank", "crash"); vic = G["rope"][0]; F = on_track(run, -.5, 0.0); sv = run + 5.6 + .9 * hump(u_of(u, tc, ty)) + 5.0 * after(u, ty); lv = .35 + .2 * np.sin(2.3 * u) * (u < ty) + 6.4 * ease(u_of(u, ty + .15, tx + .05), "in"); n = int(np.argmin(np.abs(u - tx))); road = drive(u, vic, sv, lv)
    V = on_track(sv, np.where(u < ty, lv, .35), 0.0); a = 2 * np.pi * 1.9 * u; seat = V.at((0, -.32, .66)); w = ease(u_of(u, tl, tc)); hand0 = F.at(np.stack([.42 + .06 * np.cos(a), -.30 + .06 * np.sin(a), 1.40 + 0 * u], 1)); back = ease(u_of(u, ty - .12, ty + .10)); hand = blend(hand0, F.at((.48, -.55, .95)), back); over = F.at(np.stack([.30 + .22 * np.cos(a), -.30 + .22 * np.sin(a), 1.90 + 0 * u], 1)); tau = after(u, ty); iy = int(np.argmin(np.abs(u - ty)))
    x = np.clip(tau / 1.25, 0, 1); body = seat[iy] + (F.at((1.2, -3.5, .30)) - seat[iy]) * x[:, None]; body[:, 2] += 3.3 * 4 * x * (1 - x) * (1 - .25 * x); body[:, 2] += .35 * np.abs(np.sin(9 * after(u, ty + 1.25))) * np.exp(-after(u, ty + 1.25) / .25); loop = np.where((u < ty)[:, None], blend(over, seat, w) + np.outer(1.5 * hump(w), [0, 0, 1.0]), body + [0, 0, .05]); r = .72 - .44 * ease(u_of(u, tc - .05, tc + .12)); O, S = rope_props(u, F, hand, loop, r, a * (1 - w), .55 * (1 - ease(u_of(u, tc, ty))) * w + .3 * u_of(tau, .2, .8), .18)
    O["hat"] = F.put(np.stack([0 * u, 0 * u + HEAD[1], 0 * u + HEAD[2] - .04], 1), (-.12 * back, 0, 0)); yaw = float(yaw_from_heading(*heading_at(s0)[:2])); kind = np.floor(tau / .07).astype(int) % 8
    for k in range(8):
        O[f"fly31_{k}"] = obj(m, body + [0, 0, .0], (-4.5 * x, 0, yaw + np.pi * .9 + 1.5 * x), 1.0, (u >= ty) & (kind == k))
    H, r_ = heading_at(s0), -track_frame(s0)[2][0]; karts = {COWBOY: drive(u, COWBOY, run, -.5, pitch=.05 * hump((u - ty + .1) / .5)), vic: splice(road, tumbling(u, vic, after(u, tx), road[n, :3], road[n, 3], H * 9.0 - r_ * 2.5 + [0, 0, 7.5], (5.0, 12.0, 3.0), road[n, 2], np.pi), u > tx), **pack(u, run, [(21, 7.0, 2.4), (15, 10.0, -2.3), (30, 13.5, .8), (46, 17.0, 2.5)])}
    x_ = u / u[-1]; q = ease(u_of(u, tl, tc)); z = ease(u_of(u, ty + .50, tx + .05)); c = tp_arr(run - 4.4 + .8 * q + 4.6 * z, 1.5 - .5 * q + .2 * z, 1.95 - .35 * z); tgt = tp_arr(run + 1.8 + 1.8 * q + 1.5 * z + 6.0 * z * u_of(u, ty, tx), -.15 + .2 * q + 5.0 * z, 1.05 + .5 * hump(u_of(u, ty, ty + 1.0)))
    p = make("c_yank", f, ta, karts, look(c, tgt, 25.0), [(tc, .02, .1), (ty, .03, .14), (tx, .06, .22)], preset=sunset(s0, 20, 12.0), bank=-.10 + .18 * ease(x_), objects=O, shape=S, hide_parts={vic: {k: u >= ty for k in ("driver", "helmet")}}, helmet_yaw={vic: 1.4 * np.sin(8 * u) * u_of(u, tc, tc + .2)}, points={"body": body}, fill_light=np.full(m, .7)); return p


# ============================================================================================ the rocket
def fight_plan():
    """Three side by side, door to door. Far behind them two eyes light up."""
    f, ta, u = shot_frames("m_fight"); m = len(u); s0, v = 4120.0, 18.0; run = s0 + v * u; R3 = G["rocket"]; b = .15 * np.abs(np.sin(2 * np.pi * 1.4 * u)); karts = {R3[0]: drive(u, R3[0], run + .9 * np.sin(2.1 * u), -1.45 - b, roll=-.05 * np.sin(8 * u)), R3[1]: drive(u, R3[1], run + .9 * np.sin(2.1 * u + 2.1), .05 + .5 * b * np.sin(9 * u)), R3[2]: drive(u, R3[2], run + .9 * np.sin(2.1 * u + 4.2), 1.55 + b, roll=.05 * np.sin(8 * u))}; dt = .42; T = -.5 + dt * np.arange(12); B = walker(u, T, s0 - 27.0 + v * T, hips=4.1, lean=.34, lift=1.2, lag=.6, pump=1.2, head=(.12 * np.sin(2 * u), -.05))
    karts.update(pack(u, run, [(k, -9.0 - 2.4 * i, (2.4, -2.3, 0)[i % 3]) for i, k in enumerate([12, 40, 49])])); d = bot_props(B, m); O = d.pop("objects"); x = u / u[-1]; a = -.95 + 1.35 * ease(x); c = tp_arr(run + 5.0 * np.cos(a) + .4, 4.4 * np.sin(a), .52 + .5 * ease(x)); tgt = tp_arr(run - 1.2, 0.0, 1.2 + .5 * ease(x)); p = make("m_fight", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 24.5), [(k / 2.8, .010, .07) for k in range(8)] + [(t, .012, .1) for t in T if t > 0], preset=sunset(s0, 150, 12.0), bank=.18 * np.cos(1.5 * u), objects=O, helmet_yaw={R3[0]: .9 * hump((u - .4) / .8), R3[1]: 1.0 * np.sin(3.5 * u), R3[2]: -.9 * hump((u - 1.2) / .8)}, **d); p.bot = B; return p


def fire_plan():
    """Its right arm comes up beside the camera; the mouth of the launcher; fire."""
    f, ta, u = shot_frames("m_fire"); m = len(u); s0, v = 4170.0, 9.0; t, tf = au("m_fire", "aim"), au("m_fire", "fire"); dt = .5; T = -.6 + dt * np.arange(9); w = ease(u_of(u, 0, t + .22)); rc = kick(u, tf, .14); S = s0 + v * T; s, *_ = gait(u, T, S, lag=.8); far = tp_arr(s + 60.0, -1.0, .8); hr = np.stack([2.3 - .55 * w, .7 + 2.15 * w - .8 * rc, -.7 + 2.35 * w + .25 * rc], 1); hl = np.stack([-2.2 + 0 * u, 1.0 + .3 * w, -.4 + .3 * w], 1); B = walker(u, T, S, hips=4.35, lean=.12, lag=.8, hands=(hr, hl), pump=0.0, head=(-.08 * w, -.10), twist=.25 * w - .25 * rc); M = B.ends["mouth_r"]; D = B.F.R[:, :, 1]; i = int(np.argmin(np.abs(u - tf))); tau = after(u, tf)
    q = np.where((u < tf)[:, None], M - .75 * B.ends["dir_r"], M[i] + D[i] * (26.0 * tau + 30.0 * tau ** 2)[:, None] + np.outer(-2.0 * tau, [0, 0, 1.0])); yaw = np.unwrap(np.arctan2(-D[:, 0], D[:, 1])); O = dict(B.O); O["rocket"] = obj(m, q, (-.06 * u_of(tau, 0, .2), 6 * tau, yaw), .92, u > t); d = bot_props(B, m); d.pop("objects"); e = ease(u_of(u, 0, tf)); z = ease(u_of(u, tf, u[-1])); c = B.F.at(np.stack([6.6 - 1.0 * e, 8.6 - 1.2 * e + 1.2 * z, 6.0 + .5 * e], 1)); tgt = B.F.at(np.stack([.9 + .3 * e, 1.9 + 1.3 * e, 6.9 + .20 * w], 1)); L, P = glow(M, 60.0 + 2600.0 * kick(u, tf, .18)); O.update(L)
    p = make("m_fire", f, ta, {HERO: B.kart}, look(c, tgt, 23.0), [(t, .02, .1), (tf, .060, .22)], preset=sunset(s0, 150, 12.0), bank=.12 - .1 * e, objects=O, lights=P, **d); p.bot = B; p.mouth = M; return p


def boom_plan():
    """Behind the rocket, faster and faster, three backs ahead."""
    f, ta, u = shot_frames("m_boom"); m = len(u); s0, v = 4215.0, 18.0; run = s0 + v * u; tb = au("m_boom", "boom"); R3 = G["rocket"]; rel = -21.0 * (1 - np.clip(u / tb, 0, 1) ** 1.15); O = {"rocket": on_track(run + rel - .2, .25 * np.sin(6 * u) * (1 - u_of(u, 0, tb)), 1.9 - 1.25 * ease(u_of(u, 0, tb)), roll=5 * u).put(vis=u < tb)}; b = .15 * np.abs(np.sin(2 * np.pi * 1.4 * u)); road = {R3[0]: drive(u, R3[0], run + .7, -1.45 - b), R3[1]: drive(u, R3[1], run + .1, .05), R3[2]: drive(u, R3[2], run + 1.3, 1.55 + b)}; karts = {}; H, r_ = heading_at(s0), -track_frame(s0)[2][0]; n = int(np.argmin(np.abs(u - tb)))
    for k, vel, spin in ((0, H * 9 - r_ * 5.0 + [0, 0, 8.0], (5.0, -13.0, -3.0)), (1, H * 13 + r_ * .4 + [0, 0, 11.5], (10.0, 7.0, 2.0)), (2, H * 8 + r_ * 5.0 + [0, 0, 7.2], (4.0, 13.0, 3.0))):
        pid = R3[k]; karts[pid] = splice(road[pid], tumbling(u, pid, after(u, tb), road[pid][n, :3], road[pid][n, 3], vel, spin, road[pid][n, 2], np.pi), u > tb)
    karts.update(pack(u, run, [(k, -9.0 - 2.4 * i, (2.6, -2.5, 0)[i % 3]) for i, k in enumerate([12, 40, 49])])); q = ease(u_of(u, tb - .12, tb + .25)); c = tp_arr(run + rel * (1 - q) - 3.4 * (1 - q) - 7.5 * q, .9 - .5 * q, 2.3 - .9 * q); tgt = tp_arr(run + rel * .35 + 1.0, 0.0, .8 + .9 * q); L, P = glow(tp_arr(run + .5, 0.0, 1.4), 3500.0 * kick(u, tb, .22)); O.update(L)
    return make("m_boom", f, ta, karts, look(c, tgt, 22.0), [(k * .1, .006 + .002 * k, .07) for k in range(9)] + [(tb, .085, .28)], preset=sunset(s0, 25, 12.0), bank=.22 * np.sin(5.0 * u) * (1 - q), objects=O, lights=P)


# ============================================================================================ the tank
def tank(u, s, lat=0.0, turn=0.0, k=1.0, turret=0.0, recoil=0.0, treads=0.0, lift=0.0, drop=0.0, roll_s=None):
    """The brothers' karts inside the tank, as in race 2, but free to look the other way. k: 0 two karts .. 1 finished."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); s, lat, turn, k, tw, rc, tr = map(full, (s, lat, turn, k, turret, recoil, treads)); F = on_track(s, lat, 0.0, .10 * rc, 0.0, turn); yaw = np.unwrap(euler(F.R)[2]); on = k > .02                         # noqa: E731
    O = {"hull": F.put(vis=on)}; sc = {"hull": np.stack([np.ones(m), np.ones(m), np.maximum(k, .02)], 1)}; dist = full(s if roll_s is None else roll_s); S = {"tread_l": dist[:, None], "tread_r": dist[:, None]}
    for side, n in ((-1, "tread_l"), (1, "tread_r")):
        O[n] = F.put(np.stack([side * tr, 0 * u, 0 * u], 1), vis=on)
    T = Frame(F.at((0, -.95, 1.58)), F.R @ rot(np.zeros(m), np.zeros(m), tw)); O["cannon"] = T.put(np.stack([0 * u, -.42 * rc, full(drop)], 1), vis=on); a = F.at((0, .45, 0)); g = F.P[:, 2]; mk = rows_at(u, DRV, np.column_stack([a[:, :2], g]), yaw, dist, buzz=False); mk[:, 4] = .33 * k; b = T.at(np.stack([0 * u, .25 - .30 * rc, 0 * u], 1)); hk = rows_at(u, GUN, np.column_stack([b[:, :2], g]), yaw + tw, dist, buzz=False); hk[:, 4] = b[:, 2] - g + .24 + full(lift)
    return {DRV: mk, GUN: hk}, O, S, sc, T


WHEELS = ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"); no_wheels = lambda m, on=True: {p: {w: np.broadcast_to(on, (m,)) for w in WHEELS} for p in (GUN, DRV)}                       # noqa: E731
LAST = G["tank"]


def face_plan():
    """The camera runs backwards before thirty karts, and the robot fills the sky behind them."""
    f, ta, u = shot_frames("t_face"); m = len(u); s0, v = 4130.0, 17.0; run = s0 + v * u; dt = .40; T = -.5 + dt * np.arange(12); hr = np.stack([2.6 + 0 * u, 1.6 + .4 * np.sin(4 * u), .2 + .3 * np.sin(5 * u)], 1); B = walker(u, T, s0 - 19.0 + (v + 2.5) * T, hips=4.05, lean=.44, lift=1.25, lag=.6, hands=(hr, hr * [-1, 1, 1]), pump=.4, fists=(False, False), head=(0, .08)); who = [51, 23, 26, 59, 49, 40, 12, 35, 44, 42, 54, 45, 38, 9, 25, 41, 21, 15, 30, 46, 29, COWBOY] + LAST; karts = pack(u, run, [(k, .6 + .72 * i, (-2.4, 1.9, -.4, 2.9, -1.5, .9)[i % 6]) for i, k in enumerate(who)], .35, .9)
    d = bot_props(B, m); O = d.pop("objects"); e = ease(u / u[-1]); c = tp_arr(run + 6.4 + 1.8 * e, -2.0 + 3.6 * e, .62 + 1.0 * e); tgt = tp_arr(run - 7.0, 0.0, 3.4); p = make("t_face", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 26.0), [(t, .034, .12) for t in T if t > 0], preset=sunset(s0, 150, 12.0), bank=-.13 + .22 * e, objects=O, helmet_yaw={k: 2.5 * hump((u - .1 * (k % 9)) / 1.1) * (1 if k % 2 else -1) for k in who}, **d); p.bot = B; return p


TURN_S, TURN_V = 4205.0, 19.0


def turn_plan():
    """In front, the two brothers. A look at each other; the handbrake; they stand the other way round."""
    f, ta, u = shot_frames("t_turn"); s0 = TURN_S; td = au("t_turn", "drift"); w = ease(u_of(u, td, td + .85)); x = after(u, td); s = s0 + TURN_V * np.minimum(u, td) + TURN_V * .62 * (1 - np.exp(-x / .42)); karts = {}
    for k, sg in ((GUN, -1), (DRV, 1)):
        karts[k] = drive(u, k, s + (.35 if k == DRV else 0) * np.cos(np.pi * w), sg * (1.05 + .55 * np.sin(np.pi * w))); r = karts[k]; r[:, 3] = float(yaw_from_heading(*heading_at(s0)[:2])) + sg * np.pi * w; r[:, 6] += .10 * sg * np.sin(np.pi * w); r[:, 8] = -.5 * sg * np.sin(np.pi * w)
    karts.update(pack(u, s - 15.0 - 1.0 * u + 3.0 * w, [(k, 3.4 * i, (2.5, -2.6)[i % 2]) for i, k in enumerate(LAST[:4])])); e = ease(u_of(u, 0, td)); a = .35 - .85 * e + 1.25 * w; c = tp_arr(s + (5.4 - 1.0 * e) * np.cos(a) * (1 - 1.75 * ease(u_of(u, td + .15, td + 1.0)) * 0), 5.2 * np.sin(a), .55 + .5 * w); tgt = tp_arr(s - .3, 0.0, .70)
    return make("t_turn", f, ta, karts, look(c, tgt, 25.0), [(td, .035, .3), (td + .8, .02, .14)], preset=sunset(s0, 150, 12.0), bank=.10 * np.sin(2 * u) + .18 * np.sin(np.pi * w), helmet_yaw={GUN: -1.1 * hump((u - .35) / .85), DRV: 1.1 * hump((u - .35) / .85)}, beam_light=np.column_stack([tp_arr(s - .2, 0.0, .9), 120.0 + 200.0 * w]))


TANK_S = 4300.0


def tank_plan():
    """Three blows: the armour from below, the tracks from both sides, the gun from above."""
    f, ta, u = shot_frames("t_tank"); m = len(u); A = [au("t_tank", "clack", k) for k in range(3)]; pop = lambda t, d=.22: np.clip(1 + 1.9 * (np.clip((u - t + d) / d, 0, 1) - 1) ** 3 + .9 * (np.clip((u - t + d) / d, 0, 1) - 1) ** 2, 0, None) * (u > t - d); k = pop(A[0]); j = ease(u_of(u, 0, A[2])); lift = 2.6 * hump(j) * (j < 1) - 1.9 * (1 - j)               # noqa: E731
    karts, O, S, sc, T = tank(u, TANK_S, 0.0, np.pi, k, treads=3.4 * (1 - ease(u_of(u, A[1] - .24, A[1]), "in")), lift=lift, drop=3.5 * (1 - ease(u_of(u, A[2] - .30, A[2]), "in"))); a0 = drive(u, GUN, np.full(m, TANK_S), -.95); w = ease(u_of(u, 0, .35)); g = karts[GUN]; g[:, :2] = a0[:, :2] * (1 - w)[:, None] + g[:, :2] * w[:, None]; b0 = drive(u, DRV, np.full(m, TANK_S), .95); q = ease(u_of(u, 0, .16)); karts[DRV][:, :2] = b0[:, :2] * (1 - q)[:, None] + karts[DRV][:, :2] * q[:, None]
    for n in ("tread_l", "tread_r"):
        O[n][:, 7] = u > A[1] - .26
    O["cannon"][:, 7] = u > A[2] - .32; e = ease(u / u[-1]); a = np.pi + .85 - 1.05 * e; R = 6.4 - .9 * e; c = tp_arr(TANK_S + R * np.cos(a), R * np.sin(a), .95 - .30 * e); tgt = tp_arr(TANK_S - .2, 0.0, 1.35 + .1 * e); return make("t_tank", f, ta, karts, look(c, tgt, 23.0), [(A[0], .025, .1), (A[1], .035, .12), (A[2], .055, .18)], preset=sunset(TANK_S, 30, 12.0), bank=.10 - .18 * e, objects=O, shape=S, object_scale=sc, hide_parts=no_wheels(m, u > A[0]), beam_light=np.column_stack([tp_arr(TANK_S + 0 * u, 0.0, 1.2), 420.0 * np.exp(-u / .5)]), fill_light=np.full(m, .8))


def volley(name, first, cam, who, v=13.0, far=None):
    """Shots `first` and `first` + 1 of the tank, which stands at TANK_S and looks back at the race. who: [(kart, distance to the tank at its hit, lat, throw)]."""
    f, ta, u = shot_frames(name); m = len(u); Fi = [au(name, "shots", first + k) for k in (0, 1)]; Bo = [au(name, "booms", first + k) for k in (0, 1)]; rc = sum(kick(u, t, .13) for t in Fi); L = [w[2] for w in who]; aimd = [float(np.arctan2(l_, d - 1.0)) for _, d, l_, _ in who]; tw = path(u, [0, Fi[0] - .05, Fi[0] + .12, Fi[1] - .05, u[-1] + .01], [aimd[0] + .15, aimd[0], aimd[0], aimd[1], aimd[1]]); karts, O, S, sc, T = tank(u, TANK_S - .3 * 0, 0.0, np.pi, 1.0, turret=tw, recoil=rc); H, r_ = heading_at(TANK_S), -track_frame(TANK_S)[2][0]; sh = obj(m, np.zeros((m, 3)), vis=False); boom = []
    for k, (pid, d, l_, (side, on, up, spin)) in enumerate(who):
        t = Bo[k]; road = drive(u, pid, TANK_S - d + v * (u - t), l_ + weave(u, pid, .12, 1.1) * np.clip(t - u, 0, 1)); n = int(np.argmin(np.abs(u - t))); P = road[n, :3] + [0, 0, .5]; boom.append(P); karts[pid] = splice(road, tumbling(u, pid, after(u, t), road[n, :3], road[n, 3], r_ * side + H * on + [0, 0, up], spin, road[n, 2], np.pi), u > t); i = int(np.argmin(np.abs(u - Fi[k]))); M = T.at((0, 2.6, .30))[i]; w = u_of(u, Fi[k], t); q = M + np.outer(w, P - M); dr = P - M; on_ = (u >= Fi[k]) & (u < t); s_ = obj(m, q, (float(np.arctan2(dr[2], np.hypot(*dr[:2]))), 0, float(np.arctan2(-dr[0], dr[1]))), 1.25); sh[on_] = s_[on_]
    O["shell"] = sh; c, tgt, lens, bank = cam(u, T, karts); g = sum(kick(u, t, .10) for t in Fi); P = T.at((0, 3.0, .4)); Q = np.array(boom)[(u > (Bo[0] + Bo[1]) / 2).astype(int)] + [0, 0, .8]; b = sum(kick(u, t, .20) for t in Bo); O["glow2"], O["glow"] = obj(m, P), obj(m, Q); p = make(name, f, ta, karts, look(c, tgt, lens), [(t, .030, .12) for t in Fi] + [(t, .045, .18) for t in Bo], preset=sunset(TANK_S, 30 if first % 4 == 0 else 150, 12.0), bank=bank, objects=O, shape=S, object_scale=sc, hide_parts=no_wheels(m), lights={"glow2": 900.0 * g, "glow": 1800.0 * b}, helmet_yaw={w[0]: 1.2 * np.sin(8 * u) for w in who}, fill_light=np.full(m, .6)); p.T, p.boom, p.Fi, p.Bo = T, boom, Fi, Bo; return p


def shots1_plan():
    def cam(u, T, karts):                                                                   # over the shoulder of the gunner
        e = ease(u / u[-1]); return tp_arr(TANK_S + 5.2 - .8 * e, 1.5 - 2.2 * e, 3.4 - .3 * e), tp_arr(TANK_S - 9.0, -.1, 1.25), 30.0, .06 * np.sin(3 * u)
    return volley("t_fire1", 0, cam, [(LAST[0], 11.5, 1.6, (4.0, -2.0, 8.0, (4.0, 12.0, 2.0))), (LAST[1], 10.0, -1.7, (-4.0, 0.0, 8.8, (3.0, -13.0, -2.0)))])


def shots2_plan():
    def cam(u, T, karts):                                                                   # beside the gun: the shells leave past the camera
        e = ease(u / u[-1]); return tp_arr(TANK_S - 3.6 + 1.6 * e, 2.9 - 1.1 * e, .75 + .7 * e), tp_arr(TANK_S - 11.5, .3 - 1.8 * e, 1.7), 23.0, -.14 + .24 * e
    return volley("t_fire2", 2, cam, [(LAST[2], 11.6, .9, (-3.0, 2.0, 8.0, (5.0, -12.0, 2.0))), (LAST[3], 10.4, -1.2, (-1.2, 0.5, 7.4, (9.0, 6.0, -2.0)))])


def shots3_plan():
    def cam(u, T, karts):                                                                   # behind the last two; the second goes over the camera in slow motion
        t = au("t_fire3", "booms", 1 + 4); e = ease(u_of(u, 0, t)); z = ease(u_of(u, t, u[-1])); return tp_arr(TANK_S - 17.5 + 2.6 * e + 6.0 * z, -2.3 + 1.4 * e, .62 + .3 * z), tp_arr(TANK_S - 5.0 - 1.2 * z, 0.0, 1.35 + 1.1 * hump(u_of(u, t, u[-1]))), 26.0, .12 * np.sin(2.2 * u)
    return volley("t_fire3", 4, cam, [(LAST[4], 9.5, 1.5, (4.5, 2.0, 8.0, (4.0, 12.0, 3.0))), (LAST[5], 9.0, -.5, (.6, -6.5, 10.5, (11.0, 7.0, 1.0)))], v=11.0)


def face_off_plan():
    """What is left of the race stands aside: the robot on one end of the road, the tank on the other."""
    f, ta, u = shot_frames("e_face"); m = len(u); st = 4270.0; F = on_track(np.full(m, st - 13.0), 0.0, 0.0); ts = st + 9.0; karts, O, S, sc, T = tank(u, ts, 0.0, np.pi, 1.0, turret=.03 * np.sin(2 * u)); w = ease(u_of(u, 1.4, 2.1)); hr = np.stack([2.4 - .4 * w, .9 + 1.1 * w, -.7 + 1.3 * w + .03 * np.sin(3 * u)], 1); hl = np.stack([-2.5 + 0 * u, .8 + .2 * w, -.6 + .4 * w], 1); B = pose(F, u, HERO, 4.55 + .06 * np.sin(2.4 * u), lean=.14 + .08 * w, hands=(hr, hl), head=(0.0, -.30 + .03 * np.sin(2 * u)), feet=[F.at((1.35, .5, .75)), F.at((-1.35, -.4, .75))]); d = bot_props(B, m); O.update(d.pop("objects")); sc.update({}); d["hide_parts"].update(no_wheels(m)); rest = [k for k in LEFT if k not in (HERO, GUN, DRV)]; yaw = float(yaw_from_heading(*heading_at(st)[:2]))
    for i, k in enumerate(rest):
        sg = 1 if i % 2 else -1; s = st - 8.5 + 1.55 * (i // 2) * 1.0; r = drive(u, k, np.full(m, s), sg * 4.1, air=.012 * np.abs(np.sin(2 * np.pi * 9 * u + k))); r[:, 3] = yaw + sg * 1.25; karts[k] = r
    e = ease(u / u[-1]); c = tp_arr(ts + 7.4 - 1.6 * e, 2.6 - 2.3 * e, 2.7 + .8 * e); tgt = tp_arr(st - 9.0, 0.0, 3.5 + .3 * e); helm = {k: (1 if i % 2 else -1) * 1.1 * np.sin(1.7 * u + .3 * i) for i, k in enumerate(rest)}; L, P = glow(B.eyes + F.R[:, :, 1] * 1.5, 220.0 + 300.0 * w); O.update(L); d["points"]["robot"] = B.C.at((0, 1, 0))
    p = make("e_face", f, ta, {HERO: B.kart, **karts}, look(c, tgt, 25.0), [(1.75, .02, .3)], preset=sunset(st, 150, 11.0), bank=.05 * np.sin(1.2 * u), objects=O, shape=S, object_scale=sc, helmet_yaw=helm, lights=P, **d); p.bot = B; return p


def standing():
    """All 59: [(kart, points or None)], the 25 by points, then the last one out first."""
    return [(p, POINTS[p]) for p in LEFT] + [(p, None) for p in sorted(OUT_AT, key=lambda p: -OUT_AT[p])]


# ======================================================================================== particles
CHIP = dict(size=(.05, .09, .02, .04), life=(.4, 1.0), drag=1.0, grav=7.0, alpha=1.0)
ROCK = dict(size=(.10, .20, .06, .12), life=(.6, 1.3), drag=.6, grav=9.0, alpha=1.0)
PUFF = dict(size=(.25, .5, .9, 1.9), life=(.5, 1.2), drag=2.4, grav=-.2, alpha=.85)


def splash(rng, q, t, k=1.0):
    """Lava thrown up by a kart that goes in; then smoke."""
    q = np.asarray(q, float) * [1, 1, 1]; z = np.zeros(3); return [_burst(rng, q, z, t, int(90 * k), "flame", (2, 8.5), (.12, .30, .05, .14), (.4, 1.0), drag=.6, grav=9.0, alpha=1.0), _burst(rng, q, z, t, int(60 * k), "spark", (4, 12), **SPARK), _burst(rng, q, z, t, int(40 * k), "gold", (3, 9), **ROCK), _burst(rng, q + [0, 0, .4], [0, 0, 1.5], t + .15, int(26 * k), "smoke", (.6, 2.6), (.3, .6, 1.0, 1.9), (.9, 2.0), drag=1.4, grav=-1.2, alpha=.85)]


def embers(rng, p, s0, s1, rate=60, half=8.0):
    """Sparks that rise from the lava all through the shot."""
    out = []
    for t in np.arange(p.t[0] - 1.0, p.t[-1], 1 / 15):
        n = rng.poisson(rate / 15)
        for _ in range(n):
            out.append(fx.spawn(rng, 1, tp_arr(rng.uniform(s0, s1), rng.uniform(-half, half), .2)[0], [rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(1.5, 4.0)], t, (.8, 1.9), (.05, .10, .02, .04), "flame" if rng.random() < .5 else "gold", drag=.3, grav=-.5, alpha=1.0))
    return out


def pipes(rng, p, B, a, b, rate=90):
    """Fire and smoke from the four exhausts on its back."""
    out = []; m = len(p.t); v = np.gradient(np.array(B.pipes), p.t, axis=1) if m > 2 else np.zeros((4, m, 3))
    for i in np.flatnonzero((p.t >= a) & (p.t <= b)):
        for k in range(4):
            n = rng.poisson(rate / FPS); q = B.pipes[k][i]; out += [fx.spawn(rng, n, q, v[k][i] * .8 + [0, 0, 4.5], p.t[i], (.10, .28), (.16, .26, .05, .10), "flame", drag=1.0, grav=0, alpha=1.0, spread=.06, vspread=(.5, .5, 1.2))]
            if i % 3 == 0:
                out.append(fx.spawn(rng, 1, q, v[k][i] * .4 + [0, 0, 2.5], p.t[i], (.5, 1.1), (.2, .35, .7, 1.3), "smoke", drag=1.4, grav=-.4, alpha=.75, spread=.1, vspread=(.4, .4, .5)))
    return out


def steps(rng, p, B, k=1.0, kind="dust"):
    """Dust, stones and sparks where its feet come down."""
    out = []; t0 = p.t[0]
    for i, t in enumerate(B.T):
        if 0 <= t <= p.t[-1] - t0:
            j = int(np.argmin(np.abs(p.t - t0 - t))); q = B.O["bot_foot_" + "rl"[i % 2]][j, :3] - [0, 0, .65]; out += [_burst(rng, q, [0, 0, .3], t0 + t, int(34 * k), kind, (3, 8), **PUFF), _burst(rng, q, [0, 0, .5], t0 + t, int(26 * k), "gravel", (3, 8), **ROCK), _burst(rng, q, [0, 0, 0], t0 + t, int(26 * k), "spark", (3, 10), **SPARK)]
    return out


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); at = lambda t: int(np.argmin(np.abs(p.t - t))); B = getattr(p, "bot", None); fwd = heading_at(4200.0); O = p.props.get("objects", {})       # noqa: E731
    if B is not None:
        out += pipes(rng, p, B, t0 if n != "y_morph" else A("clanks", 3), end, 90 if n != "y_roar" else 200)
        if hasattr(B, "T"):
            out += steps(rng, p, B, 1.3 if n == "r_stomp" else .8)
    if n == "g_grid":
        for k in GRID[:9] + GRID[20:59:4]:
            out += _smoke(p, k, rng, t0, end, 8)
    elif n == "g_engine":
        q = O["eng_block"][0, :3]
        for i in range(4):
            v = O[f"eng_bang{i}"][:, 7] > .5; on = np.flatnonzero(v & ~np.roll(v, 1))
            for j in on:
                out.append(_burst(rng, O[f"eng_bang{i}"][j, :3], [0, 0, 0], p.t[j], 16, "spark", (.6, 2.4), (.01,) * 4, (.12, .3), drag=1.0, grav=4.0, alpha=1.0))
    elif n == "g_flame":
        s, lat = slot(0); q = tp_arr(s - 1.05, lat + .28, .34)[0]; h = heading_at(s)
        for k in range(3):
            t = A("puffs", k)
            for d in np.arange(0, .16, .008):
                out.append(fx.spawn(rng, 5, q, -h * (5.5 + 2 * k), t + d, (.08, .22), (.07, .13, .02, .05), "flame", drag=2.0, grav=-.5, alpha=1.0, spread=.02, vspread=(.6, .6, .5)))
            out.append(_burst(rng, q - h * .5, -h * 1.5, t + .1, 10, "smoke", (.2, .9), (.08, .14, .3, .6), (.4, .9), drag=1.6, grav=-.5, alpha=.7))
        for k in GRID[:8]:
            out += _smoke(p, k, rng, A("go"), end, 160)
        out += _nitro(p, GUN, rng, A("go"), end, .8)
    elif n == "g_go":
        for k in GRID[:40]:
            out += _smoke(p, k, rng, t0, end, 40 if k in GRID[:14] else 14)
    elif n in ("g_lead", "r_dodge"):
        out += _nitro(p, GUN, rng, t0, end, .8) + _smoke(p, GUN, rng, t0, end, 26) + _smoke(p, DRV, rng, t0, end, 26)
    elif n in ("g_side", "g_air", "t_face", "y_walk", "l_run"):
        for k in [q for q in p.karts if q != HERO][:14]:
            out += _smoke(p, k, rng, t0, end, 12)
    elif n == "y_boost":
        for k in range(4):
            t = A("codes", k); q, v = _at(p, HERO, t); out += [_burst(rng, q, v, t, 70, ("boost", "gold", "flame", "boost")[k], (2, 8), **CHIP), _burst(rng, q, v, t, 50, "spark", (3, 9), **SPARK)]
        out += _nitro(p, HERO, rng, A("codes", 0), end, .9); q = A("quake")
        for t in np.arange(q - .3, end, .05):
            a, v = _at(p, HERO, t); out += [fx.spawn(rng, 4, a + [rng.uniform(-3, 3), rng.uniform(-3, 3), -.3], v * .6 + [0, 0, 3.5], t, (.5, 1.0), (.06, .14, .04, .08), "gravel", drag=.5, grav=9.0, alpha=1.0, spread=.4, vspread=(1.0, 1.0, 1.2)), fx.spawn(rng, 2, a + [rng.uniform(-3, 3), rng.uniform(-3, 3), -.3], v * .5 + [0, 0, 1.0], t, (.5, 1.0), (.2, .4, .8, 1.5), "dust", drag=2.0, alpha=.7, spread=.4, vspread=(.8, .8, .4))]
    elif n == "y_morph":
        core = p.props["points"]["core"]
        for k in range(5):
            t = A("clanks", k); q = core[at(t)]; out += [_burst(rng, q + [0, 0, (-1.0, 0, .3, 1.4, 2.4)[k]], [0, 0, 0], t, 110, "spark", (4, 13), **SPARK), _burst(rng, q, [0, 0, 0], t, 40, "gold", (3, 9), **CHIP), _burst(rng, q * [1, 1, 0] + [0, 0, p.karts[HERO][0, 2] + .2], [0, 0, 0], t, 26, "dust", (3, 8), **PUFF)]
        for t in np.arange(t0, A("clanks", 3), .03):
            q = core[at(t)]; a = rng.uniform(0, 6.28); out.append(fx.spawn(rng, 2, q + [2.2 * math.cos(a), 2.2 * math.sin(a), rng.uniform(-1, 1)], [-4 * math.cos(a), -4 * math.sin(a), 2.0], t, (.25, .5), (.07, .12, .03, .05), "boost", drag=.5, grav=0, alpha=1.0, spread=.2, vspread=(.6, .6, .6)))
    elif n == "y_roar":
        t = A("roar"); q = B.F.P[0]
        for k in range(10):
            a = 2 * np.pi * k / 10; out.append(_burst(rng, q + [2 * math.cos(a), 2 * math.sin(a), .2], [5 * math.cos(a), 5 * math.sin(a), 0], t, 10, "dust", (1, 3), **PUFF))
    elif n == "r_stomp":
        for i, pid in enumerate(G["stomp"]):
            t = A("stomp", i); q, v = _at(p, pid, t); out += explosion(rng, q, np.zeros(3), t, .7) + [_burst(rng, q, [0, 0, 1], t, 40, "gold", (3, 10), **CHIP)]
    elif n == "r_grab":
        for i in (0, 1):
            t = A("grab", i); q, _ = _at(p, G["thrown"][i], t); out += [_burst(rng, q, [0, 0, 1], t, 70, "spark", (3, 10), **SPARK), _burst(rng, q, [0, 0, .5], t, 30, "dust", (2, 6), **PUFF)]; out.append(_trail(p, G["thrown"][i], (0, 0, 0), rng, 40, "smoke", t, end, size=(.1, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8))
    elif n == "r_throw":
        for i in range(3):
            t = A("throw", i); q, v = _at(p, G["thrown"][i], t + .03); out += [_burst(rng, q, v * .5, t, 50, "spark", (3, 9), **SPARK), _trail(p, G["thrown"][i], (0, 0, .2), rng, 160, "smoke", t, end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8), _trail(p, G["thrown"][i], (0, 0, .2), rng, 160, "flame", t, end, size=(.14, .24, .04, .08), life=(.12, .3), drag=1.5, grav=0, alpha=1.0)]
    if n == "r_dodge":
        L = [(A("land", i), G["thrown"][i]) for i in range(3)]
    elif n == "r_hit":
        L = [(A("slam", i), G["thrown"][3 + i]) for i in (0, 1)]
    else:
        L = []
    for t, pid in L:
        q, _ = _at(p, pid, t); out += explosion(rng, q, fwd * 4, t, .8) + [_burst(rng, q, fwd * 5, t, 40, "gravel", (3, 9), **ROCK), _trail(p, pid, (0, 0, .2), rng, 150, "smoke", t0, end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8), _trail(p, pid, (0, 0, .2), rng, 140, "flame", t0, t, size=(.14, .24, .04, .08), life=(.12, .3), drag=1.5, grav=0, alpha=1.0)]
    if n == "r_hit":
        for i, k in enumerate(G["hit"]):
            t = float(act(OUT_AT[k])); q, v = _at(p, k, t); out += [_burst(rng, q, v * .5, t, 80, "spark", (3, 11), **SPARK), _burst(rng, q, v * .5, t, 36, "gold", (3, 9), **CHIP), _trail(p, k, (0, -.3, .2), rng, 60, "smoke", t, end, size=(.12, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    if n == "l_run":
        for i, nme in enumerate(CRACKS):
            v = O[nme][:, 7] > .5
            if v.any() and not v[0]:
                j = int(np.argmax(v)); out += [_burst(rng, O[nme][j, :3], [0, 0, 1], p.t[j], 40, "flame", (2, 7), (.12, .28, .05, .12), (.3, .8), drag=.7, grav=7.0, alpha=1.0), _burst(rng, O[nme][j, :3], [0, 0, 1], p.t[j], 24, "gravel", (3, 8), **ROCK)]
    elif n == "l_break":
        t = A("break"); q = tp_arr(ROW0 - 1.0, 0, .4)[0]; out += explosion(rng, q, np.zeros(3), t, 1.8)
        for r in range(ROWS):
            for c in range(3):
                tt = t0 + p.Gd.T[r]
                if tt < end:
                    q = tp_arr(ROW0 + 8.0 * r - 4.0, COLS[c], .4)[0]; out += [_burst(rng, q, [0, 0, 2.0], tt, 26, "flame", (2, 7), (.14, .32, .06, .14), (.4, .9), drag=.7, grav=7.0, alpha=1.0), _burst(rng, q, [0, 0, 2.0], tt, 14, "gravel", (3, 9), **ROCK), _burst(rng, q, [0, 0, .4], tt, 8, "dust", (2, 6), **PUFF)]
    if hasattr(p, "at"):
        out += embers(rng, p, *{"l_pool": (ROW0, ROW0 + 80), "l_tilt": (TILT_S - 14, TILT_S + 16), "l_jump": (GAP_S - 6, GAP_S + 22)}[n], 70)
        for k, t in p.at:
            q, _ = _at(p, k, t0 + t + (.30 if n != "l_jump" else .02)); out += splash(rng, [q[0], q[1], track_frame(4250.0)[0][0, 2] * 0 + p.karts[k][0, 2] + .25], t0 + t + (.30 if n != "l_jump" else .02), 1.2)
    if n == "c_rope":
        out += _smoke(p, COWBOY, rng, t0, end, 24)
    elif n == "c_yank":
        t, k = A("crash"), G["rope"][0]; q, v = _at(p, k, t); out += explosion(rng, q, v * .2, t, 1.6) + _smoke(p, COWBOY, rng, t0, end, 20); t = A("catch"); q, v = _at(p, k, t, (0, -.4, .9)); out.append(_burst(rng, q, v, t, 30, "gold", (1, 4), **CHIP)); t = A("yank"); q, v = _at(p, k, t, (0, -.4, .9)); out.append(_burst(rng, q, v * .8, t, 50, "gold", (2, 6), **CHIP))
    elif n == "m_fight":
        for k in range(6):
            t = t0 + (k + .5) / 2.8
            for side in (-.7, .7):
                q, v = _at(p, G["rocket"][1], t, (side, 0, .3)); out.append(_burst(rng, q, v * .9, t, 34, "spark", (2, 7), **SPARK))
        for k in G["rocket"]:
            out += _smoke(p, k, rng, t0, end, 20)
    elif n == "m_fire":
        t = A("fire"); i = at(t); q = p.mouth[i]; h = B.F.R[i, :, 1]; out += [_burst(rng, q, h * 7, t, 90, "flame", (2, 8), (.3, .6, .08, .2), (.15, .45), drag=3.0, grav=-1.0, alpha=1.0), _burst(rng, q, h * 3, t, 40, "smoke", (1, 6), (.4, .8, 1.2, 2.2), (.6, 1.4), drag=2.0, grav=-.5, alpha=.85), _burst(rng, q, h * 6, t, 110, "spark", (4, 13), **SPARK)]
        for j in range(i, len(p.t)):
            r = O["rocket"][j]; out += [fx.spawn(rng, 10, r[:3] - h * 1.3, -h * 6, p.t[j], (.08, .22), (.16, .3, .04, .08), "flame", drag=1.5, grav=0, alpha=1.0, spread=.06, vspread=(.8, .8, .8)), fx.spawn(rng, 5, r[:3] - h * 1.6, -h * 1.0, p.t[j], (.5, 1.2), (.2, .35, .8, 1.5), "smoke", drag=1.6, grav=-.2, alpha=.85, spread=.15, vspread=(.5, .5, .5))]
    elif n == "m_boom":
        t = A("boom")
        for j in range(0, at(t)):
            r = O["rocket"][j]; out += [fx.spawn(rng, 7, r[:3] - fwd * 1.25, fwd * 14, p.t[j], (.06, .16), (.14, .24, .03, .06), "flame", drag=1.5, grav=0, alpha=1.0, spread=.05, vspread=(.8, .8, .8)), fx.spawn(rng, 2, r[:3] - fwd * 1.5, fwd * 20, p.t[j], (.3, .6), (.10, .18, .4, .8), "smoke", drag=1.6, grav=-.2, alpha=.55, spread=.1, vspread=(.4, .4, .4))]
        q, v = _at(p, G["rocket"][1], t); out += explosion(rng, q, v * .35, t, 3.0) + [_burst(rng, q, v * .4, t, 60, "gravel", (4, 12), **ROCK)]
    elif n == "t_turn":
        t = A("drift")
        for k in (GUN, DRV):
            out += _smoke(p, k, rng, t0, t, 18) + _smoke(p, k, rng, t, min(t + 1.0, end), 420) + [_trail(p, k, (sx, -.6, .05), rng, 200, "spark", t, t + .8, size=(.01,) * 4, life=(.2, .5), drag=.8, grav=9.8, alpha=1.0) for sx in (-.5, .5)]
    elif n == "t_tank":
        q = tp_arr(TANK_S, 0, .6)[0]
        for k in range(3):
            t = A("clack", k); out += [_burst(rng, q + [0, 0, .5 * k], [0, 0, 0], t, 100, "spark", (4, 12), **SPARK), _burst(rng, q - [0, 0, .4], [0, 0, 0], t, 26, "dust", (3, 7), **PUFF), _burst(rng, q, [0, 0, 0], t, 34, "gold", (3, 9), **CHIP)]
    elif n.startswith("t_fire"):
        for k in (0, 1):
            i = int(np.argmin(np.abs(p.t - t0 - p.Fi[k]))); M = p.T.at((0, 2.7, .30))[i]; h = p.T.R[i, :, 1]; t = t0 + p.Fi[k]; out += [_burst(rng, M, h * 6, t, 50, "flame", (1, 6), (.22, .44, .06, .14), (.10, .32), drag=3.0, grav=0, alpha=1.0), _burst(rng, M, h * 3, t, 26, "smoke", (1, 4), (.3, .5, .8, 1.5), (.5, 1.1), drag=2.0, grav=-.4, alpha=.85), _burst(rng, M, h * 8, t, 60, "spark", (3, 9), **SPARK)]; out += explosion(rng, p.boom[k], fwd * 2, t0 + p.Bo[k], 1.7)
            pid = LAST[int(n[-1]) * 2 - 2 + k]; out.append(_trail(p, pid, (0, 0, .2), rng, 120, "smoke", t0 + p.Bo[k], end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8))
    return fx.Particles.concat(out) if out else None


PLANS = {"g_grid": grid_plan, "g_engine": engine_plan, "g_flame": flame_plan, "g_go": go_plan, "g_lead": lead_plan, "g_side": side_plan, "g_air": air_plan, "y_boost": boost_plan, "y_morph": morph_plan, "y_roar": roar_plan, "y_walk": walk_plan, "r_stomp": stomp_plan, "r_grab": grab_plan, "r_throw": throw_plan, "r_dodge": dodge_plan, "r_hit": hit_plan,
         "l_run": run_plan, "l_break": break_plan, "l_pool": pool_plan, "l_tilt": tilt_plan, "l_jump": leap_plan, "c_rope": rope_plan, "c_yank": yank_plan, "m_fight": fight_plan, "m_fire": fire_plan, "m_boom": boom_plan, "t_face": face_plan, "t_turn": turn_plan, "t_tank": tank_plan, "t_fire1": shots1_plan, "t_fire2": shots2_plan, "t_fire3": shots3_plan, "e_face": face_off_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
