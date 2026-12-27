"""Audio of the reel "Race 3, part 2": the commentator, the duel, the jungle and its animals, skates, slow motion, mix
-> renders/race3_jungle/audio/mix.wav

    .venv/bin/python -I pkc_audio/race3_jungle_audio.py

Effects read the same events as the picture (config/race3_jungle.yaml).
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race3_jungle as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import birds, boing, clang, gravel, slide_whistle, splat  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer, raspberry  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402
from pkc_audio.race3_robot_audio import hiss, horn, roar, step  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_jungle/audio")
SR = 48000


def growl(d=1.2, f=92.0, db=-5, tear=27.0):
    """A big animal: a throat (sawtooth through three resonances) that flutters, with breath in it."""
    t = sfx.tt(d); u = t / d; pitch = f * (.75 + .55 * np.sin(np.pi * np.minimum(u * 1.25, 1)) ** .7) * (1 + .03 * np.sin(2 * np.pi * 7 * t)); ph = np.cumsum(pitch) / SR; x = 2 * (ph % 1) - 1; x = x * (1 + .8 * np.sign(np.sin(2 * np.pi * tear * t))) + .55 * sfx.noise(d)[:len(t)]
    y = sum(g * sfx.norm(sfx.band(x, a, b), 0) for a, b, g in ((70, 260, .9), (420, 760, .8), (1000, 1700, .45), (2500, 4200, .16))); return sfx.norm(np.tanh(1.4 * y) * np.minimum(t / .07, 1) * np.clip((d - t) / (.4 * d), 0, 1), db)


def monkey(d=.9, db=-9, up=1.0):
    """Ooh ooh aah aah: short hoots that climb."""
    x = np.zeros(sfx.n_(d)); n = max(int(d / .15), 2)
    for k in range(n):
        q = sfx.tt(.12); f = up * (430 + 95 * k) * (1 + .5 * np.sin(np.pi * q / .12)); p = 2 * np.pi * np.cumsum(f) / SR; y = (np.sin(p) + .5 * np.sin(2 * p) + .25 * np.sin(3 * p) + (.10 + .04 * k) * sfx.noise(.12)[:len(q)]) * np.sin(np.pi * q / .12) ** .6; i = sfx.n_(.15 * k); y = y[:len(x) - i]; x[i:i + len(y)] += y
    return sfx.norm(x, db)


def crickets(d, db=-30):
    t = sfx.tt(d); return sfx.norm(sum(np.sin(2 * np.pi * f * t) * np.clip(np.sin(2 * np.pi * r * t + r), 0, 1) ** 3 * (np.sin(2 * np.pi * .9 * t + f) > -.2) for f, r in ((4300, 23), (5100, 29), (3700, 17))), db)


def creak(d=.7, db=-10):
    """A liana that tightens."""
    t = sfx.tt(d); r = 26 + 60 * t / d; k = np.sin(2 * np.pi * np.cumsum(r) / SR) > .7; return sfx.norm(sfx.band(k * sfx.noise(d)[:len(t)] + k * np.sin(2 * np.pi * (240 + 260 * t / d) * t), 180, 2600) * np.clip((d - t) / .15, 0, 1), db)


def mix_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); ev, S = cfg["events"], F.SHOT
    for t, e, g in ((S["f_third"]["t0"], ev["away"], -5.0), (S["j_dark"]["t0"], S["j_pounce"]["t0"], 0.0), (S["j_bear"]["t0"], S["j_monkey"]["t0"], -7.0), (S["o_throw"]["t0"], ev["hurl"][0], -5.0), (S["s_step"]["t0"] + 1.5, ev["step"][1], -5.0)):
        x = dread(e - t) * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    for a, b, g in ((S["j_dark"]["t0"], S["j_pounce"]["t0"], .30), (S["j_bear"]["t0"] + .3, S["j_monkey"]["t0"], .45), (S["o_throw"]["t0"], ev["hurl"][0], .45), (S["z_line"]["t0"], ev["line"], .16)):          # the music holds its breath
        i, j = int(a * SR), int(b * SR); k = int(.05 * SR); w = np.full(j - i, g, np.float32); w[:k] = np.linspace(1, g, k); w[-k:] = np.linspace(g, 1, k); y[i:j] *= w[:, None]
    sf.write(p, np.clip(y, -1, 1), SR)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], F.SHOT; track = np.zeros(sfx.n_(dur + 3)); t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])

    def put(t, x, fade=0.0, g=1.0):
        x = np.asarray(x, float).copy() * g
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(130, 139), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)

    def walk(name, every=.62, g=.9, db=-6, first=.2):
        for t in np.arange(t0(name) + first, t1(name) - .1, every):
            put(t, step(g, db)); put(t - .18, servo(.16, 120, 260, -19))

    def spin(t, db=-8):
        """A kart that loses the road and ends in the green."""
        put(t, sfx.screech(.8, db), .25); put(t + .05, slide_whistle(.7, False, db - 6)); put(t + .75, gravel(.7, db - 3), .2); put(t + 1.0, crash(.6, db - 2))
    # face to face
    put(0, sfx.impact(1.3, db=-2)); put(0, horn(1.4, 41, -5)); r = ev["roar"]; put(r, roar(1.35, -3), .3); put(r, rumble(1.6, -8), .5); put(1.9, servo(.9, 70, 190, -9)); put(2.7, clang(-7, 210, .4)); bed(0, t0("f_first"), (62, 71), -20, 1.1); put(ev["fire"][0] - .75, sfx.riser(.75, -10))
    for i, (f, h, b) in enumerate(zip(ev["fire"], ev["hit"], ev["bangs"])):
        put(f, sfx.impact(1.0, f0=110, f1=30, db=-1)); put(f, explosion(.5, -4), .2); put(f + .03, sfx.whoosh(max(h - f, .2) + .05, True, -5)); put(h - .22, servo(.20, 150, 420, -7)); put(h, clang(-1, 170 + 30 * i, .8)); put(h, sfx.impact(1.1, f0=90, f1=28, db=-1))
        if i < 2:
            put(h + .04, sfx.whoosh(.55, False, -5)); put(b, explosion(1.1, -6), .5); put(h + .15, roar(.6, -13), .2)
    a, b = ev["hit"][2], ev["away"]; put(a, gravel(b - a, -7), .1); put(a, servo(b - a, 60, 240, -7), .1); put(a, rumble(b - a, -6), .1); put(b - .8, sfx.riser(.8, -9))
    for k in range(7):
        put(a + .1 + k * (b - a) / 7, clang(-14, 260 + 60 * k, .15)); put(a + .1 + k * (b - a) / 7, sfx.screech(.2, -15), .1)
    put(b, sfx.whoosh(.8, False, -1)); put(b, roar(.9, -7), .3); put(b, sfx.impact(1.0, db=-3)); put(ev["bangs"][2], explosion(1.8, -4), .8); put(b + .2, cheer(1.8, -15), .7)
    # the tank turns, there is a jungle
    a = ev["turn"]; bed(t0("j_turn"), t1("j_turn"), (120, 131, 142), -15, 1.2); put(a, sfx.screech(1.2, -5), .3); put(a, sfx.whoosh(.9, True, -5)); put(a + .2, servo(.8, 220, 90, -8)); put(a + 1.0, sfx.thump(.4, -4)); put(t1("j_turn") - 1.5, sfx.shimmer(1.3, -11))
    J = (t0("j_enter"), t1("j_grab")); put(J[0], birds(J[1] - J[0], -20), .6); put(J[0], crickets(J[1] - J[0], -29), .6); put(J[0], sfx.whoosh(.9, False, -4)); bed(J[0], t1("j_enter"), (128, 139, 151), -16, 1.1)
    for k in range(6):
        put(J[0] + .9 + .4 * k, sfx.whoosh(.22, k % 2 == 0, -13))
    # poop
    bed(t0("j_poop"), t1("j_poop"), (132, 143, 152), -17, 1.05)
    for d, s in zip(ev["drop"], ev["splat"]):
        put(d, slide_whistle(s - d, False, -15)); put(s, splat(-3)); put(s, raspberry(.35, -10)); spin(s + .08, -12)
    put(ev["topping"] - .5, slide_whistle(.5, False, -8)); put(ev["topping"], splat(0)); put(ev["topping"], raspberry(.5, -5))
    # the panther
    a, b = t0("j_dark"), t0("j_pounce"); bed(a, b, (96, 103), -24, 1.0)
    for k, t in enumerate(np.arange(a + .25, b - .2, .42)):
        put(t, sfx.thump(.28, -7)); put(t + .15, sfx.thump(.22, -11))
    put(a + .9, growl(1.5, 62, -9, 19)); put(b - .7, sfx.riser(.7, -8)); put(b + .15, growl(1.2, 118, -1)); bed(b, t1("j_pounce"), (136, 149), -18, 1.1)
    for i, t in enumerate(ev["pounce"]):
        put(t - .25, sfx.whoosh(.28, True, -3)); put(t, sfx.impact(.9, db=-1)); put(t, crash(.7, -3)); put(t + .03, growl(.45, 130 + 15 * i, -5)); put(t + .05, sfx.screech(.5, -9), .2)
    # the bear, the bigger one
    a = t0("j_bear"); put(a, sfx.screech(.9, -5), .3); put(a + .1, hiss(.7, -13)); put(ev["rise"], sfx.whoosh(.5, True, -7)); put(ev["bellow"], growl(1.25, 74, 0, 23)); put(ev["bellow"], rumble(1.0, -9), .4)
    a = ev["loom"]; put(t0("j_bigger") + .1, step(1.1, -7)); put(t0("j_bigger") + .6, step(1.2, -4)); put(a, step(1.4, 0)); put(a, horn(1.2, 37, -3)); put(a + .1, roar(.8, -10), .3); t = ev["flee"]; put(t - .1, growl(.35, 210, -8, 11)); put(t + .02, slide_whistle(.35, True, -8)); put(t + .15, boing(-8))
    # bananas
    a = t0("j_monkey"); put(a + .15, monkey(.9, -5)); put(a + 1.45, monkey(.6, -7, 1.15)); bed(t0("j_banana"), t1("j_banana"), (134, 145, 153), -17, 1.06)
    for t, s in zip(ev["toss"], ev["slip"]):
        put(t, sfx.whoosh(.35, True, -5)); put(s, sfx.pop(-3)); put(s, boing(-6, 240)); spin(s + .03, -8)
    put(t1("j_banana") - 1.2, monkey(1.05, -4, 1.1))
    # lianas
    bed(t0("j_vines"), t1("j_vines"), (138, 147, 158), -17, 1.05)
    for t in ev["snag"]:
        put(t, sfx.whoosh(.35, True, -4)); put(t + .05, creak(.8, -4)); put(t + .3, sfx.norm(sfx.engine([(0, 160), (.5, 260), (.9, 90)], .9, db=-10), -10), .2); put(t + .75, boing(-6, 150)); put(t + 1.2, creak(1.0, -12))
    # two monkeys
    walk("j_grab", .72, 1.0, -5)
    for i, t in enumerate(ev["grab"]):
        put(t - .35, servo(.35, 120, 300, -7)); put(t, clang(-7, 330, .2)); put(t, sfx.pop(-4)); put(t + .08, monkey(.6, -4, 1.2 + .1 * i))
    # out of it
    a = t0("o_exit"); put(a, sfx.whoosh(1.0, True, -3)); put(a + .1, cheer(2.6, -12), .8); bed(a, t1("o_exit"), (150, 161, 172), -13, 1.12); walk("o_throw", .55, .9, -7)
    for i, t in enumerate(ev["hurl"]):
        put(t - .32, servo(.28, 130, 420, -6)); put(t, sfx.whoosh(.7, True, 0)); put(t, sfx.thump(.3, -3)); put(t + .05, monkey(.75, -4, 1.35 + .1 * i))
    for n, m in (("o_hit1", 0), ("o_hit2", 1)):
        bed(t0(n), t1(n), (148, 159), -17, 1.08); put(ev["mount"][m], sfx.thump(.3, -2)); put(ev["mount"][m], monkey(.8, -4, 1.1 + .1 * m)); put(t1(n) - .7, monkey(.6, -8, 1.3))
    for t in ev["ram"]:
        put(t - .22, sfx.screech(.25, -9), .1); put(t, sfx.impact(1.0, db=-1)); put(t, crash(.9, -2)); put(t, explosion(.6, -8), .3)
    # backwards
    a = t0("k_gun"); bed(a, t1("k_hits"), (118, 129, 137), -15, 1.12); put(a + .1, servo(.9, 90, 260, -5)); put(a + 1.0, clang(-4, 240, .4)); put(a + 1.05, horn(.9, 55, -7))
    for f, b in zip(ev["shots"], ev["booms"]):
        put(f, sfx.impact(1.0, f0=110, f1=30, db=-1)); put(f, explosion(.4, -5), .2); put(f + .03, sfx.whoosh(b - f + .05, True, -6)); put(b, explosion(1.2, -1), .5); put(b, crash(.8, -5))
    # skates
    a = t0("s_step"); bed(a, t1("s_step"), (140, 151), -19, 1.06); put(a + .5, step(1.0, -5)); put(a + 1.2, step(1.1, -4))
    for i, t in enumerate(ev["step"]):
        put(t - .5, servo(.42, 110, 280, -8)); put(t - .28, sfx.whoosh(.3, True, -2)); put(t, step(1.5, 0)); put(t, crash(.9, -2)); put(t + .15, clang(-7, 300 + 90 * i, .4))
    a, b = t0("s_skate"), t1("z_leap"); put(a + .05, sfx.shimmer(.9, -10)); put(a, horn(1.0, 65, -5)); put(a, sfx.norm(sfx.band(sfx.noise(b - a), 500, 2600) * (1 + .5 * np.sign(np.sin(2 * np.pi * 34 * sfx.tt(b - a))))[:sfx.n_(b - a)], -20), .1); bed(a, b, (150, 163, 171), -14, 1.25)
    for k, t in enumerate(np.arange(a + .3, t1("z_see") - .2, .5)):
        put(t, sfx.whoosh(.42, k % 2 == 0, -6)); put(t, sfx.screech(.22, -15), .1)
    put(ev["pass"] - .35, sfx.whoosh(.7, True, -2)); put(t0("z_see") + .1, cheer(t0("z_line") - t0("z_see"), -12), .3); put(t0("z_see") + .3, horn(1.0, 49, -7)); put(ev["leap"] - .6, sfx.riser(.6, -7)); put(ev["leap"], step(1.3, -1)); put(ev["leap"], sfx.whoosh(1.1, True, -1)); put(ev["leap"] + .05, roar(.9, -8), .4)
    # slow motion: a heart, air, one finger
    a, l = t0("z_line"), ev["line"]; put(a, sfx.norm(sfx.band(sfx.noise(l - a), 60, 420), -14), .1); put(a, sfx.whoosh(.5, False, -10))
    for t in np.arange(a + .15, l - .1, .62):
        put(t, sfx.thump(.35, -1)); put(t + .17, sfx.thump(.28, -6))
    put(l - .8, sfx.riser(.8, -7)); put(l, bell(1568, 1.2, -5)); put(l, sfx.impact(1.3, db=-6)); put(ev["photo"], sfx.key(-5)); put(ev["photo"] + .05, sfx.key(-5)); put(l + .1, cheer(t1("z_line") - l + 1.4, -9), 1.0)
    # the winner
    c = ev["cheer"]; put(c, horn(1.6, 65, -4)); put(c, cheer(5.0, -10), 2.0); put(c + .1, roar(1.1, -9), .3)
    for t in (.25, 1.5, 3.2):
        put(c + t, monkey(.8, -10, 1.2))
    for k in range(5):
        put(c + .2 + .55 * k, explosion(.5, -13), .2)
    for i, t in enumerate(ev["friends"]):
        put(t, sfx.pop(-4)); put(t, bell(784 * 2 ** (i * 3 / 12), .8, -9))
    t = ev["standing"]; put(t, sfx.impact(1.2, db=-4))
    for k in range(25):
        put(t + .014 * k, sfx.key(-16))
    put(ev["cta"] + .15, bell(1319, .9, -12)); put(ev["cta"] + .27, bell(1760, 1.0, -12))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.06); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG; lines, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    mix_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); print("[audio] wrote", os.path.join(OUT, "mix.wav")); return lines


if __name__ == "__main__":
    main()
