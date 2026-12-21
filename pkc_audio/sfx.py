"""Procedural sound effects for the trailer, placed on the `events` of config/trailer.yaml.

Everything is synthesised here with numpy/scipy (no sample libraries, so no licence questions):
kart engine (2-stroke harmonic model), impacts, thumps, UI taps, typewriter keys, like pop, whooshes,
risers, the beam shimmer, start-light beeps. First pass for the animatic: the M4 animation adds
per-kart engines, passes with Doppler, tyres and crowd on the simulated race.

    .venv/bin/python -I pkc_audio/sfx.py      # renders/trailer/audio/sfx.wav (48 kHz stereo)
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf
import yaml
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders/trailer/audio")
SR = 48000
RNG = np.random.default_rng(7)


# ------------------------------------------------------------------------------------- building blocks
def n_(d):
    return int(round(d * SR))


def tt(d):
    return np.arange(n_(d)) / SR


def noise(d):
    return RNG.standard_normal(n_(d))


def band(x, lo=None, hi=None, order=4):
    if lo and hi:
        sos = butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    elif lo:
        sos = butter(order, lo, btype="high", fs=SR, output="sos")
    else:
        sos = butter(order, hi, btype="low", fs=SR, output="sos")
    return sosfilt(sos, x)


def decay(d, tau, attack=0.002):
    t = tt(d)
    return np.minimum(t / attack, 1.0) * np.exp(-t / tau)


def sweep(f0, f1, d, curve=2.0):
    t = tt(d); u = (t / d) ** (1 / curve) if f1 < f0 else (t / d) ** curve
    f = f0 + (f1 - f0) * u
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def norm(x, db):
    p = np.max(np.abs(x)) + 1e-9
    return x / p * 10 ** (db / 20)


# ---------------------------------------------------------------------------------------- sounds
def impact(d=1.6, f0=95, f1=38, db=-3):
    """Cinematic hit: sub sweep down + low noise burst + short click, long tail."""
    sub = sweep(f0, f1, d) * decay(d, 0.45)
    body = band(noise(d), hi=420) * decay(d, 0.12)
    click = band(noise(d), lo=2500) * decay(d, 0.006)
    return norm(sub + 0.6 * body + 0.25 * click, db)


def thump(d=0.45, db=-6):
    sub = sweep(120, 48, d) * decay(d, 0.09)
    body = band(noise(d), 60, 600) * decay(d, 0.05)
    clank = band(noise(d), 1800, 5000) * decay(d, 0.03)
    return norm(sub + 0.7 * body + 0.25 * clank, db)


def tap(db=-14):
    d = 0.06
    return norm(np.sin(2 * np.pi * 2300 * tt(d)) * decay(d, 0.010) + 0.5 * band(noise(d), lo=3000) * decay(d, 0.003), db)


def key(db=-15):
    d = 0.08
    f = 220 + RNG.uniform(-25, 25)
    thock = np.sin(2 * np.pi * f * tt(d)) * decay(d, 0.018)
    clack = band(noise(d), 1500, 6000) * decay(d, 0.006)
    return norm(thock + 0.8 * clack, db + RNG.uniform(-1.5, 0))


def pop(db=-10):
    d = 0.16
    return norm(sweep(480, 1500, d, curve=0.6) * decay(d, 0.045, attack=0.004), db)


def whoosh(d=0.55, up=True, db=-14):
    """Air movement: band-passed noise whose centre moves up (or down), swelling to the middle."""
    x = noise(d)
    lo, hi = band(x, 200, 900), band(x, 1500, 6000)
    u = tt(d) / d
    mix = u if up else 1 - u
    env = np.sin(np.pi * u) ** 1.5
    return norm(((1 - mix) * lo + mix * hi) * env, db)


def riser(d=0.9, db=-12):
    u = tt(d) / d
    return norm((band(noise(d), lo=1200) * u ** 2.5 + 0.4 * sweep(300, 2200, d) * u ** 3), db)


def shimmer(d=1.2, db=-16):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) * np.exp(-t / RNG.uniform(0.2, 0.6))
            for f in RNG.uniform(2400, 7200, 14))
    return norm(x * np.minimum(t / 0.01, 1), db)


def beam(d, db=-18):
    """Sci-fi hum that builds: two detuned saws + rising filtered noise."""
    t = tt(d); u = t / d
    saw = lambda f: 2 * ((f * t) % 1.0) - 1.0
    raw = saw(110) + saw(110.7) + 0.5 * saw(220.4)
    x = ((1 - u) * band(raw, hi=900) + u * band(raw, hi=3400)) * (0.2 + 0.8 * u)   # the filter opens
    x += 0.3 * band(noise(d), lo=2000) * u ** 2
    return norm(x, db)


def fall(d=0.36, db=-14):
    return norm(sweep(1900, 520, d, curve=1.0) * (0.3 + 0.7 * tt(d) / d), db)


def screech(d, db=-18):
    """Rear tyres spinning on the spot: a squealing narrow band that wobbles, rising with the revs."""
    t = tt(d); u = t / d
    f = 1900 + 500 * u + 120 * np.sin(2 * np.pi * 7 * t)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = 0.6 * band(noise(d), 1500, 4200) * (0.5 + 0.5 * tone) + 0.25 * tone
    return norm(x * np.minimum(t / 0.08, 1), db)


def beep(f=880, d=0.16, db=-12):
    t = tt(d)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t)
    env = np.minimum(t / 0.004, 1) * np.minimum((d - t) / 0.02, 1)
    return norm(x * env, db)


def engine(fcurve, d, db=-12, rough=0.25):
    """2-stroke kart engine: harmonic series on the firing frequency with cycle-to-cycle jitter,
    exhaust noise gated by the firing phase, soft saturation."""
    t = tt(d)
    f = np.interp(t, *zip(*fcurve)) if isinstance(fcurve, list) else np.full_like(t, fcurve)
    jitter = 1 + rough * 0.04 * band(RNG.standard_normal(len(t)), hi=30)
    ph = 2 * np.pi * np.cumsum(f * jitter) / SR
    x = sum((1.0 / k ** 0.75) * np.sin(k * ph + 0.3 * k) for k in range(1, 16))
    gate = (0.5 + 0.5 * np.cos(ph)) ** 6
    x += 1.6 * band(RNG.standard_normal(len(t)), 300, 5000) * gate
    x = np.tanh(1.8 * x / np.max(np.abs(x)))
    return norm(band(x, 40, 9000), db)


def starter(d=0.35, db=-16):
    t = tt(d)
    puls = (np.sin(2 * np.pi * 14 * t) > 0.6).astype(float)
    return norm(band(noise(d), 150, 2500) * band(puls, hi=200) + 0.3 * np.sin(2 * np.pi * 60 * t) * puls, db)


# ------------------------------------------------------------------------------------- placement
def build(cfg):
    ev, dur = cfg["events"], cfg["duration"]
    track = np.zeros(n_(dur + 2.0))

    def put(t, x, fade_out=None):
        i = n_(t)
        x = x.copy()
        if fade_out:
            k = min(len(x), n_(fade_out)); x[-k:] *= np.linspace(1, 0, k)
        track[i:i + len(x)] += x[:len(track) - i]

    # hook (pkc_anim.story.hook_plan): starter, the engine catches, a blip, the revs build while the rear
    # tyres smoke (2.05-2.95), launch at HOOK_LAUNCH with a tyre screech, the kart rips past the lens at
    # HOOK_PASS (whoosh), hard cut on the prize impact
    from pkc_anim.story import HOOK_LAUNCH, HOOK_PASS
    e0 = ev["engine_start"]
    put(e0, starter())
    L = HOOK_LAUNCH - e0 - 0.35
    hook = engine([(0, 45), (0.25, 48), (0.45, 120), (0.75, 70), (1.05, 52), (1.3, 140), (1.55, 96),
                   (1.85, 185), (L - 0.15, 235), (L, 205), (L + 0.12, 260), (L + 0.6, 310)],
                  ev["prize_hit"] - e0 - 0.35, db=-13)
    put(e0 + 0.35, hook, fade_out=0.015)
    put(2.05, screech(HOOK_LAUNCH + 0.25 - 2.05, db=-19), fade_out=0.2)
    put(HOOK_PASS - 0.28, whoosh(0.5, up=False, db=-10))
    put(ev["prize_hit"], impact(db=-2))
    put(ev["prize_title"] - 0.05, shimmer())
    put(ev["drop"] - 0.9, riser(0.9))
    put(ev["drop"], impact(2.0, 110, 34, db=-1))
    # how it works
    put(ev["phone_in"], whoosh(0.35, up=True, db=-18))
    for k in ("click_field", "click_post", "click_follow", "click_like"):
        put(ev[k], tap())
    for tk in ev["type_keys"]:
        put(tk, key())
    put(ev["click_post"] + 0.03, whoosh(0.25, up=True, db=-20))
    put(ev["click_follow"] + 0.02, pop(db=-16))
    put(ev["click_like"] + 0.02, pop(db=-9))
    put(ev["phone_out"], whoosh(0.4, up=False, db=-17))
    b0 = ev["phone_out"] + 0.2
    put(b0, beam(ev["kart_land"] - b0, db=-17), fade_out=0.05)
    put(ev["kart_drop"], fall())
    put(ev["kart_land"], thump(db=-3))
    put(ev["kart_land"], impact(1.0, 80, 40, db=-8))
    # the grid fills: a small landing for every kart, as it touches down in the animation
    from pkc_anim.story import FLOOD_FALL, flood_arrivals
    for k, t in enumerate(flood_arrivals() + FLOOD_FALL):
        put(t, thump(0.3, db=-16 - 2 * (k % 2)))
    # race: an engine bed (three karts, slightly detuned) + a pass on the side and overtake shots
    race = next(s for s in cfg["shots"] if s["kind"] == "race")
    d = race["t1"] - race["t0"]
    bed = sum(engine([(0, f), (d * 0.4, f * 1.06), (d * 0.7, f * 0.97), (d, f * 1.04)], d, db=-14)
              for f in (168, 176, 184))
    put(race["t0"], norm(bed, -11), fade_out=0.3)
    cuts = [b for b in cfg["music"]["bars"] if race["t0"] < b < race["t1"]]
    for c in (cuts[0], cuts[3]):
        put(c - 0.25, whoosh(0.7, up=False, db=-12))
    put(ev["overtake"] - 0.3, engine([(0, 190), (0.6, 240)], 0.8, db=-12), fade_out=0.3)
    # call to action: beeps on the lights, a soft hit on the end card
    for i, t in enumerate(ev["lights"]):
        put(t, beep(880, db=-13))
    put(ev["end_card"], impact(1.4, 70, 36, db=-9))
    return track[:n_(dur)]


def main():
    with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
        cfg = yaml.safe_load(f)
    os.makedirs(OUT, exist_ok=True)
    x = build(cfg)
    x = x / max(1.0, np.max(np.abs(x)) / 0.89)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)
    print("[sfx] wrote", os.path.join(OUT, "sfx.wav"), f"peak {20 * np.log10(np.max(np.abs(x))):.1f} dBFS")


if __name__ == "__main__":
    sys.exit(main())
