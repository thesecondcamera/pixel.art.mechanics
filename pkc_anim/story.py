"""Plans for the trailer shots outside the race (S01-S07, S09). Pure numpy, like pkc_anim.shots.

Timing comes from config/trailer.yaml (events, shot bounds), so every motion lands on the music:
the hook kart launches on the bar before the prize hit, the prize lights pop on the hit, the drop kart
lands on kart_land, each flood kart lands as its example comment arrives, the CTA slot pulses on beats.
"""
from __future__ import annotations
import math

import numpy as np

from pkc_anim.motion import ease, impact_shake, smooth_damp, yaw_from_heading
from pkc_anim.shots import DRIVERS, DT, EV, LAP, PLANS, SHOTS, Plan, frames_of, track_frame

VOID_LOOK = {"sky": {"enabled": False, "background": "#05060F"}, "fog": {"enabled": False},
             "grade": {"black_lift": 0.0, "exposure_ev": 0.0}}
VOID_KART = 101                            # the hook kart of the void stage (your-name, red)
TROPHY = np.array([30.0, 0.0, 0.0])        # trophy position on the void stage (pkc_render.storyboard)
BEAT = 0.35288
G_FALL = 14.0                              # m: drop height of a kart falling from the sky
HOOK_LAUNCH = 2.76                         # s: the hook kart launches (audio: pkc_audio.sfx)
HOOK_ACC = 26.0                            # m/s^2: its launch (game-style, not a real kart)
HOOK_CAM_Y = 2.05                          # m: where the camera stands along its path
HOOK_PASS = HOOK_LAUNCH + math.sqrt(2 * HOOK_CAM_Y / HOOK_ACC)   # the kart passes the lens (whoosh)
FLOOD_FALL = 0.30                          # s: fall time of each flood kart


# ------------------------------------------------------------------------------------------ helpers
def span(sid):
    return SHOTS[sid]["t0"], SHOTS[sid]["t1"]


def grid_slot(k):
    """Same grid as the simulator and the storyboard: pole on the +lat side, 4 m stagger, 8 m rows."""
    row, col = divmod(k, 2)
    return LAP - 12.0 - row * 8.0 - col * 4.0, (2.8 if col == 0 else -2.8)


def slot_pose(k, up=0.0):
    s, lat = grid_slot(k)
    P, H, _ = track_frame(s, lat, up)
    return P[0], float(yaw_from_heading(H[0, 0], H[0, 1]))


def tp(s, lat=0.0, up=0.0):
    return track_frame(s, lat, up)[0][0]


def lerp(a, b, u):
    u = np.asarray(u, float)[:, None]
    return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u


def u_of(t, a, b):
    return np.clip((np.asarray(t, float) - a) / (b - a), 0.0, 1.0)


def idle(t, pid, amp=0.0012):
    """Engine idle: a fine chassis buzz with its own frequency and phase per kart."""
    rng = np.random.default_rng(2000 + pid)
    f, ph = rng.uniform(18, 26), rng.uniform(0, 2 * np.pi)
    return amp * np.sin(2 * np.pi * f * t + ph) + 0.4 * amp * np.sin(2 * np.pi * 2.3 * f * t + 2 * ph)


def look_around(t, pid, amp=0.25):
    """Slow helmet turns of a driver waiting on the grid (rad)."""
    rng = np.random.default_rng(3000 + pid)
    ph = rng.uniform(0, 2 * np.pi, 2); f = rng.uniform(0.15, 0.35, 2)
    return amp * (0.6 * np.sin(2 * np.pi * f[0] * t + ph[0]) + 0.4 * np.sin(2 * np.pi * f[1] * t + ph[1]))


def static_rows(m, pos, yaw):
    r = np.zeros((m, 10))
    r[:, 0], r[:, 1], r[:, 2], r[:, 3] = pos[0], pos[1], pos[2], yaw
    return r


def fall(t, t_start, t_land, height=G_FALL):
    """Height above ground of a kart dropped from the sky: accelerating fall (faster than gravity: a
    game-style slam), then a hop and a smaller hop. Returns height (m,), squash (m,) (+ = flattened),
    fall progress u (m,)."""
    t = np.asarray(t, float)
    u = u_of(t, t_start, t_land)
    h = np.where(t < t_land, height * (1 - u ** 2), 0.0)
    a = t - t_land
    hop = np.where((a >= 0) & (a < 0.22), 0.20 * np.sin(np.pi * np.clip(a / 0.22, 0, 1)), 0.0)
    hop += np.where((a >= 0.22) & (a < 0.34), 0.05 * np.sin(np.pi * np.clip((a - 0.22) / 0.12, 0, 1)), 0.0)
    squash = np.where(a >= 0, 0.24 * np.exp(-np.clip(a, 0, None) / 0.06) * np.cos(2 * np.pi * np.clip(a, 0, None) / 0.20), 0.0)
    squash -= np.where((u > 0.55) & (a < 0), 0.10 * (u - 0.55) / 0.45, 0.0)      # stretched by the speed
    return h + hop, squash, u


def squash_scale(sq):
    """Volume-preserving-ish squash: z shrinks by sq, x/y grow by half of it."""
    return np.stack([1 + 0.5 * sq, 1 + 0.5 * sq, 1 - sq], 1)


def camera(loc, tgt, lens, smooth=(0.25, 0.12)):
    loc = smooth_damp(np.asarray(loc, float), DT, smooth[0])
    tgt = smooth_damp(np.asarray(tgt, float), DT, smooth[1])
    return np.concatenate([loc, tgt, np.broadcast_to(np.asarray(lens, float), (len(loc),))[:, None]], 1)


def chase_offset(yaw, dist, el_deg, az_deg, target_local=(0.0, -0.70, 0.60)):
    """Camera position and look target (kart-local -> world rotation only) for a chase framing around a
    kart part: dist m from the target, elevation and azimuth (0 = straight behind, + = kart's right)."""
    el, az = math.radians(el_deg), math.radians(az_deg)
    off = np.array([math.sin(az) * math.cos(el) * dist, -math.cos(az) * math.cos(el) * dist, math.sin(el) * dist])
    c, s = math.cos(yaw), math.sin(yaw)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    tl = R @ np.asarray(target_local, float)
    return tl + R @ off, tl


# --------------------------------------------------------------------------------------------- S01
def hook_plan():
    """Black. The engine catches: a cyan rim light flickers on like a neon tube, the warm key follows.
    The driver turns to the camera on 'Are you a racist?', faces forward on 'this is YOUR race', the
    engine revs, and the kart launches past the lens; the camera whips round after it. Cut on the hit."""
    t0, t1 = span("S01")
    f, t = frames_of(t0, t1); m = len(t)
    es = EV["engine_start"]; tl = HOOK_LAUNCH; acc = HOOK_ACC
    dtl = np.clip(t - tl, 0, None)
    y = 0.5 * acc * dtl ** 2
    on = (t >= es).astype(float)
    rev = ease(u_of(t, 1.4, 2.7))
    rows = static_rows(m, (0.0, 0.0, 0.0), 0.0)
    rows[:, 1] = y
    rows[:, 4] = on * (idle(t, 1, 0.0015) * (1 + 2.5 * rev)) + 0.012 * np.exp(-np.clip(t - es, 0, None) / 0.08) * (t >= es)
    rows[:, 5] = 0.035 * np.exp(-dtl / 0.22) * (t >= tl) - 0.006 * rev * (t < tl)       # squat on launch
    rows[:, 6] = 0.005 * rev * np.sin(2 * np.pi * 6.5 * t) * (t < tl)                     # torque rock
    rows[:, 7] = y
    rows[:, 8] = math.radians(-8) * (1 - ease(u_of(t, tl, tl + 0.3)))
    helmet = -0.42 * ease(u_of(t, 0.30, 0.75)) * (1 - ease(u_of(t, 1.45, 1.85)))           # looks at us
    flick = np.where((t > es) & (t < es + 0.42), (np.sin(t * 173.0) > -0.2).astype(float), 1.0)
    rim = 900.0 * on * flick * ease(u_of(t, es, es + 0.42))
    key = 120.0 * ease(u_of(t, 0.6, 1.2))
    cam_loc = lerp((1.55, 2.40, 0.30), (1.40, HOOK_CAM_Y, 0.31), ease(u_of(t, 0.0, tl)))
    look_kart = np.stack([np.zeros(m), y + 0.35, np.full(m, 0.36)], 1)
    cam_tgt = lerp((0.05, 0.35, 0.36), (0.05, 0.35, 0.36), np.zeros(m))
    w = ease(u_of(t, tl, tl + 0.12))
    cam_tgt = cam_tgt * (1 - w[:, None]) + look_kart * w[:, None]
    cam = camera(cam_loc, cam_tgt, 30.0 + 4.0 * ease(u_of(t, 0.0, tl)), smooth=(0.25, 0.07))
    rot = impact_shake(t, [(es, 0.0025, 0.06), (tl, 0.004, 0.08), (HOOK_PASS, 0.010, 0.09)], seed=11)
    return Plan("hook", f, t, {VOID_KART: rows}, {VOID_KART: np.ones(m, bool)}, cam, rot, scene="void",
                props={"lights": {"HOOK_RIM": rim, "HOOK_KEY": key}, "helmet_yaw": {VOID_KART: helmet},
                       "show": {"kart": True, "trophy": False, "floor": True}},
                look_overrides=VOID_LOOK, raycast=False)


# --------------------------------------------------------------------------------------------- S02
def prize_plan():
    """Impact cut: the trophy-shaped silhouette pops out of the dark (back light on the hit), a light
    sweeps across its rim, the camera orbits and creeps in. Lights sag just before the drop."""
    t0, t1 = span("S02")
    f, t = frames_of(t0, t1); m = len(t)
    u = (t - t0) / (t1 - t0)
    a = np.radians(-14 + 26 * ease(u))
    d = 3.9 - 0.7 * ease(u)
    loc = TROPHY + np.stack([d * np.sin(a), -d * np.cos(a), 0.50 + 0.12 * u], 1)
    tgt = np.broadcast_to(TROPHY + np.array([0, 0, 0.62]), (m, 3))
    cam = camera(loc, tgt, 45.0 + 3.0 * ease(u), smooth=(0.3, 0.2))
    pop = 1.0 + 0.6 * np.exp(-np.clip(t - t0, 0, None) / 0.12)
    pulse = 0.5 * np.exp(-np.clip(t - EV["prize_title"], 0, None) / 0.25) * (t >= EV["prize_title"])
    sag = 1.0 - 0.65 * ease(u_of(t, 9.15, EV["drop"] - 0.05))
    back = 1100.0 * pop * (1 + pulse) * sag
    side = 380.0 * ease(u_of(t, t0 + 0.05, t0 + 0.9)) * sag
    us = u_of(t, 4.1, 6.7)
    sweep_pos = TROPHY + lerp((-2.2, 1.1, 1.25), (2.2, 1.1, 1.25), ease(us))
    sweep_e = 650.0 * np.sin(np.pi * us) ** 2
    rot = impact_shake(t, [(t0, 0.007, 0.09), (EV["prize_title"], 0.003, 0.07)], seed=12)
    return Plan("prize", f, t, {}, {}, cam, rot, scene="void",
                props={"lights": {"PRIZE_BACK": back, "PRIZE_L": side, "PRIZE_R": side},
                       "sweep": np.concatenate([sweep_pos, sweep_e[:, None]], 1),
                       "trophy_yaw": 0.35 * ease(u), "points": {"prize": np.broadcast_to(TROPHY + [0, 0, 0.6], (m, 3))},
                       "show": {"kart": False, "trophy": True, "floor": False}},
                look_overrides=VOID_LOOK, raycast=False)


# --------------------------------------------------------------------------------------------- S03
def reveal_plan():
    """The drop: a drone dives over the Parabolica toward the main straight, fast then settling."""
    t0, t1 = span("S03")
    f, t = frames_of(t0, t1)
    u = ease(u_of(t, t0, t1), "out")
    s_a = 4790.0 + 270.0 * u
    loc = track_frame(s_a, -150.0 + 80.0 * u, 95.0 - 50.0 * u)[0]
    tgt = track_frame(5000.0 + 320.0 * u, 0.0, 0.0)[0]
    cam = camera(loc, tgt, 24.0 + 2.0 * u, smooth=(0.12, 0.10))
    rot = impact_shake(t, [(t0, 0.004, 0.09)], seed=13)
    return Plan("reveal", f, t, {}, {}, cam, rot, preset="back")


# ---------------------------------------------------------------------------------------- S04 + S05
def empty_plan():
    """One continuous move under 'this track is empty' and the phone demo: a slow low push along the
    empty straight; when the phone leaves, the camera tilts up to the sky above pole position, where
    the beam opens."""
    t0, _ = span("S04"); _, t1 = span("S05")
    f, t = frames_of(t0, t1); m = len(t)
    u = u_of(t, t0, t1)
    loc = track_frame(LAP - 76.0 + 13.0 * ease(u), 3.0, 0.9 + 0.6 * u)[0]
    p0, _ = slot_pose(0)
    tgt_flat = np.broadcast_to(tp(80.0, 0.0, 0.5), (m, 3))
    tgt_sky = np.broadcast_to(p0 + np.array([0, 0, 7.0]), (m, 3))
    b = ease(u_of(t, EV["phone_out"], EV["kart_drop"] + 0.1))
    cam = camera(loc, tgt_flat * (1 - b[:, None]) + tgt_sky * b[:, None], 28.0, smooth=(0.4, 0.25))
    beam = ease(u_of(t, EV["phone_out"] + 0.2, EV["kart_drop"]))
    bl = np.concatenate([np.broadcast_to(p0 + [0, 0, 1.0], (m, 3)), (600.0 * beam)[:, None]], 1)
    return Plan("empty", f, t, {}, {}, cam, np.zeros((m, 3)), preset="back",
                props={"beam_light": bl, "points": {"slot0": np.broadcast_to(p0, (m, 3)),
                                                    "slot0_sky": np.broadcast_to(p0 + [0, 0, G_FALL], (m, 3))}})


# --------------------------------------------------------------------------------------------- S06
def drop_plan():
    """Your kart falls from the sky onto pole position and lands on the beat (squash, hop, shake),
    then the camera cranes round behind it and pushes in to the wing: YOUR-NAME."""
    t0, t1 = span("S06")
    f, t = frames_of(t0, t1); m = len(t)
    td, tl = EV["kart_drop"], EV["kart_land"]
    p0, yaw0 = slot_pose(0)
    h, sq, u = fall(t, td - 0.02, tl)
    rows = static_rows(m, p0, yaw0)
    rows[:, 3] = yaw0 + math.radians(7) * (1 - u) * (t < tl)
    rows[:, 4] = h + idle(t, 1) * (t > tl + 0.4)
    rows[:, 5] = math.radians(-10) * (1 - u) * (t < tl)
    vis = t >= td - 0.04
    # camera: low behind pole looking up the beam -> crane to the wing chase framing -> slow push
    a_loc = tp(grid_slot(0)[0] - 8.5, 1.6, 0.9)
    kart_look = np.stack([np.full(m, p0[0]), np.full(m, p0[1]), p0[2] + 0.4 + 0.35 * h], 1)   # the kart drops in from the top of frame
    c_off, t_off = chase_offset(yaw0, 1.9, 36, 8)
    c_off2, _ = chase_offset(yaw0, 1.55, 33, 6)
    b = ease(u_of(t, tl + 0.65, tl + 2.25))
    push = ease(u_of(t, tl + 2.25, t1))
    wing_loc = lerp(p0 + c_off, p0 + c_off2, push)
    loc = lerp(np.broadcast_to(a_loc, (m, 3)), wing_loc, b)
    tgt = kart_look * (1 - b[:, None]) + (p0 + t_off)[None, :] * b[:, None]
    cam = camera(loc, tgt, 26.0 + 14.0 * b, smooth=(0.18, 0.06))
    rot = impact_shake(t, [(tl, 0.012, 0.09)], seed=14)
    be = np.where(t < tl, 600 + 600 * u, 2600 * np.exp(-np.clip(t - tl, 0, None) / 0.18))
    bl = np.concatenate([np.broadcast_to(p0 + [0, 0, 1.0], (m, 3)), be[:, None]], 1)
    return Plan("drop", f, t, {1: rows}, {1: vis}, cam, rot, preset="back", anchors=(1,),
                props={"kart_scale": {1: squash_scale(sq)}, "beam_light": bl,
                       "points": {"slot0": np.broadcast_to(p0, (m, 3))}})


# --------------------------------------------------------------------------------------------- S07
def flood_arrivals():
    """Same arrival times as the animatic's comment flood (pkc_trailer.animatic.Overlays)."""
    f0, f1 = EV["flood"]
    k = np.arange(28) / 27.0
    return f0 + 0.15 + (f1 - f0 - 0.55) * k ** 1.5


def flood_plan():
    """The grid fills: each example comment drops its kart into the next slot, front row first,
    while a crane in front of the grid rises and pulls back."""
    t0, t1 = span("S07")
    f, t = frames_of(t0, t1); m = len(t)
    karts, vis, scale = {}, {}, {}
    p0, y0 = slot_pose(0)
    karts[1] = static_rows(m, p0, y0); karts[1][:, 4] = idle(t, 1); vis[1] = np.ones(m, bool)
    land_times = []
    for k, ta in enumerate(flood_arrivals()):
        pid = k + 2
        p, yw = slot_pose(k + 1)
        t_land = ta + FLOOD_FALL
        h, sq, u = fall(t, ta, t_land, height=12.0)
        r = static_rows(m, p, yw)
        r[:, 3] = yw + math.radians((pid * 37 % 11 - 5) * 1.6) * (1 - u) * (t < t_land)
        r[:, 4] = h + idle(t, pid) * (t > t_land + 0.4)
        r[:, 5] = math.radians(-9) * (1 - u) * (t < t_land)
        karts[pid] = r; vis[pid] = t >= ta - 0.02; scale[pid] = squash_scale(0.7 * sq)
        land_times.append(t_land)
    # In front of the grid looking back down it: the first karts land big and close, then the camera
    # cranes up and away while the fill runs to the back row. Every slot stays above the comment feed
    # (which sits in the Reels safe zone) except the front row once it has landed.
    w = ease(u_of(t, t0, t1), "inout")
    loc = lerp(tp(LAP + 4.0, 0.0, 3.5), tp(LAP + 15.0, 0.0, 35.0), w)
    tgt = lerp(tp(LAP - 24.0, 0.0, 1.0), tp(LAP - 30.0, 0.0, 0.0), w)
    cam = camera(loc, tgt, np.full(m, 24.0), smooth=(0.12, 0.12))
    rot = impact_shake(t, [(x, 0.0012, 0.06) for x in land_times[::3]], seed=15)
    return Plan("flood", f, t, karts, vis, cam, rot, preset="back", anchors=(1,),
                props={"kart_scale": scale})


# --------------------------------------------------------------------------------------------- S09
def cta_plan():
    """The full grid idles, one slot glows empty. The camera creeps toward it under the rules card and
    the five lights, holds, then cranes up and back for the end card."""
    t0, t1 = span("S09")
    f, t = frames_of(t0, t1); m = len(t)
    karts, vis = {}, {}
    for k in range(29):
        pid = k + 1
        p, yw = slot_pose(k)
        r = static_rows(m, p, yw)
        r[:, 4] = idle(t, pid)
        karts[pid] = r; vis[pid] = np.ones(m, bool)
    s29, lat29 = grid_slot(29)
    p29, y29 = slot_pose(29)
    ro, ec = EV["rules_out"], EV["end_card"]
    a = ease(u_of(t, t0, ro))
    loc = lerp(tp(s29 - 11.0, -1.4, 2.3), tp(s29 - 7.5, -1.2, 2.0), a)
    tgt = np.broadcast_to(tp(LAP - 40.0, 0.0, 0.5), (m, 3)).copy()
    b = ease(u_of(t, ro, ec))
    tgt = tgt * (1 - 0.35 * b[:, None]) + (p29 + [0, 0, 0.3]) * (0.35 * b[:, None])
    c = ease(u_of(t, ec, t1))
    loc = loc * (1 - c[:, None]) + tp(s29 - 20.0, 0.0, 10.5) * c[:, None]
    tgt = tgt * (1 - c[:, None]) + tp(LAP - 52.0, 0.0, 0.0) * c[:, None]
    cam = camera(loc, tgt, 28.0 - 4.0 * c, smooth=(0.3, 0.25))
    pulse = 10.0 + 6.0 * (0.5 + 0.5 * np.cos(2 * np.pi * (t - EV["rules_in"]) / (2 * BEAT)))
    glow = np.concatenate([np.broadcast_to(np.r_[p29, y29], (m, 4)), pulse[:, None]], 1)
    helm = {pid: look_around(t, pid) for pid in karts}
    return Plan("cta", f, t, karts, vis, cam, np.zeros((m, 3)), preset="back",
                props={"slot_glow": glow, "helmet_yaw": helm,
                       "points": {"slot": np.broadcast_to(p29 + [0, 0, 0.3], (m, 3))}})


PLANS.update({"hook": hook_plan, "prize": prize_plan, "reveal": reveal_plan, "empty": empty_plan,
              "drop": drop_plan, "flood": flood_plan, "cta": cta_plan})
