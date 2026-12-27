"""Pixel particle FX projected from 3D: tyre dust, burnout smoke, gravel, sparks, sunlit motes, exhaust.

Particles live in world space and are evaluated analytically at any time (spawn time, position,
velocity, linear drag, gravity), so a frame can be drawn on its own: previews that skip frames and
resumed renders give the same particles. Each rendered frame carries its view-projection matrix and its
depth pass (Cycles' Z pass is the planar depth, the same as clip w, checked against ray casts), so every
particle is projected exactly onto the frame and hidden behind whatever is nearer: a kart, a barrier.

Drawing stays pixel art: palette colours only (ramps of config/look.yaml), hard-edged discs lit from the
sun side, translucency by the same 4x4 ordered dither as the overlays, sparks as 1 px streaks.
Emitters per shot are in `build(plan)`; rates and sizes are deliberately modest: dust where a kart
would throw it (kerbs, the landing, a burnout), never a fog over the picture.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

import numpy as np
from PIL import Image

from pkc_anim.shots import FPS, track_value
from pkc_look.pixelart import load_look

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16.0 + 1 / 32.0
SENSOR = 36.0                                     # mm, Blender's default; AUTO fit -> the longer side (height)
REAR_WHEELS = ((-0.51, -0.50, 0.04), (0.51, -0.50, 0.04))
EXHAUST = (0.28, -0.88, 0.36)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramps():
    r = load_look()["ramps"]
    return {
        "dust": [hexrgb(h) for h in r["gravel"][1:]],                       # warm sunlit dust
        "smoke": [hexrgb(h) for h in r["lavender"][2:]],                     # cool tyre smoke
        "gravel": [hexrgb(h) for h in r["asphalt"][1:5]],
        "spark": [hexrgb(h) for h in (r["orange"][3], r["orange"][4], r["yellow"][4], r["light"][1], r["white"][0])],
        "mote": [hexrgb(h) for h in (r["light"][0], r["light"][1], r["white"][0])],
        "gold": [hexrgb(h) for h in (r["yellow"][2], r["yellow"][3], r["yellow"][4], r["light"][1])],
        "exhaust": [hexrgb(h) for h in r["lavender"][3:]],
        "flame": [hexrgb(h) for h in (r["red"][3], r["orange"][3], r["orange"][5], r["yellow"][4], r["white"][0])],
        "boost": [hexrgb(h) for h in (r["cyan"][3], r["cyan"][4], r["cyan"][5], r["cyan"][6], r["white"][0])],
        "snow": [(150, 160, 220), (205, 214, 250), (244, 246, 255)],
        "needle": [(18, 74, 52), (30, 112, 66), (64, 160, 80)],
        "leaf": [(46, 124, 60), (98, 172, 62), (168, 208, 82)],
        "milk": [(214, 220, 232), (244, 246, 250), (255, 255, 255)],
        "stink": [(84, 92, 30), (128, 140, 44), (176, 190, 70)],
    }


KINDS = {"dust": 0, "smoke": 1, "gravel": 2, "spark": 3, "mote": 4, "gold": 5, "exhaust": 6, "flame": 7, "boost": 8, "snow": 9, "needle": 10, "stink": 11, "leaf": 12, "milk": 13}
NAMES = {v: k for k, v in KINDS.items()}


@dataclass
class Particles:
    p0: np.ndarray          # (n, 3) spawn position
    v0: np.ndarray          # (n, 3) spawn velocity
    t0: np.ndarray          # (n,) spawn time (trailer seconds)
    life: np.ndarray        # (n,)
    size: np.ndarray        # (n, 2) radius at birth / at death (m)
    kind: np.ndarray        # (n,) KINDS
    drag: np.ndarray        # (n,) 1/s
    grav: np.ndarray        # (n,) m/s^2 (+ = down)
    alpha: np.ndarray       # (n,) peak opacity
    seed: np.ndarray        # (n,) per-particle phase (twinkle, dither offset)

    @staticmethod
    def concat(parts):
        parts = [p for p in parts if p is not None and len(p.t0)]
        if not parts:
            return Particles(*(np.zeros((0, 3)),) * 2, *(np.zeros(0),) * 2, np.zeros((0, 2)), np.zeros(0, int),
                             *(np.zeros(0),) * 4)
        return Particles(*(np.concatenate([getattr(p, f) for p in parts]) for f in
                           ("p0", "v0", "t0", "life", "size", "kind", "drag", "grav", "alpha", "seed")))

    def at(self, t):
        """Alive particles at time t: (index, position (k,3), age fraction (k,), velocity (k,3))."""
        tau = t - self.t0
        alive = np.flatnonzero((tau >= 0) & (tau < self.life))
        tau = tau[alive]; k = np.maximum(self.drag[alive], 1e-3)
        g = np.zeros((len(alive), 3)); g[:, 2] = -self.grav[alive]
        vt = g / k[:, None]
        e = np.exp(-k * tau)[:, None]
        v0 = self.v0[alive]
        pos = self.p0[alive] + vt * tau[:, None] + (v0 - vt) * (1 - e) / k[:, None]
        vel = vt + (v0 - vt) * e
        return alive, pos, tau / self.life[alive], vel


def spawn(rng, n, pos, vel, t, life, size, kind, drag=2.0, grav=0.0, alpha=0.8, spread=0.0, vspread=(0, 0, 0)):
    """n particles around pos (3,) with velocity vel (3,) + random spread."""
    if n <= 0:
        return None
    p = np.asarray(pos, float) + rng.normal(0, 1, (n, 3)) * np.array([spread, spread, spread * 0.3])
    v = np.asarray(vel, float) + rng.normal(0, 1, (n, 3)) * np.asarray(vspread, float)
    lf = rng.uniform(life[0], life[1], n)
    sz = np.stack([rng.uniform(size[0], size[1], n), rng.uniform(size[2], size[3], n)], 1)
    return Particles(p, v, np.full(n, float(t)) + rng.uniform(0, 1 / FPS, n), lf, sz, np.full(n, KINDS[kind]),
                     np.full(n, float(drag)), np.full(n, float(grav)), np.full(n, float(alpha)), rng.uniform(0, 1, n))


def local_point(row, local):
    """World position of a kart-local point (x right, y forward, z up) from a plan row."""
    x, y, z, yaw = row[0], row[1], row[2], row[3]
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([x + c * local[0] - s * local[1], y + s * local[0] + c * local[1], z + local[2]])


def kart_velocity(rows, i):
    j0, j1 = max(i - 1, 0), min(i + 1, len(rows) - 1)
    if j1 == j0:
        return np.zeros(3)
    v = (rows[j1, :3] - rows[j0, :3]) * FPS / (j1 - j0)
    v[2] = 0.0
    return v


# ------------------------------------------------------------------------------------------ emitters
def wheel_dust(plan, pid, rng, rate, kind="dust", heavy_gravel=0.0, t_from=None, t_to=None, preroll=0.8):
    """Dust (or smoke) from both rear wheels of a moving kart, at `rate` particles/s per wheel (a number,
    or a function of (row, speed) -> rate). Spawned since `preroll` s before the shot, so the trail is
    already there on the first frame."""
    rows = plan.karts[pid]
    out = []
    n0 = -int(preroll * FPS)
    for i in range(n0, len(rows)):
        t = plan.t[0] + i / FPS
        if (t_from is not None and t < t_from) or (t_to is not None and t > t_to):
            continue
        k = min(max(i, 0), len(rows) - 1)
        v = kart_velocity(rows, k)
        row = rows[k].copy()
        if i < 0:                                       # before the shot: extrapolate back along the velocity
            row[:3] = rows[0, :3] + v * (i / FPS)
        spd = float(np.linalg.norm(v))
        r = rate(row, spd) if callable(rate) else rate
        for w in REAR_WHEELS:
            n = rng.poisson(r / FPS)
            p = local_point(row, w)
            if kind == "smoke":
                out.append(spawn(rng, n, p, v * 0.10 + [0, -0.8, 0.5], t, (1.0, 1.9), (0.12, 0.22, 0.8, 1.4), "smoke",
                                 drag=1.4, grav=-0.35, alpha=0.85, spread=0.10, vspread=(0.9, 0.9, 0.35)))
            else:
                out.append(spawn(rng, n, p, v * 0.18 + [0, 0, 0.7], t, (0.35, 0.9), (0.05, 0.09, 0.22, 0.42), "dust",
                                 drag=2.4, grav=0.4, alpha=0.65, spread=0.05, vspread=(0.7, 0.7, 0.4)))
            if heavy_gravel > 0:
                out.append(spawn(rng, rng.poisson(heavy_gravel / FPS), p, v * 0.35 + [0, 0, 1.6], t, (0.25, 0.5),
                                 (0.02, 0.035, 0.02, 0.03), "gravel", drag=0.6, grav=9.8, alpha=1.0, vspread=(1.2, 1.2, 0.8)))
    return Particles.concat(out)


def impact(rng, pos, t, dust=40, sparks=24, gravel=14, scale=1.0):
    """A kart landing from the sky: a low dust ring, sparks off the floor tray, a few stones."""
    out = []
    for _ in range(dust):
        a = rng.uniform(0, 2 * np.pi); sp = rng.uniform(3.0, 7.0) * scale
        out.append(spawn(rng, 1, pos + [0.7 * math.cos(a), 0.9 * math.sin(a), 0.05], [sp * math.cos(a), sp * math.sin(a), 0.8],
                         t, (0.45, 0.95), (0.10, 0.16, 0.40, 0.70), "dust", drag=3.2, grav=0.3, alpha=0.8))
    for _ in range(sparks):
        a = rng.uniform(0, 2 * np.pi); sp = rng.uniform(4.0, 9.0) * scale
        out.append(spawn(rng, 1, pos + [0.0, 0.0, 0.08], [sp * math.cos(a), sp * math.sin(a), rng.uniform(1.0, 4.0)],
                         t, (0.18, 0.42), (0.01, 0.01, 0.01, 0.01), "spark", drag=1.0, grav=9.8, alpha=1.0))
    for _ in range(gravel):
        a = rng.uniform(0, 2 * np.pi); sp = rng.uniform(2.0, 5.0) * scale
        out.append(spawn(rng, 1, pos + [0, 0, 0.05], [sp * math.cos(a), sp * math.sin(a), rng.uniform(1.5, 3.5)],
                         t, (0.35, 0.6), (0.025, 0.04, 0.02, 0.03), "gravel", drag=0.5, grav=9.8, alpha=1.0))
    return Particles.concat(out)


def motes(rng, plan, n=70, kind="mote", near=1.5, far=14.0, drift=(0.35, 0.10, 0.04)):
    """Dust motes floating in the low sun, spread through the volume the camera looks into during the
    shot; they live for the whole shot and twinkle."""
    i = len(plan.t) // 2
    c = plan.cam[i, :3]; d = plan.cam[i, 3:6] - c; d /= np.linalg.norm(d)
    side = np.cross(d, [0, 0, 1.0]); side /= max(np.linalg.norm(side), 1e-6)
    dist = rng.uniform(near, far, n)
    pts = c + d * dist[:, None] + side * (rng.uniform(-0.6, 0.6, n) * dist)[:, None] \
        + np.array([0, 0, 1.0]) * (rng.uniform(-0.8, 0.8, n) * dist * 0.9)[:, None]
    span_t = plan.t[-1] - plan.t[0] + 1.0
    v = np.broadcast_to(np.asarray(drift, float), (n, 3)) + rng.normal(0, 0.05, (n, 3))
    return Particles(pts - v * 0.5, v.copy(), np.full(n, plan.t[0] - 0.5), np.full(n, span_t + 0.5),
                     np.stack([rng.uniform(0.008, 0.02, n), rng.uniform(0.008, 0.02, n)], 1), np.full(n, KINDS[kind]),
                     np.full(n, 1e-3), np.zeros(n), np.full(n, 1.0), rng.uniform(0, 1, n))


def exhaust(plan, rng, every=(0.55, 1.1)):
    """Idle exhaust puffs on the grid, each kart on its own rhythm."""
    out = []
    for pid, rows in plan.karts.items():
        vis = plan.visible[pid]
        t = plan.t[0] - rng.uniform(0, 1.0)
        while t < plan.t[-1]:
            i = int(np.clip(round((t - plan.t[0]) * FPS), 0, len(rows) - 1))
            if vis[i]:
                out.append(spawn(rng, rng.integers(2, 4), local_point(rows[i], EXHAUST), [0, 0, 0.45], t, (0.9, 1.4),
                                 (0.04, 0.06, 0.16, 0.26), "exhaust", drag=1.2, grav=-0.2, alpha=0.55, vspread=(0.15, 0.15, 0.1)))
            t += rng.uniform(*every)
    return Particles.concat(out)


def edge_room(row_s, lat):
    return min(float(track_value("width_left", row_s)) - lat, float(track_value("width_right", row_s)) + lat)


def build(plan, ev):
    """The particles of one shot."""
    rng = np.random.default_rng(sum(map(ord, plan.name)))
    n = plan.name
    if n == "hook":
        rows = plan.karts[101]
        parts = [wheel_dust(plan, 101, rng, 120.0, kind="smoke", t_from=2.05, t_to=2.95)]
        from pkc_anim.story import HOOK_LAUNCH
        i = int(round((HOOK_LAUNCH - plan.t[0]) * FPS))
        for w in REAR_WHEELS:
            parts.append(impact(rng, local_point(rows[i], w), HOOK_LAUNCH, dust=12, sparks=0, gravel=0, scale=0.6))
        return Particles.concat(parts)
    if n == "prize":
        return motes(rng, plan, n=55, kind="gold", near=1.6, far=4.2, drift=(0.0, 0.0, 0.10))
    if n == "empty":
        return motes(rng, plan, n=90, near=1.2, far=16.0)
    if n == "drop":
        p = plan.karts[1][-1, :3]
        return impact(rng, p, ev["kart_land"])
    if n == "flood":
        from pkc_anim.story import FLOOD_FALL, flood_arrivals
        parts = []
        for k, ta in enumerate(flood_arrivals()):            # same landing times as the plan and the audio
            rows = plan.karts[k + 2]
            parts.append(impact(rng, rows[-1, :3], ta + FLOOD_FALL, dust=12, sparks=5, gravel=0, scale=0.6))
        return Particles.concat(parts)
    if n == "cta":
        return exhaust(plan, rng)
    if n.startswith("race_"):
        cam = plan.cam[:, :3]
        parts = []
        for pid, rows in plan.karts.items():
            if np.min(np.linalg.norm(rows[:, :3] - cam, axis=1)) > 45.0:
                continue                                    # never near the camera: no particles needed
            if n == "race_wheel" and pid == 1:
                parts.append(wheel_dust(plan, pid, rng, 110.0, heavy_gravel=45.0))
                continue
            s_lat = plan_s_lat(plan, pid)
            if s_lat is None:
                continue

            def rate2(row, spd, s_lat=s_lat, rows=rows):
                k = int(np.argmin(np.abs(rows[:, 0] - row[0]) + np.abs(rows[:, 1] - row[1])))
                s, lat = s_lat[k]
                room = edge_room(s, lat)
                return 60.0 if room < 1.6 else 0.0                   # clean asphalt: none; kerb / dirt: a lot
            parts.append(wheel_dust(plan, pid, rng, rate2))
        if n == "race_wheel":
            rows = plan.karts[1]
            for i in range(0, len(rows), 6):                        # the floor tray kisses the kerb: sparks
                if rng.random() < 0.6:
                    t = plan.t[i]
                    parts.append(spawn(rng, rng.integers(3, 7), local_point(rows[i], (-0.35, -0.2, 0.03)),
                                       kart_velocity(rows, i) * 0.6 + [0, 0, 1.5], t, (0.12, 0.3), (0.01, 0.01, 0.01, 0.01),
                                       "spark", drag=1.0, grav=9.8, alpha=1.0, vspread=(2.5, 2.5, 1.2)))
        return Particles.concat(parts)
    return None


def plan_s_lat(plan, pid):
    """Track (s, lat) of a race kart per plan frame, from the race data (the plan stores world rows)."""
    if plan.sim_t is None:
        return None
    from pkc_anim.shots import race
    R = race()
    st = R.at(plan.sim_t)
    j = R.idx(pid)
    return np.stack([st["s"][:, j], st["lat"][:, j]], 1)


# ------------------------------------------------------------------------------------------- drawing
class FX:
    """Particles for every shot, drawn onto rendered frames."""

    def __init__(self, ev, plans=None, builder=None):
        """plans: name -> Plan (default: the trailer's shots); builder: (plan, ev) -> Particles."""
        self.ev = ev
        self.plans, self.builder = plans, builder or build
        self.puffs = builder is not None                             # billowing outlines for big close smoke (the trailer keeps its discs)
        self.cache = {}
        self.R = ramps()

    def particles(self, name):
        if name not in self.cache:
            if self.plans is None:
                from pkc_anim.shots import plan
                self.plans = plan
            self.cache[name] = self.builder(self.plans(name), self.ev)
        return self.cache[name]

    def draw(self, im, shot, t, meta, depth):
        """Draw the shot's particles alive at time t onto the RGBA image (internal resolution)."""
        P = self.particles(shot)
        if P is None or not len(P.t0):
            return
        idx, pos, age, vel = P.at(t)
        if not len(idx):
            return
        H, W = depth.shape
        VP = np.array(meta["view_proj"])
        hom = np.c_[pos, np.ones(len(pos))] @ VP.T
        w = hom[:, 3]
        ok = w > 0.05
        x = (hom[:, 0] / np.where(ok, w, 1) + 1) / 2 * W
        y = (1 - hom[:, 1] / np.where(ok, w, 1)) / 2 * H
        f_px = meta["camera"]["lens"] / SENSOR * max(W, H)
        a = np.asarray(im).copy()
        order = np.argsort(-w)
        sun = np.asarray(meta.get("sun", {}).get("to_sun", [0, 0, 1]), float)
        R = np.array(meta["camera"]["matrix_world"])[:3, :3]
        sun_cam = R.T @ sun                                     # sun direction in camera space (x right, y up)
        lx, ly = sun_cam[0], -sun_cam[1]
        ln = math.hypot(lx, ly) or 1.0
        lx, ly = lx / ln, ly / ln
        for j in order:
            if not ok[j]:
                continue
            i = idx[j]
            kind = NAMES[int(P.kind[i])]
            ramp = self.R[kind]
            u = age[j]
            if kind == "spark":
                self._spark(a, depth, x[j], y[j], w[j], vel[j], VP, pos[j], u, ramp)
                continue
            r_m = P.size[i, 0] * (1 - u) + P.size[i, 1] * u
            r = r_m * f_px / w[j]
            if kind in ("mote", "gold"):
                tw = 0.5 + 0.5 * math.sin(t * (5.0 + 4.0 * P.seed[i]) + 6.28 * P.seed[i])
                if tw < 0.35 or r < 0.05 and w[j] > 30:
                    continue
                r = max(r, 0.5)
            if r < 0.35 or x[j] < -r - 2 or x[j] > W + r + 2 or y[j] < -r - 2 or y[j] > H + r + 2:
                continue
            r = min(r, 60.0)
            x0, x1 = int(math.floor(x[j] - r)), int(math.ceil(x[j] + r)) + 1
            y0, y1 = int(math.floor(y[j] - r)), int(math.ceil(y[j] + r)) + 1
            x0c, x1c, y0c, y1c = max(x0, 0), min(x1, W), max(y0, 0), min(y1, H)
            if x0c >= x1c or y0c >= y1c:
                continue
            yy, xx = np.mgrid[y0c:y1c, x0c:x1c]
            dx = xx + 0.5 - x[j]; dy = yy + 0.5 - y[j]
            inside = dx * dx + dy * dy <= r * r + (0.25 if r < 1.2 else 0.0)
            puff = self.puffs and r > 7 and kind in ("smoke", "dust")
            if puff:
                th = np.arctan2(dy, dx) + 6.28 * P.seed[i] + 0.5 * u
                lobes = 0.76 + 0.24 * np.abs(np.sin(2.5 * th))              # five round lobes
                inside = dx * dx + dy * dy <= (r * lobes) ** 2
            inside &= depth[y0c:y1c, x0c:x1c] > w[j] - 0.05
            if not inside.any():
                continue
            if kind in ("mote", "gold"):
                col = ramp[min(len(ramp) - 1, int(tw * len(ramp)))]
                a[y0c:y1c, x0c:x1c][inside, :3] = col
                continue
            # opacity: fade in fast, out slowly; dithered (no blending, pixel art)
            op = P.alpha[i] * min(1.0, u / 0.08) * (1 - u) ** 1.3
            thr = BAYER4[(yy + int(P.seed[i] * 4)) % 4, (xx + int(P.seed[i] * 7)) % 4]
            draw = inside & (thr < op)
            if not draw.any():
                continue
            lit = (dx * lx + dy * ly) > -0.15 * r                # the half facing the sun is one step lighter
            if puff:                                             # ...as a round highlight, not a half disc
                lit = (dx - 0.30 * r * lx) ** 2 + (dy - 0.30 * r * ly) ** 2 < (0.62 * r * lobes) ** 2
            base = int(np.clip((1 - u) * (len(ramp) - 2), 0, len(ramp) - 2)) if kind != "gravel" else 0
            c_dark, c_lit = np.array(ramp[base]), np.array(ramp[min(base + 1, len(ramp) - 1)])
            blk = a[y0c:y1c, x0c:x1c]
            blk[draw & lit, :3] = c_lit
            blk[draw & ~lit, :3] = c_dark
        im.paste(Image.fromarray(a, "RGBA"))

    @staticmethod
    def _spark(a, depth, x, y, w, vel, VP, pos, u, ramp):
        """A 1 px streak along the spark's screen motion over 1.5 frames; hot colours, cooling with age."""
        H, W = depth.shape
        p2 = pos - vel * (1.5 / FPS)
        h2 = VP @ np.r_[p2, 1.0]
        if h2[3] <= 0.05:
            return
        x2 = (h2[0] / h2[3] + 1) / 2 * W; y2 = (1 - h2[1] / h2[3]) / 2 * H
        n = int(max(abs(x2 - x), abs(y2 - y))) + 1
        col = ramp[max(0, len(ramp) - 1 - int(u * len(ramp)))]
        for k in range(min(n, 24)):
            px = int(round(x + (x2 - x) * k / n)); py = int(round(y + (y2 - y) * k / n))
            if 0 <= px < W and 0 <= py < H and depth[py, px] > w - 0.05:
                a[py, px, :3] = col
