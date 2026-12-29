"""Sound of "Race 6: entries open": voice, engines, hits on every new world, music underneath -> renders/race6_open/audio/mix.wav"""
import json
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import clang, rocket, slide_whistle  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402

O = os.path.join(ROOT, "renders/race6_open/audio"); SR = 48000; C = json.load(open(O + "/clock.json")); D = C["duration"]; T = {x["id"]: x["t"] for x in C["lines"]}; WT = {(x["id"], k): w[1] for x in C["lines"] for k, w in enumerate(x["words"])}
tr = np.zeros(sfx.n_(D + 5)); eng = np.zeros_like(tr)


def put(t, x, fade=.02, to=tr):
    x = np.asarray(x, float).copy(); k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k); i = sfx.n_(max(t, 0)); x = x[:len(to) - i]; to[i:i + len(x)] += x


def motor(a, b, f0, f1, db=-15, drop=True):
    d = b - a; put(a, sfx.norm(sfx.engine([(0, f0), (d * .8, f1), (d, f1 * 1.03)], d, db=-10) + .6 * sfx.engine([(0, f0 * 1.31), (d, f1 * 1.29)], d, db=-10), db), .05, eng)


def hoof(t, db):
    for k in (0, .09, .2):
        put(t + k, sfx.thump(.12, db))


sw = [0, WT["a1", 2], 1.32, 1.95]
for i, s in enumerate(sw):
    e = (sw + [T["b1"] - .03])[i + 1]; put(s, sfx.impact(.7, db=-6 if i else -4)); put(max(0, s - .09), sfx.whoosh(.2, True, -11)); motor(s, e, (170, 230, 190, 250)[i], (215, 300, 235, 330)[i], -13)
    if i != 1:
        put(s, rocket(.55, -13), .2)
for b, d, z in (("b1", "b2", "b3"), ("d1", "d2", "d3")):                      # a request, the blueprint, DONE
    put(T[b] - .1, sfx.whoosh(.25, True, -11)); [put(T[b] + .08 + .5 / 14 * k, sfx.key(-13)) for k in range(14)]; put(T[b], sfx.beam(T[d] - T[b], -20)); put(T[d] - .30, sfx.riser(.3, -11))
    put(T[d], sfx.impact(1.3, f0=105, f1=28, db=-1)); put(T[d], clang(-9, 210, .5)); put(T[d] + .02, bell(1047, .6, -12))
motor(T["b2"], T["b3"], 210, 280); motor(T["d2"], T["d3"], 240, 330)
for k in range(6):
    hoof(T["b3"] + .02 + k * .31, -9 + 2 * (k in (2, 3)))
put(T["b3"] + .95, clang(-7, 320, .45)); put(T["b3"] + .1, cheer(1.9, -17), .4)
put(T["c1"] - .05, sfx.whoosh(1.1, True, -6)); put(T["c1"], sfx.riser(1.1, -13)); put(T["c2"] - .05, sfx.impact(1.4, f0=70, f1=28, db=-4)); put(T["c2"] - .05, sfx.shimmer(1.5, -11)); [put(T["c2"] + .75 + .13 * i, sfx.pop(-9)) for i in range(3)]
[put(T["c3"] + (k + .5) / 3.4, sfx.thump(.22, -8)) for k in range(6)]; put(T["c3"], bell(392, .5, -14)); put(T["c4"], slide_whistle(.6, False, -20))
motor(T["d3"], T["d4"] - .06, 300, 345, -16); [put(T["d3"] + .15 + .4 * i, sfx.whoosh(.55, i % 2 == 0, -10)) for i in range(3)]; put(T["d4"] - .06, sfx.impact(.7, db=-6)); motor(T["d4"] - .06, T["e1"] - .1, 250, 300, -13)
put(T["e1"] - .12, sfx.whoosh(.35, True, -8)); put(T["e1"] + .12, sfx.thump(.3, -6)); motor(T["e1"], T["f1"] - .1, 190, 285, -17); m = (T["e1"] + T["f1"]) / 2 - .08; put(m, sfx.pop(-9)); [put(T["e1"] + .3 + .37 * k, sfx.tap(-10)) for k in range(6)]
for i in range(3):
    put(T["f1"] - .08 + .09 * i, sfx.whoosh(.2, True, -11)); put(T["f1"] + .1 + .09 * i, sfx.thump(.2, -9))
motor(T["f1"], T["g1"] - .1, 200, 290, -20)
for i, k in enumerate((T["f3"] + .55, T["f4"] + .1, T["f4"] + .55)):
    put(k, sfx.pop(-6)); put(k, bell(880 * 2 ** (i * 4 / 12), .6, -8))
put(T["f5"], sfx.riser(.6, -12)); [put(T["f5"] + .05 * i, sfx.beep(440 * 2 ** (i / 12), .04, -18)) for i in range(12)]; put(T["f6"], bell(1760, .9, -9)); put(T["f6"], sfx.impact(.8, db=-7)); put(T["f7"] - .05, sfx.whoosh(.25, True, -10)); put(T["f8"], bell(2093, .8, -8)); put(T["f8"], sfx.pop(-7))
g = T["g1"] - .06; put(g, sfx.impact(1.2, db=-2)); put(g, bell(1047, .9, -9)); put(g + .05, bell(1568, 1, -10)); put(g, cheer(1.8, -15), .4); motor(g, T["h1"] - .08, 180, 260, -17); [put(T["g2"] + .07 * i, sfx.key(-8)) for i in range(4)]; put(T["g2"] + .55, sfx.pop(-6)); put(T["g2"] + .58, bell(2349, .5, -11))
put(T["h1"] - .1, sfx.whoosh(.25, True, -11)); put(T["h1"], sfx.beam(D - T["h1"], -24))
h0 = T["h1"] - .08
for i, q in enumerate((1.42, 2.18, 2.92)):
    put(h0 + q - .12, slide_whistle(.26, False, -19)); put(h0 + q + .16, sfx.impact(.8, f0=(150, 120, 80)[i], db=-5)); put(h0 + q + .16, (clang(-10, 520, .5), sfx.thump(.3, -5), sfx.thump(.5, -4))[i]); [put(h0 + q + .1 + .03 * k, sfx.key(-16)) for k in range(9)]
put(D - .62, sfx.riser(.62, -9)); motor(D - .62, D, 150, 330, -14)

v, r = sf.read(O + "/voice.wav"); v = resample_poly(v, 2, 1); n = sfx.n_(D); v = np.pad(v, (0, max(0, n - len(v))))[:n]; v = np.tanh(v / np.abs(v).max() * 1.7) / 1.05
mp = os.path.join(ROOT, "assets/audio/music/apex_corner_sprint.mp3"); raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "121.46", "-t", str(D), "-i", mp, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout; mu = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float); mu = np.pad(mu, ((0, max(0, n - len(mu))), (0, 0)))[:n]; mu /= np.abs(mu).max()
env = uniform_filter1d(maximum_filter1d(np.abs(v), 4800), 4800); duck = 1 - .55 * np.clip(env / .25, 0, 1); q = np.ones(n); a, b = sfx.n_(T["c1"]), sfx.n_(T["d2"]); q[a:b] = .45                         # quieter for the secret, back with the city
q = uniform_filter1d(q, 9600)
x = v[:, None] * .92 + (tr[:n] * .62 * (1 - .25 * np.clip(env / .25, 0, 1)) + eng[:n] * .55 * duck)[:, None] + mu * (.30 * duck * q)[:, None]; k = sfx.n_(.01); x[-k:] *= np.linspace(1, 0, k)[:, None]
sf.write(O + "/pre.wav", x / max(1, np.abs(x).max() / .98), SR); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", O + "/pre.wav", "-af", "loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000", O + "/mix.wav"], check=True); print("ok", D)
