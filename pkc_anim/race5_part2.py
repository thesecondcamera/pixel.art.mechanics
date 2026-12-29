"""Plans of the reel "Race 5, part 2" (config/race5_part2.yaml): the last lap. Ten go out, one comes from the back with a double of
himself, two brothers reach the line together. Clock and shots: pkc_anim.race5; helpers of race 4 and of part 1.
"""
from __future__ import annotations

import numpy as np

from pkc_anim import fx, pilot, race5
from pkc_anim.formation import _at, _burst, _trail, drive, heading_at, hump, obj, weave
from pkc_anim.motion import ease
from pkc_anim.race1 import SPARK, _nitro, _smoke, blend, explosion
from pkc_anim.race1_part2 import path
from pkc_anim.race2_part1 import Frame, on_track
from pkc_anim.race3_part1 import after, sunset, tp_arr
from pkc_anim.race3_robot import CHIP, PUFF, ROCK, look, pack
from pkc_anim.race4_part1 import Kitbag, field, flip, frame_of, here
from pkc_anim.shots import LAP, track_frame
from pkc_anim.story import u_of

K = race5.Reel(2)
CFG, EV, OUT_AT, DRIVERS, LEFT, SHOT = K.CFG, K.EV, K.OUT, K.DRIVERS, K.LEFT, K.SHOT
act, shot_frames, at_ev, alive, make, standing = K.act, K.frames, K.au, K.alive, K.make, K.standing
FREEZES = []
M1, H1, TY, FAKE = 26, 33, 17, CFG["copy"]
CAST = {**DRIVERS, FAKE: DRIVERS[TY]}                            # who is on the stage: the drivers and the double
HEADS = [TY, M1, H1, 43, 42, 30, 16, 15, 28, 23, 38, 41, 31]

PROPS = {**K.heads(HEADS), **K.pilots([M1]), f"head{FAKE}": K.heads([TY])[f"head{TY}"], "gantry": ("gantry",), "finish": ("finish",), "dress0": ("dress", LAP - 130.0, LAP + 110.0), "dress": ("dress", 4060.0, 4560.0), "wall_l": ("tyre_wall", 4), "wall_r": ("tyre_wall", 4), "mirror": ("mirror",), "loose": ("wheel", 38), **{f"w32{i}": ("wheel", 32) for i in range(4)}, **{f"w25{i}": ("wheel", 25) for i in range(4)}, "cup": ("piston", "gold"), "glow": ("glow_lamp", "#FFF4D0"), "glow2": ("glow_lamp", "#FFD070")}
S0 = 4130.0
FIN = 4330.0


def shake(n, dt=.13, a=.009):
    return [(k * dt, a, .07) for k in range(n)]


# ========================================================================================== the last lap
def lap_plan():
    """Under the gantry, all of them, over the camera."""
    f, ta, u = shot_frames("a_lap"); m = len(u); B = Kitbag(m); v = 25.0; run = LAP - 17.0 + v * u; W = [M1, H1] + [k for k in alive("a_lap") if k not in (M1, H1)]; karts = {k: drive(u, k, run - 1.9 * i, (-1.7, .5, 2.4, -.6, 3.6, -3.4)[i % 6] + weave(u, k, .2, .8)) for i, k in enumerate(W)}; B.O["gantry"] = on_track(np.full(m, LAP + 1.0), 0.0, 0.0).put(); x = u / u[-1]; return make("a_lap", f, ta, karts, look(tp_arr(LAP - 1.0 + 8.0 * u, 1.6 - 1.4 * x, .48 + 1.5 * ease(x)), tp_arr(LAP - 14.0 + 11.0 * u, .1, .55), 26.0), shake(18, .1, .013), preset=sunset(LAP - 40.0, 150, 11.0), bank=.12 * np.sin(2.6 * u), dress="dress0", **B.props())


def two_plan():
    """In front nothing has changed."""
    f, ta, u = shot_frames("a_two"); m = len(u); B = Kitbag(m); run = S0 + 27.0 * u; x = u / u[-1]; w = np.sin(2.4 * u); karts = {M1: drive(u, M1, run + .6 * w, .85 + .1 * np.sin(4 * u)), H1: drive(u, H1, run - .6 * w, -.85 + .1 * np.sin(4 * u + 2))}; karts.update(field(u, run, [k for k in alive("a_two") if k not in (M1, H1)], 9.0, 1.5)); B.eyes(M1, gaze=(.4, 0), lid=.24, scowl=1.0, look=(-.15, 0)); B.eyes(H1, gaze=(-.4, 0), lid=.24, scowl=1.0, look=(.15, 0)); return make("a_two", f, ta, karts, look(tp_arr(run + 4.8 - .5 * x, -1.2 + 2.2 * ease(x), .45 + .3 * x), tp_arr(run - .6, 0, .60), 28.0), shake(16), preset=sunset(S0, 150, 11.0), bank=-.10 + .16 * x, **B.props(), fill_light=np.full(m, .3))


# ======================================================================================= one gap for three
SJ = 4270.0
TRIO = [43, 42, 30]


def _trio(name, u):
    t = at_ev(name, "jam"); T = [at_ev(name, "pop", i) for i in range(3)]; v = 21.0; karts = {}
    for i, k in enumerate(TRIO):
        s = SJ - .5 + (-.10, .25, -.05)[i] + np.where(u < t, v * (u - t), .22 * np.sin(40 * (u - t)) * np.exp(-after(u, t) / .3)); lat = (-1.0, 0.0, 1.0)[i] * (1.60 - .90 * ease(u_of(u, t - .9, t))); road = drive(u, k, s, lat, roll=(.34, 0, -.34)[i] * ease(u_of(u, t - .12, t + .05)), air=(.16, .02, .16)[i] * u_of(u, t - .1, t + .05), spin=(-.30, 0, .30)[i] * ease(u_of(u, t - .25, t + .05))); karts[k] = flip(u, k, road, T[i], ((4.0, 9.0, 4.5)[i], (-5.0, .6, 5.0)[i], (7.0, 8.6, 7.4)[i]), (-5.0, (-9, 6, 9)[i], (-2, 1, 2)[i]))
    return karts, t, T


def walls(B, u):
    m = len(u); B.O["wall_l"] = on_track(np.full(m, SJ), -3.25, 0.0).put(); B.O["wall_r"] = on_track(np.full(m, SJ), 3.25, 0.0).put()


def three_plan():
    """Three abreast; ahead there is room for one. None of them lifts."""
    f, ta, u = shot_frames("b_three"); m = len(u); B = Kitbag(m); karts, t, T = _trio("b_three", u); walls(B, u); run = SJ - .5 + 21.0 * (u - t); karts.update({k: drive(u, k, run - 8.0 - 2.2 * i, (2.4, -2.2, .2)[i % 3]) for i, k in enumerate((15, 28, 32, 25, 38))}); x = u / u[-1]
    B.eyes(43, gaze=(.7, 0), lid=.2, scowl=.9, look=(-.35, 0)); B.eyes(42, gaze=(.8 * np.sign(np.sin(7 * u)), 0), lid=.1, scowl=.6, look=(.25 * np.sin(7 * u), 0)); B.eyes(30, gaze=(-.7, 0), lid=.2, scowl=.9, look=(.35, 0)); return make("b_three", f, ta, karts, look(tp_arr(run + 5.2 - .8 * x, .8 - 1.2 * ease(x), .75 + .15 * x), tp_arr(run - .4, 0, .60), 21.5 + 2 * x), shake(20), preset=sunset(S0, 150, 12.0), bank=.08 - .12 * x, **B.props(), fill_light=np.full(m, .35))


def jam_plan():
    """The cork, seen from the bottle."""
    f, ta, u = shot_frames("b_jam"); m = len(u); B = Kitbag(m); karts, t, T = _trio("b_jam", u); walls(B, u); karts.update({k: drive(u, k, SJ - .5 + 23.0 * (u - T[2] - .42 - .20 * i), (0.0, .5, -.5, .3)[i]) for i, k in enumerate((TY, 16, 15, 28))}); B.eyes(42, gaze=(0, 0), lid=.0, scowl=-1.0); x = u / u[-1]; e = ease(u_of(u, 0, t + .1)); return make("b_jam", f, ta, karts, look(tp_arr(SJ + 5.9 - .9 * e, 1.0 - 1.2 * x, .85 + .35 * x), tp_arr(np.full(m, SJ - .4), 0, .80 + .75 * u_of(u, T[0], T[2])), 25.0), [(t, .07, .25), *((z, .04, .14) for z in T)], preset=sunset(S0, 30, 12.0), bank=.04 - .07 * x, **B.props())


# ============================================================================================ the mirror
def mirror_plan():
    """16 holds up a mirror, looks for the sun, finds it."""
    f, ta, u = shot_frames("c_mir"); m = len(u); B = Kitbag(m); run = S0 + 21.0 * u; karts = {16: drive(u, 16, run, 0.0)}; karts.update(pack(u, run, [(15, 5.5, -1.6), (28, 6.6, 1.7), (32, 9.5, .2), (25, 11.0, -2.4), (38, 13.0, 2.2)], .15, .6)); t = at_ev("c_mir", "flash"); up = ease(u_of(u, .25, .65)); y = np.pi * ease(u_of(u, t - .45, t - .08)); W = here(m); B.wear(16, ["mirror"], {"mirror": W.put(np.stack([.52 + 0 * u, -.05 + 0 * u, .35 + .65 * up], 1), (0 * u - .12, .12 * np.sin(5 * u) * (u < t), y), .95, up > .02)}); B.eyes(16, gaze=(.7 * (u > .4) * (u < t), .2), lid=.12 + .18 * u_of(u, t - .3, t), scowl=.2 + .4 * u_of(u, t - .3, t), look=(-.5 * hump(u_of(u, .2, t + .2)), .06)); P = frame_of(karts[16]).at((.52, -.2, 1.65)); B.lamp("glow", P, 2600.0 * u_of(u, t - .03, t + .03)); x = u / u[-1]; e = ease(x); a = -.30 - .35 * e; Rr = 4.2 - .5 * e; return make("c_mir", f, ta, karts, look(tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .85 + .2 * e), tp_arr(run - .1, .15, .82), 28.0), shake(20, .13, .005), preset=sunset(S0, 150, 11.0), bank=.05 - .09 * e, **B.props(), fill_light=np.full(m, .35))


def blind_plan():
    """White. Then two karts that no longer know where the road is."""
    f, ta, u = shot_frames("c_blind"); m = len(u); B = Kitbag(m); v = 21.0; run = S0 + 40 + v * u; T = [at_ev("c_blind", "blind", i) for i in range(2)]; karts = {}
    for i, k in enumerate((15, 28)):
        sg = (-1, 1)[i]; g = u_of(u, 0, T[i]); road = drive(u, k, run - 1.5 * i, sg * (.95 + .9 * g ** 2) + (.45 * np.sin(9 * u + i)) * (1 - .5 * g), spin=.35 * np.sin(8 * u + 2 * i) * g, roll=.06 * np.sin(11 * u + i)); karts[k] = flip(u, k, road, T[i], (12.0, sg * 4.5, 7.5), (-5.0, sg * 9.0, sg * 3.0)); B.eyes(k, gaze=(0, 0), lid=.82 - .10 * np.abs(np.sin(9 * u + i)), scowl=-.8, look=(.4 * np.sin(8 * u + 2 * i), .15))
    karts.update(pack(u, run, [(32, 9.0, .2), (25, 11.0, -2.6), (38, 13.0, 2.4), (48, 15.0, -.6)], .2, .6)); karts[16] = drive(u, 16, run + 9.0, 0.0); x = u / u[-1]; return make("c_blind", f, ta, karts, look(tp_arr(run + 6.6 - .6 * x, .5 - .8 * x, .95 + .2 * x), tp_arr(run - .6, 0, .80), 24.0), [(t, .05, .18) for t in T] + shake(14, .12, .01), preset=sunset(S0, 25, 13.0), bank=.10 * np.sin(4 * u), **B.props(), fill_light=np.full(m, .6))


# ============================================================================================== the dust
SDU = 4300.0


def dust_plan():
    """23 puts two wheels in the gravel, on purpose."""
    f, ta, u = shot_frames("d_dust"); m = len(u); B = Kitbag(m); t = at_ev("d_dust", "dust"); v = 23.0; run = SDU - 8.0 + v * (u - t); w = ease(u_of(u, t - 1.3, t - .5)); karts = {23: drive(u, 23, run, 1.0 + 3.4 * w - 2.2 * ease(u_of(u, t + .2, t + .8)), roll=.14 * w + .02 * np.sin(17 * u) * w, spin=-.12 * w)}; karts[32] = drive(u, 32, run - 9.0, .8); karts[25] = drive(u, 25, run - 11.0, -1.0); karts.update({k: drive(u, k, run + 9 + 2.4 * i, (-1.5, .8)[i % 2]) for i, k in enumerate((35, 22, 44))}); B.eyes(23, gaze=(.8 * w * (u < t), 0), lid=.26, scowl=.7, look=(-.35 * w, 0)); x = u / u[-1]; e = ease(x); return make("d_dust", f, ta, karts, look(tp_arr(run + 5.6 - .6 * e, 1.6 + .6 * e, .55 + .5 * e), blend(karts[23][:, :3] + [0, 0, .55], tp_arr(run - 1.0, .6, .6), np.full(m, .35)), 25.0), shake(24, .1, .012), preset=sunset(S0, 200, 12.0), bank=-.10 + .16 * e, **B.props(), fill_light=np.full(m, .25))


def _wheel_roll(name, u, i, k, t):
    """One wheel that comes out of the cloud on its own."""
    rng = np.random.default_rng(20 + i + 10 * (k == 25)); q = after(u, t + .06 * i); v = rng.uniform(5.0, 9.0); lat = (-1.5, 1.4, -.5, .6)[i] + (-.35, .3)[k == 25] + rng.uniform(-.5, .5) * q; h = .17 + .55 * np.abs(np.sin(6.5 * q + i)) * np.exp(-q / .7); m = len(u); F = on_track(SDU + .5 + v * q, lat, h, pitch=-v * q / .17, turn=rng.uniform(-.25, .25) * q); return F.put(scale=1.5, vis=u > t + .06 * i)


def in_plan():
    """In front of the curtain. Two karts go in. Wait for it."""
    f, ta, u = shot_frames("d_in"); m = len(u); B = Kitbag(m); I = [at_ev("d_in", "into", i) for i in range(2)]; z = at_ev("d_in", "wheels"); v = 21.0; karts = {}
    for i, k in enumerate((32, 25)):
        s = SDU - 6.0 + v * (u - I[i]); karts[k] = drive(u, k, s, (1.0, -1.0)[i] + .1 * np.sin(4 * u)); hide = s > SDU - 2.4; karts[k][:, 4] = np.where(hide, -30.0, karts[k][:, 4])
        for j in range(4):
            B.O[f"w{k}{j}"] = _wheel_roll("d_in", u, j, k, z - .10 + .14 * i)
    side = at_ev("d_in", "into", 1); karts.update({k: drive(u, k, SDU - 4.0 + 22.0 * (u - side - .8 - .35 * i), (-4.4, 4.5)[i % 2]) for i, k in enumerate((38, 48, 45, 20))}); x = u / u[-1]; e = ease(u_of(u, 0, z)); return make("d_in", f, ta, karts, look(tp_arr(SDU + 9.2 - 1.6 * e, 1.0 - 1.4 * e, 1.0 - .25 * e), tp_arr(np.full(m, SDU - .5), 0, .95 - .25 * e), 23.0 + 3 * e), [(z, .03, .15)], preset=sunset(S0, 160, 12.0), bank=.04 - .06 * x, **B.props())


# ======================================================================================= the loose wheel
def loose_plan():
    """The nut goes, the wheel goes; it overtakes him."""
    f, ta, u = shot_frames("e_loose"); m = len(u); B = Kitbag(m); v = 23.0; run = S0 + v * u; t, d = at_ev("e_loose", "loose"), at_ev("e_loose", "drop"); q = after(u, t); wob = .22 * np.sin(38 * u) * u_of(u, 0, t) * (u < t); r = drive(u, 38, run - 3.0 * after(u, d), .4 + 2.0 * after(u, d) ** 1.5, roll=-.14 * ease(u_of(q, 0, .15)) + .02 * np.sin(20 * u), spin=-.5 * after(u, d), pitch=.05 * ease(u_of(q, 0, .15))); karts = {38: flip(u, 38, r, d + .10, (16.0, 5.0, 6.5), (-4.0, 9.0, 3.0))}; B.off(38, "wheel_FL"); P = frame_of(r); here_ = P.at((-.55, .52, .16)); fly = tp_arr(run + .52 + 5.5 * q, -.15 + -.6 * q, .17 + .75 * np.abs(np.sin(6 * q)) * np.exp(-q / 1.2)); pos = np.where((u < t)[:, None], here_, fly); H = on_track(run, 0.0, 0.0, pitch=-run / .17, turn=wob); B.O["loose"] = Frame(pos, H.R).put(scale=1.25); B.eyes(38, gaze=(-.8 * u_of(u, t - .1, t + .1), -.2), lid=.0, scowl=-.9 * u_of(u, t, t + .2), look=(.45 * u_of(u, t - .05, t + .15), -.05)); karts[48] = drive(u, 48, run + 11.0, -.8); karts[45] = drive(u, 45, run + 14.5, .9); x = u / u[-1]; return make("e_loose", f, ta, karts, look(tp_arr(run + 5.0 + .3 * x, -1.6 + .6 * x, .60 + .2 * x), tp_arr(run + .5 * x, .1, .62), 26.0), [(t, .02, .1), (d, .05, .2)] + shake(9), preset=sunset(S0, 190, 12.0), bank=-.06 + .10 * x, **B.props(), fill_light=np.full(m, .3))


def hits_plan():
    """The wheel bounces on: one, and one more."""
    f, ta, u = shot_frames("e_hits"); m = len(u); B = Kitbag(m); v = 22.0; run = S0 + 20 + v * u; T = [at_ev("e_hits", "hits", i) for i in range(2)]; D = [5.0, 5.5]; g = path(u, [0, T[0], T[0] + .30, T[1], T[1] + .8], [-7.0, -.8, -1.6, 3.6, 5.0]); l = path(u, [0, T[0], T[1], T[1] + .8], [.3, -.8, .9, 4.0]); h = np.zeros(m)
    for a, b, k in ((-.6, T[0], 1.6), (T[0], T[1] - .5, 3.0), (T[1] - .5, T[1], 1.0), (T[1], T[1] + 1.0, 2.6)):
        h += k * hump(u_of(u, a, b))
    hit = .75 * (np.exp(-((u - T[0]) / .05) ** 2) + np.exp(-((u - T[1]) / .05) ** 2)); B.O["loose"] = on_track(run + g, l, .22 + h + hit * .5, pitch=-(run + g) / .2, roll=.25 * np.sin(5 * u)).put(scale=1.7); karts = {}
    for i, (k, d, lat) in enumerate(((48, 0.0, -.8), (45, 4.4, .9))):
        road = drive(u, k, run + d, lat + weave(u, k, .10, .8)); sg = (-1, 1)[i]; karts[k] = flip(u, k, road, T[i], (12.0, sg * 4.6, 7.6), (-6.0, sg * 9.0, sg * 3.0))
    karts.update({k: drive(u, k, run + 13.0 + 2.6 * i, (-.6, 1.6, -2.4)[i % 3]) for i, k in enumerate((20, 16, 22))}); x = u / u[-1]; return make("e_hits", f, ta, karts, look(tp_arr(run - 5.0 + 4.0 * ease(u_of(u, T[0], T[1])), 1.6 - 1.9 * x, 1.75), tp_arr(run + 3.0 + 3.2 * ease(u_of(u, T[0], T[1])), 0, .85 + .3 * hump(x)), 22.0), [(t, .06, .22) for t in T] + shake(20), preset=sunset(S0, 30, 12.0), bank=.10 * np.sin(2.2 * u), **B.props())


def left_plan():
    """The twelve that will score, if nobody falls asleep."""
    f, ta, u = shot_frames("e_left"); m = len(u); run = S0 + 27.0 * u; x = u / u[-1]; W = [k for k in LEFT if k != TY] + [TY]; karts = {k: drive(u, k, run - 1.75 * i, (.9, -.9, 2.5, -2.5, .2, 1.7, -1.6, 3.2, -3.1, .5, -.8, .1)[i] + weave(u, k, .15, .8)) for i, k in enumerate(W)}; return make("e_left", f, ta, karts, look(tp_arr(run + 7.0 - 1.0 * x, .6 - 1.0 * x, 2.6 - .8 * x), tp_arr(run - 5.0, 0, .4), 25.0), shake(10), preset=sunset(S0, 150, 11.0), bank=.06 - .10 * x)


# ================================================================================================= five



def five_plan():
    """One take, behind his ear, then in front of him: five karts, five moves."""
    f, ta, u = shot_frames("f_five"); m = len(u); B = Kitbag(m); v = 23.0; T = [at_ev("f_five", "passes", i) for i in range(5)]; run = S0 - 40 + v * u; dv = 5.4; ty = run + dv * (u - T[0]); ts = [0, *T, T[4] + .5, u[-1] + .1]; L = [.2, 1.55, -1.5, 1.6, -1.7, .10, .0, .1]; lat = path(u, ts, L); karts = {TY: drive(u, TY, ty, lat, roll=.07 * np.gradient(lat, u) / 5)}
    for i, (k, t) in enumerate(zip([16, 22, 35, 23, 44], T)):
        side = (-.35, .35, -.3, .1, 0)[i]; s = run + dv * (t - T[0]) - .15; l0 = (side if i < 4 else 1.75); karts[k] = drive(u, k, s, l0 + .10 * np.sin(3 * u + i))
    karts[20] = drive(u, 20, run - 2.4 - 1.0 * u, -.4); karts.update({k: drive(u, k, run + dv * (u[-1] - T[0]) + 11.0 + 1.0 * i, l) for i, (k, l) in enumerate(((41, 1.5), (31, -.1), (27, -1.7)))}); B.eyes(TY, gaze=(.5 * np.sin(3 * u), 0), lid=.22, scowl=1.0, look=(-.10 * np.sin(3 * u), 0)); x = u / u[-1]; e = ease(u_of(u, T[2] - .4, T[4] + .2)); a = np.pi - .12 + (np.pi - .30) * e; Rr = 4.8 - .5 * hump(e); c = tp_arr(ty + Rr * np.cos(a), lat * .4 + Rr * np.sin(a) * .85, 1.55 - .75 * e + .5 * hump(e)); return make("f_five", f, ta, karts, look(c, tp_arr(ty + 2.4 * (1 - e) - .2, lat * .55, .66), 23.0 + 4 * e), [(t, .018, .1) for t in T] + shake(44, .12, .009), preset=sunset(S0, 160, 10.0), bank=.10 * np.sin(2 * np.pi * u / 1.36), **B.props(), fill_light=.4 * e)


# ============================================================================================= the double
def _door(u, run, shut):
    """The three in front, hub to hub."""
    return {41: drive(u, 41, run + .15 * np.sin(2 * u), 1.95 - .45 * shut), 31: drive(u, 31, run + .15 * np.sin(2 * u + 2), 0 * u), 27: drive(u, 27, run + .15 * np.sin(2 * u + 4), -1.95 + .45 * shut)}


def door_plan():
    """Their backs would be a wall; their eyes are in the mirrors."""
    f, ta, u = shot_frames("g_door"); m = len(u); B = Kitbag(m); run = S0 + 25.0 * u; t = at_ev("g_door", "shut"); sh = ease(u_of(u, t - .15, t + .15)); karts = _door(u, run, sh); karts[TY] = drive(u, TY, run - 4.4 + .3 * np.sin(4 * u), 1.1 * np.sin(2.6 * u), roll=.05 * np.sin(5 * u)); karts.update(field(u, run, [44, 23, 35, 22], 10.0, 2.2)); w = ease(u_of(u, .15, .6)); B.eyes(41, gaze=(.8 * w, .1), lid=.24, scowl=.9, look=(-.45 * w, 0)); B.eyes(31, gaze=(.7 * np.sin(3 * u), .1), lid=.24, scowl=.9, look=(.35 * np.sin(3 * u), 0)); B.eyes(TY, gaze=(.8 * np.sign(np.sin(2.6 * u)), 0), lid=.25, scowl=.9); x = u / u[-1]; e = ease(x); return make("g_door", f, ta, karts, look(tp_arr(run + 5.6 - .8 * e, .8 - 1.0 * e, 1.0 + .55 * e), tp_arr(run - 1.2, 0, .66), 21.0), [(t + .1, .03, .14)] + shake(18), preset=sunset(S0, 150, 10.0), bank=.05 - .08 * e, **B.props(), fill_light=np.full(m, .35), warm=.3)


def copy_plan():
    """A flicker; and there are two of him."""
    f, ta, u = shot_frames("g_copy"); m = len(u); B = Kitbag(m); run = S0 + 25.0 * u; t = at_ev("g_copy", "split"); q = after(u, t); w = ease(u_of(q, 0, .32)); j = .05 * np.sin(70 * u) * u_of(u, t - .5, t) * (u < t); kw = dict(roll=.03 * np.sin(5 * u)); karts = {TY: drive(u, TY, run, -1.25 * w + j, **kw), FAKE: drive(u, FAKE, run, 1.25 * w - j, **kw)}; karts.update(field(u, run, [44, 23, 35, 22], 8.0, 2.2)); vis = {FAKE: (u >= t) | ((u > t - .5) & (np.sin(70 * u) > 0))}
    for k, sg in ((TY, 1), (FAKE, -1)):
        B.eyes(k, gaze=(sg * .8 * hump(u_of(q, .10, .55)), 0), lid=.20 + .10 * u_of(q, .4, .6), scowl=.9, look=(-sg * .5 * hump(u_of(q, .10, .55)), 0))
    off = ~vis[FAKE]; B.O[f"head{FAKE}"][:, 7] = ~off
    P = tp_arr(run, 0, 1.0); B.lamp("glow", P, 1500.0 * np.exp(-q / .12) * (u >= t)); x = u / u[-1]; e = ease(x); return make("g_copy", f, ta, karts, look(tp_arr(run + 3.9 + .9 * w, .5 - .6 * e, .80 + .15 * e), tp_arr(run - .2, 0, .72), 28.0 - 3 * w), [(t, .06, .22)] + shake(18, .13, .006), vis=vis, preset=sunset(S0, 150, 10.0), bank=.05 - .08 * e, **B.props(), fill_light=np.full(m, .45), warm=.3)


def block_plan():
    """Behind them: three karts to the left after one, and the road on the right is empty."""
    f, ta, u = shot_frames("g_block"); m = len(u); B = Kitbag(m); run = S0 + 25.0 * u; b, z = at_ev("g_block", "block"), at_ev("g_block", "poof"); w = ease(u_of(u, b - .45, b + .10)); go = ease(u_of(u, z - .50, z + .75)); karts = {}
    for i, (k, l0, l1, d) in enumerate(((41, 1.5, .15, -.2), (31, 0.0, -1.45, .5), (27, -1.5, -3.05, 1.3))):
        karts[k] = drive(u, k, run + d * w + .1 * np.sin(2 * u + i), l0 + (l1 - l0) * w, roll=-.07 * hump(u_of(u, b - .45, b + .1)))
    karts[FAKE] = drive(u, FAKE, run - 3.6 + .5 * w, -1.25 - .5 * w + .5 * np.sin(5 * u) * w); karts[TY] = drive(u, TY, run - 3.7 + 9.5 * go, 1.25 + 1.45 * ease(u_of(u, b - .1, b + .6)), roll=.05 * hump(go)); vis = {FAKE: u < z}; B.lamp("glow", tp_arr(run - 3.0, -1.7, 1.0), 900.0 * np.exp(-after(u, z) / .10) * (u >= z)); x = u / u[-1]; e = ease(x); return make("g_block", f, ta, karts, look(tp_arr(run - 9.6 + 1.5 * e, .5 + .3 * e, 2.35 - .2 * e), tp_arr(run + .4, -.15 + .35 * go, .60), 26.0), [(z, .035, .2)] + shake(20, .14, .006), vis=vis, preset=sunset(S0, 30, 11.0), bank=-.04 + .07 * e, **B.props(), warm=.3)


def third_plan():
    """From dead last."""
    f, ta, u = shot_frames("g_third"); m = len(u); B = Kitbag(m); run = S0 + 27.0 * u; x = u / u[-1]; karts = {TY: drive(u, TY, run, .25 + .3 * np.sin(2.2 * u), roll=.04 * np.sin(4 * u))}; karts.update({k: drive(u, k, run - 5.5 - 1.2 * u - .5 * i, (-.2, -1.8, 2.0)[i]) for i, k in enumerate((41, 31, 27))}); karts.update(field(u, run - 1.5 * u, [44, 23, 35, 22, 16, 20], 13.0, 2.0)); t = at_ev("g_third", "third"); B.eyes(TY, gaze=(0, 0), lid=.20 + .16 * u_of(u, t, t + .3), scowl=1.0 - .7 * u_of(u, t, t + .4), look=(0, .06 * np.sin(6 * u) * (u > t))); e = ease(x); return make("g_third", f, ta, karts, look(tp_arr(run + 4.6 - 1.1 * e, -1.3 + 1.9 * e, .52 + .25 * e), tp_arr(run - .5, .15, .68), 27.0 + 3 * e), [(t, .03, .15)] + shake(20), preset=sunset(S0, 150, 9.0), bank=-.10 + .16 * e, **B.props(), fill_light=np.full(m, .4), warm=.35)


# ========================================================================================== the brothers
def duel_plan():
    """Two helmets next to each other. They look; they look away; they look again."""
    f, ta, u = shot_frames("h_duel"); m = len(u); B = Kitbag(m); run = S0 + 27.0 * u; x = u / u[-1]; karts = {M1: drive(u, M1, run + .30 * np.sin(1.9 * u), .78 + .04 * np.sin(6 * u)), H1: drive(u, H1, run - .30 * np.sin(1.9 * u), -.78 + .04 * np.sin(6 * u + 2))}; t = 1.75; g = ease(u_of(u, t, t + .25)) - ease(u_of(u, t + 1.0, t + 1.2)); karts[TY] = drive(u, TY, run - 13.0, .3 * np.sin(2 * u)); karts.update(field(u, run, [41, 31, 27, 44, 23, 35], 19.0, 2.2)); B.eyes(M1, gaze=(-.85 * g, 0), lid=.24, scowl=1.0, look=(.55 * g, 0)); B.eyes(H1, gaze=(.85 * g, 0), lid=.24, scowl=1.0, look=(-.55 * g, 0)); a = -.65 + .75 * ease(u_of(u, 0, t + .2)); Rr = 5.6 - 2.0 * ease(u_of(u, 0, t + .3)); return make("h_duel", f, ta, karts, look(tp_arr(run + Rr * np.cos(a), Rr * np.sin(a), .62 + .30 * ease(u_of(u, 0, t))), tp_arr(run - .3, 0, .66), 24.0 + 2 * x), shake(30, .13, .007), preset=sunset(S0, 150, 8.0), bank=.08 * np.sin(1.4 * u + .5), **B.props(), fill_light=np.full(m, .45), warm=.45)


def swap_plan():
    """The lead changes with every shout."""
    f, ta, u = shot_frames("h_swap"); m = len(u); B = Kitbag(m); T = [at_ev("h_swap", "leads", i) for i in range(4)]; run = S0 + 28.0 * u; g = path(u, [0, T[0] + .12, T[1] - .25, T[1] + .15, T[2] - .25, T[2] + .15, T[3] - .25, T[3] + .15, u[-1] + .1], [-.2, -1.5, -1.5, 1.5, 1.5, -1.5, -1.5, 1.4, .5]); sl = np.gradient(g, u); karts = {M1: drive(u, M1, run + g, .95 + .35 * np.sin(2.2 * u), roll=.02 * np.sin(9 * u), pitch=.012 * np.clip(sl, -4, 4)), H1: drive(u, H1, run - g, -.95 + .35 * np.sin(2.2 * u), roll=.02 * np.sin(9 * u + 1), pitch=-.012 * np.clip(sl, -4, 4))}; karts[TY] = drive(u, TY, run - 14.0, 0 * u); x = u / u[-1]; B.eyes(M1, gaze=(-.5, 0), lid=.2, scowl=1.0); B.eyes(H1, gaze=(.5, 0), lid=.2, scowl=1.0); a = -.95 + 1.9 * ease(x); Rr = 6.4 - .9 * np.sin(np.pi * x); return make("h_swap", f, ta, karts, look(tp_arr(run + 1.2 + Rr * np.cos(a), Rr * np.sin(a) * .85, .50 + .35 * np.sin(np.pi * x)), tp_arr(run - .2 + .25 * g, 0, .55), 23.0 + 2 * x), [(t, .03, .14) for t in T] + shake(34, .11, .012), preset=sunset(S0, 160, 7.0), bank=.15 * np.sin(2.1 * u), **B.props(), fill_light=np.full(m, .35), warm=.55)


def _line(name, u):
    """Both of them at the line: 26 first, by the length of a nose."""
    t = at_ev(name, "line"); v = 11.0; s = FIN + v * (u - t); return {M1: drive(u, M1, s - .98, .80, pitch=.02 * np.sin(8 * u)), H1: drive(u, H1, s - .98 - .42 - .10 * np.sin(2 * (u - t)), -.80, pitch=.02 * np.sin(8 * u + 2))}, t, s


def line_plan():
    """The camera on the line. Nobody breathes."""
    f, ta, u = shot_frames("h_line"); m = len(u); B = Kitbag(m); karts, t, s = _line("h_line", u); B.O["finish"] = on_track(np.full(m, FIN), 0.0, 0.0).put(); karts[TY] = drive(u, TY, s - 12.0, .3 * np.sin(u)); karts.update(field(u, s, [41, 31, 27, 44], 19.0, 2.2)); B.eyes(M1, gaze=(0, 0), lid=.22, scowl=1.0); B.eyes(H1, gaze=(0, 0), lid=.22, scowl=1.0); x = u_of(u, 0, t); e = ease(x); return make("h_line", f, ta, karts, look(tp_arr(FIN + 4.6 - 1.2 * e, 3.0 + .6 * e, .55 + .1 * e), blend(tp_arr(s - 1.6, 0, .72), tp_arr(np.full(m, FIN - .6), 0, .65), .55 * e), 48.0 - 20 * e), (), preset=sunset(S0, 160, 7.0), bank=.06 - .06 * e, **B.props(), fill_light=np.full(m, .45), warm=.6)


def photo_plan():
    """The picture of the finish, from the side, as the judges see it."""
    f, ta, u = shot_frames("h_photo"); m = len(u); B = Kitbag(m); z = np.zeros(m); karts = {M1: drive(u + 0, M1, np.full(m, FIN - .98 + .30), 1.0), H1: drive(u + 0, H1, np.full(m, FIN - .98 - .12), -.9)}; B.O["finish"] = on_track(np.full(m, FIN), 0.0, 0.0).put(); x = u / u[-1]; e = ease(u_of(u, 0, .5)); return make("h_photo", f, ta, karts, look(tp_arr(np.full(m, FIN + .05), 5.6 - 1.5 * e - .2 * x, 2.6 - .1 * e), tp_arr(np.full(m, FIN - .75 + .35 * e), -.1, .30), 25.0 + 5 * e), (), preset=sunset(S0, 200, 9.0), **B.props(), fill_light=np.full(m, .8 + 0 * z), warm=.5)


def champ_plan():
    """On his feet on the kart, the golden piston over his head; confetti."""
    f, ta, u = shot_frames("h_champ"); m = len(u); B = Kitbag(m); F = on_track(np.full(m, FIN + 7.0), 0.0, .03); j = np.abs(np.sin(5.2 * u)) * .16; F = Frame(F.P + np.outer(j, [0, 0, 1.0]), F.R); up = ease(u_of(u, .0, .35)); hand = np.stack([.30 + 0 * u, .16 + 0 * u, 1.25 + .62 * up + .04 * np.sin(10 * u)], 1); left = np.stack([-.46 + 0 * u, .12 + 0 * u, 1.10 + .55 * up + .06 * np.sin(10 * u + 1)], 1); O, S, H = pilot.stand(u, F, M1, right=hand, left=left, look=(.10 * np.sin(2 * u), .10), gaze=(0, .2), lid=np.maximum(.16, pilot.blink(u, [1.1])), scowl=-.3, lean=-.05); B.O.update(O); B.S.update(S); B.O["cup"] = F.put(hand + [0, .02, .02], (0, 0, 2.5 * u), .62); karts = {M1: drive(u, M1, np.full(m, FIN + 5.6), 1.7, spin=.35), H1: drive(u, H1, np.full(m, FIN + 5.4), -1.8, spin=-.35)}; B.off(M1, "driver", "helmet"); B.eyes(H1, gaze=(.6, .3), lid=.12 + 0 * u, scowl=-.2, look=(-.45, .12)); karts.update({TY: drive(u, TY, np.full(m, FIN - 2.0), .3), 41: drive(u, 41, np.full(m, FIN - 5.0), -2.4), 31: drive(u, 31, np.full(m, FIN - 5.6), 2.6)}); B.O["finish"] = on_track(np.full(m, FIN), 0.0, 0.0).put(); B.lamp("glow2", F.at((.2, 1.4, 2.4)), np.full(m, 160.0)); x = u / u[-1]; e = ease(x); return make("h_champ", f, ta, karts, look(tp_arr(FIN + 11.4 + .4 * e, .9 - 1.3 * e, .85 + .15 * e), tp_arr(np.full(m, FIN + 6.6), 0, 1.28), 28.0), (), preset=sunset(S0, 150, 8.0), bank=.03 - .06 * e, **B.props(), fill_light=np.full(m, .7), warm=.4)


# ============================================================================================= particles
CONF = dict(size=(.05, .09, .05, .09), life=(1.2, 3.0), drag=1.6, grav=1.6, alpha=1.0)
FOG = dict(size=(.45, .8, .9, 1.7), life=(1.4, 2.6), drag=2.4, grav=-.05, alpha=.95)


def particles(p, ev=None):
    rng = np.random.default_rng(sum(map(ord, p.name))); n, out = p.name, []; t0, end = p.t[0], p.t[-1]; A = lambda k, i=None: float(act(EV[k] if i is None else EV[k][i])); fwd = heading_at(4270.0); rt = np.array([fwd[1], -fwd[0], 0.0]); G0 = track_frame(4270.0)[0][0, 2]; low = lambda q: q * [1, 1, 0] + [0, 0, G0 + .1]       # noqa: E731
    if n == "h_photo":
        return None
    if n == "h_champ":
        c = tp_arr(FIN + 7.0, 0, 3.4)[0]
        for tt in np.arange(t0 - 1.2, end, .05):
            out.append(fx.spawn(rng, 3, c + rt * rng.uniform(-3, 3) + fwd * rng.uniform(-1, 3), [0, 0, -.4], tt, (1.5, 3.0), (.04, .08, .04, .08), ("gold", "boost", "leaf", "flame", "milk")[rng.integers(5)], drag=1.5, grav=1.4, alpha=1.0, spread=.6, vspread=(.8, .8, .4)))
        return fx.Particles.concat(out)
    for k in list(p.karts)[:14]:
        if k != FAKE and n not in ("d_in", "h_line"):
            out += _smoke(p, k, rng, t0, end, 10)

    def wreck(k, t, c=1.0, tail=90):
        q, v = _at(p, k, t); return explosion(rng, q, v * .4, t, 1.1 * c) + [_burst(rng, q, v * .8, t, int(120 * c), "spark", (4, 13), **SPARK), _burst(rng, q, v * .6, t, int(36 * c), "gold", (3, 9), **CHIP), _trail(p, k, (0, 0, .2), rng, tail, "smoke", t, end, size=(.12, .2, .5, 1.0), life=(.4, .9), drag=1.4, grav=-.3, alpha=.8)]
    if n in ("a_two", "e_left", "h_duel", "h_swap"):
        for k in (M1, H1):
            out += _nitro(p, k, rng, t0, end, 1.0 if n == "h_swap" else .5)
    if n in ("f_five", "g_third"):
        out += _nitro(p, TY, rng, t0, end, 1.0)
    if n == "b_jam":
        t = A("jam"); q = tp_arr(SJ - .3, 0, .4)[0]; out += [_burst(rng, q, [0, 0, 1], t, 200, "spark", (3, 11), **SPARK), _burst(rng, low(q), [0, 0, 1], t, 40, "dust", (3, 8), **PUFF)]
        for x in (-1.2, 1.2):
            out += [_burst(rng, tp_arr(SJ - .3, x, .4)[0], [0, 0, 1], tt, 8, "smoke", (.5, 2.5), (.15, .3, .6, 1.0), (.4, .8), drag=2, grav=-.4, alpha=.8) for tt in np.arange(t, min(t + .7, end), .06)]
        for i, k in enumerate(TRIO):
            out += wreck(k, A("pop", i), .8)
    elif n == "c_blind":
        for i, k in enumerate((15, 28)):
            out += wreck(k, A("blind", i), .9)
    elif n == "d_dust":
        t = A("dust"); F = frame_of(p.karts[23])
        for i in np.flatnonzero(p.t > t - .85):
            for lx in (.5, .15):
                q = F.at((lx, -.7, .1))[i]; v = fx.kart_velocity(p.karts[23], i); out += [fx.spawn(rng, 3, q, v * .25 - rt * rng.uniform(1, 6) + [0, 0, 2.2], p.t[i], (.6, 1.4), (.25, .5, .9, 1.7), "dust", drag=1.8, grav=.3, alpha=.95, spread=.2, vspread=(1.5, 1.5, 1.2)), fx.spawn(rng, 2, q, v * .4 - rt * 3 + [0, 0, 3.0], p.t[i], (.4, .9), (.04, .09, .04, .08), "gravel", drag=.5, grav=9.0, alpha=1.0, spread=.2, vspread=(2, 2, 1.5))]
    elif n == "d_in":
        for tt in np.arange(t0 - 2.0, end, .035):                                             # the curtain
            for _ in range(5):
                q = tp_arr(SDU - 2.0 + rng.uniform(-1.6, 1.0), rng.uniform(-3.7, 3.7), rng.uniform(.1, 2.1))[0]; out.append(fx.spawn(rng, 1, q, [0, 0, .25], tt, (.7, 1.3), (.75, 1.1, .9, 1.4), "dust", drag=2.0, grav=-.02, alpha=1.0, spread=.2, vspread=(.4, .4, .2)))
        for i in range(2):
            t = A("into", i); q = tp_arr(SDU - 1.0, (1.0, -1.0)[i], .6)[0]; out.append(_burst(rng, q, fwd * 4, t + .10, 24, "dust", (1, 5), **PUFF))
        t = A("wheels"); q = tp_arr(SDU - .5, 0, .6)[0]; out += [_burst(rng, q, fwd * 5, t - .1, 30, "dust", (1, 5), **PUFF), _burst(rng, q, fwd * 6 + [0, 0, 2], t - .1, 50, "gold", (2, 7), **CHIP)]
        for i in range(2):
            t = OUT_AT[(32, 25)[i]]; t = float(act(t)); q = tp_arr(SDU - 3.0, (1.0, -1.0)[i], 1.0)[0]; out += [_burst(rng, q, [0, 0, 2], t, 90, "spark", (4, 12), **SPARK), _burst(rng, q, [0, 0, 2], t, 30, "flame", (1, 5), (.3, .6, .08, .2), (.2, .5), drag=3, grav=-1.5, alpha=1.0)]
    elif n == "e_loose":
        t, d = A("loose"), A("drop"); q, v = _at(p, 38, t, (-.55, .5, .2)); out += [_burst(rng, q, v, t, 60, "spark", (2, 8), **SPARK), _burst(rng, q, v, t, 8, "gold", (2, 6), **CHIP), _trail(p, 38, (-.5, .5, .04), rng, 220, "spark", t + .1, d + .1, size=(.01,) * 4, life=(.15, .45), drag=.8, grav=9.8, alpha=1.0)]; out += wreck(38, d + .10, .8) if d + .1 < end else []
    elif n == "e_hits":
        for i, k in enumerate((48, 45)):
            out += wreck(k, A("hits", i), 1.0)
    elif n == "f_five":
        for i in range(5):
            t = A("passes", i); out += [_trail(p, TY, (sx, -.5, .04), rng, 130, "spark", t - .12, t + .15, size=(.01,) * 4, life=(.15, .4), drag=.8, grav=9.8, alpha=1.0) for sx in (-.5, .5)]
    elif n == "g_copy":
        t = A("split"); q, v = _at(p, TY, t, (0, 0, .5)); out += [_burst(rng, q, v, t, 90, "boost", (2, 7), (.06, .14, .03, .06), (.3, .8), drag=2.0, grav=0, alpha=1.0), _burst(rng, q, v, t, 50, "milk", (1, 5), (.10, .25, .2, .5), (.2, .6), drag=2.5, grav=-.3, alpha=.9)]
    elif n == "g_block":
        t = A("poof"); i = int(np.argmin(np.abs(p.t - t))); q = tp_arr(S0 + 25.0 * (p.t[i] - t0) - 3.1, -1.7, .6)[0]; v = fwd * 23.0                          # white, round, silly
        for r, c, w in ((.9, 26, 1.0), (.5, 18, 1.35)):
            for _ in range(c):
                d = rng.normal(0, 1, 3); d /= np.linalg.norm(d); d[2] = abs(d[2]) * .8; out.append(fx.spawn(rng, 1, q + d * r * [.9, .9, .8], v + d * rng.uniform(1.5, 4.0), t, (.55, 1.0), (.42 * w, .70 * w, .30, .55), "milk", drag=.02, grav=-.6, alpha=1.0))
        out += [_burst(rng, q, v, t, 40, "boost", (2, 6), (.05, .10, .02, .04), (.3, .7), drag=.1, grav=0, alpha=1.0)] + _nitro(p, TY, rng, t - .5, end, 1.0)
    elif n == "h_line":
        t = A("line")
        for sg in (-1, 1):
            for tt in np.arange(t, end, .012):
                out.append(fx.spawn(rng, 4, tp_arr(FIN + .3, sg * 5.0, 1.0)[0], -rt * sg * 5 + [0, 0, 6.0], tt, (.8, 2.0), (.05, .09, .05, .08), ("gold", "boost", "flame", "milk")[rng.integers(4)], drag=1.2, grav=5, alpha=1.0, spread=.2, vspread=(2, 2, 2)))
        for k in (M1, H1):
            out += _nitro(p, k, rng, t0, end, 3.0)
    return fx.Particles.concat(out) if out else None


PLANS = {"a_lap": lap_plan, "a_two": two_plan, "b_three": three_plan, "b_jam": jam_plan, "c_mir": mirror_plan, "c_blind": blind_plan, "d_dust": dust_plan, "d_in": in_plan, "e_loose": loose_plan, "e_hits": hits_plan, "e_left": left_plan, "f_five": five_plan, "g_door": door_plan, "g_copy": copy_plan, "g_block": block_plan, "g_third": third_plan, "h_duel": duel_plan, "h_swap": swap_plan, "h_line": line_plan, "h_photo": photo_plan, "h_champ": champ_plan}
_CACHE = {}


def plan(name):
    if name not in _CACHE:
        _CACHE[name] = PLANS[name]()
    return _CACHE[name]
