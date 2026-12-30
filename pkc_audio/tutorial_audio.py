"""Sound of the tutorial: voice, engines, small hits on every card, music underneath -> renders/tutorial/audio/mix.wav
    python -I pkc_audio/tutorial_audio.py MUSIC.mp3"""
import json
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import clang, rocket  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402

O = os.path.join(ROOT, "renders/tutorial/audio"); SR = 48000; C = json.load(open(O + "/clock.json")); D = C["duration"]; L = {x["id"]: x for x in C["lines"]}; T = lambda i, k=0: L[i]["words"][k][1]  # noqa: E731
tr = np.zeros(sfx.n_(D + 5)); eng = np.zeros_like(tr)


def put(t, x, fade=.02, to=tr):
    x = np.asarray(x, float).copy(); k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k); i = sfx.n_(max(t, 0)); x = x[:len(to) - i]; to[i:i + len(x)] += x


def motor(a, b, f0=190, f1=270, db=-17):
    d = b - a; put(a, sfx.norm(sfx.engine([(0, f0), (d * .8, f1), (d, f1 * 1.03)], d, db=-10) + .6 * sfx.engine([(0, f0 * 1.31), (d, f1 * 1.29)], d, db=-10), db), .06, eng)


def pop(t, n=0):
    put(t, sfx.pop(-8)); put(t, bell(880 * 2 ** (n / 12), .45, -13))


def whoosh(t, db=-12):
    put(t - .12, sfx.whoosh(.25, True, db))


for i, c in enumerate("bcdef"):                                                # chapter titles
    t = T(c + "1") - .2; whoosh(t, -10); put(t, sfx.impact(1.0, db=-5)); w = L[c + "1"]["words"][2][1] - .1; put(w, sfx.thump(.3, -7)); put(w, bell(784 * 2 ** (i * 2 / 12), .8, -11)); motor(t, T(c + "2") - .15, 180 + 12 * i, 270 + 12 * i, -18 if i != 1 else -40)
motor(0, T("a2") - .1, 170, 280, -15); put(T("a1", 3) - .1, sfx.impact(.8, db=-6))
whoosh(T("a2")); [pop(T("a2", 10) - .1 + .22 * k + (.35 if k == 4 else 0), k * 2) for k in range(5)]
motor(T("b2") - .15, T("b3") - .2, 180, 230, -20); [put(T("b2", 6) + .07 * k, sfx.key(-10)) for k in range(4)]; pop(T("b2", 7) - .05, 4); pop(T("b2", 9) - .05, 7)
pop(T("b3") - .1); pop(T("b3", 6), 3); pop(T("b3", 9), 5); motor(T("b4") - .15, T("c1") - .2, 200, 260, -20); [put(T("b4", 3) + .06 * k, sfx.key(-10)) for k in range(4)]; pop(T("b4", 5), 4)
whoosh(T("c2", 3)); [put(T("c2", 5) - .1 + .045 * k, sfx.key(-13)) for k in range(9)]; [put(T("c2", 8) - .1 + .05 * k, sfx.key(-13)) for k in range(6)]; [pop(T("c2", k) - .05, 2 * (k - 9)) for k in range(9, 14)]
whoosh(T("c3", 6)); put(T("c3", 6), sfx.impact(.7, db=-9)); motor(T("c3", 6) - .1, T("d1") - .2, 200, 300, -16)
put(T("d2") + .05, sfx.tap(-8)); [put(T("d2") + .15 + q, sfx.tap(-9)) for q in (1.2, 1.5)]; whoosh(T("d2", 6), -8); put(T("d2", 6) + .3, sfx.thump(.3, -8)); motor(T("d2", 6), T("d3") - .15, 190, 290, -17); pop(T("d2", 10) - .1, 5)
for k, i in enumerate((0, 5, 8)):
    e = [T("d3", 5), T("d3", 8), T("d4")][k] - .12; s = T("d3", i) - .13; whoosh(s, -9); put(s, sfx.impact(.9, db=-6)); motor(s, e, 200 + 25 * k, 300 + 25 * k, -13)
put(T("d4") - .5, sfx.riser(.6, -12)); [put(T("d4") - .1 + .035 * k, sfx.thump(.12, -12)) for k in range(8)]; put(T("d4", 1) - .05, sfx.impact(1.3, f0=105, f1=28, db=-2)); put(T("d4", 1) - .05, bell(1047, 1, -8)); put(T("d4", 1), cheer(1.1, -15), .3)
motor(T("d5") - .15, T("d6") - .16, 210, 320, -16); pop(T("d5", 2) - .1); pop(T("d5", 7), 4); put(T("d5", 11), bell(1568, .9, -8)); motor(T("d6") - .16, T("e1") - .2, 220, 330, -13); motor(T("d6"), T("e1") - .2, 260, 300, -18)
for k, t in enumerate((T("e2", 6), T("e2", 11), T("e2", 14), T("e2", 14) + .28, T("e2", 20) - .05)):
    pop(t - .05, [0, 2, 4, 5, 9][k])
put(T("e2", 22) - .1, sfx.thump(.4, -5)); put(T("e2", 24) - .05, bell(262, .6, -9))
for k, t in enumerate((T("e3"), T("e3", 1), T("e3", 2), T("e3", 4), T("e3", 4) + .3)):
    pop(t, k * 2)
put(T("e3", 5), sfx.riser(.7, -12)); put(T("e3", 5) + .7, bell(1760, .9, -9)); put(T("e3", 5) + .7, sfx.impact(.8, db=-8))
pop(T("e4", 4) - .1); [put(T("e4", 4) + .075 * k, sfx.key(-12)) for k in range(12)]; pop(T("e4", 9), 4); pop(T("e4", 11) - .1, 5); put(T("e4", 15) - .1, bell(1568, 1, -7)); put(T("e4", 15) - .1, sfx.impact(.7, db=-8)); motor(T("e4") - .1, T("f1") - .2, 190, 290, -22)
motor(T("f2") - .2, T("f2", 5) - .1, 230, 290, -17); put(T("f2", 5) + .15, clang(-6, 300, .5)); put(T("f2", 5) + .15, sfx.impact(1, db=-4)); put(T("f2", 7), sfx.impact(1.3, f0=90, f1=26, db=-2)); put(T("f2", 7), sfx.whoosh(.6, False, -8)); [put(T("f2", 10) - .3 + .4 * k, sfx.thump(.35, -4)) for k in range(4)]; put(T("f2", 12) + .1, rocket(1.3, -9), .3)
put(T("g1") - .1, sfx.shimmer(2.2, -12)); put(T("g1", 5), bell(1047, 1.2, -9)); put(T("g1", 11) - .14, sfx.shimmer(1.2, -9)); put(T("g1", 11) - .14, bell(1319, 1, -8)); put(T("g1", 14) - .1, bell(1760, 1, -8)); put(T("g1", 14) - .1, sfx.impact(.8, db=-9)); put(T("g1", 5), cheer(2.6, -19), .6)
[put(T("g2") + .1 + .055 * k, sfx.key(-13)) for k in range(12)]; put(T("g2", 9) - .1, bell(1568, 1.2, -9))
for k in range(5):
    t = T("h1", k + 1) - .08; put(t, sfx.impact(.8, db=-4)); put(t, bell(784 * 2 ** ((0, 2, 4, 7, 12)[k] / 12), .7, -9))
motor(T("h1", 3) - .08, T("h1", 5) - .1, 230, 320, -15); put(T("h2") - .3, sfx.impact(1.2, db=-4)); put(T("h2") - .3, bell(1047, 1.4, -9)); put(T("h2") - .2, cheer(2.4, -16), .8); motor(T("h2") - .3, D, 180, 300, -17)

n = sfx.n_(D); v, r = sf.read(O + "/voice.wav"); v = resample_poly(v, 2, 1); v = np.pad(v, (0, max(0, n - len(v))))[:n]; v = np.tanh(v / np.abs(v).max() * 1.7) / 1.05
raw = subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "1", "-i", sys.argv[1], "-t", str(D), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout; mu = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float); mu = np.pad(mu, ((0, max(0, n - len(mu))), (0, 0)))[:n]; mu /= np.abs(mu).max()
env = np.clip(uniform_filter1d(maximum_filter1d(np.abs(v), 4800), 4800) / .25, 0, 1); f = np.ones(n); k = sfx.n_(1.0); f[-k:] = np.linspace(1, 0, k)
x = v[:, None] * .92 + (tr[:n] * .50 * (1 - .3 * env) + eng[:n] * .45 * (1 - .55 * env))[:, None] + mu * (.24 * (1 - .5 * env))[:, None]; x *= f[:, None]
sf.write(O + "/pre.wav", x / max(1, np.abs(x).max() / .98), SR); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", O + "/pre.wav", "-af", "loudnorm=I=-15:TP=-1.2:LRA=9,aresample=48000", O + "/mix.wav"], check=True); print("ok", D)
