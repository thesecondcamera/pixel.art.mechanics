"""Plans of the reel "Race 5, part 1" (config/race5_part1.yaml): a bare race, 48 karts, 22 left. One comes from the very back;
two have a friend's boost, a harpoon and a jet, and it goes wrong for both. Clock and shots: pkc_anim.race5; helpers of race 4.
"""
from __future__ import annotations

import numpy as np

from pkc_anim import fx, race5
from pkc_anim.formation import _at, _burst, _trail, drive, heading_at, hump, obj, weave
from pkc_anim.motion import ease
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion, splice
from pkc_anim.race1_part2 import path
from pkc_anim.race2_part1 import Frame, euler, on_track, rot
from pkc_anim.race3_part1 import after, kick, sunset, tp_arr
from pkc_anim.race3_robot import CHIP, PUFF, ROCK, chain, look, pack
from pkc_anim.race4_part1 import Kitbag, field, flip, frame_of, here
from pkc_anim.shots import LAP, track_frame
from pkc_anim.story import u_of

K = race5.Reel(1)
CFG, EV, OUT_AT, DRIVERS, LEFT, SHOT = K.CFG, K.EV, K.OUT, K.DRIVERS, K.LEFT, K.SHOT
act, shot_frames, at_ev, alive, make, standing = K.act, K.frames, K.au, K.alive, K.make, K.standing
FREEZES = []
M1, H1, TY, JET, HARP = 26, 33, 17, 18, 29                       # in front, behind him, from the back, the jet, the harpoon
HEADS = [TY, M1, H1, 40, 20, 41, 44, 2, 1, 45, 31, HARP, 9, JET]
NT, NR = 15, 24                                                  # tyres of the wall, points of the rope
PROPS = {**K.heads(HEADS), "gantry": ("gantry",), "dress0": ("dress", LAP - 130.0, LAP + 110.0), "dress": ("dress", 4060.0, 4560.0), "coin": ("coin",), "sign": ("arrow_sign", "post"), "arrow": ("arrow_sign", "arrow"), "fence": ("fence",), "fence_x": ("fence", (-1.05, 1.05)), "puddle": ("puddle",), "wave": ("wave",), "die": ("die",), "bolt": ("harpoon",), "gun": ("launcher",), "post": ("lamp_post",), "rope": ("cord", NR, .045, False, "#FFC83A"),
         **{f"ty{i}": ("tyre", i % 2 == 0) for i in range(NT)}, "blind": ("wheel", 9), "jet_r": ("turbojet", 1), "jet_l": ("turbojet", -1), "fan_r": ("fan",), "fan_l": ("fan",), "rocket": ("rocket",), "pl_r": ("plume", 1.9, .24), "pl_l": ("plume", 1.9, .24), "pl_m": ("plume", 2.4, .26), "planet": ("planet",), "stars": ("stars",), "glow": ("glow_lamp", "#FF7A2A"), "glow2": ("glow_lamp", "#FFD070")}
S0 = 4130.0


def shake(n, dt=.13, a=.009):
    return [(k * dt, a, .07) for k in range(n)]


# ============================================================================================ the start
GRID = [k for k in LEFT + sorted(OUT_AT, key=lambda k: -OUT_AT[k]) if k != TY] + [TY]


def go_plan():
    """All of them come at the camera and round it on both sides."""
    f, ta, u = shot_frames("a_go"); m = len(u); d0 = SHOT["a_go"]["t0"] - EV["go"]; karts = {}; B = Kitbag(m)
    for i, k in enumerate(GRID):
        r, c = divmod(i, 4); s, lat = LAP - 12.0 - 4.4 * r - 1.1 * c, (-4.6, -1.55, 1.55, 4.6)[c]; t = np.clip(u + d0, 0, None); a = 20.0 - .05 * i + (k % 5) * .4; karts[k] = drive(u, k, s + .5 * a * t ** 2 * (t < 1.1) + (t >= 1.1) * (.5 * a * 1.21 + a * 1.1 * (t - 1.1)), lat * (1 - .12 * ease(u_of(u, .1, 1.4))) + .8 * np.sign(lat) * hump(u_of(u, .3, 2.6)) + weave(u, k, .14, 1.1), pitch=.06 * np.exp(-t / .4) * (t > 0))
    B.O["gantry"] = on_track(np.full(m, LAP + 7.0), 0.0, 0.0).put(); x = u / u[-1]; c = tp_arr(LAP - 8.5 + 9.5 * u, .1, .95 + 3.2 * ease(u_of(x, .4, 1))); return make("a_go", f, ta, karts, look(c, tp_arr(LAP - 22.0 + 11.0 * u, 0.0, .35), 26.0), shake(20, .12, .010), preset=sunset(LAP - 40.0, 150, 13.0), bank=.10 * np.sin(2.6 * u), dress="dress0", **B.props())


def side_plan():
    """On the kerb: a wall of colours goes by at an arm's length."""
    f, ta, u = shot_frames("a_side"); s0, v = 4150.0, 25.0; sc = s0 + 11.0; run = s0 + 6.5 + v * u; W = GRID[2:-1]; karts = {M1: drive(u, M1, run, .6 + .2 * np.sin(3 * u)), H1: drive(u, H1, run - 2.6, -.7 + .2 * np.sin(3 * u + 1))}; karts.update(field(u, run, W + [TY], 6.5, 1.32)); rel = run - 6.0 - sc; c = tp_arr(sc + 3.0 * u, 4.6 - .3 * u, .50 + .70 * u); return make("a_side", f, ta, karts, look(c, tp_arr(sc + 3.0 * u + np.clip(rel - 6.0, -26, -5.0), .4, .7), 25.0), shake(18, .1, .010), preset=sunset(s0, 200, 13.0), bank=-.14 + .16 * u_of(u, 0, 1.5))


def lead_plan():
    """The two brothers, low, from the front: everybody else is small already."""
    f, ta, u = shot_frames("a_lead"); m = len(u); B = Kitbag(m); run = S0 + 27.0 * u; x = u / u[-1]; karts = {M1: drive(u, M1, run + .5 * np.sin(2.2 * u), .95 + .15 * np.sin(3 * u)), H1: drive(u, H1, run - .5 + .5 * np.sin(2.2 * u + 2), -.95 + .15 * np.sin(3 * u + 2))}; karts.update(field(u, run - 7 * u, [27, 31, 41, 44, 23, 35, 22, 16, 20, 45, 48, 38], 15.0, 1.9)); B.eyes(M1, gaze=(.35, 0), lid=.24, scowl=.9, look=(-.12, 0)); B.eyes(H1, gaze=(-.35, 0), lid=.24, scowl=.9, look=(.12, 0)); return make("a_lead", f, ta, karts, look(tp_arr(run + 5.0 - .8 * x, .7 - 1.4 * ease(x), .42 + .25 * x), tp_arr(run - .4, 0, .66), 26.0), shake(14), preset=sunset(S0, 150, 13.0), bank=.10 - .16 * x, **B.props())


def last_plan():
    """The last one: his eyes first, then all the backs he has to pass."""
    f, ta, u = shot_frames("a_last"); m = len(u); B = Kitbag(m); run = S0 + 23.0 * u; karts = {TY: drive(u, TY, run, .1 * np.sin(2 * u), roll=.03 * np.sin(3 * u))}; W = [k for k in GRID if k not in (M1, H1, TY)][::-1][:26]; karts.update({k: drive(u, k, run + 5.5 + 1.35 * i, (-2.6, 1.5, -.3, 3.0, -1.4)[i % 5] + weave(u, k, .25, .7)) for i, k in enumerate(W)}); B.eyes(TY, gaze=(0, .1), lid=.22 + .10 * u_of(u, .8, 1.6), scowl=1.0, look=(0, .04)); e = ease(u_of(u, .95, u[-1] - .1)); a = .22 + (np.pi - .42) * e; Rr = 3.0 + 1.3 * e; c = tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .72 + 1.05 * e); return make("a_last", f, ta, karts, look(c, tp_arr(run - .3 + 4.5 * ease(u_of(e, .55, 1)), 0, .80), 31.0 - 7 * e), shake(20), preset=sunset(S0, 170, 11.0), bank=-.06 + .12 * e, **B.props(), fill_light=.5 * (1 - e))


# ============================================================================================= domino
SC = 4240.0                                                      # where the coin is
PILE = [40, 39, 36, 37, 24]


def _pile(name, u):
    """The five of the coin: the first brakes, every one hits the one in front and sends it flying."""
    tb = at_ev(name, "brake"); T = [at_ev(name, "pile", i) for i in range(5)]; karts = {}; v = 14.0
    for i, k in enumerate(PILE):
        stop = SC - 1.8 - 2.05 * i; te = tb + .55 if i == 0 else T[i - 1]                 # when it gets there: the first by itself, the others against somebody
        t = u - te; s = np.where(t < 0, stop + v * t, stop); lat = (0, .10, -.12, .08, -.05)[i] + weave(u, k, .12, 1.0) * np.clip(-t, 0, 1); pitch = -.16 * hump(u_of(u, te - .30, te + .45))
        road = drive(u, k, s, lat, pitch=pitch); T1 = T[i]; sg = (1, -1, 1, -1, 1)[i]; karts[k] = flip(u, k, road, T1, (4.5 + .6 * i, sg * (3.2 + .4 * i), 6.8 + .4 * i), (-6.0, sg * (6.5 + i), sg * 2.0))
    return karts, T, tb


def coin_plan():
    """Behind the coin, low: it turns, and somebody has seen it."""
    f, ta, u = shot_frames("b_coin"); m = len(u); B = Kitbag(m); karts, T, tb = _pile("b_coin", u); B.O["coin"] = on_track(np.full(m, SC), 0.0, .78 + .07 * np.sin(4 * u), turn=5.5 * u).put(); w = ease(u_of(u, .5, .95)); B.eyes(40, gaze=(0, -.1), lid=.02, scowl=-.5 * w, look=(0, -.04), low=0); s40 = karts[40]; e = ease(u / u[-1]); c = tp_arr(SC + 2.9 + .3 * e, -1.45 + .2 * e, .72 + .10 * e); others = {k: drive(u, k, SC + 6.0 - 30.0 + 21.0 * u - 2.2 * i, (3.3, -3.4)[i % 2]) for i, k in enumerate((45, 19, 13, 47, 14, 12, 11, 10))}; karts.update(others); tgt = blend(tp_arr(np.full(m, SC - 1.2), -.10, .62), s40[:, :3] + [0, 0, .5], .15 * np.ones(m)); return make("b_coin", f, ta, karts, look(c, tgt, 28.0 + 6 * e), [(tb, .012, .1)] + shake(12, .15, .005), preset=sunset(S0, 25, 12.0), bank=.05 - .09 * e, **B.props(), fill_light=np.full(m, .35))


def domino_plan():
    """From the side: bang, bang, bang, bang, bang."""
    f, ta, u = shot_frames("b_dom"); m = len(u); B = Kitbag(m); karts, T, tb = _pile("b_dom", u); fall = after(u, T[0]); B.O["coin"] = on_track(np.full(m, SC) + 1.5 * fall, 0.0, np.maximum(.10, .78 + 3.2 * fall - 4.9 * fall ** 2), pitch=9 * fall * (fall < .9), turn=5.5 * u).put(); x = u / u[-1]; karts.update({k: drive(u, k, SC - 24.0 + 21.0 * u - 2.6 * i, -4.0 + weave(u, k, .2, .7)) for i, k in enumerate((TY, 45, 48, 38, 25))}); c = tp_arr(SC + 3.6 - 3.6 * x, 3.5 + .5 * x, 1.45 + .35 * x); return make("b_dom", f, ta, karts, look(c, tp_arr(SC - 3.6 - 2.6 * x, -.1, .85 + .45 * u_of(x, .1, .5)), 23.0), [(t, .05, .16) for t in T], preset=sunset(S0, 200, 12.0), bank=-.06 + .10 * x, **B.props())


# ============================================================================================ the sign
SG = 4215.0


def sign_plan():
    """20 goes by and gives the arrow a push; four karts do as they are told."""
    f, ta, u = shot_frames("c_sign"); m = len(u); B = Kitbag(m); t = at_ev("c_sign", "turn"); T = [at_ev("c_sign", "astray", i) for i in range(4)]; a = after(u, t); turn = np.pi * (3 * ease(u_of(a, 0, .50)) + .10 * np.sin(16 * a) * np.exp(-a / .25) * (a > .45)); B.O["sign"] = on_track(np.full(m, SG), 3.9, 0.0).put(); B.O["arrow"] = on_track(np.full(m, SG - .12), 3.9, 2.25, roll=turn).put()
    v = 8.5; s20 = SG - .9 + v * (u - t); karts = {20: drive(u, 20, s20, 2.35 + .35 * hump(u_of(u, t - .5, t + .4)) - 1.0 * u_of(u, t + .3, t + 1.3), roll=-.10 * hump(u_of(u, t - .3, t + .3)))}; B.eyes(20, gaze=(.9 * np.sign(t - u), 0), lid=.34, scowl=.5, look=(-.9 * hump(u_of(u, t - .8, t + .7)), 0))
    G = [k for k in CFG["outs"][1][0]]
    for i, (k, tt) in enumerate(zip(G, T)):
        r = after(u, tt - .55); s = SG - 9.0 + 21.0 * (u - tt + .30) - 3.2 * r ** 2 * (r < 2); lat = 1.6 - .35 * (i % 2) - 9.5 * r ** 1.7; air = 1.6 * hump(u_of(u, tt + .02, tt + .95)); karts[k] = drive(u, k, s, lat, roll=.16 * hump(u_of(u, tt - .5, tt + .4)), air=air, pitch=.25 * np.sin(np.pi * 2 * u_of(u, tt + .02, tt + .95)))
    x = u / u[-1]; e = ease(u_of(u, t + .25, t + 1.0)); c = tp_arr(SG - 9.6 + 3.4 * ease(u_of(u, 0, t)) - 6.4 * e, 1.4 + .4 * e, 1.0 + .9 * e); tgt = tp_arr(SG + .5, 2.9 - 3.5 * e, 1.55 - .55 * e); return make("c_sign", f, ta, karts, look(c, tgt, 26.0 - 6 * e), [(t, .02, .12)] + [(q, .02, .12) for q in T], preset=sunset(S0, 160, 14.0), bank=.03 - .06 * e, **B.props(), warm=.05)


# ====================================================================================== the slipstream
SW = 4330.0
TOW = [10, 8, 6]


def _tow(name, u):
    """41 and the three behind it; at `aside` it steps to the right, and there is the wall."""
    ta_ = at_ev(name, "aside"); T = [at_ev(name, "tyres", i) for i in range(3)]; v = 24.0; run = SW - 1.3 + v * (u - T[0]); w = ease(u_of(u, ta_, ta_ + .42)); karts = {41: drive(u, 41, run + 2.6 + 1.0 * after(u, ta_), 2.9 * w + .06 * np.sin(5 * u), roll=-.10 * hump(u_of(u, ta_, ta_ + .5)))}; lat3 = (-.0, -.95, .85)
    for i, k in enumerate(TOW):
        t = T[i]; road = drive(u, k, SW - 1.3 + v * np.clip(u - t, None, 0) + np.clip(t - T[0] - np.clip(u - T[0], 0, None), 0, None) * 0, lat3[i] * u_of(u, t - .7, t) + .05 * np.sin(5 * u + i))
        karts[k] = flip(u, k, road, t, (3.0 + .5 * i, (1.0, -2.6, 2.8)[i], 7.5 + .7 * i), (-5.0, (7, -9, 9)[i], 2.0 * (-1) ** i))
    return karts, T, ta_, run


def tow_plan():
    """In front of the leader of the train: three noses behind his ears."""
    f, ta, u = shot_frames("d_tow"); m = len(u); B = Kitbag(m); v = 24.0; run = S0 + v * u; karts = {41: drive(u, 41, run, .06 * np.sin(5 * u))}; x = u / u[-1]
    for i, k in enumerate(TOW):
        karts[k] = drive(u, k, run - 2.15 * (i + 1) + .10 * np.sin(6 * u + i), .10 * np.sin(4 * u + 1.7 * i))
    karts.update(pack(u, run, [(k, 13.0 + 2.3 * i, (2.8, -2.6, .3)[i % 3]) for i, k in enumerate((44, 5, 4, 3, 2, 1))], .3, .8)); q = ease(u_of(x, .62, .80)); B.eyes(41, gaze=(.9 * q - .3, .3 * q), lid=.18 + .14 * q, scowl=.35 + .5 * q, look=(-.45 * q, .05 * q)); a = .95 - 1.05 * ease(x); Rr = 6.6 - 3.7 * ease(x); return make("d_tow", f, ta, karts, look(tp_arr(run - 2.0 * (1 - x) + Rr * np.cos(a), Rr * np.sin(a), .62 + .5 * (1 - x)), tp_arr(run - 2.4 * (1 - x) - .3, 0, .72), 24.0 + 8 * x), shake(26), preset=sunset(S0, 150, 12.0), bank=.12 - .16 * x, **B.props(), fill_light=np.full(m, .3))


def tyres_plan():
    """Behind the wall of tyres, a little above it. He steps aside; three do not."""
    f, ta, u = shot_frames("d_hit"); m = len(u); B = Kitbag(m); karts, T, t0, run = _tow("d_hit", u); rng = np.random.default_rng(5); lat3 = (0.0, -.95, .85)
    for i in range(NT):
        c, r = i % 5, i // 5; x0 = (c - 2) * .80; h = min(range(3), key=lambda j: abs(lat3[j] - x0) + .3 * j) if c not in (0, 4) else (1 if c == 0 else 2); t = T[h] + rng.uniform(0, .05); q = after(u, t); vv = np.array([rng.uniform(5, 13), rng.uniform(-5, 5) + 2 * np.sign(x0), rng.uniform(4, 9)]); z0 = .16 + .30 * r; z = z0 + vv[2] * q - 4.9 * q ** 2; g = np.maximum(z, .16); s = SW + .4 + vv[0] * np.minimum(q, 2) * .8; F = on_track(s, x0 + vv[1] * q * .7, g, pitch=rng.uniform(4, 9) * np.minimum(q, 1.4), roll=rng.uniform(-6, 6) * np.minimum(q, 1.4)); B.O[f"ty{i}"] = F.put(scale=1.10)
    x = u / u[-1]; karts.update({k: drive(u, k, run - 27.0 - 8.0 * i, (3.4, -3.8)[i % 2] + .1 * np.sin(3 * u + i)) for i, k in enumerate((44, 22, 16, 5, 4, 3))}); e = ease(u_of(u, 0, T[0])); c = tp_arr(SW + 6.6 + .9 * x, -2.0 + 1.2 * e, 1.45 + .35 * x); return make("d_hit", f, ta, karts, look(c, tp_arr(np.full(m, SW - 1.2), .2, .72 + .35 * e), 26.0), [(t, .055, .18) for t in T], preset=sunset(S0, 30, 12.0), bank=-.05 + .08 * x, **B.props())


# =========================================================================================== the puddle
SP = 4260.0
WET = [5, 4, 3]


def _wet(name, u):
    t = at_ev(name, "splash"); T = [at_ev(name, "washed", i) for i in range(3)]; v = 20.0; run = SP + v * (u - t); w = ease(u_of(u, t - 1.0, t - .1)); karts = {44: drive(u, 44, run, 2.6 - 1.5 * w + 1.2 * ease(u_of(u, t + .3, t + 1.4)), roll=.05 * hump(u_of(u, t - .1, t + .5)))}
    crest = 1.0 - 2.6 * after(u, t) ** .85                          # where the crest is, across the road
    for i, k in enumerate(WET):
        lat0 = (-.5, -2.1, -3.5)[i]; gap = (1.0, -.9, .9)[i]; q = after(u, T[i]); lat = lat0 - 5.2 * q ** 1.15; karts[k] = drive(u, k, run - gap, lat, air=1.5 * hump(u_of(q, 0, 1.0)) + .5 * u_of(q, 0, .3) * (q < 1), roll=-1.1 * ease(u_of(q, 0, .7)) - 2.2 * q, spin=1.6 * q)
    return karts, T, t, run, crest


def puddle_plan():
    """Low, at the edge of the water: he has seen it too, and he smiles."""
    f, ta, u = shot_frames("e_pud"); m = len(u); B = Kitbag(m); karts, T, t, run, _ = _wet("e_pud", u); B.O["puddle"] = on_track(np.full(m, SP), .3, 0.0).put(); B.eyes(44, gaze=(-.1, -.4), lid=.36, scowl=.55, look=(.10, -.05)); karts.update(pack(u, run, [(k, 7.0 + 2.2 * i, (3.0, -1.0, 1.2)[i % 3]) for i, k in enumerate((22, 16, 2, 1, 45))], .2, .7)); x = u / u[-1]; w0 = ease(u_of(u, t - 1.0, t - .1)); return make("e_pud", f, ta, karts, look(tp_arr(run + 5.4 - 1.0 * x, 1.0 - .6 * x, .95), tp_arr(run - .1, 2.6 - 1.5 * w0, .62), 28.0), shake(14, .12, .006), preset=sunset(S0, 25, 10.0), bank=.05 - .05 * x, **B.props(), fill_light=np.full(m, .35))


def wave_plan():
    """The wave stands up, breaks to the left, and takes three karts along."""
    f, ta, u = shot_frames("e_wave"); m = len(u); B = Kitbag(m); karts, T, t, run, crest = _wet("e_wave", u); q = after(u, t); B.O["puddle"] = on_track(np.full(m, SP), .3, 0.0).put(); up = ease(u_of(q, 0, .30)) * (1 - .55 * ease(u_of(q, 1.9, 2.9))); B.O["wave"] = on_track(np.maximum(run - .4, SP), crest - .2, -.05).put(vis=q > 0); B.K["wave"] = np.stack([np.maximum(.35 + .65 * up, .05), np.maximum(.45 + .55 * up, .05), np.maximum(up, .05)], 1); karts.update({k: drive(u, k, run - 9.0 - 2.4 * i, (3.2, 1.4)[i % 2] + .1 * np.sin(3 * u + i)) for i, k in enumerate((22, 16, 2, 1, 45))}); x = u / u[-1]; back = ease(u_of(u, t - .1, t + .5)); c = tp_arr(run + 8.0 + .8 * x, -2.2 - .9 * x, 1.25 + .7 * back); return make("e_wave", f, ta, karts, look(c, tp_arr(run - .4, -1.3 - .9 * back - 1.6 * x, .95), 23.0), [(t, .05, .25)] + [(z, .03, .14) for z in T], preset=sunset(S0, 150, 13.0), bank=.10 * np.sin(1.3 * u), **B.props())


# ============================================================================================= the fence
SF = 4300.0


def stare_plan():
    """Two helmets, eye to eye. It takes far too long."""
    f, ta, u = shot_frames("f_stare"); m = len(u); B = Kitbag(m); run = S0 + 20.0 * u; x = u / u[-1]; karts = {2: drive(u, 2, run + .05 * np.sin(3 * u), -.73 - .03 * np.sin(4 * u)), 1: drive(u, 1, run + .05 * np.sin(3 * u + 2), .73 + .03 * np.sin(4 * u))}; karts.update(pack(u, run, [(k, 9.0 + 2.2 * i, (3.3, 2.0, 3.8)[i % 3]) for i, k in enumerate((45, 13, 47, 7, 46))], .2, .7)); tw = .05 * np.sin(26 * u) * (np.sin(5 * u) > .3); B.eyes(2, gaze=(.85, 0), lid=.30 + .14 * x + tw, scowl=1.0, look=(-.62, 0)); B.eyes(1, gaze=(-.85, 0), lid=.30 + .14 * x - tw, scowl=1.0, look=(.62, 0)); return make("f_stare", f, ta, karts, look(tp_arr(run + 3.5 - .9 * ease(x), 0.0, .92), tp_arr(run - .3, 0, .74), 28.0 + 3 * ease(x)), shake(18, .13, .004), preset=sunset(S0, 150, 12.0), bank=.05 * np.sin(1.5 * u), **B.props(), fill_light=np.full(m, .45))


def fence_plan():
    """Behind the fence. Nothing; then two holes, each with the outline of a kart."""
    f, ta, u = shot_frames("f_out"); m = len(u); B = Kitbag(m); T = [at_ev("f_out", "fence", i) for i in range(2)]; F = on_track(np.full(m, SF), -2.3, 0.0, turn=0.0); hit = u >= T[0]; q = after(u, T[0]); B.O["fence"] = F.put(vis=~hit); B.O["fence_x"] = on_track(np.full(m, SF), -2.3, 0.0, pitch=-.10 * np.sin(24 * q) * np.exp(-q / .2)).put(vis=hit); v = 22.0; karts = {}
    for k, t, d in zip((2, 1), T, (-1.05, 1.05)):
        road = drive(u, k, SF - .2 + v * (u - t), -2.3 + d); karts[k] = splice(road, flip(u, k, road, t + .06, (15.0, d * 3.2, 5.5), (-4.0, d * 7, d * 2)), u > t + .06)
    karts.update({k: drive(u, k, SF - 18.0 + v * u - 2.6 * i, 3.0 + weave(u, k, .3, .7)) for i, k in enumerate((45, 13, 47, 7, 46, 22, 16))}); x = u / u[-1]; return make("f_out", f, ta, karts, look(tp_arr(SF + 7.4 + .5 * x, -1.5 - .3 * x, 1.0 + .35 * x), tp_arr(np.full(m, SF), -1.9, 1.15), 21.0), [(t, .06, .2) for t in T], preset=sunset(S0, 30, 12.0), bank=.03 - .05 * x, **B.props())


# =============================================================================================== the die
SD = 4270.0
BOWL = [13, 47, 7, 46]


def dice_plan():
    """45 throws it over his shoulder, high."""
    f, ta, u = shot_frames("g_dice"); m = len(u); B = Kitbag(m); run = S0 + 21.0 * u; karts = {45: drive(u, 45, run, .2)}; karts.update(pack(u, run, [(k, 7.0 + 1.6 * i, (2.0, -1.7, .4, 3.4)[i % 4]) for i, k in enumerate(BOWL + [22, 16])], .3, .8)); t = at_ev("g_dice", "throw"); q = after(u, t); rise = ease(u_of(u, .02, .30)); F = Frame(tp_arr(run - .45 - 6.5 * q, .2 + .4 * q, 1.95 * rise + .1 + .10 * np.sin(9 * u) * (q == 0) + 5.0 * q - 3.0 * q ** 2), rot(2.4 * u + 7 * q, 1.1 * u, 5 * q)); B.O["die"] = F.put(scale=np.maximum(.42 * rise + .58 * u_of(q, 0, .5), .02)); B.eyes(45, gaze=(0, .5), lid=.04, scowl=-.2, look=(.1, .22)); x = u / u[-1]; return make("g_dice", f, ta, karts, look(tp_arr(run + 3.9, -1.1 + .5 * x, .72), tp_arr(run - .6, .15, 1.30), 26.0), shake(12), preset=sunset(S0, 150, 12.0), bank=-.07 + .08 * x, **B.props(), fill_light=np.full(m, .4))


def four_plan():
    """It bounces, stands still, four looks up; and it does not move for anybody."""
    f, ta, u = shot_frames("g_four"); m = len(u); B = Kitbag(m); t = at_ev("g_four", "four"); T = [at_ev("g_four", "bowled", i) for i in range(4)]; r = np.clip(t - u, 0, None); T0 = .34; h = 2.3 * np.abs(np.sin(np.pi * r / T0)) * (.35 + r); jolt = sum(.10 * hump(u_of(u, z, z + .16)) for z in T); B.O["die"] = Frame(tp_arr(SD + 9.0 * r + .35 * sum(ease(u_of(u, z, z + .12)) for z in T), -.1 + 1.0 * r, .86 + h + jolt), rot(-6.5 * r, 3.0 * r, .30 + 2.0 * r)).put(); v = 23.0; karts = {}
    for i, (k, z) in enumerate(zip(BOWL, T)):
        lat = (.4, -.7, .7, -.2)[i]; road = drive(u, k, SD - 1.7 + v * np.clip(u - z, None, 0), lat + weave(u, k, .10, 1.0) * np.clip(z - u, 0, 1)); sg = np.sign(lat); karts[k] = flip(u, k, road, z, (10.0 + i, sg * (3.0 + .8 * i), 8.0 + .5 * i), (-6.0, sg * (8 + i), sg * 2.5))
    karts.update({k: drive(u, k, SD - 20.0 + v * u - 2.6 * i, (3.7, -3.7)[i % 2]) for i, k in enumerate((TY, 22, 16, 38))}); x = u / u[-1]; e = ease(u_of(u, t - .1, t + .5)); return make("g_four", f, ta, karts, look(tp_arr(SD + 5.6 + .6 * x, 2.1 - .6 * x, 2.9 + .5 * e), tp_arr(SD - 1.0 + .2 * x, -.1, 1.05 + .3 * u_of(u, T[0], T[3])), 23.0), [(t, .03, .12), *((z, .05, .16) for z in T)], preset=sunset(S0, 150, 13.0), bank=.06 - .10 * x, **B.props())


# ================================================================================================ racing
def lead2_plan():
    """Four in front, hardly a hand between them; the first place changes twice."""
    f, ta, u = shot_frames("h_lead"); m = len(u); B = Kitbag(m); run = S0 + 27.0 * u; t = at_ev("h_lead", "swap"); w = path(u, [0, .5, t, t + .8, u[-1] + .1], [0, .8, -.9, .7, 1.0]); karts = {M1: drive(u, M1, run + 1.0 * w, -.95 + .15 * np.sin(4 * u), roll=.03 * np.sin(5 * u)), H1: drive(u, H1, run - 1.0 * w, .75 + .15 * np.sin(4 * u + 2), roll=.03 * np.sin(5 * u + 1)), 31: drive(u, 31, run - 2.3 + 1.7 * hump(u_of(u, .5, 2.7)), 2.55 - .2 * np.sin(3 * u), roll=-.05 * hump(u_of(u, .5, 2.7))), 27: drive(u, 27, run - 4.6 + .4 * np.sin(2 * u), -2.4)}; karts.update(field(u, run, [41, 44, 23, 35, 22, 16, 20], 9.0, 2.0)); x = u / u[-1]; B.eyes(M1, gaze=(.6 * np.sin(2.2 * u), 0), lid=.22, scowl=1.0, look=(-.25 * np.sin(2.2 * u), 0)); B.eyes(H1, gaze=(-.6 * np.sin(2.2 * u + .5), 0), lid=.22, scowl=1.0, look=(.25 * np.sin(2.2 * u + .5), 0)); B.eyes(31, gaze=(-.7, 0), lid=.15, scowl=.8, look=(.3, 0)); a = -.75 + 1.35 * ease(x); Rr = 6.4 - 1.3 * np.sin(np.pi * x); return make("h_lead", f, ta, karts, look(tp_arr(run + Rr * np.cos(a), .4 + Rr * np.sin(a) * .8, .40 + .3 * x), tp_arr(run - .5, .4, .55), 27.0), shake(24), preset=sunset(S0, 150, 12.0), bank=.16 * np.sin(1.7 * u + .4), **B.props(), fill_light=np.full(m, .3))


def mid_plan():
    """23 dives inside two of them, two wheels on the kerb."""
    f, ta, u = shot_frames("h_mid"); run = S0 + 40 + 25.0 * u; x = u / u[-1]; w = ease(x); karts = {35: drive(u, 35, run, .9), 22: drive(u, 22, run - 1.2, -.9 + .5 * w), 23: drive(u, 23, run - 4.2 + 8.0 * w, 3.0 + .9 * hump(x), roll=.13 * hump(x)), 16: drive(u, 16, run - 4.5 + 1.5 * w, -3.0 - .4 * w), 41: drive(u, 41, run + 5.5, .2), 44: drive(u, 44, run + 8.0, -1.2)}; karts.update(field(u, run, [20, 45, 48, 38], 8.0, 2.0)); return make("h_mid", f, ta, karts, look(tp_arr(run + 5.6 - .8 * x, 5.2, .55), tp_arr(run - 1.6 + 2.6 * w, 1.9, .50), 24.0), shake(10, .12, .012), preset=sunset(S0, 200, 12.0), bank=-.16 + .10 * x)


def low_plan():
    """The camera on the tarmac: they go over it and on both sides."""
    f, ta, u = shot_frames("h_low"); s0 = S0 + 60; v = 22.0; run = s0 + v * u; sc = s0 + 13.0; G = [(30, 0, -1.8), (42, .8, 0.0), (43, -.4, 1.8), (15, -4.0, -.9), (28, -4.6, 1.0), (32, -8.0, -2.4), (25, -8.4, 2.3), (48, -11.8, -.8), (38, -12.2, .9), (20, -16.0, 2.0), (45, -16.5, -2.2)]; sw = hump(u_of(u, .2, 1.4)); karts = {k: drive(u, k, run + d + (1.2 * sw if k in (43, 15, 32, 38) else 0), lat * (1 + .8 * u_of(run + d, sc - 9, sc - 1) * (abs(lat) < 1.2)) + (.9 if lat == 0 else 0) * u_of(run, sc - 9, sc - 1)) for k, d, lat in G}; return make("h_low", f, ta, karts, look(tp_arr(sc + 1.2 * u, 0.0, .22 + .20 * u), tp_arr(sc - 9.0 + 2 * u, 0, .62), 26.0), shake(14, .1, .014), preset=sunset(S0, 160, 9.0), bank=.10 * np.sin(4 * u))


def climb_plan():
    """Behind 17: left, right, through the middle; with every one he passes he is one place up."""
    f, ta, u = shot_frames("h_climb"); m = len(u); B = Kitbag(m); v = 24.0; run = S0 + v * u; ty = run - 2.0 + 9.0 * u; ts = np.linspace(0, u[-1], 7); karts = {TY: drive(u, TY, ty, path(u, ts, [0, 1.1, -1.1, 1.2, -1.0, 1.0, .1]), roll=.06 * np.sin(6 * u))}; W = [42, 43, 30, 15, 28, 32, 25, 38, 48, 45, 20, 16]; side = (-1.35, 1.35)
    for i, k in enumerate(W):
        t = (i + .8) * u[-1] / 12.5; s = run - 2.0 + 9.0 * t; karts[k] = drive(u, k, s, (np.interp(t, ts, [0, 1.1, -1.1, 1.2, -1.0, 1.0, .1]) + (1.75 if i % 2 == 0 else -1.75)) + .08 * np.sin(3 * u + i))
    B.eyes(TY, gaze=(0, 0), lid=.2, scowl=1.0); x = u / u[-1]; c = tp_arr(ty - 5.2 + .8 * x, .5 * np.sin(2 * u), 1.75 - .25 * x); return make("h_climb", f, ta, karts, look(c, tp_arr(ty + 4.0, .25 * karts[TY][:, 8] * 0, .60), 21.0), shake(24, .12, .012), preset=sunset(S0, 30, 11.0), bank=.12 * np.sin(6 * u / u[-1] * 2.6), **B.props())


# ============================================================================================ the harpoon
MUZZLE = (.56, .55, 1.08)


def armed(B, karts, on=1.0, loaded=True):
    """The launcher on the shoulder of 29."""
    m = B.m; F = here(m); B.wear(HARP, ["gun"], {"gun": F.put(scale=np.maximum(on, .02), vis=np.broadcast_to(np.asarray(on) > .02, (m,)))}); W = frame_of(karts[HARP]); return W


def bolt(B, a, b, w, sag=.25, vis=True, rope=True):
    """The bolt on its way from a to b (w 0..1), the rope behind it."""
    m = B.m; tip = blend(a, b, w); d = b - a; d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); yaw = np.arctan2(-d[:, 0], d[:, 1]); B.O["bolt"] = Frame(tip - d * 1.0, rot(np.arcsin(np.clip(d[:, 2], -1, 1)), 0 * yaw, yaw)).put(vis=vis)
    if rope:
        B.O["rope"] = obj(m, np.zeros((m, 3)), vis=vis); L = np.linalg.norm(tip - a, axis=1); B.S["rope"] = chain(a, tip - d * 1.0 * np.minimum(L, 1)[:, None], NR, np.broadcast_to(sag, (m,)) * np.minimum(L / 6, 1))
    return tip


def show_plan():
    """A comment, and something unfolds on the shoulder."""
    f, ta, u = shot_frames("y_show"); m = len(u); B = Kitbag(m); run = S0 + 21.0 * u; karts = {HARP: drive(u, HARP, run, 0.0)}; karts.update(pack(u, run, [(k, 8.0 + 2.2 * i, (2.6, -2.6, .6)[i % 3]) for i, k in enumerate((43, 42, 30, 9, 21, 34))], .3, .7)); t = 1.35; on = ease(u_of(u, t, t + .28)) * (1 + .25 * np.sin(18 * after(u, t + .1)) * np.exp(-after(u, t + .1) / .15)); W = armed(B, karts, on); B.wear(HARP, ["bolt"], {"bolt": here(m).put((.56, .10, 1.08), vis=on > .5)}); B.eyes(HARP, gaze=(.6 * np.where(u < t, 0, 1), .2 * (u > t)), lid=.10 + .15 * (u > t + .4), scowl=-.3 + 1.1 * u_of(u, t + .4, t + .8), look=(-.35 * hump(u_of(u, t, t + 1.0)), .05)); x = u / u[-1]; e = ease(x); a = -.35 + .85 * e; Rr = 4.4 - .9 * e; return make("y_show", f, ta, karts, look(tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .85 + .25 * e), tp_arr(run - .1, .12, .78), 30.0), [(t + .25, .02, .12)] + shake(18, .14, .006), preset=sunset(S0, 150, 12.0), bank=.06 - .10 * e, **B.props(), fill_light=np.full(m, .4))


def _pull(name, u, pre):
    """29 behind, 34 and 21 in front; they are hooked and yanked back, over the camera."""
    m = len(u); v = 23.0; run = S0 + v * u; T = [at_ev(name, "yank", i) for i in range(2)]; karts = {HARP: drive(u, HARP, run, .1 * np.sin(2 * u))}
    for i, (k, t) in enumerate(zip((34, 21), T)):
        lat = (-1.5, 1.6)[i]; q = after(u, t); s = run + 10.5 - i * 1.0 - 34.0 * q ** 1.25; karts[k] = drive(u, k, s, lat * (1 + .5 * q) + weave(u, k, .10, .9), air=2.6 * hump(u_of(q, 0, .85)), pitch=.7 * hump(u_of(q, 0, .9)), roll=(-1) ** i * (3.4 * q), spin=(-1) ** i * 2.2 * q); fix = karts[k][:, 3]; karts[k][:, 3] = np.where(q > 0, np.interp(t, u, fix) + (-1) ** i * 1.6 * q, fix)
    return karts, T, run


def pull_plan():
    """Over his shoulder: aim, shot, and the rope is tight."""
    f, ta, u = shot_frames("y_pull"); m = len(u); B = Kitbag(m); karts, T, run = _pull("y_pull", u, True); karts.update({k: drive(u, k, run + 17.0 + 2.4 * i, (2.4, -.6, -2.8)[i % 3]) for i, k in enumerate((43, 42, 30, 9))}); W = armed(B, karts); a, h = at_ev("y_pull", "shot0"), at_ev("y_pull", "hook0"); P0 = W.at(MUZZLE); P1 = frame_of(karts[34]).at((0, -.95, .45)); w = u_of(u, a, h); fly = u >= a; bolt(B, P0, P1, np.where(fly, w, 0.0), .35 * (1 - .8 * u_of(u, h, h + .2)), True, True); B.O["rope"][:, 7] = fly; B.eyes(HARP, gaze=(0, .1), lid=.3, scowl=.8); e = ease(u_of(u, .1, a)); c = W.at(np.stack([-1.4 + 1.0 * e, -3.6 + .7 * e, 1.75 - .1 * e], 1)); return make("y_pull", f, ta, karts, look(c, tp_arr(run + 7.0, -.5 * e, .75), 25.0 + 4 * u_of(u, a, h)), [(a, .03, .12), (h, .02, .10)] + shake(30, .13, .006), preset=sunset(S0, 30, 11.0), bank=-.04 + .07 * e, **B.props())


def two_plan():
    """Behind 29: one flies back on the left of the camera, one on the right."""
    f, ta, u = shot_frames("y_two"); m = len(u); B = Kitbag(m); karts, T, run = _pull("y_two", u, False); karts.update({k: drive(u, k, run + 18.0 + 2.4 * i, (2.4, -.6, -2.8)[i % 3]) for i, k in enumerate((43, 42, 30))}); karts[9] = drive(u, 9, run + 14.0, .2); W = armed(B, karts); P0 = W.at(MUZZLE); second = u >= T[1] - .30; k1, k2 = (frame_of(karts[k]).at((0, -.95, .45)) for k in (34, 21)); P1 = np.where(second[:, None], k2, k1); w = np.where(second, u_of(u, T[1] - .30, T[1]), 1.0); on = np.where(second, u < T[1] + .34, u < T[0] + .34); bolt(B, P0, P1, w, .06, on); x = u / u[-1]; return make("y_two", f, ta, karts, look(tp_arr(run - 4.4, .15 * np.sin(3 * u), 1.55), tp_arr(run + 6.0, 0, 1.0), 22.0), [(t, .04, .16) for t in T] + [(t + .30, .05, .18) for t in T], preset=sunset(S0, 30, 11.0), bank=.08 * np.sin(4 * u), **B.props())


def face_plan():
    """The third one comes back too well."""
    f, ta, u = shot_frames("y_face"); m = len(u); B = Kitbag(m); run = S0 + 22.0 * u; karts = {HARP: drive(u, HARP, run, 0.0, pitch=.18 * hump(u_of(u, at_ev("y_face", "face"), at_ev("y_face", "face") + .5)))}; h, t = at_ev("y_face", "hook2"), at_ev("y_face", "face"); gap = 8.5 - 7.35 * ease(u_of(u, h, t), "in"); q = after(u, t); s = run + gap - 9.0 * q; r9 = drive(u, 9, s, .05 + 1.6 * q, air=.62 * ease(u_of(u, h + .1, t)) + 5.2 * q - 4.9 * q ** 2, pitch=.55 * ease(u_of(u, h, t)) + 4.2 * q, roll=1.5 * q); r9[:, 3] = karts[HARP][:, 3]; karts[9] = r9; W = armed(B, karts); bolt(B, W.at(MUZZLE), frame_of(r9).at((0, -.95, .45)), np.ones(m), .05, u < t); B.eyes(HARP, gaze=(0, .2), lid=np.where(u < h + .25, .24, 0), scowl=np.where(u < h + .25, .6, -1.0), look=(0, .10 * u_of(u, h, t) + .30 * kick(u, t, .3))); B.off(9, "wheel_RL", on=u >= t); wx = np.stack([.0 * u, -.20 + 0 * u, .86 + 0 * u], 1); B.wear(HARP, ["blind"], {"blind": here(m).put(wx, (0, 0, np.pi / 2 + 0 * u), 1.3, u >= t)}); karts.update(pack(u, run, [(k, 8.0 + 2.2 * i, (2.8, -2.8)[i % 2]) for i, k in enumerate((43, 42, JET))], .2, .6)); x = u / u[-1]; a = 1.12 + .15 * x; Rr = 5.6 - 1.9 * ease(u_of(u, h, t + .4)); return make("y_face", f, ta, karts, look(tp_arr(run + 1.2 + Rr * np.cos(a), Rr * np.sin(a), 1.0 + .2 * x), tp_arr(run + 2.1 - 1.9 * ease(u_of(u, h, t + .1)), 0, .90 + .5 * hump(u_of(q, 0, 1))), 23.0 + 7 * ease(u_of(u, h, t + .3))), [(t, .08, .3)], preset=sunset(S0, 190, 12.0), bank=-.05 + .09 * x, **B.props(), fill_light=np.full(m, .35))


# =============================================================================================== the jet
def boosters(B, u, on, fire):
    """Two turbines and a rocket on 18."""
    m = len(u); F = here(m); on, fire = (np.broadcast_to(np.asarray(a, float), (m,)) for a in (on, fire)); v = on > .02; k = np.maximum(on, .02); N = ["jet_r", "jet_l", "fan_r", "fan_l", "rocket", "pl_r", "pl_l", "pl_m"]; O = {}
    for c, sg in (("r", 1), ("l", -1)):
        P = (sg * .98, -.10, .46); O[f"jet_{c}"] = F.put(P, scale=k, vis=v); O[f"fan_{c}"] = F.put((P[0], .22, P[2]), (0 * u, 30 * u * (.3 + fire), 0 * u), k, v); O[f"pl_{c}"] = F.put((P[0], -.75, P[2]), vis=fire > .03); B.K[f"pl_{c}"] = np.stack([.8 + .5 * fire, np.maximum(fire * (1 + .16 * np.sin(47 * u + sg)), .03), .8 + .5 * fire], 1)
    O["rocket"] = F.put((0, -.62, 1.36), scale=.85 * k, vis=v); O["pl_m"] = F.put((0, -1.48, 1.36), vis=fire > .03); B.K["pl_m"] = np.stack([.9 + .5 * fire, np.maximum(1.1 * fire * (1 + .16 * np.sin(53 * u)), .03), .9 + .5 * fire], 1); B.wear(JET, N, O)


def jet_plan():
    """Two comments, two turbines, one rocket; and under the visor nobody who has ever driven."""
    f, ta, u = shot_frames("z_jet"); m = len(u); B = Kitbag(m); run = S0 + 16.0 * u; karts = {JET: drive(u, JET, run, .12 * np.sin(2.5 * u), roll=.03 * np.sin(4 * u))}; karts.update(pack(u, run, [(k, 9.0 + 2.2 * i, (2.8, -2.6, .6)[i % 3]) for i, k in enumerate((43, 42, 30))], .3, .7)); t = .95; on = ease(u_of(u, t, t + .3)) * (1 + .2 * np.sin(18 * after(u, t + .1)) * np.exp(-after(u, t + .1) / .15)); boosters(B, u, on, .22 * u_of(u, t + .3, t + .5) * (1 + .3 * np.sin(9 * u))); lost = u_of(u, 2.2, 2.5); B.eyes(JET, gaze=(np.where(u < 2.2, .3 * np.sin(2 * u), .9 * np.sign(np.sin(6.5 * u))), .1), lid=.02, scowl=-.7 * lost, look=(.45 * np.sin(3.2 * u) * lost, -.03)); x = u / u[-1]; e = ease(x); a = .75 - 1.2 * e; Rr = 5.0 - 1.7 * e; return make("z_jet", f, ta, karts, look(tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .80 + .25 * e), tp_arr(run - .1, 0, .88), 25.0 + 4 * e), [(t + .25, .02, .12)] + shake(28, .14, .005), preset=sunset(S0, 150, 12.0), bank=-.05 + .10 * e, **B.props(), fill_light=np.full(m, .45))


def zig_plan():
    """Full power. It uses all of the road, and a little more."""
    f, ta, u = shot_frames("z_zig"); m = len(u); B = Kitbag(m); t = max(at_ev("z_zig", "ignite"), .02); q = after(u, t); v = 24.0; run = S0 + v * u; s = run + 1.0 * q + 2.0 * ease(u_of(q, 0, .4)); lat = np.sin(5.2 * q) * (1.0 + 1.15 * q); lat = np.clip(lat, -4.4, 4.4); karts = {JET: drive(u, JET, s, lat, roll=-.35 * np.cos(5.2 * q) * u_of(q, 0, .4), pitch=.10 * np.sin(11 * q), spin=.35 * np.cos(5.2 * q + .6) * u_of(q, 0, .4))}; dodge = [(43, 13.0, 3.0), (42, 15.5, -3.2), (30, 16.0, .6), (15, 19.0, -1.4), (28, 21.0, 2.8), (32, 24.0, -3.2)]
    for i, (k, d, l0) in enumerate(dodge):
        karts[k] = drive(u, k, run + d - 3.5 * u, l0 + np.sign(l0) * 1.3 * ease(u_of(u, .5 + .25 * i, 1.0 + .25 * i)))
    boosters(B, u, 1.0, .2 + .9 * u_of(q, 0, .12)); B.eyes(JET, gaze=(.9 * np.sign(np.sin(9 * u)), 0), lid=0.0, scowl=-1.0, look=(.5 * np.sin(5.2 * q + 1), .05)); x = u / u[-1]; B.lamp("glow", frame_of(karts[JET]).at((0, -2.6, .8)), 500 * u_of(q, 0, .1)); a = .45 + .3 * np.sin(2 * u); return make("z_zig", f, ta, karts, look(tp_arr(s + 6.2 - .5 * x, 1.5 * np.sin(1.5 * u), 1.05), blend(tp_arr(s, 0, .75), frame_of(karts[JET]).P + [0, 0, .7], np.full(m, .55)), 26.0), [(t, .06, .25)] + shake(28, .11, .016), preset=sunset(S0, 150, 11.0), bank=.16 * np.sin(5.2 * q - .5), **B.props(), fill_light=np.full(m, .3))


def off_plan():
    """Off the road, up a bank of air, straight into the evening."""
    f, ta, u = shot_frames("z_off"); m = len(u); B = Kitbag(m); t = at_ev("z_off", "ramp"); s0 = S0 + 60; v = 26.0; q = after(u, t - .15); s = s0 + v * u; lat = 1.5 + 2.6 * u + 9.0 * q ** 1.4; up = 15.0 * q ** 1.7; karts = {JET: drive(u, JET, s, lat, air=up, pitch=1.05 * ease(u_of(q, 0, .55)), roll=.5 * np.sin(6 * u) + 2.4 * q ** 2)}; karts.update(field(u, s0 + 22.0 * u, [43, 42, 30, 15, 28, 32], 5.0, 2.0)); boosters(B, u, 1.0, 1.25); P = frame_of(karts[JET]).P; B.lamp("glow", P + [0, 0, -.6], np.full(m, 700.0)); e = ease(u_of(u, t - .2, u[-1])); c = tp_arr(s0 + 11.0 + 12.0 * u, -2.4, .7 + .3 * u); return make("z_off", f, ta, karts, look(c, P + [0, 0, .5], 22.0 + 24 * e), [(t, .05, .2)] + shake(16, .1, .015), preset=sunset(S0, 200, 11.0), bank=.12 * e, **B.props())


SPACE = {"stops": [[-5, "#0A0B1E"], [20, "#0A0B1E"], [90, "#07081A"]], "stops_away": [[-5, "#0A0B1E"], [20, "#0A0B1E"], [90, "#07081A"]]}
Z0 = 700.0


def _space(u, s=4270.0):
    """A place far above the road, where every direction the camera looks in is up."""
    m = len(u); return np.broadcast_to(track_frame(s)[0][0] + [0, 0, Z0], (m, 3)).copy(), heading_at(s)


def orbit_kart(u, P, R):
    """18 anywhere, any way up."""
    m = len(u); g = np.full(m, track_frame(4270.0)[0][0, 2]); F = Frame(P, R); a, b, c = euler(R); r = np.zeros((m, 10)); r[:, :2] = P[:, :2]; r[:, 2] = g; r[:, 3], r[:, 5], r[:, 6] = c, a, b; r[:, 4] = P[:, 2] - g; return r


def space_plan():
    """The planet, and something very small that leaves it; then it is not small any more."""
    f, ta, u = shot_frames("z_space"); m = len(u); B = Kitbag(m); C, H = _space(u); x = u / u[-1]; up = np.array([0, 0, 1.0]); r_ = np.array([H[1], -H[0], 0.0]); d = H * .80 + up * .60; e2 = np.cross(r_, d); planet = C + d * 170.0 - e2 * 26.0; e = ease(x); near = 40.0 * (1 - e) ** 1.6 + 6.0 - 1.2 * x; P = C + d * near[:, None] + e2 * ((-9.0 * (1 - e) ** 1.4 + .35)[:, None]) + r_ * ((-7.0 * (1 - e) ** 1.3 + .1)[:, None]); fw = -d * .55 + e2 * .75 + r_ * .35; fw /= np.linalg.norm(fw); y = np.broadcast_to(fw, (m, 3)); zz = np.cos(1.6 * u)[:, None] * -d + np.sin(1.6 * u)[:, None] * r_; xx = np.cross(y, zz); xx /= np.linalg.norm(xx, axis=1, keepdims=True); zz = np.cross(xx, y); R_ = np.stack([xx, y, zz], 2); karts = {JET: orbit_kart(u, P - .4 * zz, R_)}; boosters(B, u, 1.0, 1.2); B.O["planet"] = Frame(planet, rot(.2, 0 * u, .10 * u)).put(); B.O["stars"] = Frame(C, rot(0 * u, 0, 0)).put(); B.lamp("glow", P - fw * 2.4, np.full(m, 500.0)); return make("z_space", f, ta, karts, look(C, C + d * 20 + e2 * .6, 25.0), shake(14, .1, .010), preset=sun_space(d), bank=.10 - .16 * x, sky=SPACE, dress=False, **B.props(), fill_light=np.full(m, .5))


def sun_space(d):
    return (35.0, 200.0, 6.0, .05)


def quiet_plan():
    """No engine, no road, no sound. The rocket coughs. Which one was the brake?"""
    f, ta, u = shot_frames("z_quiet"); m = len(u); B = Kitbag(m); C, H = _space(u); up = np.array([0, 0, 1.0]); r_ = np.array([H[1], -H[0], 0.0]); d = H * .80 + up * .60; e2 = np.cross(r_, d); x = u / u[-1]; P = C + d * (4.3 + .5 * x)[:, None] + e2 * (-.35 + .10 * np.sin(1.2 * u))[:, None] + r_ * (.05 * np.sin(.9 * u))[:, None]; al = .10 * np.sin(1.1 * u); y = -d * .93 + e2 * .10 + r_ * .34; y = np.broadcast_to(y / np.linalg.norm(y), (m, 3)); zz = e2 * np.cos(al + .10)[:, None] + r_ * np.sin(al + .10)[:, None]; xx = np.cross(y, zz); xx /= np.linalg.norm(xx, axis=1, keepdims=True); zz = np.cross(xx, y); R_ = np.stack([xx, y, zz], 2); karts = {JET: orbit_kart(u, P - .4 * zz, R_)}; cough = kick(u, .55, .12) + .7 * kick(u, .95, .10); boosters(B, u, 1.0, cough); t = SHOT["z_quiet"]["t0"]; ln = next(q for q in CFG["voice"]["lines"] if q["id"] == "z4"); a, b = ln["t"] - t, ln["t1"] - t; B.eyes(JET, gaze=(np.interp(u, [0, .5, .7, a + .8, a + 1.0, b - .5, b - .2], [0, 0, -.8, -.8, .8, .8, 0]), np.interp(u, [0, b - .6, b - .3], [0, 0, -.7])), lid=np.maximum(0, hump(u_of(u, .62, .80)) + hump(u_of(u, b + .1, b + .25))), scowl=-.6, look=(.4 * np.sin(1.6 * u), .03 * np.sin(20 * u) * ((u > a) & (u < b)))); B.O["planet"] = Frame(C + d * 210.0 - e2 * 6.0 - r_ * 62.0, rot(.2, 0 * u, 1.0 + .05 * u)).put(); B.O["stars"] = Frame(C, rot(0 * u, 0, 0)).put(); return make("z_quiet", f, ta, karts, look(C, C + d * 20 + e2 * .4, 33.0 - 3 * x), (), preset=sun_space(d), bank=.10 * np.sin(.8 * u), sky=SPACE, dress=False, **B.props(), fill_light=np.full(m, .9))


# =========================================================================================== the lamp post
SL = 4330.0
LP = 4.0                                                         # its lat


def blinded(B, m):
    B.wear(HARP, ["blind"], {"blind": here(m).put((0, -.20, .86), (0, 0, np.pi / 2), 1.3)})


def _posts(name, u):
    """29 passes the lamp post, the rope gets tight, and it goes round and round."""
    m = len(u); a, h, t, w = (at_ev(name, k) for k in ("shot1", "post", "taut", "wrap")); v = 17.0; s = SL + 8.0 + v * (u - t); lat = -.9 + .5 * np.sin(2.4 * u); road = drive(u, HARP, s, lat, spin=.10 * np.sin(5 * u)); q = after(u, t); L = 9.4; P0 = track_frame(SL, LP)[0][0]; n = int(np.argmin(np.abs(u - t))); d0 = road[n, :2] - P0[:2]; a0 = np.arctan2(d0[1], d0[0]); R0 = np.hypot(*d0); W = 1 / (.32 + .68 * np.exp(-q / .5)); th = 8.5 * (q + .55 * np.maximum(q, 0) ** 2); rr = np.maximum(R0 * np.exp(-q / .30), .75); sg = 1.0; ang = a0 + sg * th; swing = road.copy(); swing[:, 0] = P0[0] + rr * np.cos(ang); swing[:, 1] = P0[1] + rr * np.sin(ang); swing[:, 2] = P0[2]; swing[:, 3] = np.where(q > 0, road[n, 3] + sg * th + .5 * ease(u_of(q, 0, .3)), road[:, 3]); swing[:, 4] = 3.2 * (1 - np.exp(-q / .45)); swing[:, 6] = -.9 * ease(u_of(q, 0, .3)); swing[:, 5] = .3 * ease(u_of(q, 0, .4)); return splice(road, swing, u >= t), (a, h, t, w), P0, rr


def blind_plan():
    """He looks left, he looks right: wheel everywhere. He shoots anyway."""
    f, ta, u = shot_frames("w_blind"); m = len(u); B = Kitbag(m); r, (a, h, t, w), P0, _ = _posts("w_blind", u); karts = {HARP: r}; s = SL + 8.0 + 17.0 * (u - t); karts.update({k: drive(u, k, s - 10.0 - 2.3 * i, (2.4, -2.6, .3)[i % 3] + .1 * np.sin(3 * u + i)) for i, k in enumerate((43, 42, 30, 15, 28))}); W = armed(B, karts); blinded(B, m); B.wear(HARP, ["blind"], {"blind": here(m).put((0, -.22, .86), (0, .12 * np.sin(7 * u), np.pi / 2 + .5 * np.sin(3.6 * u) * (u < a)), 1.3)}); B.yaw[HARP] = .5 * np.sin(3.6 * u) * (u < a); hook = np.broadcast_to(P0 + [0, 0, 1.6], (m, 3)); near = u >= a; B.wear(HARP, [], {}); tip = W.at((.56, 1.1, 1.08)); bolt(B, W.at(MUZZLE), np.where(near[:, None], hook, tip), np.where(near, u_of(u, a, h), 1.0), .3, True); B.O["rope"][:, 7] = near; B.O["post"] = on_track(np.full(m, SL), LP, 0.0).put(); x = u / u[-1]; e = ease(x); return make("w_blind", f, ta, karts, look(tp_arr(s + 4.3 - .6 * e, -1.3 - 1.1 * e, .85), blend(r[:, :3] + [0, 0, .80], tp_arr(s - .2, .6, .95), .35 * e), 27.0 - 3 * e), [(a, .03, .12)] + shake(18, .14, .006), preset=sunset(S0, 150, 11.0), bank=.05 * np.sin(2 * u), **B.props(), fill_light=np.full(m, .4))


def post_plan():
    """The rope has an end."""
    f, ta, u = shot_frames("w_post"); m = len(u); B = Kitbag(m); r, (a, h, t, w), P0, rr = _posts("w_post", u); karts = {HARP: r}; run = SL - 34.0 + 21.0 * u; karts.update({k: drive(u, k, run - 2.5 * i, (-3.4, -4.0, -2.8)[i % 3]) for i, k in enumerate((43, 42, 30, 15))}); W = armed(B, karts); blinded(B, m); bend = .22 * kick(u, t, .25) * np.cos(30 * after(u, t)); B.O["post"] = on_track(np.full(m, SL), LP, 0.0, pitch=-bend * .4, roll=bend * .5).put(); hook = np.broadcast_to(P0 + [0, 0, 1.6], (m, 3)) + np.outer(after(u, t) * 1.2, [0, 0, 1.0]) * (u > t)[:, None]; hook[:, 2] = np.minimum(hook[:, 2], P0[2] + 3.6); bolt(B, W.at((.56, .2, 1.0)), hook, u_of(u, a, h), .45 * (1 - u_of(u, t - .25, t))); x = u / u[-1]; e = ease(u_of(u, t + .05, t + .65)); c = tp_arr(SL + 10.4 - 2.6 * e, -4.6 + .6 * e, 1.0 + .6 * e); return make("w_post", f, ta, karts, look(c, blend(blend(r[:, :3] + [0, 0, .9], tp_arr(SL, LP, 2.2), np.full(m, .30)), tp_arr(SL, LP - .3, 2.4), e), 24.0 + 5 * e), [(h, .02, .1), (t, .07, .25), (w, .04, .2)], preset=sunset(S0, 160, 12.0), bank=-.04 + .10 * e, **B.props())


def end_plan():
    """The brothers; behind them, coming out of the crowd, somebody we know."""
    f, ta, u = shot_frames("w_end"); m = len(u); B = Kitbag(m); run = S0 + 26.0 * u; x = u / u[-1]; karts = {M1: drive(u, M1, run + .5 * np.sin(1.8 * u), .95 + .1 * np.sin(3 * u)), H1: drive(u, H1, run + .5 * np.sin(1.8 * u + 2.4), -.95 + .1 * np.sin(3 * u + 2)), TY: drive(u, TY, run - 17.0 + 9.0 * ease(u_of(u, .5, 2.8)), path(u, [0, .8, 1.6, 2.4, 9], [2.5, -.4, 1.6, .1, .1]), roll=.06 * np.sin(5 * u))}; karts.update(field(u, run, [k for k in LEFT if k not in (M1, H1, TY)], 11.0, 1.7)); B.eyes(M1, gaze=(.3, 0), lid=.26, scowl=.9); B.eyes(H1, gaze=(-.3, 0), lid=.26, scowl=.9); B.eyes(TY, gaze=(0, 0), lid=.22, scowl=1.0); return make("w_end", f, ta, karts, look(tp_arr(run + 5.6 - .5 * ease(u_of(u, 0, 2.5)), 1.5 - 2.4 * ease(u_of(u, 0, 2.6)), .62 + .35 * ease(u_of(u, .4, 2.6))), tp_arr(run - 1.6, 0, .62), 29.0), shake(30), preset=sunset(S0, 150, 9.0), bank=.10 * np.sin(1.4 * u + .5), **B.props(), fill_light=np.full(m, .3), warm=.35)


# ============================================================================================= particles
WATER = dict(size=(.14, .30, .10, .22), life=(.4, 1.0), drag=.8, grav=9.0, alpha=1.0)
WOOD = dict(size=(.08, .16, .05, .10), life=(.5, 1.1), drag=.7, grav=8.0, alpha=1.0)


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); fwd = heading_at(4270.0); rt = np.array([fwd[1], -fwd[0], 0.0]); G0 = track_frame(4270.0)[0][0, 2]; low = lambda q: q * [1, 1, 0] + [0, 0, G0 + .1]       # noqa: E731
    if n in ("z_space", "z_quiet"):
        O = p.props["objects"]; r = p.karts[JET]; F = frame_of(r)
        if n == "z_space":
            v = np.gradient(F.P, p.t, axis=0)
            for i in range(len(p.t)):
                q = F.at((0, -2.6, .7))[i]; out += [fx.spawn(rng, 6, q, v[i] * .1 - F.R[i, :, 1] * 6, p.t[i], (.25, .6), (.18, .40, .10, .2), "flame", drag=1.0, grav=0, alpha=1.0, spread=.35, vspread=(1, 1, 1)), fx.spawn(rng, 3, q, v[i] * .05 - F.R[i, :, 1] * 3, p.t[i], (.6, 1.4), (.3, .6, .9, 1.6), "milk", drag=1.0, grav=0, alpha=.9, spread=.4, vspread=(.6, .6, .6))]
        else:
            for t in (t0 + .55, t0 + .95):
                i = int(np.argmin(np.abs(p.t - t))); q = F.at((0, -1.6, 1.36))[i]; out.append(_burst(rng, q, -F.R[i, :, 1] * 1.2, t, 9, "smoke", (.1, .6), (.10, .18, .3, .5), (.8, 1.8), drag=1.2, grav=0, alpha=.9))
        return fx.Particles.concat(out)
    for k in list(p.karts)[:16]:
        if not (n in ("w_post",) and k == HARP):
            out += _smoke(p, k, rng, t0, end, 16 if n == "a_go" else 5 if n in ("a_last", "b_dom", "c_sign") else 10)

    def wreck(k, t, c=1.0, tail=90):
        q, v = _at(p, k, t); return explosion(rng, q, v * .4, t, 1.1 * c) + [_burst(rng, q, v * .8, t, int(120 * c), "spark", (4, 13), **SPARK), _burst(rng, q, v * .6, t, int(36 * c), "gold", (3, 9), **CHIP), _trail(p, k, (0, 0, .2), rng, tail, "smoke", t, end, size=(.12, .2, .5, 1.0), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    if n in ("a_go", "a_lead", "h_lead", "w_end"):
        for k in (M1, H1):
            out += _nitro(p, k, rng, t0, end, .5)
    if n in ("a_last", "h_climb", "w_end", "b_dom", "g_four") and TY in p.karts:
        out += _nitro(p, TY, rng, t0 + (.9 if n == "a_last" else 0), end, .7)
    if n in ("b_coin", "b_dom"):
        t = A("brake")
        if t < end:
            out += [_trail(p, 40, (sx, .5, .05), rng, 160, "smoke", max(t, t0), t + .6, size=(.15, .25, .7, 1.3), life=(.5, 1.1), drag=1.5, grav=-.3, alpha=.85) for sx in (-.5, .5)]
        if n == "b_coin":
            q = tp_arr(SC, 0, .8)[0]
            for tt in np.arange(t0, end, .09):
                out.append(_burst(rng, q, [0, 0, .5], tt, 2, "gold", (.6, 1.6), (.04, .07, .02, .03), (.3, .7), drag=1.0, grav=.5, alpha=1.0))
        else:
            for i, k in enumerate(PILE):
                out += wreck(k, A("pile", i), .5, 50)
    elif n == "c_sign":
        t = A("turn"); q = tp_arr(SG, 3.9, 2.2)[0]; out.append(_burst(rng, q, [0, 0, 1], t, 40, "spark", (2, 7), **SPARK))
        for i, k in enumerate(CFG["outs"][1][0]):
            t = A("astray", i); q, v = _at(p, k, t); out += [_burst(rng, low(q), v * .3 + [0, 0, 2], t, 14, "dust", (2, 6), **PUFF), _burst(rng, low(q), v * .4 + [0, 0, 3], t, 26, "leaf", (2, 6), **ROCK), _trail(p, k, (0, -.5, .1), rng, 45, "dust", t - .4, end, size=(.12, .25, .5, .9), life=(.3, .7), drag=1.6, grav=-.1, alpha=.75)]
            t = min(t + .95, end); q, v = _at(p, k, t); out += [_burst(rng, low(q), [0, 0, 2.5], t, 30, "leaf", (2, 7), **ROCK), _burst(rng, low(q), [0, 0, 2], t, 20, "dust", (2, 6), **PUFF)]
    elif n == "d_tow":
        for i in np.arange(0, len(p.t), 2).astype(int):                                      # the air they hide from
            for sg in (-1, 1):
                q = fx.local_point(p.karts[41][i], (sg * .75, 1.4, .3 + rng.uniform(0, .9))); out.append(fx.spawn(rng, 1, q, fx.kart_velocity(p.karts[41], i) * .25, p.t[i], (.25, .4), (.03, .05, .03, .05), "snow", drag=.1, grav=0, alpha=1.0))
    elif n == "d_hit":
        t = A("aside"); out += [_trail(p, 41, (sx, -.5, .05), rng, 200, "smoke", t, t + .6, size=(.12, .2, .6, 1.1), life=(.4, .9), drag=1.4, grav=-.3, alpha=.85) for sx in (-.5, .5)]
        for i, k in enumerate(TOW):
            out += wreck(k, A("tyres", i), .65, 60)
    elif n in ("e_pud", "e_wave"):
        t = A("splash"); q = tp_arr(SP, .6, .1)[0]
        if t0 - .3 < t < end:
            out += [_burst(rng, q, fwd * 9 - rt * 3 + [0, 0, 4], t, 160, kind, (2, 9), **WATER) for kind in ("boost", "milk")]
        if n == "e_wave":
            W = p.props["objects"]["wave"]
            for i in np.flatnonzero(W[:, 7] > .5):
                c = W[i, :3] - rt * 1.0 + [0, 0, 2.2 * p.props["object_scale"]["wave"][i, 2]]; vv = fwd * 16 - rt * 3.5
                for _ in range(3):
                    out.append(fx.spawn(rng, 1, c + fwd * rng.uniform(-3, 3), vv + [0, 0, 2.0], p.t[i], (.3, .8), (.12, .26, .08, .18), ("milk", "boost", "milk")[rng.integers(3)], drag=.8, grav=8, alpha=1.0, spread=.3, vspread=(1.5, 1.5, 1.5)))
                out.append(fx.spawn(rng, 2, low(c) - rt * .4 + fwd * rng.uniform(-3, 3), vv * .8 + [0, 0, 1.5], p.t[i], (.3, .7), (.14, .3, .10, .2), "milk", drag=1.0, grav=6, alpha=1.0, spread=.5, vspread=(1.5, 1.5, 1.0)))
            for i, k in enumerate(WET):
                t = A("washed", i); q, v = _at(p, k, t); out += [_burst(rng, q, v * .8 - rt * 2 + [0, 0, 3], t, 90, kind, (2, 8), **WATER) for kind in ("boost", "milk")]
    elif n == "f_out":
        for i, k in enumerate((2, 1)):
            t = A("fence", i); q, v = _at(p, k, t, (0, .8, .7)); out += [_burst(rng, q, v * .5, t, 26, kind, (2, 9), **WOOD) for kind in ("gravel", "milk", "dust")] + [_burst(rng, q, v * .3, t, 24, "dust", (2, 6), **PUFF)]; out += wreck(k, t + .5, .7) if t + .5 < end else []
    elif n == "g_four":
        t = A("four"); out.append(_burst(rng, tp_arr(SD, -.1, .1)[0], [0, 0, 1], t, 40, "dust", (3, 7), **PUFF))
        for i, k in enumerate(BOWL):
            out += wreck(k, A("bowled", i), .8)
    elif n == "h_mid":
        out += _nitro(p, 23, rng, t0, end, 1.0) + [_trail(p, 23, (sx, -.5, .04), rng, 120, "spark", t0 + .2, end, size=(.01,) * 4, life=(.15, .4), drag=.8, grav=9.8, alpha=1.0) for sx in (-.5, .5)]
    elif n in ("y_show", "z_jet"):
        k, t = (HARP, t0 + 1.35) if n == "y_show" else (JET, t0 + .95); q, v = _at(p, k, t + .2, (0, -.3, .9)); out += [_burst(rng, q, v, t + .2, 80, "spark", (3, 9), **SPARK), _burst(rng, q, v, t + .2, 34, "gold", (2, 6), **CHIP), _burst(rng, q, v * .8, t, 16, "smoke", (1, 4), (.2, .4, .7, 1.3), (.5, 1.1), drag=2.0, grav=-.5, alpha=.8)]
    elif n in ("y_pull", "y_two"):
        if n == "y_pull":
            t = A("shot0"); q, v = _at(p, HARP, t, (.56, .7, 1.08)); out += [_burst(rng, q, v + fwd * 3, t, 30, "flame", (1, 5), (.12, .25, .04, .08), (.1, .3), drag=2.0, grav=0, alpha=1.0), _burst(rng, q, v, t, 10, "smoke", (1, 3), (.2, .35, .6, 1.0), (.3, .7), drag=2.0, grav=-.3, alpha=.8)]; t = A("hook0"); q, v = _at(p, 34, t, (0, -.95, .45)); out.append(_burst(rng, q, v, t, 60, "spark", (3, 9), **SPARK))
        for i, k in enumerate((34, 21)):
            t = A("yank", i)
            if t0 <= t < end:
                out += [_trail(p, k, (sx, 0, .1), rng, 160, "smoke", t, t + .5, size=(.15, .25, .7, 1.2), life=(.4, .9), drag=1.5, grav=-.3, alpha=.8) for sx in (-.5, .5)]; q, v = _at(p, k, t); out += [_burst(rng, q, v * .5, t, 90, "spark", (4, 12), **SPARK), _burst(rng, q, v * .5, t, 30, "gold", (3, 9), **CHIP)]
    elif n == "y_face":
        t = A("face"); q, v = _at(p, HARP, t, (0, .5, .9)); out += explosion(rng, q, v * .6, t, 1.3) + [_burst(rng, q, v * .9, t, 200, "spark", (4, 14), **SPARK), _burst(rng, q, v * .8, t, 60, "gold", (3, 10), **CHIP), _trail(p, 9, (0, 0, .2), rng, 120, "smoke", t, end, size=(.12, .2, .5, 1.0), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    elif n in ("z_zig", "z_off"):
        t = max(A("ignite"), t0)
        for lx, ly, lz in ((.98, -2.2, .46), (-.98, -2.2, .46), (0, -3.2, 1.36)):
            F = frame_of(p.karts[JET]); P = F.at((lx, ly, lz)); v = np.gradient(P, p.t, axis=0)
            for i in np.flatnonzero(p.t >= t):
                out += [fx.spawn(rng, 4, P[i], v[i] * .5 - F.R[i, :, 1] * 4, p.t[i], (.12, .35), (.12, .24, .05, .10), "flame", drag=1.0, grav=-1, alpha=1.0, spread=.18, vspread=(.8, .8, .8)), fx.spawn(rng, 1, P[i], v[i] * .2, p.t[i], (.5, 1.1), (.2, .35, .8, 1.4), "smoke", drag=1.4, grav=-.4, alpha=.85, spread=.15, vspread=(.5, .5, .4))]
        q, v = _at(p, JET, t, (0, -1.4, .7)); out += explosion(rng, q, v * .6, t, 1.2) if n == "z_zig" else []
        if n == "z_off":
            t = A("ramp"); q, v = _at(p, JET, t); out += [_burst(rng, low(q), v * .3 + [0, 0, 3], t, 60, "leaf", (3, 9), **ROCK), _burst(rng, low(q), v * .3 + [0, 0, 2], t, 50, "dust", (3, 9), **PUFF)]
    elif n == "w_blind":
        t = A("shot1"); q, v = _at(p, HARP, t, (.56, .7, 1.08)); out += [_burst(rng, q, v + fwd * 3, t, 30, "flame", (1, 5), (.12, .25, .04, .08), (.1, .3), drag=2.0, grav=0, alpha=1.0)]
    elif n == "w_post":
        h, t, w = A("post"), A("taut"), A("wrap"); q = tp_arr(SL, LP, 1.6)[0]; out += [_burst(rng, q, [0, 0, 1], h, 60, "spark", (3, 9), **SPARK)]; q, v = _at(p, HARP, t); out += [_burst(rng, q, v * .4, t, 120, "spark", (4, 12), **SPARK), _burst(rng, low(q), v * .3, t, 40, "dust", (3, 8), **PUFF), _burst(rng, q, v * .5, t, 40, "gold", (3, 9), **CHIP), _trail(p, HARP, (0, 0, .2), rng, 100, "smoke", t, end, size=(.12, .2, .5, 1.0), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]; q, v = _at(p, HARP, min(w + .5, end)); out += explosion(rng, q, v * .2, min(w + .5, end), 1.0)
    return fx.Particles.concat(out) if out else None


PLANS = {"a_go": go_plan, "a_side": side_plan, "a_lead": lead_plan, "a_last": last_plan, "b_coin": coin_plan, "b_dom": domino_plan, "c_sign": sign_plan, "d_tow": tow_plan, "d_hit": tyres_plan, "e_pud": puddle_plan, "e_wave": wave_plan, "f_stare": stare_plan, "f_out": fence_plan, "g_dice": dice_plan, "g_four": four_plan, "h_lead": lead2_plan, "h_mid": mid_plan, "h_low": low_plan, "h_climb": climb_plan, "y_show": show_plan, "y_pull": pull_plan, "y_two": two_plan, "y_face": face_plan, "z_jet": jet_plan, "z_zig": zig_plan, "z_off": off_plan, "z_space": space_plan, "z_quiet": quiet_plan, "w_blind": blind_plan, "w_post": post_plan, "w_end": end_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
