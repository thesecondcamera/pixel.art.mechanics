"""Voice, beat, engine and pedals of the feet game -> renders/feet_game_mix.wav.   .venv/bin/python -I pkc_audio/feet_game_audio.py DIR  (DIR holds plan.json)"""
from __future__ import annotations
import json, os, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402

P = json.load(open(os.path.join(sys.argv[1], "plan.json"))); SR, B, EV, RUN = 48000, P["beat"], P["ev"], P["run"]; DUR = P["N"] / 30; NB = int(DUR / B); D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_feet_game")
v = np.zeros(int(DUR * SR), "f")
for k, t in {"a1": .0, "a2": 1.30, "b1": 19.55 * B - .1, "c1": 43.6 * B + .25, "e1": P["last"] * B - .35, "e2": P["last"] * B + .74}.items():
    a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); a = resample_poly(a, SR, sr); i = int(t * SR); a = a[:len(v) - i]; v[i:i + len(a)] += a
sf.write(os.path.join(D, "voice.wav"), v, SR); m = Mix(DUR); tt = lambda d: np.arange(int(d * SR)) / SR                    # noqa: E731


def fade(x, a=.004, b=.02):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


def kick():
    t = tt(.26); return sfx.norm(np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t / .018)) * .35)) * np.exp(-t / .09), -9)


def hat(d, db):
    t = tt(.09); return sfx.norm(sfx.band(sfx.noise(.09)[:len(t)], 7000, 15000) * np.exp(-t / d), db)


def clap():
    t = tt(.18); return sfx.norm(sfx.band(sfx.noise(.18)[:len(t)], 900, 6000) * (np.exp(-t / .045) + .6 * np.exp(-np.abs(t - .012) / .004)), -14)


def bass(f, d, db):
    t = tt(d); x = sum(np.sin(2 * np.pi * f * k * t) / k * np.exp(-t * k * 2.2) for k in range(1, 9)); return fade(sfx.norm(np.tanh(1.6 * x), db), .004, .03)


def stab(fs, d, db):
    t = tt(d); return fade(sfx.norm(sum(np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * t) for f in fs) * np.exp(-t / .12), db))


ROOTS = [55, 55, 43.65, 49]; end = P["last"]
for i in range(NB + 1):
    t = i * B; r = ROOTS[i // 4 % 4]; go = i >= 4
    if t > DUR - .1:
        break
    m.put(t, kick()); m.put(t + B / 2, hat(.05, -25)); m.put(t, hat(.018, -30))
    if go and i % 2:
        m.put(t, clap())
    if go:
        for j, k in enumerate((1, 1, 2, 1)):
            if t + j * B / 4 < DUR - .12:
                m.put(t + j * B / 4, bass(r * k, B / 4 * .92, -17 if j else -15))
        if i % 4 in (0, 3) and i < end:
            m.put(t + (B / 2 if i % 4 == 3 else 0), stab([r * 4, r * 4.757, r * 5.993], .22, -25))
pts = []                                                                                            # engine: climbs through the gears with the speed, sings with the gas
for f, (_, sp, br, g, _) in enumerate(RUN):
    k = (sp - 17) / 22; pts.append((f / 30, 92 + 95 * (.35 + .65 * ((k * 2.3) % 1)) * (.62 + .38 * g) + 45 * k))
e = sfx.engine(pts, DUR, db=-12); gain = np.interp(np.arange(len(e)) / SR, np.arange(len(RUN)) / 30, [.55 + .45 * r[3] for r in RUN]); m.put(0, fade(sfx.norm(e * gain, -19), .02, .05))
for q in EV:
    if q["k"] == "B":
        m.put(q["a"], fade(sfx.screech(max(.22, q["z"] - q["a"]), -16), .01, .08)); m.put(q["a"] - .005, sfx.thump(.25, -11))
    else:
        m.put(q["a"] - .005, sfx.pop(-11)); m.put(q["a"], fade(sfx.whoosh(.35, True, -19)))
m.put(end * B, sfx.pop(-8)); m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/feet_game_mix.wav"))
