"""Audio of the reel "Race 3, part 1": the commentator, the track, the sounds of the games that break in, mix
-> renders/race3_part1/audio/mix.wav

    .venv/bin/python -I pkc_audio/race3_part1_audio.py

Effects read the same events as the picture (config/race3_part1.yaml).
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race3_part1 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, rocket, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_part1/audio")
SR = 48000


def tune(notes, step=.075, db=-12):
    """Square-wave notes (MIDI, 0 = rest) one after the other, like an old console."""
    n = sfx.n_(step); x = np.zeros(n * len(notes))
    for i, m in enumerate(notes):
        if m:
            t = np.arange(n) / SR; x[i * n:(i + 1) * n] = np.sign(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * t)) * np.minimum(t / .002, 1) * np.exp(-t / (step * .9))
    return sfx.norm(x, db)


def meow(d=.75, db=-9):
    """A nasal glide up and down through two formants."""
    t = sfx.tt(d); f = 430 + 330 * np.sin(np.pi * np.clip(t / d, 0, 1) ** .7); ph = 2 * np.pi * np.cumsum(f * (1 + .012 * np.sin(2 * np.pi * 7 * t))) / SR; x = sum(np.sin(k * ph) / k ** .8 for k in range(1, 9))
    y = sfx.band(x, 600, 1500) + .7 * sfx.band(x, 2100, 3300); return sfx.norm(y * np.minimum(t / .06, 1) * np.clip((d - t) / .22, 0, 1), db)


def build_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); ev, S = cfg["events"], F.SHOT
    for t, e, g in ((S["m_see"]["t0"], S["m_see"]["t1"], -7.0), (S["k_row"]["t0"] + 1.0, ev["line"], -5.0), (S["c_who"]["t0"], ev["cat"], -3.0), (S["c_push"]["t0"] + .3, ev["push"], -4.0)):
        x = dread(e - t) * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    a, b = int(ev["pause"] * SR), int(ev["resume"] * SR); y[a:b] = 0; k = int(.01 * SR); y[a - k:a] *= np.linspace(1, 0, k)[:, None]                # the world is paused, the music too
    sf.write(p, np.clip(y, -1, 1), SR)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], F.SHOT; track = np.zeros(sfx.n_(dur + 3)); t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(130, 139), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)
    # the ball
    h = ev["hit"]; bed(0, h, (120, 128, 137), -20); put(0, sfx.impact(1.0, db=-6)); put(0, rumble(h, -6) * np.linspace(.4, 1, sfx.n_(h))[:len(rumble(h, -6))]); put(h - .45, sfx.riser(.45, -11)); put(h, sfx.impact(1.3, db=-1)); put(h, crash(1.2, -3)); put(h, explosion(.8, -9), .3); put(h + .1, cheer(1.6, -14), .5)
    rng = np.random.default_rng(3)
    for k in range(14):                                                                   # pins
        put(h + .02 + .05 * k + rng.uniform(0, .03), clang(-13 - .4 * k, rng.uniform(900, 1900), .10))
    for key, c in cfg["cards"].items():
        put(ev[key][0], sfx.tap(-7))
        for k, r in enumerate(c["rows"]):
            put(r[1], sfx.beep(330 + 55 * k, .06, -15)); put(r[1], sfx.tap(-9))
        put(c["joke"], sfx.pop(-8))
    # the fastest, the pack
    a = t0("p_lead"); bed(a, t1("p_lead"), (150, 162), -15, 1.12); put(a + .55, sfx.whoosh(.6, True, -4)); put(a + 1.10, sfx.impact(.8, db=-9)); put(a + 1.6, bell(1319, .8, -10)); put(a + 1.6, bell(1760, .9, -12))
    for k in range(12):
        put(a + 1.12 + .04 * k, sfx.key(-17))
    a = t0("p_pack"); bed(a, t1("p_pack"), (118, 126, 134, 142), -15, 1.0)
    for t in (.35, .95, 1.55, 2.0, 2.3, 2.6, 2.85):
        put(a + t, sfx.whoosh(.35, t < 1.6, -9))
    # the mouse
    bed(t0("m_see"), t1("m_bin"), (124, 131), -23, 1.0); put(ev["cursor"], sfx.pop(-7)); put(ev["cursor"], slide_whistle(.7, False, -18)); put(ev["cursor"] + 1.25, tune([84, 88], .06, -13))
    for i, (c, d) in enumerate(zip([*ev["click"][:2], ev["confirm"]], ev["drop"])):
        put(c, sfx.key(-4)); put(c + .05, sfx.key(-8)); put(c + .05, slide_whistle(d - c - .05, True, -15)); put(d - .02, sfx.whoosh(.2, True, -9)); put(d + .10, clang(-6, 330, .5)); put(d + .10, sfx.thump(.3, -4)); put(d + .14, tune([62, 57, 50], .06, -14))
    put(ev["click"][2], sfx.key(-6)); put(ev["dialog"], tune([72, 0, 72], .07, -10))
    # the snake
    bed(t0("s_enter"), t1("s_over"), (122, 130), -23, 1.0); put(t0("s_enter") + .3, rumble(1.1, -10), .3); put(ev["snake"], sfx.impact(1.0, db=-4)); put(ev["snake"], tune([45, 48, 51, 54, 57], .06, -10))
    for t in np.arange(t0("s_eat"), ev["bite"], .24):
        put(t, sfx.beep(110 if int(round(t / .24)) % 2 else 147, .05, -21))
    for i, e in enumerate(ev["eat"]):
        put(e - .04, sfx.pop(-4)); put(e, tune([72 + 2 * i, 76 + 2 * i, 79 + 2 * i], .045, -9)); put(e + .05, sfx.thump(.2, -9))
    put(ev["jump"] - .4, boing(-8, 160, .5)); put(ev["jump"] - .3, slide_whistle(.7, False, -13)); put(ev["jump"] + .75, sfx.thump(.35, -4)); put(ev["jump"] + .75, sfx.screech(.4, -14), .2); put(ev["bite"], sfx.impact(.8, db=-4)); put(ev["bite"], sfx.pop(-4)); put(ev["game_over"], tune([67, 63, 60, 57, 54, 51, 48, 0, 36, 36], .085, -7))
    # the blocks
    bed(t0("k_rain"), t1("k_gate"), (134, 143), -20)
    for t in [*ev["slam"], ev["close"]]:
        for k in range(1, 6):
            put(t - .115 * k, sfx.beep(520 - 40 * k, .03, -20))
        put(t, sfx.impact(.8, db=-3)); put(t, sfx.thump(.35, -3)); put(t, tune([40, 40], .05, -12))
    for t in ev["through"]:
        put(t - .12, sfx.whoosh(.3, True, -8)); put(t, bell(1319, .4, -14))
    a = t0("k_row"); bed(a, ev["line"], (88, 93), -25, 1.0)
    for i in range(7):
        put(a + .05 + .28 * i, sfx.thump(.15, -14))
    put(ev["eighth"] - .9, sfx.riser(.9, -12)); put(ev["eighth"] - .35, sfx.screech(.35, -10), .1); put(ev["eighth"], sfx.thump(.4, -2)); put(ev["eighth"], clang(-9, 520, .3)); put(ev["line"], tune([72, 76, 79, 84, 79, 84, 88, 91], .05, -6)); put(ev["gone"], explosion(1.1, -6), .3); put(ev["gone"], sfx.shimmer(1.0, -9)); put(ev["gone"], sfx.impact(1.0, db=-4))
    # the connection
    a = t0("l_lag"); bed(a, ev["lag"], (150, 160), -17, 1.1)
    for i, t in enumerate(np.arange(ev["lag"], ev["dis"], .34)):                             # the same bit of engine again and again
        put(t, sfx.norm(sfx.engine([(0, 150), (.12, 158)], .12, db=-14), -13), .02); put(t, sfx.beep(2100 if i % 2 else 260, .03, -18)); put(t, sfx.whoosh(.12, True, -17))
    bed(ev["lag"], t1("l_lag"), (126, 134), -23); put(ev["lag"], tune([76, 76, 0, 70], .05, -10)); put(ev["dis"], tune([64, 58, 52, 40], .07, -7)); put(ev["dis"], sfx.norm(sfx.noise(.35), -16), .3); put(ev["send"][0], sfx.pop(-6)); put(ev["send"][0] + .1, sfx.whoosh(.5, True, -13))
    # four friends
    a = t0("f_boost"); bed(a, ev["launch"], (108, 114), -20, 1.12)
    for i, c in enumerate(ev["codes"]):
        put(c, sfx.whoosh(.18, i % 2 == 0, -11)); put(c + .06, sfx.pop(-5)); put(c + .06, bell(1047 * 2 ** (i * 3 / 12), .7, -9))
    put(ev["codes"][3] + .1, sfx.riser(ev["launch"] - ev["codes"][3] - .1, -10)); put(ev["launch"], rocket(.7, -8), .2); put(ev["launch"], sfx.impact(.9, db=-4)); bed(t0("f_giant"), t1("f_giant"), (132, 140), -21)
    put(ev["giant"], tune([60, 64, 60, 67, 64, 72, 67, 76, 79, 84], .04, -13)); put(ev["giant"] + .45, rumble(1.15, -6), .3); bed(ev["giant"] + .2, t1("f_giant"), (52, 56), -17)
    for t in ev["passes"][:2]:
        put(t - .2, sfx.impact(.9, db=-1)); put(t - .2, clang(-8, 260, .4)); put(t + .30, boing(-6, 200, .4)); put(t + .30, sfx.pop(-8))
    bed(t0("f_portal"), t1("f_portal"), (140, 149), -18); p = ev["portal"]; put(p - .75, sfx.shimmer(.7, -13)); put(p - .5, sfx.riser(.5, -10)); put(p, sfx.whoosh(.5, False, -3)); put(p, tune([84, 72, 60, 48, 60, 72, 84, 96], .03, -8)); put(p + .02, sfx.shimmer(1.0, -9)); put(p, sfx.impact(.8, db=-6))
    a = t0("f_rocket"); bed(a, t1("f_rocket"), (152, 163), -18); r = ev["rockets"]; put(a + .1, servo(.35, 180, 420, -10)); put(r - .12, clang(-5, 420, .3)); put(r, rocket(t1("f_rocket") - r, -3)); put(r, explosion(.7, -6), .3); put(ev["passes"][3] - .18, sfx.whoosh(.4, True, -3)); put(ev["passes"][3], bell(1568, .7, -9))
    a, p, r = t0("f_pause"), ev["pause"], ev["resume"]; bed(a, p, (166, 178), -14, 1.14); put(a + .3, sfx.whoosh(1.2, True, -9)); put(p, tune([88, 0, 76, 0, 88], .07, -12)); put(p, sfx.thump(.2, -7)); bed(p + .15, r, (96, 99), -22, 1.02)
    for k in range(3):                                                                    # in the silence, somebody whistles
        put(p + .55 + .22 * k, slide_whistle(.16, k % 2 == 0, -22))
    put(r, tune([76, 0, 88], .06, -8)); put(r, sfx.whoosh(.5, True, -5)); bed(r, t1("f_pause"), (158, 169), -15, 1.12); put(ev["passes"][4], bell(1568, 1.0, -8)); put(ev["passes"][4] + .1, bell(2093, 1.0, -9)); put(r, cheer(t1("f_pause") - r + .4, -14), .3)
    # the cat
    bed(t0("c_who"), t1("c_who"), (126, 134), -22, 1.0); put(ev["ears"], rumble(1.6, -7), .5); put(ev["ears"], sfx.impact(1.2, f0=70, f1=26, db=-5)); bed(t0("c_cat"), t1("c_cat"), (132, 140), -23)
    for k in range(int((ev["cat"] - t0("c_cat")) / .085)):
        put(t0("c_cat") + .085 * k, sfx.key(-13 - 2 * (k % 3)))
    put(ev["cat"], sfx.impact(1.0, db=-3)); put(ev["cat"] + .12, meow(.8, -5)); bed(t0("c_swat"), t1("c_swat"), (134, 143), -20)
    for i, t in enumerate(ev["swat"]):
        put(t - .18, sfx.whoosh(.25, i % 2 == 0, -4)); put(t, sfx.impact(.9, db=-1)); put(t, crash(.6, -7)); put(t, boing(-10, 150 + 20 * i, .35)); put(t + .08, slide_whistle(.5, False, -14))
    for t in ev["nudge"]:
        put(t - .15, sfx.whoosh(.2, True, -17)); put(t, sfx.thump(.2, -8)); put(t + .02, sfx.screech(.2, -17), .1)
    put(ev["nudge"][1] - .75, meow(.45, -15)); put(ev["push"], sfx.thump(.25, -5)); put(ev["push"] + .18, slide_whistle(ev["crash"] - ev["push"] - .2, True, -8)); put(ev["crash"], explosion(1.4, -3), .4); put(ev["crash"], crash(1.0, -4)); put(ev["crash"], sfx.impact(1.0, db=-3)); put(ev["blink"], tune([84, 79], .06, -17))
    # twenty-five
    a = t0("h_end"); bed(a, ev["standing"], (120, 128, 137), -18); put(a, cheer(2.4, -15), .6)
    for k in range(5):
        put(a + .25 + .45 * k, sfx.thump(.3, -10))
    put(a + 1.6, meow(.6, -13)); put(ev["standing"], sfx.impact(1.2, db=-5))
    for k in range(34):
        put(ev["standing"] + .014 * k, sfx.key(-17))
    put(ev["cta"], sfx.pop(-5)); put(ev["cta"], bell(1319, .9, -12)); put(ev["cta"] + .12, bell(1760, 1.0, -12)); put(dur - .75, sfx.whoosh(.75, True, -13))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.06); x[-k:] *= np.linspace(1, 0, k)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG; lines, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    build_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); print("[audio] wrote", os.path.join(OUT, "mix.wav"))
    return lines


if __name__ == "__main__":
    main()
