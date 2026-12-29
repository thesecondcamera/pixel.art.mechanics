"""Effects and mix of "Why does it go clunk?": the clunk is the star, no music."""
from __future__ import annotations
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import park_clunk as D  # noqa: E402  (first: it sets the clock)
from pkc_audio import dash_lights_audio as A, sfx  # noqa: E402

SR = 48000; P, S, W, DUR = D.P, D.S, D.WORD, D.DUR; N = int(round(DUR * SR)); A.bus = bus = np.zeros(N + SR * 3); put, ding = A.put, A.ding; OUT = os.path.join(ROOT, "renders/park_clunk")


def clunk(db):
    """Heavy steel letting go: a low body, inharmonic metal, a short rattle."""
    d = .7; x = sfx.tt(d); n = len(x); y = 1.0 * np.sin(2 * np.pi * (58 * x + 34 * .03 * (1 - np.exp(-x / .03)))) * np.exp(-x / .11)
    y += sum(a * np.sin(2 * np.pi * f * x + f) * np.exp(-x / t) for f, a, t in ((188, .8, .09), (317, .6, .10), (523, .45, .12), (871, .30, .09), (1430, .18, .06)))
    y += .9 * sfx.band(sfx.noise(d), 900, 5200)[:n] * np.exp(-x / .012); k = int(.055 * SR); y[k:] += .35 * y[:-k].copy(); return sfx.norm(np.tanh(1.4 * y), db)


def creak(t0, t1, w0, w1):
    t = t0
    while t < t1:
        k = np.interp(t, [t0, t1], [w0, w1]); put(t, sfx.norm(sfx.sweep(300 + 90 * k, 170, .30) * sfx.decay(.30, .12) + .6 * sfx.band(sfx.noise(.30), 500, 1800) * sfx.decay(.30, .08), -27 + 8 * k)); t += .50 - .25 * k


def main():
    g = lambda *k: W[k]
    creak(0, D.HITS[0] - .1, .6, .8); [put(h, clunk(-6)) for h in D.HITS]; put(S["drop"] - .12, sfx.whoosh(.30, True, -19))
    for i in range(3):                                                                                     # teeth passing under the hook
        put(S["drop"] + .35 + .62 * i, sfx.tap(-17))
    put(D.DROP, clunk(-13)); put(g("b1", "hook"), sfx.pop(-16)); put(g("b1", "locks") + .05, sfx.whoosh(.35, True, -19)); put(g("b1", "locks") + .3, sfx.impact(.4, db=-14))
    put(S["lean"] - .12, sfx.whoosh(.3, True, -19)); creak(g("c1", "whole"), S["snap"], .2, 1.0); creak(S["snap"], D.HITS[1] - .15, .7, 1.3)
    put(S["fix"] - .12, sfx.whoosh(.3, True, -19)); [put(g("e1", "parking") + .05 * i, sfx.tap(-14)) for i in range(5)]; put(g("e1", "then") + .2, sfx.tap(-12)); put(g("e1", "then") + .3, ding(-16, 1568))
    put(S["end"], sfx.pop(-14)); put(DUR - .45, sfx.whoosh(.45, True, -16)); creak(S["end"] + .5, DUR - .2, .2, .6)
    v, _ = sf.read(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_park_clunk/voice.wav"), dtype="float64"); v = np.pad(v, (0, max(0, N - len(v))))[:N]; v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v); k = int(.08 * SR); lev = np.sqrt(np.convolve(v ** 2, np.ones(k) / k, "same")) + 1e-6; v = v * np.clip((.13 / lev) ** .55, .5, 2.2) * (lev > .004)
    k = int(.03 * SR); env = np.convolve(np.abs(v), np.ones(k) / k, "same"); duck = np.convolve(1 - .35 * np.clip(env / .05, 0, 1), np.ones(k * 2) / (k * 2), "same"); fx = bus[:N] * duck; fx[-240:] *= np.linspace(1, 0, 240); x = v * 1.15 + fx; os.makedirs(OUT, exist_ok=True); raw = os.path.join(OUT, "raw.wav"); sf.write(raw, np.stack([x, x], 1) / max(1, np.abs(x).max() / .97), SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "alimiter=limit=0.80:level=false,loudnorm=I=-14:TP=-1.2:LRA=7:linear=true", "-ar", str(SR), os.path.join(OUT, "mix.wav")], check=True)


if __name__ == "__main__":
    main()
