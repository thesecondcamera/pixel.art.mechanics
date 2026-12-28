"""Plans of the reel "Race 4, part 2" (config/race4_part2.yaml): saws that become wheels, a gun that misses, a tank that is cut in
two; then a song, two children on a carpet, and a brother who leaves through the gun.

The machines are those of race4_part1. From the event "M@0" on, the clock is that of the song: `M@x` is x bars after it begins.
"""
from __future__ import annotations
import json
import os
import re

import numpy as np
import soundfile as sf

from pkc_anim import fx, pilot
from pkc_anim import race4_part1 as P1
from pkc_anim.formation import _at, _burst, _trail, drive, heading_at, hump, obj, weave
from pkc_anim.motion import ease
from pkc_anim.motion import impact_shake
from pkc_anim.formation import everywhere
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion
from pkc_anim.race1_part2 import _yaml, path
from pkc_anim.race2_part1 import Frame, on_track, rot
from pkc_anim.race3_part1 import after, kick, sunset, tp_arr
from pkc_anim.race3_robot import CHIP, PUFF, ROCK, look, pack
from pkc_anim import race3_robot as R3
from pkc_anim.race4_part1 import DRV, FLY, GUN, HORSE, SAW, Kitbag, flip, frame_of, ground, horses, jets, saws, tank_on, two_shot, G_, GSUN, H0
from pkc_anim.robot import bone
from pkc_anim.shots import ROOT, Plan, frames_of, track_frame
from pkc_anim.story import u_of

DRIVERS, POINTS, SINCE, LOOK = P1.DRIVERS, P1.POINTS, P1.SINCE, P1.LOOK
FIN = 4330.0                                             # the finish line
FLIGHT, FALL = 26.0, 2.5                                 # of the one who is shot over it: metres a second, and how little he weighs


# ------------------------------------------------------------------------------------------- config
def timeline(cfg):
    """As in part 1, but a line with `bar` begins on the song: bar 0 is just after the last line before it."""
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"]); end, T, M, bar = 0.0, {}, None, cfg["song"]["bar"]
    for ln in cfg["voice"]["lines"]:
        ln["path"] = os.path.join(d, ln["id"] + "_x.wav"); dur = sf.info(ln["path"]).duration - .08 if os.path.exists(ln["path"]) else len(ln["text"]) / 15.0
        if "bar" in ln:
            M = round(end + .25, 4) if M is None else M; ln["t"] = round(M + ln["bar"] * bar, 4)
        else:
            ln["t"] = round(end + ln["gap"], 4)
        end = ln["t1"] = ln["t"] + dur; T[ln["id"]] = ln

    def inside(ln, x):
        out = 0.0
        for a, b in ln.get("cut", [[0, 99]]):
            if x < b:
                return ln["t"] + (out + max(x - a, 0)) / ln.get("tempo", 1.0)
            out += b - a
        return ln["t"] + out / ln.get("tempo", 1.0)

    def when(x):
        if isinstance(x, (list, tuple)):
            return [when(q) for q in x]
        if not isinstance(x, str):
            return float(x)
        q = re.fullmatch(r"(\w+?)(?:@([\d.]+)|(\$))?([+-][\d.]+)?", x); more = float(q[4] or 0)
        if q[1] == "M":
            return round(M + float(q[2]) * bar + more, 4)
        ln = T[q[1]]; return round((inside(ln, float(q[2])) if q[2] else ln["t1"] if q[3] else ln["t"]) + more, 4)
    for ln in cfg["voice"]["lines"]:
        ln["pops"] = [inside(ln, p) for p in ln.get("pops", ())]
    return when


def load_cfg():
    cfg = _yaml("config/race4_part2.yaml", {}); when = timeline(cfg); nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, P1.N + 1)}
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
    for k in ("events", "slow", "open"):
        cfg[k] = {a: when(b) for a, b in cfg[k].items()} if isinstance(cfg[k], dict) else [when(q) for q in cfg[k]]
    cfg["M"] = when("M@0"); cfg["music"]["clips"] = [when(q) for q in cfg["music"]["clips"]]; cfg["duration"] = round(cfg["events"]["end"], 2); S = cfg["shots"]; t0 = [when(s["t0"]) for s in S] + [cfg["duration"]]
    for i, s in enumerate(S):
        s["t0"], s["t1"] = t0[i], t0[i + 1]
    for h in cfg["heroes"]:
        h["t0"], h["t1"] = when(h["t0"]), when(h["t1"])
    cfg["drivers"] = {k: DRIVERS[k] for k in P1.LEFT}; cfg["points"], cfg["friends"], cfg["palette_hex"] = POINTS, P1.CFG["friends"], P1.CFG["palette_hex"]; cfg["out_at"] = dict(zip(cfg["groups"]["saws"], cfg["events"]["slice"])) | dict(zip(cfg["groups"]["minigun"], cfg["events"]["strafe"])); return cfg


CFG = load_cfg()
EV, OUT_AT, G = CFG["events"], CFG["out_at"], CFG["groups"]
LEFT = [k for k in P1.LEFT if k not in OUT_AT]                                                               # the classification
REST = [k for k in LEFT if k not in (GUN, DRV, SAW, HORSE, FLY)]                                             # who only wants to see
SHOT = {s["name"]: s for s in CFG["shots"]}
CLOCK = [tuple(x) for x in CFG["slow"]]
FREEZES = []
hexes = lambda k: (LOOK[k].get("base", "#8888AA"), LOOK[k].get("lineColor", "#F4F4F0") if LOOK[k].get("line", "none") != "none" else LOOK[k].get("helmetColor", "#F4F4F0"))           # noqa: E731
CUT = G["saws"]
_keep = [k for k in P1.PROPS if not re.match(r"body|head|garage|trestle|cloth|dk\d|cr\d|sea|cl\d|dress|gantry", k)]
PROPS = {**{k: P1.PROPS[k] for k in _keep}, **{f"head{k}": ("head", LOOK[k].get("helmet", "#F4F4F0"), LOOK[k].get("helmetColor", "#1A1A22")) for k in P1.LEFT}, **{f"body{k}": ("pilot", *hexes(k)) for k in (GUN, DRV, *CUT)}, "dress": ("dress", 4060.0, 4560.0), "finish": ("finish",), **{f"half{k}{c}": ("kart_half", k, s) for k in CUT for c, s in (("r", 1), ("l", -1))},
         "bedroom": ("bedroom",), "toy_h": ("toy", hexes(DRV)[0], hexes(DRV)[1], LOOK[DRV].get("helmet", "#F4F4F0")), "toy_m": ("toy", hexes(GUN)[0], hexes(GUN)[1], LOOK[GUN].get("helmet", "#F4F4F0")), "paper_gun": ("paper_gun",), "toy_line": ("toy_line",), "button": ("button",), "button_top": ("button_top",), **{f"tear{i}": ("tear",) for i in range(8)}, **{f"pl{i}": ("plume", 1.5, .30) for i in range(16)}}


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t.copy()
    for a, b, v in CLOCK:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    """Frames, action times, action seconds since the cut, and seconds of the reel since the cut (for faces and children)."""
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    if name == "z_champ":
        k = t < EV["standing"] + .10; f, t = f[k], t[k]                                    # the classification covers the rest
    ta = act(t); return f, ta, ta - act(SHOT[name]["t0"]), t - SHOT[name]["t0"]


def au(name, ev, k=None):
    return float(act(EV[ev] if k is None else EV[ev][k]) - act(SHOT[name]["t0"]))


def line(i, x=0.0):
    ln = next(q for q in CFG["voice"]["lines"] if q["id"] == i); return min(ln["t"] + x, ln["t1"])


MOOD = {"j": .55, "s": .75, "g": .70, "h": .80, "w": .75, "m": 1.0, "c": 1.0, "x": 1.0, "z": .35}


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, bank=None, **props):
    r = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name))); m = len(f); w = MOOD.get(name[0], 0.0)
    if bank is not None:
        r[:, 2] += bank
    O = {} if name[0] == "k" or name == "x_face" else {"dress": obj(m, np.zeros((m, 3)))}
    if name[0] in "cmxz" and O:
        O["finish"] = on_track(np.full(m, FIN), 0.0, 0.0).put()
    O.update(props.pop("objects", {})); sky = {k: [[e, R3._mix(a, b, w)] for (e, a), (_, b) in zip(R3.GOLDEN[k], R3.EMBER[k])] for k in R3.GOLDEN}; return Plan(name, f, ta, karts, everywhere(karts, vis), cam, r, preset=preset, props=dict(objects=O, **props), look_overrides={"sky": sky})


def alive(name, but=()):
    t = SHOT[name]["t0"]; return [k for k in P1.LEFT if OUT_AT.get(k, 1e9) > t and k not in but]


def field(u, run, who, first=9.0, step=2.0, v=.22):
    return pack(u, run, [(k, first + step * i, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5]) for i, k in enumerate(who)], v, .6)


def horde(u, run, who, first=8.0, step=1.6):
    return {k: drive(u, k, run - first - step * i + .4 * np.sin(1.7 * u + i), (-.9, 3.6, -3.7, .9, -2.2, 2.1)[i % 6] + weave(u, k, .3, .8)) for i, k in enumerate(who)}


def stare_all(B, u, karts, scowl=.0, lid=.0, look_=0.0, but=(GUN, DRV)):
    for i, k in enumerate(q for q in karts if q not in but and q not in CFG["untagged"]):
        B.eyes(k, gaze=(.25 * np.sin(2 * u + i), .1), lid=np.maximum(lid, pilot.blink(u, [.4 + .3 * (i % 5)])), scowl=scowl, look=(look_ + .15 * np.sin(1.5 * u + i), 0))


def duo(B, u, m_=None, h_=None):
    B.eyes(GUN, **{**dict(lid=.05, scowl=.2), **(m_ or {})}); B.eyes(DRV, **{**dict(lid=.12, scowl=.3), **(h_ or {})})


# --------------------------------------------------------------------------------- what the machines do
def saw_arms(B, u, right, left, flat=0.0, spin=26.0):
    """The arms of 19 with the discs turned: flat 0 stands like a wheel, 1 lies like a table saw."""
    saws(B, u, 1.0, right, left, 0.0); fl = np.broadcast_to(np.asarray(flat, float), (len(u),))
    for c, sg in (("r", 1), ("l", -1)):
        q = B.O[f"saw_{c}"]; q[:, 3] = -spin * u; q[:, 4] = fl * np.pi / 2; q[:, 0] += -sg * .16 * fl


def siege(B, u, run, karts, F, sink=0.0, near=0.0, but=()):
    """Who is on the tank: 19 behind it with a saw in each side, 21 on its left, 42 above, everybody else at its back."""
    m = len(u); s_ = np.broadcast_to(np.asarray(sink, float), (m,)); jit = .02 * np.sin(47 * u)
    if SAW not in but:
        S = drive(u, SAW, run - 2.95, .06 * np.sin(5 * u)); karts[SAW] = S; x = 1.62 - .62 * s_ + jit; saw_arms(B, u, np.stack([x, 1.55 + 0 * u, .86 + 0 * u], 1), np.stack([-x, 1.55 + 0 * u, .86 + 0 * u], 1), 1.0, 40.0); B.eyes(SAW, gaze=(0, .2), lid=.16, scowl=1.0, look=(.1 * np.sin(2 * u), .05))
    if HORSE not in but:
        lat = -2.9 + .35 * np.maximum(np.sin(7.5 * u), 0) ** 3; karts[HORSE] = drive(u, HORSE, run - .4, lat, roll=.05 * np.sin(7.5 * u)); horses(B, u, on_track(run - .4, lat, 0.0), run, speed=.9); B.eyes(HORSE, gaze=(.8, .2), lid=.14, scowl=1.0, look=(-.7, .05))
    if FLY not in but:
        karts[FLY] = drive(u, FLY, run - 7.6, 1.5 + .4 * np.sin(1.2 * u), air=2.9 + .2 * np.sin(2.6 * u), pitch=-.18 * np.ones(m)); jets(B, u, 1.0, 1.0, 30 * u); B.eyes(FLY, gaze=(0, -.5), lid=.15, scowl=.9)
    H = horde(u, run + near, [k for k in REST if k not in but], 6.8, 1.35); karts.update(H); stare_all(B, u, H, .8, .15); return karts


def big_gun(B, u, k=1.0):
    """The barrel swells until a brother fits in it."""
    m = len(u); k = np.broadcast_to(np.asarray(k, float), (m,)); B.K["cannon"] = np.stack([1 + .42 * k, np.ones(m), 1 + .42 * k], 1)


def no_driver(B, on=True):
    B.off(DRV, "driver", "helmet", on=on)


def tears(B, u, H, first=0, n=4, rate=.55, size=.020, wind=0.0, start=0.0):
    """Drops from both eyes of the head H: they swell, run down, fall. wind: how far they fly backwards instead."""
    m = len(u)
    for i in range(n):
        sg = 1 if i % 2 else -1; ph = (u * rate + i / n + .13 * (i // 2)) % 1.0; on = u * rate + i / n + .13 * (i // 2) > start; run_ = np.clip((ph - .25) / .75, 0, 1); z = -.030 - .115 * run_ ** 1.6 * (1 - .8 * wind); y = .146 + .012 * np.sin(np.pi * run_) - .30 * wind * run_ ** 1.5; x = sg * (.058 + .03 * run_ + .16 * wind * run_); B.O[f"tear{first + i}"] = H.put(np.stack([x, y, z], 1), (0, 0, 0), size * np.clip(ph / .22, .05, 1), on & (ph < .97))


# ========================================================================================= the attack
def out_plan():
    """They come down where the tank was; it leaves between them, at the camera."""
    f, ta, u, _ = shot_frames("j_out"); m = len(u); B = Kitbag(m); s0 = 4130.0; t = au("j_out", "land"); who = alive("j_out", (GUN, DRV, FLY)); run = s0 + 13.0 * u + 9.0 * ease(u_of(u, .05, .9)) * 1.4; F = on_track(run, .5 * np.sin(2.4 * u), 0.0, pitch=.05 * hump(u_of(u, 0, .7)), turn=.10 * np.sin(2.4 * u + 1)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=.5 * np.sin(1.5 * u)); duo(B, u, dict(lid=0, look=(.9 * hump(u_of(u, .1, 1.4)), 0)), dict(scowl=.8)); base = s0 + 13.0 * u * .75
    for i, k in enumerate(who):
        a = 2 * np.pi * i * .382 + .4; r = 1.6 + .85 * (i % 5); x, y = r * np.cos(a), r * np.sin(a) * 1.5; calm = k in CFG["untagged"]; y = -5.0 if calm else y; d = .05 * (i % 6); h = (1.2 + .5 * (i % 4)) * np.clip(1 - (u / (t + d)) ** 2, 0, 1) + .30 * hump(u_of(u, t + d, t + d + .28)); q = drive(u, k, base + y - 2.0 - .45 * i * ease(u_of(u, t, t + 1.4)), np.clip(x, -4.4, 4.4), air=h, pitch=-.35 * np.clip(1 - u / (t + d), 0, 1), roll=.25 * np.sin(2.1 * i) * np.clip(1 - u / (t + d), 0, 1)); q[:, 3] += (0 if calm else .8) * np.sin(1.7 * i) * (1 - ease(u_of(u, t, t + .9))); karts[k] = q
    karts[FLY] = drive(u, FLY, base - 5.0, -1.5, air=3.6 - .4 * u, pitch=-.2 * np.ones(m)); P1.armed(B, u, karts); stare_all(B, u, karts, .9, .1); e = ease(u / u[-1]); c = tp_arr(run + 7.4 - .6 * e, 3.2 - 2.4 * e, .55 + 1.0 * e); return make("j_out", f, ta, karts, look(c, tp_arr(run - 1.6, 0, 1.15), 28.0), [(.05, .05, .2)] + [(t + .05 * i, .035, .14) for i in range(6)], preset=sunset(s0, 150, 9.0), bank=.10 - .16 * e, **B.props(), fill_light=np.full(m, .5))


R_SAW = .74                                              # radius of a saw, teeth included


def riding(B, u, run, lat, up, side=1.28, spin=26.0):
    """19 on its two saws, `up` m over the road."""
    m = len(u); up = np.broadcast_to(np.asarray(up, float), (m,)); z = R_SAW - .06 - up; w = lambda sg: np.stack([0 * u + sg * side, .16 + 0 * u, z], 1); wob = .05 * np.sin(6 * u); karts = {SAW: drive(u, SAW, run, lat, air=up, pitch=.05 + wob, roll=.05 * np.sin(4 * u))}; saw_arms(B, u, w(1), w(-1), 0.0, spin); return karts        # noqa: E731


def up_plan():
    """The arms come down, the teeth bite the road, the kart goes up."""
    f, ta, u, _ = shot_frames("s_up"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 19.0; run = s0 + v * u; t = au("s_up", "plant"); k = ease(u_of(u, t - .45, t), "in"); up = 1.05 * path(u, [t - .05, t + .28, t + .42, t + .60], [0, 1.12, .95, 1.0]) * (u > t - .05); lat = .25 * np.sin(1.6 * u); karts = {SAW: drive(u, SAW, run, lat, air=up, pitch=.16 * hump(u_of(u, t - .05, t + .5)))}
    hi = lambda sg: np.tile([sg * 1.7, .75, 1.75], (m, 1)); lo = lambda sg: np.stack([0 * u + sg * 1.28, .16 + 0 * u, R_SAW - .06 - up], 1); saw_arms(B, u, blend(hi(1), lo(1), k), blend(hi(-1), lo(-1), k), 0.0, 24.0)                      # noqa: E731
    B.eyes(SAW, gaze=(.5 * np.sin(3 * u) * (u < t), .3 - .9 * u_of(u, t, t + .3)), lid=.08, scowl=.9 * ease(u_of(u, t - .3, t + .1)), look=(.2 * np.sin(1.4 * u), 0)); H = field(u, run, alive("s_up", (SAW, GUN, DRV, FLY))[:14], 7.0, 2.0); karts.update(H); P1.armed(B, u, karts, (SAW,)); stare_all(B, u, H, 0, 0); e = ease(u / u[-1]); a = .80 - 1.10 * e; Rr = 4.9 + .9 * e; c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .45 + .30 * e); B.lamp("glow2", tp_arr(run, lat, .3), 700.0 * u_of(u, t - .05, t) * (.7 + .3 * np.sin(60 * u))); return make("s_up", f, ta, karts, look(c, tp_arr(run, 0.0, .85 + .6 * up), 25.0), [(t, .06, .22)] + [(t + .1 * i, .010, .06) for i in range(12)], preset=sunset(s0, 150, 11.0), bank=.12 - .20 * e, **B.props(), fill_light=np.full(m, .6))


def cut_plan():
    """Three karts between its wheels, one after the other; each one leaves in two halves, and its driver straight up."""
    f, ta, u, _ = shot_frames("s_cut"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 21.0; run = s0 + v * u; T = [au("s_cut", "slice", i) for i in range(3)]; side = (1, -1, 1); lat = path(u, [0, *T, u[-1] + .1], [0, -.95, .95, -.95, 0]); karts = riding(B, u, run, lat, 1.05 + .10 * np.abs(np.sin(5 * u)), 1.28, 30.0); B.eyes(SAW, gaze=(0, -.7), lid=.10, scowl=1.0); B.lamp("glow2", tp_arr(run + 1.0, lat, .6), 900.0 * sum(kick(u, t, .14) for t in T))
    for i, (t, sg, k) in enumerate(zip(T, side, CUT)):
        n = int(np.argmin(np.abs(u - t))); l0 = lat[n] + sg * 1.28; gap = 1.5 + 3.2 * np.clip(t - u, 0, 1.0); road = drive(u, k, run + gap, l0 + weave(u, k, .12, 1.2) * np.clip(t - u, 0, 1)); karts[k] = road; gone = u >= t; x = after(u, t); s = run[n] + 1.5 + 32.0 * (1 - np.exp(-x / 1.25)); B.off(k, *R3.WHEELS, "body", "driver", "helmet", on=gone)
        for part in ("seat", "steering", "frame", "wing", "star"):
            pass
        for c, q in (("r", 1), ("l", -1)):
            Fh = on_track(s, l0 + q * (2.1 * x + .02), .02 + .55 * hump(u_of(x, 0, .5)), 0.0, q * 1.35 * ease(u_of(x, .05, .75)), -q * .55 * ease(u_of(x, 0, .9))); B.O[f"half{k}{c}"] = Fh.put((0, 0, 0), vis=gone)
        C = tp_arr(s, l0, .7 + 7.6 * x - 4.9 * x ** 2); O, S, H = pilot.flying(u, C, on_track(s, l0, 0.0).R @ rot(-.4 - 2.0 * x, .5 * np.sin(5 * x), 1.5 * x), k, reach=.75 + .25 * np.sin(22 * x), kick=1.5 * x, lid=0.0, look=(0, .3)); B.S.update(S)
        for q in O.values():
            q[:, 7] = gone & (C[:, 2] > track_frame(s0)[0][0, 2] - .5)
        B.O.update(O)
    H = field(u, run, alive("s_cut", (SAW, GUN, DRV, FLY, *CUT))[:14], 8.0, 1.9); karts.update(H); P1.armed(B, u, karts, (SAW,)); stare_all(B, u, H, 0, 0); x = u / u[-1]; c = tp_arr(run + 9.4 - .6 * x, 2.2 * np.cos(1.2 * u), 1.0 + .9 * ease(x)); return make("s_cut", f, ta, karts, look(c, tp_arr(run + 1.0, .35 * lat, 1.25), 33.0), [(t, .06, .20) for t in T] + [(.12 * i, .007, .06) for i in range(20)], preset=sunset(s0, 150, 11.0), bank=.10 * np.sin(1.7 * u), **B.props(), fill_light=np.full(m, .6))


def dance(u, amp=2.0, hz=.62):
    """The tank does not stay where the bullets go."""
    return amp * np.sin(2 * np.pi * hz * u) + .3 * np.sin(2 * np.pi * 1.9 * hz * u)


def fire_plan():
    """Seen from in front of the tank: the gun behind and above it looks for it, left, right, left."""
    f, ta, u, _ = shot_frames("g_fire"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 20.0; run = s0 + v * u; t = au("g_fire", "fire_on"); lat = dance(u) * ease(u_of(u, t - .2, t + .3)); lag = np.interp(u - .22, u, lat); F = on_track(run, lat, 0.0, roll=-.05 * np.cos(4 * u), turn=-.16 * np.cos(2 * np.pi * .62 * u) * u_of(u, t - .2, t + .3)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=.4 * np.sin(2 * u)); duo(B, u, dict(lid=0, look=(2.0 * np.sin(1.2 * u + .5).clip(-.45, .45), 0)), dict(lid=.05, scowl=.7, look=(0, 0)))
    h = 4.3 + .15 * np.sin(3 * u); karts[FLY] = drive(u, FLY, run - 5.6, .5 * lag + .2, air=h, pitch=-.24 * np.ones(m), roll=.10 * np.sin(2 * u)); fire = (np.sin(2 * np.pi * 15 * u) > -.2) & (u > t); jets(B, u, 1.0, 1.0, 45.0 * u, fire); B.eyes(FLY, gaze=(0, -.6), lid=.10, scowl=1.0); H = field(u, run, alive("g_fire", (GUN, DRV, FLY, SAW, HORSE))[:14], 8.5, 1.9); karts.update(H); stare_all(B, u, H, .2, .05); B.lamp("glow2", tp_arr(run - 4.0, .5 * lag, h + .8), 300.0 * fire); e = ease(u / u[-1]); c = tp_arr(run + 8.0 - .8 * e, 1.7 - 3.0 * e, .85 + .5 * e)
    p = make("g_fire", f, ta, karts, look(c, tp_arr(run - 2.4, .62 * lat, 2.35), 24.0), [(x, .009, .05) for x in np.arange(t, u[-1], .07)], preset=sunset(s0, 150, 11.0), bank=.07 * np.sin(2 * u), **B.props(), fill_light=np.full(m, .5)); p.fire, p.aim, p.lead, p.run = fire, lag, -1.2, run; return p


def hit_plan():
    """The tank steps aside; whoever is behind it does not."""
    f, ta, u, _ = shot_frames("g_hit"); m = len(u); B = Kitbag(m); s0, v = 4120.0, 20.0; run = s0 + v * u; Ts = [au("g_hit", "strafe", i) for i in range(4)]; tgl = (-1.7, 1.8, -1.6, 1.7); D = (9.0, 11.5, 10.0, 12.5); aim_ = path(u, [0, Ts[0], Ts[1] - .12, Ts[1], Ts[2] - .12, Ts[2], Ts[3] - .12, Ts[3], u[-1] + .1], [tgl[0], tgl[0], tgl[0] * .4, tgl[1], tgl[1] * .4, tgl[2], tgl[2] * .4, tgl[3], tgl[3]]); lat = -1.05 * aim_; h = 3.3 + .15 * np.sin(3 * u); karts = {FLY: drive(u, FLY, run, .35 * aim_, air=h, pitch=-.20 * np.ones(m), roll=.06 * np.sin(3 * u))}; fire = (np.sin(2 * np.pi * 15 * u) > -.2) & (u < Ts[3] + .2); jets(B, u, 1.0, 1.0, 45.0 * u, fire); B.off(FLY)
    st = run + 15.5; F = on_track(st, lat, 0.0, turn=-.12 * np.gradient(lat, u) / 6); k_, T = tank_on(B, u, F, dist=st, ground=ground(st, m), turret=np.pi * .0 + .5 * np.sin(2 * u)); karts.update(k_); boom = []
    for i, (t, k) in enumerate(zip(Ts, G["minigun"])):
        road = drive(u, k, run + D[i] + 1.2 * (t - u), tgl[i] + weave(u, k, .35, 1.3) * np.clip(2 * (t - u), 0, 1)); karts[k] = flip(u, k, road, t, (13.0, 4.5 * np.sign(tgl[i]), 8.8), (5.0, 11.0 * np.sign(tgl[i]), 3.0)); boom.append(road[int(np.argmin(np.abs(u - t))), :3])
    e = ease(u / u[-1]); c = tp_arr(run - 4.8 + .7 * e, .5 * aim_ * .5 - 1.7 + 3.2 * e, h + 1.7 - .3 * e); B.lamp("glow2", tp_arr(run + 1.8, .35 * aim_, h + .8), 260.0 * fire); B.lamp("glow", np.array(boom)[np.clip(np.searchsorted(Ts, u - .4), 0, 3)] + [0, 0, 1.0], 2500.0 * sum(kick(u, t, .16) for t in Ts)); p = make("g_hit", f, ta, karts, look(c, tp_arr(run + 9.5, .25 * aim_, 1.0), 25.0), [(t, .045, .18) for t in Ts] + [(x, .008, .05) for x in np.arange(0, Ts[3] + .2, .07)], preset=sunset(s0, 25, 11.0), bank=.08 * np.sin(2.5 * u), **B.props()); p.fire, p.aim, p.lead, p.run = fire, aim_, 11.0, run; return p


def beside(B, u, run, karts, lat, ds=0.0, roll=0.0, turn=0.0, look_=-.7, gaze=.6, lid=.14):
    """21 and its horses next to the tank."""
    karts[HORSE] = drive(u, HORSE, run + ds, lat, roll=roll); karts[HORSE][:, 3] += turn; F = frame_of(karts[HORSE]); horses(B, u, F, run, speed=.9); B.eyes(HORSE, gaze=(gaze, .2), lid=lid, scowl=1.0, look=(look_, .08))


def side_plan():
    """Fire comes up along the left side of the tank."""
    f, ta, u, _ = shot_frames("h_side"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 20.0; run = s0 + v * u; karts, T = tank_on(B, u, on_track(run, .7, 0.0), dist=run, ground=ground(run, m), turret=.0); e = ease(u_of(u, .1, u[-1] * .85)); beside(B, u, run, karts, -2.5, -8.5 + 7.7 * e, look_=-.15 - .5 * u_of(u, 1.0, u[-1])); duo(B, u, dict(lid=.03, look=(.7 * ease(u_of(u, u[-1] * .6, u[-1])), 0), gaze=(-.7, 0))); H = field(u, run, alive("h_side", (GUN, DRV, HORSE, SAW))[:13], 10.0, 1.8); karts.update(H); P1.armed(B, u, karts, (HORSE,)); stare_all(B, u, H, .3, .05, but=(GUN, DRV, HORSE)); B.lamp("glow", tp_arr(run - 6 + 7.7 * e, -2.5, 1.0), 260.0 + 60 * np.sin(17 * u)); c = tp_arr(run - 1.6 + 6.6 * e, -3.4 + 1.0 * e, 3.9 - .3 * e); return make("h_side", f, ta, karts, look(c, tp_arr(run - 6.6 + 5.6 * e, -1.75 + .35 * e, .85), 24.0 + 2 * e), [(.17 * i, .009, .06) for i in range(20)], preset=sunset(s0, 150, 10.0), bank=-.10 + .10 * e, **B.props(), fill_light=np.full(m, .6))


def look_plan():
    """Its eyes; then his."""
    f, ta, u, _ = shot_frames("h_look"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 20.0; run = s0 + v * u; F = on_track(run, .7, .005 * np.sin(40 * u)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); E = u[-1]; t = E * .46; turn = ease(u_of(u, .12, .50)); beside(B, u, run, karts, -2.5, -.5, look_=-.10 - 1.0 * turn, gaze=.2 + .7 * turn, lid=.12 + .16 * u_of(u, .45, .7)); duo(B, u, dict(lid=np.maximum(.0, pilot.blink(u, [t + .45])), scowl=0.0, gaze=(-.9, -.35), look=(.75, -.05)), dict()); H = field(u, run, alive("h_look", (GUN, DRV, HORSE, SAW))[:10], 10.0, 1.8); karts.update(H); P1.armed(B, u, karts, (HORSE,)); K = frame_of(karts[HORSE]); x = u / E; c1, t1 = K.at(np.stack([.92 - .12 * x, .98 - .16 * x, .98 + 0 * x], 1)), K.at((0, -.30, .82)); c2, t2 = T.at(np.stack([-1.05 + .15 * x, 1.6 - .3 * x, 1.15 + 0 * x], 1)), T.at((0, -.15, 1.02)); q = (u > t)[:, None]; B.lamp("glow", K.at((.6, 1.8, 1.0)), 90.0 + 25 * np.sin(17 * u)); return make("h_look", f, ta, karts, look(np.where(q, c2, c1), np.where(q, t2, t1), 50.0), preset=sunset(s0, 150, 10.0), bank=.05 * np.where(u > t, -1, 1), **B.props(), fill_light=np.full(m, .8))


def ram_plan():
    """Three blows from the left. The tank gives way a little more each time."""
    f, ta, u, _ = shot_frames("h_ram"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 18.0; run = s0 + v * u; T_ = [au("h_ram", "rams", i) for i in range(3)]; sh = sum((.35 + .15 * i) * ease(u_of(u, t, t + .22), "out") for i, t in enumerate(T_)); lat = .2 + sh; rk = sum((.10 + .05 * i) * np.exp(-after(u, t) / .22) * np.cos(16 * after(u, t)) * (u >= t) for i, t in enumerate(T_)); F = on_track(run, lat, 0.0, roll=rk, turn=-.05 * sh); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); w = np.max([np.exp(-((u - t) / .13) ** 2) for t in T_], 0); beside(B, u, run, karts, lat - 3.35 + 1.05 * w, -.3, roll=.18 * w, turn=-.22 * w, look_=-.6); duo(B, u, dict(lid=.7 * w, scowl=.4, look=(.6 - .9 * w, 0), roll=-.5 * rk * 4), dict(lid=.05 + .6 * w, scowl=.9, look=(.3 - .5 * w, 0)))
    H = field(u, run, alive("h_ram", (GUN, DRV, HORSE, SAW))[:12], 11.5, 1.8); karts.update(H); P1.armed(B, u, karts, (HORSE,)); stare_all(B, u, H, 0, 0, but=(GUN, DRV, HORSE)); B.lamp("glow", tp_arr(run + 1.5, lat - 2.4, 1.0), 200.0 + 900.0 * sum(kick(u, t, .15) for t in T_)); x = u / u[-1]; c = tp_arr(run - 6.0 + .9 * ease(x), -3.6 + 1.7 * x, 2.5 - .5 * x); return make("h_ram", f, ta, karts, look(c, tp_arr(run + .3, lat - 1.35, .95), 30.0 + 3 * x), [(t, .06 + .02 * i, .24) for i, t in enumerate(T_)], preset=sunset(s0, 150, 10.0), bank=.10 * np.sin(2.2 * u), **B.props(), fill_light=np.full(m, .6))


def watch_plan():
    """Thirteen karts for one front row: they pass each other without taking their eyes off the tank."""
    f, ta, u, _ = shot_frames("w_watch"); m = len(u); B = Kitbag(m); s0, v = 4100.0, 24.0; run = s0 + v * u; karts = {}; E = u[-1]; who = REST
    for i, k in enumerate(who):
        r, c = divmod(i, 3); go = ease(u_of(u, .15 + .12 * (i % 5), E * .55 + .12 * (i % 5))); ahead = (3.4 if i % 2 else -2.6) * go; karts[k] = drive(u, k, run - 3.0 * r + ahead, (-2.9, 0.0, 2.9)[c] + .75 * (-1) ** (r + c) * hump(go) + weave(u, k, .18, .7), roll=.05 * hump(go) * (-1) ** i)
    stare_all(B, u, karts, 0.0, 0.0); x = u / E; e = ease(x); c = tp_arr(run + 6.6 - 7.4 * e, 3.9 * np.cos(np.pi * x) * .9, .80 + 2.0 * np.sin(np.pi * x) * .7); return make("w_watch", f, ta, karts, look(c, tp_arr(run - 4.0 - 5.0 * e, .5 * np.cos(np.pi * x), .70), 21.0), [(.13 * i, .010, .07) for i in range(24)], preset=sunset(s0, 150, 10.0), bank=.14 * np.cos(np.pi * x), **B.props(), fill_light=np.full(m, .6))


def in_plan():
    """19 comes up behind the tank on its wheels of steel, lies them flat, and drives them into both sides."""
    f, ta, u, _ = shot_frames("s_in"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 18.0; run = s0 + v * u; t = au("s_in", "bite"); F = on_track(run, 0.0, .010 * np.sin(55 * u) * (u > t)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); near = ease(u_of(u, 0, t - .25)); up = 1.05 * (1 - ease(u_of(u, .25, t - .35))); S = drive(u, SAW, run - 2.95 - 5.0 * (1 - near), 0.0, air=up); karts[SAW] = S; fl = ease(u_of(u, t - .75, t - .35)); w = ease(u_of(u, t - .25, t), "in"); deep = .35 * u_of(u, t, u[-1]); lo = np.stack([1.28 + 0 * u, .16 + 0 * u, R_SAW - .06 - up], 1); hi = np.stack([2.15 + 0 * u, 1.45 + 0 * u, .95 + 0 * u], 1); g_ = np.stack([1.62 - .62 * deep, 1.55 + 0 * u, .86 + .012 * np.sin(60 * u)], 1); q = blend(blend(lo, hi, fl), g_, w); saw_arms(B, u, q, q * [-1, 1, 1], fl, 34.0); B.eyes(SAW, gaze=(0, .1), lid=.16, scowl=1.0)
    beside(B, u, run, karts, -4.2, 1.5, look_=-.6); duo(B, u, dict(lid=0, look=(1.0 * ease(u_of(u, t - .2, t + .1)), -.1), gaze=(-.6, -.6)), dict(lid=.0, look=(-.7 * u_of(u, t, t + .2), 0))); H = field(u, run, [k for k in REST][:10], 11.0, 1.8); karts.update(H); stare_all(B, u, H, 0, 0, but=(GUN, DRV, HORSE)); e = ease(u_of(u, 0, t + .1)); a = -.25 + 1.75 * e; Rr = 7.4 - 2.0 * e; c = tp_arr(run - 1.4 + Rr * np.cos(a), Rr * np.sin(a), 1.0 + 1.3 * e); B.lamp("glow2", F.at((2.1, -1.4, 1.5)), 110.0 * (u > t) * (.7 + .3 * np.sin(70 * u))); return make("s_in", f, ta, karts, look(c, tp_arr(run - 1.1 - .5 * e, .55 * e, 1.0), 25.0 + 7 * e), [(t, .08, .3)] + [(t + .07 * i, .014, .05) for i in range(18)], preset=sunset(s0, 150, 10.0), bank=-.10 + .16 * e, **B.props(), fill_light=np.full(m, .6))


def deep_plan():
    """The older one, with a saw on either side of him."""
    f, ta, u, _ = shot_frames("s_deep"); m = len(u); B = Kitbag(m); s0, v = 4150.0, 17.0; run = s0 + v * u; F = on_track(run, 0.0, .014 * np.sin(57 * u), roll=.010 * np.sin(49 * u)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=.75); siege(B, u, run, karts, F, .35 + .25 * u / u[-1]); a = path(u, [0, .35, .75, 1.1, 9], [.8, .8, -.8, 0, 0]); duo(B, u, dict(lid=0, look=(-.5, 0)), dict(lid=.0, scowl=.35, gaze=(-.8 * np.sign(a) * (np.abs(a) > .2), 0), look=(a, 0))); x = u / u[-1]; c = F.at(np.stack([.9 - .7 * x, 3.4 - .5 * x, 1.75 - .15 * x], 1)); return make("s_deep", f, ta, karts, look(c, F.at((0, -.45, 1.42)), 31.0 + 4 * x), [(.06 * i, .016, .05) for i in range(24)], preset=sunset(s0, 150, 10.0), bank=.06 * np.sin(5 * u), **B.props(), fill_light=np.full(m, .8))


# ============================================================================================ the song
def scene(name, at, sink, v=12.0, turret=0.0, k=0.0, empty=False, near=1.2):
    """The tank under siege, for the shots of the song: everything but the camera."""
    f, ta, u, w = shot_frames(name); m = len(u); B = Kitbag(m); run = at + v * u; F = on_track(run, 0.0, .006 * np.sin(57 * u)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=turret); siege(B, u, run, karts, F, sink, near); big_gun(B, u, k); no_driver(B, empty); return f, ta, u, w, m, B, run, F, T, karts


def real_plan():
    """He looks left: a saw. Right: a saw. Then he looks at nothing, and knows."""
    f, ta, u, w, m, B, run, F, T, karts = scene("m_real", 4240.0, .55); a = path(w, [0, .5, .95, 1.45, 2.0, 9], [.85, .85, -.75, -.75, 0, 0]); q = ease(u_of(w, 1.5, 2.2)); duo(B, u, dict(gaze=(-.8 * np.sign(a) * (np.abs(a) > .2) * (1 - q), -.5 + .2 * q), look=(a, -.04 - .06 * q), lid=np.maximum(.16 * q, pilot.blink(w, [1.0, 2.35])), scowl=0.0, low=.30 * q), dict(look=(.3, 0))); x = w / w[-1]; c = T.at(np.stack([.70 - .50 * x, 2.55 - .75 * x, 1.32 - .16 * x], 1)); return make("m_real", f, ta, karts, look(c, T.at((0, -.12, 1.02)), 42.0 + 8 * x), preset=sunset(4240.0, 150, 8.0), bank=.03 * np.sin(1.3 * w), **B.props(), fill_light=np.full(m, .9))


def no_plan():
    """The older one turns round to him and shakes his head."""
    f, ta, u, w, m, B, run, F, T, karts = scene("m_no", 4250.0, .60); t = line("m2") - SHOT["m_no"]["t0"]; sh = .22 * np.sin(11 * (w - t)) * hump(u_of(w, t, t + 1.0)); duo(B, u, dict(low=.3), dict(gaze=(.5, .4), lid=.04, scowl=-.35, low=.35, look=(-.62 * ease(u_of(w, 0, .4)) + sh, .10))); H = F.at((0, .10, 1.10)); x = w / w[-1]; c = F.at(np.stack([1.05 - .15 * x, 1.75 - .25 * x, 1.32 + 0 * x], 1)); K = Frame(F.at((0, .45 - .342, .33 + .79)), F.R @ rot(.10 + 0 * u, 0 * u, -.62 * ease(u_of(w, 0, .4)) + sh), 1.10); tears(B, w, K, 0, 4, .45, .020, start=.55); return make("m_no", f, ta, karts, look(c, H, 50.0 + 6 * x), preset=sunset(4240.0, 150, 8.0), bank=-.04 + .02 * x, **B.props(), fill_light=np.full(m, .9))


def dream_plan():
    """Slowly closer to the younger one; he is calm. In the end he smiles."""
    f, ta, u, w, m, B, run, F, T, karts = scene("m_dream", 4258.0, .66); s = ease(u_of(w, line("m4") - SHOT["m_dream"]["t0"] - .3, line("m4") - SHOT["m_dream"]["t0"] + .6)); duo(B, u, dict(gaze=(-.15 + .15 * s, -.35 + .7 * s), lid=np.maximum(.12 + .08 * s, pilot.blink(w, [1.1, 3.0, 4.6])), scowl=-.25, low=.30 + .42 * s, look=(.08 * np.sin(.8 * w), -.06 + .10 * s)), dict(look=(-.6, .1))); x = w / w[-1]; e = ease(x); c = T.at(np.stack([-.75 + .65 * e, 2.4 - .85 * e, 1.25 - .10 * e], 1)); K = Frame(T.at((0, .25 - .342, .24 + .79)), F.R @ rot(-.06 + .10 * s, 0 * u, .08 * np.sin(.8 * w)), 1.10); tears(B, w, K, 0, 4, .30, .018, start=1.05); return make("m_dream", f, ta, karts, look(c, T.at((0, -.10, 1.035)), 44.0 + 14 * e), preset=sunset(4240.0, 150, 8.0), bank=.03 - .05 * e, **B.props(), fill_light=np.full(m, .95))


KID_H, KID_M = .76, .62                                  # how tall they are, against now


def room(B, m, warm=1.0):
    B.O["bedroom"] = G_(m, 0, 0).put(); B.lamp("glow2", H0 + [-1.35, 1.2, 1.9], 150.0 * warm); B.lamp("glow", H0 + [1.6, -1.6, 2.3], 70.0 * warm)


def kcam(m, c, t, lens):
    full = lambda p: np.stack([np.broadcast_to(np.asarray(a, float), (m,)) for a in p], 1) + H0; return look(full(c), full(t), lens)                        # noqa: E731


def kid(B, w, who, x, y, yaw, **kw):
    k = KID_H if who == DRV else KID_M; g = G_(len(w), x, y, yaw); F = Frame(g.P, g.R, k); O, S, H = pilot.kneel(w, F, who, head=1.12 if who == DRV else 1.25, **kw); B.O.update(O); B.S.update(S); return F, H


def toy_at(B, n, m, x, y, yaw=0.0, z=0.0, pitch=0.0, scale=1.15):
    F = G_(m, x, y, yaw, .03 + np.asarray(z)); T = Frame(F.P, F.R @ rot(np.broadcast_to(np.asarray(pitch, float), (m,)), np.zeros(m), np.zeros(m))); B.O[n] = T.put(scale=scale); return T


def hold(F, T, at=(0, -.05, .15)):
    """A point on a toy, in the frame of the child F."""
    return np.einsum("mji,mj->mi", F.R, T.at(at) - F.P) / F.k


def play_plan():
    """The end of an afternoon. The big one has his car win."""
    f, ta, u, w = shot_frames("k_play"); m = len(u); B = Kitbag(m); room(B, m); s = ease(u_of(w, line("k1") - SHOT["k_play"]["t0"], w[-1])); xh, xm = -.55 + .60 * s + .10 * np.sin(5 * w), -.10 + .40 * s + .08 * np.sin(5 * w + 2); Th, Tm = toy_at(B, "toy_h", m, xh, .02, -np.pi / 2), toy_at(B, "toy_m", m, xm, .34, -np.pi / 2); Fh, Fm = Frame(G_(m, -.55, .45, np.pi).P, G_(m, 0, 0, np.pi).R, KID_H), None
    t = line("k1") - SHOT["k_play"]["t0"]; talk = .05 * np.abs(np.sin(10 * w)) * u_of(w, t, t + .1); F, H = kid(B, w, DRV, -.62, .62, np.pi + .25, right=hold(Frame(G_(m, -.62, .62).P, G_(m, 0, 0, np.pi + .25).R, KID_H), Th), look=(.12 * np.sin(w), -.18 + .45 * ease(u_of(w, t + .5, t + 1.2)) + talk), gaze=(0, -.4 + .9 * u_of(w, t + .5, t + 1.2)), lid=np.maximum(.04, pilot.blink(w, [.9, 2.2])), low=.35, lean=.42 - .22 * u_of(w, t + .5, t + 1.2)); F2, H2 = kid(B, w, GUN, .42, .80, np.pi - .30, right=hold(Frame(G_(m, .42, .80).P, G_(m, 0, 0, np.pi - .30).R, KID_M), Tm), look=(.75 * ease(u_of(w, t + .2, t + .7)), -.10), gaze=(-.4, 0), lid=np.maximum(.0, pilot.blink(w, [1.5])), low=.35, lean=.40)
    B.O["toy_line"] = G_(m, 1.15, -.30, np.pi / 2).put(); e = ease(w / w[-1]); return make("k_play", f, ta, {}, kcam(m, (.55 - .45 * e, -2.0 + .25 * e, .92 - .12 * e), (-.12, .40, .47), 32.0 + 3 * e), preset=GSUN, bank=.02 * np.sin(w), **B.props(), fill_light=np.full(m, .55))


def both_plan():
    """The little one throws both arms up."""
    f, ta, u, w = shot_frames("k_both"); m = len(u); B = Kitbag(m); room(B, m); t = line("k2") - SHOT["k_both"]["t0"]; j = ease(u_of(w, t + .1, t + .45)); hop = .10 * np.abs(np.sin(7 * w)) * j; up = np.array([.30, .10, 1.42]); F2, H2 = kid(B, w, GUN, .24, .62, np.pi + .05, hop=hop, right=blend(np.tile([.22, .30, .55], (m, 1)), np.tile(up, (m, 1)), j), left=blend(np.tile([-.22, .30, .5], (m, 1)), np.tile(up * [-1, 1, 1], (m, 1)), j), look=(.55 * (1 - j) + .15 * j, .12 * j), gaze=(-.3, .3), lid=np.maximum(.02, pilot.blink(w, [.1])), low=.15 + .55 * j, lean=.12)
    hand = F2.at(F2.R[:, 0] * 0 + (blend(np.tile([.22, .30, .55], (m, 1)), np.tile(up, (m, 1)), j) + [0, .0, .08])); B.O["toy_m"] = obj(m, hand, (.3 * j, 0, .8 + .4 * np.sin(6 * w)), 1.0); toy_at(B, "toy_h", m, -.50, -.05, -np.pi / 2); F, H = kid(B, w, DRV, -.52, .72, np.pi - .25, look=(-.65, .02), gaze=(.5, 0), lid=.10, low=.70 * ease(u_of(w, t, t + .5)), lean=.18); e = ease(w / w[-1]); return make("k_both", f, ta, {}, kcam(m, (.10, -1.35 + .15 * e, .80), (-.06, .60, .64), 38.0), preset=GSUN, **B.props(), fill_light=np.full(m, .6))


def climb_plan():
    """Out of the seat and along the barrel, which opens for him."""
    f, ta, u, w, m, B, run, F, T, karts = scene("c_climb", 4275.0, .72, k=1.0, empty=True); x = w / w[-1]; y = .75 + 1.15 * x; O, S, H = pilot.stand(w, Frame(T.at(np.stack([0 * u, y, .60 + .05 * np.abs(np.sin(9 * w))], 1)), T.R), DRV, crouch=.75, lean=.95, right=(.14, .55, .10), left=np.stack([0 * w - .14, .50 + .1 * np.sin(12 * w), 0 * w + .10], 1), look=(-.25, .55), gaze=(0, 0), lid=.06, scowl=-.2, low=.3, walk=1.2 * x, stride=.10); B.O.update(O); B.S.update(S); duo(B, u, dict(gaze=(0, -.1), low=.45, lid=.12, scowl=-.2), dict()); B.O.pop(f"head{DRV}"); B.ride.pop(f"head{DRV}", None); B.O.update(O); B.S.update(S); c = T.at(np.stack([2.9 - .7 * x, 4.4 - .3 * x, 1.75 - .2 * x], 1)); return make("c_climb", f, ta, karts, look(c, T.at(np.stack([0 * u, 1.05 + .3 * x, .85 + 0 * u], 1)), 27.0 + 2 * x), preset=sunset(4240.0, 150, 8.0), bank=.05 - .04 * x, **B.props(), fill_light=np.full(m, .8))


def tube_plan():
    """A tank made of a shoe box; the small hand pushes the red car into the barrel."""
    f, ta, u, w = shot_frames("k_tube"); m = len(u); B = Kitbag(m); room(B, m); g = G_(m, -.05, .10, -np.pi / 2 + .35); B.O["paper_gun"] = g.put(); e = ease(u_of(w, .25, w[-1] - .15)); T = Frame(g.at(np.stack([0 * u, .74 - .40 * e, .225 + 0 * u], 1)), g.R @ rot(0 * u, 0 * u, 0 * u + np.pi * 0)); B.O["toy_h"] = T.put(scale=.78); F0 = Frame(G_(m, .66, .92).P, G_(m, 0, 0, np.pi - .15).R, KID_M); kid(B, w, GUN, .66, .92, np.pi - .15, right=hold(F0, T, (0, .10, .10)), look=(.1, -.30), gaze=(0, -.5), lid=.06, low=.5, lean=.45); F1 = Frame(G_(m, -.55, .80).P, G_(m, 0, 0, np.pi + .25).R, KID_H); kid(B, w, DRV, -.55, .80, np.pi + .25, look=(-.3, -.30), gaze=(.3, -.4), lid=.06, low=.55, lean=.40); return make("k_tube", f, ta, {}, kcam(m, (.50 - .10 * e, -1.75 + .12 * e, .95), (.10, .42, .40), 34.0 + 3 * e), preset=GSUN, **B.props(), fill_light=np.full(m, .6))


def in_gun(B, w, T, out=0.0, **kw):
    """The older one in the barrel, head and shoulders out. Returns the frame of his head."""
    m = len(w); y = 2.02 + np.broadcast_to(np.asarray(out, float), (m,)); C = T.at(np.stack([0 * w, y, .415 + 0 * w], 1)); O, S, H = pilot.flying(w, C, T.R @ rot(-np.pi / 2 + .06, 0, 0), DRV, reach=0.0, **kw); B.O.pop(f"head{DRV}", None); B.ride.pop(f"head{DRV}", None); B.O.update(O); B.S.update(S); return H


def tears_plan():
    """In the mouth of the gun: he looks back, he looks ahead, he cries."""
    f, ta, u, w, m, B, run, F, T, karts = scene("c_tears", 4285.0, .78, k=1.0, empty=True); duo(B, u, dict(gaze=(0, -.1), low=.6, lid=.14, scowl=-.2)); H = in_gun(B, w, T, .10, look=(.55 * (1 - ease(u_of(w, .45, .95))), 1.18 + .03 * np.sin(17 * w)), gaze=(-.4 * (1 - u_of(w, .5, .9)), .15), lid=np.maximum(.10, .9 * hump(u_of(w, .95, 1.25))), scowl=-.45, low=.45); tears(B, w, H, 0, 8, .85, .024, start=-1); x = w / w[-1]; c = T.at(np.stack([.42 - .14 * x, 4.35 - .25 * x, .62 + .02 * x], 1)); return make("c_tears", f, ta, karts, look(c, T.at((0, 2.75, .56)), 52.0 + 4 * x), preset=sunset(4240.0, 150, 8.0), bank=.02, **B.props(), fill_light=np.full(m, .95))


def go_plan():
    """The younger one, for the last time: go."""
    f, ta, u, w, m, B, run, F, T, karts = scene("m_go", 4294.0, .84, k=1.0, empty=True); in_gun(B, w, T, .10, look=(0, 1.1)); duo(B, u, dict(gaze=(0, -.05), lid=np.maximum(.14, pilot.blink(w, [.35])), low=.62, scowl=-.35, look=(0, .02 + .05 * hump(u_of(w, .1, .9))))); K = Frame(T.at((0, .25 - .342, .24 + .79)), F.R @ rot(.03 + 0 * u, 0 * u, 0 * u), 1.10); tears(B, w, K, 0, 6, .55, .020, start=-1); x = w / w[-1]; c = T.at(np.stack([.34 - .16 * x, 1.70 - .22 * x, 1.16 - .02 * x], 1)); return make("m_go", f, ta, karts, look(c, T.at((0, -.10, 1.04)), 54.0), preset=sunset(4240.0, 150, 8.0), bank=-.02, **B.props(), fill_light=np.full(m, .95))


def press_plan():
    """A red button, a glove; the line is just there."""
    f, ta, u, w, m, B, run, F, T, karts = scene("c_press", FIN - 70.0, .88, k=1.0, empty=True); in_gun(B, w, T, .10, look=(0, 1.1)); duo(B, u, dict(gaze=(-.5, -.6), low=.6, lid=.15, scowl=-.3, look=(-.35, -.15))); t = EV["press"] - SHOT["c_press"]["t0"]; q = ease(u_of(w, t - .22, t), "in"); D = np.array([.66, .62, .66]); B.O["button"] = T.put(D); B.O["button_top"] = T.put(np.stack([D[0] + 0 * w, D[1] + 0 * w, D[2] + .035 - .035 * q], 1)); hand = np.stack([D[0] + 0 * w, D[1] - .02 + 0 * w, D[2] + .34 - .165 * ease(u_of(w, 0, .5)) - .055 * q + .008 * np.sin(23 * w) * (w < t)], 1); body = Frame(T.at((.36, .10, -.15)), T.R); O, S, _ = pilot.stand(w, body, GUN, crouch=.0, lean=.0, right=(hand - [.36, .10, -.15]), left=(-.1, .3, .7)); B.O[f"body{GUN}"] = O[f"body{GUN}"]; B.S[f"body{GUN}"] = S[f"body{GUN}"]
    x = w / w[-1]; c = T.at(np.stack([1.02 - .06 * x, -.95 + .12 * x, 1.72 - .08 * x], 1)); return make("c_press", f, ta, karts, look(c, T.at((.50, 1.55, .80)), 30.0 + 3 * x), [(au("c_press", "press"), .02, .1)], preset=sunset(4240.0, 150, 8.0), bank=.04, **B.props(), fill_light=np.full(m, .85))


# ========================================================================================== the flight
S_GO = FIN - FLIGHT * (EV["cross"] - EV["launch"]) * CLOCK[-1][2] - 2.6                                     # where the tank is when it fires


def air(t):
    """Where he is t seconds (of the action) after the shot: along the road, height."""
    T_ = (EV["cross"] - EV["launch"]) * CLOCK[-1][2]; t = np.asarray(t, float); up = (.25 + .5 * FALL * T_ ** 2) / T_; return S_GO + 2.6 + FLIGHT * t, 2.05 + up * t - .5 * FALL * t ** 2, np.arctan2(up - FALL * t, 9.0)


def hero(B, w, t, turn=0.0, reach=1.0, roll=0.0, **kw):
    s, h, p = air(t); G0 = on_track(s, 0.0, h); m = len(w); R = G0.R @ rot(p, 0 * w, 0 * w) @ rot(-np.pi / 2 + 0 * w, 0 * w, 0 * w) @ rot(0 * w, 0 * w, np.broadcast_to(np.asarray(roll, float), (m,))); O, S, H = pilot.flying(w, G0.P, R, DRV, reach=reach, **kw); B.O.pop(f"head{DRV}", None); B.ride.pop(f"head{DRV}", None); B.O.update(O); B.S.update(S); return Frame(G0.P, R), H


def swarm(B, u, run, karts, k, boom=None):
    """Everybody climbs on the tank: k 0 at its back .. 1 on it. After `boom` they are thrown off it."""
    m = len(u); k = np.broadcast_to(np.asarray(k, float), (m,)); who = [q for q in REST] + [HORSE]
    for i, q in enumerate(who):
        a = 2 * np.pi * i * .382 + .5; r = (2.5, 1.7, 3.1)[i % 3]; h = (.55, 1.55, .15)[i % 3]; r0 = karts[q]; P = track_frame(run + r * np.sin(a) * 1.1 - .4, np.clip(r * np.cos(a), -4.6, 4.6))[0]; w = ease(np.clip(1.6 * k - .6 * (i % 5) / 5, 0, 1)); row = r0.copy(); row[:, :2] = r0[:, :2] * (1 - w)[:, None] + P[:, :2] * w[:, None]; yw = np.arctan2(np.cos(a), -np.sin(a)) * .0 + r0[:, 3] + 1.1 * np.cos(a) * w; row[:, 3] = yw; row[:, 4] = h * w + .9 * hump(w); row[:, 5] = .45 * w; row[:, 6] = .25 * np.sin(2.3 * i) * w
        if boom is not None:
            x = after(u, boom); d = np.array([np.cos(a), np.sin(a)]); H = heading_at(4270.0); r_ = np.array([H[1], -H[0]]); row[:, :2] += ((np.outer(d[0] * 7.0 * (1 - np.exp(-x / .5)), r_)) + np.outer(d[1] * 7.0 * (1 - np.exp(-x / .5)), H[:2])); row[:, 4] += np.maximum(5.0 * x - 4.9 * x ** 2, -row[:, 4]) * (x > 0); row[:, 5] += .8 * np.sin(1.9 * i) * np.minimum(2 * x, 1); row[:, 6] += 1.0 * np.cos(2.7 * i) * np.minimum(2 * x, 1)
        karts[q] = row


def shot_plan():
    """The gun fires a brother. He comes out of the smoke towards the line, over the camera."""
    f, ta, u, w = shot_frames("x_fire"); m = len(u); B = Kitbag(m); run = S_GO + 8.0 * u; F = on_track(run, 0.0, 0.0, pitch=.05 * kick(u, 0.02, .20)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), recoil=kick(u, .0, .12)); siege(B, u, run, karts, F, .9, 1.4); big_gun(B, u, 1.0 + .5 * kick(u, 0, .05)); no_driver(B); duo(B, u, dict(gaze=(0, .5), low=.65, lid=.10, scowl=-.3, look=(0, .15 * u_of(u, .05, .4)))); X, H = hero(B, w, u, reach=ease(u_of(w, .2, 1.2)), look=(0, 1.15), lid=np.maximum(.02, .95 * (1 - u_of(w, .25, .6))), scowl=-.4, low=.35); tears(B, w, H, 0, 6, 1.2, .024, wind=1.0, start=-1); B.lamp("glow2", T.at((0, 3.2, .5)), 5000.0 * kick(u, 0, .08)); e = ease(w / w[-1]); s, h, _ = air(u); c = tp_arr(S_GO + 11.5 + 5.0 * e, 3.3 - 1.2 * e, 1.25 + .2 * e); tgt = blend(T.at((0, 2.4, .4)), X.P, ease(u_of(w, .1, .9))); return make("x_fire", f, ta, karts, look(c, tgt, 27.0 + 3 * e), [(0.0, .10, .12)], preset=sunset(4240.0, 150, 8.0), bank=.08 - .12 * e, **B.props(), fill_light=np.full(m, .7))


def pov_plan():
    """His eyes: a hand that cannot reach, the tank under a heap of karts, smaller and smaller; then the flash."""
    f, ta, u, w = shot_frames("x_pov"); m = len(u); B = Kitbag(m); t0 = act(SHOT["x_pov"]["t0"]) - act(EV["launch"]); t = u + t0; run = S_GO + 8.0 * t0 + 6.0 * u; z = au("x_pov", "boom"); F = on_track(run, 0.0, 0.0); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); siege(B, u, run, karts, F, 1.0, 2.0); no_driver(B); big_gun(B, u, 1.0); duo(B, u, dict(gaze=(0, .4), low=.7, lid=.12, scowl=-.3, look=(0, .12))); swarm(B, u, run, karts, u_of(u, -.10, z - .04), z); gone = u >= z; x = after(u, z)
    for n in ("hull", "tread_l", "tread_r"):
        B.O[n][:, 7] = ~gone
    c0 = B.O["cannon"]; c0[:, 2] += (9.0 * x - 4.9 * x ** 2) * gone; c0[:, 3] += 5.0 * x; c0[:, 5] += 3.0 * x
    for q in (GUN, DRV):
        B.off(q, *R3.WHEELS, "body", "driver", "helmet")
        B.off(q, *R3.WHEELS, on=True); B.off(q, "body", "driver", "helmet", on=gone)
    B.off(DRV, "driver", "helmet"); B.off(GUN, "helmet"); B.O[f"head{GUN}"][:, 7] = ~gone; B.O.pop(f"head{DRV}", None); s, h, _ = air(t); eye = tp_arr(s - .1, .25, h + .35); P = F.P + [0, 0, 1.6]; d = P - eye; d = d / np.linalg.norm(d, axis=1, keepdims=True); rt = np.cross(d, [0, 0, 1.0]); rt /= np.linalg.norm(rt, axis=1, keepdims=True); upv = np.cross(rt, d); Rm = np.stack([rt, d, upv], 2); g = Frame(eye - np.einsum("mij,j->mi", Rm, np.array([.18, .10, 1.62])), Rm); O, S, _ = pilot.stand(w, g, DRV, right=np.stack([.30 + .02 * np.sin(5 * w), .74 - .05 * (x > 0), 1.49 + .03 * np.sin(4 * w)], 1)); B.O[f"body{DRV}"] = O[f"body{DRV}"]; B.S[f"body{DRV}"] = S[f"body{DRV}"]
    B.lamp("glow2", F.at((0, 0, 1.6)), 16000.0 * kick(u, z, .20) + 2500.0 * gone); e = ease(w / w[-1]); return make("x_pov", f, ta, karts, look(eye, P + [0, 0, .4], 30.0 + 9 * e), [(z, .09, .3)], preset=sunset(4240.0, 210, 8.0), bank=.05 * np.sin(1.4 * w), **B.props(), fill_light=np.full(m, .2))


def face_plan():
    """In the flames, the face of the younger one. His eyes smile, because he can see how it ends."""
    f, ta, u, w = shot_frames("x_face"); m = len(u); B = Kitbag(m); F = G_(m, 0, 0, np.pi); s = ease(u_of(w, .3, 1.2)); O, S, H = pilot.stand(w, F, GUN, look=(.05 * np.sin(w), .05 * s), gaze=(0, .25 * s), lid=np.maximum(.10 + .14 * s, pilot.blink(w, [.25])), scowl=-.30, low=.40 + .45 * s); B.O.update(O); B.S.update(S); tears(B, w, H, 0, 2, .35, .018, start=.2); rng = np.random.default_rng(3)
    for i in range(16):
        back = i < 9; x = (-1.0 + .25 * i) if back else (-.95, -.72, -.52, -.36, .36, .52, .78)[i - 9]; y = .75 + .3 * (i % 3) if back else -.42 - .06 * (i % 3); k = rng.uniform(.8, 1.25) * (.62 if back else .42); fl = 1 + .28 * np.sin(w * rng.uniform(8, 13) + 2 * i); B.O[f"pl{i}"] = G_(m, x + .04 * np.sin(5 * w + i), y, 0.0, .55 if back else 1.02 - .10 * (i % 2)).put((0, 0, 0), (-np.pi / 2, 0, 0), k); B.K[f"pl{i}"] = np.stack([1.1 + 0 * w, fl, 1.1 + 0 * w], 1)
    fl = 1 + .3 * np.sin(23 * w) * np.sin(9 * w); B.lamp("glow", H0 + [-.8, -.7, 1.0], 60.0 * fl); B.lamp("glow2", H0 + [.8, -.6, 1.1], 50.0 * fl); B.lamp("glow3", H0 + [0, .7, 2.2], 30.0); e = w / w[-1]; q = H.P.mean(0) - H0; return make("x_face", f, ta, {}, kcam(m, (0, q[1] - 1.55 + .22 * e, q[2] + .02), (0, q[1], q[2] + .02), 50.0), preset=(4.0, 180.0, .5, .10), **B.props(), fill_light=np.full(m, .35))


def cry_plan():
    """His face against the wind; the tears stay behind."""
    f, ta, u, w = shot_frames("x_cry"); m = len(u); B = Kitbag(m); t = u + act(SHOT["x_cry"]["t0"]) - act(EV["launch"]); X, H = hero(B, w, t, reach=.15, look=(.0, 1.22 + .02 * np.sin(19 * w)), lid=.95 * (1 - ease(u_of(w, .45, .85))) + .06, scowl=-.35 + .95 * ease(u_of(w, .75, 1.2)), low=.45); tears(B, w, H, 0, 8, 1.3, .026, wind=1.0, start=-1); sm = S_GO + 14.0; B.lamp("glow2", tp_arr(np.full(m, sm), 0, 2.0), 6000.0); d = np.einsum("mij,j->mi", H.R, np.array([.25, 1.0, .03])); d /= np.linalg.norm(d, axis=1, keepdims=True); c = H.P + d * (1.55 - .2 * (w / w[-1]))[:, None]; p = make("x_cry", f, ta, {}, look(c, H.P + [0, 0, .01], 48.0), preset=sunset(4240.0, 150, 8.0), bank=.10 * np.sin(1.1 * w + .3), **B.props(), fill_light=np.full(m, .95)); p.wreck = sm; return p


def win_plan():
    """Between two towers of blocks, the red car goes over the line, and the little one lifts his arms."""
    f, ta, u, w = shot_frames("k_win"); m = len(u); B = Kitbag(m); room(B, m, 1.15); B.O["toy_line"] = G_(m, .15, -.25, -np.pi / 2).put(); x = -.55 + 1.35 * ease(u_of(w, 0, w[-1] * 1.05)); toy_at(B, "toy_h", m, x, -.25, -np.pi / 2, .05 + .06 * hump(u_of(w, 0, w[-1])), .05, 1.1); B.O["paper_gun"] = G_(m, -1.15, -.25, -np.pi / 2).put(); kid(B, w, GUN, -.42, .95, np.pi - .35, right=(.30, .12, 1.40), left=(-.30, .12, 1.40), look=(.45, .0), hop=.07 * np.abs(np.sin(8 * w)), gaze=(0, 0), lid=.12, low=.75, lean=.1); kid(B, w, DRV, .55, .85, np.pi + .1, look=(-.1, -.12), lid=.08, low=.65, lean=.35, right=(.10, .30, .95), left=(-.10, .30, .95)); e = ease(w / w[-1]); return make("k_win", f, ta, {}, kcam(m, (.75 - .1 * e, -1.95, .80), (.06 + .1 * e, .40, .46), 33.0 + 2 * e), preset=GSUN, **B.props(), fill_light=np.full(m, .6))


def line_plan():
    """Under the squares, over the line, without a kart; behind him, everything burns."""
    f, ta, u, w = shot_frames("x_line"); m = len(u); B = Kitbag(m); t = u + act(SHOT["x_line"]["t0"]) - act(EV["launch"]); X, H = hero(B, w, t, reach=1.0, roll=.10 * np.sin(1.2 * w), look=(0, 1.15), lid=.06, scowl=.35, low=.40); tears(B, w, H, 0, 4, 1.2, .022, wind=1.0, start=-1); sm = S_GO + 14.0; B.lamp("glow2", tp_arr(np.full(m, sm), 0, 2.0), 9000.0); karts = {}
    for i, k in enumerate(REST[:9]):
        karts[k] = drive(u, k, FIN - 34.0 - 3.0 * i + 10.0 * u, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5])
    e = ease(w / w[-1]); c = tp_arr(np.minimum(air(t)[0] + 5.0 - .9 * e, FIN + 12.0), 1.7 - 1.0 * e, .95 + .35 * e); p = make("x_line", f, ta, karts, look(c, X.P, 29.0 + 3 * e), [(au("x_line", "cross"), .03, .2)], preset=sunset(4240.0, 150, 8.0), bank=-.09 + .12 * e, **B.props(), fill_light=np.full(m, .8)); p.wreck = sm; return p


def champ_plan():
    """On his feet behind the line. He holds up his brother's toy car."""
    f, ta, u, w = shot_frames("z_champ"); m = len(u); B = Kitbag(m); t = EV["champ"] - SHOT["z_champ"]["t0"]; j = ease(u_of(w, t - .25, t + .20)); F = on_track(np.full(m, FIN + 7.0), 0.0, .03, turn=np.pi * 0 + .0); F = Frame(F.P, F.R); hand = blend(np.tile([.20, .34, 1.12], (m, 1)), np.tile([.46, .10, 1.86], (m, 1)), j); O, S, H = pilot.stand(w, F, DRV, right=hand, left=blend(np.tile([-.16, .30, 1.08], (m, 1)), np.tile([-.34, .0, .90], (m, 1)), j), look=(-.10, -.30 * (1 - j) + .06 * j), gaze=(.1, -.4 * (1 - j) + .3 * j), lid=np.maximum(.16, .9 * hump(u_of(w, t - .9, t - .3))), scowl=-.40 + .3 * j, low=.40 + .35 * j, lean=.10 * (1 - j)); B.O.update(O); B.S.update(S); tears(B, w, H, 0, 6, .55, .022, start=-1); B.O["toy_m"] = F.put(hand + [0, .03, .06], (.20 * j, 0, 1.2 + .5 * np.sin(.9 * w)), .85); sm = S_GO + 14.0; B.lamp("glow2", tp_arr(np.full(m, sm), 0, 2.0), 9000.0); karts = {}
    for i, k in enumerate(REST[:12]):
        karts[k] = drive(u, k, FIN - 7.0 - 2.2 * i + 0 * u, (-3.4, 3.2, -2.0, 4.2, 2.1)[i % 5])
    stare_all(B, u, karts, 0, 0); e = ease(w / w[-1]); c = F.at(np.stack([.55 - .75 * e, 2.45 + .05 * e, 1.22 - .10 * e], 1)); p = make("z_champ", f, ta, karts, look(c, blend(F.at((0, 0, 1.36)), F.at((.10, 0, 1.58)), ease(u_of(w, t - .4, t + .3))), 36.0 - 5 * e), preset=sunset(4240.0, 150, 8.0), bank=.03 - .05 * e, **B.props(), fill_light=np.full(m, .9)); p.wreck = sm; return p


def standing():
    """The 18 by points, then the seven, the last one out first."""
    return [(p, POINTS[p]) for p in LEFT] + [(p, None) for p in sorted(OUT_AT, key=lambda p: -OUT_AT[p])]


# ======================================================================================== particles
CONF = dict(size=(.05, .09, .05, .09), life=(1.2, 3.0), drag=1.6, grav=1.6, alpha=1.0)


def burning(p, rng, s, k=1.0):
    """What is left of the tank: a fire, a column of smoke."""
    out = []
    for t in np.arange(p.t[0] - 2.2, p.t[-1], 1 / 40):
        q = tp_arr(s, rng.uniform(-1.6, 1.6), .5)[0]; out.append(fx.spawn(rng, int(3 * k), q, [0, 0, 3.0], t, (.3, .8), (.5, .9, .15, .3), "flame", drag=1.0, grav=-3.0, alpha=1.0, spread=.9, vspread=(.8, .8, 1.5)))
        if rng.uniform() < .6 * k:
            out.append(fx.spawn(rng, 1, q + [0, 0, 1.4], [-.6, .4, 3.4], t, (1.6, 2.6), (.8, 1.2, 2.2, 3.4), "smoke", drag=.5, grav=-.8, alpha=.9, spread=.7, vspread=(.5, .5, .8)))
    return out


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); at = lambda t: int(np.argmin(np.abs(p.t - t))); fwd = heading_at(4270.0); side = np.array([fwd[1], -fwd[0], 0]); O = p.props["objects"]       # noqa: E731
    down = lambda P: P * [1, 1, 0] + [0, 0, track_frame(4270.0)[0][0, 2] + .1]                                # noqa: E731
    if n[0] == "k" or n == "x_face":
        if n == "x_face":
            for t in np.arange(t0 - .3, end, 1 / 90):
                out.append(fx.spawn(rng, 2, H0 + [rng.uniform(-.8, .8), rng.uniform(-.6, .5), 1.0], [0, 0, 1.6], t, (.25, .5), (.012, .022, .006, .01), "ember" if "ember" in fx.ramps() else "gold", drag=.5, grav=-1.5, alpha=1.0, spread=.2, vspread=(.5, .3, .6)))
        return fx.Particles.concat(out) if out else None
    slow = n[0] in "mcx"
    if n not in ("z_champ", "x_cry", "x_line"):
        for k in [q for q in p.karts if q not in (GUN, DRV, FLY)][:14]:
            out += _smoke(p, k, rng, t0, end, 8)
    if "horse_r" in O:
        for c in "rl":
            r = O[f"horse_{c}"]; v = np.gradient(r[:, :3], p.t, axis=0) if len(p.t) > 2 else np.zeros((len(p.t), 3))
            for i in np.flatnonzero(r[:, 7] > .5):
                lam = 1.6 * (.45 if slow else 1); out.append(fx.spawn(rng, rng.poisson(lam), r[i, :3] + [0, 0, 1.45], v[i] * .75 + [0, 0, 1.2], p.t[i], (.15, .40), (.10, .20, .03, .06), "flame", drag=1.0, grav=-3.0, alpha=1.0, spread=.35, vspread=(.6, .6, .8))); out.append(fx.spawn(rng, rng.poisson(lam), r[i, :3] + [0, 0, .15], v[i] * .35 + [0, 0, .8], p.t[i], (.20, .55), (.10, .20, .03, .06), "flame", drag=1.5, grav=-2.0, alpha=1.0, spread=.45, vspread=(.8, .8, .8)))
    if "saw_r" in O and SAW in p.karts and "hull" in O and n != "j_out":                       # teeth in armour: sparks from both sides
        F = frame_of(p.karts[SAW]); bite = A("bite") if n == "s_in" else -1e9
        for c, sg in (("r", 1), ("l", -1)):
            q = F.at(O[f"saw_{c}"][:, :3] + [0, -.2, 0])
            for i in np.flatnonzero((O[f"saw_{c}"][:, 7] > .5) & (p.t > bite) & (O["hull"][:, 7] > .5)):
                v = fx.kart_velocity(p.karts[SAW], i) if len(p.t) > 2 else 0 * fwd; out.append(fx.spawn(rng, rng.poisson(3.0 if slow else 7.0), q[i], v * .7 - fwd * 5 + side * sg * 3.5 + [0, 0, 2.6], p.t[i], (.15, .5), (.01,) * 4, "spark", drag=.9, grav=9.0, alpha=1.0, spread=.16, vspread=(2.4, 2.4, 2.2)))
                if rng.uniform() < .25:
                    out.append(fx.spawn(rng, 1, q[i], v * .8 - fwd * 3 + side * sg * 2 + [0, 0, 3.0], p.t[i], (.3, .7), (.03, .05, .02, .03), "gold", drag=.6, grav=9.0, alpha=1.0, spread=.1, vspread=(2, 2, 2)))
    if n == "j_out":
        t = A("land")
        for i, k in enumerate(q for q in p.karts if q not in (GUN, DRV, FLY)):
            tt = t + .05 * (i % 6); q, v = _at(p, k, tt, (0, 0, 0)); out += [_burst(rng, down(q), v * .4, tt, 16, "dust", (2, 6), **PUFF), _burst(rng, q, v * .7, tt, 16, "spark", (3, 9), **SPARK)]
        q, v = _at(p, DRV, t0 + .1, (0, -2.0, 0)); out += [_burst(rng, down(q), v * .3, t0 + .05 * i, 20, "smoke", (2, 6), (.3, .5, .9, 1.6), (.5, 1.1), drag=2.0, grav=-.5, alpha=.8) for i in range(6)]
    elif n in ("s_up", "s_cut"):
        F = frame_of(p.karts[SAW]); begin = A("plant") if n == "s_up" else t0
        for c in "rl":
            q = F.at(O[f"saw_{c}"][:, :3])
            for i in np.flatnonzero(p.t > begin - .02):
                v = fx.kart_velocity(p.karts[SAW], i); g = down(q[i]); out.append(fx.spawn(rng, 7, g, v * .55 - fwd * 4 + [0, 0, 3.0], p.t[i], (.15, .5), (.01,) * 4, "spark", drag=.8, grav=9.8, alpha=1.0, spread=.12, vspread=(1.5, 2.0, 2.0))); out.append(fx.spawn(rng, rng.poisson(.8), g, v * .4 + [0, 0, 1.5], p.t[i], (.3, .7), (.05, .09, .03, .05), "gravel", drag=.6, grav=9.8, alpha=1.0, spread=.12, vspread=(1.5, 1.5, 1.5)))
        if n == "s_up":
            q, v = _at(p, SAW, begin, (0, 0, 0)); out += [_burst(rng, down(q), v * .6, begin, 60, "gravel", (3, 9), **ROCK), _burst(rng, down(q), v * .6, begin, 40, "dust", (3, 8), **PUFF)]
        else:
            for i, k in enumerate(CUT):
                t = A("slice", i); q, v = _at(p, k, t); out += [_burst(rng, q, v * .8, t, 200, "spark", (4, 15), **SPARK), _burst(rng, q, v * .7, t, 50, "gold", (3, 10), **CHIP), _burst(rng, q, v * .6, t, 24, "smoke", (1, 4), (.2, .4, .7, 1.3), (.5, 1.1), drag=2.0, grav=-.5, alpha=.8)] + explosion(rng, q, v * .6, t, .5)
    elif n in ("g_fire", "g_hit"):
        F = frame_of(p.karts[FLY]); mouth = F.at((0, 2.0, .80)); tg = tp_arr(p.run + p.lead, p.aim, .25); vel = np.gradient(mouth, p.t, axis=0)
        for i in np.flatnonzero(p.fire):
            d = tg[i] - mouth[i] + rng.normal(0, .35, 3) * [1, 1, .1]; L = np.linalg.norm(d); d = d / L; out.append(fx.spawn(rng, 2, mouth[i] + d * rng.uniform(0, 2), vel[i] + d * 70.0, p.t[i], (L / 70.0,) * 2, (.05, .07, .05, .07), "gold", drag=.001, grav=0, alpha=1.0, spread=.02)); out.append(fx.spawn(rng, 1, F.at((.3, .6, .8))[i], vel[i] + F.R[i, :, 0] * 3 + [0, 0, 2.0], p.t[i], (.5, .9), (.035, .045, .03, .04), "gold", drag=.3, grav=9.8, alpha=1.0, vspread=(.5, .5, .5)))
            if i % 2 == 0:
                out += [_burst(rng, tg[i], vel[i] * .2, p.t[i] + L / 70.0, 6, "spark", (2, 8), **SPARK), _burst(rng, tg[i], [0, 0, 1.0], p.t[i] + L / 70.0, 3, "dust", (1, 3), (.12, .2, .5, .9), (.3, .7), drag=2.0, alpha=.8)]
        if n == "g_hit":
            for i, k in enumerate(G["minigun"]):
                t = A("strafe", i); q, v = _at(p, k, t); out += explosion(rng, q, v * .5, t, 1.6) + [_trail(p, k, (0, 0, .2), rng, 120, "smoke", t, end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    elif n == "h_ram":
        for i in range(3):
            t = A("rams", i); q, v = _at(p, HORSE, t, (.7, .2, .4)); out += [_burst(rng, q, v * .8, t, 130 + 40 * i, "spark", (4, 13), **SPARK), _burst(rng, q, v * .7, t, 34, "gold", (3, 9), **CHIP), _burst(rng, q, v * .7, t, 30, "flame", (2, 6), (.15, .30, .04, .08), (.2, .5), drag=2.0, grav=-2.0, alpha=1.0)]
    elif n == "w_watch":
        for k in REST[::2]:
            out += _nitro(p, k, rng, t0, end, .45)
    elif n == "s_in":
        t = A("bite"); q, v = _at(p, DRV, t, (0, -1.2, .8)); out += [_burst(rng, q + side * s * 1.4, v, t, 160, "spark", (4, 14), **SPARK) for s in (-1, 1)] + [_burst(rng, q + side * s * 1.4, v * .8, t, 34, "gold", (3, 9), **CHIP) for s in (-1, 1)]
    elif n == "x_fire":
        q = tp_arr(S_GO + 2.7, 0, 2.0)[0]; out += [_burst(rng, q, fwd * 10, t0, 90, "flame", (1, 7), (.30, .60, .08, .2), (.10, .35), drag=3.0, grav=0, alpha=1.0), _burst(rng, q, fwd * 7, t0, 60, "smoke", (1, 6), (.3, .6, 1.0, 1.9), (.4, 1.1), drag=2.2, grav=-.4, alpha=.85), _burst(rng, q, fwd * 16, t0, 160, "spark", (3, 12), **SPARK)]
        i = np.arange(len(p.t)); s, h, _ = air(p.t - act(EV["launch"])); out += [fx.spawn(rng, 3, tp_arr(s[j] - 1.0, 0, h[j])[0], fwd * 12, p.t[j], (.2, .5), (.08, .16, .3, .5), "smoke", drag=1.5, grav=-.2, alpha=.7, spread=.12, vspread=(.6, .6, .6)) for j in i[::2]]
    elif n == "x_pov":
        z = A("boom"); q, _ = _at(p, DRV, z, (0, -.6, .8)); v = fwd * 3; out += explosion(rng, q, v, z, 5.0) + explosion(rng, q + [0, 0, 1.2], v + [0, 0, 5.0], z + .03, 4.0) + [_burst(rng, q, v, z, 200, "flame", (4, 15), (.5, 1.1, .15, .3), (.4, 1.1), drag=2.0, grav=-3.0, alpha=1.0), _burst(rng, q, v, z, 80, "gravel", (5, 16), **ROCK), _burst(rng, q, v, z, 90, "gold", (5, 16), **CHIP)]
        for t in np.arange(z, end, 1 / 160):
            out.append(fx.spawn(rng, 3, q + fwd * 3 * (t - z), [0, 0, 5.0], t, (.3, .7), (.5, 1.0, .15, .3), "flame", drag=1.0, grav=-4.0, alpha=1.0, spread=1.2, vspread=(1.5, 1.5, 2.0)))
    if n in ("x_line", "z_champ", "x_cry"):
        out += burning(p, rng, p.wreck, 1.0)
    if n in ("x_line", "z_champ"):
        t = A("cross") if n == "x_line" else t0 - .6
        for k in ("gold", "milk", "spark"):
            for s in (-1, 1):
                q = tp_arr(FIN + .2, s * 4.8, 3.6)[0]; out += [fx.spawn(rng, 16, q, fwd * 5 - side * s * 4 + [0, 0, 4.0], t + dt, (1.4, 3.2), (.035, .06, .035, .06), "gold" if k == "spark" else k, drag=1.6, grav=1.8, alpha=1.0, spread=.4, vspread=(2.5, 2.5, 2.0)) for dt in np.arange(0, 1.2 if n == "x_line" else 2.6, .06)]
    return fx.Particles.concat(out) if out else None


PLANS = {"j_out": out_plan, "s_up": up_plan, "s_cut": cut_plan, "g_fire": fire_plan, "g_hit": hit_plan, "h_side": side_plan, "h_look": look_plan, "h_ram": ram_plan, "w_watch": watch_plan, "s_in": in_plan, "s_deep": deep_plan, "m_real": real_plan, "m_no": no_plan, "m_dream": dream_plan, "k_play": play_plan, "k_both": both_plan, "c_climb": climb_plan, "k_tube": tube_plan, "c_tears": tears_plan, "m_go": go_plan, "c_press": press_plan, "x_fire": shot_plan, "x_pov": pov_plan, "x_face": face_plan, "x_cry": cry_plan, "k_win": win_plan, "x_line": line_plan, "z_champ": champ_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
