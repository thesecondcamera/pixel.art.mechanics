"""Plans of the reel "Race 3, part 2" (config/race3_jungle.yaml): robot against tank, a jungle that takes ten, two monkeys, five
more, a tank that shoots backwards, two karts that become roller skates, one finger over the line.

Clock as in race3_robot, whose robot, tank and camera helpers are used here; the animals are in pkc_anim.beasts. The times of the
config are written "line of the voice + seconds" and resolved by `when`.
"""
from __future__ import annotations
import math

import numpy as np

from pkc_anim import beasts, fx
from pkc_anim import race3_robot as R
from pkc_anim import robot
from pkc_anim.formation import _at, _burst, _trail, drive, everywhere, heading_at, hump, obj, rows_at, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion, splice, tumbling
from pkc_anim.race1_part2 import _yaml, path, smooth
from pkc_anim.race2_part1 import Frame, on_track, rot
from pkc_anim.race3_part1 import after, kick, sunset, tp_arr
from pkc_anim.race3_robot import CHIP, PUFF, ROCK, bot_props, glow, look, no_wheels, pack, pipes, steps, tank, walker
from pkc_anim.robot import KART_K, pose
from pkc_anim.shots import FPS, LAP, Plan, frames_of, track_frame
from pkc_anim.story import u_of

import os
from pkc_anim.shots import ROOT


# ------------------------------------------------------------------------------------------- config
def when(x, T):
    """"a2+.55" -> the start of line a2 plus .55 s; numbers as they are; lists item by item."""
    if isinstance(x, (list, tuple)):
        return [when(q, T) for q in x]
    if isinstance(x, str):
        i = max(x.rfind("+"), x.rfind("-")); return round(T[x[:i]] + float(x[i:]), 4)
    return float(x)


def load_cfg():
    cfg = _yaml("config/race3_jungle.yaml", {}); T = {ln["id"]: float(ln["t"]) for ln in cfg["voice"]["lines"]}; cfg["events"] = {k: when(v, T) for k, v in cfg["events"].items()}; cfg["slow"] = [when(v, T) for v in cfg["slow"]]; cfg["music"]["clips"] = [when(v, T) for v in cfg["music"]["clips"]]
    S = cfg["shots"]; t0 = [when(s["t0"], T) for s in S] + [float(cfg["duration"])]
    for i, s in enumerate(S):
        s["t0"], s["t1"] = t0[i], t0[i + 1]
    for h in cfg.get("heroes") or []:
        h["t0"], h["t1"] = when(h["t0"], T), when(h["t1"], T)
    nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, R.N + 1)}; names["nbrothers"] = nick.get("brothers", "two"); names["hero"] = names[f"n{cfg['hero']}"]; d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names); ln["path"] = os.path.join(d, ln.get("file", ln["id"]) + ".wav"); ln["pops"] = [ln["t"] + p for p in ln.get("pops", ())]
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
    ev, G = cfg["events"], cfg["groups"]; out = {}
    for g, e in (("poop", ev["splat"]), ("panther", ev["pounce"]), ("banana", ev["slip"]), ("vines", ev["snag"]), ("monkey1", ev["ram"][:3]), ("monkey2", ev["ram"][3:]), ("tank", ev["booms"]), ("skates", ev["step"])):
        out |= dict(zip(G[g], e))
    cfg["out_at"] = out; cfg["drivers"] = {k: v for k, v in R.DRIVERS.items() if k in R.LEFT}; cfg["friends"] = R.CFG["friends"]; cfg["palette_hex"] = R.CFG["palette_hex"]; cfg["points"] = R.POINTS
    return cfg


CFG = load_cfg()
EV, OUT_AT, DRIVERS, POINTS, G = CFG["events"], CFG["out_at"], CFG["drivers"], CFG["points"], CFG["groups"]
HERO, GUN, DRV = CFG["hero"], CFG["gunner"], CFG["driver"]
LEFT = sorted((k for k in DRIVERS if k not in OUT_AT), key=lambda k: (-POINTS[k], k)); ORDER = LEFT + sorted(OUT_AT, key=lambda k: -OUT_AT[k])          # the classification
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = []
CLOCK = [tuple(x) for x in CFG["slow"]]
LOOKS = R.LOOKS
RS, TS = 4150.0, 4168.0                                  # where the robot and the tank face each other
J0, J1 = 4236.0, 4556.0                                  # the jungle
FL = LAP - 40.0                                          # the finish
BIRDS = range(5)
PROPS = {**robot.props(R.PAINT.get(HERO, {})), **beasts.SPEC, "plants": ("jungle", J0, J1, "plants"), "wood": ("jungle", J0, J1, "wood"), "dress": ("dress", 4040.0, 4212.0), "dress2": ("dress", 4584.0, 4700.0), "dress3": ("dress", 5240.0, FL + 60.0), "arch": ("arch",),
         "hull": ("tank_hull",), "tread_l": ("tread", -1), "tread_r": ("tread", 1), "cannon": ("cannon",), "shell": ("shell",), "glow": ("glow_lamp", "#FF7A2A"), "glow2": ("glow_lamp", "#FFD070"), "branch": ("branch",), "branch2": ("branch",), **{f"nana{i}": ("banana",) for i in range(5)}, **{f"poop{i}": ("poop",) for i in range(4)}, **{f"splat{i}": ("poop", True) for i in range(4)},
         **{f"vine{i}": ("cord", 16, .075, False, "#5C9A3C" if i % 2 else "#8FBE4A") for i in range(8)}, **{f"coil{i}": ("cord", 72, .070, False, "#8FBE4A" if i % 2 else "#6FAE44") for i in range(2)}, **{f"hang{i}": ("cord", 14, .085, False, "#5C9A3C") for i in range(2)}}


act = lambda t: _act(t, CLOCK)                                                                              # noqa: E731


def _act(t, clock):
    t = np.asarray(t, float); out = t.copy()
    for a, b, v in clock:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    if name == "w_win":
        k = t < EV["standing"] + .10; f, t = f[k], t[k]                                    # the classification covers the rest
    ta = act(t); return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


# the sky: embers at the face-off, green gold under the trees, pure gold at the end
DUSK, GOLDEN = R.EMBER, R.GOLDEN
GREEN = {"stops": [[-5, "#4E7A4A"], [0, "#D8E27A"], [3, "#C4DC78"], [8, "#A2C86C"], [16, "#7CB06A"], [30, "#5E9A7A"], [55, "#4A86A0"], [90, "#3E6CA8"]], "stops_away": [[-5, "#33583E"], [0, "#8CB466"], [3, "#7CA860"], [8, "#68985C"], [16, "#558A60"], [30, "#467C74"], [55, "#3E6C94"], [90, "#345A98"]]}
LEAFY = {"groups": {"vegetation": ["foliage", "grass", "ink", "light"], "grass": ["foliage", "grass", "ink"]}}


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, bank=None, objects=None, **props):
    r = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name))); m = len(f)
    if bank is not None:
        r[:, 2] += bank
    here = {"f": ("dress", "plants", "wood"), "j": ("plants", "wood", "dress"), "o": ("plants", "wood", "dress2"), "k": ("dress3",), "s": ("dress3",), "z": ("dress3", "arch"), "w": ("dress3", "arch")}[name[0]]; O = {n: obj(m, np.zeros((m, 3))) for n in here}
    if "arch" in O:
        O["arch"] = on_track(np.full(m, FL), .0, 0.0).put()
    O.update(objects or {}); w = {"f": .75, "o": .25, "k": .3, "s": .15, "z": .1, "w": 0.0}.get(name[0]); lo = {"sky": GREEN, **LEAFY} if w is None else {"sky": {k: [[e, R._mix(a, b, w)] for (e, a), (_, b) in zip(GOLDEN[k], DUSK[k])] for k in GOLDEN}, **(LEAFY if name[0] == "o" else {})}
    if name[0] in "fjo":                                                    # a bridge of advertising in the middle of the jungle
        props["hide_scene"] = ("collection:circuit_signs",)
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, r, preset=preset, props=dict(objects=O, **props), look_overrides=lo)


shade = lambda s, side=60, el=48.0: sunset(s, side, el, 15.0, .95)                                          # noqa: E731  light that falls through the leaves
RIVALS = [51, 23, 26, 59, 49, 40, 12, 35, 44, 42, 54, 45, 17, 38, 9, 25, 41, 15, 21, 29, 30, 46]


def alive(name, but=()):
    """Who is still in at the start of the shot, robot and tank aside."""
    t = SHOT[name]["t0"]; return [k for k in RIVALS if OUT_AT.get(k, 1e9) > t and k not in but]


def field(u, run, who, first=9.0, step=2.2, v=.22):
    return pack(u, run, [(k, first + step * i, (-2.4, 1.7, -.3, 2.9)[i % 4]) for i, k in enumerate(who)], v, .6)


def add_bot(B, m, O, **more):
    """The props of the robot, its parts put among the objects O; `more` updates per kart."""
    d = bot_props(B, m); O.update(d.pop("objects"))
    for k, v in more.items():
        d.setdefault(k, {}).update(v)
    return d


def beast(O, S, *parts):
    for o, s in parts:
        O.update(o); S.update(s)


# ============================================================================================ face to face
def crowd(u, rows=11):
    """The other twenty-two, in two rows beside the road, noses in."""
    yaw = float(yaw_from_heading(*heading_at(RS)[:2])); out = {}
    for i, k in enumerate(RIVALS):
        sg = 1 if i % 2 else -1; r = drive(u, k, np.full(len(u), RS + 1.0 + 1.62 * (i // 2)), sg * 4.35, air=.012 * np.abs(np.sin(2 * np.pi * 9 * u + k))); r[:, 3] = yaw + sg * 1.25; out[k] = r
    return out


def fighter(u, s, guard, blow_r, blow_l, hips=4.45, lean=.14, spread=1.35, head=(0, -.28)):
    """The robot stands and parries: arms at guard, thrown outwards by blow_r and blow_l (0..1)."""
    F = on_track(s, 0.0, 0.0); arm = lambda sg, w: blend(blend(np.broadcast_to([sg * 2.35, .9, -.6], (len(u), 3)), np.stack([sg * (.55 + .06 * np.sin(23 * u) * guard), 2.05 + 0 * u, .95 + .05 * np.sin(29 * u) * guard], 1), guard), np.broadcast_to([sg * 3.15, .75, 1.15], (len(u), 3)), w); return pose(F, u, HERO, hips, lean=lean, hands=(arm(1, blow_r), arm(-1, blow_l)), feet=[F.at((spread, .75, .75)), F.at((-spread, -.95, .75))], head=head, twist=.45 * (blow_l - blow_r) * -1)


def shell_rows(m, u, legs):
    """legs: (t0, t1, from, to, arc): the shell flies along each of them."""
    sh = obj(m, np.zeros((m, 3)), vis=False)
    for t0, t1, a, b, arc in legs:
        w = u_of(u, t0, t1); a, b = np.asarray(a, float), np.asarray(b, float); q = a + (b - a) * w[:, None]; q[:, 2] += arc * hump(w); d = b - a; on = (u >= t0) & (u < t1); s = obj(m, q, (np.arctan2(d[2] + arc * 4 * (1 - 2 * w), np.hypot(d[0], d[1])), 0, float(np.arctan2(-d[0], d[1]))), 1.9); sh[on] = s[on]
    return sh


def face_plan():
    """Near on the robot, which opens its arms and roars; then back, fast, to the gun that points at it. Around them, the others."""
    f, ta, u = shot_frames("f_face"); m = len(u); t = au("f_face", "roar"); w = ease(u_of(u, t - .30, t + .12)) * (1 - ease(u_of(u, 2.2, 2.8))); st = ease(u_of(u, 2.5, 3.0)); karts, O, S, sc, T = tank(u, np.full(m, TS), 0.0, np.pi, 1.0, turret=.05 * np.sin(1.7 * u) * (1 - st), recoil=.25 * hump((u - 2.9) / .4)); F = on_track(np.full(m, RS), 0.0, 0.0); sh = .05 * np.sin(2 * np.pi * 13 * u) * w
    arm = lambda sg: np.stack([sg * (2.35 + .9 * w - .9 * st), .85 + .9 * st, -.6 + 1.2 * w + 1.0 * st + sh], 1); B = pose(F, u, HERO, 4.55 - .20 * st + .05 * np.sin(2.4 * u), lean=.14 - .26 * w + .12 * st, hands=(arm(1), arm(-1)), head=(0, -.30 + .45 * w + sh), feet=[F.at((1.35, .6, .75)), F.at((-1.35, -.6, .75))]); karts.update(crowd(u)); karts[HERO] = B.kart; d = add_bot(B, m, O, hide_parts=no_wheels(m)); L, P = glow(B.eyes + F.R[:, :, 1] * 1.6, 160.0 + 700.0 * w); O.update(L)
    x = u / u[-1]; e = ease(x); c = tp_arr(TS + 6.8 - 1.4 * e, 2.7 - 1.5 * e, 2.5 + .7 * e); z = 1 - ease(u_of(u, 1.05, 1.85)); tgt = blend(tp_arr(np.full(m, RS), .5 * (1 - e), 4.3 + .3 * e), B.eyes.mean(0) + np.array([0, 0, -.7]), z); p = make("f_face", f, ta, karts, look(c, tgt, (29.0 + 4.0 * e) * (88.0 / 29.0 + .25 * u) ** z), [(t + .06 * k, .018, .10) for k in range(12)], preset=sunset(RS, 150, 11.0), bank=-.10 + .12 * e, objects=O, shape=S, object_scale=sc, lights=P, helmet_yaw={k: (1 if i % 2 else -1) * (.5 + .6 * np.sin(1.7 * u + .3 * i)) for i, k in enumerate(RIVALS)}, fill_light=np.full(m, .5), **d); p.bot = B; return p


def parry(name, k, side, cam):
    """Shot k: out of the gun, onto the forearm, and off to `side`."""
    f, ta, u = shot_frames(name); m = len(u); a, b, z = au(name, "fire", k), au(name, "hit", k), au(name, "bangs", k); rc = kick(u, a, .13); karts, O, S, sc, T = tank(u, np.full(m, TS), 0.0, np.pi, 1.0, recoil=rc); blow = ease(u_of(u, b - .05, b + .16), "out") * (1 - ease(u_of(u, b + .55, b + .95))); guard = ease(u_of(u, 0, a)); push = kick(u, b, .22); s = RS - 1.1 * ease(u_of(u, b, b + .25)); br, bl = (blow, 0 * u) if side > 0 else (0 * u, blow)
    B = fighter(u, s, guard, br, bl, 4.40 - .25 * guard - .20 * push, .16 - .30 * push, head=(-.35 * side * blow, -.25)); karts.update(crowd(u)); karts[HERO] = B.kart; d = add_bot(B, m, O, hide_parts=no_wheels(m)); i = int(np.argmin(np.abs(u - b))); hit = B.ends["hand_" + ("r" if side > 0 else "l")][i] + B.F.R[i, :, 1] * .5; M = T.at((0, 2.7, .30))[int(np.argmin(np.abs(u - a)))]; far = tp_arr(RS + (3.0 if side > 0 else 5.0), side * 15.0, 1.0)[0]; O["shell"] = shell_rows(m, u, [(a, b, M, hit, .3), (b, z, hit, far, 1.6)])
    O["glow2"], O["glow"] = obj(m, T.at((0, 3.0, .4))), obj(m, np.where((u < z)[:, None], hit, far + [0, 0, 1.5])); c, tgt, lens, bank = cam(u, u_of(u, b, z)); p = make(name, f, ta, karts, look(c, tgt, lens), [(a, .030, .12), (b, .060, .20), (z, .035, .18)], preset=sunset(RS, 150, 11.0), bank=bank, objects=O, shape=S, object_scale=sc, lights={"glow2": 900.0 * kick(u, a, .10), "glow": 2200.0 * kick(u, b, .12) + 3500.0 * kick(u, z, .20)}, fill_light=np.full(m, .6), helmet_yaw={q: (1 if j % 2 else -1) * .8 * np.sin(5 * u + j) for j, q in enumerate(RIVALS)}, **d)
    p.bot, p.T, p.blow, p.far = B, T, hit, far; return p


def first_plan():
    def cam(u, w):                                                                          # low, in front of it, on the side the shell leaves
        e = ease(u / u[-1]); return tp_arr(RS + 10.5 - .8 * e, -2.9 + .5 * e, 1.3 + .3 * e), tp_arr(RS, .3 + 1.6 * ease(w), 4.7), 22.5, -.10 + .12 * e
    return parry("f_first", 0, 1, cam)


def second_plan():
    def cam(u, w):                                                                          # over its shoulder: the shell comes at the camera
        e = ease(u / u[-1]); return tp_arr(RS - 8.6 + .6 * e, 3.6 - .8 * e, 8.6 - .4 * e), tp_arr(RS + 6.0, -.8 - 1.0 * ease(w), 4.3), 23.0, .12 - .16 * e
    return parry("f_second", 1, -1, cam)


SLIDE = 7.0


def third_plan():
    """The shell does not let go: it pushes the robot back along the road. Then both arms open, and it goes over the tank, far away."""
    f, ta, u = shot_frames("f_third"); m = len(u); a, b, y, z = au("f_third", "fire", 2), au("f_third", "hit", 2), au("f_third", "away"), au("f_third", "bangs", 2); rc = kick(u, a, .13); karts, O, S, sc, T = tank(u, np.full(m, TS), 0.0, np.pi, 1.0, recoil=rc); s = RS - 1.1 - SLIDE * ease(u_of(u, b, y - .1), "out"); hold = u_of(u, b, b + .05) * (u < y); strain = hold * (.5 + .5 * u_of(u, b, y)); blow = ease(u_of(u, y - .04, y + .18), "out"); q = ease(u_of(u, y - .5, y - .1)) * (u < y + .4)
    B = fighter(u, s, ease(u_of(u, 0, a)), blow, blow, 4.15 - .55 * strain + .35 * blow + .06 * np.sin(31 * u) * strain, .12 + .42 * strain - .55 * blow, 1.5, head=(.06 * np.sin(37 * u) * strain, -.10 + .35 * blow)); karts.update(crowd(u)); karts[HERO] = B.kart; d = add_bot(B, m, O, hide_parts=no_wheels(m)); fists = .5 * (B.ends["hand_r"] + B.ends["hand_l"]) + B.F.R[:, :, 1] * 1.15 + [0, 0, .35]; M = T.at((0, 2.7, .30))[int(np.argmin(np.abs(u - a)))]; ib, iy = (int(np.argmin(np.abs(u - x))) for x in (b, y)); far = tp_arr(J0 + 22.0, -9.0, 9.0)[0]
    sh = shell_rows(m, u, [(a, b, M, fists[ib], .3), (y, z, fists[iy - 1], far, 16.0)]); on = (u >= b) & (u < y); h = heading_at(RS); stuck = obj(m, fists + np.outer(.06 * np.sin(41 * u), h), (0, 7 * u, float(np.arctan2(h[0], -h[1]))), 1.9); sh[on] = stuck[on]; O["shell"] = sh
    x = u / u[-1]; go = ease(u_of(u, y, y + .55)); c = tp_arr(s + 7.6 + .8 * np.sin(u) - 15.5 * go, -4.7 + 2.0 * go, 1.5 + 6.5 * go); tgt = tp_arr(s + .6 + 22.0 * go, .1, 4.3 + 2.4 * go); O["glow2"], O["glow"] = obj(m, T.at((0, 3.0, .4))), obj(m, np.where((u < y + .1)[:, None], fists, far + [0, 0, 1.5])); fl = np.abs(np.sin(47 * u))
    p = make("f_third", f, ta, karts, look(c, tgt, 22.0), [(a, .03, .12), (b, .07, .2), (y, .06, .22), (z, .04, .25)] + [(q_, .012, .08) for q_ in np.arange(b + .1, y, .08)], preset=sunset(RS, 150, 11.0), bank=.10 - .14 * ease(x), objects=O, shape=S, object_scale=sc, lights={"glow2": 900.0 * kick(u, a, .10), "glow": (900.0 + 900.0 * fl) * on + 2500.0 * kick(u, y, .15) + 9000.0 * kick(u, z, .3)}, fill_light=np.full(m, .6), helmet_yaw={k: (1 if j % 2 else -1) * .7 * np.sin(4 * u + j) for j, k in enumerate(RIVALS)}, **d); p.bot, p.T, p.blow, p.far, p.fists = B, T, fists[ib], far, fists; return p


# ============================================================================================ the jungle
def flock(u, places, S0=0.0, hz=3.1, k=1.35):
    """places: (bird, s, lat, up, turn), arrays or numbers."""
    O = {}
    for i, s, lat, up, turn in places:
        F = on_track(np.broadcast_to(np.asarray(s, float), u.shape).copy(), lat, up + .10 * np.sin(2 * np.pi * hz * u + i), 0.0, 0.0, turn); F.k = k; O.update(beasts.bird(i, F, .75 * np.sin(2 * np.pi * hz * u + 1.7 * i) + .15))
    return O


def turn_plan():
    """Behind the tank there is no road any more: a green wall. It turns round and goes in, everybody after it."""
    f, ta, u = shot_frames("j_turn"); m = len(u); t = au("j_turn", "turn"); w = ease(u_of(u, t, t + 1.05)); x = after(u, t + .75); go = np.where(x < 1.6, .5 * 11.0 * x ** 2, .5 * 11.0 * 2.56 + 17.6 * (x - 1.6)); s = TS + go; karts, O, S, sc, T = tank(u, s, 0.0, np.pi * (1 - w), 1.0, turret=.5 * np.sin(np.pi * w), roll_s=s + 1.5 * np.sin(np.pi * w)); O_ = [k for k in RIVALS]; y0 = float(yaw_from_heading(*heading_at(RS)[:2]))
    for i, k in enumerate(O_):
        sg = 1 if i % 2 else -1; q = after(u, t + .9 + .055 * i); j = i // 2; adv = .5 * 9.0 * q ** 2; r = drive(u, k, RS + 7.0 - 1.62 * j + adv, sg * (4.35 - 2.4 * ease(u_of(q, 0, .9)))); r[:, 3] = y0 + (r[:, 3] - y0) + sg * 1.25 * (1 - ease(u_of(q, 0, .55))); karts[k] = r
    e = ease(u_of(u, t + .3, u[-1])); c = tp_arr(TS - 7.2 + 14.0 * e, 2.9 - 2.7 * e, 1.35 + 6.6 * e); tgt = tp_arr(TS + 2.0 + 46.0 * ease(u_of(u, t + .5, u[-1])), 0.0, 1.5 + 4.6 * hump(u_of(u, t + .2, u[-1] + 1.4))); O.update(flock(u, [(i, J0 - 14.0 + 5 * i - 4.0 * u, (-5.0, 3.5, -1.5, 6.0, .5)[i] + (.8 - .4 * i) * u, 9.0 + 1.1 * i + .8 * u, np.pi * .85 + .15 * i) for i in BIRDS]))
    return make("j_turn", f, ta, karts, look(c, tgt, 24.0 + 9.0 * e), [(t, .03, .2), (t + 1.0, .02, .15)], preset=sunset(RS, 40, 26.0, 9.0, .5), bank=.08 * np.sin(1.6 * u), objects=O, shape=S, object_scale=sc, hide_parts=no_wheels(m), fill_light=np.full(m, .4))


def enter_plan():
    """High among the birds, down to the road, while all of them come in under the trees; the robot last."""
    f, ta, u = shot_frames("j_enter"); m = len(u); s0, v = J0 + 2.0, 15.0; run = s0 + v * u; karts, O, S, sc, T = tank(u, run + 9.0, .2 * np.sin(1.5 * u), 0.0, 1.0); karts.update(field(u, run, alive("j_enter"), 3.0, 1.35)); Ts = -.5 + .42 * np.arange(16); B = walker(u, Ts, s0 - 42.0 + 7.3 * np.arange(16), hips=4.1, lean=.38, lift=1.2, lag=.6, pump=1.2); karts[HERO] = B.kart; d = add_bot(B, m, O, hide_parts=no_wheels(m)); e = ease(u / u[-1]); cs = s0 + 27.0 + 12.5 * u
    O.update(flock(u, [(0, cs - 4.2 - 1.0 * u, 1.0 - .7 * u, 7.0 - 3.2 * e, np.pi + .3), (1, cs - 6.5 + .8 * u, -1.6 + .3 * u, 6.3 - 1.8 * e, np.pi - .2), (2, cs - 9.0, 2.4, 6.6 - .5 * e, np.pi + .1), (3, cs - 11.0 + 1.0 * u, -3.0, 7.4, np.pi), (4, cs - 13.0, .6 + .5 * u, 7.0, np.pi - .1)])); c = tp_arr(cs, 1.6 - 1.2 * e, 7.6 - 5.6 * e); tgt = tp_arr(cs - 15.0 + 1.5 * e, 0.0, 3.4 - 1.6 * e)
    p = make("j_enter", f, ta, karts, look(c, tgt, 23.0), [(t, .012, .12) for t in Ts if t > 0], preset=shade(s0, 150, 42.0), bank=-.16 + .20 * e, objects=O, shape=S, object_scale=sc, fill_light=np.full(m, 1.0), **d); p.bot = B; return p


def slip(u, pid, t, s0, v, lat, side, turns, stop=11.0, off=6.2, **kw):
    """A kart that drives at v until time t, then turns round and round and slides off the road to `side`, into the leaves."""
    x = after(u, t); s = s0 + v * np.minimum(u, t) + stop * (1 - np.exp(-x * v / stop)); w = ease(u_of(x, .12, 1.15), "out"); L = lat + (side * off - lat) * w ** 1.6; r = drive(u, pid, s, lat); P = track_frame(s, L)[0]; r[:, :2] = P[:, :2]; r[:, 3] += side * -turns * 2 * np.pi * ease(u_of(x, 0, 1.25), "out"); r[:, 6] += side * .16 * hump(u_of(x, 0, .7)) + side * .35 * ease(u_of(x, .8, 1.2)); r[:, 4] += .28 * hump(u_of(x, .78, 1.12)); r[:, 5] += kw.get("pitch", 0) * ease(u_of(x, 0, .9)); return r


def poop_plan():
    """Five birds right over the pack; two bombs; two karts go off into the ferns, one on each side."""
    f, ta, u = shot_frames("j_poop"); m = len(u); s0, v = J0 + 40.0, 13.0; run = s0 + v * u; D = [au("j_poop", "drop", k) for k in (0, 1)]; X = [au("j_poop", "splat", k) for k in (0, 1)]; a, b = G["poop"]; lat = (-1.2, 1.5); gap = (.5, 3.4); karts = {}; O, sc = {}, {}
    for i, k in enumerate((a, b)):
        karts[k] = slip(u, k, X[i], s0 - gap[i], v, lat[i], (-1, 1)[i], 2.5, 15.0, 6.2); s_ = s0 - gap[i] + v * X[i] + .3; w = u_of(u, D[i], X[i]); q = tp_arr(s_ - v * (X[i] - u) * .55 * (u < X[i]), lat[i], 5.0 - 4.1 * w ** 2); O[f"poop{i}"] = obj(m, q, (0, 0, 0), 1.35, (u >= D[i]) & (u < X[i])); O[f"splat{i}"] = on_track(np.full(m, s_ + .6), lat[i], 0.0, turn=.7 * i).put(vis=u >= X[i], scale=1.25); z = ease(u_of(u, X[i], X[i] + .10), "out"); sc[f"splat{i}"] = np.stack([.3 + .7 * z, .3 + .7 * z, np.ones(m)], 1)
    late = after(u, X[1] + .6); fl = [(0, run - gap[0] + 1.0 + 3 * late, lat[0] + .4 * np.sin(2 * u), 5.0 + late, .1), (1, run - gap[1] + 1.2 + 3 * late, lat[1] + .3 * np.sin(2 * u + 1), 5.1 + late, -.1), (2, run - 1.5, -3.2 + .3 * u, 5.9, 0.0), (3, run + 1.8, 2.9 - .2 * u, 6.2, .1), (4, run - 6.0, .3, 6.4, 0.0)]; O.update(flock(u, fl)); karts.update(field(u, run, alive("j_poop", (a, b)), 13.0, 1.5)); last = au("j_poop", "topping"); kb = karts[b]; P_ = np.column_stack([kb[:, :2], kb[:, 2] + kb[:, 4] + 1.0]); il = int(np.argmin(np.abs(u - last))); w = u_of(u, last - .55, last); O["poop2"] = obj(m, P_[il] + np.outer(5.0 * (1 - w ** 2), [0, 0, 1.0]), (0, 0, 0), 1.6, (u >= last - .55) & (u < last)); O["splat2"] = obj(m, P_ + [0, 0, .05], (.15, .1, .4), .55, u >= last); fl[1] = (1, *fl[1][1:]); O.update(flock(u, [(4, s0 - gap[1] + v * X[1] + 9.0 + 2.0 * np.sin(1.5 * u), 7.0 - 1.2 * np.cos(1.5 * u), 6.6, -1.2)]))
    slid = lambda i, stop: s0 - gap[i] + v * np.minimum(u, X[i]) + stop * (1 - np.exp(-after(u, X[i]) * v / stop)); off_ = lambda i: lat[i] + ((-6.2, 6.2)[i] - lat[i]) * ease(u_of(after(u, X[i]), .12, 1.15), "out") ** 1.6; w = ease(u_of(u, X[1] - .30, X[1] + .15)); cs = s0 + 6.4 + v * np.minimum(u, X[1]) + 6.5 * (1 - np.exp(-after(u, X[1]) / .5))                      # noqa: E731
    both = s0 - 2.0 + v * u; g = ease(u_of(u, X[0] - .1, X[0] + .5)); aims = (both * (1 - g) + slid(0, 15.0) * g) * (1 - w) + slid(1, 15.0) * w; aim_ = (.1 * (1 - g) + .75 * off_(0) * g) * (1 - w) + off_(1) * w
    x = u / u[-1]; c = tp_arr(cs, .3 + 2.6 * ease(u_of(u, X[1], X[1] + .9)), 1.15 + .3 * np.sin(np.pi * x)); tgt = tp_arr(aims, aim_, path(u, [0, D[0], X[0], X[0] + .5, X[1], u[-1]], [2.7, 2.5, 1.5, 1.2, 1.3, 1.5])); return make("j_poop", f, ta, karts, look(c, tgt, 23.0), [(X[0], .035, .16), (X[1], .035, .16), (X[0] + 1.0, .02, .12), (X[1] + 1.0, .02, .12)], preset=shade(s0, 150), bank=.10 * np.sin(1.8 * u), objects=O, object_scale=sc, fill_light=np.full(m, 1.1), helmet_yaw={k: 1.4 * np.sin(9 * u + k) * (u > X[i]) for i, k in enumerate((a, b))})


CATK = 1.75


def cat_frame(s, lat, up=0.0, pitch=0.0, turn=0.0):
    F = on_track(s, lat, .74 * CATK + up, pitch, 0.0, turn); F.k = CATK; return F


def dark_plan():
    """Beside the first of its three: behind the trunks something runs as fast as the karts, and it has yellow eyes."""
    f, ta, u = shot_frames("j_dark"); m = len(u); s0, v = J0 + 96.0, 14.0; run = s0 + v * u; a, b, d = G["panther"]; karts = pack(u, run, [(a, 0.0, .3), (b, 4.6, 1.6), (d, 8.8, -.2)] + [(k, -5.0 - 3.2 * i, (1.8, -.6)[i % 2]) for i, k in enumerate(alive("j_dark", G["panther"])[:5])], .15, .6); near = ease(u_of(u, .6, u[-1])); F = cat_frame(run + 1.6 - .5 * np.cos(1.3 * u), -9.4 + 3.1 * near, .10 * np.abs(np.sin(2 * np.pi * 2.4 * u)), 0.0, 0.0); O, S = {}, {}; o, s, N = beasts.panther(F, 2.4 * u, 1.05, (-.55 + .2 * np.sin(2 * u), .02), .25 * hump(u_of(u, 1.6, 2.6))); beast(O, S, (o, s))
    e = ease(u / u[-1]); c = tp_arr(run + 2.4 - .8 * e, 5.0 - .6 * e, 1.35 + .15 * e); tgt = tp_arr(run + .6 + .5 * e, -4.5, 1.05); L, P = glow(N.at((0, .8, .25)), 60.0 + 20.0 * np.sin(9 * u)); O.update(L); return make("j_dark", f, ta, karts, look(c, tgt, 27.0 + 7.0 * e), preset=shade(s0, 235, 36.0), bank=.05 * np.sin(1.4 * u), objects=O, shape=S, lights=P, fill_light=np.full(m, 2.2), helmet_yaw={a: 1.2 * ease(u_of(u, 1.2, 1.7)), b: 1.0 * ease(u_of(u, 1.6, 2.1))}, points={"cat": N.P})


def pounce_plan():
    """Out of the trees onto the first, from there to the second, to the third."""
    f, ta, u = shot_frames("j_pounce"); m = len(u); s0, v = J0 + 138.0, 13.5; run = s0 + v * u; X = [au("j_pounce", "pounce", k) for k in range(3)]; V = G["panther"]; rel = ((0.0, -.9), (-5.0, 1.3), (-10.0, -.8)); road = {k: drive(u, k, run + g, l_ + weave(u, k, .10, .9)) for k, (g, l_) in zip(V, rel)}; karts = {}; H, r_ = heading_at(s0), -track_frame(s0)[2][0]; on = lambda i, t: tp_arr(s0 + v * t + rel[i][0], rel[i][1], .74 * CATK + .75)[0]                                          # noqa: E731
    for i, k in enumerate(V):
        t = X[i]; n = int(np.argmin(np.abs(u - t))); dip = -.10 * hump(u_of(u, t, t + .18)); sg = (-1, 1, -1)[i]; tt = t + .16; j = int(np.argmin(np.abs(u - tt))); fly = tumbling(u, k, after(u, tt), road[k][j, :3], road[k][j, 3], r_ * sg * 4.6 + H * 6.0 + [0, 0, 5.2 + .8 * i], ((3.0, 9.0, 3.0), (-4.0, -11.0, -3.0), (5.0, 12.0, 2.0))[i], road[k][j, 2], np.pi); road[k][:, 4] += dip; karts[k] = splice(road[k], fly, u > tt)
    key = [(max(X[0] - 1.05, -.2), tp_arr(s0 + v * max(X[0] - 1.05, -.2) - 2.0, -9.5, .74 * CATK)[0]), (X[0] - .55, tp_arr(s0 + v * (X[0] - .55) - 1.0, -6.6, .74 * CATK + .1)[0]), *((X[i], on(i, X[i])) for i in range(3)), (X[2] + .42, tp_arr(s0 + v * X[2] - 6.6, .4, .74 * CATK)[0]), (X[2] + 2.6, tp_arr(s0 + v * X[2] + 9.0, .5, .74 * CATK)[0])]; P = np.zeros((m, 3)); re = 0 * u; pit = 0 * u
    for (t0, a), (t1, b) in zip(key, key[1:]):
        w = u_of(u, t0, t1); arc = 1.5 if t1 <= X[2] and t0 >= X[0] - .6 else (1.0 if t0 == X[2] else 0.0); q = (u >= t0) | (t0 == key[0][0]); P = np.where(q[:, None], a + (b - a) * w[:, None] + np.outer(arc * hump(w), [0, 0, 1.0]), P); re = np.where(q, np.sin(np.pi * np.clip(w, 0, 1)) ** .5 * (arc > 0), re); pit = np.where(q, .55 * (1 - 2 * w) * (arc > 0), pit)
    dv = np.gradient(smooth(P[:, 0], .05), ta), np.gradient(smooth(P[:, 1], .05), ta); yaw = np.unwrap(yaw_from_heading(*dv)); F = Frame(P, rot(pit, 0 * u, smooth(yaw, .06)), CATK); O, S = {}, {}; o, s, N = beasts.panther(F, 2.6 * u, 1.0, (0, -.05), .35 + .65 * sum(hump(u_of(u, t - .30, t + .25)) for t in X), re); beast(O, S, (o, s)); karts.update(field(u, run, alive("j_pounce", V), -14.0, -2.2))
    back = path(u, [0, X[0], X[1], X[2], X[2] + .5, u[-1]], [.5, -.5, -4.5, -9.0, -12.0, -12.0 - 9.0 * (u[-1] - X[2] - .5)]); x = u / u[-1]; c = tp_arr(run + 7.6 + .8 * back, 2.0 - 2.4 * ease(x), 1.05 + .6 * np.sin(np.pi * x)); tgt = tp_arr(run - 1.0 + back, path(u, [0, X[0] - .5, X[0], X[1], X[2], u[-1]], [-2.6, -2.2, -.7, .8, -.5, .3]), 1.5); return make("j_pounce", f, ta, karts, look(c, tgt, 30.0), [(t, .05, .16) for t in X] + [(t + .75, .02, .1) for t in X], preset=shade(s0, 150), bank=.12 * np.sin(2.4 * u), objects=O, shape=S, fill_light=np.full(m, 1.3), helmet_yaw={k: 1.8 * ease(u_of(u, X[i] - .5, X[i] - .1)) for i, k in enumerate(V)}, points={"cat": N.P})


BEAR_S, BEAR_K = J0 + 196.0, 2.35


def bear_rows(u, s, lat, turn, up=1.0, arms=0.0, jaw=0.0, head=(0, 0), lift=0.0, scared=0.0):
    F = on_track(np.broadcast_to(np.asarray(s, float), u.shape).copy(), lat, 0.0, turn=turn); F.k = BEAR_K; h = []
    for sg in (1, -1):
        a = np.stack([sg * (.42 + .28 * arms), .30 + .10 * arms, .55 + .55 * up + .55 * arms + .04 * np.sin(17 * u + sg) * arms], 1); h.append(blend(a, np.stack([sg * .20 + 0 * u, .22 + 0 * u, 1.80 + .02 * np.sin(30 * u + sg)], 1), np.broadcast_to(np.asarray(scared, float), u.shape)))
    return beasts.bear(F, .52 + .32 * up, h, head, jaw, lean=.10 + .55 * (1 - up), lift=lift), F


def bear_plan():
    """From behind the tank, which slides to a stop: a bear gets up in the middle of the road, and is as high as a house."""
    f, ta, u = shot_frames("j_bear"); m = len(u); a, b = au("j_bear", "rise"), au("j_bear", "bellow"); up = ease(u_of(u, a, a + .45)); roar_ = ease(u_of(u, b - .15, b + .05)) * (1 - ease(u_of(u, b + .9, b + 1.2))); stop = 12.0 * np.exp(-u / .42); karts, O, S, sc, T = tank(u, BEAR_S - 6.6 - stop, -1.5, .10 * hump(u_of(u, 0, 1.0)), 1.0, recoil=-.6 * hump(u_of(u, .2, .9))); o, F = bear_rows(u, BEAR_S, .5, np.pi, up, roar_, roar_, (.06 * np.sin(25 * u) * roar_, .10 * roar_ - .10)); O.update(o)
    for i, k in enumerate([23, 26, 59, 49]):
        karts[k] = drive(u, k, BEAR_S - 6.0 - 2.6 * i - stop * (1 + .1 * i), (2.0, 3.4, 1.4, 3.0)[i], pitch=-.09 * hump(u_of(u, .1, .9)))
    e = ease(u / u[-1]); c = tp_arr(BEAR_S - 13.5 - .55 * stop + 1.4 * e, 1.0 - .7 * e, 1.5 - .5 * e); tgt = tp_arr(BEAR_S - .5, .3, 1.7 + .55 * up); return make("j_bear", f, ta, karts, look(c, tgt, 36.0 + 5.0 * e), [(b + .07 * k, .018, .10) for k in range(12)], preset=shade(BEAR_S, 130), bank=-.08 + .10 * e, objects=O, shape=S, object_scale=sc, hide_parts=no_wheels(m), fill_light=np.full(m, 1.3), helmet_yaw={26: .4 * np.sin(20 * u) * (u > b), 23: .4 * np.sin(22 * u) * (u > b)})


def bigger_plan():
    """The other way round: behind the karts somebody bends down to the bear. The bear remembers something at home."""
    f, ta, u = shot_frames("j_bigger"); m = len(u); l_, q = au("j_bigger", "loom"), au("j_bigger", "flee"); run = ease(u_of(u, q, q + 1.0), "in"); near = ease(u_of(u, .1, l_)); sc_ = ease(u_of(u, l_ + .15, l_ + .45)); karts, O, S, sc, T = tank(u, np.full(m, BEAR_S - 6.6), -2.6, 0.0, 1.0); o, F = bear_rows(u, BEAR_S - .4 * near, .9 + 9.0 * run, np.pi - 1.3 * ease(u_of(u, q - .1, q + .15)), 1.0, .35 * (1 - near), .55 * sc_, (.05 * np.sin(33 * u) * sc_, .25 * near), .18 * np.abs(np.sin(14 * u)) * (u > q), sc_); O.update(o)
    for i, k in enumerate([23, 26, 59, 49]):
        karts[k] = drive(u, k, np.full(m, BEAR_S - 5.2 - 2.6 * i), (3.6, 4.0, 3.4, 4.1)[i])
    W = on_track(np.full(m, BEAR_S - 10.5), .2, 0.0); g = np.stack([2.5 + .2 * near, 1.2 + .5 * near, -1.0 - .4 * near], 1); B = pose(W, u, HERO, 4.35 - .75 * near, lean=.25 + .55 * near, hands=(g, g * [-1, 1, 1]), head=(.10 * np.sin(2 * u) * (1 - near), .22 * near - .08), feet=[W.at((1.45, .9, .75)), W.at((-1.45, -.7, .75))], fists=(False, False)); karts[HERO] = B.kart; d = add_bot(B, m, O, hide_parts=no_wheels(m)); L, P = glow(B.eyes + W.R[:, :, 1] * 1.4, 200.0 + 900.0 * ease(u_of(u, l_ - .1, l_ + .1))); O.update(L)
    e = ease(u_of(u, 0, l_)); c = tp_arr(BEAR_S + 6.0 - .6 * e, -1.5 + .3 * e, 1.9 - .7 * e); tgt = tp_arr(BEAR_S - 6.0, .3, 2.2 + 2.7 * e); p = make("j_bigger", f, ta, karts, look(c, tgt, 22.0), [(l_, .05, .25)], preset=shade(BEAR_S, 150), bank=.06 - .08 * e, objects=O, shape=S, object_scale=sc, lights=P, fill_light=np.full(m, 1.3), **d); p.bot = B; return p


MONK_S, MK = J0 + 232.0, 1.55
SEAT = -2.9


def tree_monkey(u, O, S, toss=(), n="m1", s=MONK_S, lat=SEAT, z=4.0, right=True, face=np.pi):
    """A monkey on a branch over the road; it throws with its right hand at the times `toss`. Returns the hand, world."""
    B = on_track(np.full(len(u), s), lat - 5.0 if right else lat + 5.0, z - .30, turn=0.0 if right else np.pi); O["branch" if n == "m1" else "branch2"] = B.put(); m = len(u); F = on_track(np.full(m, s), lat, z + .30 + .05 * np.abs(np.sin(7 * u)), turn=face + (.25 if right else -.25)); F.k = MK; w = sum(ease(u_of(u, t - .32, t - .10)) * (u < t - .02) for t in toss) if len(toss) else 0 * u; o = sum(ease(u_of(u, t - .02, t + .06)) * (1 - ease(u_of(u, t + .12, t + .40))) for t in toss) if len(toss) else 0 * u
    h = blend(blend(np.broadcast_to([.30, .30, .35], (m, 3)), np.broadcast_to([.36, -.28, .72], (m, 3)), np.clip(w, 0, 1)), np.broadcast_to([.16, .56, .30], (m, 3)), np.clip(o, 0, 1)); l_ = np.stack([-.34 + 0 * u, .16 + 0 * u, .50 + .18 * np.sin(11 * u)], 1); beast(O, S, beasts.monkey(n, F, (h, l_), ((.16, .34, -.12), (-.16, .34, -.12)), (.25 * np.sin(5 * u), .10 * np.sin(8 * u)), .10 + .30 * np.clip(o, 0, 1), 4 * u)); return F.at(h), F


def thrown_banana(u, i, t0, t1, a, b, O, arc=1.3, vis_until=9e9):
    """A banana from a (world) at t0 to b at t1, turning; it lies there until vis_until."""
    m = len(u); w = u_of(u, t0, t1); q = a + (b - a) * w[:, None]; q[:, 2] += arc * hump(w); O[f"nana{i}"] = obj(m, q, (9 * w, 13 * w, 1.0 + 5 * w), 1.9, (u >= t0) & (u < vis_until))


def monkey_plan():
    """Face to face with the one who throws; far below, the karts that will find it."""
    f, ta, u = shot_frames("j_monkey"); m = len(u); t = au("j_monkey", "toss", 0); O, S = {}, {}; hand, F = tree_monkey(u, O, S, [t]); i = int(np.argmin(np.abs(u - t))); O["nana0"] = obj(m, hand + [0, 0, .12], (0, .5, 1.0), 1.7, (u > .25) & (u < t)); e = ease(u / u[-1]); c = tp_arr(MONK_S - 4.6 + .9 * e, -1.3 - .7 * e, 5.2 - .25 * e); thrown_banana(u, 1, t, t + .45, hand[i], c[i] + (tp_arr(MONK_S - 9.0, 1.2, 4.8)[0] - c[i]) * 1.0, O, .5, t + .45)
    for k in range(2, 5):
        O[f"nana{k}"] = on_track(np.full(m, MONK_S + .1), SEAT - .55 - .32 * (k - 2), 4.12, 0, 0, .4 * k).put(scale=1.4)
    karts = field(u, MONK_S - 60.0 + 15.0 * u, [*G["banana"], *alive("j_monkey", G["banana"])][:9], 0.0, 2.4); tgt = tp_arr(MONK_S, SEAT + .15, 4.95); return make("j_monkey", f, ta, karts, look(c, tgt, 27.0), [(t, .012, .1)], preset=shade(MONK_S, 190, 40.0), bank=.10 - .16 * e, objects=O, shape=S, fill_light=np.full(m, 1.6), points={"monkey": F.at((0, 0, .6))})


def banana_plan():
    """Three bananas, three karts: one goes left, one turns over forwards, one goes right."""
    f, ta, u = shot_frames("j_banana"); m = len(u); X = [au("j_banana", "slip", k) for k in range(3)]; V = G["banana"]; v = 13.0; s_ = [MONK_S + 5.0, MONK_S + 9.0, MONK_S + 13.0]; lat = (-1.3, .9, 1.9); T = [au("j_banana", "toss", 1), au("j_banana", "toss", 1) + .30, au("j_banana", "toss", 2)]; O, S = {}, {}; hand, F = tree_monkey(u, O, S, T, face=0.0); karts = {}; H = heading_at(MONK_S)
    for i, k in enumerate(V):
        t = X[i]; j = int(np.argmin(np.abs(u - T[i]))); land = tp_arr(s_[i] + .7, lat[i], .02)[0]; thrown_banana(u, i, T[i], min(T[i] + .34, t - .03), hand[j], land, O, 1.0, t)
        if i == 1:
            road = drive(u, k, s_[i] - v * (t - u), lat[i]); n = int(np.argmin(np.abs(u - t))); karts[k] = splice(road, tumbling(u, k, after(u, t), road[n, :3], road[n, 3], H * 9.0 + [0, 0, 6.8] - track_frame(MONK_S)[2][0] * .4, (-9.0, 7.0, 1.0), road[n, 2], np.pi), u > t)
        else:
            karts[k] = slip(u, k, t, s_[i] - v * t, v, lat[i], (-1, 1, 1)[i], 2.5, 13.0, 6.3)
    karts.update(field(u, MONK_S - 34.0 + 12.0 * u, alive("j_banana", V), 0.0, 2.3)); x = u / u[-1]; e = ease(x); c = tp_arr(MONK_S + 16.5 + 6.0 * e, -.4 + .9 * e, 1.3 + .5 * np.sin(np.pi * x)); tgt = tp_arr(MONK_S + 4.0 + 6.0 * e, -.5 + .6 * e, 2.5 - 1.1 * e); z = ease(u_of(u, X[2] + .55, X[2] + 1.25)); tgt = blend(tgt, F.at((0, 0, .45)), z); return make("j_banana", f, ta, karts, look(c, tgt, 31.0 + 75.0 * z), [(t, .03, .14) for t in X], preset=shade(MONK_S, 150), bank=.10 * np.sin(2 * u), objects=O, shape=S, fill_light=np.full(m, 1.3), helmet_yaw={k: 1.5 * np.sin(8 * u + k) * (u > X[i]) for i, k in enumerate(V)}, points={"monkey": F.at((0, 0, .6))})


VINE_S = J0 + 262.0


def vines_plan():
    """A curtain across the road. It gives, it holds, it pulls the two of them up by their wheels."""
    f, ta, u = shot_frames("j_vines"); m = len(u); X = [au("j_vines", "snag", k) for k in (0, 1)]; V = G["vines"]; v = 13.0; lat = (-1.6, 1.6); O, S, karts = {}, {}, {}; zero = obj(m, np.zeros((m, 3)))
    for i, k in enumerate(V):
        t = X[i]; x = after(u, t); s = np.where(u < t, VINE_S - v * (t - u), VINE_S + 3.4 * np.exp(-x / .9) * np.sin(np.minimum(x * 4.2, np.pi * 6))); up = 3.1 * ease(u_of(x, .45, 1.35)) + .10 * np.sin(2.4 * x) * (x > 1.3); r = drive(u, k, s, lat[i]); r[:, 3] = r[int(np.argmin(np.abs(u - t))) - 1, 3] + (1 if i else -1) * (1.6 * ease(u_of(x, .3, 2.6)) + .25 * np.sin(1.9 * x)); r[:, 5] = .55 * hump(u_of(x, 0, .9)); r[:, 6] = (1 if i else -1) * np.pi * .88 * ease(u_of(x, .5, 1.5)); r[:, 4] = up; karts[k] = r; Rr = rot(r[:, 5], r[:, 6], r[:, 3]); c0 = track_frame(s, lat[i], up + .05)[0] + .40 * Rr[:, :, 2]
        q = np.linspace(0, 1, 72); a = 2 * np.pi * 6.0 * q; g = ease(u_of(x, .05, .75)); pt = np.stack([(.74 + .08 * np.sin(2.3 * a)) * np.cos(a), -.95 + 1.9 * q + .28 * np.sin(a + 1.0), (.50 + .10 * np.sin(1.7 * a)) * np.sin(a) + .10], 1); W = c0[:, None] + np.einsum("mij,nj->mni", Rr, pt); start = c0[:, None] + np.stack([.5 * np.cos(a) * 0 + (q - .5) * .8, 0 * a + .6, 5.5 * (1 - q)], 1)[None]; hid = start * (1 - g)[:, None, None] + W * g[:, None, None]; O[f"coil{i}"] = obj(m, np.zeros((m, 3)), vis=x > 0); S[f"coil{i}"] = hid.reshape(m, -1); top = tp_arr(VINE_S, lat[i], 13.0); O[f"hang{i}"] = zero; low = blend(np.broadcast_to(tp_arr(VINE_S, lat[i], 1.0)[0], (m, 3)), c0 + [0, 0, .5], u_of(x, 0, .12)); S[f"hang{i}"] = R.chain(np.broadcast_to(top, (m, 3)), low, 14, -.15 * np.sin(3 * u) * (1 - u_of(x, .3, .8)))
    for j in range(8):
        l_ = -4.4 + 1.25 * j; near = min((abs(l_ - q), i) for i, q in enumerate(lat))[1]; x = after(u, X[near]); push = 2.6 * hump(u_of(x, -.05, .9)) * np.exp(-x) * (abs(l_ - lat[near]) < 1.4) + .12 * np.sin(1.6 * u + j); top = np.broadcast_to(tp_arr(VINE_S + .3 * (j % 3), l_, 12.5)[0], (m, 3)); O[f"vine{j}"] = zero; S[f"vine{j}"] = R.chain(top, tp_arr(VINE_S + .3 * (j % 3) + push, l_ + .1 * np.sin(1.3 * u + j), .9 + .5 * (j % 3) + .5 * np.abs(push)), 16, .10 * np.sin(2 * u + j))
    karts.update(field(u, VINE_S - 44.0 + 12.0 * u, alive("j_vines", V), 0.0, 2.3)); 
    for k in list(karts):
        if k not in V:                                                                       # the others find the gap at the side
            s = VINE_S - 44.0 + 12.0 * u - 2.3 * alive("j_vines", V).index(k); w = ease(u_of(s, VINE_S - 16, VINE_S - 5)); karts[k] = drive(u, k, s, (1 - w) * (-2.2, 2.0, .2)[k % 3] + w * (4.1 if k % 2 else -4.1))
    y = ease(u_of(u, X[1] + .4, X[1] + 1.4)); x = u / u[-1]; c = tp_arr(VINE_S + 9.8 - .5 * x, .9 - 1.6 * ease(x), 1.2 + .5 * y); tgt = tp_arr(VINE_S - 2.0 + 2.0 * y, 0.0, 1.5 + 1.5 * y); return make("j_vines", f, ta, karts, look(c, tgt, 32.0 - 1.0 * y), [(t, .04, .18) for t in X], preset=shade(VINE_S, 150), bank=-.06 + .10 * x, objects=O, shape=S, fill_light=np.full(m, 1.3), helmet_yaw={k: 1.2 * np.sin(7 * u + k) * (u > X[i]) for i, k in enumerate(V)})


GRAB_S = J0 + 284.0


def held_monkey(u, n, B, c, O, S, wild=1.0, k=1.75, turn=0.0):
    """In the fist of the robot: it holds on to a finger, and complains."""
    P = B.ends["hand_" + c] + .55 * B.ends["dir_" + c] + [0, 0, -.15]; F = Frame(P, B.F.R @ rot(.12 * np.sin(9 * u), .22 * np.sin(7 * u) * wild, turn + .3 * np.sin(4 * u)), k); q = 13 * u; beast(O, S, beasts.monkey(n, F, (np.stack([.42 + .08 * np.sin(q), .10 + 0 * u, .58 + .16 * np.cos(q) * wild], 1), np.stack([-.42 + .08 * np.sin(q + 2), .10 + 0 * u, .58 + .16 * np.cos(q + 2) * wild], 1)), (np.stack([.17 + 0 * u, .25 + .2 * np.sin(q), -.45 + 0 * u], 1), np.stack([-.17 + 0 * u, .25 - .2 * np.sin(q), -.45 + 0 * u], 1)), (.4 * np.sin(5 * u), .1), 0.0, 5 * u)); return F


def grab_plan():
    """It walks through the trees and picks two monkeys like fruit, one with each hand."""
    f, ta, u = shot_frames("j_grab"); m = len(u); g = [au("j_grab", "grab", k) for k in (0, 1)]; T = np.array([-.7, -.05, .60, 1.25, 1.9, 2.6, 3.4, 4.3, 5.2, 6.1]); St = GRAB_S - 6.0 + np.array([0, 2.0, 4.0, 5.4, 6.2, 6.9, 7.8, 10.0, 12.2, 14.4]); O, S = {}, {}; body = np.interp(u, T, St); seat = []
    for n, sg, k in (("m1", 1, 0), ("m2", -1, 1)):
        s_ = float(np.interp(g[k], T, St)) + 2.0; o, s2 = {}, {}; tree_monkey(u, o, s2, (), n, s_, sg * 3.9, 6.6, sg < 0, 0.0); hold = u < g[k]
        for q, r in o.items():
            O[q] = r if "branch" in q else np.where(hold[:, None], r, 0); 
        S.update(s2); seat.append(tp_arr(s_, sg * 3.9, 7.0)[0])
    H = []
    for k, sg in ((0, 1), (1, -1)):
        Fb = on_track(body, 0.0, 0.0); rest = Fb.at((sg * 2.7, 1.3, 4.6)); show = Fb.at(np.stack([sg * 1.75 + 0 * u, 2.2 + 0 * u, 6.7 + .12 * np.sin(5 * u + k)], 1)); a = ease(u_of(u, g[k] - .75, g[k])); b = ease(u_of(u, g[k] + .08, g[k] + .75)); H.append(blend(blend(rest, seat[k] - Fb.R[:, :, 1] * .5, a), show, b))
    lk = .55 * (ease(u_of(u, g[0] - .7, g[0] - .3)) * -(1 - ease(u_of(u, g[0] + .2, g[0] + .5))) + ease(u_of(u, g[1] - .5, g[1] - .2)) * (1 - ease(u_of(u, g[1] + .2, g[1] + .6)))); B = walker(u, T, St, hips=4.45, lean=.10, lift=.8, hands=(H[0], H[1], "world"), pump=0.0, head=(lk, -.05), fists=(u > g[0], u > g[1])); karts = {HERO: B.kart}
    for n, c, k in (("m1", "r", 0), ("m2", "l", 1)):
        o, s2 = {}, {}; held_monkey(u, n, B, c, o, s2); on = u >= g[k]
        for q, r in o.items():
            O[q] = np.where(on[:, None], r, O[q])
        for q, r in s2.items():
            S[q] = np.where(on[:, None], r, S[q])
    d = add_bot(B, m, O); L, P = glow(B.eyes + B.F.R[:, :, 1] * 1.6, 260.0); O.update(L); e = ease(u / u[-1]); c = tp_arr(GRAB_S + 11.0 - .3 * e, 2.4 - 3.4 * e, 1.6 + 1.6 * e); tgt = tp_arr(body + .8, 0.0, 5.7 + .5 * e); p = make("j_grab", f, ta, karts, look(c, tgt, 22.0 + 2.5 * e), [(t, .02, .12) for t in T if t > 0] + [(t, .02, .12) for t in g], preset=shade(GRAB_S, 150), bank=.08 - .12 * e, objects=O, shape=S, lights=P, fill_light=np.full(m, 1.2), **d); p.bot = B; p.seat = seat; return p


# ============================================================================================ out of the jungle
def exit_plan():
    """Leaves fly: the tank, then the others, out into the light."""
    f, ta, u = shot_frames("o_exit"); m = len(u); s0, v = J1 - 9.0, 17.0; run = s0 + v * u; karts, O, S, sc, T = tank(u, run, .2 * np.sin(2 * u), 0.0, 1.0, turret=.25 * np.sin(1.8 * u), lift=.10 * np.abs(np.sin(6 * u))); karts.update(field(u, run, alive("o_exit"), 5.0, 1.75)); e = ease(u / u[-1]); c = tp_arr(J1 + 10.0 + 14.0 * u, 3.4 - 4.6 * e, .85 + 2.9 * e); tgt = tp_arr(run - 2.0 - 3.5 * e, 0.0, 1.7); O.update(flock(u, [(i, J1 - 6.0 + 9 * u + 2 * i, (-4.0, 3.0, 5.5, -6.0, 0.0)[i], 6.5 + .7 * i + 2.0 * u, .2 * (i - 2)) for i in BIRDS]))
    return make("o_exit", f, ta, karts, look(c, tgt, 29.0), [(.45, .035, .2)], preset=sunset(s0, 150, 20.0, 9.0, .5), bank=-.12 + .16 * e, objects=O, shape=S, object_scale=sc, hide_parts=no_wheels(m), fill_light=np.full(m, .5))


def throw_plan():
    """The robot breaks out of the trees, a monkey in each fist; first the right one, then the left."""
    f, ta, u = shot_frames("o_throw"); m = len(u); E = [au("o_throw", "hurl", k) for k in (0, 1)]; T = -.5 + .46 * np.arange(12); s0 = J1 - 6.0; v = 9.0; St = s0 + v * T; H = []; tw = 0 * u
    for j, sg in ((0, 1), (1, -1)):
        t = E[j]; hold = np.array([sg * 2.2, 1.7, 1.2]); back = np.array([sg * 2.5, -1.6, 2.7]); out = np.array([sg * .8, 3.2, 1.7]); low = np.array([sg * 2.0, 1.6, -.4]); b, o, l_ = ease(u_of(u, t - .65, t - .22)), ease(u_of(u, t - .16, t + .03)), ease(u_of(u, t + .12, t + .5)); H.append(blend(blend(blend(np.broadcast_to(hold, (m, 3)) + np.outer(.12 * np.sin(8 * u + j), [0, 0, 1.0]), np.broadcast_to(back, (m, 3)), b), np.broadcast_to(out, (m, 3)), o), np.broadcast_to(low, (m, 3)), l_)); tw = tw + sg * (-.55 * b + 1.05 * o - .50 * l_)
    B = walker(u, T, St, hips=4.2, lean=.24 + .22 * sum(hump((u - t + .15) / .5) for t in E), lift=1.1, lag=.7, hands=(H[0], H[1]), twist=tw, pump=0.0, head=(0, -.10)); O, S = {}, {}; h = heading_at(s0); r_ = -track_frame(s0)[2][0]
    for n, c, k in (("m1", "r", 0), ("m2", "l", 1)):
        o, s2 = {}, {}; F = held_monkey(u, n, B, c, o, s2); t = E[k]; i = int(np.argmin(np.abs(u - t))); tau = after(u, t); q = F.P[i] + np.outer(tau, h * 20.0 + r_ * (-.9 if k == 0 else 1.2) + [0, 0, 1.4]) - np.outer(4.9 * tau ** 2, [0, 0, 1.0]); Q = Frame(q, np.broadcast_to(B.F.R[i], (m, 3, 3)) @ rot(-5.5 * tau, 0 * u, 1.5 * tau), 1.75); o3, s3 = beasts.monkey(n, Q, ((.52, .10, .48), (-.52, .10, .48)), ((.42, .10, -.40), (-.42, .10, -.40)), (0, .2), 0.0, 9 * u); on = u >= t
        O.update({a: np.where(on[:, None], o3[a], o[a]) for a in o}); S.update({a: np.where(on[:, None], s3[a], s2[a]) for a in s2})
    karts = {HERO: B.kart}; karts.update(pack(u, s0 + 19.0 + 11.0 * u, [(k, -2.2 * i, (2.8, -2.8, 1.0)[i % 3]) for i, k in enumerate([*G["monkey1"], *G["monkey2"]])])); d = add_bot(B, m, O); e = ease(u / u[-1]); body = s0 + v * u; c = tp_arr(body + 13.0 + .6 * e, -1.3 + 2.0 * e, 1.0 + .5 * e); tgt = tp_arr(body + .8, 0.0, 5.2 - .5 * e); p = make("o_throw", f, ta, karts, look(c, tgt, 22.5), [(t, .03, .12) for t in T if t > 0] + [(t, .035, .14) for t in E], preset=sunset(s0, 150, 20.0, 9.0, .5), bank=.09 * np.sin(1.9 * u), objects=O, shape=S, fill_light=np.full(m, .6), **d); p.bot = B; return p


def rider(u, n, K, t, start, O, S, k=1.75, off=9e9, away=(0, 0, 0)):
    """A monkey that flies from `start` onto the helmet of kart rows K at t, holds its eyes shut, and jumps off at `off`."""
    m = len(u); yaw = K[:, 3]; seat = np.column_stack([K[:, 0], K[:, 1], K[:, 2] + K[:, 4] + 1.18]) + np.column_stack([np.sin(yaw), -np.cos(yaw), 0 * u]) * .42; w = u_of(u, t - .55, t); P = np.asarray(start, float) + (seat - start) * w[:, None]; P[:, 2] += 1.3 * hump(w); P[:, 2] += .10 * np.abs(np.sin(12 * u)) * (u > t); x = after(u, off); i = int(np.argmin(np.abs(u - off))); P = np.where((u > off)[:, None], seat[i] + np.outer(x, away) - np.outer(4.9 * x ** 2, [0, 0, 1.0]), P); fl = (1 - u_of(u, t - .08, t + .05)) + (u > off); F = Frame(P, rot(-7.0 * (t - np.minimum(u, t)) - 5.0 * x, .25 * np.sin(9 * u) * (u > t), yaw + .3 * np.sin(6 * u)), k); grip = np.stack([.16 + 0 * u, .26 + 0 * u, -.10 + .04 * np.sin(20 * u)], 1); wide = np.array([.50, .15, .50]); h = blend(grip, np.broadcast_to(wide, (m, 3)), np.clip(fl, 0, 1)); beast(O, S, beasts.monkey(n, F, (h, h * [-1, 1, 1]), ((.22, .24, -.16), (-.22, .24, -.16)), (.3 * np.sin(8 * u), -.10), .15, 8 * u)); return F


def ram_plan(name, k0, n, V, rel, hits, cam, flights):
    """A monkey on the helmet of the first of V; blind, it takes the others with it."""
    f, ta, u = shot_frames(name); m = len(u); s0, v = J1 + 14.0 + 22.0 * k0, 15.0; run = s0 + v * u; t = au(name, "mount", k0); X = [au(name, "ram", k) for k in hits]; O, S, karts = {}, {}, {}; H, r_ = heading_at(s0), -track_frame(s0)[2][0]; blind = ease(u_of(u, t, t + .15)); road = {}
    for i, k in enumerate(V):
        a, l0, l1 = rel[i]; w = ease(u_of(u, t + .15, X[0])) if i == 0 else 0 * u; road[k] = drive(u, k, run + a, l0 + (l1 - l0) * w + (.55 * np.sin(8 * (u - t)) * blind * (1 - .5 * w) if i == 0 else weave(u, k, .10, .8)), roll=.10 * np.sin(8 * (u - t) + 1) * blind if i == 0 else 0.0)
    for i, k in enumerate(V):
        j = int(np.argmin(np.abs(u - X[i]))); (a, b, z), spin = flights[i]; karts[k] = splice(road[k], tumbling(u, k, after(u, X[i]), road[k][j, :3], road[k][j, 3], r_ * a + H * (b + 6.0) + [0, 0, z], spin, road[k][j, 2], np.pi), u > X[i])
    F = rider(u, n, road[V[0]], t, tp_arr(s0 + v * t - 15.0, -1.0 + 2 * k0, 4.5)[0], O, S, off=X[0] + .02, away=H * 9.0 + r_ * (-1.5 if k0 else 1.5) + [0, 0, 6.5]); karts.update(field(u, run, [q for q in alive(name, V)], -9.0, -2.6)); c, tgt, lens, bank = cam(u, run, t, X); return make(name, f, ta, karts, look(c, tgt, lens), [(t, .03, .14)] + [(x, .05, .17) for x in X], preset=sunset(s0, 150, 20.0, 9.0, .5), bank=bank, objects=O, shape=S, fill_light=np.full(m, .6), helmet_yaw={V[0]: .8 * np.sin(14 * u) * blind}, points={"monkey": F.at((0, 0, .6))})


def hit1_plan():
    def cam(u, run, t, X):
        x = u / u[-1]; back = path(u, [0, t, X[0], X[1], X[2], u[-1]], [.8, 0, -1.0, -3.5, -5.5, -6.0]); return tp_arr(run + 7.0 + .75 * back, -1.9 + 2.6 * ease(x), 1.2 + .6 * np.sin(np.pi * x)), tp_arr(run - .6 + back, .1, 1.45), 29.0, .11 * np.sin(2.1 * u)
    return ram_plan("o_hit1", 0, "m1", G["monkey1"], ((0.0, -1.3, .75), (-2.3, 1.7, 0), (-6.3, -.3, 0)), (0, 1, 2), cam, (((-3.6, 0.0, 6.6), (3.0, -10.0, -2.0)), ((4.2, 1.0, 7.0), (4.0, 12.0, 2.0)), ((-1.0, 2.0, 7.6), (8.0, -8.0, 2.0))))


def hit2_plan():
    def cam(u, run, t, X):
        e = ease(u / u[-1]); return tp_arr(run + 5.6 + 1.2 * e, 3.2 - 1.4 * e, .75 + .6 * e), tp_arr(run - 1.6, .1, 1.45), 28.0, -.12 + .18 * e
    return ram_plan("o_hit2", 1, "m2", G["monkey2"], ((0.0, 1.2, -.55), (-2.5, -1.6, 0)), (3, 4), cam, (((3.8, 0.0, 6.6), (3.0, 11.0, 2.0)), ((-4.0, 1.5, 7.2), (-5.0, -12.0, -2.0))))


# ============================================================================================ the finishing straight
GUN_S, GUN_V = 5262.0, 15.0


def rear_gun(name, who, cam):
    """The tank drives on and looks back. who: (index of the shot, kart, metres behind at the hit, lat, (side, on, up), spin)."""
    f, ta, u = shot_frames(name); m = len(u); s0 = GUN_S + GUN_V * float(act(SHOT[name]["t0"]) - act(SHOT["k_gun"]["t0"])); s = s0 + GUN_V * u; Fi = [au(name, "shots", w[0]) for w in who]; Bo = [au(name, "booms", w[0]) for w in who]; rc = sum(kick(u, t, .13) for t in Fi); ang = [math.atan2(-w[3], w[2] - 1.0) for w in who]; turn_ = 1 if name == "k_hits" else ease(u_of(u, .25, 1.25)); aimd = path(u, [min(0, Fi[0] - .1), *[x for t in Fi for x in (t - .06, t + .12)], u[-1] + .2], [ang[0], *[a for a in ang for _ in (0, 1)], ang[-1]]) if len(who) else 0 * u
    karts, O, S, sc, T = tank(u, s, .25 * np.sin(1.4 * u), 0.0, 1.0, turret=(np.pi - aimd) * turn_, recoil=rc * .6); H, r_ = heading_at(s0), -track_frame(s0)[2][0]; legs, boom = [], []
    for (j, pid, d, l_, (a, b, z), spin), t0, t1 in zip(who, Fi, Bo):
        road = drive(u, pid, s - d + 1.0 * (u - t1), l_ + weave(u, pid, .25, 1.0) * np.clip(t1 - u, 0, 1)); n = int(np.argmin(np.abs(u - t1))); P = road[n, :3] + [0, 0, .5]; boom.append(P); karts[pid] = splice(road, tumbling(u, pid, after(u, t1), road[n, :3], road[n, 3], r_ * a + H * b + [0, 0, z], spin, road[n, 2], np.pi), u > t1); legs.append((t0, t1, T.at((0, 2.7, .30))[int(np.argmin(np.abs(u - t0)))], P, .2))
    O["shell"] = shell_rows(m, u, legs); O["shell"][:, 6] = 1.4; rest = [k for k in alive(name, [w[1] for w in who])]; karts.update(pack(u, s, [(k, 17.0 + 3.0 * i, (2.6, -2.4, 3.6, -3.4)[i % 4]) for i, k in enumerate(rest)])); B = walker(u, -.5 + .40 * np.arange(20), s0 - 38.0 + GUN_V * (-.5 + .40 * np.arange(20)), hips=4.1, lean=.36, lift=1.2, lag=.6, pump=1.3); karts[HERO] = B.kart; d = add_bot(B, m, O, hide_parts=no_wheels(m)); c, tgt, lens, bank = cam(u, s, T, Fi, Bo); g = sum(kick(u, t, .10) for t in Fi); near = np.argmin(np.abs(u[:, None] - np.array(Bo)[None]), 1) if Bo else 0 * u.astype(int); O["glow2"], O["glow"] = obj(m, T.at((0, 3.0, .4))), obj(m, np.array(boom)[near] + [0, 0, .8])
    p = make(name, f, ta, karts, look(c, tgt, lens), [(t, .035, .12) for t in Fi] + [(t, .045, .18) for t in Bo], preset=sunset(s0, 150, 17.0, 8.0, .42), bank=bank, objects=O, shape=S, object_scale=sc, lights={"glow2": 900.0 * g, "glow": 1900.0 * sum(kick(u, t, .2) for t in Bo)}, fill_light=np.full(m, .5), **d); p.bot, p.T, p.boom, p.Fi, p.Bo = B, T, boom, Fi, Bo; return p


def gun_plan():
    def cam(u, s, T, Fi, Bo):                                                              # in front of the tank: it drives at us and shoots the other way
        e = ease(u_of(u, 0, Fi[0])); return tp_arr(s + 6.8 - 2.2 * e, -2.6 + 1.0 * e, 1.5 + 2.5 * e), tp_arr(s - 1.5 - 6.5 * e, 0.0, 1.7), 24.0, .10 - .14 * e
    a, b, c = G["tank"]; return rear_gun("k_gun", [(0, a, 11.0, 1.2, (4.0, 2.0, 8.0), (4.0, 12.0, 2.0))], cam)


def hits_plan():
    def cam(u, s, T, Fi, Bo):                                                              # low among those who are shot at
        z = ease(u_of(u, Bo[1], u[-1])); w = 1 - ease(u_of(u, Bo[0] + .15, Bo[1] - .1)); return tp_arr(s - 16.5 + 1.8 * z - 1.8 * w, .5 + .3 * np.sin(1.7 * u) + .3 * w, .85 + .5 * z), tp_arr(s - 4.0 - 2.0 * z, -.1 - 1.7 * w, 1.9 + 1.2 * z), 29.0, .10 * np.sin(2.4 * u)
    a, b, c = G["tank"]; return rear_gun("k_hits", [(1, b, 10.5, -1.7, (-4.2, 3.0, 8.0), (4.0, -12.0, -2.0)), (2, c, 10.0, 1.5, (1.2, -1.0, 9.6), (11.0, 7.0, 1.0))], cam)


SKATE = np.array([1.34, 1.30, .52])                      # a kart under a foot
SOLE = .47                                               # and how high the foot is then


def shoe(u, pid, foot, yaw, dist, flat=1.0, tilt=0.0):
    """Rows, scale of a kart pressed under the ankle point `foot` (m, 3)."""
    g = track_z(foot); r = rows_at(u, pid, np.column_stack([foot[:, :2] + 0 * g[:, None], g]), yaw, dist, roll=tilt, air=foot[:, 2] - .75 - SOLE - g, buzz=False); return r, np.array([1.0, 1.0, 1.0]) * (1 - np.asarray(flat)[:, None]) + SKATE * np.asarray(flat)[:, None]


_Z = {}


def track_z(P):
    return np.full(len(P), _Z.get("z", P[0, 2] * 0))


def step_plan():
    """At the height of the ankles: the right foot comes down on one kart and rolls away with it; the left one takes the next."""
    f, ta, u = shot_frames("s_step"); m = len(u); a, b = G["skates"]; X = [au("s_step", "step", k) for k in (0, 1)]; s0 = 5360.0; v = 9.5; body = s0 + v * u; F = on_track(body, 0.0, 0.0); _Z["z"] = float(F.P[0, 2]); yaw = np.unwrap(yaw_from_heading(*track_frame(body)[1][:, :2].T)); dt = .52; ph = lambda t: 2 * np.pi * u / (2 * dt) + t                                             # noqa: E731
    walk = lambda sg, q: F.at(np.stack([sg * 1.05 + 0 * u, 1.9 * np.cos(ph(q)), .75 + 1.25 * np.clip(-np.sin(ph(q)), 0, 1)], 1)); feet, K = [], {}; scale, hide, karts = {}, {}, {}                      # noqa: E731
    for i, (pid, sg) in enumerate(((a, 1), (b, -1))):
        t = X[i]; q = 0 if sg > 0 else np.pi; up = ease(u_of(u, t - .75, t - .28)); down = ease(u_of(u, t - .28, t), "in"); after_ = u >= t; hov = F.at(np.stack([sg * 1.25 + 0 * u, 1.1 + 0 * u, 3.1 - (3.1 - .75 - SOLE) * down], 1)); glide = F.at(np.stack([sg * (1.30 + .22 * np.sin(5 * (u - t))), .9 * np.cos(2.6 * (u - t)) + .2, .75 + SOLE + 0 * u], 1)); g = ease(u_of(u, t, t + .25)); ft = blend(walk(sg, q), hov, up); ft = blend(ft, glide, g); feet.append(ft); flat = ease(u_of(u, t - .02, t + .06)); free = drive(u, pid, body + 1.1 + .5 * np.sin(2 * u + i) * np.clip(t - u, 0, 1) + 2.2 * np.clip(t - .5 - u, 0, 2), sg * 1.25 + .3 * np.sin(6 * u + i) * np.clip(t - u, 0, .8)); on, sc_ = shoe(u, pid, ft, yaw, 1.8 * body, flat); karts[pid] = splice(free, on, after_); scale[pid] = sc_; hide[pid] = {"helmet": after_, "driver": after_}
    wob = .16 * np.sin(6.5 * after(u, X[0])) * np.exp(-after(u, X[0]) / 1.2) * (u > X[0]); arm = lambda sg: np.stack([sg * (2.5 + .5 * (u > X[0])), .6 + .9 * np.sin(5.5 * u + (0 if sg > 0 else np.pi)), -.4 + .9 * ease(u_of(u, X[0], X[0] + .3))], 1); B = pose(F, u, HERO, 4.25 - .15 * hump(u_of(u, X[1], X[1] + .4)), lean=.22 + .5 * wob, roll=wob, feet=feet, toes=(-.25 * hump(u_of(u, X[0] - .7, X[0])), -.25 * hump(u_of(u, X[1] - .7, X[1]))), hands=(arm(1), arm(-1)), head=(0, -.45), fists=(False, False)); karts[HERO] = B.kart; O = {}; d = add_bot(B, m, O, kart_scale=scale, hide_parts=hide)
    x = u / u[-1]; z = ease(u_of(u, X[1] + .1, u[-1])); c = tp_arr(body + 7.4 - .6 * np.sin(2 * u) + .8 * z, 4.6 - 6.4 * ease(x), .8 + .6 * z); tgt = tp_arr(body + .9, .1, 1.75 + 1.2 * z); p = make("s_step", f, ta, karts, look(c, tgt, 21.0), [(t, .06, .18) for t in X] + [(t, .02, .1) for t in np.arange(.26, X[0], dt)], preset=sunset(s0, 150, 17.0, 8.0, .42), bank=.09 * np.sin(1.8 * u), objects=O, fill_light=np.full(m, .5), helmet_yaw={a: 2.6 * ease(u_of(u, X[0] - .9, X[0] - .5)), b: -2.6 * ease(u_of(u, X[1] - .9, X[1] - .5))}, **d); p.bot = B; return p


def skater(u, body, lat=0.0, hz=.95, lean=.34, low=0.0, jump=0.0, F=None):
    """The robot on two karts: it pushes with one leg while it glides on the other. Returns the bot and the rows of the shoes."""
    m = len(u); F = F or on_track(body, lat, 0.0); _Z["z"] = float(track_frame(body[:1])[0][0, 2]); yaw = np.unwrap(yaw_from_heading(*track_frame(body)[1][:, :2].T)); ph = 2 * np.pi * hz * u; feet, K, scale, hide = [], {}, {}, {}; low = np.broadcast_to(np.asarray(low, float), (m,))
    for i, (pid, sg) in enumerate(zip(G["skates"], (1, -1))):
        w = np.clip(np.sin(ph + (0 if sg > 0 else np.pi)), 0, 1) * (1 - low); ft = F.at(np.stack([sg * (1.05 + 1.35 * w), .75 - 2.3 * w - .8 * low * (sg < 0) + .5 * low * (sg > 0), .75 + SOLE + .55 * w ** 2 + jump], 1)); feet.append(ft); r, s = shoe(u, pid, ft, yaw - sg * .55 * w, 2.0 * body, np.ones(m), sg * -.25 * w); K[pid] = r; scale[pid] = s; hide[pid] = {"helmet": np.ones(m, bool), "driver": np.ones(m, bool)}
    sw = np.sin(ph); arm = lambda sg: np.stack([sg * (2.55 - .3 * low), .5 + 1.5 * sg * -sw * (1 - low) - 1.4 * low, -.35 + .5 * np.abs(sw) * (1 - low)], 1); B = pose(F, u, HERO, 3.95 + SOLE - 1.1 * low, lean=lean + .45 * low, sway=-.55 * sw * (1 - low), roll=-.12 * sw * (1 - low), twist=.28 * sw * (1 - low), feet=feet, hands=(arm(1), arm(-1)), head=(0, -.15 + .2 * low), fists=(True, True)); K[HERO] = B.kart; return B, K, scale, hide


def skate_plan():
    f, ta, u = shot_frames("s_skate"); m = len(u); s0, v = 5440.0, 19.0; body = s0 + v * u; B, karts, scale, hide = skater(u + .15, body, .5 * np.sin(2 * np.pi * .95 * (u + .15)) * -.6); O = {}; d = add_bot(B, m, O, kart_scale=scale, hide_parts=hide); L, P = glow(B.eyes + B.F.R[:, :, 1] * 1.6, 260.0); O.update(L); e = ease(u / u[-1]); c = tp_arr(body + 10.4 - 1.2 * e, -4.2 + 6.4 * e, .7 + .7 * e); tgt = tp_arr(body + .4, 0.0, 4.35); karts.update(pack(u, body - 16.0, [(51, 0.0, 3.4)])); p = make("s_skate", f, ta, karts, look(c, tgt, 21.5), preset=sunset(s0, 150, 17.0, 8.0, .42), bank=.16 * np.sin(2 * np.pi * .95 * (u + .15)), objects=O, lights=P, fill_light=np.full(m, .5), **d); p.bot = B; return p


def pass_plan():
    """Beside 23. Something very big goes by."""
    f, ta, u = shot_frames("z_pass"); m = len(u); s0, v = 5560.0, 19.0; run = s0 + v * u; t = au("z_pass", "pass"); body = run + 9.0 * (u - t); B, karts, scale, hide = skater(u + .5, body, -3.1); k = 23; karts[k] = drive(u, k, run, 1.0 + .35 * hump(u_of(u, t - .1, t + .6)), roll=.12 * hump(u_of(u, t - .1, t + .5))); O = {}; d = add_bot(B, m, O, kart_scale=scale, hide_parts=hide); e = ease(u / u[-1]); c = tp_arr(run + 5.8 - .6 * e, 3.4 - .8 * e, .75 + .3 * e); tgt = tp_arr(run - .8 + 2.0 * ease(u_of(u, t, u[-1])), -.7, 2.2 + 1.2 * hump(u_of(u, t - .6, t + .9))); p = make("z_pass", f, ta, karts, look(c, tgt, 21.0), [(t, .04, .25)], preset=sunset(s0, 150, 17.0, 8.0, .42), bank=-.10 + .14 * e, objects=O, fill_light=np.full(m, .5), helmet_yaw={k: 1.5 * ease(u_of(u, t - .35, t)) * (1 - ease(u_of(u, t + .5, t + .9)))}, **d); p.bot = B; return p


def see_plan():
    """Over the tank to the arch; and the robot comes into the picture beside it."""
    f, ta, u = shot_frames("z_see"); m = len(u); v = 19.0; s = FL - 58.0 + v * u; karts, O, S, sc, T = tank(u, s, 2.7, 0.0, 1.0, turret=0.0); body = s - 9.0 + 7.2 * ease(u_of(u, .1, u[-1])); B, K, scale, hide = skater(u + .2, body, -2.6); karts.update(K); d = add_bot(B, m, O, kart_scale=scale, hide_parts={**no_wheels(m), **hide}); e = ease(u / u[-1]); c = tp_arr(s - 13.5 + 1.0 * e, .9 - .6 * e, 4.2 - .8 * e); tgt = tp_arr(s + 14.0, -.1, 4.6); p = make("z_see", f, ta, karts, look(c, tgt, 21.0), preset=sunset(FL, 25, 17.0, 8.0, .45), bank=.06 * np.sin(2 * u), objects=O, shape=S, object_scale=sc, fill_light=np.full(m, .8), **d); p.bot = B; return p


def flyer(u, tau, s, lat, z, k=1.0):
    """The robot in the air, flat, one arm in front with an open hand, its skates behind it. tau 0..1: from the crouch to flat."""
    m = len(u); F = on_track(s, lat, z); w = ease(np.broadcast_to(np.asarray(tau, float), (m,))); _Z["z"] = float(track_frame(np.atleast_1d(s)[:1])[0][0, 2]); yaw = np.unwrap(yaw_from_heading(*track_frame(np.broadcast_to(s, (m,)))[1][:, :2].T)); lean = .75 + .72 * w; feet = [F.at(np.stack([sg * (.9 + .1 * w), -1.2 - 2.9 * w - .35 * (sg < 0), 1.0 + 1.6 * w * (1 if sg > 0 else .8)], 1)) for sg in (1, -1)]; hips = 2.9 - .4 * w; out = F.at(np.stack([.75 + 0 * u, 1.9 + 4.3 * w, 5.0 - 1.9 * w], 1)); left = F.at(np.stack([-2.1 + 0 * u, .6 - .6 * w, 3.6 - .9 * w], 1)); B = pose(F, u, HERO, hips, lean=lean, feet=feet, toes=(-1.1 * w, -1.1 * w), hands=(out, left, "world"), head=(0, 1.0 * w), fists=(False, True)); K, scale, hide = {HERO: B.kart}, {}, {}
    for i, (pid, ft) in enumerate(zip(G["skates"], feet)):
        g = track_z(ft); back = F.R[:, :, 1]; q = ft - back * (.75 + SOLE) * np.sin(1.1 * w)[:, None] - np.outer((.75 + SOLE) * np.cos(1.1 * w), [0, 0, 1.0]); K[pid] = rows_at(u, pid, np.column_stack([q[:, :2], g]), yaw, 24.0 * u, pitch=-1.1 * w, air=q[:, 2] - g, buzz=False); scale[pid] = np.broadcast_to(SKATE, (m, 3)).copy(); hide[pid] = {"helmet": np.ones(m, bool), "driver": np.ones(m, bool)}
    return B, K, scale, hide


def finger(B):
    """The tip of its open right hand."""
    return B.ends["hand_r"] + .55 * B.ends["dir_r"]


def leap_plan():
    """Down on its knees, and off. The camera lies on the road, just before the line."""
    f, ta, u = shot_frames("z_leap"); m = len(u); t = au("z_leap", "leap"); v = 19.0; s1 = FL - 23.0; body = s1 + v * (u - t); i = int(np.argmin(np.abs(u - t))); A = skater(.26 + .02 * u, body, -2.4, low=ease(u_of(u, 0, t))); tau = after(u, t); z = 3.4 * tau - 2.6 * tau ** 2; C = flyer(u, np.clip(tau / .45, 0, 1), body, -2.4, np.maximum(z, 0)); on = u > t; mixo = {q: np.where(on[:, None], C[0].O[q], A[0].O[q]) for q in A[0].O}; karts, O, S, sc, T = tank(u, FL - 21.0 + v * (u - t), 2.6, 0.0, 1.0)
    for k in C[1]:
        karts[k] = splice(A[1][k], C[1][k], on)
    O.update(mixo); d = bot_props(A[0], m); d.pop("objects"); d["kart_scale"].update(A[2]); d["hide_parts"].update({**no_wheels(m), **A[3]}); d["points"] = {"eyes": np.where(on[:, None], C[0].eyes, A[0].eyes)}; e = ease(u / u[-1]); c = tp_arr(np.full(m, FL - 5.0) + 2.0 * e, -.2 + .3 * e, .75 + .3 * e); tgt = tp_arr(body + 1.5, -1.0, 3.6 + 1.4 * hump(u_of(u, t, u[-1] + .6))); p = make("z_leap", f, ta, karts, look(c, tgt, 21.0), [(t, .07, .22)] + [(x, .014, .08) for x in np.arange(.1, t, .1)], preset=sunset(FL, 150, 17.0, 8.0, .42), bank=-.05 + .12 * e, objects=O, shape=S, object_scale=sc, fill_light=np.full(m, .6), **d); p.bot = A[0]; p.fly = C[0]; return p


BY = .34                                                 # metres between the finger and the gun at the line


def line_plan():
    """Slow motion, from the end of the line: the robot flies over, the tank rolls under it. The finger is there first."""
    f, ta, u = shot_frames("z_line"); m = len(u); t = au("z_line", "line"); v = 17.0; probe = flyer(u, np.ones(m), np.full(m, FL), -.4, np.zeros(m))[0]; h = heading_at(FL); reach = float((finger(probe)[0] - track_frame(FL)[0][0]) @ h); body = FL - reach + v * (u - t) + .04; z = .95 + .5 * (u - t); B, K, scale, hide = flyer(u, np.ones(m), body, -.4, z); nose = 1.62 + .10; karts, O, S, sc, T = tank(u, FL - nose - BY + v * (u - t), 2.8, 0.0, 1.0, turret=0.0); karts.update(K); karts.update(pack(u, FL - 13.0 + v * (u - t), [(23, 0.0, 5.0)])); d = add_bot(B, m, O, kart_scale=scale, hide_parts={**no_wheels(m), **hide}); e = ease(u / u[-1])
    c = tp_arr(FL + .7 - .5 * e, -10.2 + .5 * e, 1.65 + .1 * e); tgt = tp_arr(np.full(m, FL - 1.7 + 1.2 * e), 0.0, 2.75); L, P = glow(tp_arr(np.full(m, FL + 1.0), -4.0, 2.6), 500.0); O.update(L); p = make("z_line", f, ta, karts, look(c, tgt, 23.0), [(t, .02, .2)], preset=sunset(FL, 60, 20.0, 9.0, .5), bank=.03 - .05 * e, objects=O, shape=S, object_scale=sc, lights=P, fill_light=np.full(m, .9), **d); p.bot = B; return p


WIN_S = FL + 26.0


def win_plan():
    """The winner with a monkey on each shoulder; the brothers on their tank; the other two; and all the birds."""
    f, ta, u = shot_frames("w_win"); m = len(u); F = on_track(np.full(m, WIN_S), 0.0, 0.0, turn=np.pi); b = np.abs(np.sin(np.pi * 1.9 * u)); up = ease(u_of(u, 0, .45)); arm = lambda sg: np.stack([sg * (2.3 + .25 * np.sin(4 * u)), .5 + 0 * u, -.4 + (3.2 + .35 * b) * up], 1); B = pose(F, u, HERO, 4.5 + .22 * b, lean=.05 - .10 * up, hands=(arm(1), arm(-1)), head=(.22 * np.sin(2.2 * u), .02), feet=[F.at((1.4, .3, .75)), F.at((-1.4, -.2, .75))], twist=.10 * np.sin(3.8 * u)); O, S = {}, {}
    for n, sg in (("m1", 1), ("m2", -1)):
        P = B.C.at((sg * 1.95, .30, 2.15)); hop = .22 * np.abs(np.sin(np.pi * 2.6 * u + sg)); Q = Frame(P + np.outer(hop + .55, [0, 0, 1.0]), F.R @ rot(0 * u, .15 * np.sin(6 * u), .35 * np.sin(3 * u) * sg), 1.75); w = np.sin(2 * np.pi * 2.6 * u + sg); beast(O, S, beasts.monkey(n, Q, (np.stack([.36 + .10 * w, .06 + 0 * u, .78 + 0 * u], 1), np.stack([-.36 + .10 * w, .06 + 0 * u, .78 + 0 * u], 1)), ((.15, .16, -.46), (-.15, .16, -.46)), (.3 * w, .1), 0.0, 6 * u))
    karts, O2, S2, sc, T = tank(u, WIN_S - 3.6, 3.9, np.pi - .35, 1.0, turret=.25 * np.sin(2 * u), lift=.12 * np.abs(np.sin(7 * u))); O.update(O2); S.update(S2); karts[HERO] = B.kart; y = float(yaw_from_heading(*heading_at(WIN_S)[:2])) + np.pi
    for k, s, l_, t in ((51, WIN_S - 4.6, -4.4, .35), (23, WIN_S - 6.4, -2.7, .15)):
        r = drive(u, k, np.full(m, s), l_, air=.10 * np.abs(np.sin(6 * u + k))); r[:, 3] = y + t; karts[k] = r
    O.update(flock(u, [(i, WIN_S + 1.5 + 2.2 * np.cos(.9 * u + 1.26 * i), 5.2 * np.sin(.9 * u + 1.26 * i), 9.6 + .5 * i, -(.9 * u + 1.26 * i)) for i in BIRDS])); d = add_bot(B, m, O, hide_parts=no_wheels(m)); L, P = glow(B.eyes + F.R[:, :, 1] * 1.6, 260.0); O.update(L); e = ease(u / max(u[-1], 1e-6)); q = ease(u_of(u, .1, 1.7)); c = tp_arr(WIN_S - 8.6 - 7.0 * q + .8 * e, 2.6 - 4.2 * q + 2.2 * e, 1.2 + .5 * q + .7 * e); tgt = tp_arr(np.full(m, WIN_S), .6 - .5 * q, 6.6 - 1.8 * q); T1, T2 = [float(act(x) - act(SHOT["w_win"]["t0"])) for x in (EV["send"][0] - .40, EV["friends"][0] - .10)]; row = look(c, tgt, 22.0)
    x = u_of(u, T1, T2); two = look(tp_arr(WIN_S - 11.6 + 1.6 * x, 6.4 - 2.6 * x, 1.0 + .5 * x), tp_arr(np.full(m, WIN_S - 3.6), 3.7, 1.9), 25.0); x = u_of(u, T2, u[-1]); three = look(tp_arr(WIN_S - 12.6 + 2.6 * x, -5.2 + 7.6 * x, 1.6 + 1.2 * x), tp_arr(np.full(m, WIN_S), 0.0, 6.9), 25.0)                 # two more angles: the brothers, then round the winner
    row = np.where((u < T1)[:, None], row, np.where((u < T2)[:, None], two, three)); p = make("w_win", f, ta, karts, row, preset=sunset(WIN_S, 25, 22.0, 9.0, .5), bank=.03 * np.sin(1.1 * u), objects=O, shape=S, object_scale=sc, lights=P, fill_light=np.full(m, 1.0), helmet_yaw={k: .4 * np.sin(3 * u + k) for k in (51, 23, GUN, DRV)}, **d); p.bot = B; return p


def standing():
    """All 25: [(kart, still in at the end)]."""
    return [(p, p in LEFT) for p in ORDER]


# ======================================================================================== particles
LEAF = dict(size=(.10, .22, .06, .14), life=(.6, 1.6), drag=2.0, grav=2.6, alpha=1.0)


def leaves(rng, q, v, t, n=40, sp=(1.5, 6)):
    return _burst(rng, q, v, t, n, "leaf", sp, **LEAF)


def drift(rng, p, s0, s1, rate=16):
    """Leaves and bright specks that float in the light under the trees."""
    out = []
    for t in np.arange(p.t[0] - 1.5, p.t[-1], 1 / 10):
        for _ in range(rng.poisson(rate / 10)):
            leaf = rng.random() < .55; out.append(fx.spawn(rng, 1, tp_arr(rng.uniform(s0, s1), rng.uniform(-6, 6), rng.uniform(1.0, 8.0))[0], [rng.uniform(-.8, .8), rng.uniform(-.8, .8), rng.uniform(-.9, -.1)], t, (1.2, 2.6), (.07, .13, .05, .10) if leaf else (.04, .07, .02, .04), "leaf" if leaf else "gold", drag=.4, grav=.2, alpha=1.0))
    return out


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); at = lambda t: int(np.argmin(np.abs(p.t - t))); B = getattr(p, "bot", None); O = p.props["objects"]; fwd = heading_at(4300.0 if n[0] in "fjo" else 5600.0)       # noqa: E731
    if B is not None and n not in ("z_leap", "z_line"):
        out += pipes(rng, p, B, t0, end, 60)
        if hasattr(B, "T"):
            out += steps(rng, p, B, .7)
    if n[0] == "j":
        q = p.cam[len(p.t) // 2, 3:6]; s_ = {"j_turn": J0, "j_enter": J0 + 25, "j_poop": J0 + 68, "j_dark": J0 + 115, "j_pounce": J0 + 165, "j_bear": BEAR_S, "j_bigger": BEAR_S, "j_monkey": MONK_S, "j_banana": MONK_S + 8, "j_vines": VINE_S, "j_grab": GRAB_S}[n]; out += drift(rng, p, s_ - 22, s_ + 22, 26)
    if n in ("f_first", "f_second", "f_third"):
        k = ("f_first", "f_second", "f_third").index(n); a, b, z = A("fire", k), A("hit", k), A("bangs", k); i = at(a); M, h = p.T.at((0, 2.7, .30))[i], p.T.R[i, :, 1]; out += [_burst(rng, M, h * 6, a, 50, "flame", (1, 6), (.22, .44, .06, .14), (.10, .32), drag=3.0, grav=0, alpha=1.0), _burst(rng, M, h * 3, a, 26, "smoke", (1, 4), (.3, .5, .8, 1.5), (.5, 1.1), drag=2.0, grav=-.4, alpha=.85), _burst(rng, M, h * 8, a, 60, "spark", (3, 9), **SPARK), _burst(rng, p.blow, [0, 0, 0], b, 170, "spark", (5, 16), **SPARK), _burst(rng, p.blow, [0, 0, 0], b, 50, "gold", (3, 10), **CHIP), _burst(rng, p.blow, [0, 0, 0], b, 26, "flame", (2, 7), (.2, .45, .06, .14), (.12, .35), drag=3.0, grav=0, alpha=1.0)]; out += explosion(rng, p.far, np.zeros(3), z, 2.6 if k == 2 else 1.7)
        for j in range(at(a), at(z)):
            r = O["shell"][j]
            if r[7] > .5:
                out.append(fx.spawn(rng, 4, r[:3], [0, 0, 0], p.t[j], (.10, .28), (.16, .28, .04, .08), "flame", drag=1.5, grav=0, alpha=1.0, spread=.08, vspread=(.7, .7, .7))); out.append(fx.spawn(rng, 1, r[:3], [0, 0, .4], p.t[j], (.5, 1.0), (.12, .2, .5, .9), "smoke", drag=1.4, grav=-.2, alpha=.7, spread=.08, vspread=(.3, .3, .3)))
        if k == 2:
            y = A("away"); i = at(y); h = B.F.R[0, :, 1]
            for j in range(at(b), i):                                                        # it grinds on the fists, and the feet grind on the road
                out.append(fx.spawn(rng, 7, p.fists[j], -h * 6 + [0, 0, 1.5], p.t[j], (.15, .5), (.01,) * 4, "spark", drag=.8, grav=9.0, alpha=1.0, spread=.25, vspread=(4, 4, 4)))
                for c in "rl":
                    q = B.O["bot_foot_" + c][j, :3] - [0, 0, .7]; out.append(fx.spawn(rng, 5, q, h * 5 + [0, 0, 1.5], p.t[j], (.15, .45), (.01,) * 4, "spark", drag=.8, grav=9.0, alpha=1.0, spread=.35, vspread=(1.5, 1.5, 1.2)))
                    if j % 3 == 0:
                        out.append(fx.spawn(rng, 1, q, h * 2 + [0, 0, .6], p.t[j], (.5, 1.1), (.2, .4, .8, 1.5), "dust", drag=2.0, alpha=.8, spread=.3, vspread=(.6, .6, .4)))
            out += [_burst(rng, p.fists[i], h * 4, y, 160, "spark", (5, 16), **SPARK), leaves(rng, p.far, [0, 0, 2], A("bangs", 2), 90, (3, 10))]
    elif n == "j_turn":
        t = A("turn"); q = tp_arr(TS, 0, .2)[0]; out += [_burst(rng, q, [0, 0, .4], t + d, 14, "dust", (2, 6), **PUFF) for d in (0, .3, .6, .9)]
        for k in RIVALS[:12]:
            out += _smoke(p, k, rng, t + .9, end, 20)
    elif n == "j_poop":
        for i, k in enumerate(G["poop"]):
            t = A("splat", i); q = O[f"splat{i}"][at(t), :3]; out += [_burst(rng, q + [0, 0, .5], fwd * 3, t, 60, "milk", (2, 7), (.08, .18, .05, .12), (.4, .9), drag=.8, grav=9.0, alpha=1.0)] + _smoke(p, k, rng, t, t + .9, 200); e = t + 1.0; r, v = _at(p, k, e); out.append(leaves(rng, r, v * .3, e, 70))
    elif n == "j_pounce":
        q0 = O["p_body"][at(A("pounce", 0) - .5), :3]; out.append(leaves(rng, q0, fwd * 6, A("pounce", 0) - .5, 70, (2, 8)))
        for i, k in enumerate(G["panther"]):
            t = A("pounce", i); q, v = _at(p, k, t); out += [_burst(rng, q, v * .6, t, 90, "spark", (3, 11), **SPARK), _burst(rng, q, v * .5, t, 30, "gold", (3, 9), **CHIP), _burst(rng, q, v * .5, t, 14, "dust", (2, 6), **PUFF), _trail(p, k, (0, 0, .2), rng, 70, "smoke", t + .15, end, size=(.12, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]; q, v = _at(p, k, t + 1.0); out.append(leaves(rng, q, v * .3, t + 1.0, 50))
    elif n == "j_bear":
        for k in (26, 23, DRV):
            out += _smoke(p, k, rng, t0, t0 + .9, 140)
        t = A("bellow"); q = O["b_head"][at(t), :3]; out += [_burst(rng, q + [0, 0, .5], -fwd * 9, t + .08 * k, 6, "milk", (.5, 2.5), (.05, .10, .03, .06), (.3, .7), drag=.8, grav=6.0, alpha=1.0) for k in range(6)]
    elif n == "j_bigger":
        t = A("flee"); out += [_burst(rng, O["b_foot_r"][at(t + d), :3], [0, 0, .3], t + d, 12, "dust", (1, 4), **PUFF) for d in (.1, .3, .5, .7)] + [leaves(rng, tp_arr(BEAR_S, 7.0, 1.5)[0], [0, 0, 1], t + .75, 90, (2, 8))]
    elif n == "j_banana":
        for i, k in enumerate(G["banana"]):
            t = A("slip", i); q, v = _at(p, k, t); out += [_burst(rng, q, v * .4, t, 36, "gold", (2, 7), **CHIP), _burst(rng, q, v * .3, t, 14, "milk", (1, 5), (.06, .12, .04, .08), (.3, .7), drag=.8, grav=8.0, alpha=1.0)] + _smoke(p, k, rng, t, t + .9, 180); q, v = _at(p, k, t + 1.0); out.append(leaves(rng, q, v * .3, t + 1.0, 60))
    elif n == "j_vines":
        for i, k in enumerate(G["vines"]):
            t = A("snag", i); q, v = _at(p, k, t); out += [leaves(rng, q + [0, 0, 1.0], v * .5, t, 90, (2, 8))] + [leaves(rng, q + [0, 0, 4.0], [0, 0, 0], t + d, 16, (1, 3)) for d in (.4, .8, 1.2)] + _smoke(p, k, rng, t, t + .5, 160)
    elif n == "j_grab":
        out += [leaves(rng, p.seat[k], [0, 0, 1], A("grab", k), 70, (2, 6)) for k in (0, 1)]
    elif n == "o_exit":
        for d, s_ in ((.42, DRV), *((.75 + .1 * i, k) for i, k in enumerate(RIVALS[:9]))):
            out.append(leaves(rng, tp_arr(J1 + 1.0, rng.uniform(-3, 3), 1.5)[0], fwd * 10, t0 + d, 80 if s_ == DRV else 26, (2, 9)))
        for k in RIVALS[:8]:
            out += _smoke(p, k, rng, t0, end, 14)
    elif n == "o_throw":
        out += [leaves(rng, tp_arr(J1 - 2.0, sg * 2.5, 5.0)[0], fwd * 8, t0 + .15 + .2 * k, 60, (2, 9)) for k, sg in enumerate((1, -1, 1))]
        for k, m_ in enumerate(("m1", "m2")):
            t = A("hurl", k); out.append(_burst(rng, O[m_ + "_body"][at(t), :3], fwd * 9, t, 50, "gold", (2, 8), **CHIP))
    elif n in ("o_hit1", "o_hit2"):
        V, X, m_, k0 = (G["monkey1"], (0, 1, 2), "m1", 0) if n == "o_hit1" else (G["monkey2"], (3, 4), "m2", 1); t = A("mount", k0); q, v = _at(p, V[0], t, (0, -.4, 1.2)); out += [_burst(rng, q, v, t, 40, "gold", (2, 6), **CHIP)] + _smoke(p, V[0], rng, t, A("ram", X[0]), 160)
        for i, k in zip(X, V):
            t = A("ram", i); q, v = _at(p, k, t); out += explosion(rng, q, v * .4, t, .8) + [_burst(rng, q, v * .5, t, 80, "spark", (3, 11), **SPARK), _trail(p, k, (0, 0, .2), rng, 80, "smoke", t, end, size=(.12, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    elif n in ("k_gun", "k_hits"):
        for j, (a, b, q) in enumerate(zip(p.Fi, p.Bo, p.boom)):
            i = at(t0 + a); M, h, vt = p.T.at((0, 2.7, .30))[i], p.T.R[i, :, 1], fwd * GUN_V; t = t0 + a; out += [_burst(rng, M, h * 6 + vt * .7, t, 50, "flame", (1, 6), (.22, .44, .06, .14), (.10, .32), drag=3.0, grav=0, alpha=1.0), _burst(rng, M, h * 3 + vt * .5, t, 26, "smoke", (1, 4), (.3, .5, .8, 1.5), (.5, 1.1), drag=2.0, grav=-.4, alpha=.85), _burst(rng, M, h * 8 + vt, t, 60, "spark", (3, 9), **SPARK)]; out += explosion(rng, q, fwd * 6, t0 + b, 1.8); pid = G["tank"][j if n == "k_gun" else j + 1]; out.append(_trail(p, pid, (0, 0, .2), rng, 120, "smoke", t0 + b, end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8))
        out += _smoke(p, DRV, rng, t0, end, 30)
    if n in ("s_step", "s_skate", "z_pass", "z_see", "z_leap"):                              # sparks from the skates
        for i, k in enumerate(G["skates"]):
            a = A("step", i) if n == "s_step" else t0; b = A("leap") if n == "z_leap" else end; out += [_trail(p, k, (sx, -.8, .05), rng, 150, "spark", a, b, size=(.01,) * 4, life=(.2, .5), drag=.8, grav=9.0, alpha=1.0) for sx in (-.4, .4)]
            if n == "s_step":
                q, v = _at(p, k, a); out += explosion(rng, q, v * .8, a, .7) + [_burst(rng, q, v * .8 + [0, 0, 1], a, 60, "gold", (3, 10), **CHIP), _burst(rng, q, v * .8, a, 90, "spark", (4, 13), **SPARK), _burst(rng, q, v * .5, a, 18, "dust", (2, 7), **PUFF)]
            elif n != "z_see":
                out.append(_trail(p, k, (0, -.9, .2), rng, 120, "flame", a, b, size=(.12, .22, .03, .07), life=(.10, .28), drag=1.5, grav=0, alpha=1.0))
    if n in ("z_see", "z_leap", "z_pass"):
        out += _smoke(p, DRV if DRV in p.karts else 23, rng, t0, end, 26)
    if n == "z_leap":
        t = A("leap"); q = p.fly.O["bot_foot_r"][at(t), :3]; out += [_burst(rng, q, fwd * 4, t, 60, "dust", (3, 9), **PUFF), _burst(rng, q, fwd * 6, t, 140, "spark", (4, 14), **SPARK)]
    if n == "z_line":
        for t in np.arange(t0 - .8, end, .012):                                              # paper in the air, almost still
            out.append(fx.spawn(rng, 3, tp_arr(FL + rng.uniform(-6, 6), rng.uniform(-6, 7), rng.uniform(3.0, 7.0))[0], [0, 0, -.8], t, (1.0, 1.8), (.05, .10, .05, .09), ("gold", "boost", "milk", "leaf")[int(rng.integers(0, 4))], drag=.5, grav=.6, alpha=1.0, spread=.3, vspread=(1.0, 1.0, .6)))
        t = A("line"); q = finger(p.bot)[at(t)]; out += [_burst(rng, q, fwd * 3, t, 120, "spark", (2, 9), **SPARK), _burst(rng, q, fwd * 2, t, 50, "gold", (1, 6), **CHIP)]
    if n == "w_win":
        for t in np.arange(t0 - 1.5, end, 1 / 30):
            out.append(fx.spawn(rng, 5, tp_arr(WIN_S + rng.uniform(-10, 4), rng.uniform(-8, 8), rng.uniform(9.0, 13.0))[0], [0, 0, -1.2], t, (2.0, 3.6), (.07, .13, .06, .11), ("gold", "boost", "milk", "leaf", "flame")[int(rng.integers(0, 5))], drag=.8, grav=1.0, alpha=1.0, spread=.8, vspread=(1.3, 1.3, .8)))
        for k in range(12):
            t = t0 + .15 + .62 * k
            if t < end:
                q = tp_arr(WIN_S + 5.0, rng.uniform(-9, 9), rng.uniform(9.5, 13.0))[0]; out += [_burst(rng, q, [0, 0, 0], t, 90, ("gold", "boost", "flame")[k % 3], (3, 8), (.10, .20, .03, .06), (.6, 1.2), drag=1.4, grav=2.5, alpha=1.0), _burst(rng, q, [0, 0, 0], t, 60, "spark", (3, 10), **SPARK)]
    return fx.Particles.concat(out) if out else None


PLANS = {"f_face": face_plan, "f_first": first_plan, "f_second": second_plan, "f_third": third_plan, "j_turn": turn_plan, "j_enter": enter_plan, "j_poop": poop_plan, "j_dark": dark_plan, "j_pounce": pounce_plan, "j_bear": bear_plan, "j_bigger": bigger_plan, "j_monkey": monkey_plan, "j_banana": banana_plan, "j_vines": vines_plan, "j_grab": grab_plan,
         "o_exit": exit_plan, "o_throw": throw_plan, "o_hit1": hit1_plan, "o_hit2": hit2_plan, "k_gun": gun_plan, "k_hits": hits_plan, "s_step": step_plan, "s_skate": skate_plan, "z_pass": pass_plan, "z_see": see_plan, "z_leap": leap_plan, "z_line": line_plan, "w_win": win_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
