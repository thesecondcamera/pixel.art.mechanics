"""Audio of the reel "Race 5: entries open": a calm science film, then a kart
-> renders/race5_open/audio/mix.wav

    .venv/bin/python -I pkc_audio/race5_open_audio.py

Effects read the same events as the picture (config/race5_open.yaml). Before the kart there is no music: a drone, a heart that
goes faster, a riser, a tenth of a second of nothing. The track drops with the first kart.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race5_open as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, rocket, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402

OUT = os.path.join(ROOT, "renders/race5_open/audio")
SR = 48000


def hum(d, db=-16):
    """A warm, wide chord that opens slowly."""
    t = sfx.tt(d); x = sum(np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * .7 * t + i)) / (i + 1) for i, f in enumerate((55, 82.4, 110, 164.8, 220, 329.6))); return sfx.norm(x * (.45 + .55 * t / d), db)


def zap(d=.16, db=-14, seed=0):
    t = sfx.tt(d); rng = np.random.default_rng(seed); x = sfx.band(sfx.noise(d), 1500, 9000)[:len(t)] * (np.repeat(rng.random(len(t) // 220 + 1), 220)[:len(t)] > .45) * np.exp(-t / .06); return sfx.norm(x + .3 * np.sign(np.sin(2 * np.pi * 120 * t)) * np.exp(-t / .05), db)


def squelch(d=.35, db=-6):
    """A brain that meets a kart."""
    t = sfx.tt(d); f = 420 * np.exp(-t / .07) + 90; x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .09) + .8 * sfx.band(sfx.noise(d), 250, 2200)[:len(t)] * np.exp(-t / .06) * (1 + np.sin(2 * np.pi * 38 * t)); return sfx.norm(x, db)


def build_sfx(cfg):
    ev, dur, S, T = cfg["events"], cfg["duration"], F.SHOT, {ln["id"]: ln for ln in cfg["voice"]["lines"]}; track = np.zeros(sfx.n_(dur + 4)); t0 = lambda n: S[n]["t0"]                    # noqa: E731

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(130, 141), db=-23, up=1.05):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .06)
    # the science film
    c = ev["cut"] - .07; put(0, sfx.impact(1.2, f0=70, f1=30, db=-5)); put(0, sfx.shimmer(1.3, -12)); put(0, hum(c, -15), .02)
    t, k = .0, 0
    while t < c - .1:
        put(t, sfx.thump(.22, -7)); put(t + .13, sfx.thump(.16, -13)); t += .435 - .035 * min(k, 6); k += 1
    for i in range(18):                                                                   # the counter climbs
        w = np.linspace(0, 1, 500); put(.12 + (ev["full"] - .12) * float(np.interp((i + 1) / 18, w * w * (3 - 2 * w), w)), sfx.beep(520 * 2 ** (i / 12), .035, -21))
    put(.9, sfx.riser(c - .9, -7)); put(ev["full"], bell(1568, .8, -7)); put(ev["full"], sfx.impact(.7, db=-7))
    for i in range(6):
        put(1.80 + .15 * i, zap(.15, -15, i))
    # who gives a
    a, h = t0("b_smash"), ev["smash"]; put(a, sfx.whoosh(.45, True, -6)); put(h - .42, sfx.norm(sfx.engine([(0, 150), (.42, 330)], .42, db=-8), -9)); put(h, sfx.impact(1.3, f0=100, f1=28, db=-1)); put(h, squelch()); put(h, crash(.6, -10), .3); put(h + .05, slide_whistle(.75, True, -13)); put(h + .10, boing(-11, 150)); bed(h, S["b_smash"]["t1"], (190, 205, 176), -17, 1.0)
    for i in range(5):
        put(h + .22 + .14 * i, sfx.whoosh(.24, i % 2 == 0, -12))
    q, e = T["b1"]["t"] + cfg["beep"][0], T["b1"]["t"] + cfg["beep"][1]; x = sfx.tt(e - q); put(q, sfx.norm(np.sin(2 * np.pi * 1000 * x) * np.minimum(x / .004, 1) * np.minimum((e - q - x) / .004, 1), -4))
    # the past races: every cut lands
    m = t0("m_past")
    for i, (_, _, d, _) in enumerate(cfg["montage"]):
        put(m - .10, sfx.whoosh(.18, True, -12)); put(m, sfx.impact(.6, db=-7)); put(m, (lambda: crash(.5, -12), lambda: clang(-10, 240, .5), lambda: rumble(.6, -10), lambda: explosion(.35, -10), lambda: zap(.3, -12, 9), lambda: sfx.whoosh(.5, False, -8), lambda: explosion(1.1, -5))[i % 7](), .1); m += d
    put(m - 1.0, sfx.riser(1.0, -11))
    # the red box
    o = ev["open"]; put(o, sfx.impact(1.2, db=-3)); put(o, bell(1047, .9, -9)); put(o + .05, bell(1568, 1.0, -10)); put(o, cheer(1.6, -15), .4); bed(o, S["r_open"]["t1"], (138, 149), -22)
    # comment, kart, message
    put(ev["field"] - .05, sfx.whoosh(.25, True, -13))
    for i in range(4):
        put(ev["type"] + .11 * i, sfx.key(-6))
    put(ev["post"], sfx.tap(-5)); put(ev["post"] + .05, sfx.pop(-6)); put(ev["kart_drop"], slide_whistle(ev["kart_land"] - ev["kart_drop"], False, -13)); put(ev["kart_land"], sfx.impact(1.1, db=-2)); put(ev["kart_land"], crash(.5, -13), .2); put(ev["dm"] - .06, sfx.whoosh(.2, True, -13)); put(ev["dm"], bell(1760, .5, -8)); put(ev["dm"] + .10, bell(2349, .6, -9)); put(ev["dm"] + .30, sfx.pop(-8))
    # the website
    put(t0("w_site"), sfx.whoosh(.3, False, -11))
    for i in range(9):
        put(ev["user"] + .047 * i, sfx.key(-12)); put(ev["name"] + .036 * i, sfx.key(-12))
    for i in range(6):
        put(ev["pin"] + .055 * i, sfx.beep(1320, .03, -17))
    for k in (ev["user"] - .05, ev["pin"] - .03, ev["enter"] - .10, ev["name"] - .04, ev["start"]):
        put(k, sfx.tap(-7))
    p0 = ev["enter"]; r = (T["e1"]["t"] - .06 - p0) / 212 * 60; put(p0, sfx.shimmer(.8, -12))
    for i, k in enumerate((.30, .62, 1.06, 1.38, 1.70, 2.08, 2.42, 2.95)):
        put(p0 + k * r, sfx.pop(-7)); put(p0 + k * r, sfx.beep(660 * 2 ** (i * 2 / 12), .06, -17))
    g, b, e = ev["game"], ev["boost"], S["w_site"]["t1"]; put(g, sfx.impact(.7, db=-6)); put(g, sfx.norm(sfx.engine([(0, 180), (b - g, 250), (b - g + .1, 300), (e - g, 370)], e - g, db=-10), -14), .05); put(b - .55, sfx.screech(.5, -16)); put(b, rocket(.8, -8), .3); put(b, sfx.whoosh(.6, False, -6))
    # points
    put(t0("p_points"), sfx.whoosh(.25, False, -12)); bed(t0("p_points"), S["p_points"]["t1"], (142, 150, 158), -22); z = ev["zero"]; put(z, sfx.beep(196, .30, -8)); put(z + .14, sfx.beep(147, .34, -8)); put(z, sfx.screech(.6, -18))
    for i, k in enumerate(("one", "two", "three")):
        put(ev[k], sfx.pop(-6)); put(ev[k], bell(880 * 2 ** (i * 4 / 12), .6, -7))
    put(ev["three"], bell(2093, 1.0, -8)); put(ev["three"], sfx.impact(.8, db=-6)); put(ev["three"], rocket(.9, -12), .3)
    # the friend
    for i in range(10):
        put(ev["code"] + .15 + .045 * i, sfx.key(-10))
    put(ev["code"] + .64, sfx.pop(-7)); bed(t0("f_friend"), ev["plus"], (120, 128), -23); q = ev["plus"]; put(q - .4, sfx.riser(.4, -10)); put(q, explosion(.9, -4), .3); put(q, sfx.whoosh(.7, False, -3)); put(q, rocket(.9, -7), .3); put(q, bell(1568, .8, -7)); put(q + .08, bell(2093, .9, -7))
    # power
    m = t0("m_power")
    for i, (_, _, d, _) in enumerate(cfg["power"]):
        put(m, sfx.impact(.7, db=-5)); put(m, sfx.whoosh(.35, False, -10))
        if i == 0:
            x = sfx.tt(d); put(m, sfx.norm(np.sign(np.sin(2 * np.pi * (210 + 60 * np.sin(2 * np.pi * 3 * x)) * x)) * .5 + sfx.band(sfx.noise(d), 1200, 7000)[:len(x)], -17), .05)
        elif i == 1:
            for j in range(9):
                put(m + .05 + .07 * j, explosion(.2, -12), .12)
        elif i == 2:
            for j in range(9):
                put(m + .075 * j, sfx.thump(.12, -9))
            put(m + .15, explosion(.5, -10), .2)
        else:
            put(m, rumble(d, -10), .1); put(m + .16, clang(-7, 190, .5))
        m += d
    # the brain again
    e = t0("z_end"); put(e, sfx.impact(1.0, db=-4)); put(e, hum(1.6, -20), .4); bed(e, dur - .8, (138, 149), -23); put(ev["click"], sfx.tap(-4)); put(ev["click"], bell(1319, .8, -8)); put(ev["click"], sfx.impact(.7, db=-6)); put(dur - .85, sfx.whoosh(.8, True, -7)); put(dur - .8, sfx.riser(.8, -10))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.03); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def mute_word(cfg):
    """Nothing of the word is left under the beep."""
    p = os.path.join(OUT, "vo.wav"); a, sr = sf.read(p); t = next(ln["t"] for ln in cfg["voice"]["lines"] if ln["id"] == "b1"); i, j = (int((t + x) * sr) for x in cfg["beep"]); a[i:j] *= .0; sf.write(p, a, sr)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG; _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    mute_word(cfg); R1.build_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
