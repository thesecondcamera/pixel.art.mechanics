"""Effects and mix of "Why does a kart spit fire?": the engine sings, time stops, small mechanical sounds, one big bang. No music.
The engine note of the last instant is the one of the first, so the loop has no step."""
from __future__ import annotations
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import fire_kart as D  # noqa: E402
from pkc_audio import sfx  # noqa: E402

SR = 48000; P, E, W, DUR = D.P, D.E, D.WORD, D.DUR; N = int(round(DUR * SR)); bus = np.zeros(N + SR * 3)


def put(t, x, g=1.0):
    x = np.asarray(x)
    if t < 0:
        x = x[int(-t * SR):]; t = 0
    i = int(t * SR); x = x[:len(bus) - i]; bus[i:i + len(x)] += x * g


def fade(x, a=.02, b=.05):
    n = len(x); t = np.arange(n) / SR; return x * np.clip(t / a, 0, 1) * np.clip((n / SR - t) / b, 0, 1)


def bang(p=1.0, db=-9, d=.45):
    """A pop in the exhaust: a crack, a low thud, a breath of fire."""
    x = sfx.sweep(190, 45, d) * sfx.decay(d, .06 * p ** .5, .001) + .9 * sfx.band(sfx.noise(d), 250, 3200) * sfx.decay(d, .035, .0008) + .35 * sfx.band(sfx.noise(d), 120, 900) * sfx.decay(d, .14 * p, .01); return sfx.norm(np.tanh(2.4 * x / np.abs(x).max()), db)


def motor(t0, t1, pts, db):
    put(t0, fade(sfx.engine([(a - t0, f) for a, f in pts], t1 - t0, db=db), .015, .03))


def tick(db=-22, f=1700):
    return sfx.norm(np.sin(2 * np.pi * f * sfx.tt(.05)) * sfx.decay(.05, .008) + .4 * sfx.band(sfx.noise(.05), lo=3000) * sfx.decay(.05, .004), db)


def slow(th0, th1, db):
    """The strokes in slow motion: a soft breath each time the piston passes an end."""
    ts = np.linspace(P["a3"], D.BOOM, 4000); th = np.array([D.theta(t) for t in ts])
    for a in range(int(th0), int(th1) + 1, 180):
        t = float(np.interp(a, th, ts)); put(t - .02, sfx.thump(.16, db)); put(t, tick(db - 6, 900))


def main():
    hi = 236                                                                                       # off the gas: the note falls; on: it climbs
    motor(0, D.FZ + .02, [(0, 150), (W["a1", "when"] + .1, 126), (W["a1", "when"] + .32, 165), (D.OFF - .08, hi), (D.OFF + .1, 196), (D.FZ, 150)], -20); put(D.FZ, fade(sfx.norm(sfx.sweep(150, 24, .55, 1.5) * sfx.decay(.55, .22), -13)))
    for j, (t, p) in enumerate(D.POPS):
        if abs(t - (D.BOOM - .02)) > .01:
            put(t, bang(p, -13 + 3 * (p - 1) - 3 * (P["e4"] <= t < E["e4"])))
    put(D.FZ, sfx.impact(.8, 120, 40, db=-13)); put(D.FZ + .02, sfx.shimmer(1.0, -25)); put(P["a3"], sfx.whoosh(.8, True, -19)); put(D.OPEN - .05, sfx.key(-13)); put(D.OPEN + .02, sfx.tap(-14)); put(D.OPEN + .05, sfx.whoosh(.55, False, -18))
    x = sfx.tt(D.BOOM - P["a3"]); put(P["a3"], fade(sfx.norm(np.sin(2 * np.pi * 55 * x) + .5 * np.sin(2 * np.pi * 82.5 * x + np.sin(x * .7)) + .25 * sfx.band(sfx.noise(len(x) / SR), 80, 300)[:len(x)], -29), .6, .2))   # the hush of stopped time
    slow(720, 1260, -21); slow(1440, 2160, -23)
    put(W["b2", "air"], fade(sfx.norm(sfx.band(sfx.noise(.95), 700, 4200), -24), .15, .3)); [put(W["b2", "fuel"] + .07 * i, sfx.pop(-25)) for i in range(5)]
    put(D.IGN - .06, sfx.norm(sfx.band(sfx.noise(.09), lo=2500) * np.sign(np.sin(2 * np.pi * 120 * sfx.tt(.09))), -17)); put(D.IGN, sfx.impact(.8, 130, 42, db=-10)); put(D.IGN, fade(sfx.norm(sfx.band(sfx.noise(.9), 90, 1400) * sfx.decay(.9, .30, .01), -16)))
    put(D.LIFT, sfx.key(-10)); put(D.LIFT + .12, sfx.thump(.22, -12)); put(W["b6", "air"], fade(sfx.norm(sfx.band(sfx.noise(.7), 2500, 7000), -31), .1, .3)); [put(W["b7", "fuel"] + .13 * i, sfx.pop(-23)) for i in range(4)]
    for i in range(5):
        put(D.FIZ + .09 * i, sfx.norm(sfx.band(sfx.noise(.05), lo=2500) * sfx.decay(.05, .015), -18 - i))
    put(W["c2", "nothing"], sfx.norm(sfx.sweep(300, 85, .42) * sfx.decay(.42, .16, .01), -16)); put(W["c2", "nothing"] + .02, sfx.beep(147, .22, -20))
    d = E["c5"] - W["c4", "leaves"]; put(W["c4", "leaves"], fade(sfx.norm(sfx.band(sfx.noise(d), 200, 1500) * np.linspace(.3, 1, int(round(d * SR))), -25), .2, .3)); put(W["c5", "scorching"], fade(sfx.norm(sfx.band(sfx.noise(1.2), 3500, 11000), -26), .1, .7))
    r = D.BOOM - P["d1"]; put(P["d1"], sfx.riser(r - .10, -15)); put(D.BOOM - .01, bang(1.75, -2.5, .8)); put(D.BOOM - .01, sfx.impact(1.3, 105, 32, db=-4))
    motor(D.BOOM + .02, DUR, [(D.BOOM, 196), (P["e1"], 172), (P["e3"], 160), (E["e3"], 178), (E["e4"], 168), (DUR, 150)], -21)
    t = W["e2", "wasted"]; put(P["e2"] - .2, sfx.whoosh(.5, True, -19)); d = E["e4"] - t; put(t, fade(sfx.norm(sfx.band(sfx.noise(d), 3000, 9000) * (.4 + .6 * (np.random.default_rng(3).random(int(round(d * SR))) > .9995).cumsum() % 2), -31), .3, .3)); put(W["e4", "does"], sfx.pop(-14)); put(W["e4", "exactly"], sfx.pop(-14)); put(W["e4", "exactly"] + .05, sfx.beep(1320, .10, -20)); put(E["e4"] + .1, sfx.whoosh(.6, False, -19))
    v, _ = sf.read(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_fire_kart/voice.wav"), dtype="float64"); v = np.pad(v, (0, max(0, N - len(v))))[:N]; v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v); k = int(.08 * SR); lev = np.sqrt(np.convolve(v ** 2, np.ones(k) / k, "same")) + 1e-6; v = v * np.clip((.13 / lev) ** .55, .5, 2.2) * (lev > .004)
    k = int(.03 * SR); env = np.convolve(np.abs(v), np.ones(k) / k, "same"); duck = np.convolve(1 - .45 * np.clip(env / .05, 0, 1), np.ones(k * 2) / (k * 2), "same"); fx = bus[:N] * duck; x = v * 1.15 + fx * 1.05
    out = os.path.join(ROOT, "renders/fire_kart"); os.makedirs(out, exist_ok=True); raw = os.path.join(out, "raw.wav"); sf.write(raw, np.stack([x, x], 1) / max(1, np.abs(x).max() / .97), SR, subtype="FLOAT"); on = env > .01; print("voice over effects while speaking:", round(20 * np.log10(np.sqrt((v[on] ** 2).mean()) / np.sqrt((fx[on] ** 2).mean())), 1), "dB")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "alimiter=limit=0.80:level=false,loudnorm=I=-14:TP=-1.2:LRA=7:linear=true", "-ar", str(SR), os.path.join(out, "mix.wav")], check=True)


if __name__ == "__main__":
    main()
