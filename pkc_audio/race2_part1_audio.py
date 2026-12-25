"""Audio of the reel "Race 2, part 1": the commentator, the track, two carols on a music box, effects, mix
-> renders/race2_part1/audio/mix.wav

    .venv/bin/python -I pkc_audio/race2_part1_audio.py

Effects read the same events as the picture (config/race2_part1.yaml).
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_part1 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, rocket, slide, slide_whistle, splat  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer, raspberry  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_part1/audio")
SR = 48000


def jingle(d, db=-20, hz=6.4):
    """Sleigh bells: a handful of small bells shaken twice a beat."""
    x = np.zeros(sfx.n_(d) + SR); rng = np.random.default_rng(3)
    for k in range(int(d * hz)):
        i = sfx.n_(k / hz); t = sfx.tt(.16); g = 1.0 if k % 2 == 0 else .55
        y = sum(np.sin(2 * np.pi * f * (1 + rng.uniform(-.01, .01)) * t + rng.uniform(0, 6)) for f in (4300, 5650, 6900, 8200)) * np.exp(-t * 26) * g; x[i:i + len(y)] += y
    x = x[:sfx.n_(d)]; return sfx.norm(x * np.minimum(sfx.tt(d) / .1, 1) * np.minimum((d - sfx.tt(d)) / .3, 1), db)


def roar(d, db=-2):
    """A very large animal: a low growl opened by a throat, noise on top, everything overdriven."""
    t = sfx.tt(d); u = t / d; f = 62 + 58 * np.sin(np.pi * np.clip(u * 1.25, 0, 1)) ** .7 + 5 * np.sin(2 * np.pi * 23 * t); ph = 2 * np.pi * np.cumsum(f) / SR
    x = (2 * ((ph / (2 * np.pi)) % 1) - 1) * (.7 + .3 * np.sin(2 * np.pi * 27 * t)) + .6 * sfx.band(sfx.noise(d), 150, 1500) * (.6 + .4 * np.sin(2 * np.pi * 31 * t)) + .5 * np.sin(ph * .5)
    y = sum(g * sfx.band(x, a, b) for a, b, g in ((40, 260, 1.0), (380, 760, 1.1), (1050, 1700, .7), (2300, 3400, .25))); y = np.tanh(3.2 * y / np.max(np.abs(y)))
    return sfx.norm(y * np.minimum(t / .07, 1) * np.minimum((d - t) / .45, 1) ** 1.3, db)


NOTE = {n: 261.63 * 2 ** (k / 12) for n, k in dict(G3=-5, A3=-3, B3=-1, C=0, D=2, E=4, F=5, G=7, A=9, B=11, C5=12, D5=14, E5=16, F5=17, G5=19).items()}


def carol(d):
    """Eight bars of Jingle Bells (1857), a music box with a small band under it that wakes up for the dive."""
    q = d / 32; x = np.zeros(sfx.n_(d) + 2 * SR)
    tune = [("E5", 1), ("E5", 1), ("E5", 2), ("E5", 1), ("E5", 1), ("E5", 2), ("E5", 1), ("G5", 1), ("C5", 1.5), ("D5", .5), ("E5", 4), ("F5", 1), ("F5", 1), ("F5", 1.5), ("F5", .5), ("F5", 1), ("E5", 1), ("E5", 1), ("E5", .5), ("E5", .5), ("G5", 1), ("G5", 1), ("F5", 1), ("D5", 1), ("C5", 4)]

    def put(b, y, g):
        i = sfx.n_(b * q); x[i:i + len(y)] += y * g
    b = 0.0
    for n, k in tune:
        put(b, bell(NOTE[n] * 2, .9, -8), 1.0); put(b, bell(NOTE[n], .7, -12), .8); b += k
    chords = [("C", "E", "G")] * 4 + [("F", "A", "C5"), ("C", "E", "G"), ("G3", "B3", "D"), ("C", "E", "G")]
    for bar, ch in enumerate(chords):
        for k in range(8):
            t = sfx.tt(q * .48); f = NOTE[ch[(k * 2) % 3]]; put(bar * 4 + k * .5, sfx.norm(np.sign(np.sin(2 * np.pi * f * t)) * np.exp(-t * 9), -22), 1.0)                 # a square wave arpeggio
        for k in range(4):
            t = sfx.tt(q * .7); f = NOTE[ch[0]] / (4 if k % 2 == 0 else 2.667); put(bar * 4 + k, sfx.norm(np.arcsin(np.sin(2 * np.pi * f * t)) * np.exp(-t * 5), -10), 1.0)
            if bar >= 3:                                                                                                                                                # the drums come in
                put(bar * 4 + k, sfx.thump(.22, -9 if k % 2 == 0 else -16), 1.0)
                if k % 2:
                    put(bar * 4 + k, sfx.norm(sfx.band(sfx.noise(.12), 1200, 8000) * sfx.decay(.12, .04), -15), 1.0)
    x = x[:sfx.n_(d)]; return x * np.minimum(sfx.tt(d) / .02, 1) * np.minimum((d - sfx.tt(d)) / .10, 1)


def silent(d):
    """The first bars of Silent Night (1818), very slowly, in front of a closed door."""
    x = np.zeros(sfx.n_(d) + 2 * SR); q = d / 12.5
    for b, n in ((0, "G"), (1.5, "A"), (2, "G"), (3, "E"), (6, "G"), (7.5, "A"), (8, "G"), (9, "E")):
        i = sfx.n_(b * q); y = bell(NOTE[n] * 2, 1.3, -9); x[i:i + len(y)] += y
    return x[:sfx.n_(d)] * np.minimum((d - sfx.tt(d)) / .2, 1)


def build_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32")
    for (a, b), fn, g in ((cfg["music"]["carol"], carol, -2.5), (cfg["music"]["silent"], silent, -7.0)):
        x = fn(b - a) * 10 ** (g / 20); i = int(a * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    sf.write(p, np.clip(y, -1, 1), SR)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], {x["name"]: x for x in cfg["shots"]}; track = np.zeros(sfx.n_(dur + 3))

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(120, 128), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)
    t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])
    # the grid, the lights, the start
    put(0.0, sfx.impact(1.2, db=-4)); put(0.0, sfx.whoosh(1.0, True, -12)); put(1.25, sfx.whoosh(1.1, False, -13)); bed(0.0, t1("g_fly"), (62, 67, 74), -17, 1.15); put(ev["one"], sfx.impact(.8, db=-9)); put(0.3, jingle(2.0, -25))
    a = t0("g_pov"); put(a, sfx.norm(sum(sfx.engine([(0, x), (.5, x * 1.5), (.9, x), (1.3, x * 1.7), (ev["go"] - a, x * 1.9)], ev["go"] - a, db=-14) for x in (66, 73, 81)), -14))
    for t in ev["lights"]:
        put(t, sfx.beep(520, .14, -10))
    put(ev["go"], sfx.beep(1040, .5, -7)); put(ev["go"], sfx.impact(1.0, db=-4)); put(ev["go"], sfx.norm(sum(sfx.engine([(0, x), (1.45, x * 1.7)], 1.45, db=-14) for x in (92, 101, 111, 120)), -10)); put(ev["go"], slide(.8, -12), .3)
    put(ev["go"] + .97, clang(-9, 480, .4)); bed(t0("g_fight"), t1("g_fight"), (136, 147, 158), -13, 1.12)
    for k in range(9):
        put(t0("g_fight") + .1 + k / 3, clang(-15, 520 + 60 * (k % 3), .35)); put(t0("g_fight") + .1 + k / 3, sfx.thump(.2, -14))
    put(ev["bang"], crash(.9, -5)); put(ev["bang"], clang(-6, 390)); put(ev["bang"] + .35, slide(.9, -14), .3)
    # the sleigh
    put(t1("g_fight") - .3, sfx.whoosh(.6, True, -11)); put(t0("s_sky"), jingle(t1("s_sky") - t0("s_sky"), -17)); put(t0("s_down"), jingle(1.2, -23)); bed(t0("s_down"), t1("s_down"), (150, 163, 171), -25); put(t0("s_think"), jingle(2.0, -21))
    for k in range(3):
        put(ev["bubble"] - .30 + .10 * k, sfx.pop(-15 + 2 * k))
    put(ev["bubble"], sfx.pop(-5)); put(ev["bubble"] + .60, sfx.shimmer(.9, -13)); put(ev["bubble"] + 1.10, sfx.beep(1320, .10, -16)); put(ev["bubble"] + 1.22, sfx.beep(1760, .16, -15))
    put(t0("s_dive"), jingle(1.4, -13, 10)); put(t0("s_dive"), slide_whistle(1.2, False, -13)); put(t1("s_dive") - .75, sfx.whoosh(.95, True, -5)); bed(t0("s_steal"), t1("s_steal"), (126, 133, 141), -20); put(t0("s_steal"), jingle(5.1, -21))
    for k, t in enumerate(ev["grab"]):
        put(t - .06, sfx.whoosh(.25, True, -12)); put(t, sfx.pop(-6)); put(t, slide_whistle(.34, True, -17)); put(t + .72, sfx.thump(.25, -7)); put(t + .72, bell(1047 * 2 ** (k * 2 / 12), .6, -11))
    a = t0("s_away"); put(a, jingle(2.6, -15, 9)); put(a, sfx.whoosh(1.0, False, -9)); bed(a, t1("s_away"), (126, 133), -24); put(ev["gone"], sfx.shimmer(1.0, -8)); put(ev["gone"], bell(2093, 1.0, -10))
    # the brothers
    a = t0("t_boost"); bed(a, ev["boosts"], (150, 158), -15); put(ev["boosts"], sfx.impact(1.2, db=-3)); put(ev["boosts"], sfx.shimmer(1.0, -11)); put(ev["boosts"], rocket(ev["merge"] - ev["boosts"], -8)); put(ev["boosts"] + .6, sfx.riser(ev["merge"] - ev["boosts"] - .6, -10)); put(ev["merge"], sfx.impact(.9, db=-5))
    for t, d, f in ((ev["merge"] + .1, .45, 260), (ev["clank"][0] + .08, .38, 330), (ev["clank"][1] + .1, .7, 240), (ev["clank"][2] + .5, .7, 200), (ev["clank"][2] + 1.3, .6, 230)):
        put(t, servo(d, f, f * 1.7, -11))
    for t, f, db in zip(ev["clank"], (300, 230, 170), (-4, -3, -1)):
        put(t, clang(db, f, .8), .4); put(t, sfx.impact(.7, db=db - 2), .3); put(t, clang(db - 6, f * 1.62, .5))
    put(ev["merge"] + .4, slide_whistle(.7, True, -19))
    put(ev["clank"][2] + .15, sfx.impact(1.4, db=-2)); a, b = ev["clank"][2], t1("t_fire3")
    for x0, x1 in ((a, ev["boom"][0]), (t0("t_fire2"), ev["boom"][1]), (t0("t_fire3"), ev["boom"][2])):
        bed(x0, x1, (46, 52, 61), -13, 1.05)
        for t in np.arange(x0, x1, .11):
            put(t, clang(-25, 700 + 90 * (int(t * 9) % 2), .08))
    put(t0("t_fire3"), servo(.5, 220, 420, -11))
    for f, h in zip(ev["fire"], ev["boom"]):
        put(f - .28, sfx.riser(.28, -14)); put(f, explosion(.9, -4), .3); put(f, sfx.impact(.9, f0=130, f1=34, db=-1)); put(f + .02, sfx.whoosh(.3, True, -9)); put(h, explosion(1.7, -1), .5); put(h, crash(1.1, -6)); put(h, bell(1568, .5, -12))
    for key, rows in (("fire1_card", 4), ("fire2_card", 3), ("fire3_card", 3), ("stomp_card", 3)):
        put(ev[key][0], sfx.tap(-7)); c = cfg["cards"][key]
        for k, r in enumerate(c["rows"]):
            put(r[1], sfx.beep(330 + 70 * k, .06, -15)); put(r[1], sfx.tap(-9))
        put(c["joke"], sfx.pop(-8))
    # five ways to stop
    a = t0("o_tree"); bed(a, ev["tree"], (150, 158), -17, 1.1); put(a + .45, gravel(ev["tree"] - a - .4, -11)); put(ev["tree"], sfx.impact(1.0, db=-2)); put(ev["tree"], crash(.8, -7)); put(ev["tree"], jingle(1.0, -10, 14)); put(ev["tree"] + .05, boing(-10, 150))
    for k in range(5):
        put(ev["tree"] + .2 + .13 * k, bell(2600 - 260 * k, .3, -18))
    a = t0("o_poop"); bed(a, ev["stopped"] - .3, (140, 147), -17, .8); put(a + .3, sfx.screech(1.1, -13), .3); put(ev["stopped"], boing(-13, 230, .3)); put(ev["stopped"] + .15, raspberry(.22, -13, 120, 150)); put(ev["stopped"] + .52, raspberry(.16, -14, 140, 170))
    for k in range(7):
        put(ev["runs"] + .13 * k, sfx.norm(sfx.band(sfx.noise(.05), 300, 2500) * sfx.decay(.05, .015), -10)); put(ev["runs"] + .13 * k, sfx.beep(420 + 45 * k, .05, -19))
    put(ev["slam"], sfx.thump(.4, -1)); put(ev["slam"], crash(.4, -10)); g = np.random.default_rng(4)
    for t, d, f in ((.40, .55, 105), (1.05, .16, 170), (1.27, .14, 150), (1.47, .80, 90), (2.40, .45, 130)):
        put(ev["slam"] + t, raspberry(d, -7 if d > .3 else -10, f, f * g.uniform(.55, .8)))
    put(ev["slam"] + 2.30, splat(-9))
    a = t0("o_gravel"); bed(a, ev["dig"], (162, 171), -15, 1.12); put(a + .3, slide(.9, -13), .3); put(ev["dig"] - .75, gravel(.9, -8), .2); put(ev["dig"], sfx.impact(.9, db=-4)); put(ev["dig"], gravel(1.1, -8), .5); put(ev["dig"] + .1, sfx.whoosh(.7, False, -11)); put(ev["dig"] + 1.05, crash(.7, -8))
    a = t0("o_push"); bed(a, t1("o_push"), (160, 168, 177), -15, 1.1); put(ev["shove"][0], clang(-7, 430, .5)); put(ev["shove"][0], sfx.thump(.3, -6)); put(ev["shove"][1], crash(1.0, -3)); put(ev["shove"][1], sfx.impact(1.0, db=-3)); put(ev["shove"][1] + .1, slide_whistle(.7, False, -15))
    a = t0("o_spin"); bed(a, ev["lose"], (158, 166), -16); put(ev["lose"], sfx.screech(.9, -10), .4); put(ev["lose"], slide(1.1, -11), .4)
    for k in range(4):
        put(ev["lose"] + .06 + .22 * k, sfx.whoosh(.2, k % 2 == 0, -13))
    put(ev["eyes"], sfx.norm(np.sin(2 * np.pi * 55 * sfx.tt(.55)) * np.hanning(sfx.n_(.55)), -8)); put(ev["eyes"], bell(196, .6, -13))
    # the T-Rex
    a = t0("r_enter")
    for k in range(4):
        x = a + (.38 + .5 * k) * F.STRIDE / 9.0
        if x < ev["roar"] + .4:
            put(x, sfx.impact(.9, f0=70, f1=28, db=-3)); put(x, rumble(.5, -12), .3)
    put(a - .02, sfx.impact(.9, f0=70, f1=28, db=-6)); bed(a, ev["roar"], (150, 163), -22); put(ev["roar"] - .22, roar(1.5, -1), .5); put(ev["roar"], rumble(1.1, -9), .5)
    a = t0("r_stomp"); bed(a, ev["stomp"], (150, 160, 171), -17, 1.1); put(a, sfx.riser(ev["stomp"] - a, -9)); put(ev["stomp"], sfx.impact(1.8, f0=90, f1=24, db=0)); put(ev["stomp"], crash(1.2, -4)); put(ev["stomp"], splat(-6)); put(ev["stomp"], explosion(1.1, -8), .4); put(ev["stomp_card"][1] + .02, raspberry(.24, -14, 90, 60))
    for k, b in enumerate(ev["bite"]):
        put(b - .32, sfx.whoosh(.34, True, -7)); put(b, crash(.7, -3)); put(b, sfx.norm(sfx.band(sfx.noise(.09), 700, 6000) * sfx.decay(.09, .02), -3)); put(b, sfx.impact(.7, db=-4)); put(b + .45, roar(.9, -9), .4)
    for k in range(3):
        put(ev["bite"][0] + .2 + .22 * k, clang(-11, 400 + 50 * k, .25))
    put(ev["bite"][0] + .95, slide_whistle(.4, True, -14)); put(ev["gulp"], splat(-5)); put(ev["gulp"], sfx.norm(sfx.sweep(260, 70, .3) * sfx.decay(.3, .16), -3)); put(ev["gulp"] + .33, raspberry(.40, -10, 62, 48))                       # a burp
    for k in range(5):
        put(ev["bite"][1] + .55 + .38 * k, clang(-13, 330 + 40 * (k % 2), .25))
    for k in range(2):
        put(ev["bite"][1] + 1.35 + .9 * k, sfx.impact(.8, f0=70, f1=28, db=-6))
    # who is left
    a = t0("g_end"); put(a, sfx.impact(1.2, db=-4)); bed(a, ev["standing"], (120, 128, 137), -14, 1.1); put(a, cheer(2.2, -15)); put(ev["standing"], sfx.impact(1.2, db=-4))
    for k in range(25):
        put(ev["standing"] + .016 * k, sfx.key(-17))
    put(ev["cta"], sfx.pop(-5)); put(ev["cta"], bell(1319, .9, -12)); put(ev["cta"] + .12, bell(1760, 1.0, -12)); put(ev["standing"] + .8, jingle(2.6, -24)); put(dur - .75, sfx.whoosh(.75, True, -13))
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
