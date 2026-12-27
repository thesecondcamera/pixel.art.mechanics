"""Plans of the reel "Race 4, part 1" (config/race4_part1.yaml): everybody plots against two brothers. A garage; three drivers
with a friend's boost and what it does to eleven others; the tank; a road that climbs above the clouds and melts; five who ram
the tank one after the other; everybody behind it.

Clock and helpers as in race3_robot; bodies and eyes in pkc_anim.pilot. Times of the config are resolved by `when`: they follow
the voice, whose pieces are measured here. Everything that is on a kart (saws, jets, open helmets) rides on its chassis.
"""
from __future__ import annotations
import json
import os
import re

import numpy as np
import soundfile as sf

from pkc_anim import fx, pilot
from pkc_anim import race3_robot as R
from pkc_anim.formation import _at, _burst, _trail, drive, everywhere, heading_at, hump, obj, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion, splice, tumbling
from pkc_anim.race1_part2 import _yaml, path, smooth
from pkc_anim.race2_part1 import Frame, euler, on_track, rot
from pkc_anim.race3_part1 import after, kick, laps, points, sunset, tp_arr
from pkc_anim.race3_robot import CHIP, PUFF, ROCK, chain, look, pack
from pkc_anim.robot import bone
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, track_frame
from pkc_anim.story import u_of
from pkc_look import garage

N = 46


# ------------------------------------------------------------------------------------------- config
def timeline(cfg):
    """Start and end of every line: each begins `gap` s after the one before; and a function from a time of the take to the reel."""
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"]); end, T = 0.0, {}
    for ln in cfg["voice"]["lines"]:
        ln["path"] = os.path.join(d, ln["id"] + "_x.wav"); dur = sf.info(ln["path"]).duration - .08 if os.path.exists(ln["path"]) else len(ln["text"]) / 15.0; ln["t"] = round(end + ln["gap"], 4); end = ln["t1"] = ln["t"] + dur; T[ln["id"]] = ln

    def inside(ln, x):
        """Second x of the take, after cuts and tempo."""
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
        q = re.fullmatch(r"(\w+?)(?:@([\d.]+)|(\$))?([+-][\d.]+)?", x); ln = T[q[1]]; return round((inside(ln, float(q[2])) if q[2] else ln["t1"] if q[3] else ln["t"]) + float(q[4] or 0), 4)
    for ln in cfg["voice"]["lines"]:
        ln["pops"] = [inside(ln, p) for p in ln.get("pops", ())]
    return when


def load_cfg():
    cfg = _yaml("config/race4_part1.yaml", {}); gp = os.path.join(ROOT, cfg["grid"]); G = cfg["groups"]; when = timeline(cfg)
    if os.path.exists(gp):
        cfg["drivers"] = garage.use(cfg["grid"])
        with open(gp) as f:
            cfg["since"] = {d["kart"]: d.get("since") or "" for d in json.load(f)["drivers"]}
        with open(os.path.join(ROOT, cfg["times"])) as f:
            times = json.load(f)["times"]
    else:                                                 # a fresh clone, tests: example names, plain karts, made-up laps
        cols = ("red", "blue", "yellow", "green", "orange", "purple", "cyan", "pink"); out = {k for g in G.values() for k in g}; cfg["drivers"] = garage.use({"drivers": [dict(kart=i, name=f"example-{i}", color=cols[i % 8]) for i in range(1, N + 1)]}); times = [dict(name=f"example-{k}", ms=80000 + k) for k in range(1, N + 1) if k not in out]; cfg["since"] = {k: f"{k:03d}" for k in cfg["drivers"]}
    cfg["friends"] = _yaml(cfg["boosts"], {k: ["friend"] for k in cfg["powers"].values()}); cfg["points"] = points(cfg["drivers"], times, cfg["friends"]); cfg["laps"] = laps(cfg["drivers"], times); nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, N + 1)}; names["nbrothers"] = nick.get("brothers", "two")
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
    for k in ("events", "slow", "open"):
        cfg[k] = {a: when(b) for a, b in cfg[k].items()} if isinstance(cfg[k], dict) else [when(q) for q in cfg[k]]
    cfg["music"]["clips"] = [when(q) for q in cfg["music"]["clips"]]; cfg["duration"] = round(cfg["events"]["end"], 2); S = cfg["shots"]; t0 = [when(s["t0"]) for s in S] + [cfg["duration"]]
    for i, s in enumerate(S):
        s["t0"], s["t1"] = t0[i], t0[i + 1]
    for h in cfg["heroes"]:
        h["t0"], h["t1"] = when(h["t0"]), when(h["t1"])
    ev, out = cfg["events"], {}
    for g, e in (("saws", ev["slice"]), ("horses", ev["trample"]), ("minigun", ev["strafe"]), ("clouds", ev["fall"]), ("tank", [ev["crush"], ev["bat"], ev["slam"], ev["slam"] + .12, ev["boom"]])):
        out |= dict(zip(G[g], e))
    cfg["out_at"] = out; cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}; return cfg


CFG = load_cfg()
EV, OUT_AT, DRIVERS, POINTS, G, SINCE = CFG["events"], CFG["out_at"], CFG["drivers"], CFG["points"], CFG["groups"], CFG["since"]
GUN, DRV, SAW, HORSE, FLY, LAST = CFG["gunner"], CFG["driver"], *(CFG["powers"][k] for k in ("saws", "horses", "minigun")), CFG["last_in"]
R.GUN, R.DRV = GUN, DRV                                                                                       # the tank of race3_robot, with these two
LEFT = sorted((k for k in DRIVERS if k not in OUT_AT), key=lambda k: (-POINTS[k], SINCE[k]))                 # the classification: points, then who has raced longer
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = []
CLOCK = [tuple(x) for x in CFG["slow"]]
LOOK = {k: garage.ENTRIES[c].get("look") or {} for k, (_, c) in DRIVERS.items()}
HEADS = [k for k in DRIVERS if (k in LEFT or k in G["tank"]) and k not in CFG["untagged"]]
SP, SQ = CFG["plotters"]
H0 = np.array([*track_frame(4270.0)[0][0, :2], 320.0])                                                       # where the garage is: nobody else goes there
UP = 74.0                                                # how far above the track the road of clouds runs
SEG, NSEG = 6.0, 40
hexes = lambda k: (LOOK[k].get("base", "#8888AA"), LOOK[k].get("lineColor", "#F4F4F0") if LOOK[k].get("line", "none") != "none" else LOOK[k].get("helmetColor", "#F4F4F0"))           # noqa: E731
PROPS = {**{f"body{k}": ("pilot", *hexes(k)) for k in HEADS}, **{f"head{k}": ("head", LOOK[k].get("helmet", "#F4F4F0"), LOOK[k].get("helmetColor", "#1A1A22")) for k in HEADS}, "garage": ("garage",), **{f"trestle{i}": ("trestle",) for i in range(3)}, "cloth": ("cloth",),
         "saw_base": ("saw_base",), **{f"saw_{a}{c}": ("saw_arm", a == "f") for a in "uf" for c in "rl"}, "saw_r": ("saw_blade",), "saw_l": ("saw_blade",), "horse_r": ("fire_horse",), "horse_l": ("fire_horse",), **{f"rein{c}": ("cord", 12, .035, False, "#FF8A1F") for c in "rl"}, "hover": ("hover",), "mg_body": ("minigun", "body"), "mg_drum": ("minigun", "drum"), **{f"jet{i}": ("plume", .95, .17) for i in range(4)}, "flash": ("plume", 1.0, .24),
         "hull": ("tank_hull",), "tread_l": ("tread", -1), "tread_r": ("tread", 1), "cannon": ("cannon",), "shell": ("shell",), "gantry": ("gantry",), "dress0": ("dress", LAP - 130.0, LAP + 110.0), "dress": ("dress", 4060.0, 4480.0),
         **{f"dk{i}": ("deck",) for i in range(26)}, **{f"cr{i}": ("cloud_road", SEG, i) for i in range(NSEG)}, "sea": ("cloud_sea", 4060.0, 4480.0, UP), **{f"cl{i}": ("cloud", 4.0 + (i % 3), i) for i in range(8)}, "glow": ("glow_lamp", "#FF7A2A"), "glow2": ("glow_lamp", "#FFD070"), "glow3": ("glow_lamp", "#8FB4FF")}


def act(t):
    """Output time -> action time."""
    t = np.asarray(t, float); out = t.copy()
    for a, b, v in CLOCK:
        out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
    return out


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"])
    if name == "g_leap":
        k = t < EV["standing"] + .10; f, t = f[k], t[k]                                    # the classification covers the rest
    ta = act(t); return f, ta, ta - act(SHOT[name]["t0"])


def at_(name, t):
    return float(act(t) - act(SHOT[name]["t0"]))


def au(name, ev, k=None):
    return at_(name, EV[ev] if k is None else EV[ev][k])


# the sky: gold at the start, rose above the clouds, embers for the duels
ROSE = {"stops": [[-5, "#F2B8A8"], [0, "#FFD9B0"], [3, "#FFC09A"], [8, "#F59AA0"], [16, "#C482B4"], [30, "#7E70C8"], [55, "#4450A8"], [90, "#262E78"]], "stops_away": [[-5, "#C4A8C8"], [0, "#EBBCC8"], [3, "#DCA6C4"], [8, "#B892CC"], [16, "#8E84CC"], [30, "#6474C4"], [55, "#4452A6"], [90, "#262E78"]]}
MOOD = {"r": .15, "c": .10, "f": .75, "g": .95}


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, bank=None, objects=None, **props):
    r = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name))); m = len(f); w = MOOD.get(name[0], 0.0)
    if bank is not None:
        r[:, 2] += bank
    O = {} if name[0] == "p" else {("dress0" if name in ("r_go",) else "dress"): obj(m, np.zeros((m, 3)))}; O.update(objects or {})
    if name in ("d_cloud", "e_melt", "e_fall", "e_wheel"):
        O.pop("dress"); O["sea"] = obj(m, np.zeros((m, 3))); sky = ROSE
    else:
        sky = {k: [[e, R._mix(a, b, w)] for (e, a), (_, b) in zip(R.GOLDEN[k], R.EMBER[k])] for k in R.GOLDEN}
    if name[0] == "p":                                                     # on foot: the name goes over the helmet
        props["points"] = {f"kart:{n[4:]}": r_[:, :3] + [0, 0, .42] for n, r_ in O.items() if n.startswith("head")}
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, r, preset=preset, props=dict(objects=O, **props), look_overrides={"sky": sky})


# --------------------------------------------------------------------------------- karts and what they wear
def put_kart(u, pid, F, dist=0.0, steer=0.0, ground=None):
    """Rows of a kart that stands on the frame F, however it leans."""
    m = len(u); r = np.zeros((m, 10)); a, b, c = euler(F.R); g = F.P[:, 2] if ground is None else ground; r[:, :2] = F.P[:, :2]; r[:, 2] = g; r[:, 3] = c; r[:, 4] = F.P[:, 2] - g; r[:, 5], r[:, 6] = a, b; r[:, 7] = dist; r[:, 8] = steer; return r


def frame_of(r):
    """The frame of the chassis of a kart from its rows (level ground)."""
    return Frame(np.column_stack([r[:, :2], r[:, 2] + r[:, 4]]), rot(r[:, 5], r[:, 6], r[:, 3]))


def here(m):
    return Frame(np.zeros((m, 3)), np.broadcast_to(np.eye(3), (m, 3, 3)).copy())


class Kitbag:
    """Collects what a plan adds: objects, shapes, scales, lights, riders, hidden parts."""

    def __init__(self, m):
        self.m, self.O, self.S, self.K, self.L, self.ride, self.hide, self.yaw = m, {}, {}, {}, {}, {}, {}, {}

    def wear(self, pid, names, O):
        self.O.update(O); self.ride.update({n: pid for n in names})

    def off(self, pid, *parts, on=True):
        for p in parts:
            self.hide.setdefault(pid, {})[p] = np.broadcast_to(on, (self.m,))

    def eyes(self, pid, gaze=(0.0, 0.0), lid=.15, scowl=0.0, look=(0.0, 0.0), low=0.0, roll=0.0, nod=0.0):
        """An open helmet on the driver of a kart; look: (yaw + left, pitch + up)."""
        m = self.m; F = here(m); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); H = Frame(F.at(np.stack([full(roll) * .22, -.342 + 0 * full(0), .79 - .5 * full(nod)], 1)), rot(full(look[1]), full(roll), full(look[0])), 1.10); n = f"head{pid}"; self.wear(pid, [n], {n: H.put()}); self.S[n] = pilot.face(m, gaze, lid, scowl, low); self.off(pid, "helmet")      # noqa: E731

    def lamp(self, n, P, e):
        self.O[n] = obj(self.m, np.broadcast_to(P, (self.m, 3))); self.L[n] = np.broadcast_to(np.asarray(e, float), (self.m,)).copy()

    def props(self, **more):
        d = dict(objects=self.O, shape=self.S, object_scale=self.K, lights=self.L, ride=self.ride, hide_parts=self.hide, helmet_yaw=self.yaw)
        for k, v in more.items():
            d[k] = {**d[k], **v} if isinstance(d.get(k), dict) else v
        return d


ARM = 1.25


def saws(B, u, k=1.0, right=None, left=None, spin=30.0):
    """Two arms behind the driver of SAW, each with a circular saw. right, left: where the axles are, in the frame of the kart; k 0..1 unfolds them."""
    m = len(u); F = here(m); k = np.broadcast_to(np.asarray(k, float), (m,)); on = k > .02
    B.wear(SAW, ["saw_base"], {"saw_base": F.put(vis=on)}); B.K["saw_base"] = np.stack([np.maximum(k, .05)] * 3, 1)
    for c, sg, tgt in (("r", 1, right), ("l", -1, left)):
        a = np.broadcast_to([sg * .62, -.62, .78], (m, 3)).astype(float); w = np.broadcast_to(np.asarray([sg * 1.75, .9, 1.25] if tgt is None else tgt, float), (m, 3)); fold = np.array([sg * .75, -.95, 1.15]); w = fold + (w - fold) * ease(u_of(k, .35, 1))[:, None]; el, w = pilot._joint(a, w, np.broadcast_to([sg * .35, -.6, 1.0], (m, 3)), ARM, ARM); fr = np.broadcast_to([0, .3, 1.0], (m, 3))
        g = np.clip(k * 1.6, .05, 1); B.wear(SAW, [f"saw_u{c}", f"saw_f{c}", f"saw_{c}"], {f"saw_u{c}": obj(m, a, euler(bone(a, el, fr)), g, on), f"saw_f{c}": obj(m, el, euler(bone(el, w, fr)), g, on), f"saw_{c}": obj(m, w + [sg * .16, 0, 0], (spin * u, 0 * u, 0 * u), g, k > .30)})


def horses(B, u, F, run, k=1.0, gap=2.6, speed=1.0, wide=.62):
    """Two burning horses in front of HORSE; F: the frame of the kart (level); run: metres done; k: 0 still under the road .. 1 out."""
    m = len(u); k = np.broadcast_to(np.asarray(k, float), (m,)); out = []
    for c, sg in (("r", 1), ("l", -1)):
        ph = run / 7.2 * speed + (.0 if sg > 0 else .42); hop = .12 * np.sin(2 * np.pi * ph); q = np.stack([sg * wide + 0 * u, gap + 0 * u, hop - 2.2 * (1 - k)], 1); T = Frame(F.at(q), F.R @ rot(.9 * hump(k) + .22 * np.sin(2 * np.pi * ph), 0 * u, 0 * u)); B.O[f"horse_{c}"] = T.put(vis=k > .02); B.S[f"horse_{c}"] = np.stack([ph, u], 1)
        a, b = F.at((sg * .30, .85, .35)), T.at((-sg * .16, .15, 1.15)); B.O[f"rein{c}"] = obj(m, np.zeros((m, 3)), vis=k > .6); B.S[f"rein{c}"] = chain(a, b, 12, .08 + .03 * np.sin(9 * u)); out.append(T)
    return out


def jets(B, u, k=1.0, gun=1.0, spin=0.0, fire=None):
    """FLY without wheels: four jets, and the rotary gun over the nose. k, gun: 0..1 how much of each is out."""
    m = len(u); F = here(m); k, gun = (np.broadcast_to(np.asarray(a, float), (m,)) for a in (k, gun)); on = k > .02; B.wear(FLY, ["hover"], {"hover": F.put(vis=on)}); B.K["hover"] = np.stack([np.maximum(k, .05)] * 3, 1); B.off(FLY, *R.WHEELS, on=on)
    for i, (x, y) in enumerate(((.72, .52), (-.72, .52), (.72, -.52), (-.72, -.52))):
        B.wear(FLY, [f"jet{i}"], {f"jet{i}": F.put((x, y, .06), (np.pi / 2, 0, 0), vis=k > .5)}); z = np.clip(k * 1.4 - .4, .05, 1) * (1 + .18 * np.sin(41 * u + 2 * i)); B.K[f"jet{i}"] = np.stack([np.full(m, 1.0), z, np.full(m, 1.0)], 1)
    at = np.stack([0 * u + .0, .34 + .30 * ease(gun), .30 + .62 * ease(gun)], 1); g = np.maximum(ease(gun), .05) * 1.15; tilt = (-.10 + 0 * u, 0 * u, 0 * u); B.wear(FLY, ["mg_body", "mg_drum"], {"mg_body": F.put(at, tilt, g, gun > .05), "mg_drum": F.put(at, (-.10 + 0 * u, np.broadcast_to(spin, (m,)), 0 * u), g, gun > .05)})
    if fire is not None:
        B.wear(FLY, ["flash"], {"flash": F.put(at + [0, 1.35, -.13], (0 * u, 9 * u, 0 * u + np.pi), vis=fire)}); B.K["flash"] = np.stack([1 + .4 * np.sin(90 * u), .7 + .5 * np.abs(np.sin(70 * u)), 1 + .4 * np.sin(90 * u)], 1)


def tank_on(B, u, F, turret=0.0, recoil=0.0, dist=0.0, ground=None, k=1.0, treads=0.0, drop=0.0, lift=0.0):
    """The brothers' tank on any frame: it may tilt. Returns the karts and the frame of the turret."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy(); tw, rc, d, k, tr = map(full, (turret, recoil, dist, k, treads)); on = k > .02                         # noqa: E731
    B.O["hull"] = F.put(vis=on); B.K["hull"] = np.stack([np.ones(m), np.ones(m), np.maximum(k, .02)], 1); B.S["tread_l"] = B.S["tread_r"] = d[:, None]
    for sg, n in ((-1, "tread_l"), (1, "tread_r")):
        B.O[n] = F.put(np.stack([sg * tr, 0 * u, 0 * u], 1), vis=on)
    T = Frame(F.at((0, -.95, 1.58)), F.R @ rot(.08 * rc, 0 * u, tw)); B.O["cannon"] = T.put(np.stack([0 * u, -.42 * rc, full(drop)], 1), vis=on); B.off(GUN, *R.WHEELS, on=on); B.off(DRV, *R.WHEELS, on=on)
    return {DRV: put_kart(u, DRV, Frame(F.at(np.stack([0 * u, .45 + 0 * u, .33 * k], 1)), F.R), d, ground=ground), GUN: put_kart(u, GUN, Frame(T.at(np.stack([0 * u, .25 - .30 * rc, .24 + full(lift)], 1)), T.R), d, ground=ground)}, T


def tilt(s, lat, roll=0.0, pivot=0.0, turn=0.0, up=0.0, pitch=0.0):
    """A frame on the track that turns round its long side, `pivot` m to the right (+) of its middle. roll + = right side down."""
    F = on_track(s, lat, up, 0.0, 0.0, turn); m = len(F.P); R_ = F.R @ rot(np.broadcast_to(np.asarray(pitch, float), (m,)), np.broadcast_to(np.asarray(roll, float), (m,)), np.zeros(m)); p = np.zeros((m, 3)); p[:, 0] = pivot; P = F.at(p) - np.einsum("mij,mj->mi", R_, p); return Frame(P, R_)


def ground(s, m):
    return np.broadcast_to(track_frame(s)[0][:, 2], (m,)).copy()


def flip(u, pid, road, t, vel, spin, rest=np.pi):
    """`road` until t, then through the air. vel: along the race, to the right, up."""
    n = int(np.argmin(np.abs(u - t))); H = heading_at(4270.0); r_ = np.array([H[1], -H[0], 0.0]); return splice(road, tumbling(u, pid, after(u, t), road[n, :3], road[n, 3], H * vel[0] + r_ * vel[1] + [0, 0, vel[2]], spin, road[n, 2], rest), u > t)


def alive(name, but=()):
    t = SHOT[name]["t0"]; return [k for k in LEFT + sorted(OUT_AT, key=lambda k: -OUT_AT[k]) if OUT_AT.get(k, 1e9) > t and k not in but]


def field(u, run, who, first=9.0, step=2.0, v=.22):
    return pack(u, run, [(k, first + step * i, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5]) for i, k in enumerate(who)], v, .6)


# =========================================================================================== the garage
def G_(m, x, y, yaw=0.0, z=0.0):
    """A place in the garage; yaw 0 looks at the back wall (+Y)."""
    P = np.stack([np.broadcast_to(np.asarray(a, float), (m,)) for a in (x, y, z)], 1) + H0; return Frame(P, rot(np.zeros(m), np.zeros(m), np.broadcast_to(np.asarray(yaw, float), (m,))))


RING = [SP, SQ, 11, 27, 14, 18, 37, 16, FLY, SAW, HORSE]                                                    # who has its head in the middle
REST = [35, 25, 2, 7, 9, 5, 3, 1, 22, 15, 6, 13, 12, 10, 39, 8]


def ring_place(i):
    a = np.pi / 2 + 2 * np.pi * i / len(RING) + .28; r = 1.02 if i % 2 == 0 else 1.32; return r * np.cos(a), r * np.sin(a) * .92 + .2, a


def crew(B, u, listen=1.0, talk=None, turn=None, who=None):
    """Everybody in the garage, bent towards the middle."""
    m = len(u); heads = {}
    for i, k in enumerate(RING):
        if who and k not in who:
            continue
        x, y, a = ring_place(i); yaw = a + np.pi / 2; sway = .05 * np.sin(1.3 * u + i); t = talk == k; O, S, H = pilot.stand(u, G_(m, x, y, yaw), k, gaze=(.35 * np.sin(.9 * u + 2.1 * i), -.1), lid=np.maximum(.16 + .04 * (i % 3), pilot.blink(u, [.6 + .37 * (i % 5), 2.3 + .2 * (i % 4)])), scowl=.55 + .1 * (i % 4), lean=.34 * listen + .04 * t, look=(sway, -.02 + (.05 * np.abs(np.sin(9 * u)) if t else 0)), side=.05 * np.sin(1.1 * u + i), crouch=.06 * (i % 3), right=np.stack([.17 + 0 * u, .42 + .05 * np.sin(6 * u) * t, 1.22 + .10 * np.sin(7 * u) * t], 1) if t or i % 3 == 0 else None); B.O.update(O); B.S.update(S); heads[k] = H
    for i, k in enumerate(REST):
        if who and k not in who:
            continue
        a = np.pi / 2 + 2 * np.pi * (i + .5) / len(REST); x, y = 2.35 * np.cos(a) * (1.18 + .1 * (i % 2)), 2.0 * np.sin(a) + .5; O, S, H = pilot.stand(u, G_(m, x, y, a + np.pi / 2), k, gaze=(.3 * np.sin(u + i), 0), lid=np.maximum(.15, pilot.blink(u, [.4 + .31 * (i % 6)])), scowl=.3 + .1 * (i % 5), lean=.16, look=(.12 * np.sin(1.1 * u + i), 0), side=.06 * np.sin(u + i)); B.O.update(O); B.S.update(S); heads[k] = H
    return heads


def room(B, u, warm=1.0):
    """The set: three karts under repair, lamps."""
    m = len(u); B.O["garage"] = G_(m, 0, 0).put(); karts = {}
    for i, (k, x, y, yaw) in enumerate(((11, 3.9, 2.4, 1.1), (23, -3.6, 2.7, -.8), (4, 4.6, -1.2, 2.3))):
        F = G_(m, x, y, yaw); B.O[f"trestle{i}"] = F.put(); karts[k] = put_kart(u, k, Frame(F.at((0, 0, .60)), F.R), ground=np.full(m, H0[2])); B.off(k, "driver", "helmet")
    fl = 1 - .25 * (np.sin(31 * u) > .97); B.lamp("glow2", H0 + [0, .3, 3.5], 330.0 * warm * fl); B.lamp("glow", H0 + [-6.4, -.6, 2.2], 420.0); B.lamp("glow3", H0 + [4.6, 1.0, 3.3], 190.0); return karts


GSUN = (9.0, 180.0, 1.2, .34)                                                                               # a dark room, a low sun


def gcam(m, c, t, lens):
    full = lambda p: np.stack([np.broadcast_to(np.asarray(a, float), (m,)) for a in p], 1) + H0; return look(full(c), full(t), lens)                        # noqa: E731


def eyes_plan():
    """First his eyes, as wide as the picture; then the face, then the others round it."""
    f, ta, u = shot_frames("p_eyes"); m = len(u); B = Kitbag(m); karts = room(B, u); H = crew(B, u, talk=SP)[SP]; shift = .8 * np.sin(1.7 * u); B.S[f"head{SP}"] = pilot.face(m, (np.where(u < 1.2, shift, 0), 0), np.maximum(.10, pilot.blink(u, [.45])), .95)
    q = ease(u_of(u, .95, u[-1] - .35)); far = gcam(m, (.15, -2.35, 2.75), (-.25, .9, 1.45), 30); c, tgt = blend(H.at(np.tile([.10, 1.05, .02], (m, 1))), far[:, :3], q), blend(H.at(np.tile([0, 0, .01], (m, 1))), far[:, 3:6], q); c[:, 2] += .55 * hump(q)
    return make("p_eyes", f, ta, karts, look(c, tgt, 74.0 - 42.0 * q), preset=GSUN, bank=.05 * np.sin(.9 * u), **B.props(), fill_light=np.full(m, .55))


def ring_plan():
    """Round the heads, from above; it stops on the second speaker."""
    f, ta, u = shot_frames("p_ring"); m = len(u); B = Kitbag(m); karts = room(B, u); H = crew(B, u, talk=SQ)[SQ]; e = ease(u / u[-1]); a = -2.2 + 1.35 * e; Rr = 2.6 - .75 * e; g0 = gcam(m, (Rr * np.cos(a), .2 + Rr * np.sin(a), 2.75 - .25 * e), (-.2, .4, 1.25), 24.0); return make("p_ring", f, ta, karts, look(g0[:, :3], blend(g0[:, 3:6], H.P + [0, 0, -.05], ease(u_of(u, .5, 1.8))), 24.0 + 14 * e), preset=GSUN, bank=.10 - .16 * e, **B.props(), fill_light=np.full(m, .6))


def plan_plan():
    """Low, between two backs, to the one who has the plan."""
    f, ta, u = shot_frames("p_plan"); m = len(u); B = Kitbag(m); karts = room(B, u); H = crew(B, u, talk=SP)[SP]; e = ease(u / u[-1]); c = H.at(np.stack([.38 - .30 * e, 1.28 - .22 * e, .06 - .04 * e], 1)); return make("p_plan", f, ta, karts, look(c, H.at((0, 0, -.06)), 40.0 + 8 * e), preset=GSUN, bank=-.05 + .08 * e, **B.props(), fill_light=np.full(m, .6))


# what everybody suddenly has to do: (x, y, yaw, what)
BUSY = {SP: (1.0, .9, np.pi, "whistle"), SQ: (-1.0, .75, np.pi - .4, "arms"), 11: (3.0, 1.9, -1.9 + np.pi / 2 - .3, "polish"), 27: (2.2, 1.0, 2.6, "ceiling"), 14: (-2.2, 1.5, .5, "polish"), 18: (.1, 1.9, .1, "wall"), 37: (-.3, .7, np.pi + .3, "nails"), 16: (3.6, .4, 2.0, "whistle"), FLY: (-2.0, .55, np.pi + .5, "ceiling"), SAW: (1.9, 2.4, .2, "wall"), HORSE: (-3.0, .9, np.pi - .2, "arms"),
        35: (4.6, 1.2, 1.7, "arms"), 25: (.6, 2.9, 0.0, "wall"), 2: (-.8, 2.9, .1, "wall"), 7: (-1.8, 2.9, -.1, "wall"), 9: (5.4, 2.0, 2.4, "nails"), 5: (5.8, .9, 2.0, "ceiling"), 3: (-4.4, 1.5, np.pi, "nails"), 1: (-4.9, 2.4, np.pi - .6, "whistle"), 22: (3.0, 3.0, 0.0, "wall"), 15: (2.9, -.1, 2.4, "nails"), 6: (-3.6, .3, np.pi + .6, "whistle"), 13: (1.2, 3.1, 0, "wall"), 12: (-5.4, 1.1, np.pi, "arms"), 10: (5.0, -.2, 2.0, "whistle"), 39: (-2.7, 3.0, 0, "wall"), 8: (.4, .1, np.pi + .2, "arms")}


def busy(B, u, start, stare=0.0):
    """Everybody pretends from `start` on; stare 0..1: the heads follow the brothers out (towards +x)."""
    m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)); heads = {}; st = full(stare)                                   # noqa: E731
    order = RING + REST
    for i, k in enumerate(order):
        x1, y1, yaw1, what = BUSY[k]
        if i < len(RING):
            x0, y0, a = ring_place(i)
        else:
            a = np.pi / 2 + 2 * np.pi * (i - len(RING) + .5) / len(REST); x0, y0 = 2.35 * np.cos(a) * (1.18 + .1 * ((i - len(RING)) % 2)), 2.0 * np.sin(a) + .5
        w = ease(u_of(u, start + .02 * (i % 7), start + .62 + .02 * (i % 7))); d = np.hypot(x1 - x0, y1 - y0); yaw0 = a + np.pi / 2; dy = (yaw1 - yaw0 + np.pi) % (2 * np.pi) - np.pi; F = G_(m, x0 + (x1 - x0) * w, y0 + (y1 - y0) * w, yaw0 + dy * w); moving = (w > .02) & (w < .98)
        lk, gz, ha, hl, lean, scowl, lid = (.25 * np.sin(1.2 * u + i), 0 * u), (.4 * np.sin(1.1 * u + i), 0), None, None, 0 * u, .1, .12
        if what == "whistle":
            lk, gz = (.30 * np.sin(1.4 * u + i), .38 + .04 * np.sin(5 * u)), (.6 * np.sin(.9 * u + i), .8); ha, hl = (.13, -.13, .92), (-.13, -.13, .92)
        elif what == "ceiling":
            lk, gz = (.2 * np.sin(u + i), .50), (.3, .9)
        elif what == "arms":
            ha, hl = (-.10, .24, 1.17), (.10, .26, 1.13); gz = (.75 * np.sign(np.sin(1.7 * u + i)), .2)
        elif what == "polish":
            lean = .50; ha = np.stack([.18 + .14 * np.sin(13 * u), .62 + .05 * np.cos(13 * u), .98 + 0 * u], 1); lk = (0, -.10)
        elif what == "nails":
            ha = (.10, .34, 1.22); lk, gz = (0, -.32), (.1, -.6)
        elif what == "wall":
            ha = np.stack([.22 + 0 * u, .52 + 0 * u, 1.35 + .10 * np.sin(4 * u + i)], 1); lk = (.2 * np.sin(1.6 * u + i), .15)
        if np.max(st) > 0:                                                               # the head and the eyes go after the two
            yy = yaw1; tg = np.arctan2(-(9.0 - x1), -2.4 - y1); q = (tg - yy + np.pi) % (2 * np.pi) - np.pi; q = np.clip(q, -1.25, 1.25); s_ = ease(np.clip(st * 1.5 - .5 * ((i * 7) % 10) / 10, 0, 1)); lk = (lk[0] * (1 - s_) + q * s_, lk[1] * (1 - s_) - .04 * s_); gz = (gz[0] * (1 - s_) - .5 * np.sign(q) * s_, np.asarray(gz[1]) * (1 - s_)); scowl = .1 + .9 * s_; lid = .12 + .14 * s_
        O, S, H = pilot.stand(u, F, k, gaze=gz, lid=np.maximum(lid, pilot.blink(u, [.3 + .23 * (i % 9), 2.0 + .3 * (i % 5)])), scowl=scowl, look=lk, lean=lean, right=ha, left=hl, walk=np.where(moving, w * d / .8, 0), stride=.30); B.O.update(O); B.S.update(S); heads[k] = H
        if k == 11:
            B.O["cloth"] = F.put(np.stack([.18 + .14 * np.sin(13 * u), .70 + 0 * u, .95 + 0 * u], 1), vis=w > .9)
    return heads


def brothers(B, u, x, y=-2.35, talk_m=None, talk_h=None):
    """The two walk to the right, side by side; the younger one looks round."""
    m = len(u); ph = x / 1.44; yaw = -np.pi / 2; M, Hh = np.zeros(m) if talk_m is None else talk_m, np.zeros(m) if talk_h is None else talk_h; O, S, Hm = pilot.stand(u, G_(m, x + .10, y - .42, yaw), GUN, walk=ph, look=(.75 * M + .15 * np.sin(1.2 * u), .02 + .03 * np.abs(np.sin(10 * u)) * M), gaze=(-.5 * M, 0), lid=pilot.blink(u, [.8, 2.9]) * .9 + .02); B.O.update(O); B.S.update(S)
    O, S, H = pilot.stand(u, G_(m, x - .05, y + .42, yaw), DRV, walk=ph + .5, look=(-.55 * Hh, .03 * np.abs(np.sin(9 * u)) * Hh), gaze=(.4 * Hh, 0), lid=pilot.blink(u, [1.7]) * .85 + .15, left=None); B.O.update(O); B.S.update(S); return Hm, H


def shh_plan():
    """One looks at the door. In half a second everybody has something to do."""
    f, ta, u = shot_frames("p_shh"); m = len(u); B = Kitbag(m); karts = room(B, u); ts = at_("p_shh", EV_LINE("a4", .62)); busy(B, u, ts); e = ease(u_of(u, 0, ts + .5)); brothers(B, u, -8.8 + 1.40 * after(u, ts + .1)); c = (-.6 + .9 * e, -4.6 - .5 * e, 1.75 + .15 * e); return make("p_shh", f, ta, karts, gcam(m, c, (-.3 * e, .8, 1.15), 27.0 - 3 * e), [(ts, .010, .12)], preset=GSUN, **B.props(), fill_light=np.full(m, .75))


def walk_plan():
    """They go past; behind them somebody whistles, somebody studies the ceiling, somebody polishes the same spot."""
    f, ta, u = shot_frames("p_walk"); m = len(u); B = Kitbag(m); karts = room(B, u); busy(B, u, -2.0); x = -4.4 + 1.40 * u; a, b, c_ = (at_("p_walk", EV_LINE(*q)) for q in (("a5", 0), ("a6", 0), ("a6", 9))); Hm, Hh = brothers(B, u, x, talk_m=ease(u_of(u, a - .35, a)) * (1 - ease(u_of(u, b, b + .4))), talk_h=ease(u_of(u, b - .1, b + .2)) * (1 - ease(u_of(u, c_ - .9, c_ - .4)))); e = ease(u_of(u, 0, 1.3)); cx = x + 2.55 - .5 * e; return make("p_walk", f, ta, karts, gcam(m, (cx + .15, -4.45 - .25 * e, 1.62), (x + .02 + .12 * e, -1.9, 1.33), 27.0 + 2 * e), preset=GSUN, bank=.02 * np.sin(2 * u), **B.props(), fill_light=np.full(m, .9))


def stare_plan():
    """Heads turn, one after the other, and it is not funny any more: on the one who gave the order."""
    f, ta, u = shot_frames("p_stare"); m = len(u); B = Kitbag(m); karts = room(B, u, .75); H = busy(B, u, -2.0, stare=u_of(u, 0, .75))[SP]; ts = at_("p_stare", EV_LINE("a7", 0)); w = ease(u_of(u, ts - .35, ts + .35)); wide_c, wide_t = gcam(m, (3.7, -2.6, 1.75), (-.6, 1.2, 1.35), 24)[:, :3], gcam(m, (3.7, -2.6, 1.75), (-.6, 1.2, 1.35), 24)[:, 3:6]; q = H.P[-1]; d = wide_c[0] - q; d = d / np.linalg.norm(d); near = q + d * (1.45 - .25 * u_of(u, ts, u[-1]))[:, None] + [0, 0, .02]; c = blend(wide_c, near, w); tgt = blend(wide_t, H.P + [0, 0, -.02], w); return make("p_stare", f, ta, karts, look(c, tgt, 24.0 + 30.0 * w), preset=GSUN, bank=.05 * w, **B.props(), fill_light=np.full(m, .6))


def EV_LINE(i, x=0.0):
    """Second x after the start of line i as it is heard, not beyond its end."""
    ln = next(q for q in CFG["voice"]["lines"] if q["id"] == i); return min(ln["t"] + x, ln["t1"])


# ============================================================================================ the start
GRID = [k for k in LEFT + sorted(OUT_AT, key=lambda k: -OUT_AT[k])]; GRID = [DRV, GUN] + [k for k in GRID if k not in (DRV, GUN)]


def slot(i):
    r, c = divmod(i, 4); return LAP - 12.0 - 4.4 * r - 1.1 * c, (-4.6, -1.55, 1.55, 4.6)[c]


def go_plan():
    """All of them come at the camera and round it on both sides."""
    f, ta, u = shot_frames("r_go"); m = len(u); d0 = SHOT["r_go"]["t0"] - EV["go"]; karts = {}; B = Kitbag(m)
    for i, k in enumerate(GRID):
        s, lat = slot(i); t = np.clip(u + d0, 0, None); a = 20.0 - .05 * i + (k % 5) * .4; karts[k] = drive(u, k, s + .5 * a * t ** 2 * (t < 1.1) + (t >= 1.1) * (.5 * a * 1.21 + a * 1.1 * (t - 1.1)), lat * (1 - .12 * ease(u_of(u, .1, 1.4))) + .8 * np.sign(lat) * hump(u_of(u, .3, 2.6)) + weave(u, k, .14, 1.1), pitch=.06 * np.exp(-t / .4) * (t > 0))
    B.O["gantry"] = on_track(np.full(m, LAP + 7.0), 0.0, 0.0).put(); x = u / u[-1]; c = tp_arr(LAP - 6.0 + 9.5 * u, .1, 1.15 + 3.0 * ease(u_of(x, .4, 1))); tgt = tp_arr(LAP - 22.0 + 11.0 * u, 0.0, .55); return make("r_go", f, ta, karts, look(c, tgt, 23.0), [(k * .12, .010, .07) for k in range(20)], preset=sunset(LAP - 40.0, 150, 13.0), bank=.10 * np.sin(2.6 * u), **B.props())


def side_plan():
    """From the kerb: the brothers first, then a wall of colours."""
    f, ta, u = shot_frames("r_side"); s0, v = 4150.0, 25.0; sc = s0 + 17.0; run = s0 + v * u; karts = {DRV: drive(u, DRV, run, .6 + .2 * np.sin(3 * u)), GUN: drive(u, GUN, run - 3.2, -.5 + .2 * np.sin(3 * u + 1))}; karts.update(field(u, run, [k for k in GRID if k not in (DRV, GUN, *CFG['untagged'])] + list(CFG['untagged']), 8.0, .95)); rel = run - 6.0 - sc; c = tp_arr(sc + 3.0 * u, 4.6 - .3 * u, .55 + .75 * u); tgt = tp_arr(sc + 3.0 * u + np.clip(rel - 6.0, -26, -5.0), .4, .7); return make("r_side", f, ta, karts, look(c, tgt, 25.0), [(k * .1, .010, .07) for k in range(18)], preset=sunset(s0, 200, 13.0), bank=-.14 + .16 * u_of(u, 0, 1.5))


# =========================================================================================== the powers
def saw_plan():
    """The camera goes round 19 while two arms come out behind it; then two saws scream."""
    f, ta, u = shot_frames("r_saw"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 18.0; run = s0 + v * u; ta_, ts = au("r_saw", "arms"), au("r_saw", "spin"); lat = .10 * np.sin(1.8 * u); karts = {SAW: drive(u, SAW, run, lat), **field(u, run, alive("r_saw", (SAW, GUN, DRV))[:14], 7.0, 2.1)}; k = path(u, [ta_, ta_ + .30, ta_ + .75, ta_ + 1.05], [0, .30, 1.1, 1.0]) * (u > ta_)
    wv = lambda sg: np.stack([sg * (1.35 + .18 * np.sin(5 * u + sg)), 1.05 + .30 * np.sin(4 * u + 1.7 * sg), 1.35 + .28 * np.sin(6 * u + sg)], 1); sp = np.cumsum(np.gradient(u) * (4 + 34 * ease(u_of(u, ta_ + .8, ts + .2)))); saws(B, u, k, wv(1), wv(-1), 0.0)                  # noqa: E731
    for c in "rl":
        B.O[f"saw_{c}"][:, 3] = sp
    B.eyes(SAW, gaze=(.4 * np.sin(2 * u), .1), lid=.10 + .2 * u_of(u, ts, ts + .2), scowl=.9 * ease(u_of(u, ta_, ts)), look=(.35 * np.sin(1.4 * u), .02)); e = ease(u / u[-1]); a = .95 - 1.20 * e; Rr = 5.0 + 2.0 * ease(u_of(u, ta_ - .3, ta_ + .6)) - .4 * e; c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .75 + .55 * np.sin(np.pi * e) + .3 * e); return make("r_saw", f, ta, karts, look(c, tp_arr(run + .1, 0.0, .95), 26.0), [(ta_, .02, .1), (ta_ + .75, .03, .14)] + [(ts + .1 * k_, .006, .06) for k_ in range(14)], preset=sunset(s0, 150, 13.0), bank=.12 * np.cos(2 * e), **B.props(), fill_light=np.full(m, .6))


def cut_plan():
    """It goes through four of them like a mower: right, left, right, left."""
    f, ta, u = shot_frames("r_cut"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 19.0; run = s0 + v * u; T = [au("r_cut", "slice", i) for i in range(4)]; side = (1, -1, 1, -1); lat = path(u, [0, *T, u[-1] + .1], [0, -.9, .9, -.8, .8, 0]); base = drive(u, SAW, run, lat, roll=.05 * np.sin(3 * u)); karts = {SAW: base}
    h = {1: np.tile([1.55, 1.2, 1.7], (m, 1)), -1: np.tile([-1.55, 1.2, 1.7], (m, 1))}
    for i, (t, sg, k) in enumerate(zip(T, side, G["saws"])):
        gap = 1.9 + 7.0 * np.clip(t - u, 0, None); road = drive(u, k, run + gap, lat[int(np.argmin(np.abs(u - t)))] + sg * 1.45 + weave(u, k, .10, 1.2) * np.clip(t - u, 0, 1)); karts[k] = flip(u, k, road, t, (14.0 + 2 * i, sg * 5.5, 7.5 + .6 * i), (5.0, sg * (12.0 + i), sg * 3.0)); w = ease(u_of(u, t - .32, t + .03), "in") * (1 - ease(u_of(u, t + .12, t + .45))); h[sg] = blend(h[sg], np.tile([sg * 1.35, 2.05, .52], (m, 1)), w)
    saws(B, u, 1.0, h[1], h[-1], 38.0); B.eyes(SAW, gaze=(.7 * np.sign(np.interp(u, T, side)), 0), lid=.2, scowl=1.0, look=(-.30 * np.interp(u, T, side), 0)); karts.update(field(u, run, alive("r_cut", (SAW, GUN, DRV, *G["saws"]))[:16], 8.0, 1.9)); x = u / u[-1]; c = tp_arr(run - 5.6 + 1.0 * np.sin(np.pi * x), 1.9 * np.sin(1.5 * u + .4), 2.35 - .5 * np.sin(np.pi * x)); B.lamp("glow2", tp_arr(run + 2.0, lat, .8), 900.0 * sum(kick(u, t, .12) for t in T)); return make("r_cut", f, ta, karts, look(c, tp_arr(run + 4.2, .55 * lat, .85), 23.0), [(t, .045, .18) for t in T], preset=sunset(s0, 25, 13.0), bank=.10 * np.sin(1.5 * u), **B.props())


def fire_plan():
    """The road in front of 21 catches fire, and two horses climb out of it at a gallop."""
    f, ta, u = shot_frames("r_fire"); m = len(u); B = Kitbag(m); s0, v = 4120.0, 18.0; run = s0 + v * u; t = au("r_fire", "ignite"); F = on_track(run, .0, 0.0); karts = {HORSE: drive(u, HORSE, run, 0.0, pitch=.10 * hump(u_of(u, t, t + .5))), **field(u, run, alive("r_fire", (HORSE, GUN, DRV))[:14], 7.0, 2.1)}; k = ease(u_of(u, t - .05, t + .55), "out"); horses(B, u, F, run, k); B.eyes(HORSE, gaze=(0, .2), lid=.02, scowl=.8 * ease(u_of(u, t + .3, t + .8)), look=(.3 * np.sin(1.5 * u) * (u < t), .05)); e = ease(u_of(u, t - .5, u[-1])); c = tp_arr(run + 5.4 + 2.4 * e, 2.9 - 1.1 * e, .55 + .25 * e); B.lamp("glow", tp_arr(run + 3.0, 0.0, .9), 160.0 * u_of(u, t - .6, t) + 700.0 * kick(u, t, .30)); return make("r_fire", f, ta, karts, look(c, tp_arr(run + 1.2 + .8 * e, .0, .85 + .25 * e), 25.0), [(t, .05, .25)] + [(t + .3 + .2 * i, .010, .07) for i in range(8)], preset=sunset(s0, 150, 13.0), bank=-.10 + .12 * e, **B.props(), fill_light=np.full(m, .5))


def run_plan():
    """Hooves over four karts, seen from the ground in front of them."""
    f, ta, u = shot_frames("r_run"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 21.0; run = s0 + v * u; T = [au("r_run", "trample", i) for i in range(4)]; L = (.75, -.75, .8, -.6); lat = .25 * np.sin(1.6 * u); F = on_track(run, lat, 0.0); karts = {HORSE: drive(u, HORSE, run, lat)}; horses(B, u, F, run)
    for i, (t, k, l_) in enumerate(zip(T, G["horses"], L)):
        road = drive(u, k, run + 4.2 + 6.5 * np.clip(t - u, 0, None), l_ + weave(u, k, .15, 1.1) * np.clip(t - u, 0, 1)); karts[k] = flip(u, k, road, t, (11.0, 7.0 * np.sign(l_), 8.2), (6.0, np.sign(l_) * 12.0, 3.0))
    karts.update(field(u, run, alive("r_run", (HORSE, GUN, DRV, *G["horses"]))[:16], 6.0, 1.8)); B.eyes(HORSE, lid=.12, scowl=1.0, look=(.2 * np.sin(2 * u), 0)); x = u / u[-1]; c = tp_arr(run + 9.6 - 1.4 * x, 3.0 * np.cos(1.35 * u), .55 + 1.3 * ease(x)); B.lamp("glow", tp_arr(run + 3.0, 0.0, 1.0), 180.0 + 50 * np.sin(17 * u)); return make("r_run", f, ta, karts, look(c, tp_arr(run + 2.4, 0.0, .95), 27.0), [(t, .045, .18) for t in T] + [(.17 * i, .008, .06) for i in range(20)], preset=sunset(s0, 150, 13.0), bank=.10 * np.sin(1.7 * u), **B.props())


def lift_plan():
    """The wheels of 42 fold away, four jets light, it leaves the ground; from under its seat, a rotary gun."""
    f, ta, u = shot_frames("r_lift"); m = len(u); B = Kitbag(m); s0, v = 4120.0, 18.0; run = s0 + v * u; t, tg = au("r_lift", "lift"), au("r_lift", "gun_out"); h = 1.55 * ease(u_of(u, t, t + 1.1)) + .06 * np.sin(4 * u) * u_of(u, t + 1, t + 1.3); karts = {FLY: drive(u, FLY, run, .0, air=h, pitch=.16 * hump(u_of(u, t, t + 1.0)), roll=.06 * np.sin(2.4 * u) * u_of(u, t, t + .6)), **field(u, run, alive("r_lift", (FLY, GUN, DRV))[:16], 6.0, 1.9)}
    jets(B, u, path(u, [t - .35, t, t + .1], [0, 1.12, 1.0]) * (u > t - .35), path(u, [tg - .05, tg + .30, tg + .42], [0, 1.1, 1.0]) * (u > tg - .05), np.cumsum(np.gradient(u) * 40 * u_of(u, tg + .3, tg + 1.0))); B.eyes(FLY, gaze=(0, -.5 * u_of(u, t, t + .4)), lid=.02, scowl=.8 * ease(u_of(u, tg, tg + .4)), look=(.25 * np.sin(1.6 * u), 0)); e = ease(u_of(u, t - .4, u[-1])); a = .75 - 1.05 * e; Rr = 4.5 - .3 * e; c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .42 + .35 * e + .30 * h); B.lamp("glow2", tp_arr(run, 0.0, .3 + .5 * h), 450.0 * u_of(u, t - .1, t + .1)); return make("r_lift", f, ta, karts, look(c, tp_arr(run + .1, 0.0, .60 + .80 * h), 25.0), [(t, .035, .22), (tg + .2, .02, .1)], preset=sunset(s0, 150, 13.0), bank=.10 - .14 * e, **B.props(), fill_light=np.full(m, .6))


def gun_plan():
    """From behind and above it: a line of bullets walks up the road, three times."""
    f, ta, u = shot_frames("r_gun"); m = len(u); B = Kitbag(m); s0, v = 4140.0, 20.0; run = s0 + v * u; T = [au("r_gun", "strafe", i) for i in range(3)]; tgl = (1.9, -1.7, .7); D = (11.0, 12.5, 14.0); aim_ = path(u, [0, T[0] - .1, T[0] + .15, T[1] - .1, T[1] + .15, T[2] - .1, u[-1] + .1], [.9 * tgl[0], tgl[0], tgl[0], tgl[1], tgl[1], tgl[2], tgl[2]]); lat = .5 * aim_ + .2 * np.sin(2 * u); h = 3.3 + .15 * np.sin(3 * u); karts = {FLY: drive(u, FLY, run, lat, air=h, pitch=-.20, roll=-.22 * np.gradient(smooth(lat, .1), u) / 4)}
    fire = (np.sin(2 * np.pi * 15 * u) > -.2) & (u > T[0] - .45) & (u < T[2] + .25); jets(B, u, 1.0, 1.0, 45.0 * u, fire); boom = []
    for i, (t, k) in enumerate(zip(T, G["minigun"])):
        road = drive(u, k, run + D[i] + 1.2 * (t - u), tgl[i] + weave(u, k, .35, 1.3) * np.clip(2 * (t - u), 0, 1)); karts[k] = flip(u, k, road, t, (13.0, 4.0 * np.sign(tgl[i]), 8.8), (5.0, 11.0 * np.sign(tgl[i]), 3.0)); boom.append(road[int(np.argmin(np.abs(u - t))), :3])
    karts.update(pack(u, run, [(k, -20.0 - 2.4 * i, (2.4, -2.2, 0.2, 3.0, -3.1)[i % 5]) for i, k in enumerate(alive("r_gun", (FLY, GUN, DRV, *G["minigun"]))[:12])])); B.off(FLY); e = ease(u / u[-1]); c = tp_arr(run - 4.6 + .7 * e, lat * .6 + 1.7 - 2.7 * e, h + 1.75 - .2 * e); B.lamp("glow2", tp_arr(run + 1.8, lat, h + .8), 260.0 * fire); B.lamp("glow", np.array(boom)[np.clip(np.searchsorted(T, u - .5), 0, 2)] + [0, 0, 1.0], 2500.0 * sum(kick(u, t, .16) for t in T)); p = make("r_gun", f, ta, karts, look(c, tp_arr(run + 9.0, .5 * aim_, .9), 25.0), [(t, .045, .18) for t in T] + [(x, .008, .05) for x in np.arange(T[0] - .45, T[2] + .25, .07)], preset=sunset(s0, 25, 13.0), bank=.08 * np.sin(2.5 * u), **B.props()); p.fire, p.aim, p.boom, p.run = fire, aim_, boom, run; return p


def tank_plan():
    """The armour under them, the tracks from both sides, the gun from above; everybody else drops back."""
    f, ta, u = shot_frames("r_tank"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 14.0; run = s0 + v * u; A = [au("r_tank", "clack", i) for i in range(3)]; pop = lambda t, d=.22: np.clip(1 + 1.9 * (np.clip((u - t + d) / d, 0, 1) - 1) ** 3 + .9 * (np.clip((u - t + d) / d, 0, 1) - 1) ** 2, 0, None) * (u > t - d); k = pop(A[0]); j = ease(u_of(u, A[0] - .7, A[2])); up = 2.4 * hump(j) * (j < 1); w = ease(u_of(u, A[0] - .8, A[0] - .15))         # noqa: E731
    F = on_track(run, 0.0, 0.0); g = F.P[:, 2]; karts, T = tank_on(B, u, F, dist=run, ground=g, k=k, treads=3.4 * (1 - ease(u_of(u, A[1] - .24, A[1]), "in")), drop=3.6 * (1 - ease(u_of(u, A[2] - .30, A[2]), "in")), turret=0.0)
    for n in ("tread_l", "tread_r"):
        B.O[n][:, 7] = u > A[1] - .26
    B.O["cannon"][:, 7] = u > A[2] - .32; a0, b0 = drive(u, GUN, run - .6 + .6 * np.sin(1.4 * u), -1.0 + .1 * np.sin(3 * u)), drive(u, DRV, run + .6 - .5 * np.sin(1.4 * u), 1.0 + .1 * np.sin(3 * u + 1))
    for pid, q in ((GUN, a0), (DRV, b0)):
        x = karts[pid]; x[:, :2] = q[:, :2] * (1 - w)[:, None] + x[:, :2] * w[:, None]; x[:, 4] = q[:, 4] * (1 - w) + x[:, 4] * w + (up if pid == GUN else 0)
    B.eyes(GUN, gaze=(.7 * (1 - w), 0), lid=pilot.blink(u, [.7]), scowl=.25 * w, look=(-.9 * hump(u_of(u, .15, 1.4)), 0)); B.eyes(DRV, gaze=(-.7 * (1 - w), 0), lid=.12, scowl=.3 * w, look=(.9 * hump(u_of(u, .15, 1.4)), 0))
    karts.update(field(u, run, alive("r_tank", (GUN, DRV))[:18], 8.0, 1.7)); e = ease(u / u[-1]); a = .75 - 1.45 * e; Rr = 5.0 + 1.3 * e; c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .75 + .5 * np.sin(np.pi * e)); B.lamp("glow2", tp_arr(run, 0.0, 1.2), 1500.0 * sum(kick(u, t, .2) for t in A)); return make("r_tank", f, ta, karts, look(c, tp_arr(run, 0.0, .85 + .45 * w), 26.0 - 2 * e), [(A[0], .025, .1), (A[1], .035, .12), (A[2], .06, .2)], preset=sunset(s0, 150, 13.0), bank=.10 - .16 * e, **B.props(), fill_light=np.full(m, .7))


# ============================================================================================ the race
def armed(B, u, karts, but=(), on=1.0):
    """The three with a power keep it wherever they are in the shot."""
    if SAW in karts and SAW not in but:
        saws(B, u, on, spin=26.0)
    if HORSE in karts and HORSE not in but:
        F = frame_of(karts[HORSE]); horses(B, u, F, np.linalg.norm(karts[HORSE][:, :2] - karts[HORSE][0, :2], axis=1) + 3.0, on)
    if FLY in karts and FLY not in but:
        jets(B, u, on, on, 12.0 * u)


def pass_plan():
    """4 comes out of the slipstream of 11 and goes by on the outside, with two wheels on the kerb; 23 goes along."""
    f, ta, u = shot_frames("c_pass"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 24.0; run = s0 + v * u; t = au("c_pass", "pass"); w = ease(u_of(u, t - 1.1, t + .9)); a, b, c3 = 11, 4, 23; swing = hump(u_of(u, t - 1.2, t + 1.5)); karts = {a: drive(u, a, run, 1.2 + .2 * np.sin(2 * u), roll=.02 * np.sin(5 * u)), b: drive(u, b, run - 3.4 + 7.4 * w, 1.0 - 2.9 * swing, roll=.07 * swing), c3: drive(u, c3, run - 6.6 + 5.8 * ease(u_of(u, t, t + 1.8)), -.9 - 1.6 * hump(u_of(u, t - .2, t + 2.6)), roll=.06 * hump(u_of(u, t, t + 2)))}
    karts.update(pack(u, run, [(k, 10.0 + 2.2 * i, (2.2, -2.2, .3)[i % 3]) for i, k in enumerate((27, 14, 18, 37, 16, 35, 25, 2, 7, 9, 5, 3))], .35, .8)); B.eyes(b, gaze=(.8 * hump(u_of(u, t - .2, t + 1.0)), 0), lid=.2, scowl=.9, look=(-.7 * hump(u_of(u, t - .2, t + 1.0)), 0)); B.eyes(a, gaze=(-.8 * u_of(u, t - .3, t), 0), lid=.0, scowl=.2, look=(.7 * hump(u_of(u, t - .4, t + 1.2)), 0)); x = u / u[-1]; e = ease(x); an = .30 + .5 * e; Rr = 7.2 - 1.5 * np.sin(np.pi * x); c = tp_arr(run + 1.0 + Rr * np.cos(an), Rr * np.sin(an) * .9, .42 + .4 * e); return make("c_pass", f, ta, karts, look(c, tp_arr(run + .9 + .6 * w, -.45, .62), 21.5 + 3 * np.sin(np.pi * x)), [(k * .14, .010, .07) for k in range(28)], preset=sunset(s0, 150, 13.0), bank=.16 * np.sin(1.9 * u), **B.props())


def two_plan():
    """No room between 27 and 14? 37 stands up on two wheels, and there is."""
    f, ta, u = shot_frames("c_two"); m = len(u); B = Kitbag(m); s0, v = 4150.0, 23.0; run = s0 + v * u; t = au("c_two", "two"); w = ease(u_of(u, t - .30, t + .20)) * (1 - ease(u_of(u, t + 1.75, t + 2.05))); go = ease(u_of(u, t + .15, t + 1.9)); sq = .38 * w; F = tilt(run - 4.6 + 7.8 * go, 0.0, 1.02 * w, .52); g = F.P[:, 2] * 0 + ground(run - 4.6 + 7.8 * go, m); karts = {37: put_kart(u, 37, F, run, ground=g), 27: drive(u, 27, run + .3 * np.sin(2 * u), -1.62 + sq * .3), 14: drive(u, 14, run + .2 + .3 * np.sin(2 * u + 2), 1.62 - sq * .3)}
    karts.update(pack(u, run, [(k, 9.0 + 2.2 * i, (2.3, -2.3, .2)[i % 3]) for i, k in enumerate((18, 16, 35, 25, 2, 7, 22, 15, 1))], .3, .8)); B.eyes(27, gaze=(.9 * w, 0), lid=0, look=(-.8 * hump(u_of(u, t + .3, t + 1.8)), 0)); B.eyes(14, gaze=(-.9 * w, 0), lid=0, look=(.8 * hump(u_of(u, t + .3, t + 1.8)), 0)); B.eyes(37, gaze=(0, 0), lid=.12, scowl=.7, roll=-.30 * w); x = u / u[-1]; c = tp_arr(run + 8.2 - .6 * x, 1.6 - 2.2 * ease(x), .40 + .45 * ease(x)); return make("c_two", f, ta, karts, look(c, tp_arr(run - .4 + 1.6 * go, 0.0, .72), 27.0), [(t + .1, .02, .12), (t + 2.0, .035, .14)] + [(k * .15, .008, .06) for k in range(20)], preset=sunset(s0, 150, 13.0), bank=-.08 + .14 * x, **B.props())


# =================================================================================== up, above the clouds
RS, DL = 4200.0, 9.0


def profile(s, s0=RS, slope=.62, top=1e9):
    """Height and pitch of the ramp that begins at s0: it bends upwards, then climbs straight."""
    x = np.clip(np.asarray(s, float) - s0, 0, None); b = 30.0; h = np.where(x < b, slope * x ** 2 / (2 * b), slope * (x - b / 2)); p = np.arctan(slope * np.clip(x / b, 0, 1)); return np.minimum(h, top), np.where(h < top, p, 0.0)


def decks(B, u, s0, n, k=None, first=0, **kw):
    """n pieces of the ramp from s0 on; k (m, n): 0 lying on the road .. 1 in its place."""
    m = len(u)
    for i in range(n):
        sm = s0 + DL * (i + .5); h, p = profile(np.array([sm]), s0, **kw); w = np.ones(m) if k is None else k[:, i]; B.O[f"dk{first + i}"] = on_track(np.full(m, sm), 0.0, h[0] * w + .03 - .6 * (1 - w), p[0] * w).put(vis=w > .02)


def climber(u, pid, s, lat, s0, **kw):
    h, p = profile(s, s0, **kw); return drive(u, pid, s, lat, air=h + .05 * (h > .05), pitch=p)


def rise_plan():
    """The road ahead lifts, piece after piece, into the sky."""
    f, ta, u = shot_frames("d_rise"); m = len(u); B = Kitbag(m); t = au("d_rise", "rise"); n = 15; k = np.stack([ease(u_of(u, t + .10 * i, t + .10 * i + .60), "out") * (1 + .05 * np.sin(14 * (u - t)) * np.exp(-after(u, t + .1 * i + .5) / .25)) for i in range(n)], 1); decks(B, u, RS, n, k); v = 17.0; run = RS - 30.0 + v * u; karts = {}
    karts_, T = tank_on(B, u, _slope(run, 0.0, RS), dist=run, ground=ground(run, m)); karts.update(karts_)
    for i, q in enumerate(alive("d_rise", (GUN, DRV))[:24]):
        karts[q] = climber(u, q, run - 7.0 - 1.9 * i, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5] + weave(u, q, .2, .6), RS)
    armed(B, u, karts); e = ease(u / u[-1]); c = tp_arr(run - 19.0 + 4.0 * e, 2.0 - 2.4 * e, 3.6 + .8 * e); tgt = tp_arr(run + 10.0, 0.0, .8 + 10.0 * ease(u_of(u, t, t + 1.3))); return make("d_rise", f, ta, karts, look(c, tgt, 22.0), [(t + .10 * i, .018, .12) for i in range(n)], preset=sunset(RS, 60, 13.0), bank=.08 * np.sin(1.5 * u), **B.props())


def _slope(s, lat, s0, extra=0.0, **kw):
    h, p = profile(s, s0, **kw); return on_track(s, lat, h + .05 * (h > .05) + extra, p)


def climb_plan():
    """From above, in front of them: the whole field climbs, and the circuit is a toy down there."""
    f, ta, u = shot_frames("d_climb"); m = len(u); B = Kitbag(m); s0 = 4130.0; n = 18; decks(B, u, s0, n); v = 17.0; run = s0 + 82.0 + v * u; karts, T = tank_on(B, u, _slope(run, 0.0, s0), dist=run, ground=ground(run, m)); hr = profile(run, s0)[0]
    for i, q in enumerate(alive("d_climb", (GUN, DRV))[:26]):
        karts[q] = climber(u, q, run - 6.5 - 1.8 * i, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5] + weave(u, q, .2, .6), s0)
    armed(B, u, karts); e = ease(u / u[-1]); c = tp_arr(run + 6.5 + 1.0 * e, 6.6 - 1.6 * e, hr + 8.6 + 2.2 * e); tgt = tp_arr(run - 9.0 - 3.0 * e, -.8, hr - 6.4 - 1.5 * e)
    for i in range(5):
        B.O[f"cl{i}"] = obj(m, tp_arr(s0 + 40.0 + 24.0 * i, (13.0, -15.0, 17.0, -12.0, 14.0)[i], 30.0 + 9.0 * i) + np.outer(-2.0 * u, [0, 0, 1.0]), scale=.8)
    return make("d_climb", f, ta, karts, look(c, tgt, 23.0), [(k * .2, .006, .08) for k in range(14)], preset=sunset(s0, 60, 13.0), bank=.14 * np.sin(1.1 * u + .4), **B.props())


CS = 4150.0                                              # the cloud road begins here; the ramp ends under it


def sky_road(B, u, s0, n=NSEG, gone=None, first=0):
    """n lengths of cloud from s0 on; gone (n,): when each one dissolves."""
    m = len(u)
    for i in range(n):
        s = s0 + SEG * (i + .5); w = np.zeros(m) if gone is None else u_of(u, gone[i], gone[i] + .75); B.O[f"cr{first + i}"] = on_track(np.full(m, s), 0.0, UP - 3.2 * w ** 2 + .05 * np.sin(1.7 * u + i) * (w > 0)).put(vis=w < .97); k = 1 - .80 * w; B.K[f"cr{first + i}"] = np.stack([k, 1 - .35 * w, k], 1)


def sky(u, pid, s, lat, extra=0.0, **kw):
    return drive(u, pid, s, lat, air=UP + .03 + extra, **kw)


def cloud_plan():
    """They burst out of the white, one after the other, into the evening above the clouds."""
    f, ta, u = shot_frames("d_cloud"); m = len(u); B = Kitbag(m); t = au("d_cloud", "out_of"); sky_road(B, u, CS + 6.0, 30); v = 20.0; run = CS + 10.0 + v * (u - t + .35); karts = {}

    def out_of(s):                                                                           # height over the road of clouds: up through it, a hop, down on it
        x = s - CS; return np.where(x < 0, .62 * x, 0) + np.where((x > 0) & (x < 13), 1.9 * 4 * (x / 13) * (1 - x / 13), 0), np.where(x < 0, .5, .5 * (1 - np.clip(x / 13, 0, 1) * 1.6) * (x < 13))
    h, p = out_of(run); F = on_track(run, 0.0, UP + h, p); k_, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); karts.update(k_)
    for i, q in enumerate(alive("d_cloud", (GUN, DRV))[:26]):
        s = run - 6.0 - 1.75 * i; h, p = out_of(s); karts[q] = sky(u, q, s, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5] + weave(u, q, .2, .6), h, pitch=p)
    armed(B, u, karts); e = ease(u / u[-1]); c = tp_arr(CS + 21.0 + 13.0 * e, -4.6 + 2.0 * e, UP + 1.0 + 2.3 * e); tgt = tp_arr(CS + 3.0 + 12.0 * e, .2, UP + 1.9 - .8 * e); return make("d_cloud", f, ta, karts, look(c, tgt, 22.0), [(t, .03, .2)], preset=sunset(CS, 165, 9.0), bank=.10 - .14 * e, **B.props())


def melt_plan():
    """Ahead of the field, backwards: thirty-five karts, and behind the last one the road is going."""
    f, ta, u = shot_frames("e_melt"); m = len(u); B = Kitbag(m); s0 = 4120.0; v = 15.0; run = s0 + 96.0 + v * u; t = au("e_melt", "melt"); gone = np.array([t - .6 + SEG * i / 40.0 for i in range(NSEG)]); sky_road(B, u, s0, NSEG, gone); who = alive("e_melt", (GUN, DRV)); karts, T = tank_on(B, u, on_track(run + 3.0, 0.0, UP + .03), dist=run, ground=ground(run, m)); pack_ = [k for k in who if k not in G["clouds"] and k != LAST] + [LAST] + G["clouds"][::-1]
    for i, q in enumerate(pack_):
        karts[q] = sky(u, q, run - 4.0 - 1.45 * i, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5] + weave(u, q, .25, .6))
    armed(B, u, karts); w = ease(u_of(u, t - 1.1, t + .5)); c = tp_arr(run + 13.0 - 49.0 * w, 1.0 + 2.0 * w, UP + 2.0 + 6.0 * w); tgt = tp_arr(run - 3.0 - 54.0 * w, .0, UP + .6 - 1.4 * w); return make("e_melt", f, ta, karts, look(c, tgt, 21.0 + 3 * w), [(t + .12 * k, .012, .1) for k in range(14)], preset=sunset(s0, 165, 9.0), bank=.10 * np.sin(1.2 * u), **B.props())


def fall_plan():
    """The edge of the white catches them one at a time."""
    f, ta, u = shot_frames("e_fall"); m = len(u); B = Kitbag(m); s0 = 4110.0; v = 17.0; run = s0 + 46.0 + v * u; T = [au("e_fall", "fall", i) for i in range(5)]; edge = path(u, [0, *T, u[-1] + .3], [-24.0, -17.8, -14.6, -11.4, -8.2, -5.0, -3.8]) + run; gone = np.array([np.interp(s0 + SEG * (i + .25), edge, u, left=-2.0) for i in range(NSEG)]); gone[s0 + SEG * (np.arange(NSEG) + .25) > edge[-1]] = 99.0; sky_road(B, u, s0, NSEG, gone - .15); karts = {}; L = (-1.9, 1.7, -.4, 2.3, -2.2); D = (17.0, 13.8, 10.6, 7.4, 4.2)
    for i, (t, k) in enumerate(zip(T, G["clouds"])):
        x = after(u, t - .18); sl = 1 - .55 * u_of(u, t - .2, t + .6); s = run - D[i] - np.cumsum(np.gradient(u) * v * (1 - sl) * (u > t - .2)); karts[k] = sky(u, k, s, L[i] + weave(u, k, .2, .9), -5.6 * x ** 2, pitch=.95 * ease(u_of(x, 0, .7)), roll=(-1) ** i * .9 * ease(u_of(x, .1, 1.1)))
        B.yaw[k] = 1.2 * np.sin(11 * u) * u_of(u, t - .3, t)
    who = [LAST] + [k for k in reversed(alive("e_fall", (GUN, DRV, LAST, *G["clouds"], *CFG["untagged"])))]
    for i, q in enumerate(who):
        karts[q] = sky(u, q, run + 1.2 + 1.7 * i, (.9, -2.3, 2.6, -.6, 1.8)[i % 5] + weave(u, q, .25, .7))
    armed(B, u, karts); x = u / u[-1]; q = path(u, [0, *T, u[-1] + .3], [-14.0, -15.0, -11.5, -8.2, -5.0, -1.8, -1.0]); c = tp_arr(run + q + 7.2, -3.6 + 1.6 * np.sin(1.3 * u), UP + 5.2 + .5 * np.sin(.9 * u)); return make("e_fall", f, ta, karts, look(c, tp_arr(run + q - 2.8, .1, UP - .6), 22.0), [(t, .030, .16) for t in T], preset=sunset(s0, 165, 9.0), bank=.12 * np.sin(1.4 * u), **B.props())


def wheel_plan():
    """The edge runs under 6: one wheel hangs over nothing, spins, bites."""
    f, ta, u = shot_frames("e_wheel"); m = len(u); B = Kitbag(m); s0 = 4170.0; v = 13.0; t = au("e_wheel", "wheel"); run = s0 + 24.0 + v * u + 7.0 * ease(u_of(u, t + .15, u[-1])); hang = ease(u_of(u, t - .55, t - .1)) * (1 - ease(u_of(u, t + .15, t + .5))); edge = run - 1.1 + .75 * hang - 6.0 * u_of(u, t + .2, u[-1]) - 2.0 * (1 - u_of(u, 0, t - .5)); gone = np.array([np.interp(s0 + SEG * (i + .8), edge, u, left=-2.0, right=99.0) for i in range(NSEG)]); sky_road(B, u, s0, NSEG, gone - .5); karts = {LAST: sky(u, LAST, run, .3 + .12 * np.sin(23 * u) * hang, -.10 * hang, pitch=.30 * hang, roll=.16 * hang)}
    karts.update({k: sky(u, k, run + 5.0 + 2.4 * i, (-1.9, 2.2, .2)[i % 3] + weave(u, k, .2, .7)) for i, k in enumerate((15, 22, 1, 3, 5, 9, 7, 2))}); B.eyes(LAST, gaze=(.2 * np.sin(20 * u) * hang, -.7 * hang), lid=0.0, look=(.9 * hang, -.1 * hang)); e = ease(u / u[-1]); c = tp_arr(run + 2.7 + .9 * e, 3.3 - 1.2 * e, UP + 2.15 - .3 * e); return make("e_wheel", f, ta, karts, look(c, tp_arr(run - .55, .1, UP + .15), 29.0), [(t - .4 + .1 * k, .014, .08) for k in range(8)], preset=sunset(s0, 200, 9.0), bank=.10 - .1 * e, **B.props(), fill_light=np.full(m, .6))


def down_plan():
    """A road that comes down out of the clouds, not too steep, back to the track."""
    f, ta, u = shot_frames("e_down"); m = len(u); B = Kitbag(m); s1 = 4330.0; n = 22; slope = .34; b = 26.0

    def prof(s):
        x = np.clip(s1 - np.asarray(s, float), 0, None); return np.where(x < b, slope * x ** 2 / (2 * b), slope * (x - b / 2)), -np.arctan(slope * np.clip(x / b, 0, 1))
    for i in range(n):
        sm = s1 - DL * (i + .5); h, p = prof(np.array([sm])); B.O[f"dk{i}"] = on_track(np.full(m, sm), 0.0, h[0] + .03, p[0]).put()
    v = 21.0; run = s1 - 66.0 + v * u; h, p = prof(run); karts, T = tank_on(B, u, on_track(run, 0.0, h + .05 * (h > .05), p), dist=run, ground=ground(run, m))
    for i, q in enumerate(alive("e_down", (GUN, DRV))[:28]):
        s = run - 7.0 - 1.9 * i; hh, pp = prof(s); karts[q] = drive(u, q, s, (-2.6, 1.6, -.4, 3.0, -1.5)[i % 5] + weave(u, q, .25, .6), air=hh + .05 * (hh > .05), pitch=pp)
    armed(B, u, karts); e = ease(u / u[-1]); c = tp_arr(run + 12.5 - 4.0 * e, 6.2 - 3.0 * e, prof(run + 12.5 - 4.0 * e)[0] + 4.3 + .4 * e); tgt = tp_arr(run - 8.0, 0.0, prof(run - 8.0)[0] + 1.4)
    for i in range(5):
        B.O[f"cl{i}"] = obj(m, tp_arr(s1 - 95.0 - 22.0 * i, (12.0, -13.0, 8.0, -9.0, 0.0)[i], 33.0 + 7.0 * i), scale=1.2)
    return make("e_down", f, ta, karts, look(c, tgt, 21.0), [(k * .15, .008, .07) for k in range(10)], preset=sunset(s1, 150, 11.0), bank=-.10 + .12 * e, **B.props())


# ============================================================================================== the looks
def stares(name, cuts, s0=4110.0, v=19.0, lens=62.0):
    """Faces under open visors, one after the other. cuts: (until, kart, side of the camera, gaze from, gaze to, scowl from, scowl to, turn)."""
    f, ta, u = shot_frames(name); m = len(u); B = Kitbag(m); run = s0 + v * u; karts = {}; c, tgt = np.zeros((m, 3)), np.zeros((m, 3)); t0 = 0.0; ln = np.full(m, lens)
    for i, (t1, k, sd, g0, g1, s_0, s_1, turn) in enumerate(cuts):
        s = run + 17.0 * i; lat = (-.8, .8)[i % 2]; karts[k] = drive(u, k, s, lat + .06 * np.sin(5 * u), air=.010 * np.sin(38 * u + i)); F = on_track(s, lat, 0.0); w = ease(u_of(u, t0 + .22 * (t1 - t0), t0 + .55 * (t1 - t0))); x = u_of(u, t0, t1); B.eyes(k, gaze=(g0 + (g1 - g0) * w, .05), lid=np.maximum(.10 + .16 * w * s_1, pilot.blink(u, [t0 + .12 * (t1 - t0)])), scowl=np.minimum(s_0 + .30, 1) + (s_1 - np.minimum(s_0 + .30, 1)) * w, look=(turn * w, 0)); on = (u >= t0) & (u < t1 + (i == len(cuts) - 1)); q = F.at(np.stack([sd * (.34 - .10 * x), 1.55 - .28 * x, .83 + 0 * u], 1)); c[on] = q[on]; tgt[on] = F.at((0, -.342, .80))[on]; t0 = t1
        for j, o in enumerate([o_ for o_ in LEFT if o_ not in {q_[1] for q_ in cuts} and o_ not in (GUN, DRV, SAW, HORSE, FLY)][2 * i:2 * i + 2]):
            karts.setdefault(o, drive(u, o, s - 6.0 - 2.0 * j, (1.6, -1.9)[j]))
    return f, ta, u, B, karts, c, tgt, ln


def look_plan():
    """Four of them; nobody says anything."""
    f, ta, u = shot_frames("e_look"); E = u[-1]; f, ta, u, B, karts, c, tgt, ln = stares("e_look", [(E * .27, SQ, 1, 0, .95, .1, .8, -.35), (E * .52, 27, -1, -.95, 0, .3, 1.0, .20), (E * .77, 22, 1, .9, -.9, .2, .9, .35), (E + .1, 11, -1, 0, .95, .2, 1.0, -.30)]); return make("e_look", f, ta, karts, look(c, tgt, ln), preset=sunset(4110.0, 150, 12.0), bank=.05 * np.sign(np.sin(9.0 * u / u[-1])), **B.props(), fill_light=np.full(len(u), .7))


def now_plan():
    """The signal, and who was waiting for it."""
    f, ta, u = shot_frames("f_now"); t = at_("f_now", EV_LINE("f0", 9)) + .05; E = u[-1]; d = (E - t) / 3; f, ta, u, B, karts, c, tgt, ln = stares("f_now", [(t, SP, 1, 0, 0, .8, 1.0, 0.0), (t + d, G["tank"][0], -1, .8, 0, .2, 1.0, .1), (t + 2 * d, G["tank"][1], 1, -.8, 0, .2, 1.0, -.1), (E + .1, G["tank"][4], -1, .8, 0, .2, 1.0, .1)], lens=70.0); return make("f_now", f, ta, karts, look(c, tgt, ln), [(t + d * i, .02, .08) for i in range(3)], preset=sunset(4110.0, 150, 12.0), bank=.05 * np.sin(20 * u / E), **B.props(), fill_light=np.full(len(u), .7))


# ============================================================================================== the duels
def crew_eyes(B, u, m_=None, h_=None):
    """The faces of the two in the tank: dicts for Kitbag.eyes."""
    B.eyes(GUN, **{**dict(lid=.02, scowl=.15), **(m_ or {})}); B.eyes(DRV, **{**dict(lid=.14, scowl=.25), **(h_ or {})})


def two_shot(T, F, who, x, side=1):
    """A camera near the face of the gunner (T) or of the driver (F): position, target."""
    if who == "M":
        return T.at(np.stack([side * (.42 - .10 * x), 1.95 - .30 * x, 1.05 + 0 * x], 1)), T.at((0, -.10, 1.02))
    return F.at(np.stack([side * (.55 - .12 * x), 2.05 - .30 * x, 1.18 + 0 * x], 1)), F.at((0, .10, 1.10))


def bro_plan():
    """The younger one looks left, looks right: they all look back."""
    f, ta, u = shot_frames("f_bro"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 15.0; run = s0 + v * u; F = on_track(run, 0.0, .006 * np.sin(40 * u)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); a = path(u, [0, .4, .9, 1.2, 1.7, u[-1] + .1], [0, .75, .75, -.75, -.75, -.1]); crew_eyes(B, u, dict(gaze=(-1.0 * np.sign(a) * (np.abs(a) > .2), 0), look=(a, 0), lid=pilot.blink(u, [.15, 1.05]), scowl=0.0), dict(look=(.05 * np.sin(u), 0)))
    for i, k in enumerate(G["tank"][:4]):
        sg = 1 if i % 2 else -1; karts[k] = drive(u, k, run - 2.2 - 2.2 * (i // 2) + .3 * np.sin(2 * u + i), sg * (3.0 + .3 * (i // 2))); B.eyes(k, gaze=(-.7 * sg, .3), lid=.22, scowl=1.0, look=(sg * .55, .10))
    karts.update(field(u, run, [k for k in LEFT if k not in (GUN, DRV)][:14], 8.0, 1.8)); armed(B, u, karts); x = u / u[-1]; c, tgt = two_shot(T, F, "M", x); c2 = T.at(np.stack([.75 - .9 * x, 3.6 - .5 * x, 1.45 + 0 * x], 1)); w = .72 * ease(u_of(u, .1, .7)); return make("f_bro", f, ta, karts, look(blend(c, c2, w), blend(tgt, T.at((0, -.6, .75)), w), 40.0 - 12.0 * w), preset=sunset(s0, 150, 12.0), bank=.04 * np.sin(2 * u), **B.props(), fill_light=np.full(m, .8))


def ram_plan():
    """13 comes across the road and hits the tank in the side; it leans, it holds; it comes back."""
    f, ta, u = shot_frames("f_ram"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 15.0; run = s0 + v * u; k = G["tank"][0]; a, z = au("f_ram", "ram", 0), au("f_ram", "crush"); hit = kick(u, a, .30); back = ease(u_of(u, z - .28, z + .02), "in"); lat = .9 * ease(u_of(u, a, a + .30), "out") - 2.5 * back + 1.6 * ease(u_of(u, z + .2, z + .9)); F = tilt(run, lat, .20 * hit * np.sin(9 * after(u, a) + 1.2) - .10 * kick(u, z, .2), 1.17, turn=-.10 * hump(u_of(u, z - .3, z + .3))); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=.5 * ease(u_of(u, .1, a)) * (1 - .5 * back))
    fear, l1 = u_of(u, a, a + .1), at_("f_ram", EV_LINE("f3")); crew_eyes(B, u, dict(gaze=(-.8, -.4), look=(.55 * (1 - back), -.05), lid=0.0), dict(gaze=(-.8 * fear, 0), look=(.6 * fear * (1 - back), 0), scowl=.3 + .7 * u_of(u, l1, l1 + .2)))
    gap = 1.72; lk = path(u, [0, a - .55, a], [-4.6, -4.1, -gap]); road_lat = np.where(u < a, lk, np.minimum(lat - gap, lk - .9 * hump(u_of(u, a, a + .6)))); road = drive(u, k, run + .15 - 3.0 * (1 - ease(u_of(u, 0, a - .2))), road_lat, roll=.10 * hit); karts[k] = flip(u, k, road, z, (9.0, -8.5, 7.0), (3.0, -13.0, -2.0)); B.eyes(k, gaze=(.8, .1), lid=.18, scowl=1.0 - fear * .3, look=(-.6, 0)); karts.update(field(u, run, [q for q in alive("f_ram", (GUN, DRV, k, *G["tank"]))][:16], 9.0, 1.8)); armed(B, u, karts)
    x = u / u[-1]; e = ease(x); c = tp_arr(run + 5.9 - .8 * e, -3.6 + 1.5 * e, .72 + .35 * e); near = ease(u_of(u, l1 - .25, l1)) * (1 - ease(u_of(u, z - .22, z - .02))); c1, t1 = two_shot(T, F, "H", x, -1); tgt = tp_arr(run + .2, -1.25, 1.0); aft = (u > z - .30)[:, None]; c, tgt = np.where(aft, tp_arr(run + 7.4, -5.3, 1.05), c), np.where(aft, blend(tp_arr(run + .4, -2.5, 1.0), karts[k][:, :3] + np.outer(karts[k][:, 4], [0, 0, 1.0]), .5 * u_of(u, z, z + .4)), tgt); return make("f_ram", f, ta, karts, look(blend(c, c1, near), blend(tgt, t1, near), 25.0 + 8.0 * near), [(a, .06, .22), (z, .07, .26)] + [(a + .1 * i, .010, .06) for i in range(9)], preset=sunset(s0, 150, 12.0), bank=-.10 + .12 * e, **B.props(), fill_light=np.full(m, .6))


def bat_plan():
    """12 takes off and flies at the gunner. The gun goes round like a bat, over the driver's helmet."""
    f, ta, u = shot_frames("f_bat"); m = len(u); B = Kitbag(m); s0, v = 4130.0, 15.0; run = s0 + v * u; k = G["tank"][1]; j, z = au("f_bat", "jump"), au("f_bat", "bat"); d = z - j; F = on_track(run, 0.0, 0.0); sw = -1.75 + 3.3 * ease(u_of(u, z - .30, z + .22)) + (-1.55) * ease(u_of(u, z + .7, z + 1.3)); wind = ease(u_of(u, j - .2, z - .32)); tw = np.where(u < z - .30, -1.75 * wind, sw); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=tw); duck = ease(u_of(u, z - .38, z - .15)) * (1 - ease(u_of(u, z + .35, z + .7)))
    crew_eyes(B, u, dict(lid=0.0, scowl=.9 * wind, look=(-tw * .35, 0), gaze=(0, .1)), dict(gaze=(.8 * (1 - duck), .3), lid=.05 + .9 * duck, scowl=.2, look=(-.4 * (1 - wind), -.35 * duck), nod=.42 * duck)); w = u_of(u, j, z); lat = 4.3 - 2.1 * w; s = run + 5.6 - 2.95 * w; h = 1.62 * np.sin(np.pi / 2 * w) + .05; road = drive(u, k, np.where(u < j, run + 5.6 - 2.5 * (1 - ease(u_of(u, 0, j))), s), np.where(u < j, 4.3, lat), air=np.where(u < j, 0, h), pitch=.30 * w, roll=-.35 * w); n = int(np.argmin(np.abs(u - z)))
    H = heading_at(s0); r_ = np.array([H[1], -H[0], 0.0]); base = road[n].copy(); base[2] += 0; tau = after(u, z); fly_ = tumbling(u, k, tau, base[:3] + [0, 0, base[4]], base[3], H * 30.0 - r_ * 8.0 + [0, 0, 15.0], (16.0, 10.0, 5.0), base[2] - 30.0, np.pi); karts[k] = splice(road, fly_, u > z); B.eyes(k, gaze=(-.5, -.2), lid=0.0, scowl=.9 * (u < z), look=(.45, 0)); karts.update(field(u, run, [q for q in alive("f_bat", (GUN, DRV, k, *G["tank"]))][:14], 9.0, 1.8)); armed(B, u, karts)
    x = u / u[-1]; e = ease(u_of(u, 0, z)); q = ease(u_of(u, z + .05, z + .55)); c = tp_arr(run + 9.4 - .8 * e, -3.0 + .8 * e, 1.05 + .5 * e); c2 = tp_arr(run - 6.4, 1.9, 3.2); tgt = tp_arr(run + 1.2, 1.25, 1.35); t2 = blend(tp_arr(run + 8.0, 0, 3.0), karts[k][:, :3] + np.outer(karts[k][:, 4], [0, 0, 1.0]), np.full(m, .35)); p = make("f_bat", f, ta, karts, look(blend(c, c2, q), blend(tgt, t2, q), 23.5), [(z, .09, .30)], preset=sunset(s0, 150, 12.0), bank=.08 - .12 * e, **B.props(), fill_light=np.full(m, .6), points={"gone": karts[k][:, :3] + np.outer(karts[k][:, 4], [0, 0, 1.0])}); return p


TIP = .62


def tipping(B, u, run, roll, turret=0.0, hold=1.0):
    """The tank on its right track, 10 and 39 under its left side."""
    F = tilt(run, 0.0, roll, 1.35); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, len(u)), turret=turret); a, b = G["tank"][2:4]; under = F.at((-1.45, .75, .12)), F.at((-1.45, -.95, .12)); H = heading_at(4270.0); r_ = np.array([H[1], -H[0], 0.0]); yaw = float(yaw_from_heading(H[0], H[1]))
    return F, T, karts, (a, b), under, r_, yaw


def tip_plan():
    """Two at once, low, from the same side: the left track leaves the ground."""
    f, ta, u = shot_frames("f_tip"); m = len(u); B = Kitbag(m); s0, v = 4110.0, 13.0; run = s0 + v * u; t = au("f_tip", "wedge"); l7 = at_("f_tip", EV_LINE("f7")); roll = TIP * path(u, [t, t + .35, t + 1.2, l7, u[-1] + .3], [0, .30, .55, .82, 1.0]) + .025 * np.sin(13 * u) * (u > t); F, T, karts, (a, b), under, r_, yaw = tipping(B, u, run, roll); near = 1 - ease(u_of(u, 0, t), "in")
    for i, k in enumerate((a, b)):
        P = track_frame(run + (.75, -1.15)[i], -2.55 + .45 * roll / TIP - 2.6 * near)[0]; g = P[:, 2]; r = np.zeros((m, 10)); r[:, :3] = P; r[:, 3] = yaw - .85 + .10 * np.sin(11 * u + i) * (u > t); r[:, 4] = .02 * np.abs(np.sin(25 * u + i)); r[:, 5] = .10 * roll / TIP; r[:, 7] = 3 * run; karts[k] = r; B.eyes(k, gaze=(0, .5), lid=.15, scowl=1.0, look=(0, .15))
    crew_eyes(B, u, dict(gaze=(-.6, -.6), lid=0.0, scowl=0.0, look=(.4 * u_of(u, t, t + .3), -.1), roll=-.5 * roll), dict(gaze=(-.7, -.2), lid=0.0, scowl=.6, look=(.45 * u_of(u, t, t + .3), 0), roll=-.4 * roll)); karts.update(field(u, run, [q for q in alive("f_tip", (GUN, DRV, *G["tank"]))][:14], 9.0, 1.8)); armed(B, u, karts); x = u / u[-1]; e = ease(x); an = -.75 + .55 * e; Rr = 6.4 - 1.0 * e; c = tp_arr(run + Rr * np.cos(an), Rr * np.sin(an), .50 + .25 * e); q = ease(u_of(u, l7 - .15, l7 + .10)); c1, t1 = two_shot(T, F, "M", u_of(u, l7, u[-1]), -1); return make("f_tip", f, ta, karts, look(blend(c, c1, q), blend(tp_arr(run, -1.0, 1.05), t1, q), 24.0 + 12 * q), [(t, .06, .22)] + [(t + .12 * i, .010, .07) for i in range(24)], preset=sunset(s0, 150, 12.0), bank=-.06 - .10 * e, **B.props(), fill_light=np.full(m, .7))


def lean_plan():
    """Two brothers throw their weight to the same side."""
    f, ta, u = shot_frames("f_lean"); m = len(u); B = Kitbag(m); s0, v = 4150.0, 13.0; run = s0 + v * u; t = at_("f_lean", EV_LINE("f8", .69)); w = ease(u_of(u, t, t + .45)); roll = TIP * (1.0 + .05 * np.sin(9 * u)) - .22 * w; F, T, karts, (a, b), under, r_, yaw = tipping(B, u, run, roll)
    for i, k in enumerate((a, b)):
        P = track_frame(run + (.75, -1.15)[i], -2.10)[0]; r = np.zeros((m, 10)); r[:, :3] = P; r[:, 3] = yaw - .85 + .06 * np.sin(17 * u + i); r[:, 4] = .02 * np.abs(np.sin(31 * u + i)); r[:, 5] = .10; r[:, 7] = 3 * run; karts[k] = r
    crew_eyes(B, u, dict(gaze=(-.5 * (1 - w), -.5 * (1 - w)), lid=.02 + .12 * w, scowl=.95 * w, roll=-.30 - 1.0 * w, look=(.15, 0)), dict(gaze=(0, .4 * (1 - w)), lid=.12, scowl=.4 + .6 * w, roll=-.30 - 1.0 * w, look=(.10, .05))); karts.update(field(u, run, [q for q in alive("f_lean", (GUN, DRV, *G["tank"]))][:12], 9.0, 1.8)); armed(B, u, karts); x = u / u[-1]; c = F.at(np.stack([.95 - .5 * x, 4.3 - .6 * x, 2.75 + 0 * x], 1)); return make("f_lean", f, ta, karts, look(c, F.at((-.05, -.35, 1.65)), 36.0 + 3 * x), [(.1 * i, .008, .06) for i in range(16)], preset=sunset(s0, 150, 12.0), bank=-.30 + .22 * w, **B.props(), fill_light=np.full(m, .9))


def slam_plan():
    """All of it comes down, on both."""
    f, ta, u = shot_frames("f_slam"); m = len(u); B = Kitbag(m); s0, v = 4190.0, 13.0; run = s0 + v * u; z = au("f_slam", "slam"); w = np.clip((u + .10) / (z + .10), 0, 1) ** 2; roll = np.where(u < z, .40 * (1 - w), -.045 * np.sin(18 * after(u, z)) * np.exp(-after(u, z) / .22)); F, T, karts, (a, b), under, r_, yaw = tipping(B, u, run, roll); sc = {}
    for i, k in enumerate((a, b)):
        zz = z + .12 * i; s = np.where(u < zz, run, run[int(np.argmin(np.abs(u - zz)))] + 5.0 * (1 - np.exp(-after(u, zz) / .5))) + (.75, -1.15)[i]; P = track_frame(s, -2.0 - (0.9 + .6 * i) * u_of(u, zz, zz + .8))[0]; r = np.zeros((m, 10)); r[:, :3] = P; r[:, 3] = yaw - .85 - 2.2 * ease(u_of(u, zz, zz + 1.1), "out"); r[:, 4] = .55 * hump(u_of(u, zz + .02, zz + .45)); r[:, 7] = 3 * run; karts[k] = r; q = ease(u_of(u, zz - .03, zz + .05)); sc[k] = np.stack([1 + .35 * q, 1 + .25 * q, 1 - .74 * q], 1)
    crew_eyes(B, u, dict(lid=.85 * hump(u_of(u, z - .1, z + .4)), scowl=.6 * (u < z), look=(0, .1 * u_of(u, z, z + .5)), gaze=(-.5 * u_of(u, z + .4, z + .7), -.2)), dict(scowl=.7, look=(0, 0))); karts.update(field(u, run, [q for q in alive("f_slam", (GUN, DRV, *G["tank"]))][:12], 9.0, 1.8)); armed(B, u, karts); e = ease(u / u[-1]); c = tp_arr(run + 6.2 + .8 * e, -4.4 + .9 * e, .55 + .75 * e); return make("f_slam", f, ta, karts, look(c, tp_arr(run - .8 * e, -1.45, .85), 25.0), [(z, .10, .30), (z + .12, .05, .2)], preset=sunset(s0, 150, 12.0), bank=-.08 + .10 * e, kart_scale=sc, **B.props(), fill_light=np.full(m, .6))


DS = 4175.0


def duel_field(u, s, n=18):
    return field(u, s, [q for q in LEFT if q not in (GUN, DRV)][:n], 10.0, 1.8)


def duel_plan():
    """At the other end of the road 8 has turned round."""
    f, ta, u = shot_frames("f_duel"); m = len(u); B = Kitbag(m); k = G["tank"][4]; v = 12.0; run = DS + v * u; F = on_track(run, 0.0, 0.0); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); crew_eyes(B, u, dict(scowl=.5), dict(scowl=.6)); sk = DS + 78.0 - 9.0 * u; K = on_track(sk, 0.0, .02 * np.abs(np.sin(30 * u)), turn=np.pi); karts[k] = put_kart(u, k, K, -sk, ground=ground(sk, m)); B.eyes(k, gaze=(0, 0), lid=.14 + .12 * ease(u_of(u, .8, 1.5)), scowl=1.0, look=(0, 0)); karts.update(duel_field(u, run)); armed(B, u, karts); x = u / u[-1]; w = ease(u_of(u, .75, 1.25)); far = tp_arr(sk + 4.6 - .4 * x, 1.15 - .3 * x, .78); near = K.at(np.stack([.30 - .1 * x, 1.75 - .35 * x, .84 + 0 * x], 1)); c = blend(far, near, w * 0 + (u > .95)); tgt = blend(tp_arr(sk - 14.0, -.2, 1.15), K.at((0, -.342, .80)), (u > .95) * 1.0); return make("f_duel", f, ta, karts, look(c, tgt, np.where(u > .95, 62.0, 30.0)), [(k_ * .1, .008, .06) for k_ in range(20)], preset=sunset(DS, 30, 12.0), bank=.05 * np.sin(2 * u), **B.props(), fill_light=np.full(m, .7))


def vow_plan():
    """Ready, brother? Always."""
    f, ta, u = shot_frames("f_vow"); m = len(u); B = Kitbag(m); v = 12.0; run = DS + 10.0 + v * u; F = on_track(run, 0.0, .005 * np.sin(40 * u)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); t = at_("f_vow", EV_LINE("f11")) - .12; crew_eyes(B, u, dict(gaze=(0, -.35 * (1 - u_of(u, t + .35, t + .6))), lid=.10 + .18 * u_of(u, t + .4, t + .6), scowl=.15 + .75 * ease(u_of(u, t + .3, t + .6)), look=(0, -.04 + .05 * hump(u_of(u, t + .05, t + .5))), low=.25 * u_of(u, t, t + .2)), dict(gaze=(.55 * (1 - u_of(u, .55, .8)), .4 * (1 - u_of(u, .55, .8))), lid=.16, scowl=.2, look=(-.30 * hump(u_of(u, 0, .9)), .10 * hump(u_of(u, 0, .9))), low=.25)); karts.update(duel_field(u, run)); armed(B, u, karts)
    c1, t1 = two_shot(T, F, "H", u_of(u, 0, t), 1); c2, t2 = two_shot(T, F, "M", u_of(u, t, u[-1]), -1); q = (u >= t)[:, None]; return make("f_vow", f, ta, karts, look(np.where(q, c2, c1), np.where(q, t2, t1), 52.0), preset=sunset(DS, 150, 12.0), bank=.03 * np.where(u >= t, -1, 1), **B.props(), fill_light=np.full(m, .9))


def boom_plan():
    """The shell leaves; 8 comes over the camera in slow motion, over two heads that do not move."""
    f, ta, u = shot_frames("f_boom"); m = len(u); B = Kitbag(m); k = G["tank"][4]; v = 12.0; run = DS + 30.0 + v * u; a, z = au("f_boom", "fire"), au("f_boom", "boom"); F = on_track(run, 0.0, 0.0); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), recoil=kick(u, a, .14)); crew_eyes(B, u, dict(scowl=.9, lid=.22), dict(scowl=.8, lid=.22)); gap = 11.0; sk = run + gap + 21.0 * (z - u); K = on_track(sk, 0.15, 0.0, turn=np.pi); road = put_kart(u, k, K, -sk, ground=ground(sk, m)); n = int(np.argmin(np.abs(u - z))); H = heading_at(DS); r_ = np.array([H[1], -H[0], 0.0]); P = road[n, :3].copy()
    karts[k] = splice(road, tumbling(u, k, after(u, z), P, road[n, 3], -H * 1.5 + r_ * .5 + [0, 0, 9.4], (9.0, 5.0, 2.0), road[n, 2], np.pi), u > z); i = int(np.argmin(np.abs(u - a))); M = T.at((0, 2.7, .30))[i]; w = u_of(u, a, z); q = M + np.outer(w, P + [0, 0, .5] - M); sh = obj(m, q, (-.05, 0, float(np.arctan2(-H[0], H[1]))), 1.5, (u >= a) & (u < z)); B.O["shell"] = sh; B.lamp("glow2", T.at((0, 3.0, .4)), 900.0 * kick(u, a, .10)); B.lamp("glow", P + [0, 0, 1.2], 4200.0 * kick(u, z, .28)); karts.update(duel_field(u, run)); armed(B, u, karts); e = ease(u_of(u, z, u[-1])); c = tp_arr(run - 5.6 + .8 * e, 1.75 - .7 * e, 2.95 - .45 * e); tgt = blend(tp_arr(run + 6.0, .1, 1.7), karts[k][:, :3] + np.outer(karts[k][:, 4], [0, 0, 1.0]) + [0, 0, .3], .62 * ease(u_of(u, z, z + .25))); p = make("f_boom", f, ta, karts, look(c, tgt, 23.0), [(a, .05, .15), (z, .10, .35)], preset=sunset(DS, 40, 12.0), bank=.06 - .10 * e, **B.props(), fill_light=np.full(m, .5)); p.M, p.P = M, P; return p


# ================================================================================================ everybody
def horde(u, run, spread=1.0, close=0.0):
    """The 23 behind the tank; those with a power in front."""
    who = [SAW, HORSE, FLY] + [k for k in LEFT if k not in (GUN, DRV, SAW, HORSE, FLY)]; out = {}; pl = {SAW: (8.2, -2.7), HORSE: (11.5, 2.4), FLY: (7.0, .2)}
    for i, k in enumerate(who):
        gap, lat = pl.get(k, (9.0 + 1.55 * (i - 3), (-.9, 3.6, -3.7, .9, -2.2, 2.1)[i % 6])); out[k] = drive(u, k, run - gap + close + .4 * np.sin(1.7 * u + i), spread * lat + weave(u, k, .3, .8), air=(2.7 + .2 * np.sin(3 * u) if k == FLY else 0.0))
    return out


def glare(B, u, karts, skip=(), k_=1.0):
    for i, k in enumerate(q for q in karts if q in HEADS and q not in (GUN, DRV) and q not in skip):
        B.eyes(k, gaze=(.25 * np.sin(2 * u + i), .1), lid=.18, scowl=k_, look=(.2 * np.sin(1.5 * u + i), 0))


def all_plan():
    """The tank, and behind it, from kerb to kerb, everybody."""
    f, ta, u = shot_frames("g_all"); m = len(u); B = Kitbag(m); s0, v = 4100.0, 21.0; run = s0 + v * u; e = ease(u / u[-1]); karts, T = tank_on(B, u, on_track(run, .25 * np.sin(1.3 * u), 0.0), dist=run, ground=ground(run, m), turret=.0); H = horde(u, run, close=2.6 * e); karts.update(H); crew_eyes(B, u, dict(lid=0, look=(.2 * np.sin(2 * u), 0)), dict()); glare(B, u, H); armed(B, u, karts); a = path(u / u[-1], [0, .45, 1.0], [-.55, .25, .10]); Rr = path(u / u[-1], [0, .5, 1.0], [6.4, 9.6, 8.4]); c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), path(u / u[-1], [0, .55, 1.0], [.70, 4.4, 2.2])); return make("g_all", f, ta, karts, look(c, tp_arr(run - 7.0, 0.0, 1.15), 22.0), [(k * .12, .010, .08) for k in range(30)], preset=sunset(s0, 150, 9.0), bank=.12 * np.sin(1.6 * u), **B.props())


def two_plan_():
    """Two faces, and everybody behind them."""
    f, ta, u = shot_frames("g_two"); m = len(u); B = Kitbag(m); s0, v = 4170.0, 20.0; run = s0 + v * u; F = on_track(run, 0.0, .006 * np.sin(40 * u)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m)); H = horde(u, run, close=.8); H[FLY] = drive(u, FLY, run - 10.5, 2.6, air=2.6 + .2 * np.sin(3 * u), pitch=-.10 * np.ones(m)); karts.update(H); glare(B, u, H); armed(B, u, karts); t = at_("g_two", EV_LINE("g3")) - .15; te = u[-1]
    crew_eyes(B, u, dict(gaze=(np.where(u < .45, -.9, 0.0), np.where(u < .45, 0.0, -.3)), look=(.9 * (1 - ease(u_of(u, .30, .75))), 0), lid=pilot.blink(u, [.5]), scowl=0.0, low=.1), dict(gaze=(0, .1), lid=.14 + .10 * u_of(u, t + .5, te), scowl=.1 + .7 * ease(u_of(u, t + .55, te)), look=(.10 * np.sin(1.5 * u), .03), low=.30)); c1, t1 = two_shot(T, F, "M", u_of(u, 0, t), 1); c2, t2 = two_shot(T, F, "H", u_of(u, t, te), -1); q = (u >= t)[:, None]; return make("g_two", f, ta, karts, look(np.where(q, c2, c1), np.where(q, t2, t1), np.where(u >= t, 50.0, 40.0)), preset=sunset(s0, 150, 9.0), bank=.04 * np.where(u >= t, -1, 1), **B.props(), fill_light=np.full(m, .9))


def leap_plan():
    """From every side at once, at the tank; the picture almost stops."""
    f, ta, u = shot_frames("g_leap"); m = len(u); B = Kitbag(m); s0, v = 4200.0, 19.0; run = s0 + v * u; t = au("g_leap", "leap"); F = on_track(run, 0.0, 0.0); turn = 2.6 * ease(u_of(u, .1, t)); karts, T = tank_on(B, u, F, dist=run, ground=ground(run, m), turret=turn); base = horde(u, run, close=2.8 * (1 - 0 * u)); who = [k for k in base if k != FLY]; w = u_of(u, t, t + .95)
    for i, k in enumerate(who):
        a = 2 * np.pi * (i * .382) + .4; r = 3.5 + 1.0 * (i % 4); px, py = r * np.cos(a), r * np.sin(a); gx = np.interp(u, [0, t], [0, 1]); r0 = base[k]; F0 = frame_of(r0); jump = i % 5 != 4 or k == SAW; s1, l1 = run + np.clip(py, -6.0, 5.5) - .8, np.clip(px, -4.7, 4.7); P0, P1 = F0.P, track_frame(s1, l1)[0]; q = ease(gx); P = P0 * (1 - q)[:, None] + P1 * q[:, None]; g = track_frame(run)[0][:, 2]; h = (1.5 + .75 * (i % 4)) * np.sin(np.pi * .62 * w) * jump; d = F.P - P; yw = np.arctan2(-d[:, 0], d[:, 1]); yb = r0[:, 3]; dy = (yw - yb + np.pi) % (2 * np.pi) - np.pi; r = r0.copy(); r[:, :2] = P[:, :2]; r[:, 2] = g; r[:, 3] = yb + dy * .75 * ease(u_of(u, t * .55, t + .1)); r[:, 4] = h; r[:, 5] = (.42 * (1 - 1.5 * w)) * (w > 0) * jump; r[:, 6] = .30 * np.sin(2.1 * i) * w * jump; karts[k] = r
    r = base[FLY]; q = ease(u_of(u, .2, t + .4)); P = track_frame(run - 7.0 + 5.2 * q, .2 - 1.0 * q)[0]; r[:, :2] = P[:, :2]; r[:, 4] = 2.7 + 1.9 * q; r[:, 5] = -.30 * q; karts[FLY] = r; glare(B, u, {k: 1 for k in who + [FLY]}); crew_eyes(B, u, dict(scowl=.9, lid=.12), dict(scowl=.8, lid=.2)); armed(B, u, karts, on=1.0); e = ease(u / u[-1]); a = -.65 + 1.0 * e; Rr = 8.6 - 1.6 * e; c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .75 + .9 * e); return make("g_leap", f, ta, karts, look(c, tp_arr(run - .4, 0.0, 1.5 + .5 * u_of(u, t, t + .6)), 21.0), [(t, .04, .3)] + [(k * .13, .009, .07) for k in range(14)], preset=sunset(s0, 150, 9.0), bank=.14 - .22 * e, **B.props(), fill_light=np.full(m, .5))


def standing():
    """All 46: [(kart, points or None)], the 25 by points, then the last one out first."""
    return [(p, POINTS[p]) for p in LEFT] + [(p, None) for p in sorted(OUT_AT, key=lambda p: -OUT_AT[p])]


# ======================================================================================== particles
WISP = dict(size=(.35, .7, 1.0, 2.0), life=(.7, 1.6), drag=2.0, grav=-.1, alpha=.95)
FLAMES = dict(size=(.12, .26, .03, .08), life=(.15, .42), drag=1.2, grav=-3.0, alpha=1.0)


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); at = lambda t: int(np.argmin(np.abs(p.t - t))); fwd = heading_at(4270.0); O = p.props["objects"]       # noqa: E731

    def ground_(P):
        return P * [1, 1, 0] + [0, 0, track_frame(4270.0)[0][0, 2] + .1]
    if n[0] == "p":
        return None                                            # dust in the lamps looked like snow
    if n not in ("d_cloud", "e_melt", "e_fall", "e_wheel", "e_look", "f_now", "f_vow"):
        for k in [q for q in p.karts if q not in (GUN, DRV, FLY)][:16]:
            out += _smoke(p, k, rng, t0, end, 40 if n == "r_go" else 10)
    if n in ("r_fire", "r_run", "c_pass", "d_rise", "d_climb", "d_cloud", "e_melt", "e_down", "g_all", "g_two", "g_leap", "f_bro") and "horse_r" in O:
        for c in "rl":                                                                  # fire off the mane and the hooves
            r = O[f"horse_{c}"]; v = np.gradient(r[:, :3], p.t, axis=0) if len(p.t) > 2 else np.zeros((len(p.t), 3))
            for i in np.flatnonzero(r[:, 7] > .5):
                out.append(fx.spawn(rng, rng.poisson(1.6), r[i, :3] + [0, 0, 1.45], v[i] * .75 + [0, 0, 1.2], p.t[i], (.15, .40), (.10, .20, .03, .06), "flame", drag=1.0, grav=-3.0, alpha=1.0, spread=.35, vspread=(.6, .6, .8))); out.append(fx.spawn(rng, rng.poisson(1.8), r[i, :3] + [0, 0, .15], v[i] * .35 + [0, 0, .8], p.t[i], (.20, .55), (.10, .20, .03, .06), "flame", drag=1.5, grav=-2.0, alpha=1.0, spread=.45, vspread=(.8, .8, .8)))
    if "saw_r" in O and SAW in p.karts and n in ("r_saw", "r_cut", "g_all", "g_leap"):
        F = frame_of(p.karts[SAW])
        for c in "rl":
            w = F.at(O[f"saw_{c}"][:, :3])
            for i in np.flatnonzero(O[f"saw_{c}"][:, 7] > .5)[::3]:
                out.append(fx.spawn(rng, 2, w[i], fx.kart_velocity(p.karts[SAW], i) * .8 - fwd * 3 + [0, 0, 2.0], p.t[i], (.12, .35), (.01,) * 4, "spark", drag=1.0, grav=9.0, alpha=1.0, spread=.35, vspread=(2.5, 2.5, 2.5)))
    if n == "r_go":
        for k in (DRV, GUN, SP, SQ):
            out += _nitro(p, k, rng, t0, end, .5)
    elif n == "r_saw":
        for t in (A("arms"), A("arms") + .75):
            q, v = _at(p, SAW, t, (0, -.6, .9)); out += [_burst(rng, q, v, t, 90, "spark", (3, 10), **SPARK), _burst(rng, q, v, t, 30, "gold", (2, 7), **CHIP), _burst(rng, q, v * .8, t, 18, "smoke", (1, 4), (.2, .4, .7, 1.3), (.5, 1.1), drag=2.0, grav=-.5, alpha=.8)]
    elif n == "r_cut":
        for i, k in enumerate(G["saws"]):
            t = A("slice", i); q, v = _at(p, k, t); out += explosion(rng, q, v * .5, t, 1.1) + [_burst(rng, q, v * .9, t, 160, "spark", (4, 14), **SPARK), _burst(rng, q, v * .6, t, 40, "gold", (3, 10), **CHIP), _trail(p, k, (0, 0, .2), rng, 90, "smoke", t, end, size=(.12, .2, .5, 1.0), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    elif n == "r_fire":
        t = A("ignite")
        for tt in np.arange(t0 + .4, t + .5, 1 / 60):
            k = min((tt - t0) / max(t - t0, .1), 1.2); i = at(tt); q, v = _at(p, HORSE, tt, (0, 3.0, 0)); out.append(fx.spawn(rng, int(5 + 9 * k), ground_(q), v * .85 + [0, 0, 2.5 + 3 * k], tt, (.25, .6), (.16, .34, .05, .1), "flame", drag=1.0, grav=-2.0, alpha=1.0, spread=.8, vspread=(.6, .6, 1.5)))
        q, v = _at(p, HORSE, t, (0, 3.0, .4)); out += explosion(rng, q, v * .8, t, 1.6)
    elif n == "r_run":
        for i, k in enumerate(G["horses"]):
            t = A("trample", i); q, v = _at(p, k, t); out += explosion(rng, q, v * .6, t, 1.2) + [_burst(rng, q, v * .6, t, 40, "gravel", (3, 10), **ROCK), _trail(p, k, (0, 0, .2), rng, 130, "flame", t, end, size=(.14, .26, .04, .08), life=(.15, .4), drag=1.4, grav=0, alpha=1.0), _trail(p, k, (0, 0, .2), rng, 70, "smoke", t, end, size=(.12, .2, .5, 1.0), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    elif n == "r_lift":
        t = A("lift"); q, v = _at(p, FLY, t, (0, 0, 0))
        for tt in np.arange(t - .1, end, 1 / 60):
            q, v = _at(p, FLY, tt, (0, 0, 0)); a = rng.uniform(0, 6.28); w = np.exp(-(tt - t) / 1.2); out.append(fx.spawn(rng, int(1 + 7 * w), ground_(q), v * .5 + [6 * np.cos(a), 6 * np.sin(a), .3], tt, (.4, .9), (.15, .3, .6, 1.2), "dust", drag=2.6, grav=.1, alpha=.8, spread=.5, vspread=(1, 1, .2)))
    elif n == "r_gun":
        F = frame_of(p.karts[FLY]); mouth = F.at((0, 2.0, .80)); tg = tp_arr(p.run + 11.5, p.aim, .25); vel = np.gradient(mouth, p.t, axis=0)
        for i in np.flatnonzero(p.fire)[::1]:
            d = tg[i] - mouth[i] + rng.normal(0, .35, 3) * [1, 1, .1]; L = np.linalg.norm(d); d = d / L; out.append(fx.spawn(rng, 2, mouth[i] + d * rng.uniform(0, 2), vel[i] + d * 70.0, p.t[i], (L / 70.0,) * 2, (.05, .07, .05, .07), "gold", drag=.001, grav=0, alpha=1.0, spread=.02)); out.append(fx.spawn(rng, 1, F.at((.3, .6, .8))[i], vel[i] + F.R[i, :, 0] * 3 + [0, 0, 2.0], p.t[i], (.5, .9), (.035, .045, .03, .04), "gold", drag=.3, grav=9.8, alpha=1.0, vspread=(.5, .5, .5)))
            if i % 2 == 0:
                out += [_burst(rng, tg[i], vel[i] * .2, p.t[i] + L / 70.0, 5, "spark", (2, 8), **SPARK), _burst(rng, tg[i], [0, 0, 1.0], p.t[i] + L / 70.0, 2, "dust", (1, 3), (.12, .2, .5, .9), (.3, .7), drag=2.0, alpha=.8)]
        for i, k in enumerate(G["minigun"]):
            t = A("strafe", i); q, v = _at(p, k, t); out += explosion(rng, q, v * .5, t, 1.8) + [_trail(p, k, (0, 0, .2), rng, 120, "smoke", t, end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    elif n == "r_tank":
        for i in range(3):
            t = A("clack", i); q, v = _at(p, DRV, t); out += [_burst(rng, q + [0, 0, .5 * i], v, t, 110, "spark", (4, 12), **SPARK), _burst(rng, q, v * .9, t, 34, "gold", (3, 9), **CHIP), _burst(rng, ground_(q), v * .6, t, 26, "dust", (3, 7), **PUFF)]
    elif n == "c_pass":
        t = A("pass"); out += _nitro(p, SP, rng, t - 1.0, end, 1.0) + [_trail(p, SP, (sx, -.5, .04), rng, 70, "spark", t - .5, t + .6, size=(.01,) * 4, life=(.15, .4), drag=.8, grav=9.8, alpha=1.0) for sx in (-.5, .5)] + _nitro(p, SQ, rng, t, end, .5)
    elif n == "c_two":
        t = A("two"); out += _smoke(p, 37, rng, t - .2, t + .3, 200) + [_trail(p, 37, (.5, .0, .03), rng, 160, "spark", t, t + 1.9, size=(.01,) * 4, life=(.15, .45), drag=.8, grav=9.8, alpha=1.0)]; q, v = _at(p, 37, min(t + 2.0, end), (0, 0, 0)); out.append(_burst(rng, q, v * .8, min(t + 2.0, end), 60, "spark", (3, 9), **SPARK))
    elif n == "d_rise":
        t = A("rise")
        for i in range(15):
            tt = t + .10 * i
            if tt < end:
                for sg in (-1, 1):
                    q = tp_arr(RS + DL * i, sg * 5.2, .3)[0]; out += [_burst(rng, q, [0, 0, 1.0], tt, 26, "dust", (2, 6), **PUFF), _burst(rng, q, [0, 0, 2.0], tt, 30, "spark", (3, 10), **SPARK), _burst(rng, q, [0, 0, 2.0], tt, 14, "gravel", (3, 8), **ROCK)]
    elif n == "d_cloud":
        t = A("out_of")
        for k in [q for q in p.karts if q != GUN]:
            F = frame_of(p.karts[k]); z = F.P[:, 2] - track_frame(4270.0)[0][0, 2] - UP; x = np.flatnonzero((z > -.4) & (np.gradient(z) > 0))
            if len(x) and x[0] > 0:
                i = x[0]; v = fx.kart_velocity(p.karts[k], i); c = 3 if k == DRV else 1; out += [_burst(rng, F.P[i], v * .35 + [0, 0, 3.0], p.t[i], 26 * c, "milk", (1.5, 6), **WISP)]
    if n in ("e_melt", "e_fall", "e_wheel"):
        for i in range(NSEG):
            r = O.get(f"cr{i}")
            if r is None:
                continue
            q = np.flatnonzero(np.abs(np.gradient(r[:, 2])) > 2e-3) if len(r) > 2 else []; z0 = r[0, 2]; q = np.flatnonzero(r[:, 2] < z0 - .15)
            if len(q) and q[0] > 0:
                t = p.t[q[0]]
                for lat in (-4.5, -2.2, 0, 2.2, 4.5):
                    a = r[0, :3] + np.array([fwd[1], -fwd[0], 0]) * lat; out += [_burst(rng, a, [0, 0, .8], t, 5, "milk", (.8, 3.5), **WISP), _burst(rng, a, [0, 0, -1.0], t + .15, 4, "snow", (.5, 3), (.10, .2, .03, .06), (.6, 1.4), drag=1.0, grav=2.0, alpha=1.0)]
    if n == "e_fall":
        for i, k in enumerate(G["clouds"]):
            t = A("fall", i); q, v = _at(p, k, t, (0, -.4, 0)); out += [_burst(rng, q, v * .4 + [0, 0, 2.0], t, 40, "milk", (1.5, 6), **WISP), _trail(p, k, (0, 0, 0), rng, 60, "milk", t, end, size=(.2, .4, .7, 1.3), life=(.5, 1.0), drag=1.6, grav=-.2, alpha=.9)]
    elif n == "e_wheel":
        t = A("wheel"); out += [_trail(p, LAST, (sx, -.6, .02), rng, 110, "milk", t - .5, t + .5, size=(.10, .2, .4, .8), life=(.3, .7), drag=1.4, grav=-.2, alpha=.95) for sx in (-.5, .5)] + _nitro(p, LAST, rng, t + .1, end, 1.0)
    elif n == "f_ram":
        a, z = A("ram", 0), A("crush"); k = G["tank"][0]
        for t, c in ((a, 1.0), (z, 1.6)):
            q, v = _at(p, k, t, (.6, 0, .4)); out += [_burst(rng, q, v * .8, t, int(140 * c), "spark", (4, 13), **SPARK), _burst(rng, q, v * .7, t, 40, "gold", (3, 9), **CHIP)]
        out += explosion(rng, _at(p, k, z)[0], _at(p, k, z)[1] * .5, z, 1.5) + [_trail(p, k, (.7, y, .3), rng, 150, "spark", a, a + .5, size=(.01,) * 4, life=(.15, .4), drag=.8, grav=9.8, alpha=1.0) for y in (-.4, .4)]
    elif n == "f_bat":
        k = G["tank"][1]; z = A("bat"); q, v = _at(p, k, z - .02); out += explosion(rng, q, v * .8, z, .9) + [_burst(rng, q, v, z, 220, "spark", (5, 16), **SPARK), _burst(rng, q, v, z, 60, "gold", (4, 12), **CHIP), _trail(p, k, (0, 0, .2), rng, 240, "smoke", z, end, size=(.15, .25, .7, 1.4), life=(.5, 1.2), drag=1.4, grav=-.3, alpha=.85)]; out += _smoke(p, k, rng, A("jump") - .2, A("jump"), 200)
    elif n in ("f_tip", "f_lean"):
        t = A("wedge") if n == "f_tip" else t0
        for k in G["tank"][2:4]:
            q, v = _at(p, k, t, (0, .9, .2)); out += ([_burst(rng, q, v, t, 100, "spark", (3, 11), **SPARK)] if n == "f_tip" else []) + [_trail(p, k, (sx, -.6, .05), rng, 130, "smoke", t, end, size=(.12, .2, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.35, alpha=.8) for sx in (-.5, .5)] + [_trail(p, k, (0, .95, .15), rng, 90, "spark", t, end, size=(.01,) * 4, life=(.15, .4), drag=.8, grav=9.8, alpha=1.0)]
        r = O["tread_r"]
        for i in range(at(t), len(p.t), 2):
            out.append(fx.spawn(rng, 5, ground_(r[i, :3] + np.array([fwd[1], -fwd[0], 0]) * 1.3 - fwd * 1.2), fwd * 6 + [0, 0, 1.5], p.t[i], (.2, .5), (.01,) * 4, "spark", drag=.8, grav=9.8, alpha=1.0, spread=.2, vspread=(2.0, 2.0, 1.5)))
    elif n == "f_slam":
        for i, k in enumerate(G["tank"][2:4]):
            z = A("slam") + .12 * i; q, v = _at(p, k, z); out += explosion(rng, q, v * .2, z, 1.4) + [_burst(rng, q, v * .4, z, 40, "gravel", (3, 10), **ROCK), _burst(rng, ground_(q), v * .3, z, 40, "dust", (4, 10), **PUFF), _burst(rng, q, v * .5, z, 50, "gold", (3, 10), **CHIP)]
    elif n == "f_boom":
        a, z = A("fire"), A("boom"); k = G["tank"][4]; out += [_burst(rng, p.M, fwd * 14, a, 60, "flame", (1, 6), (.22, .44, .06, .14), (.10, .32), drag=3.0, grav=0, alpha=1.0), _burst(rng, p.M, fwd * 12, a, 6, "smoke", (1, 4), (.2, .4, .6, .9), (.15, .35), drag=2.0, grav=-.4, alpha=.6), _burst(rng, p.M, fwd * 16, a, 60, "spark", (3, 9), **SPARK)] + explosion(rng, p.P + [0, 0, .4], fwd * 3, z, 1.7) + [_burst(rng, p.P, [0, 0, 1], z, 60, "gravel", (4, 12), **ROCK), _trail(p, k, (0, 0, .2), rng, 200, "smoke", z, end, size=(.15, .25, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8), _trail(p, k, (0, 0, .2), rng, 160, "flame", z, end, size=(.14, .26, .04, .08), life=(.15, .4), drag=1.4, grav=0, alpha=1.0)]
    elif n in ("g_all", "g_leap"):
        for k in (SP, SQ, 11, 27, 14):
            out += _nitro(p, k, rng, t0, end, .5)
    return fx.Particles.concat(out) if out else None


PLANS = {"p_eyes": eyes_plan, "p_ring": ring_plan, "p_plan": plan_plan, "p_shh": shh_plan, "p_walk": walk_plan, "p_stare": stare_plan, "r_go": go_plan, "r_side": side_plan, "r_saw": saw_plan, "r_cut": cut_plan, "r_fire": fire_plan, "r_run": run_plan, "r_lift": lift_plan, "r_gun": gun_plan, "r_tank": tank_plan, "c_pass": pass_plan, "c_two": two_plan, "d_rise": rise_plan, "d_climb": climb_plan, "d_cloud": cloud_plan, "e_melt": melt_plan,
         "e_fall": fall_plan, "e_wheel": wheel_plan, "e_down": down_plan, "e_look": look_plan, "f_now": now_plan, "f_bro": bro_plan, "f_ram": ram_plan, "f_bat": bat_plan, "f_tip": tip_plan, "f_lean": lean_plan, "f_slam": slam_plan, "f_duel": duel_plan, "f_vow": vow_plan, "f_boom": boom_plan, "g_all": all_plan, "g_two": two_plan_, "g_leap": leap_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
