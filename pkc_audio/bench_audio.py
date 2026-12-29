"""Effects and mix of the bench reels: PKC_BENCH=clunk|brake_scream|abs_pedal|engine_tick picks one. The voice leads, no music."""
from __future__ import annotations
import importlib
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402

SR = 48000; NAME = os.environ.get("PKC_BENCH", "clunk")


class Mix:
    def __init__(self, dur):
        self.n = int(round(dur * SR)); self.bus = np.zeros(self.n + SR * 3)

    def put(self, t, x):
        i = max(int(t * SR), 0); self.bus[i:i + len(x)] += x[:len(self.bus) - i]

    def write(self, voice, out, duck=.35):
        v, _ = sf.read(voice, dtype="float64"); v = np.pad(v, (0, max(0, self.n - len(v))))[:self.n]; v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v); k = int(.08 * SR); lev = np.sqrt(np.convolve(v ** 2, np.ones(k) / k, "same")) + 1e-6; v = v * np.clip((.13 / lev) ** .55, .5, 2.2) * (lev > .004)
        k = int(.03 * SR); env = np.convolve(np.abs(v), np.ones(k) / k, "same"); dk = np.convolve(1 - duck * np.clip(env / .05, 0, 1), np.ones(k * 2) / (k * 2), "same"); fx = self.bus[:self.n] * dk; fx[-240:] *= np.linspace(1, 0, 240); x = v * 1.15 + fx; raw = out + ".raw.wav"; sf.write(raw, np.stack([x, x], 1) / max(1, np.abs(x).max() / .97), SR, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "alimiter=limit=0.80:level=false,loudnorm=I=-14:TP=-1.2:LRA=7:linear=true", "-ar", str(SR), out], check=True); os.remove(raw)


def clunk(db):
    """Heavy steel letting go: a low body, inharmonic metal, a short rattle."""
    d = .7; x = sfx.tt(d); n = len(x); y = 1.0 * np.sin(2 * np.pi * (58 * x + 34 * .03 * (1 - np.exp(-x / .03)))) * np.exp(-x / .11)
    y += sum(a * np.sin(2 * np.pi * f * x + f) * np.exp(-x / t) for f, a, t in ((188, .8, .09), (317, .6, .10), (523, .45, .12), (871, .30, .09), (1430, .18, .06)))
    y += .9 * sfx.band(sfx.noise(d), 900, 5200)[:n] * np.exp(-x / .012); k = int(.055 * SR); y[k:] += .35 * y[:-k].copy(); return sfx.norm(np.tanh(1.4 * y), db)


def creak(m, t0, t1, w0, w1):
    t = t0
    while t < t1:
        k = np.interp(t, [t0, t1], [w0, w1]); m.put(t, sfx.norm(sfx.sweep(300 + 90 * k, 170, .30) * sfx.decay(.30, .12) + .6 * sfx.band(sfx.noise(.30), 500, 1800) * sfx.decay(.30, .08), -27 + 8 * k)); t += .50 - .25 * k


def fx_clunk(m, D):
    P, S, W = D.P, D.S, D.WORD; g = lambda *k: W[k]; wh = lambda t, db=-19: m.put(t - .12, sfx.whoosh(.30, True, db))
    creak(m, 0, D.HITS[0] - .1, .6, .8); [m.put(h, clunk(-6)) for h in D.HITS]; [m.put(h + d, sfx.tap(-20)) for h in D.HITS for d in (.27, .46)]; wh(S["drop"])
    for i in range(3):
        m.put(S["drop"] + .35 + .62 * i, sfx.tap(-17))
    m.put(D.DROP, clunk(-13)); m.put(g("b1", "hook"), sfx.pop(-16)); wh(D.SIDE); m.put(D.SIDE + .25, sfx.impact(.4, db=-14)); wh(S["lean"]); m.put(D.FALL, sfx.thump(.4, -9)); creak(m, D.FALL + .15, S["snap"], .3, 1.0)
    creak(m, S["snap"], D.HITS[1] - .15, .7, 1.3); m.put(D.LAND, sfx.thump(.5, -7)); m.put(D.LAND + .02, clunk(-16)); wh(S["fix"]); m.put(g("e1", "parking") + .24, clunk(-14)); wh(D.SETTLE); m.put(D.SETTLE + .5, clunk(-17)); m.put(S["end"], sfx.pop(-14)); m.put(D.DUR - .45, sfx.whoosh(.45, True, -16)); creak(m, S["end"] + .5, D.DUR - .2, .2, .6)


if __name__ == "__main__":
    mod, take, run = {"clunk": ("bench_reel", "park_clunk", fx_clunk)}.get(NAME) or (f"bench_{NAME}", NAME, None)
    D = importlib.import_module("pkc_anim." + mod); m = Mix(D.DUR); (run or D.sound)(m, D); out = os.path.join(ROOT, "renders", "bench_" + ("reel" if NAME == "clunk" else NAME)); os.makedirs(out, exist_ok=True); m.write(os.path.join(ROOT, f"cache/vo_gemini/Orus/fl_{take}/voice.wav"), os.path.join(out, "mix.wav")); print(out, D.DUR)
