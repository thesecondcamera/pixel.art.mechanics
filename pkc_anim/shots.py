"""Per-frame plans for the trailer shots (pure numpy: no Blender, so plans are cheap and testable).

A Plan holds, for every frame of a shot (global frame index = trailer time x 60):
    karts[pid]  (m, 10)  x, y, z_track, yaw, dz, dpitch, droll, wheel_distance, steer, helmet_lean
                         (the renderer raycasts the real ground height, pitch and roll at x, y, yaw and adds
                         dz / dpitch / droll on top; z_track is the centreline height, used for cameras)
    visible[pid] (m,)    bool
    cam          (m, 7)  location xyz, look-at target xyz, lens mm (after the camera springs)
    cam_rot      (m, 3)  extra local rotation (pitch, yaw, roll) rad: impact shake, dutch angle
    props        dict    per-shot extras, all optional, per-frame arrays:
                         kart_scale {pid: (m,3)}  squash and stretch      helmet_yaw {pid: (m,)}
                         lights {object name: (m,) energy}               points {name: (m,3)} anchors to export
                         slot_glow (m,5) x, y, z, yaw, strength           beam_light (m,4) x, y, z, energy
                         trophy_yaw (m,)   sweep (m,4) x, y, z, energy     show {kart, trophy, floor} (void stage)

Race shots take the karts from the simulated demo race (data/trailer/race_demo.npz): nothing in them is
keyframed by hand. Each race shot maps trailer time to race time (`sim_time`), and its camera rig follows
the karts with a critically damped spring (inertia; the rig is pre-rolled one second so the first frame
is already settled).
"""
from __future__ import annotations
import math
import os
import sys
from dataclasses import dataclass, field

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim.motion import body_motion, ease, impact_shake, smooth_damp, yaw_from_heading  # noqa: E402
from pkc_render.coords import track_pose_blender  # noqa: E402

FPS = 60
DT = 1.0 / FPS
TRACK = dict(np.load(os.path.join(ROOT, "data/track/track.npz")))      # dict: an NpzFile re-reads on every access
STEP = float(TRACK["step"]); N = len(TRACK["centre"]); LAP = STEP * N
with open(os.path.join(ROOT, "config/trailer.yaml")) as _f:
    CFG = yaml.safe_load(_f)
DRIVERS = {i + 1: (u, c) for i, (u, c) in enumerate(CFG["demo_drivers"])}
EV = CFG["events"]
SHOTS = {s["id"]: s for s in CFG["shots"]}
RACE_PATH = os.path.join(ROOT, "data/trailer/race_demo.npz")


# ------------------------------------------------------------------------------------------ helpers
def frames_of(t0, t1):
    """Global frame indices whose time lies in [t0, t1)."""
    f = np.arange(int(math.ceil(t0 * FPS - 1e-6)), int(math.ceil(t1 * FPS - 1e-6)))
    return f, f / FPS


def track_frame(s, lat=0.0, up=0.0):
    """Arrays of track poses: position (m, 3) Blender, heading (m, 3), left (m, 3). s wraps per lap.
    NB: a positive `lat` is to the RIGHT of travel in Blender space (left = -lat); width_left is the room
    on the +lat side.
    Vectorised version of pkc_render.coords.track_pose_blender (same interpolation, same axes)."""
    s = np.atleast_1d(np.asarray(s, float))
    lat = np.broadcast_to(np.asarray(lat, float), s.shape); up = np.broadcast_to(np.asarray(up, float), s.shape)
    u = (s / STEP) % N
    i = np.floor(u).astype(int); f = (u - i)[:, None]; j = (i + 1) % N
    c = TRACK["centre"][i] * (1 - f) + TRACK["centre"][j] * f
    nrm = TRACK["normal"][i] * (1 - f) + TRACK["normal"][j] * f
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    tg = TRACK["tangent"][i] * (1 - f) + TRACK["tangent"][j] * f
    h = TRACK["height"][i] * (1 - f[:, 0]) + TRACK["height"][j] * f[:, 0]
    xz = c + lat[:, None] * nrm
    P = np.stack([xz[:, 0], -xz[:, 1], h + up], 1)                      # glTF (X, Y, Z) -> Blender (X, -Z, Y)
    H = np.stack([tg[:, 0], -tg[:, 1], np.zeros(len(s))], 1)
    H /= np.linalg.norm(H, axis=1, keepdims=True)
    L = np.stack([-H[:, 1], H[:, 0], np.zeros(len(s))], 1)
    return P, H, L


def track_value(name, s):
    u = (np.asarray(s, float) / STEP) % N
    i = np.floor(u).astype(int); f = u - i
    a = TRACK[name]
    return a[i] * (1 - f) + a[(i + 1) % N] * f


@dataclass
class Plan:
    name: str
    frames: np.ndarray
    t: np.ndarray
    karts: dict
    visible: dict
    cam: np.ndarray
    cam_rot: np.ndarray
    scene: str = "circuit"
    preset: str = "back"
    props: dict = field(default_factory=dict)
    anchors: tuple = ()
    look_overrides: dict | None = None
    sim_t: np.ndarray | None = None          # race time per frame (race shots), for the leaderboard
    mount: tuple | None = None               # (pid, cam (m,3), target (m,3)) in the kart's chassis frame:
                                             # an on-board camera, moved rigidly by the rendered kart
    raycast: bool = True                     # False: z column is the final height (void stage, flying karts)

    def window(self, frames):
        """Sub-plan for a subset of this plan's frames (preview step, or a frame range)."""
        k = np.searchsorted(self.frames, frames)
        m = len(self.frames)

        def sl(v):                       # per-frame arrays (also inside nested prop dicts) are sliced
            if isinstance(v, dict):
                return {n: sl(x) for n, x in v.items()}
            return v[k] if isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == m else v
        return Plan(self.name, self.frames[k], self.t[k], sl(self.karts), sl(self.visible), self.cam[k],
                    self.cam_rot[k], self.scene, self.preset, sl(self.props), self.anchors, self.look_overrides,
                    None if self.sim_t is None else self.sim_t[k],
                    None if self.mount is None else (self.mount[0], self.mount[1][k], self.mount[2][k]),
                    self.raycast)


def sun_rel(heading, side_deg, elevation=17.0, strength=7.0, sky=0.30):
    """Sun placed relative to a direction of travel (a lighting cheat per shot, as on any film set):
    side_deg 0 = sun straight ahead (karts back-lit), 90 = on the left, 180 = behind the karts.
    Returns a sun preset tuple (elevation, azimuth, sun strength, sky strength) for golden_hour."""
    h = np.asarray(heading, float)[:2]; h = h / np.linalg.norm(h)
    a = math.radians(side_deg)
    d = np.array([h[0] * math.cos(a) - h[1] * math.sin(a), h[0] * math.sin(a) + h[1] * math.cos(a)])
    return (float(elevation), float(math.degrees(math.atan2(d[1], d[0]))), float(strength), float(sky))


# ------------------------------------------------------------------------------------------- race data
class RaceData:
    """The simulated demo race, queried at arbitrary race times."""

    def __init__(self, path=RACE_PATH):
        d = np.load(path)
        self.t = d["t"]; self.s = d["s"]; self.lat = d["lat"]; self.v = d["v"]; self.yaw = d["yaw"]
        self.pids = [int(p) for p in d["pids"]]

    def idx(self, pid):
        return self.pids.index(pid)

    def at(self, ts):
        """(m,) race times -> dict of (m, n) arrays s, lat, v, yaw (linear interpolation)."""
        ts = np.asarray(ts, float)
        f = np.interp(ts, self.t, np.arange(len(self.t)))
        i = np.clip(np.floor(f).astype(int), 0, len(self.t) - 2); a = (f - i)[:, None]
        return {k: getattr(self, k)[i] * (1 - a) + getattr(self, k)[i + 1] * a for k in ("s", "lat", "v", "yaw")}

    def order(self, ts):
        st = self.at(np.atleast_1d(ts))["s"][0]
        return [self.pids[j] for j in np.argsort(-st)]


_RACE = None


def race():
    global _RACE
    if _RACE is None:
        _RACE = RaceData()
    return _RACE


def kart_rows(ts, st, pid_index, pid):
    """Kart pose rows (m, 10) for one kart from race state arrays."""
    j = pid_index
    s = st["s"][:, j]; lat = st["lat"][:, j]; v = st["v"][:, j]; yr = st["yaw"][:, j]
    P, H, _ = track_frame(s, lat)
    yaw = yaw_from_heading(H[:, 0], H[:, 1]) - yr      # sim yaw > 0 steers toward +lat = right = clockwise
    bm = body_motion(ts, yaw, v, pid)
    return np.stack([P[:, 0], P[:, 1], P[:, 2], np.unwrap(yaw), bm["dz"], bm["pitch"], bm["roll"], wheel_display(s),
                     bm["steer"], bm["lean"]], 1)


WHEEL_RADIUS = 0.215
SPIN_CAP = 0.5                  # rad per 60 fps frame


def wheel_display(s):
    """Rolled distance for the wheel pose, with the spin capped at SPIN_CAP rad per frame. A real wheel at
    130 km/h turns ~2.2 rad per frame: its five spokes would strobe backwards (wagon-wheel effect) and the
    pixel-art frame has no motion blur to hide it. Under the cap they still read as spinning forwards."""
    d = np.diff(np.asarray(s, float), prepend=float(s[0]))
    return float(s[0]) + np.cumsum(np.clip(d, -SPIN_CAP * WHEEL_RADIUS, SPIN_CAP * WHEEL_RADIUS))


def local_to_world(rows, local):
    """Kart-local points (m, 3) (x right, y forward, z up) -> world, using plan rows (flat: no pitch/roll)."""
    yaw = rows[:, 3]; c, sn = np.cos(yaw), np.sin(yaw)
    x = rows[:, 0] + c * local[:, 0] - sn * local[:, 1]
    y = rows[:, 1] + sn * local[:, 0] + c * local[:, 1]
    return np.stack([x, y, rows[:, 2] + local[:, 2]], 1)


def lead_pass():
    import json
    with open(os.path.splitext(RACE_PATH)[0] + ".json") as fh:
        return json.load(fh)["trailer"]["lead_pass"]


def race_cut(k):
    c = SHOTS["S08"]["cuts"]
    return c[k], c[k + 1]


def race_shot(name, t0, t1, sim_time, rig, smooth=(0.30, 0.18), anchors=(), radius=140.0, impacts=(),
              preset="back", preroll=1.0, sun=None):
    """A shot of the simulated race. sim_time(trailer times) -> race times; rig(te, ts, karts, tau) ->
    desired camera (loc (m,3), target (m,3), lens (m,), ref (m,3)). The springs smooth the camera relative
    to `ref` (the subject the operator is following): smoothing world positions of a rig moving at
    130 km/h would leave it metres behind."""
    f, t = frames_of(t0, t1)
    pre = int(round(preroll * FPS))
    fe = np.arange(f[0] - pre, f[-1] + 1); te = fe / FPS
    ts = sim_time(te)
    R = race()
    st = R.at(ts)
    karts = {pid: kart_rows(ts, st, j, pid) for j, pid in enumerate(R.pids)}
    tau = np.clip((te - t0) / (t1 - t0), 0.0, 1.0)
    mount = None
    if isinstance(rig, tuple):                          # ("mount", pid, cam_local, target_local, lens)
        _, mpid, cl, ll, lens = rig
        rows = karts[mpid]
        cl = np.broadcast_to(np.asarray(cl, float), (len(te), 3)); ll = np.broadcast_to(np.asarray(ll, float), (len(te), 3))
        loc = local_to_world(rows, cl); tgt = local_to_world(rows, ll)
        lens = np.full(len(te), float(lens))
        mount = (mpid, cl[pre:].copy(), ll[pre:].copy())
    else:
        loc, tgt, lens, ref = rig(te, ts, karts, tau)
        rl, rt = ref if isinstance(ref, tuple) else (ref, ref)
        loc = rl + smooth_damp(loc - rl, DT, smooth[0]); tgt = rt + smooth_damp(tgt - rt, DT, smooth[1])
    cam = np.concatenate([loc, tgt, np.asarray(lens, float)[:, None]], 1)[pre:]
    karts = {p: a[pre:] for p, a in karts.items()}
    vis = {p: np.linalg.norm(a[:, :2] - cam[:, :2], axis=1) < radius for p, a in karts.items()}
    rot = impact_shake(t, impacts, seed=sum(map(ord, name)))
    if sun is not None:                     # (subject pid, side_deg, elevation): sun relative to its heading
        pid, side, el = sun
        mid = len(t) // 2
        hd = karts[pid][mid, 3]
        preset = sun_rel((-math.sin(hd), math.cos(hd)), side, el)
    return Plan(name, f, t, karts, vis, cam, rot, preset=preset, anchors=tuple(anchors), sim_t=ts[pre:], mount=mount)


# ---------------------------------------------------------------------------------------- race shots
def overtake_plan():
    """race_overtake: the simulated lead pass (your-name on your-rival), wheel to wheel at 130 km/h.
    The camera starts behind the pair (both wings readable), dollies past them on your-name's side and
    ends ahead, low, looking back as the red nose edges in front. The pass lands on events.overtake."""
    R = race()
    t0, t1 = race_cut(4)
    t_pass = float(lead_pass()["t"]); T_pass = float(EV["overtake"])
    iy, ir = R.idx(1), R.idx(3)

    def sim_time(te):
        return t_pass + (te - T_pass)

    def rig(te, ts, karts, tau):
        st = R.at(ts)
        s_mid = (st["s"][:, iy] + st["s"][:, ir]) / 2
        lat_mid = (st["lat"][:, iy] + st["lat"][:, ir]) / 2
        side = np.sign(st["lat"][:, iy] - st["lat"][:, ir]).mean()        # camera on your-name's side
        e = ease(tau)
        d = -6.5 + 11.5 * e
        lat_c = lat_mid + side * (2.7 + 0.6 * np.sin(np.pi * e))
        up = 1.55 - 1.0 * e
        loc, _, _ = track_frame(s_mid + d, lat_c, up)
        tgt, _, _ = track_frame(s_mid + 0.6 - 0.8 * e, lat_mid, 0.42)
        lens = 30.0 - 6.0 * e
        ref, _, _ = track_frame(s_mid, lat_mid, 0.0)
        return loc, tgt, lens, ref

    return race_shot("race_overtake", t0, t1, sim_time, rig, anchors=(1, 3), impacts=[], smooth=(0.22, 0.14),
                     sun=(1, 105, 18))


def low_plan():
    """race_low: just after lights out. A low camera off your-name's left rear wheel (your-best-friend is
    on the right), 30 cm above the asphalt, the pack bunched ahead and alongside; the kart pulls away
    from the camera as it accelerates."""
    R = race(); iy = R.idx(1)
    t0, t1 = race_cut(0)

    def rig(te, ts, karts, tau):
        st = R.at(ts)
        s_y = st["s"][:, iy]; lat_y = st["lat"][:, iy]
        along = -3.6 - 1.8 * ease(tau, "in")
        loc, _, _ = track_frame(s_y + along, lat_y - 0.65, 0.28)        # -lat = left
        tgt, _, _ = track_frame(s_y + 9.0, lat_y + 1.1, 0.70)
        ref, _, _ = track_frame(s_y, lat_y, 0.0)
        return loc, tgt, np.full(len(te), 24.0), ref

    return race_shot("race_low", t0, t1, lambda te: 2.3 + (te - t0), rig, anchors=(1, 2, 3), smooth=(0.15, 0.10),
                     sun=(1, 105, 16))


def side_plan():
    """race_side: high-speed side tracking with a long lens, your-name wheel to wheel with your-best-friend
    on the run to the Roggia; the camera holds alongside at kart height, the trees stream behind."""
    R = race(); iy, i2 = R.idx(1), R.idx(2)
    t0, t1 = race_cut(1)

    def rig(te, ts, karts, tau):
        st = R.at(ts)
        s_m = (st["s"][:, iy] + st["s"][:, i2]) / 2; lat_y = st["lat"][:, iy]; lat_2 = st["lat"][:, i2]
        side = np.sign(np.mean(lat_y - lat_2))                         # your-name's side: red kart nearest
        room = track_value("width_left" if side > 0 else "width_right", s_m)
        lat_c = np.where(side > 0, np.minimum(lat_y + 4.6, room - 0.4), np.maximum(lat_y - 4.6, -(room - 0.4)))
        loc, _, _ = track_frame(s_m - 1.2 + 1.8 * ease(tau), lat_c, 0.70)
        tgt, _, _ = track_frame(s_m - 0.2, (lat_y + lat_2) / 2, 0.40)
        ref, _, _ = track_frame(s_m, (lat_y + lat_2) / 2, 0.0)
        return loc, tgt, 30.0 - 3.0 * ease(tau), ref              # portrait frame: ~3 m wide at 4.6 m

    return race_shot("race_side", t0, t1, lambda te: 57.7 + (te - t0), rig, anchors=(1, 2), smooth=(0.2, 0.12),
                     sun=(1, 70, 18))


def wheel_plan():
    """race_wheel: camera bolted to your-name's left flank, ahead of the rear wheel and looking back at it,
    as the kart rides the left kerb through Lesmo; the asphalt and the chasing pack stream away behind."""
    t0, t1 = race_cut(2)
    return race_shot("race_wheel", t0, t1, lambda te: 74.0 + (te - t0),
                     ("mount", 1, (-1.00, 0.22, 0.21), (-0.52, -0.80, 0.16), 17.0), sun=(1, 110, 18))


def onboard_plan():
    """race_onboard: over your-name's helmet, wheel to wheel with your-rival's gold kart alongside on the
    left, two seconds before the pass."""
    t0, t1 = race_cut(3)
    return race_shot("race_onboard", t0, t1, lambda te: 77.0 + (te - t0),
                     ("mount", 1, (0.10, -1.10, 1.52), (-1.40, 6.0, 0.50), 19.0), anchors=(3,), sun=(1, 60, 18))


def corner_plan():
    """race_corner: the leaders sweep through the Parabolica late in lap 1, your-name in front. A crane
    on the outside of the corner tracks along and pans with them."""
    R = race(); iy = R.idx(1)
    t0, t1 = race_cut(5)
    s_apex = 4800.0
    t_apex = float(np.interp(s_apex, R.s[:, iy], R.t))
    T_apex = t0 + 0.62 * (t1 - t0)
    P0, H0, _ = track_frame(s_apex - 20.0); P1, H1, _ = track_frame(s_apex + 20.0)
    turn_left = (H0[0, 0] * H1[0, 1] - H0[0, 1] * H1[0, 0]) > 0
    out = 1.0 if turn_left else -1.0                    # outside of the corner as a lateral sign (+lat = right)
    room = float(track_value("width_left" if out > 0 else "width_right", s_apex))
    lat_cam = out * (min(room, 9.0) + 1.5)              # fixed: the width data jumps at escape roads

    def rig(te, ts, karts, tau):
        st = R.at(ts)
        s_y = st["s"][:, iy] % LAP; lat_y = st["lat"][:, iy]
        s_c = s_apex - 26.0 + 34.0 * ease(tau)
        loc, _, _ = track_frame(s_c, lat_cam, 5.2 - 1.2 * ease(tau))
        tgt, _, _ = track_frame(s_y - 3.0, lat_y, 0.4)
        ref, _, _ = track_frame(s_y, lat_y, 0.0)
        return loc, tgt, np.full(len(te), 32.0), (np.zeros_like(loc), ref)   # crane in the world, pan on the kart

    return race_shot("race_corner", t0, t1, lambda te: t_apex + (te - T_apex), rig, anchors=(1, 2, 3),
                     smooth=(0.35, 0.22), sun=(1, 200, 16))


PLANS = {}            # filled below: race shots here, the other shots in pkc_anim.story

PLANS |= {"race_low": low_plan, "race_side": side_plan, "race_wheel": wheel_plan, "race_onboard": onboard_plan,
         "race_overtake": overtake_plan, "race_corner": corner_plan}


def plan(name):
    if name not in PLANS:
        import pkc_anim.story  # noqa: F401  (registers the non-race shots)
    return PLANS[name]()


def all_plans():
    import pkc_anim.story  # noqa: F401
    return list(PLANS)
