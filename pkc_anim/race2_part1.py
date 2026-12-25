"""Plans of the reel "Race 2, part 1" (config/race2_part1.yaml): Christmas night, 50 karts, 25 eliminations.

Santa takes five karts for toys; two brothers with a boost each become a tank and shoot ten; three leave the road, one
stops for an emergency, one is pushed; a T-Rex steps on three and eats two. Clock and helpers as in race1_part2.
"""
from __future__ import annotations
import json
import math
import os

import numpy as np

from pkc_anim import fx
from pkc_anim.formation import COM, _at, _burst, _trail, bounce, drive, everywhere, gravel_path, heading_at, hump, idle, integrate, kart_point, look, look_around, obj, rows_at, tp_arr, weave
from pkc_anim.motion import ease, impact_shake, yaw_from_heading
from pkc_anim.race1 import SPARK, _column, _nitro, _smoke, blend, explosion, splice, tumbling, xyz
from pkc_anim.race1_part2 import _yaml, path
from pkc_anim.shots import FPS, LAP, ROOT, Plan, frames_of, sun_rel, track_frame
from pkc_anim.story import static_rows, tp, u_of
from pkc_look import garage

GUNNER, DRIVER = 1, 2
SANTA = (14, 44, 38, 40, 33)
SHOTS_FIRED = ((24, 47, 49, 42), (46, 21, 16), (26, 18, 30))
OFF, POOP, PUSHED, PUSHER = (5, 43, 48), 4, 50, 36
STOMP, JAWS = (19, 39, 41), (29, 25)
YOU = 12                                 # whose seat the viewer sits in at the start
N = 50


# ------------------------------------------------------------------------------------------- config
def load_cfg():
    cfg = _yaml("config/race2_part1.yaml", {}); gp = os.path.join(ROOT, cfg["grid"])
    if os.path.exists(gp):
        cfg["drivers"] = garage.use(cfg["grid"])
    else:                                                 # a fresh clone, tests: example names, plain karts
        cols = ("red", "blue", "yellow", "green", "orange", "purple", "cyan", "pink")
        cfg["drivers"] = garage.use({"drivers": [dict(kart=i, name=f"example-{i}", color=cols[i % 8]) for i in range(1, N + 1)]})
    nick = _yaml(cfg["nicknames"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, N + 1)}
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["text"] = ln["text"].format(**names)
        if ln.get("caption"):
            ln["caption"] = ln["caption"].format(**{k: n.upper() for k, n in names.items()})
        ln["path"] = os.path.join(d, ln.get("piece", ln["id"]) + ".wav")
    cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
    return cfg


CFG = load_cfg()
EV, OUT_AT, DRIVERS = CFG["events"], CFG["out_at"], CFG["drivers"]
LEFT = [k for k in sorted(DRIVERS) if k not in OUT_AT]
SHOT = {s["name"]: s for s in CFG["shots"]}
FREEZES = sorted(tuple(EV[k]) for k, c in CFG["cards"].items() if not c.get("live"))
CLOCK = [(a, b, 0.0) for a, b in FREEZES] + [tuple(x) for x in CFG["slow"]]
PAIRS = (3.0, 5.0, 7.0)                                                 # m from the sleigh to each pair of reindeer; the leader is alone
TEAM = ((-.55, 3.0), (.55, 3.0), (-.55, 5.0), (.55, 5.0), (0.0, 7.0))
HEX = {p: garage.ENTRIES[DRIVERS[p][1]]["hex"] for p in DRIVERS}
PROPS = {"deco_grid": ("decorations", LAP - 168.0, LAP + 96.0, 1), "deco_back": ("decorations", 4056.0, 4452.0, 2, False), "deco_trap": ("decorations", 4640.0, 4736.0, 3, False),
         "sleigh": ("sleigh",), "reins": ("reins", PAIRS), "sack": ("sack",), "santa": ("santa_body",), "santa_head": ("santa_head",),
         "arm_ru": ("santa_arm", "upper"), "arm_rf": ("santa_arm", "fore"), "arm_lu": ("santa_arm", "upper"), "arm_lf": ("santa_arm", "fore"), **{f"deer{i}": ("reindeer", i == 4) for i in range(5)},
         "hull": ("tank_hull",), "tread_l": ("tread", -1), "tread_r": ("tread", 1), "cannon": ("cannon",), "bauble": ("bauble",),
         "wc": ("toilet",), "wc_door": ("toilet_door",), **{f"run{k}": ("runner", k, HEX[POOP]) for k in range(8)},
         "rex": ("trex",), "rex_hat": ("rex_hat",), "bigtree": ("xmas_tree",), "spat": ("part", JAWS[0], "wheel_RL")}

# the night: a violet horizon, a big moon; the grade lifts it until a phone in daylight can read it
SKY = {"stops": [[-5, "#7A66B0"], [0, "#A070A8"], [3, "#7A66B0"], [8, "#4E489A"], [16, "#2E3078"], [30, "#1C2058"], [55, "#141844"], [90, "#0B1030"]],
       "stops_away": [[-5, "#3E3F92"], [0, "#5A5AA8"], [3, "#4A4A9C"], [8, "#343684"], [16, "#24286C"], [30, "#161A45"], [55, "#10143A"], [90, "#0B1030"]],
       "sun_glow": {"color": "#7A78C8", "sigma_deg": 13.0, "strength": 0.55}, "sun_disc": {"color": "#FFF4DC", "radius_deg": 4.2, "halo": "#D0D0F0", "halo_deg": 5.0}}
NIGHT = {"sky": SKY, "grade": {"exposure_ev": 0.95, "saturation": 1.32, "shadow_tint": [0.004, -0.045], "highlight_tint": [0.0, 0.0]}, "fog": {"max": 0.66, "start_m": 34.0, "scale_m": 330.0}}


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
    f, t = f[keep], t[keep]; ta = act(t); new = np.concatenate([[True], np.diff(ta) > 1e-6]); f, ta = f[new], ta[new]
    return f, ta, ta - act(SHOT[name]["t0"])


def au(name, ev, k=None):
    e = EV[ev] if k is None else EV[ev][k]
    return float(act(e) - act(SHOT[name]["t0"]))


def moon(s, side, el=24.0, strength=4.2, ambient=1.05):
    """The moon relative to the direction of travel: side 0 = straight ahead, 180 = behind."""
    return ("night", el, sun_rel(heading_at(s), side, 0)[1], strength, ambient)


def make(name, f, ta, karts, cam, shakes=(), vis=None, preset=None, sky=None, fill=1.2, **props):
    props["fill_light"] = np.full(len(f), fill)
    rot = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name))); lo = {**NIGHT, "sky": {**SKY, **(sky or {})}}
    return Plan(name, f, ta, karts, everywhere(karts, vis), cam, rot, preset=preset, props=props, look_overrides=lo)


def line(p, h, along, r, side, up):
    """Points from p: metres along h, along r and up, each per frame."""
    return np.asarray(p, float) + np.outer(along, h) + np.outer(side, r) + np.outer(up, [0, 0, 1.0])


# ----------------------------------------------------------------------------------------- frames of reference
def rot(rx, ry, rz):
    """Rz Ry Rx for arrays: (m, 3, 3), Blender's XYZ Euler order."""
    rx, ry, rz = np.broadcast_arrays(*(np.atleast_1d(np.asarray(a, float)) for a in (rx, ry, rz))); z, o = np.zeros_like(rx), np.ones_like(rx)
    M = lambda *r: np.stack([np.stack(q, -1) for q in r], -2)                                    # noqa: E731
    X = M((o, z, z), (z, np.cos(rx), -np.sin(rx)), (z, np.sin(rx), np.cos(rx))); Y = M((np.cos(ry), z, np.sin(ry)), (z, o, z), (-np.sin(ry), z, np.cos(ry)))
    return M((np.cos(rz), -np.sin(rz), z), (np.sin(rz), np.cos(rz), z), (z, z, o)) @ Y @ X


def euler(R):
    return np.arctan2(R[:, 2, 1], R[:, 2, 2]), -np.arcsin(np.clip(R[:, 2, 0], -1, 1)), np.unwrap(np.arctan2(R[:, 1, 0], R[:, 0, 0]))


class Frame:
    """A moving frame: origin (m, 3) and rotation (m, 3, 3)."""

    def __init__(self, P, R, scale=1.0):
        self.P, self.R, self.k = np.asarray(P, float), R, scale

    def at(self, p):
        return self.P + self.k * np.einsum("mij,mj->mi", self.R, np.broadcast_to(np.asarray(p, float), self.P.shape))

    def put(self, p=(0, 0, 0), r=(0, 0, 0), scale=1.0, vis=True):
        return obj(len(self.P), self.at(p), euler(self.R @ rot(*r)), self.k * np.asarray(scale, float), vis)


def aim(d):
    """Rotations that turn +Z onto the directions d (m, 3), +X kept level."""
    d = d / np.linalg.norm(d, axis=1, keepdims=True); x = np.cross(np.broadcast_to([0.0, 1.0, 0.02], d.shape), d); x /= np.linalg.norm(x, axis=1, keepdims=True)
    return np.stack([x, np.cross(d, x), d], 2)


def on_track(s, lat, up, pitch=0.0, roll=0.0, turn=0.0):
    """pitch + = nose up, roll + = right side down, turn + = to the left."""
    s = np.atleast_1d(np.asarray(s, float)); P, H, _ = track_frame(s, lat, up)
    return Frame(P, rot(pitch, roll, np.unwrap(yaw_from_heading(H[:, 0], H[:, 1])) + turn))


L1, L2 = .33, .32


def santa_team(F, u, gallop=2.1, right=None, left=None, head=(0.0, 0.0), fill=0.0, bump=0.0, noses=True):
    """Sleigh, reindeer, sack and Santa in the frame F of the sleigh. right, left: hand targets in that frame (default: on
    the reins). head: (yaw + left, pitch + down). fill 0..1 swells the sack; bump is a quick squash."""
    m = len(u); full = lambda p: np.broadcast_to(np.asarray(p, float), (m, 3)).copy(); O, S = {}, {}                 # noqa: E731
    O["sleigh"], O["reins"] = F.put(), F.put()
    fat = 1 + .16 * np.asarray(fill); sq = np.asarray(bump); O["sack"] = F.put((0, -.80, .30)); scale = {"sack": np.stack([np.broadcast_to(a, (m,)) for a in (fat + .22 * sq, fat + .22 * sq, 1 + .10 * np.asarray(fill) - .20 * sq)], 1)}
    for i, (x, y) in enumerate(TEAM):
        ph = gallop * u + .37 * i; O[f"deer{i}"] = F.put(np.stack([x + 0 * u, y + .05 * np.sin(2 * np.pi * ph), -.42 + .09 * np.sin(2 * np.pi * ph + .8)], 1), (.05 * np.sin(2 * np.pi * ph), 0, 0)); S[f"deer{i}"] = ph[:, None]
    seat = np.array([0, .02, .53]); sway = .035 * np.sin(2 * np.pi * gallop * .5 * u); O["santa"] = F.put(seat, (0, sway, 0))
    O["santa_head"] = F.put(seat + [0, 0, .92], (-np.asarray(head[1], float) + 0 * u, sway, np.asarray(head[0], float) + 0 * u))
    for side, tgt, k in ((1, right, "r"), (-1, left, "l")):
        sh = full(seat + [.29 * side, .02, .78]); h = full((.22 * side, .62, 1.12)) if tgt is None else full(tgt); d = h - sh; D = np.linalg.norm(d, axis=1); d /= D[:, None]; D = np.clip(D, .12, L1 + L2 - .005)
        x = (D * D + L1 * L1 - L2 * L2) / (2 * D); pole = full((.75 * side, -.15, -.65)); pole -= d * (pole * d).sum(1)[:, None]; pole /= np.linalg.norm(pole, axis=1, keepdims=True)
        el = sh + d * x[:, None] + pole * np.sqrt(np.maximum(L1 * L1 - x * x, 0))[:, None]; ha = sh + d * D[:, None]
        for part, a, b in (("u", sh, el), ("f", el, ha)):
            O[f"arm_{k}{part}"] = obj(m, F.at(a), euler(F.R @ aim(b - a)), F.k)
    return O, S, scale


# ------------------------------------------------------------------------------------------------ the tank
def tank(u, s, lat=0.0, k=1.0, turret=0.0, recoil=0.0, treads=0.0, lift=0.0, drop=0.0):
    """The driver's and the gunner's karts inside the tank. k: 0 two karts .. 1 finished tank (hull grows); treads: m the tracks are still
    away to the side; lift: extra height of the gunner's kart; drop: extra height of the cannon."""
    m = len(u); F = on_track(np.broadcast_to(s, (m,)), lat, 0.0, 0.10 * np.asarray(recoil)); yaw = euler(F.R)[2]; on = np.asarray(k) > .02; full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy()      # noqa: E731
    tw, rc, tr = full(turret), full(recoil), full(treads); O = {"hull": F.put((0, 0, 0), vis=on)}
    scale = {"hull": np.stack([np.ones(m), np.ones(m), np.maximum(full(k), .02)], 1)}
    for side, n in ((-1, "tread_l"), (1, "tread_r")):
        O[n] = F.put(np.stack([side * tr, 0 * u, 0 * u], 1), vis=on)
    T = Frame(F.at((0, -.95, 1.58)), F.R @ rot(np.zeros(m), np.zeros(m), tw)); O["cannon"] = T.put(np.stack([0 * u, -.42 * rc, full(drop)], 1), vis=on)
    dist = full(s); rows = lambda pid, P, y: rows_at(u, pid, P, y, dist, buzz=False)                      # noqa: E731
    a = F.at((0, .45, 0)); mk = rows(DRIVER, a, yaw); mk[:, 4] = .33 * full(k); b = T.at(np.stack([0 * u, .25 - .30 * rc, 0 * u], 1)); g = track_frame(dist)[0][:, 2]
    hk = rows(GUNNER, np.column_stack([b[:, :2], g]), yaw + tw); hk[:, 4] = b[:, 2] - g + .24 + full(lift)
    return {DRIVER: mk, GUNNER: hk}, O, {"tread_l": dist[:, None], "tread_r": dist[:, None]}, scale, T


ALL_WHEELS = ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR")


def no_wheels(m, on=True):
    return {p: {w: np.broadcast_to(on, (m,)) for w in ALL_WHEELS} for p in (GUNNER, DRIVER)}


# ------------------------------------------------------------------------------------------------ the T-Rex
_REX = {}
REX_SCALE, STRIDE = 0.80, 12.6            # m per unit of the table; m walked per turn of the walk


def rex_table():
    if not _REX:
        from pkc_anim.creatures import trex_verts
        d = np.load(os.path.join(ROOT, "data/creatures/trex.npz")); _REX.update({k: d[k] for k in ("mouth", "foot_l", "foot_r", "head")}); tab = d["v"].astype(np.float32); _REX["f"] = lambda p: trex_verts(tab, p)
        _REX["rest"] = _REX["f"]((0, 1, 0))[_REX["head"]].astype(float)
    return _REX


def rex(u, s, lat, phase, pitch, jaw, turn=0.0):
    """Object, shape, and where its mouth, feet and hat are. pitch level 0 roar .. 1 normal .. 5 snout on the road."""
    d = rex_table(); m = len(u); full = lambda a: np.broadcast_to(np.asarray(a, float), (m,)).copy()              # noqa: E731
    F = on_track(full(s), lat, 0.0, turn=turn); F.k = REX_SCALE; par = np.stack([full(phase), full(pitch), full(jaw)], 1); V = [d["f"](p) for p in par]
    mouth = np.array([v[d["mouth"]].mean(0) for v in V]); feet = {k: np.array([v[d["foot_" + k]].mean(0) for v in V]) * [1, 1, 0] for k in "lr"}
    H = []; c0 = d["rest"].mean(0); top = np.array([0, 7.9, 14.4]) - c0
    for v in V:                                                      # the turn of the skull, by least squares: the hat and the prey follow it
        w = v[d["head"]].astype(float); U, _, W = np.linalg.svd((d["rest"] - c0).T @ (w - w.mean(0))); R = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ W))]) @ W).T; H.append((R, w.mean(0) + R @ top))
    HR = F.R @ np.array([h[0] for h in H]); O = {"rex": F.put(), "rex_hat": obj(m, F.at(np.array([h[1] for h in H])), euler(HR @ rot(np.full(m, .30), .12, 0.0)), REX_SCALE * 1.75)}
    return O, {"rex": par}, F.at(mouth), {k: F.at(p) for k, p in feet.items()}, HR


def deco(m, *names):
    return {f"deco_{n}": obj(m, np.zeros((m, 3))) for n in names}


def pack(u, run, who, v=0.22, hz=0.6):
    return {pid: drive(u, pid, run - gap + .5 * np.sin(1.3 * u + pid), lat + weave(u, pid, v, hz)) for pid, gap, lat in who}


# ============================================================================================ start
ORDER = [3, 12, 6, 36, 13, 2, 1, 29, 7, 20, 22, 25, 17, 27, 31, 32, 9, 34, 10, 35, 11, 37, 15, 45, 23, 28, 8] + [k for k in range(1, N + 1) if k in OUT_AT and k not in JAWS]


def slot(i):
    row, col = divmod(i, 2)
    return LAP - 12.0 - row * 5.0 - col * 2.5, 2.3 if col == 0 else -2.3


def fly_plan():
    """Down between the two columns of the grid, past fifty drivers, under a moon that a sleigh is crossing."""
    f, ta, u = shot_frames("g_fly"); m = len(u); karts = {}
    for i, pid in enumerate(ORDER):
        s, lat = slot(i); r = static_rows(m, tp(s, lat), float(yaw_from_heading(*heading_at(s)[:2]))); r[:, 4] = 2.5 * idle(ta, pid); karts[pid] = r
    x = u / u[-1]; e = .30 * x + .70 * ease(x); s_c = LAP - 4.0 - 116.0 * e; bank = np.sin(2 * np.pi * 1.0 * x)
    c = tp_arr(s_c, 1.15 * np.sin(2 * np.pi * .95 * x) * (1 - x), 2.5 - 1.55 * ease(u_of(x, 0, .30)) + .9 * ease(u_of(x, .82, 1))); tgt = tp_arr(s_c - 11.0, .35 * bank, 1.9 - 1.15 * ease(u_of(x, 0, .35)))
    F = on_track(LAP - 150.0 + 0 * u, -22.0 + 17.0 * u, 27.0 + 3.0 * u, .16, 0, -np.pi / 2); F.k = 1.6; O, S, sc = santa_team(F, u)
    p = make("g_fly", f, ta, karts, look(c, tgt, 23.0), preset=moon(LAP - 60, 180 + 3, 13.0, 3.6, 1.25), sky={"sun_disc": {"color": "#FFF4DC", "radius_deg": 6.5, "halo": "#D0D0F0", "halo_deg": 7.4}},
             objects={**deco(m, "grid"), **O}, shape=S, object_scale=sc, helmet_yaw={q: look_around(ta, q, .5) for q in karts})
    p.cam_rot[:, 2] += .16 * bank * (1 - x)
    return p


def pov_plan():
    """The viewer's own seat. Lights out, and everybody moves at once."""
    f, ta, u = shot_frames("g_pov"); m = len(u); ug = au("g_pov", "go"); karts = {}; mine = ORDER.index(YOU)
    order = ORDER.copy(); j = 14; order[mine], order[j] = order[j], order[mine]                                     # row 8: a wall of karts in front
    for i, pid in enumerate(order):
        s, lat = slot(i); rng = np.random.default_rng(pid); lag = 0.0 if pid == YOU else rng.uniform(-.02, .16); tau = np.clip(u - ug - lag, 0, None); a = 9.5 if pid == YOU else rng.uniform(6.8, 9.2) - .06 * max(j - i, 0)
        d = .5 * a * tau ** 2; w = ease(np.clip(tau / 1.3, 0, 1)); side = .55 * np.sin(2.6 * tau + pid) * w
        if pid == YOU:
            side = (.0 - lat) * ease(np.clip((tau - .35) / 1.0, 0, 1)) + .22 * np.sin(5 * tau) * w
        rev = ease(u_of(u, .2, ug)) * (u < ug); karts[pid] = drive(u, pid, s + d, lat + side, pitch=.10 * np.exp(-tau / .35) * (tau > 0), air=.010 * rev * np.abs(np.sin(2 * np.pi * 15 * u + pid)))
    # two of them close in on the viewer and bang
    for pid, sg in ((order[j - 1], 1), (order[j + 1], -1)):
        i = order.index(pid); s, lat = slot(i); tau = np.clip(u - ug, 0, None); d = karts[YOU]
        run = np.interp(u, u, slot(j)[0] + .5 * 9.5 * tau ** 2); w = ease(np.clip((tau - .25) / .7, 0, 1)); s2 = (s + .5 * 9.0 * tau ** 2) * (1 - w) + (run + .9 * sg + .7) * w
        lat2 = lat * (1 - w) + (sg * 1.55 + .18 * np.abs(np.sin(2 * np.pi * 1.6 * tau)) * sg) * w; karts[pid] = drive(u, pid, s2, lat2)
    cl = np.broadcast_to(np.array([0.0, -.10, 1.16]), (m, 3)).copy(); tl = np.broadcast_to(np.array([0.0, 6.0, .72]), (m, 3)).copy(); g = np.clip(u - ug, 0, None)
    tl[:, 0] += 1.6 * np.sin(1.9 * u) * (u < ug) + .9 * np.sin(3.1 * g); cl[:, 1] -= .10 * np.exp(-g / .3) * (g > 0)
    p = make("g_pov", f, ta, karts, look(np.zeros((m, 3)), np.ones((m, 3)), 20.0), [(ug, .022, .25), (ug + .95, .018, .1), (ug + 1.25, .016, .1)], preset=moon(LAP - 60, 150, 26.0), objects=deco(m, "grid"),
             hide_parts={YOU: {k: np.ones(m, bool) for k in ("helmet",)}})
    p.mount = (YOU, cl, tl)
    return p


HEROES = ((3, 0.0, -.72), (6, .3, .72))
CROWD = ((13, 7.0, .2), (36, 9.5, -2.3), (20, 9.0, 2.4), (32, 13.0, -.8), (27, 14.0, 1.4), (22, 17.0, -2.2), (31, 18.5, 2.6), (17, 20.0, .1), (7, 23.0, -1.5), (45, 24.0, 1.6), (15, 27.0, -2.7), (37, 28.0, 2.6), (12, 31.0, 0), (11, 34.0, 1.8), (23, 35.0, -1.8), (34, 39.0, .4), (5, 43.0, -2.0), (43, 44.0, 2.0))


def fight_plan():
    """Wheel to wheel out of the start: two doors, sparks, one of them up on two wheels; the camera swings from the road to the air."""
    f, ta, u = shot_frames("g_fight"); m = len(u); s0, v = LAP - 60.0, 20.0; run = s0 + v * u; ub = au("g_fight", "bang")
    b = .17 * np.abs(np.sin(2 * np.pi * 1.5 * u)); tau = np.clip(u - ub, 0, None); karts = pack(u, run, CROWD, .35, .7)
    lift = hump(tau / .95); karts[3] = drive(u, 3, run + .4 * np.sin(3 * u), -.72 - b - .55 * lift, roll=-.55 * lift, air=.18 * lift); karts[6] = drive(u, 6, run + .2 - .4 * np.sin(3 * u), .72 + b * (u < ub), spin=.20 * np.sin(15 * tau) * np.exp(-tau / .35) * (u > ub))
    e = ease(u_of(u, 0, u[-1])); a = 2.75 - 2.35 * e; R = 4.6 + 1.5 * e                                    # an orbit from beside the front wheels to ahead of them, rising
    c = tp_arr(run + R * np.cos(a), R * np.sin(a), .36 + 1.9 * e ** 2); tgt = tp_arr(run - .3 - 1.7 * e, -.1, .62)
    p = make("g_fight", f, ta, karts, look(c, tgt, 22.0), [(k / 3.0, .007, .06) for k in range(7)] + [(ub, .03, .12)], preset=moon(LAP, 150, 26.0), objects=deco(m, "grid"),
             helmet_yaw={3: -.8 * hump((u - .3) / .8), 6: .8 * hump((u - .6) / .8)})
    p.cam_rot[:, 2] += .14 * np.cos(1.9 * u)
    return p


# ============================================================================================ Santa
AIR = 74.0                                # m above the track, where the sleigh cruises
SKY_S = 4200.0


def sky_plan():
    """The sleigh across the full moon. Santa leans out and looks down."""
    f, ta, u = shot_frames("s_sky"); m = len(u); s0 = SKY_S; run = s0 + 8.0 * u; F = on_track(run, 0.0, AIR + .35 * np.sin(1.7 * u), .05 * np.sin(1.7 * u + 1), .05 * np.sin(1.3 * u))
    w = ease(u_of(u, .9, 1.7)); O, S, sc = santa_team(F, u, right=np.stack([.30 + .10 * w, .62 - .10 * w, 1.12 + .32 * w], 1), head=(-.65 * w + .1 * np.sin(2 * u) * (1 - w), .38 * w))
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 3.0 - 1.0 * e, 8.6 - 3.4 * e, AIR - .75 + .6 * e); tgt = tp_arr(run + 2.4 - 2.0 * e, 0.0, AIR + 1.75 - .35 * e)
    return make("s_sky", f, ta, {}, look(c, tgt, 25.0 + 4.0 * e), preset=("night", 21.0, sun_rel(heading_at(s0), 80, 0)[1], 3.2, 1.3), sky={"sun_disc": {"color": "#FFF4DC", "radius_deg": 13.5, "halo": "#D0D0F0", "halo_deg": 14.6}, "sun_glow": {"color": "#7A78C8", "sigma_deg": 22.0, "strength": 0.6}},
                objects=O, shape=S, object_scale=sc)


MANY = [k for k in range(1, N + 1) if k not in (GUNNER, DRIVER)]


def down_plan():
    """What he sees: fifty very small karts between two rows of fairy lights."""
    f, ta, u = shot_frames("s_down"); m = len(u); s0, v = 4150.0, 16.0; run = s0 + v * u; rng = np.random.default_rng(5)
    who = [(p, 2.9 * (i // 2) + rng.uniform(-.5, .5), (1.5 if i % 2 else -1.5) + rng.uniform(-.9, .9)) for i, p in enumerate(rng.permutation(MANY[:44]))]; karts = pack(u, run + 34.0, who, .5, .5); e = ease(u_of(u, 0, u[-1]))
    c = tp_arr(run - 8.0, 6.0 - 3 * e, 44.0 - 7.0 * e); tgt = tp_arr(run + 6.0, 0.0, 0.0)
    return make("s_down", f, ta, karts, look(c, tgt, 30.0), preset=moon(s0, 120, 38.0, 3.4, .8), fill=0.0, objects=deco(m, "back"))


def think_plan():
    """Close on the face: the thought bubble is drawn over the sky above it."""
    f, ta, u = shot_frames("s_think"); m = len(u); run = SKY_S + 60.0 + 8.0 * u; F = on_track(run, 0.0, AIR + .25 * np.sin(1.9 * u), .04 * np.sin(1.9 * u), 0)
    j = ease(u_of(u, .55, .85)); clap = hump((u - .8) / .4) + hump((u - 1.2) / .4); h = np.stack([.24 - .14 * j, .55 + .05 * j, 1.12 + .10 * j + .06 * clap], 1)
    O, S, sc = santa_team(F, u, right=h, left=h * [-1, 1, 1], head=(-.45 + .15 * j, .30 - .42 * j + .10 * clap)); e = ease(u_of(u, 0, u[-1])); eye = F.at((0.0, .1, 1.40))
    c = F.at(np.stack([1.55 - .25 * e, 2.55 - .35 * e, 1.62 + 0 * u], 1)); tgt = eye + [0, 0, .36]
    return make("s_think", f, ta, {}, look(c, tgt, 37.0), preset=("night", 24.0, sun_rel(heading_at(SKY_S), 40, 0)[1], 4.6, 1.4), objects=O, shape=S, object_scale=sc, points={"santa": eye + [0, 0, .55]})


def dive_plan():
    """Down he comes, straight at the camera on the road and over it."""
    f, ta, u = shot_frames("s_dive"); m = len(u); s0 = 4100.0; T = u[-1]; x = u / T; s = s0 + 30.0 + 36.0 * x ** 1.25; h = 27.0 * (1 - x) ** 1.35 + 1.9
    pitch = np.arctan2(np.gradient(h, u), np.gradient(s, u)); F = on_track(s, 1.0 - 1.2 * x, h, pitch, .45 * np.sin(5.2 * x) * (1 - x)); O, S, sc = santa_team(F, u, 3.2, right=(.42, .35, 1.75 - .53), head=(0, .15))
    who = [(p, 8.0 * i + 4.0, 2.2 * (-1) ** i) for i, p in enumerate((13, 14, 6, 44, 20, 38, 3))]; karts = pack(u, s0 + 58.0 + 15.0 * u, who, .3, .7)
    c = tp_arr(s0 + 80.0 + 3.0 * x, .9, .55 + .2 * x); tgt = blend(F.at((0, 3, 0)), tp_arr(s0 + 50.0, 0, 3.0), .25 + .45 * x)
    p = make("s_dive", f, ta, karts, look(c, tgt, 34.0 - 14.0 * ease(x)), [(T - .25, .02, .2)], preset=moon(s0, 180, 20.0, 3.6, 1.25), objects={**deco(m, "back"), **O}, shape=S, object_scale=sc)
    p.cam_rot[:, 2] += .10 * np.sin(3 * x)
    return p


def steal_plan():
    """Level with the pack. One after the other five karts leave the road, small as toys in his hand, and go into the sack."""
    f, ta, u = shot_frames("s_steal"); m = len(u); s0, v = 4185.0, 15.0; run = s0 + v * u; F = on_track(run, .75 + .15 * np.sin(1.4 * u), 2.35 + .12 * np.sin(2.1 * u), .03 * np.sin(2.1 * u + 1), .05 * np.sin(1.4 * u))
    T = [au("s_steal", "grab", k) for k in range(5)]; hand = np.array([.36, .42, 1.05]) + 0 * u[:, None]; over = np.array([.30, -.45, 1.62]); fill, bump, karts, scale, helm, vis = 0 * u, 0 * u, {}, {}, {}, {}
    hand[:, 0] *= -1                                                       # the camera is on the left: he works with the left hand
    over = over * [-1, 1, 1]; reach = np.array([-.62, .30, .72])
    for k, pid in enumerate(SANTA):
        t = T[k]; UP, IN = .34, .72                                        # s from leaving the road to his hand, and to the sack
        w1 = ease(u_of(u, t - .22, t + .18)) * (1 - ease(u_of(u, t + .30, t + .52))); w2 = hump((u - t - .28) / .44)
        hand = hand * (1 - w1)[:, None] + reach * w1[:, None]; hand = hand * (1 - w2)[:, None] + over * w2[:, None]
        ds, lat = (1.6, 3.4, .4, 2.6, 1.2)[k], (-1.7, -2.9, -1.5, -2.7, -2.0)[k]; lead = 9.0 * (1 - ease(u_of(u, t - 1.5, t - .1))) * (k > 0)
        road = drive(u, pid, run + ds + lead * (1 if k % 2 else -1), lat + weave(u, pid, .15, .7)); g = track_frame(run + ds, lat)[0]
        h = F.at(reach + [0, .15, .05]); d = F.at((0, -.80, 1.52)); apex = F.at((-.45, -.35, 2.75)); a, b = u_of(u, t, t + UP), u_of(u, t + UP, t + IN)
        p = blend(road[:, :3] + [0, 0, .1], h, ease(a, "in")); q = (1 - b)[:, None] ** 2 * h + (2 * b * (1 - b))[:, None] * apex + (b ** 2)[:, None] * d; p = np.where((u > t + UP)[:, None], q, p)
        air = rows_at(u, pid, np.column_stack([p[:, :2], g[:, 2]]), road[:, 3], run, spin=3.2 * ease(a) + 5.5 * b, pitch=.7 * hump(a) - 1.1 * b, roll=.6 * np.sin(6 * a), air=p[:, 2] - g[:, 2], buzz=False)
        karts[pid] = splice(road, air, u > t); q = 1 - .50 * ease(a) - .14 * b; scale[pid] = np.stack([q] * 3, 1); vis[pid] = u < t + IN; helm[pid] = 1.0 * np.sin(22 * u) * (u > t) - .8 * hump((u - t + .5) / .5)
        fill = fill + .2 * (u > t + IN); tau = u - t - IN; bump = bump + np.exp(-np.clip(tau, 0, None) / .10) * np.cos(24 * np.clip(tau, 0, None)) * (tau > 0)
    for pid, gap, lat in ((13, 12.0, 1.9), (3, 17.0, -1.8), (20, 21.0, .8), (6, 27.0, 2.4), (17, 31.0, -2.4), (32, -9.0, 1.9), (27, -15.0, -.6)):
        karts[pid] = drive(u, pid, run - gap, lat + weave(u, pid, .3, .6)); helm[pid] = 0 * u
    O, S, sc = santa_team(F, u, 2.5, left=hand, head=(.75 + .25 * np.sin(3 * u), .22), fill=fill, bump=bump); e = ease(u_of(u, 0, u[-1]))
    c = tp_arr(run + 2.6 - 2.3 * e, -5.4 + .5 * np.sin(1.1 * u), 1.75 + .8 * e); tgt = tp_arr(run + .35 - .3 * e, -.45, 2.82)
    return make("s_steal", f, ta, karts, look(c, tgt, 21.5), [(t + .72, .006, .07) for t in T], vis=vis, preset=moon(s0, 120, 26.0, 4.2, 1.2), objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, kart_scale=scale, helmet_yaw=helm)


def away_plan():
    """Up again, into the stars; something in the sack is still trying to get out."""
    f, ta, u = shot_frames("s_away"); m = len(u); s0 = 4300.0; T = u[-1]; x = u / T; s = s0 + 10.0 * u + 26.0 * x ** 2.2 * T; h = 3.0 + 2.0 * u + 40.0 * x ** 2.1; lat = .3 - 6.0 * x ** 2
    pitch = np.arctan2(np.gradient(h, u), np.gradient(s, u)); F = on_track(s, lat, h, pitch, -.35 * np.sin(3.0 * x), .18 * x); wig = .5 * np.sin(2 * np.pi * 5 * u) * (np.sin(2 * np.pi * .9 * u) > 0)
    O, S, sc = santa_team(F, u, 2.8, right=np.stack([.42 + .12 * np.sin(12 * u), .20 + 0 * u, 1.72 + 0 * u], 1), head=(-.5 + 0 * u, -.05), fill=1.0, bump=.35 * wig)
    who = [(p, 6.0 * i - 14.0, 2.0 * (-1) ** i) for i, p in enumerate((32, 13, 17, 3, 20, 27, 6, 22, 31))]; karts = pack(u, s0 + 14.0 * u, who, .3, .6)
    e = ease(x); c = tp_arr(s0 - 7.5 + 11.0 * u, .5, 2.0 + .4 * u); tgt = blend(F.at((0, .6, .8)), c + heading_at(s0) * 10 + [0, 0, 4.4], .25 + .1 * e)
    return make("s_away", f, ta, karts, look(c, tgt, 25.0), preset=("night", 20.0, sun_rel(heading_at(s0), 14, 0)[1], 3.6, 1.35), sky={"sun_disc": {"color": "#FFF4DC", "radius_deg": 6.0, "halo": "#D0D0F0", "halo_deg": 6.9}}, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc,
                points={"gone": F.at((0, 2.0, .6)), "sack": F.at((0, -.8, 1.3))}, helmet_yaw={p: 0 * u for p in karts})


# ============================================================================================ the brothers
def boost_plan():
    """The two brothers, side by side; a boost each, and they are drawn to one another."""
    f, ta, u = shot_frames("t_boost"); m = len(u); s0, v = 4080.0, 18.0; run = s0 + v * u; ub, uj = au("t_boost", "boosts"), au("t_boost", "merge")
    w = ease(u_of(u, ub + .7, uj + .05), "in"); gap = 1.75 * (1 - w) + .60 * w; buzz = .05 * np.sin(2 * np.pi * 13 * u) * u_of(u, ub, ub + .3); on = u_of(u, ub, ub + .15)
    karts = {GUNNER: drive(u, GUNNER, run, -gap + buzz, air=.05 * on), DRIVER: drive(u, DRIVER, run + .25, gap - buzz, air=.05 * on), **pack(u, run, ((9, 9.0, 2.2), (24, 12.0, -2.0), (10, 16.0, .3), (47, 20.0, 2.0), (35, 24.0, -1.6)))}
    e = ease(u_of(u, 0, u[-1])); c = tp_arr(run + 4.9 - .5 * e, .9 * np.cos(1.5 * u), .60 + .55 * e); tgt = tp_arr(run - .6, 0.0, .66)
    p = make("t_boost", f, ta, karts, look(c, tgt, 18.5 + 6.0 * w), [(ub, .018, .2), (uj, .03, .15)], preset=moon(s0, 150, 26.0), fill=2.4, objects=deco(m, "back"), beam_light=np.column_stack([tp_arr(run - .9, 0.0, .9), 260.0 * on]),
             helmet_yaw={GUNNER: -.9 * hump((u - ub - .35) / .8), DRIVER: .9 * hump((u - ub - .35) / .8)})
    return p


def merge_plan():
    """The transformation, seen from a camera that walks round it: tracks from both sides, armour from below, the gunner's kart on top."""
    f, ta, u = shot_frames("t_merge"); m = len(u); s0, v = 4150.0, 9.0; run = s0 + v * u; A = lambda k: au("t_merge", "clank", k)                      # noqa: E731
    pop = lambda t, d=.34: np.clip(1 + 1.9 * (np.clip((u - t) / d, 0, 1) - 1) ** 3 + .9 * (np.clip((u - t) / d, 0, 1) - 1) ** 2, 0, None) * (u > t)         # noqa: E731
    k = pop(A(0)); jump = np.clip((u - .10) / (A(2) - .10), 0, 1); lift = 3.6 * hump(jump) * (jump < 1) - 1.9 * (1 - ease(jump)) + .10 * hump((u - A(2)) / .2)
    karts, O, S, sc, T = tank(u, run, 0.0, k, treads=3.4 * (1 - ease(u_of(u, A(1) - .28, A(1)), "in")), lift=lift, drop=3.5 * (1 - ease(u_of(u, A(2) - .55, A(2) - .22), "in")))
    r = karts[GUNNER]; r[:, 6] += 2 * np.pi * ease(jump); start = drive(u, GUNNER, run, -.62); w = ease(u_of(u, .10, .5)); r[:, :2] = start[:, :2] * (1 - w)[:, None] + r[:, :2] * w[:, None]
    karts[DRIVER][:, :3] = blend(drive(u, DRIVER, run + .25, .62)[:, :3], karts[DRIVER][:, :3], ease(u_of(u, 0, .35)))
    for n in ("tread_l", "tread_r"):
        O[n][:, 7] = u > A(1) - .30
    O["cannon"][:, 7] = u > A(2) - .55; e = ease(u_of(u, 0, A(2) + .3)); q = ease(u_of(u, A(2) + .25, u[-1])); a = -.95 + 1.35 * e; R = 6.6 - .6 * q
    c = tp_arr(run + R * np.cos(a), R * np.sin(a), 1.15 - .45 * q); tgt = tp_arr(run + .2, 0.0, 1.45 + .12 * q); swing = .45 * np.sin(2.2 * np.clip(u - A(2) - .35, 0, None)) * ease(u_of(u, A(2) + .3, A(2) + .8))
    if swing.any():
        k2, O2, _, _, _ = tank(u, run, 0.0, k, turret=swing); on = u > A(2) + .3; karts[GUNNER] = splice(karts[GUNNER], k2[GUNNER], on); O["cannon"] = splice(O["cannon"], O2["cannon"], on)
    karts.update(pack(u, run + 26.0 + 6 * u, ((24, 0.0, 1.8), (47, 5.0, -1.6), (49, -4.0, -2.4)))); karts.update(pack(u, run - 3.0 + 1.5 * u, ((9, 14.0, 2.6), (35, 20.0, -2.6))))
    return make("t_merge", f, ta, karts, look(c, tgt, 24.0), [(A(0), .012, .1), (A(1), .022, .12), (A(2), .034, .16)], preset=moon(s0, 150, 24.0, 4.6, 1.15), fill=2.4, objects={**deco(m, "back"), **O}, shape=S, object_scale=sc,
                hide_parts=no_wheels(m, u > A(0) + .08), beam_light=np.column_stack([tp_arr(run, 0.0, 1.2), 420.0 * np.exp(-u / .5)]))


def _shot(u, T, tgt, fire, hit):
    """The Christmas ball from the muzzle to the target."""
    a = T.at((0, 2.7, .30)); w = u_of(u, fire, hit); i = int(np.argmin(np.abs(u - fire))); p = a[i] * (1 - w)[:, None] + np.asarray(tgt) * w[:, None]; p[:, 2] += .7 * hump(w)
    return obj(len(u), p, (9 * u, 7 * u, 0), 1.5, (u >= fire) & (u < hit))


def _thrown(u, pid, road, hit, at, push, up, spin, rest=np.pi, lag=0.0):
    """A kart on the road until the blast at `at`, then in the air."""
    i = int(np.argmin(np.abs(u - hit - lag))); p = road[i, :3]; away = (p - at) * [1, 1, 0]; away = away / max(np.linalg.norm(away), .3); v = away * push[0] + heading_at(4200.0) * push[1] + [0, 0, up]; t = np.clip(u - hit - lag, 0, None)
    return splice(road, tumbling(u, pid, t, p, road[i, 3], v, spin, p[2], rest), u > hit + lag)


def fire1_plan():
    """Over the shoulder of the tank: four karts ahead, one ball."""
    f, ta, u = shot_frames("t_fire1"); m = len(u); s0, v = 4200.0, 13.0; run = s0 + v * u; uf, uh = au("t_fire1", "fire", 0), au("t_fire1", "boom", 0); rc = np.exp(-np.clip(u - uf, 0, None) / .16) * (u >= uf)
    tr = .16 * (1 - ease(u_of(u, .1, uf - .1))); karts, O, S, sc, T = tank(u, run, -.6, 1.0, turret=tr - .035, recoil=rc)
    sh = s0 + 11.0 + v * uh; at = tp(sh, .35, .2); road = {}
    for pid, ds, lat in zip(SHOTS_FIRED[0], (-1.7, .4, 1.1, 2.8), (-.6, 1.5, -1.1, .55)):
        road[pid] = drive(u, pid, s0 + 11.0 + ds + v * u, lat + weave(u, pid, .10, .8))
    kick = {24: ((5.0, 2.0), 7.6, (4.0, 7.0, 3.0), np.pi, 0), 47: ((5.0, 4.5), 8.6, (2.0, -13.0, 2.0), np.pi, .02), 49: ((4.5, 5.5), 6.8, (3.0, 7.0, -3.0), np.pi, .05), 42: ((3.0, 7.0), 9.4, (6.0, 13.0, 1.0), 0.0, .03)}
    for pid, (push, up, spin, rest, lag) in kick.items():
        karts[pid] = _thrown(u, pid, road[pid], uh, at, push, up, spin, rest, lag)
    O["bauble"] = _shot(u, T, at + [0, 0, .3], uf, uh); karts.update(pack(u, run + 44.0 + 5 * u, ((13, 0.0, 1.6), (32, 5.0, -1.6))))
    w = ease(np.clip((u - uh) / .5, 0, 1), "out"); c = tp_arr(run - 5.4 + .9 * w, 1.05 - .3 * w, 3.75 - .5 * w); tgt = tp_arr(run + 8.0 + 2.0 * w, -.15, .95 + .95 * w)
    return make("t_fire1", f, ta, karts, look(c, tgt, 30.0 + 3 * w), [(uf, .022, .12), (uh, .045, .18)], preset=moon(s0, 160, 24.0, 4.4, 1.15), objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={q: 1.6 * np.sin(5 * u + q) * (u > uf - .4) for q in road})


def fire2_plan():
    """From the other end: three drivers look over their shoulder. The muzzle looks back."""
    f, ta, u = shot_frames("t_fire2"); m = len(u); s0, v = 4240.0, 13.0; run = s0 + v * u; uf, uh = au("t_fire2", "fire", 1), au("t_fire2", "boom", 1); rc = np.exp(-np.clip(u - uf, 0, None) / .16) * (u >= uf)
    karts, O, S, sc, T = tank(u, run, .2, 1.0, turret=.02, recoil=rc); sh = s0 + 11.0 + v * uh; at = tp(sh, .1, .2); road = {}
    for pid, ds, lat in zip(SHOTS_FIRED[1], (.2, 1.2, 2.0), (-1.7, 1.55, -.10)):
        road[pid] = drive(u, pid, s0 + 11.0 + ds + v * u, lat + weave(u, pid, .08, .8))
    for pid, (push, up, spin, rest, lag) in {46: ((5.0, 3.0), 7.5, (3.0, 7.0, 2.0), np.pi, 0), 21: ((5.0, 3.5), 7.0, (4.0, -7.0, -2.0), np.pi, .03), 16: ((2.0, 6.5), 9.6, (9.0, 13.0, 1.0), np.pi, .02)}.items():
        karts[pid] = _thrown(u, pid, road[pid], uh, at, push, up, spin, rest, lag)
    O["bauble"] = _shot(u, T, at + [0, 0, .3], uf, uh); w = ease(np.clip((u - uh) / .5, 0, 1), "out"); hold = np.minimum(run, s0 + v * uh) + 4.0 * np.clip(u - uh, 0, None) * .5
    c = tp_arr(hold + 18.2 + 2.0 * w, -.6, .75 - .1 * w); tgt = tp_arr(hold + 6.0, 0.0, 1.35 + .9 * w)
    return make("t_fire2", f, ta, karts, look(c, tgt, 29.0 - 5.0 * w), [(uf, .012, .1), (uh, .05, .18)], preset=moon(s0, 150, 24.0, 4.4, 1.15), objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={q: 2.6 * ease(u_of(u, .15, .4)) for q in road})


def fire3_plan():
    """The turret turns round: the last three thought they were safe behind it."""
    f, ta, u = shot_frames("t_fire3"); m = len(u); s0, v = 4280.0, 13.0; run = s0 + v * u; uf, uh = au("t_fire3", "fire", 2), au("t_fire3", "boom", 2); rc = np.exp(-np.clip(u - uf, 0, None) / .16) * (u >= uf)
    tw = np.pi * ease(u_of(u, .05, uf - .18)); karts, O, S, sc, T = tank(u, run, .1, 1.0, turret=tw, recoil=-rc * 0 + rc); sh = s0 - 8.2 + v * uh; at = tp(sh, .1, .2); road = {}
    for pid, ds, lat in zip(SHOTS_FIRED[2], (-.4, -1.3, -2.0), (-1.55, 1.6, .05)):
        brake = -1.2 * ease(u_of(u, uf - .3, uh)); road[pid] = drive(u, pid, s0 - 8.2 + ds + v * u + brake, lat + weave(u, pid, .08, .8), pitch=-.04 * u_of(u, uf - .3, uh))
    for pid, (push, up, spin, rest, lag) in {26: ((5.0, -1.0), 7.8, (3.0, 7.0, 2.0), np.pi, 0), 18: ((5.0, -1.5), 7.0, (4.0, -7.0, -2.0), np.pi, .03), 30: ((3.0, -3.0), 9.4, (-9.0, 13.0, 1.0), np.pi, .02)}.items():
        karts[pid] = _thrown(u, pid, road[pid], uh, at, push, up, spin, rest, lag)
    O["bauble"] = _shot(u, T, at + [0, 0, .3], uf, uh); q = ease(np.clip((u - uh) / .7, 0, 1)); hold = np.minimum(run, s0 + v * uh) + (v * .75) * np.clip(u - uh, 0, None)
    pan = ease(u_of(u, .1, uf)); c = tp_arr(hold + 4.6 - 1.7 * pan, -4.3 - .3 * pan, 1.75 - .4 * q); tgt = tp_arr(hold - 2.6 - 5.4 * pan, .3, 1.25 + .5 * q)
    return make("t_fire3", f, ta, karts, look(c, tgt, 25.0), [(uf, .03, .14), (uh, .035, .2)], preset=moon(s0, 140, 24.0, 4.6, 1.15), objects={**deco(m, "back"), **O}, shape=S, object_scale=sc, hide_parts=no_wheels(m), helmet_yaw={q_: .5 * np.sin(9 * u + q_) for q_ in road})


# ============================================================================================ five ways to stop racing
def off1_plan():
    """Everybody turns. Kart 5 meets a Christmas tree."""
    f, ta, u = shot_frames("o_tree"); m = len(u); p, h, r, edge = gravel_path(); uh = au("o_tree", "tree"); D = edge + 15.0; yaw = float(yaw_from_heading(h[0], h[1])); z0 = p[2]
    d = np.where(u < uh, D - 1.45 - 17.0 * (uh - u), D - 1.45 - .45 * (1 - np.exp(-np.clip(u - uh, 0, None) / .12))); tau = np.clip(u - uh, 0, None); lat = .35 * np.sin(8 * u) * (d > edge) * (u < uh)
    P = p + h * d[:, None] + r * lat[:, None]; P[:, 2] = z0; k5 = rows_at(u, 5, P, np.full(m, yaw), d, air=.05 * np.abs(np.sin(23 * u)) * (d > edge) * (u < uh) + .30 * hump(tau / .35), pitch=-.32 * hump(tau / .35), spin=.10 * np.sin(8 * u) * (u < uh))
    others = {pid: drive(u, pid, 4728.0 + 17.0 * (u - uh) + D - gap, l_ + weave(u, pid, .1)) for pid, gap, l_ in ((13, -8.0, .4), (20, -2.0, 1.4), (17, 7.0, .2), (31, 13.0, 1.0))}
    tree = p + h * (D + .55); sw = .17 * np.sin(13 * tau) * np.exp(-tau / .45) * (u > uh); star = np.array([0, 0, 0])                                                         # noqa: F841
    T = obj(m, tree * [1, 1, 0] + [0, 0, z0 - .1], (sw * h[1] * -1, sw * h[0], .4), 1.0)
    e = ease(u_of(u, 0, uh)); w = ease(np.clip(tau / .5, 0, 1), "out"); c = line(tree, h, -(7.2 - 2.4 * e + .5 * w), r, -5.2 + .3 * w, 1.0 + .2 * w); tgt = blend(k5[:, :3] + [0, 0, .9], xyz(m, tree + [0, 0, 1.8]), .30 * e + .35 * w)
    return make("o_tree", f, ta, {5: k5, **others}, look(c, tgt, 24.0), [(uh, .05, .16)], preset=("night", 28.0, math.degrees(math.atan2(-h[1], -h[0])) + 40, 2.4, .9), fill=.5, objects={"bigtree": T}, points={"tree_top": xyz(m, tree + [0, 0, 5.2])},
                helmet_yaw={5: 1.6 * np.sin(20 * tau) * np.exp(-tau / .4)})


def poop_plan():
    """Kart 4 brakes, stops beside a portable toilet. The driver gets out. In a hurry."""
    f, ta, u = shot_frames("o_poop"); m = len(u); s0 = 4330.0; us, ur, ud, ux = (au("o_poop", k) for k in ("stopped", "runs", "door", "slam")); vv = 15.0
    x = np.clip(u / us, 0, 1); s = s0 - vv * us / 2.6 * (1 - x) ** 2.6 * 1.0; tau = np.clip(u - us, 0, None); karts = {POOP: drive(u, POOP, s, 1.55 + 0 * u, pitch=.07 * (x > .1) * (u < us) - .05 * np.sin(18 * tau) * np.exp(-tau / .12), air=.012 * np.abs(np.sin(19 * u)) * (u > us) * (u < ur))}
    yaw = float(yaw_from_heading(*heading_at(s0)[:2])); H, r = heading_at(s0), -track_frame(s0)[2][0]; loo = tp(s0 + 1.7, 5.15); face = yaw - np.pi / 2                       # its door (-Y) faces the road
    a0, a1 = tp(s0 + .15, 2.15), loo - r * .95; a2 = loo + r * .10; w = u_of(u, ur + .12, ud); w2 = u_of(u, ud, ud + .20); q = a0 * (1 - w)[:, None] + a1 * w[:, None]; q = q * (1 - w2)[:, None] + a2 * w2[:, None]
    hop = hump((u - ur) / .26) * .45; seat = tp(s0 - .1, 1.6) + [0, 0, .25]; g = ease(u_of(u, ur, ur + .2)); q = seat * (1 - g)[:, None] + q * g[:, None]; q[:, 2] += hop
    d = np.gradient(q, axis=0); yr = np.where(w2 > 0, np.arctan2(-(a2 - a1)[0], (a2 - a1)[1]), np.arctan2(-(a1 - a0)[0], (a1 - a0)[1])); ph = np.floor(np.clip(u - ur, 0, None) * 30).astype(int) % 8; out = (u >= ur) & (u < ux); O = {}         # noqa: F841
    for k in range(8):
        O[f"run{k}"] = obj(m, q, (0, 0, yr), 1.0, out & (ph == k))
    shake = np.where(u > ux + .25, 1.0, 0.0) * np.exp(-np.clip(u - ux - .25, 0, None) / 2.2); rx = .035 * np.sin(2 * np.pi * 8 * u) * shake; hop2 = .05 * np.abs(np.sin(2 * np.pi * 4 * u)) * shake
    L = Frame(xyz(m, loo) + np.stack([0 * u, 0 * u, hop2], 1), rot(rx, .5 * rx, np.full(m, face))); O["wc"] = L.put()
    door = 1.9 * (1 - ease(u_of(u, ux - .12, ux), "in")); O["wc_door"] = L.put((-.5, -.60, 0), (0, 0, -door))
    for pid, gap, lat in ((13, 6.0, -1.8), (6, 16.0, -2.4), (32, 28.0, -1.2), (22, 44.0, -2.0), (45, 58.0, -1.4)):
        karts[pid] = drive(u, pid, s0 - gap + 17.0 * u, lat + weave(u, pid, .2))
    gone = u >= ur; n = ease(u_of(u, ur - .1, ur + .5)); z = ease(u_of(u, ud - .1, u[-1])); c = tp_arr(s0 + 4.3 - .9 * z + 0 * u, -2.6 + 1.0 * n + .8 * z, 1.15 + .12 * z)
    tgt = blend(xyz(m, tp(s0 - .2, 1.6, .75)), xyz(m, (tp(s0 + .7, 3.5, 1.0) + (loo + [0, 0, 1.2])) / 2), n); tgt = blend(tgt, xyz(m, loo + [0, 0, 1.45]), z)
    return make("o_poop", f, ta, karts, look(c, tgt, 25.0 + 9.0 * z), [(us, .006, .1), (ux, .010, .1)], preset=moon(s0, 170, 30.0, 4.8, 1.2), objects={**deco(m, "back"), **O}, hide_parts={POOP: {k: gone for k in ("driver", "helmet")}},
                points={"loo": L.at((0, 0, 2.6)), "vent": L.at((.42, .35, 2.8))}, helmet_yaw={POOP: .8 * np.sin(11 * u) * (u > us - .5)})


def off2_plan():
    """Too fast into the gravel, sideways, and over."""
    f, ta, u = shot_frames("o_gravel"); m = len(u); p, h, r, edge = gravel_path(); uh = au("o_gravel", "dig"); yaw = float(yaw_from_heading(h[0], h[1])); v = 17.0
    lat = -5.0; d0 = edge + 4.5 - v * uh; tau = np.clip(u - uh, 0, None); d = d0 + v * np.minimum(u, uh); P = p + h * d[:, None] + r * lat; P[:, 2] = p[2]
    k = rows_at(u, 43, P, np.full(m, yaw), d, spin=1.35 * ease(u_of(u, uh - .55, uh)), roll=.12 * u_of(u, uh - .3, uh)); i = int(np.argmin(np.abs(u - uh)))
    k = splice(k, tumbling(u, 43, tau, k[i, :3], k[i, 3], h * 7.5 + r * .8 + [0, 0, 5.4], (0.6, 13.0, .5), p[2], np.pi), u > uh)
    others = {pid: drive(u, pid, 4728.0 + v * u + d0 - gap, l_ + weave(u, pid, .1)) for pid, gap, l_ in ((27, 5.0, .6), (36, 11.0, 1.2), (50, 16.0, .2))}; q = np.array([d0 + v * uh + 5.5])
    e = ease(u_of(u, 0, uh)); w = ease(np.clip(tau / .8, 0, 1)); base = p + h * q[0] + r * lat; c = line(base, h, 3.8 + .8 * w, r, -2.6 - .5 * e, .62 + 0 * u); tgt = blend(k[:, :3] + [0, 0, .7], xyz(m, base + [0, 0, .9]), .25 + .3 * w)
    return make("o_gravel", f, ta, {43: k, **others}, look(c, tgt, 36.0 - 11.0 * e), [(uh, .03, .12), (uh + 1.05, .02, .1)], preset=("night", 28.0, math.degrees(math.atan2(-h[1], -h[0])) - 40, 3.6, 1.15), fill=.25, objects=deco(m, "trap"))


def push_plan():
    """Kart 36 closes the door on kart 50, and keeps closing it."""
    f, ta, u = shot_frames("o_push"); m = len(u); s0, v = 4090.0, 19.0; run = s0 + v * u; a, b = au("o_push", "shove", 0), au("o_push", "shove", 1); tau = np.clip(u - b, 0, None)
    n1 = hump((u - a + .12) / .4); la = .55 * n1 + 1.55 * ease(u_of(u, b - .28, b + .02), "in") * (1 - ease(u_of(u, b + .15, b + .8))) ; l50 = 1.25 + .30 * ease(u_of(u, a, a + .15)) + .9 * ease(u_of(u, b, b + .16))
    road = drive(u, 50, run + .1, l50, spin=-.12 * np.sin(14 * np.clip(u - a, 0, None)) * np.exp(-np.clip(u - a, 0, None) / .3) * (u < b), roll=.12 * hump((u - a) / .3)); i = int(np.argmin(np.abs(u - b - .10))); q = road[i, :3]; H, r = heading_at(s0), -track_frame(s0)[2][0]
    k50 = splice(road, tumbling(u, 50, np.clip(u - b - .10, 0, None), q, road[i, 3], H * 12.5 + r * 4.8 + [0, 0, 6.6], (1.5, 13.0, -4.0), q[2], np.pi), u > b + .10)
    karts = {36: drive(u, 36, run, -.75 + la + 0 * u, roll=.06 * n1), 50: k50, **pack(u, run, ((20, 8.0, -1.4), (13, 13.0, 1.2), (3, 19.0, -.4)))}
    w = ease(np.clip(tau / .5, 0, 1)); c = tp_arr(run + 4.7 + .4 * w, -.9 - .9 * w, .62 + .25 * w); tgt = tp_arr(run - .1 - .3 * w, .55 + 1.7 * w, .66 + .45 * w)
    return make("o_push", f, ta, karts, look(c, tgt, 25.0 - 2.0 * w), [(a, .02, .1), (b, .045, .16)], preset=moon(s0, 150, 26.0), objects=deco(m, "back"), helmet_yaw={36: -.9 * hump((u - a + .5) / .9) + .8 * ease(u_of(u, b + .4, b + .7)), 50: .9 * hump((u - a - .1) / .7)})


def spin_plan():
    """Kart 48 pirouettes off the road and into the dark. The dark opens two eyes."""
    f, ta, u = shot_frames("o_spin"); m = len(u); s0, v = 4372.0, 17.0; ul = au("o_spin", "lose"); tau = np.clip(u - ul, 0, None); T = .95
    x = np.clip(tau / T, 0, 1); s = s0 + v * np.minimum(u, ul) + v * T * .62 * (1 - (1 - x) ** 1.9); lat = .6 + 7.6 * ease(x, "out") * (u > ul); k = drive(u, 48, s, lat, spin=-2 * np.pi * 3.25 * (1 - (1 - x) ** 1.8), roll=.10 * np.sin(20 * tau) * (1 - x), air=.07 * np.abs(np.sin(16 * tau)) * (lat > 5) * (1 - x))
    k[:, 3] = yaw_from_heading(*heading_at(s0)[:2]) - 2 * np.pi * 3.25 * (1 - (1 - x) ** 1.8)
    karts = {48: k, **pack(u, s0 + v * u, ((13, 9.0, -1.6), (6, 15.0, -2.2), (32, 22.0, -1.2)))}; end = tp(float(s[-1]), 5.0)
    w = ease(u_of(u, ul, ul + .9)); c = tp_arr(np.full(m, float(s[-1]) - 1.0) + 4.6 - .9 * w, -1.2 + 2.3 * w, .85); tgt = blend(k[:, :3] + [0, 0, .6], xyz(m, end + [0, 0, 1.0]), .30 + 0 * u)
    return make("o_spin", f, ta, karts, look(c, tgt, 32.0), [(ul, .012, .1), (ul + .5, .012, .15)], preset=moon(s0, 165, 26.0), objects=deco(m, "back"), helmet_yaw={48: .9 * np.sin(9 * u)})


# ============================================================================================ the T-Rex
def rex_plan():
    """Footsteps, then all of it: out of the dark behind the karts, with a hat, and it roars."""
    f, ta, u = shot_frames("r_enter"); m = len(u); s0 = 4110.0; vr = 9.0; ur = au("r_enter", "roar"); go = np.where(u < ur, vr * u, vr * ur + vr * .35 * (u - ur)); sR = s0 + go; ph = .62 + go / STRIDE
    a = ease(u_of(u, ur - .22, ur + .10)); O, S, mouth, feet, HR = rex(u, sR, -.2, ph, 1.7 + .25 * np.sin(1.5 * u) * (1 - a) + .30 * a, .15 + .95 * a + .06 * np.sin(2 * np.pi * 11 * u) * a)
    karts = {pid: drive(u, pid, s0 + 8.0 + ds + 13.0 * u, lat + weave(u, pid, .35, 1.0)) for pid, ds, lat in ((19, 1.0, .8), (39, 4.0, -1.7), (41, 6.5, 2.4), (29, 10.0, .2), (25, 13.0, -2.4), (17, 15.5, 1.6))}
    e = ease(u_of(u, 0, u[-1])); w = ease(u_of(u, ur - .3, ur + .3)); c = tp_arr(s0 + 25.0 + 8.4 * u - 4.0 * w, -1.7 + .5 * e, 1.0 + .9 * w); tgt = blend(tp_arr(sR + 3.0, 0.0, 4.2 + 2.0 * e), mouth, .55 * w)
    steps = [(t, .016 + .010 * k, .12) for k, t in enumerate(((.5 - .62 + j * .5) * STRIDE / vr for j in range(1, 5))) if t > 0]
    return make("r_enter", f, ta, karts, look(c, tgt, 23.0 + 2.0 * w), steps + [(ur, .030, .9)], preset=moon(s0, 150, 22.0, 4.8, 1.2), objects={**deco(m, "back"), **O}, points={"mouth": mouth, "foot_l": feet["l"], "foot_r": feet["r"]}, shape=S, helmet_yaw={p: 2.4 * hump((u - .3 - .2 * i) / .8) for i, p in enumerate(karts)})


def stomp_plan():
    """A foot of four metres and three karts under it."""
    f, ta, u = shot_frames("r_stomp"); m = len(u); s0 = 4180.0; vr = 9.0; ut = au("r_stomp", "stomp"); hold = .55; ph = np.where(u < ut, .5 - (ut - u) * vr / STRIDE, .5 + np.clip(u - ut - hold, 0, None) * vr / STRIDE); sR = s0 + (ph - .5) * STRIDE
    O, S, mouth, feet, HR = rex(u, sR, -2.0, ph, 1.6 + .5 * ease(u_of(u, ut - .4, ut)), .25 + .3 * hump((u - ut - .1) / .5)); i = int(np.argmin(np.abs(u - ut))); foot = feet["r"][i]
    F0 = foot.copy(); H, r = heading_at(s0), -track_frame(s0)[2][0]; along = float((F0 - tp(s0)) @ H); side = float((F0 - tp(s0)) @ r); karts, scale = {}, {}; tau = np.clip(u - ut, 0, None); sq = np.where(u < ut, 1.0, .16 + .10 * np.exp(-tau / .10) * np.cos(30 * tau))
    for pid, ds, l_ in ((19, .55, -1.05), (39, 1.75, .02), (41, .45, 1.08)):
        s = s0 + along + ds + 12.0 * np.minimum(u - ut, 0) * (1 - 0 * u); karts[pid] = drive(u, pid, s, side + l_ + weave(u, pid, .12, .9) * (u < ut), air=0.0 * u); scale[pid] = np.stack([1 + .22 * (1 - sq), 1 + .22 * (1 - sq), sq], 1)
        if pid:
            karts[pid][u >= ut, 7] = karts[pid][i, 7]
    for pid, ds, l_ in ((29, 9.0, -3.0), (25, 13.0, -.6), (17, 17.0, 1.8)):
        karts[pid] = drive(u, pid, s0 + ds + 12.0 * u, l_ + weave(u, pid, .3))
    w = ease(np.clip(tau / .6, 0, 1)); c = line(F0, H, 7.4 - 1.0 * w, r, -2.4 + 1.0 * w, .50 + .75 * w); tgt = xyz(m, F0) + np.stack([0 * u, 0 * u, 1.75 - .95 * w], 1) - H * .3
    return make("r_stomp", f, ta, karts, look(c, tgt, 25.0), [(ut, .075, .22), (ut + .12, .03, .2)], preset=moon(s0, 150, 24.0, 4.8, 1.2), objects={**deco(m, "back"), **O}, points={"mouth": mouth, "foot_l": feet["l"], "foot_r": feet["r"]}, shape=S, kart_scale=scale, helmet_yaw={p: 1.2 * np.sin(14 * u + p) * (u < ut) for p in (19, 39, 41)})


def _prey(u, pid, road, mouth, HR, t, scale=1.0, cross=1.0):
    """The kart on the road until the bite at t; then held across the jaws."""
    m = len(u); w = ease(u_of(u, t - .02, t + .06)); g = road[:, 2]; Rk = HR @ rot(np.zeros(m), np.zeros(m), np.full(m, cross * np.pi / 2)); rx, ry, rz = euler(Rk); p = mouth + np.einsum("mij,j->mi", Rk, np.array([0, 0, -.45])) + np.einsum("mij,j->mi", HR, np.array([0, .55, 0]))
    held = rows_at(u, pid, np.column_stack([p[:, :2], g]), rz, road[:, 7] * 0, air=p[:, 2] - g, buzz=False); held[:, 5] = rx; held[:, 6] = ry; held[:, 7] = 60 * u
    out = splice(road, held, u >= t); k = (u >= t) & (w < 1); out[k, :3] = road[k, :3] * (1 - w[k])[:, None] + held[k, :3] * w[k][:, None]
    return out


def jaw1_plan():
    """The first bite: up it goes, a shake, a toss, and down in one."""
    f, ta, u = shot_frames("r_jaw1"); m = len(u); s0 = 4250.0; ub, ug = au("r_jaw1", "bite", 0), au("r_jaw1", "gulp"); down = ease(u_of(u, .02, ub - .02)) * (1 - ease(u_of(u, ub + .06, ub + .42))); up = ease(u_of(u, ub + .30, ub + .7))
    toss = u_of(u, ub + .62, ug); pitch = 1.0 + 3.75 * down - .9 * up * (1 - ease(u_of(u, ug + .1, ug + .4))); jaw = np.where(u < ub, ease(u_of(u, 0, ub * .6)), .34) + .75 * hump(np.clip((u - ub - .60) / (ug - ub - .60), 0, 1)) ** .5 * (u > ub + .6); shake = .16 * np.sin(2 * np.pi * 4.5 * u) * u_of(u, ub + .1, ub + .2) * (1 - u_of(u, ub + .45, ub + .6))
    O, S, mouth, feet, HR = rex(u, s0 + 0 * u, -.6, .06 + 0 * u, pitch, jaw, turn=shake); i = int(np.argmin(np.abs(u - ub))); q = mouth[i]; H, r = heading_at(s0), -track_frame(s0)[2][0]; along, side = float((q - tp(s0)) @ H), float((q - tp(s0)) @ r)
    pid = JAWS[0]; road = drive(u, pid, s0 + along - .2 + 11.0 * np.minimum(u - ub, 0), side + 0 * u, air=0 * u); k = _prey(u, pid, road, mouth, HR, ub); k[:, 4] += 2.6 * hump(toss); k[:, 5] += 2 * np.pi * toss * (u > ub + .62)
    sc = 1 - .9 * ease(u_of(u, ug - .06, ug + .08)); karts = {pid: k, JAWS[1]: drive(u, JAWS[1], s0 - 14.0 + 0 * u - 2 * (1 - np.exp(-u)), 2.6 + 0 * u), 17: drive(u, 17, s0 + 6.0 + 14.0 * u, 2.4 + 0 * u)}
    e = ease(u_of(u, ub, ub + .7)); c = tp_arr(s0 + along + 5.2 + 4.2 * e, -5.2 + .3 * e, 1.0 + .7 * e); tgt = blend(xyz(m, tp(s0 + along - .8, -.3, 1.35)), mouth - [0, 0, 1.7], e)
    return make("r_jaw1", f, ta, karts, look(c, tgt, 22.0), [(ub, .05, .18), (ug, .015, .15)], vis={pid: u < ug + .06}, fill=2.0, preset=moon(s0, 200, 24.0, 4.8, 1.2), objects={**deco(m, "back"), **O}, shape=S, kart_scale={pid: np.stack([sc * (1 + .3 * (u > ub))] * 3, 1)},
                helmet_yaw={pid: 1.4 * np.sin(17 * u), JAWS[1]: 0 * u}, points={"mouth": mouth, "foot_l": feet["l"], "foot_r": feet["r"]})


def jaw2_plan():
    """Dessert, to take away: he turns to the camera with kart 25 in his teeth."""
    f, ta, u = shot_frames("r_jaw2"); m = len(u); s0 = 4300.0; ub = au("r_jaw2", "bite", 1); down = ease(u_of(u, .0, ub - .02)) * (1 - ease(u_of(u, ub + .06, ub + .45))); chew = .10 * np.abs(np.sin(2 * np.pi * 2.6 * u)) * (u > ub + .5)
    walk = np.clip(u - ub - .55, 0, None); ph = .06 + walk * 7.0 / STRIDE; O, S, mouth, feet, HR = rex(u, s0 + 7.0 * walk, .2, ph, 1.45 + 3.3 * down + .2 * np.sin(5 * u) * (u > ub + .5), np.where(u < ub, ease(u_of(u, 0, ub * .6)), .36 + chew))
    i = int(np.argmin(np.abs(u - ub))); q = mouth[i]; H, r = heading_at(s0), -track_frame(s0)[2][0]; along, side = float((q - tp(s0)) @ H), float((q - tp(s0)) @ r); pid = JAWS[1]
    road = drive(u, pid, s0 + along - .2 + 11.0 * np.minimum(u - ub, 0), side + 0 * u); karts = {pid: _prey(u, pid, road, mouth, HR, ub, cross=-1.0), 34: drive(u, 34, s0 + 9.0 + 15.0 * u, -2.7 + 0 * u), 10: drive(u, 10, s0 + 12.0 + 15.0 * u, 2.4 + 0 * u)}
    e = ease(u_of(u, ub + .05, ub + .6)); c = tp_arr(s0 + along + 3.2 + 7.8 * e + 5.6 * walk, 5.2 - 3.0 * e, .95 + .5 * e); tgt = blend(xyz(m, tp(s0 + along - .6, .2, 1.3)), mouth - [0, 0, 1.1], e)
    return make("r_jaw2", f, ta, karts, look(c, tgt, 23.0 + 2.0 * e), [(ub, .05, .18)] + [(ub + .55 + (k + .44) * STRIDE / 7.0, .022, .14) for k in np.arange(0, 2, .5)], fill=2.0, preset=moon(s0, 160, 24.0, 4.8, 1.2), objects={**deco(m, "back"), **O}, points={"mouth": mouth, "foot_l": feet["l"], "foot_r": feet["r"]}, shape=S,
                kart_scale={pid: np.stack([1 + .3 * (u > ub)] * 3, 1)}, helmet_yaw={pid: 1.4 * np.sin(17 * u)})


# ============================================================================================ the end
RUNNING = [int(p) for p in np.random.default_rng(20261225).permutation([p for p in LEFT if p not in (GUNNER, DRIVER)])]      # the order on the road, drawn


def end_plan():
    """The twenty-five that are left, under the lights, the tank in the middle of them; far above, a sleigh."""
    f, ta, u = shot_frames("g_end"); on = f <= (EV["standing"] + .12) * FPS; f, ta, u = f[on], ta[on], u[on]; m = len(u);          # the standings cover the rest
    s0, v = LAP - 150.0, 15.0; run = s0 + v * u; rest = RUNNING; karts, O, S, sc, T = tank(u, run - 13.0, 0.0, 1.0, turret=.35 * np.sin(1.1 * u))
    cell = [(2.6 * (i // 3) + .9 * (i % 3), (-2.5, 0.0, 2.5)[i % 3]) for i in range(40)]; cell = [(g, l_) for g, l_ in cell if not (9.0 < g < 17.5 and l_ == 0.0) and not (9.0 < g < 17.5 and abs(l_) < 1)]
    karts.update(pack(u, run, [(p, g, l_ * (1.18 if 8.0 < g < 18.0 else 1.0)) for p, (g, l_) in zip(rest, cell)], .18, .6)); e = ease(u_of(u, 0, 2.4)); F = on_track(run - 95.0 + 12 * u, -14.0 + 9.0 * u, 36.0, .1, 0, -1.2); F.k = 1.4; O2, S2, sc2 = santa_team(F, u)
    c = tp_arr(run + 6.2 + 1.5 * e, 1.4 * np.cos(.8 * u), 1.05 + 1.9 * e); tgt = tp_arr(run - 9.0, 0.0, 1.8 - .2 * e)
    return make("g_end", f, ta, karts, look(c, tgt, 23.0), preset=moon(s0, 178, 14.0, 3.8, 1.35), sky={"sun_disc": {"color": "#FFF4DC", "radius_deg": 6.0, "halo": "#D0D0F0", "halo_deg": 6.9}}, objects={**deco(m, "grid"), **O, **O2}, shape={**S, **S2}, object_scale={**sc, **sc2}, hide_parts=no_wheels(m))


def standing():
    """All fifty: [(kart, gap or None)]. The pack as it drives in the last shot, then the last one out first."""
    ahead = 9; run = RUNNING[:ahead] + [DRIVER, GUNNER] + RUNNING[ahead:]; gap = np.cumsum(np.r_[0.0, np.random.default_rng(7).uniform(.09, .62, len(run) - 1)])
    return [(p, float(g)) for p, g in zip(run, gap)] + [(p, None) for p in sorted(OUT_AT, key=lambda p: -OUT_AT[p])]


# ======================================================================================== particles
def _ring(rng, q, t, n=22, speed=8.0, size=(.25, .45, .9, 1.7), vel=(0, 0, .8), kind="dust", r0=1.2):
    out = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        d = np.array([math.cos(a), math.sin(a), 0.0]); out.append(fx.spawn(rng, 3, q + d * r0, d * speed + np.asarray(vel), t, (.5, 1.1), size, kind, drag=2.6, alpha=.9, spread=.3, vspread=(1.2, 1.2, .8)))
    return out


def _glitter(p, rng, rate, t0, t1, at=(0, -1.4, -.2), spread=.5, back=.25):
    """Star dust behind the sleigh."""
    o, out = p.props["objects"]["sleigh"], []
    for i in np.flatnonzero((p.t >= t0) & (p.t <= t1)):
        F = Frame(o[i:i + 1, :3], rot(*o[i:i + 1, 3:6].T)); j = max(min(i, len(p.t) - 2), 0); v = (o[j + 1, :3] - o[j, :3]) / max(p.t[j + 1] - p.t[j], 1e-6)
        out.append(fx.spawn(rng, rng.poisson(rate / FPS), F.at(at)[0], v * back, p.t[i], (.7, 1.6), (.022, .045, .012, .025), "gold", drag=.8, grav=.6, alpha=1.0, spread=spread, vspread=(.7, .7, .5)))
    return out


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]
    A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); O = p.props.get("objects", {}); at = lambda t: int(np.argmin(np.abs(p.t - t)))        # noqa: E731
    CHIP = dict(size=(.05, .09, .02, .04), life=(.4, 1.0), drag=1.0, grav=7.0, alpha=1.0)
    if n == "g_pov":
        g = A("go")
        for pid in list(p.karts)[:24]:
            if pid != YOU:
                out += _smoke(p, pid, rng, g, g + .9, 34)
        i = at(g + .95); out.append(_burst(rng, p.karts[YOU][i, :3] + [0, 0, .4], fx.kart_velocity(p.karts[YOU], i) * .95, g + .95, 60, "spark", (2, 7), **SPARK))
    elif n == "g_fight":
        for k in list(np.arange(t0 + .1, end, 1 / 3.0)) + [A("bang")]:
            big = k == A("bang"); a, v = _at(p, 3, k, (0, 0, .25)); b, _ = _at(p, 6, k, (0, 0, .25)); out.append(_burst(rng, (a + b) / 2, v * .85, k, 120 if big else 34, "spark", (2, 9 if big else 6), **SPARK))
        for pid in (3, 6):
            out += _smoke(p, pid, rng, t0, end, 12)
    elif n in ("s_sky", "s_think", "s_dive", "s_away"):
        out += _glitter(p, rng, {"s_sky": 90, "s_think": 30, "s_dive": 160, "s_away": 300}[n], t0, end)
        if n == "s_away":
            out += _smoke(p, 32, rng, t0, end, 8)
    elif n == "s_steal":
        out += _glitter(p, rng, 60, t0, end)
        for k, pid in enumerate(SANTA):
            g = A("grab", k); pos, v = _at(p, pid, g - .02, (0, 0, .2)); i = at(g + .70); F = Frame(O["sleigh"][i:i + 1, :3], rot(*O["sleigh"][i:i + 1, 3:6].T)); q = F.at((0, -.80, 1.45))[0]; vs = np.array([*v[:2], 0])
            out += [_burst(rng, pos, vs * .9, g, 18, "dust", (1, 4), (.10, .18, .4, .8), (.3, .7), drag=2.2, alpha=.85), _burst(rng, pos, vs * .95, g, 20, "gold", (1, 5), **CHIP), _burst(rng, q, vs, g + .72, 34, "gold", (1, 5), **CHIP), _burst(rng, q, vs, g + .72, 8, "smoke", (.6, 2), (.12, .2, .35, .6), (.3, .6), drag=2.0, alpha=.8)]
    elif n == "t_boost":
        for pid in (GUNNER, DRIVER):
            out += _nitro(p, pid, rng, A("boosts"), end, 1.0) + _smoke(p, pid, rng, t0, end, 16)
    elif n == "t_merge":
        for k, (q, m) in enumerate(((.2, 60), (.5, 130), (1.6, 150))):
            t = A("clank", k); i = at(t); c = O["hull"][i, :3] + [0, 0, q]; v = heading_at(4150.0) * 8.5
            out += [_burst(rng, c + heading_at(4150.0) * .8, v, t, m, "spark", (3, 10), **SPARK), _burst(rng, c, v, t, 22, "gold", (2, 7), **CHIP)] + _ring(rng, O["hull"][i, :3] + [0, 0, .15], t, 14, 5.0, (.2, .35, .6, 1.2), (*v[:2] * .9, .6))
    elif n in ("t_fire1", "t_fire2", "t_fire3"):
        k = int(n[-1]) - 1; f, h = A("fire", k), A("boom", k); i = at(f); c = O["cannon"][i]; F = Frame(c[None, :3], rot(*c[None, 3:6].T)); q = F.at((0, 2.9, .30))[0]; d = F.R[0][:, 1]; v = heading_at(4200.0) * 13.0
        out += [_burst(rng, q, v + d * 6, f, 40, "flame", (1, 5), (.20, .42, .06, .14), (.15, .35), drag=3.0, alpha=1.0), _burst(rng, q, v * .8 + d * 4, f, 13, "smoke", (1, 4), (.2, .35, .7, 1.3), (.5, 1.1), drag=2.4, alpha=.9), _burst(rng, q, v + d * 8, f, 50, "spark", (2, 8), **SPARK)]
        pid0 = SHOTS_FIRED[k][0]; j = at(h); q = np.mean([p.karts[x][j, :3] for x in SHOTS_FIRED[k]], 0) + [0, 0, .5]; out += explosion(rng, q, v * .55, h, 1.25) + [_burst(rng, q, v * .6, h, 40, "boost", (3, 9), **CHIP), _burst(rng, q, v * .6, h, 40, "gold", (3, 9), **CHIP)]
        for pid in SHOTS_FIRED[k]:
            out.append(_trail(p, pid, (0, -.4, .3), rng, 60, "smoke", h, end, size=(.12, .2, .5, .9), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8, back=.4))
        assert pid0
    elif n == "o_tree":
        h = A("tree"); edge = [i for i in range(len(p.t)) if p.t[i] < h]; q = O["bigtree"][at(h), :3]
        for i in edge[::2]:
            if p.t[i] > h - .75:
                out.append(fx.spawn(rng, 4, p.karts[5][i, :3] + [0, 0, .1], fx.kart_velocity(p.karts[5], i) * .35 + [0, 0, .9], p.t[i], (.4, .9), (.15, .3, .5, 1.0), "dust", drag=2.0, grav=.2, alpha=.85, spread=.4, vspread=(1, 1, .5)))
        for z, w in ((1.2, 1.5), (2.6, 1.0), (3.9, .6)):
            out += [_burst(rng, q + [0, 0, z], [0, 0, 1], h, 50, "needle", (1, 6), (.05, .09, .04, .07), (.6, 1.4), drag=1.4, grav=4.0, alpha=1.0), _burst(rng, q + [0, 0, z], [0, 0, 1], h + .02, 46, "snow", (1, 5), (.08, .16, .05, .10), (.6, 1.5), drag=1.6, grav=3.5, alpha=1.0), _burst(rng, q + [0, 0, z], [0, 0, 2], h, 14, "gold", (2, 6), **CHIP)]
        out.append(_burst(rng, p.karts[5][at(h), :3] + [0, 0, .5], [0, 0, 1], h, 60, "spark", (3, 9), **SPARK))
    elif n == "o_poop":
        s, x = A("stopped"), A("slam"); out += _smoke(p, POOP, rng, t0, s, 60); i = at(x); q = O["wc"][i, :3]
        out += [_burst(rng, q + [0, 0, 1.1], [0, 0, 0], x, 16, "dust", (1, 3), (.1, .2, .3, .6), (.3, .6), drag=2.4, alpha=.8)]
        a0 = np.asarray(p.props["points"]["vent"])[i] if "points" in p.props else q + [.4, .3, 2.8]
        for b in np.arange(x + .45, end, .075):
            out.append(fx.spawn(rng, 2, a0, [.25 * math.sin(3 * b), .1, 1.5], b, (.9, 1.7), (.10, .18, .5, .85), "stink", drag=.6, grav=-.25, alpha=.95, spread=.08, vspread=(.25, .25, .2)))
        for b in np.arange(x + .55, end, .62):
            out.append(_burst(rng, q + [0, 0, .5], [0, 0, .2], b, 10, "stink", (1.0, 3.0), (.12, .22, .4, .8), (.4, .8), drag=2.2, alpha=.9))
    elif n == "o_gravel":
        h = A("dig"); k = p.karts[43]
        for i in range(0, len(p.t), 2):
            if h - .8 < p.t[i] < h:
                out.append(fx.spawn(rng, 5, k[i, :3] + [0, 0, .1], fx.kart_velocity(k, i) * .4 + [0, 0, 1.2], p.t[i], (.4, 1.0), (.2, .35, .6, 1.2), "dust", drag=2.0, grav=.2, alpha=.85, spread=.5, vspread=(1.2, 1.2, .6)))
        v = fx.kart_velocity(k, max(at(h) - 2, 0)); q = k[at(h), :3]; out += [_burst(rng, q, v * .5 + [0, 0, 1], h, 130, "gravel", (2, 8), (.03, .06, .02, .04), (.5, 1.1), drag=.5, grav=9.8, alpha=1.0), _burst(rng, q, v * .4, h, 36, "dust", (2, 6), (.25, .45, .9, 1.7), (.5, 1.1), drag=2.4, alpha=.9)]
        j = at(min(h + 1.05, end)); out += _ring(rng, k[j, :3], p.t[j], 16, 5.0)
    elif n == "o_push":
        for k, m in ((0, 60), (1, 150)):
            t = A("shove", k); a, v = _at(p, 36, t, (0, 0, .25)); b, _ = _at(p, 50, t, (0, 0, .25)); out.append(_burst(rng, (a + b) / 2, v * .9, t, m, "spark", (2, 9), **SPARK))
        b = A("shove", 1); out += _smoke(p, 50, rng, t0, b, 40) + _smoke(p, 36, rng, t0, end, 18); j = at(b + .12); out.append(_burst(rng, p.karts[50][j, :3], fx.kart_velocity(p.karts[50], j) * .6, p.t[j], 26, "dust", (1, 5), (.2, .35, .7, 1.3), (.4, 1.0), drag=2.2, alpha=.9))
    elif n == "o_spin":
        out += _smoke(p, 48, rng, A("lose"), min(A("lose") + 1.0, end), 150)
    elif n in ("r_enter", "r_jaw2", "r_stomp", "r_jaw1"):
        for name_, feet in ((n, p.props["points"]),):
            for side in "lr":
                f = feet[f"foot_{side}"]; low = f[:, 2]; ground = low.min(); down = (low - ground) < .12                                    # each time a foot lands
                for i in np.flatnonzero(down[1:] & ~down[:-1]) + 1:
                    if n != "r_stomp" or abs(p.t[i] - A("stomp")) > .3:
                        out += _ring(rng, f[i], p.t[i], 14, 4.5, (.2, .4, .7, 1.4), r0=1.5)
            mo = feet["mouth"]
        if n == "r_enter":
            r_ = A("roar"); H = heading_at(4110.0)
            for i in np.flatnonzero((p.t > r_) & (p.t < r_ + .9)):                                                                       # a wet roar
                out.append(fx.spawn(rng, 3, mo[i], H * 11 + [0, 0, -1.0], p.t[i], (.4, .9), (.05, .09, .03, .06), "snow", drag=.9, grav=4.0, alpha=1.0, spread=.5, vspread=(3.0, 3.0, 2.0)))
        elif n == "r_stomp":
            t = A("stomp"); q = np.mean([p.karts[k][at(t), :3] for k in STOMP], 0); out += _ring(rng, q + [0, 0, .1], t, 26, 9.0, r0=2.0) + [_burst(rng, q + [0, 0, .2], [0, 0, 1], t, 130, "spark", (4, 13), **SPARK), _burst(rng, q + [0, 0, .2], [0, 0, 2], t, 50, "gold", (3, 9), **CHIP)]
            for k in STOMP:
                out += _column(rng, p.karts[k][-1, :3] + [0, 0, .2], t + .7, end, 14, (.05, .1, .3, .5))
        else:
            b = A("bite", 0 if n == "r_jaw1" else 1); q = mo[at(b)]; out += [_burst(rng, q, [0, 0, 1], b, 110, "spark", (3, 10), **SPARK), _burst(rng, q, [0, 0, 1], b, 40, "gold", (2, 8), **CHIP), _burst(rng, q - [0, 0, .4], [0, 0, .5], b, 20, "dust", (2, 5), (.15, .3, .5, 1.0), (.4, .9), drag=2.4, alpha=.85)]
            for t in np.arange(b + .18, min(b + .7 if n == "r_jaw1" else end, end), .19):
                out.append(_burst(rng, mo[at(t)], [0, 0, 0], t, 26, "spark", (1, 5), **SPARK))
            if n == "r_jaw1":
                g = A("gulp"); out.append(_burst(rng, mo[at(g)], [0, 0, 1.5], g + .10, 16, "smoke", (.5, 2.5), (.2, .3, .6, 1.0), (.5, 1.0), drag=1.6, alpha=.8))
    elif n == "g_end":
        for pid in RUNNING[:6]:
            out += _smoke(p, pid, rng, t0, end, 10)
    return fx.Particles.concat(out) if out else None


PLANS = {"g_fly": fly_plan, "g_pov": pov_plan, "g_fight": fight_plan, "s_sky": sky_plan, "s_down": down_plan, "s_think": think_plan, "s_dive": dive_plan, "s_steal": steal_plan, "s_away": away_plan, "t_boost": boost_plan, "t_merge": merge_plan,
         "t_fire1": fire1_plan, "t_fire2": fire2_plan, "t_fire3": fire3_plan, "o_tree": off1_plan, "o_poop": poop_plan, "o_gravel": off2_plan, "o_push": push_plan, "o_spin": spin_plan, "r_enter": rex_plan, "r_stomp": stomp_plan, "r_jaw1": jaw1_plan, "r_jaw2": jaw2_plan, "g_end": end_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
