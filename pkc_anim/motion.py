"""Motion helpers shared by every shot (pure numpy, deterministic, frame-rate independent).

Camera:  smooth_damp() follows a desired path with a critically damped spring (inertia, no overshoot);
         impact_shake() adds short decaying shakes at given times only (never a constant wobble).
Karts:   body_motion() turns a kart trajectory into the small things that sell speed: steering from the
         path curvature, roll and helmet lean from lateral acceleration, pitch from braking/throttle,
         a faint road buzz. Karts have no suspension, so every value stays small.
"""
from __future__ import annotations
import math

import numpy as np

WHEELBASE = 1.05          # m, from the kart template


def yaw_from_heading(hx, hy):
    """Kart forward is +Y; Rz(yaw) maps +Y to (-sin yaw, cos yaw). Same as kart_factory.yaw_from_heading."""
    return np.arctan2(-np.asarray(hx), np.asarray(hy))


def smooth_damp(desired, dt, smooth_time, x0=None, v0=None):
    """Critically damped follow of a (m, k) desired sequence. smooth_time ~ seconds to catch up.
    Exact for any dt (Game Programming Gems 4, 'Critically Damped Ease-In/Ease-Out Smoothing')."""
    desired = np.asarray(desired, dtype=float)
    out = np.empty_like(desired)
    x = desired[0].copy() if x0 is None else np.asarray(x0, float).copy()
    v = np.zeros_like(x) if v0 is None else np.asarray(v0, float).copy()
    w = 2.0 / max(smooth_time, 1e-4)
    for i, d in enumerate(desired):
        e = w * dt
        k = 1.0 / (1.0 + e + 0.48 * e * e + 0.235 * e * e * e)
        ch = x - d
        tmp = (v + w * ch) * dt
        v = (v - w * tmp) * k
        x = d + (ch + tmp) * k
        out[i] = x
    return out


def zero_phase(x, dt, smooth_time):
    """smooth_damp forward then backward: smooth without lag (plans know the whole shot in advance)."""
    x = np.asarray(x, dtype=float)
    f = smooth_damp(x[:, None], dt, smooth_time)[:, 0]
    return smooth_damp(f[::-1, None], dt, smooth_time)[::-1, 0]


def unwrap_angles(a):
    return np.unwrap(np.asarray(a, dtype=float))


def impact_shake(t, impacts, seed=0):
    """Rotational shake (pitch, yaw, roll in radians) for times t: a sum of short bursts.
    impacts: [(time, strength_rad, decay_s)]. Each burst is a few damped oscillations at 9-15 Hz,
    so it reads as a physical jolt (the camera rig absorbing a hit), then the frame is still again."""
    t = np.asarray(t, dtype=float)
    out = np.zeros((len(t), 3))
    rng = np.random.default_rng(seed)
    for (t0, amp, decay) in impacts:
        f = rng.uniform(9.0, 15.0, 3); ph = rng.uniform(0, 2 * np.pi, 3)
        dt_ = t - t0
        env = np.where(dt_ >= 0, np.exp(-np.clip(dt_, 0, None) / decay), 0.0)
        for k, w in enumerate((1.0, 0.6, 0.35)):
            out[:, k] += amp * w * env * np.sin(2 * np.pi * f[k] * np.clip(dt_, 0, None) + ph[k]) * (dt_ >= 0)
    return out


def body_motion(t, yaw_world, v, pid=0):
    """Small body motion for one kart over a trajectory sampled at times t.
    Returns dict of arrays: steer (rad, > 0 left), roll (rad), pitch (rad), lean (rad), dz (m)."""
    t = np.asarray(t, float); v = np.maximum(np.asarray(v, float), 0.0)
    yaw = unwrap_angles(yaw_world)
    n = len(t)
    if n < 3:
        z = np.zeros(n)
        return dict(steer=z, roll=z, pitch=z, lean=z, dz=z)
    yaw_rate = np.gradient(yaw, t)
    acc = np.gradient(v, t)
    kappa = yaw_rate / np.maximum(v, 2.0)                           # path curvature 1/m
    steer = np.arctan(WHEELBASE * kappa) * 1.15                     # a little extra: karts slide a bit
    lat_acc = v * yaw_rate                                          # > 0 turning left
    dt = float(t[1] - t[0])
    sm = lambda x, s=0.12: zero_phase(x, dt, s)   # noqa: E731
    steer = sm(steer, 0.08)
    roll = np.clip(0.006 * lat_acc, -0.035, 0.035)                  # body rolls out of the turn (roll > 0 = left side up), max 2 deg
    lean = np.clip(-0.020 * lat_acc, -0.30, 0.30)                   # helmet rotates about +Y: < 0 leans left, into a left turn
    pitch = np.clip(0.0025 * acc, -0.03, 0.03)                      # pitch > 0 = nose up: the nose dips under braking
    rng = np.random.default_rng(1000 + int(pid))
    ph = rng.uniform(0, 2 * np.pi, 3); fr = rng.uniform(13.0, 19.0, 3)
    buzz = (v / 35.0) * (0.0025 * np.sin(2 * np.pi * fr[0] * t + ph[0]) + 0.0012 * np.sin(2 * np.pi * fr[1] * t + ph[1]))
    return dict(steer=steer, roll=sm(roll), pitch=sm(pitch), lean=sm(lean, 0.2), dz=buzz)


def ease(x, kind="inout"):
    x = np.clip(x, 0.0, 1.0)
    if kind == "in":
        return x * x * x
    if kind == "out":
        return 1 - (1 - x) ** 3
    return x * x * (3 - 2 * x)
