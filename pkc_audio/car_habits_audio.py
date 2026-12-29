"""Effects and mix of "4 things your car hates": the voice leads, every bad habit has its own sound, no music."""
from __future__ import annotations
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import car_habits as D  # noqa: E402
from pkc_audio import dash_lights_audio as A, sfx  # noqa: E402

SR = 48000; P, S, W, DUR = D.P, D.S, D.WORD, D.DUR; N = int(round(DUR * SR)); A.bus = bus = np.zeros(N + SR * 3); put, motor, hiss, ding = A.put, A.motor, A.hiss, A.ding; OUT = os.path.join(ROOT, "renders/car_habits")


def vroom(t0, t1, off, db):
    """The engine of a driver who cannot leave the pedal alone: follows D.throttle, so it is in time with the pistons."""
    x = sfx.tt(t1 - t0); th = np.array([D.throttle(v) for v in np.arange(t0 + off, t1 + off + .01, .005)]); th = np.interp(x, np.arange(len(th)) * .005, th); th = sosfilt(butter(1, 9, "low", fs=SR, output="sos"), th); f = 46 + 120 * th; ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(a * np.sin(k * ph + k) for k, a in ((.5, .5), (1, 1), (1.5, .45), (2, .7), (3, .45), (4, .3), (6, .18))); y = np.tanh(y * 1.3) * (.45 + .75 * th) + sfx.band(sfx.noise(t1 - t0), 200, 2600)[:len(x)] * .5 * th; e = np.minimum(np.minimum(x / .01, 1), np.minimum((t1 - t0 - x) / .03, 1)); put(t0, sfx.norm(y * e, db))


def main():
    g = lambda *k: W[k]; E = D.END; vroom(S["rev"], P["a2"] + .1, -S["rev"], -16); vroom(P["a2"] + .1, E["rev"], -S["rev"], -21); vroom(P["e2"] - .15, DUR, -DUR, -16)
    motor(S["fuel"], E["fuel"], [(S["fuel"], 74), (g("b2", "burn"), 70), (E["fuel"], 26)], -21); motor(S["brake"], E["brake"], [(S["brake"], 70), (g("c2", "use"), 84), (g("c2", "use") + .4, 118), (E["brake"], 84)], -21); motor(S["end"], P["e2"], [(S["end"], 52), (P["e2"], 58)], -20)
    put(0, sfx.impact(.6, db=-15))
    for n in ("fuel", "rev", "park", "end"):
        put(S[n] - .15, sfx.whoosh(.34, True, -18)); put(S[n] + .02, ding(-15, 1245 if n != "end" else 988))
    put(g("a2", "oil"), sfx.pop(-16)); t0 = g("a2", "it"); d = E["rev"] - t0 - .05; x = sfx.tt(d); put(t0, sfx.norm(sfx.band(sfx.noise(d), 1400, 6500) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 15 * x))) * np.interp(x, [0, d * .6, d], [0, 1, .8]), -23))
    for i in range(3):
        put(S["fuel"] + .35 + .33 * i, sfx.beep(784, .10, -20))
    put(g("b2", "pump"), sfx.pop(-15)); d = E["fuel"] - P["b2"] - .2; x = sfx.tt(d); f = np.interp(x + P["b2"], [P["b2"], g("b2", "low"), g("b2", "burn"), E["fuel"] - .3], [330, 350, 690, 110]); put(P["b2"], sfx.norm(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .3 * np.interp(x, [0, .3, d - .1, d], [0, 1, 1, 0]) + np.sin(2 * np.pi * np.cumsum(f) / SR), -25)); put(g("b2", "burn"), hiss(1.0, -20)); put(g("b2", "burn") + .05, sfx.thump(.3, -11)); put(g("b2", "low"), sfx.beep(196, .2, -18))
    put(S["brake"], sfx.screech(1.4, -19)); put(S["brake"], hiss(P["c2"], -23, 1500, 9000)); put(P["c2"] + .1, hiss(g("c2", "use") - P["c2"], -21, 1500, 9000)); put(g("c2", "hot"), sfx.pop(-14)); put(g("c2", "stop"), sfx.beep(165, .28, -17)); put(g("c2", "use"), sfx.tap(-13)); put(g("c2", "use") + .1, ding(-18, 1568))
    t = S["park"] + .5
    while t < P["d3"]:                                                                                       # the metal that holds everything
        k = D.sm(t, g("d2", "holding"), g("d2", "car")); put(t, sfx.norm(sfx.sweep(300 + 80 * k, 170, .32) * sfx.decay(.32, .12) + .6 * sfx.band(sfx.noise(.32), 500, 1800) * sfx.decay(.32, .08), -25 + 7 * k)); t += .55 - .2 * k
    put(g("d2", "metal"), sfx.pop(-14)); put(g("d2", "metal") + .03, ding(-20, 2093)); put(g("d3", "parking") + .05, sfx.impact(.5, db=-13)); [put(g("d3", "parking") + .05 * i, sfx.tap(-15)) for i in range(5)]; put(g("d3", "then"), sfx.tap(-12)); put(g("d3", "then") + .1, ding(-17, 1568))
    t = S["end"]; i = 0
    while t < P["e2"] - .2:
        put(t, ding(-22, 1245 if i % 2 else 988)); put(t + .12, sfx.thump(.12, -17)); t += .31; i += 1
    put(S["end"], hiss(P["e2"] - S["end"], -25)); put(g("e1", "needs"), sfx.pop(-13)); put(P["e2"] - .25, sfx.whoosh(.4, True, -15))
    v, _ = sf.read(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_car_habits/voice.wav"), dtype="float64"); v = np.pad(v, (0, max(0, N - len(v))))[:N]; v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v); k = int(.08 * SR); lev = np.sqrt(np.convolve(v ** 2, np.ones(k) / k, "same")) + 1e-6; v = v * np.clip((.13 / lev) ** .55, .5, 2.2) * (lev > .004)
    k = int(.03 * SR); env = np.convolve(np.abs(v), np.ones(k) / k, "same"); duck = np.convolve(1 - .45 * np.clip(env / .05, 0, 1), np.ones(k * 2) / (k * 2), "same"); fx = bus[:N] * duck; fx[-240:] *= np.linspace(1, 0, 240); x = v * 1.15 + fx; os.makedirs(OUT, exist_ok=True); raw = os.path.join(OUT, "raw.wav"); sf.write(raw, np.stack([x, x], 1) / max(1, np.abs(x).max() / .97), SR, subtype="FLOAT"); print("voice over effects:", round(20 * np.log10(np.sqrt((v ** 2).mean()) / np.sqrt((fx ** 2).mean())), 1), "dB")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "alimiter=limit=0.80:level=false,loudnorm=I=-14:TP=-1.2:LRA=7:linear=true", "-ar", str(SR), os.path.join(OUT, "mix.wav")], check=True)


if __name__ == "__main__":
    main()
