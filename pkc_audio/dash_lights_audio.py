"""Effects and mix of "5 dashboard lights": the voice leads, a low engine and small sounds tied to what is on the screen, no music."""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import dash_lights as D  # noqa: E402
from pkc_audio import sfx  # noqa: E402

SR = 48000; P, S, W, DUR = D.P, D.S, D.WORD, D.DUR; N = int(round(DUR * SR)); bus = np.zeros(N + SR * 3)


def put(t, x, g=1.0):
    i = int(max(t, 0) * SR); x = np.asarray(x)[:len(bus) - i]; bus[i:i + len(x)] += x * g


def ding(db=-15, f=1245):
    x = sfx.tt(.55); return sfx.norm((np.sin(2 * np.pi * f * x) + .4 * np.sin(2 * np.pi * f * 2.01 * x)) * np.exp(-x / .14) * np.minimum(x / .003, 1), db)


def hiss(d, db, lo=2500, hi=11000):
    return sfx.norm(sfx.band(sfx.noise(d), lo, hi) * np.interp(sfx.tt(d), [0, .06, d * .7, d], [0, 1, .7, 0]), db)


def motor(t0, t1, pts, db):
    """A soft four-cylinder hum with road noise; pts: (time, Hz)."""
    d = t1 - t0; x = sfx.tt(d); f = np.interp(x + t0, *zip(*pts)); ph = 2 * np.pi * np.cumsum(f) / SR; y = np.sin(ph) + .55 * np.sin(2 * ph) + .3 * np.sin(3 * ph + .4) + .18 * np.sin(5 * ph); r = sfx.band(sfx.noise(d), 90, 700) * np.clip((f - 40) / 40, 0, 1.4) * .9
    e = np.minimum(np.minimum(x / .03, 1), np.minimum((d - x) / .04, 1)); put(t0, sfx.norm((np.tanh(y * .8) * np.clip((f - 12) / 20, 0, 1) + r) * e, db))


def main():
    a1 = P["a1b"]; motor(0, S["heat"], [(0, 78), (a1, 78), (a1 + 1, 42), (P["a2"], 44), (S["heat"], 34)], -21); motor(S["heat"], W["b4", "off"] + .4, [(S["heat"], 74), (P["b3"], 74), (P["b4"], 44), (W["b4", "off"], 40), (W["b4", "off"] + .35, 6)], -21)
    motor(S["battery"], S["engine"], [(S["battery"], 72), (P["c4"], 72), (S["engine"], 34)], -21); motor(S["engine"], S["tire"], [(S["engine"], 82), (P["d3"] + .3, 82), (P["d4"] + .3, 40), (S["tire"], 38)], -20); motor(S["tire"], S["recap"], [(S["tire"], 62), (P["e3"], 62), (S["recap"], 112)], -21)
    motor(S["recap"], S["end"], [(S["recap"], 78), (P["f4"], 78), (P["f4"] + .7, 38), (P["f5"], 38), (S["end"], 62)], -21); motor(S["end"], DUR, [(S["end"], 56), (DUR, 60)], -20)
    for n in ("oil", "heat", "battery", "engine", "tire"):                                                  # every light comes on with its chime
        f = 1245 if n in ("oil", "heat", "battery") else 988; put(S[n] + .02, ding(-13, f)); put(S[n] + .20, ding(-16, f))
        if n != "oil":
            put(S[n] - .16, sfx.whoosh(.34, True, -19))
    put(a1 + .06, sfx.screech(.8, -20)); put(W["a1b", "stop"], sfx.impact(.7, db=-13)); put(W["a2", "oil"], sfx.pop(-17)); put(W["a2", "metal"], sfx.pop(-17))
    g0 = W["a2", "grinding"] - .25; d = S["heat"] - g0 - .05; x = sfx.tt(d); put(g0, sfx.norm(sfx.band(sfx.noise(d), 1400, 6500) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 17 * x))) * np.interp(x, [0, .15, d - .2, d], [0, 1, .8, 0]), -21))
    put(S["heat"] + .4, hiss(P["b5"] - S["heat"] - .4, -27)); put(W["b2", "overheating"], sfx.pop(-17)); put(P["b3"], sfx.tap(-15)); put(P["b4"], sfx.tap(-15)); put(P["b5"] - .05, hiss(S["battery"] - P["b5"], -17)); put(W["b5", "open"], sfx.beep(196, .22, -18))
    put(W["c2", "not"], sfx.pop(-15)); put(W["c2", "not"] + .04, ding(-20, 1568)); q = W["c3", "stopped"]; put(q - .1, sfx.norm(sfx.sweep(620, 60, .7) * sfx.decay(.7, .4), -21)); put(q + .1, sfx.beep(165, .28, -17)); put(P["c4"] + .2, sfx.norm(sfx.sweep(420, 70, 1.9, 1.3) * np.interp(sfx.tt(1.9), [0, .1, 1.6, 1.9], [0, 1, .6, 0]), -25))
    put(W["d2", "steady"], sfx.pop(-17)); t = P["d3"]
    while t < P["d4"]:
        put(t, ding(-18, 988)); t += 1 / 3.6
    t = P["d3"] + .3; k = 0
    while t < S["tire"] - .2:                                                                                # the cylinder that does not fire
        put(t, sfx.thump(.16, -15 if k % 3 else -11)); t += (.21, .13, .29)[k % 3]; k += 1
    put(W["d4", "cook"] - .1, hiss(1.5, -21, 300, 2600)); put(W["d4", "cook"], sfx.pop(-15))
    put(P["e2"] - .2, hiss(1.5, -21, 3500, 12000)); put(W["e2", "tires"], sfx.pop(-16)); t = P["e2"] + .2
    while t < S["recap"]:
        put(t, sfx.thump(.10, -19)); t += .16 if t < P["e3"] + .4 else .09
    put(P["e3"], sfx.tap(-15)); put(P["e3"] + .8, sfx.screech(.7, -25))
    for i in range(5):
        put(D.R0 + D.CUT * i, sfx.whoosh(.16, True, -20)); put(D.R0 + D.CUT * i, ding(-17, 1245 if i < 3 else 988))
    put(P["f4"], sfx.impact(.9, db=-10)); put(P["f4"], sfx.screech(.55, -22)); put(P["f5"], ding(-17, 988)); t = S["end"]
    while t < DUR - .1:
        put(t, ding(-23, 1245 if int(t * 10) % 2 else 988)); put(t + .1, sfx.thump(.1, -19)); t += .31
    put(S["end"], hiss(DUR - S["end"], -26)); put(W["g1", "ignores"], sfx.pop(-14)); put(W["g1", "them"] + .12, sfx.whoosh(.25, True, -17)); put(W["g1", "them"] + .32, sfx.pop(-12))
    v, sr = sf.read(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_dash_lights/voice.wav"), dtype="float64"); v = np.pad(v, (0, max(0, N - len(v))))[:N]; v = sosfilt(butter(2, 75, "high", fs=SR, output="sos"), v); k = int(.02 * SR); lev = np.sqrt(np.convolve(v ** 2, np.ones(k * 4) / (k * 4), "same")) + 1e-6; v = v * np.clip((.13 / lev) ** .55, .5, 2.2) * (lev > .004); env = np.abs(v); k = int(.03 * SR); env = np.convolve(env, np.ones(k) / k, "same"); duck = 1 - .42 * np.clip(env / .05, 0, 1); duck = np.convolve(duck, np.ones(k * 2) / (k * 2), "same")
    fx = bus[:N] * duck; fx[-240:] *= np.linspace(1, 0, 240); x = v * 1.15 + fx * 1.05; os.makedirs(os.path.join(ROOT, "renders/dash_lights"), exist_ok=True); raw = os.path.join(ROOT, "renders/dash_lights/raw.wav"); sf.write(raw, np.stack([x, x], 1) / max(1, np.abs(x).max() / .97), SR, subtype="FLOAT"); print("voice over effects:", round(20 * np.log10(np.sqrt((v ** 2).mean()) / np.sqrt((fx ** 2).mean())), 1), "dB")
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "alimiter=limit=0.80:level=false,loudnorm=I=-14:TP=-1.2:LRA=7:linear=true", "-ar", str(SR), os.path.join(ROOT, "renders/dash_lights/mix.wav")], check=True)


if __name__ == "__main__":
    main()
