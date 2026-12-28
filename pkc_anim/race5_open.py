"""Plans of the reel "Race 5: entries open" (config/race5_open.yaml). The hook is a film of its own (pkc_render/brain.py); here the
brain is a thing on the track: a kart takes it away, the maker of the game wears it instead of a head, and the last shot flies
back into it, so that the reel begins again where it ends.

The falling kart is the one of pkc_anim.race4_open, on this reel's clock.
"""
from __future__ import annotations
import os

import numpy as np
import soundfile as sf
import yaml

from pkc_anim import fx, race4_open as R4
from pkc_anim.formation import _at, _burst, _trail, drive, everywhere, hump, look, obj, tp_arr, weave
from pkc_anim.motion import ease, impact_shake
from pkc_anim.race1 import SPARK, _smoke
from pkc_anim.race2_open import _ring
from pkc_anim.shots import ROOT, Plan, frames_of
from pkc_anim.story import squash_scale, u_of
from pkc_look import garage

DEV, YOU = R4.DEV, R4.YOU
after, sun, around = R4.after, R4.sun, R4.around


def load_cfg():
    with open(os.path.join(ROOT, "config/race5_open.yaml")) as f:
        cfg = yaml.safe_load(f)
    S = cfg["shots"]; ends = [s["t0"] for s in S[1:]] + [cfg["duration"]]
    for s, b in zip(S, ends):
        s["t1"] = b
    d = os.path.join(ROOT, "cache/vo_gemini", cfg["voice"]["gemini_voice"], cfg["voice"]["take"])
    for ln in cfg["voice"]["lines"]:
        ln["path"] = os.path.join(d, ln["file"] + ".wav"); ln["t1"] = ln["t"] + (sf.info(ln["path"]).duration - .08) / ln.get("tempo", 1.0)
    cfg["drivers"] = garage.use(cfg["grid"]); cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}; return cfg


CFG = load_cfg()
EV, DRIVERS = CFG["events"], CFG["drivers"]
SHOT = {s["name"]: s for s in CFG["shots"]}
R4.EV.update({k: EV[k] for k in ("field", "type", "post", "kart_drop", "kart_land", "open")}); R4.SHOT.update({"o_drop": SHOT["o_drop"]})
RIVALS = R4.RIVALS
FIRE = {"fire_a": (-.30, -1.12, .42), "fire_b": (.30, -1.12, .42)}                  # where the two flames of the boost come out, on the chassis
PROPS = {"brain": ("brain",), "glow": ("glow_lamp", "#FF5FB2"), "fire_a": ("plume", 1.3, .17), "fire_b": ("plume", 1.3, .17), **{f"pad{k}": ("pad",) for k in range(R4.SLOTS)}}
ROAD = R4.GOLD_S                                           # a straight with the woods on both sides
B_S = ROAD + 60.0                                          # where the brain waits
HEAD, HEAD_K = (0, -.28, 1.28), .72                        # the brain instead of the helmet, on the chassis


def shot_frames(name):
    f, t = frames_of(SHOT[name]["t0"], SHOT[name]["t1"]); return f, t, t - SHOT[name]["t0"]


def au(name, ev):
    return EV[ev] - SHOT[name]["t0"]


def make(name, f, t, karts, cam, shakes=(), vis=None, preset=None, objects=None, bank=0.0, jitter=0.0, **props):
    r = impact_shake(t - t[0], shakes, seed=sum(map(ord, name))); u = t - t[0]; r[:, 2] += bank; r[:, 0] += jitter * np.sin(2 * np.pi * 13 * u); r[:, 1] += jitter * np.sin(2 * np.pi * 17 * u + 1)
    return Plan(name, f, t, karts, everywhere(karts, vis), cam, r, preset=preset or sun(ROAD, 40, 14), props=dict(objects=objects or {}, **props))


def clear_of(K, c, d=1.3):
    """A kart that touches the lens is not drawn."""
    return {p: np.linalg.norm(r[:, :2] - c[:, :2], axis=1) > d for p, r in K.items()}


def smash_plan():
    """The thinker's brain on the asphalt. Then who gives a..."""
    f, t, u = shot_frames("b_smash"); m = len(u); h = au("b_smash", "smash"); x = after(u, h); v = 40.0; K = {DEV: drive(u, DEV, B_S - 1.35 + v * (u - h) - 14 * x ** 2, .10 + 1.3 * ease(x / .5), spin=.10 * np.sin(9 * u))}
    for i, p in enumerate(RIVALS[:16]):
        K[p] = drive(u, p, B_S - 9.5 - 2.3 * i + (v + 1) * (u - h), (1 if i % 2 else -1) * (1.5 + .9 * (i % 3)) + weave(u, p, .15))
    c = tp_arr(np.full(m, B_S + 3.7), -.50, .55 + .30 * ease(x / .4)); fly = np.stack([8.2 * x, -.55 * x * 1.4, .92 + 3.4 * x - 3.0 * x ** 2], 1); b = tp_arr(B_S + fly[:, 0], fly[:, 1], 0.0) + np.outer(fly[:, 2], [0, 0, 1])
    yaw = float(drive(u, DEV, B_S, 0.0)[0, 3]); near = np.linalg.norm(b - c, axis=1) > .95; O = {"brain": obj(m, b, (-9 * x, 5 * x, yaw + 1.35 + .5 * u + 3 * x), 1.12, near)}
    k = np.exp(-x / .07) * (u >= h); S = {"brain": np.stack([1 + .30 * k, 1 - .45 * k, 1 + .30 * k], 1)}; tgt = tp_arr(np.full(m, B_S - 1.0), -.05, 1.05 + .45 * ease(x / .5))
    return make("b_smash", f, t, K, look(c, tgt, 24.5 - 3.0 * ease(u_of(u, 0, h), "in")), [(h, .085, .22), (h + .22, .03, .3)], vis=clear_of(K, c), objects=O, object_scale=S, bank=-.06, fill_light=np.full(m, .5))


def headed(r, u, k=1.0):
    """The brain where the helmet was, in the frame of the chassis; it wobbles."""
    m = len(u); w = .05 * np.sin(2 * np.pi * 3.1 * u); return obj(m, HEAD, (w, .06 * np.sin(2 * np.pi * 2.3 * u + 1), .25 * np.sin(2.2 * u)), HEAD_K * k)


def flames(r, u, k):
    """Two flames behind a kart, k (m,) long."""
    B = R4.Body(r); p, q, y = B.e; O, S = {}, {}; k = np.broadcast_to(np.asarray(k, float), u.shape)
    for i, (n, a) in enumerate(FIRE.items()):
        fl = k * (1 + .16 * np.sin(57 * u + 2 * i) + .10 * np.sin(91 * u + i)); O[n] = obj(len(u), B.at(a), (p + .05, q, y), 1.0, k > .02); S[n] = np.stack([.8 + .3 * np.minimum(k, 1), np.maximum(fl, .02), .8 + .3 * np.minimum(k, 1)], 1)
    return O, S


def pack(u, K, run, n=16, gap=4.2, step=2.5, drift=0.0):
    for i, p in enumerate(RIVALS[:n]):
        K[p] = drive(u, p, run - gap - step * i + drift * u, (1 if i % 2 else -1) * (1.35 + .85 * (i % 3)) + weave(u, p, .18))
    return K


def open_plan():
    """The maker of the game, with a brain for a head, and the whole field behind. The red box stands above: this is the cover."""
    f, t, u = shot_frames("r_open"); m = len(u); v = 27.0; run = ROAD + 210 + v * u; r = drive(u, DEV, run, .25 * np.sin(1.7 * u), spin=.16 + .05 * np.sin(2.6 * u)); K = pack(u, {DEV: r}, run); e = ease(u / .55, "out"); O, S = flames(r, u, .9 + .3 * np.exp(-u / .3)); O["brain"] = headed(r, u); S["brain"] = np.ones((m, 3)) * (1 + .5 * np.exp(-u / .09) * np.cos(24 * u))[:, None]
    c = tp_arr(run + 1.7 + 1.55 * e - .12 * ease(u / u[-1]), -.95 + .25 * np.sin(1.1 * u), .60 + .12 * e); tgt = tp_arr(run - .2, .05, 1.28 + 0 * u)
    return make("r_open", f, t, K, look(c, tgt, 24.0), [(0, .05, .2)], vis=clear_of(K, c), preset=sun(ROAD + 230, 45, 13), objects=O, object_scale=S, ride={"brain": DEV}, hide_parts={DEV: {"helmet": np.ones(m, bool)}}, fill_light=np.full(m, .45), bank=.03, jitter=.002)


ROW = ((RIVALS[4], -2.35), (RIVALS[1], -.80), (RIVALS[2], .80), (YOU, 2.35))        # who gets 0, 1, 2, and the most


def points_plan():
    """Four karts abreast. No lap: it stops. The others go, each as far as its points."""
    f, t, u = shot_frames("p_points"); m = len(u); v = 24.0; run = ROAD + 420 + v * u; K, helm = {}, {}; at = [au("p_points", k) for k in ("zero", "one", "two", "three")]
    for i, ((p, lat), a) in enumerate(zip(ROW, at)):
        x = after(u, a); go = -11.0 * x ** 1.5 if i == 0 else (0, .5, 1.0, 1.4)[i] * ease(x / .45, "out"); K[p] = drive(u, p, run + go, lat + weave(u, p, .06), pitch=(.05 if i else -.06) * hump(x / .4), spin=(.5 * ease(x / .8) if i == 0 else 0)); helm[p] = .25 * np.sin(2.1 * u + i)
    O, S = flames(K[YOU], u, 1.1 * ease(after(u, at[3]) / .12)); e = ease(u / u[-1]); c = tp_arr(run + 7.9 - .3 * e, .35 * np.sin(.8 * u), 2.3 - .2 * e); tgt = tp_arr(run + .2, .02, 1.25)
    return make("p_points", f, t, K, look(c, tgt, 20.0), [(at[3], .03, .15)], vis=clear_of(K, c), preset=sun(ROAD + 460, 40, 14), objects=O, object_scale=S, helmet_yaw=helm, fill_light=np.full(m, .35))


def friend_plan():
    """Behind the viewer's kart, in the middle of the others; the friend writes, and it is gone."""
    f, t, u = shot_frames("f_friend"); m = len(u); g = au("f_friend", "plus"); x = after(u, g); v = 25.0; run = ROAD + 640 + v * u; r = drive(u, YOU, run + 8.5 * x ** 1.6, .2 * np.sin(1.6 * u), pitch=-.10 * hump(x / .35)); K = {YOU: r}
    for i, p in enumerate(RIVALS[:9]):
        K[p] = drive(u, p, run + 3.2 + 2.6 * i - 1.1 * u, (1 if i % 2 else -1) * (1.7 + .5 * (i % 3)) + weave(u, p, .15))
    O, S = flames(r, u, .62 * ease(x / .08)); c = tp_arr(run - 4.3 + .7 * ease(u_of(u, 0, g)) - .5 * np.exp(-x / .2) * (u >= g), -.6 + .4 * np.sin(1.3 * u), 1.65); tgt = tp_arr(run + .5 + 4 * x ** 1.6, .05, .95)
    return make("f_friend", f, t, K, look(c, tgt, 23.0), [(g, .06, .25)], vis=clear_of(K, c), preset=sun(ROAD + 660, 30, 12), objects=O, object_scale=S, jitter=.004 * (u >= g), fill_light=np.full(m, .35))


def end_plan():
    """The same head once more. The lens goes into it: where the reel begins."""
    f, t, u = shot_frames("z_end"); m = len(u); k = au("z_end", "click"); v = 27.0; run = ROAD + 760 + v * u; r = drive(u, DEV, run, .2 * np.sin(1.4 * u), spin=-.12 + .05 * np.sin(2.2 * u)); K = pack(u, {DEV: r}, run); O, S = flames(r, u, 1.0); O["brain"] = headed(r, u); pulse = np.exp(-after(u, k) / .1) * (u >= k); S["brain"] = np.ones((m, 3)) * (1 + .25 * pulse)[:, None]
    into = ease(u_of(u, u[-1] - .80, u[-1] + .02), "in"); e = ease(u / 1.8); head = R4.Body(r).at(HEAD); y = r[:, 3]
    c0 = np.stack([r[i, :3] + around(y[i], 3.75 - .45 * e[i], 34 - 30 * e[i], .78 + .25 * e[i]) for i in range(m)]); near = np.stack([head[i] + around(y[i], .92, 62, .10) for i in range(m)]); c = c0 + (near - c0) * into[:, None]; t0 = r[:, :3] + [0, 0, 1.22]; tgt = t0 + (head - t0) * into[:, None]
    return make("z_end", f, t, K, look(c, tgt, 24.0), [(k, .03, .15)], vis=clear_of(K, c, 1.0) | {DEV: np.ones(m, bool)}, preset=sun(ROAD + 800, 45, 13), objects=O, object_scale=S, ride={"brain": DEV}, hide_parts={DEV: {"helmet": np.ones(m, bool)}}, fill_light=np.full(m, .5))


PLANS = {"b_smash": smash_plan, "r_open": open_plan, "o_drop": R4.drop_plan, "p_points": points_plan, "f_friend": friend_plan, "z_end": end_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]


def burners(p, pid, rng, t0, t1, k=1.0):
    return [_trail(p, pid, (sx, -1.7, .45), rng, n * k, kind, t0, t1, size, life, back=.25, up=.2, spread=.05, vs=(.8, 1.4, .5), drag=1.5, grav=-.8, alpha=al) for sx in (-.3, .3) for kind, n, size, life, al in (("flame", 90, (.08, .16, .02, .05), (.10, .28), 1.0), ("smoke", 24, (.10, .2, .45, .8), (.4, .9), .8))]


def particles(p, ev=None):
    n = p.name
    if n == "o_drop":
        return R4.particles(p)
    rng = np.random.default_rng(sum(map(ord, n))); out = []; t0, end = p.t[0], p.t[-1]
    if n == "b_smash":
        h = EV["smash"]; q = tp_arr(np.array([B_S]), 0, .95)[0]; fwd = tp_arr(np.array([B_S + 1.0]), 0, .95)[0] - q
        for kind, k in (("boost", 60), ("gold", 60), ("flame", 40), ("spark", 60)):                  # it bursts in all its colours
            out.append(_burst(rng, q, fwd * 7 + [0, 0, 1.5], h, k, kind, (2, 9), (.05, .13, .02, .05), (.3, .9), drag=1.2, grav=5.0, alpha=1.0))
        out += _ring(rng, q - [0, 0, .85], h, 20, 7.0)
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 40 if pid == DEV else 12)
    elif n in ("r_open", "z_end"):
        out = burners(p, DEV, rng, t0 - .3, end)
        for pid in list(p.karts)[1:9]:
            out += _smoke(p, pid, rng, t0 - .2, end, 14)
    elif n == "p_points":
        z = ROW[0][0]; out = _smoke(p, z, rng, EV["zero"], end, 90) + burners(p, YOU, rng, EV["three"], end); c, v = _at(p, YOU, EV["three"], (0, 0, .8)); out.append(_burst(rng, c, v * .98, EV["three"], 60, "gold", (1, 4), (.03, .06, .01, .03), (.5, 1.1), drag=.6, grav=2.0, alpha=1.0))
    elif n == "f_friend":
        g = EV["plus"]; out = burners(p, YOU, rng, g, end, 2.0); c, v = _at(p, YOU, g, (0, -1.0, .5)); out += [_burst(rng, c, v * .9, g, 70, "boost", (2, 7), (.05, .10, .02, .04), (.3, .8), drag=1.0, grav=3.0, alpha=1.0), _burst(rng, c, v * .8, g, 26, "smoke", (1, 4), (.2, .4, .8, 1.4), (.5, 1.1), drag=2.0, grav=-.5, alpha=.85)]
        for pid in p.karts:
            out += _smoke(p, pid, rng, t0, end, 14)
    return fx.Particles.concat(out)
