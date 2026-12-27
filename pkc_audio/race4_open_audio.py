"""Audio of the reel "Race 4: entries open": the maker's rage, silence, a rocket, two jets, a beep, two seconds of noise, a calm host
-> renders/race4_open/audio/mix.wav

    .venv/bin/python -I pkc_audio/race4_open_audio.py

Effects read the same events as the picture (config/race4_open.yaml). The track starts with the launch: before it there is only
a drone, so that the pauses of the sentence are real pauses.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race4_open as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, rocket, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402

OUT = os.path.join(ROOT, "renders/race4_open/audio")
SR = 48000


def jet(d, f0, f1, db=-8):
    """A turbine that spins up: a whine of two tones over air."""
    t = sfx.tt(d); f = f0 + (f1 - f0) * (t / d) ** 1.6; p = 2 * np.pi * np.cumsum(f) / SR; x = .5 * np.sin(p) + .3 * np.sin(1.503 * p) + .2 * np.sin(2.01 * p) + .9 * sfx.band(sfx.noise(d), 500, 5200)[:len(t)] * (.2 + .8 * t / d)
    return sfx.norm(x * np.minimum(t / .05, 1) * np.minimum((d - t) / .05, 1), db)


def roar(d, db=-4):
    """A rocket that burns: low noise that flutters, with a tearing top."""
    t = sfx.tt(d); x = sfx.band(sfx.noise(d), 35, 420)[:len(t)] * 1.2 + .55 * sfx.band(sfx.noise(d), 500, 3800)[:len(t)] * (.7 + .3 * np.sign(np.sin(2 * np.pi * 47 * t))); return sfx.norm(np.tanh(1.8 * x / (np.abs(x).max() + 1e-9) * 2) * np.minimum(t / .03, 1) * np.minimum((d - t) / .06, 1), db)


def fire(d, db=-20):
    """Crackle."""
    t = sfx.tt(d); rng = np.random.default_rng(5); x = np.zeros(len(t))
    for i in rng.integers(0, max(len(t) - 900, 1), int(38 * d)):
        k = rng.integers(200, 900); x[i:i + k] += rng.uniform(.2, 1) * rng.normal(0, 1, k) * np.exp(-np.arange(k) / (k / 5))
    return sfx.norm(sfx.band(x, 700, 7000) + .35 * sfx.band(sfx.noise(d), 90, 500)[:len(t)], db)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], F.SHOT; track = np.zeros(sfx.n_(dur + 4)); t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])

    def put(t, x, fade=0.0, g=1.0):
        x = np.asarray(x, float).copy() * g
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(120, 128), db=-22, up=1.05):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .06)
    # enough
    put(0, sfx.impact(1.0, db=-7)); bed(0, t1("e_enough"), (62, 71), -25); put(ev["slam"], sfx.impact(1.3, f0=95, f1=26, db=-1)); put(ev["slam"], crash(.8, -9), .3); put(ev["slam"], rumble(.9, -10), .4)
    for k in range(6):
        put(ev["slam"] + .43 + .03 * k, sfx.thump(.2, -13)); put(ev["slam"] + .44 + .03 * k, clang(-23, 420 + 70 * k, .15))
    # the board: a pass every .3 s, ticks that run away, a stop
    a = t0("p_pass"); bed(a, t1("p_pass"), (112, 119), -24); put(ev["board"], sfx.whoosh(.25, True, -10))
    for i in range(16):
        put(a + .15 + .30 * i - .12, sfx.whoosh(.26, i % 2 == 0, -14)); put(a + .15 + .30 * i - .15, sfx.engine([(0, 210), (.14, 200), (.30, 150)], .30, db=-21) * np.hanning(sfx.n_(.30)))
    n = 23
    for k in range(n):                                       # one tick for every row that goes by (the same smooth curve as the picture)
        w = np.linspace(0, 1, 2000); y = w * w * (3 - 2 * w); put(ev["scroll"] + (ev["bottom"] - ev["scroll"]) * float(np.interp((k + 1) / n, y, w)), sfx.key(-11))
    put(ev["bottom"], sfx.impact(.9, db=-5)); put(ev["bottom"], sfx.beep(196, .5, -9)); put(ev["bottom"] + .02, sfx.beep(185, .5, -11))
    # the dev: a drone, a heart
    a, b = t0("d_dev"), ev["ignite"]; put(a, dread(t1("d_dev") - a) * .45, .3); put(a, sfx.whoosh(.5, False, -10)); bed(a, t1("j_jets"), (52, 58), -27); put(9.0, sfx.thump(.5, -7))
    # the rocket
    h = ev["clang"]; put(h - .98, slide_whistle(.94, False, -10)); put(h - .98, roar(.96, -14)); put(h, clang(-1, 210, .9)); put(h, sfx.impact(1.1, f0=100, f1=28, db=-1)); put(h + .24, clang(-14, 300, .2)); put(h + .05, boing(-12, 120)); put(h + .45, servo(.25, 240, 180, -15)); put(h + .72, sfx.key(-7))
    # two jets
    for i, j in enumerate(ev["jets"]):
        put(j - .60, sfx.whoosh(.58, True, -6)); put(j, clang(-2, 330 + 70 * i, .5)); put(j, sfx.impact(.7, db=-4)); put(j + .06, sfx.key(-6)); put(j + .11, sfx.key(-7))
    # the beep, two coughs, the fire
    a, b = ev["beep"]; put(a, sfx.norm(np.sin(2 * np.pi * 1000 * sfx.tt(b - a)) * np.minimum(sfx.tt(b - a) / .004, 1) * np.minimum((b - a - sfx.tt(b - a)) / .004, 1), -5)); g = ev["ignite"]
    for d in (.62, .34):
        put(g - d, explosion(.22, -15), .1)
    put(g - .75, jet(.80, 240, 900, -15)); put(g, explosion(1.5, -1), .5); put(g, roar(ev["go"] - g + .05, -9)); put(g, jet(ev["go"] - g, 620, 2500, -15)); put(t0("w_want") + .3, sfx.riser(ev["go"] - t0("w_want") - .3, -8))
    # two seconds
    go, l_ = ev["go"], ev["line"]; put(go, explosion(1.2, -1), .4); put(go, sfx.whoosh(.7, False, -1)); put(go, rocket(1.0, -6), .4); put(go, roar(l_ - go + .12, -8)); put(t0("a_air"), jet(l_ - t0("a_air"), 900, 3100, -15)); put(l_ - .55, sfx.riser(.55, -6)); put(l_, sfx.impact(1.4, db=-1)); put(l_, sfx.whoosh(.9, False, 0)); put(l_ + .02, explosion(1.0, -6), .4); put(l_, bell(1568, 1.0, -7)); put(l_ + .10, bell(2093, 1.1, -9)); put(l_ + .25, cheer(.95, -18), .3)
    for k in range(18):
        put(go + .11 * k, sfx.beep(1760, .02, -19))
    # by the way
    a = t0("t_btw"); put(a, fire(t1("t_btw") - a, -17), .2); put(a, jet(.9, 900, 160, -20), .4); j = ev["jet_off"]; put(j - .05, creak()); put(j + .16, clang(-6, 260, .6)); put(j + .30, clang(-16, 380, .25))
    # race 4
    o = ev["open"]; put(o, sfx.impact(1.1, db=-5))
    for k in range(12):
        put(o + .055 * k, sfx.beep(440 * 2 ** (k / 12), .05, -20))
    put(ev["field"] - .05, sfx.whoosh(.25, True, -14))
    for k in range(4):
        put(ev["type"] + .12 * k, sfx.key(-7))
    put(ev["post"], sfx.tap(-5)); put(ev["post"] + .06, sfx.pop(-6)); put(ev["post"] + .10, bell(1319, .7, -13)); put(ev["kart_drop"], slide_whistle(ev["kart_land"] - ev["kart_drop"], False, -13)); put(ev["kart_land"], sfx.impact(1.1, db=-2)); put(ev["kart_land"], crash(.5, -14), .2); put(ev["kart_land"] + .22, sfx.thump(.2, -10))
    bed(ev["kart_land"] + .3, t1("o_drop"), (66, 74), -26); bed(t0("g_name"), t1("g_star"), (138, 147, 158), -23, 1.06); put(t0("g_name"), sfx.whoosh(.4, False, -12)); g = ev["gold"]; put(g - .5, sfx.shimmer(.6, -12)); put(g, bell(1047, 1.2, -6)); put(g + .07, bell(1319, 1.2, -7)); put(g + .14, bell(1568, 1.4, -7)); put(g, sfx.impact(.7, db=-9))
    s = ev["star"]; put(s - .6, sfx.whoosh(.58, True, -9)); put(s, clang(-8, 880, .5)); put(s, bell(2093, 1.2, -7)); put(s + .05, sfx.shimmer(.9, -13))
    for i in range(3):
        put(ev["hall"] + .16 * (i + 1), sfx.pop(-8)); put(ev["hall"] + .16 * (i + 1), bell(1047 * 2 ** (i * 4 / 12), .6, -14))
    # goodbye
    a, b = t0("y_end"), ev["blast"]; put(a, fire(b - a, -24)); bed(a, b, (58, 64), -26); put(b - .35, explosion(.22, -14), .1); put(b, explosion(1.0, -2), .3); put(b, roar(dur - b, -6)); put(b, sfx.whoosh(.7, False, -2))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.05); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def creak(d=.22, db=-12):
    t = sfx.tt(d); return sfx.norm(sfx.band(np.sign(np.sin(2 * np.pi * (90 + 400 * t) * t)) * sfx.noise(d)[:len(t)], 300, 3000), db)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG; lines, warn = R1.build_vo(cfg)
    for ln in lines:
        print(ln["id"], ln["t0"], ln["t1"])
    for w in warn:
        print("WARNING:", w)
    R1.build_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
