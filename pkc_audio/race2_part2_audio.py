"""Audio of the reel "Race 2, part 2": the commentator, the fan, the track, Silent Night over the flight, effects, mix
-> renders/race2_part2/audio/mix.wav

    .venv/bin/python -I pkc_audio/race2_part2_audio.py

Effects read the same events as the picture (config/race2_part2.yaml).
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_part2 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, rocket, slide, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part1_audio import jingle, silent  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_part2/audio")
SR = 48000


def dread(d, db=-15):
    """Two low notes a semitone apart, trembling, that come closer."""
    t = sfx.tt(d); x = sum(g * np.arcsin(np.sin(2 * np.pi * f * t)) for f, g in ((55, 1), (58.3, .8), (110, .35))) * (.62 + .38 * np.sin(2 * np.pi * (5 * t + 1.2 * t * t / d)))
    return sfx.norm(x * np.minimum(t / .25, 1) * np.minimum((d - t) / .10, 1) * (.55 + .45 * t / d), db)


def tick(d, db=-13):
    """A clock over the tank, twice a second and then four times."""
    x = np.zeros(sfx.n_(d) + SR); t = 0.0; k = 0
    while t < d:
        y = sfx.beep(1250 if k % 2 == 0 else 930, .035, -8); i = sfx.n_(t); x[i:i + len(y)] += y; t += .40 if t < d * .6 else .20; k += 1
    return sfx.norm(x[:sfx.n_(d)], db)


def build_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); a, b = cfg["music"]["silent"]; S = F.SHOT
    for t, x, g in ((a, silent(b - a), -4.0), (S["w_last"]["t0"], dread(S["w_bear"]["t0"] - S["w_last"]["t0"] + 1.1), -3.0), (S["f_face"]["t0"] + 1.0, dread(cfg["events"]["fire"][2] - S["f_face"]["t0"] - 1.0), 0.0),
                    *((s, dread(e - s, -17), 0.0) for s, e in zip([b + .15 for b in cfg["events"]["near"]], cfg["events"]["fire"][3:]))):
        x = x * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    sf.write(p, np.clip(y, -1, 1), SR)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], F.SHOT; track = np.zeros(sfx.n_(dur + 3))

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(120, 128), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)

    def tank(a, b, db=-15):
        bed(a, b, (46, 52, 61), db, 1.05)
        for t in np.arange(a, b, .11):
            put(t, clang(db - 11, 700 + 90 * (int(t * 9) % 2), .08))
    t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])
    fire, boom, near = ev["fire"], ev["boom"], ev["near"]
    # the tank shoots at everybody
    put(0.0, sfx.impact(1.2, db=-3)); put(0.0, servo(1.1, 170, 420, -9)); tank(0.0, boom[0]); bed(0.0, boom[0], (133, 141, 150), -20); put(1.0, sfx.riser(.55, -11)); tank(t0("h_two"), boom[1]); bed(t0("h_two"), boom[1], (138, 149), -20)
    for k, f in enumerate(fire):
        put(f - .28, sfx.riser(.28, -14)); put(f, explosion(.9, -4), .3); put(f, sfx.impact(.9, f0=130, f1=34, db=-1)); put(f + .02, sfx.whoosh(.3, True, -9))
        if k in (0, 1, 5):
            put(boom[k], explosion(1.7, -1), .5); put(boom[k], crash(1.1, -5)); put(boom[k], bell(1568, .5, -12))
        else:                                                                             # it goes by, and hits something far behind
            put(near[k - 2] - .10, sfx.whoosh(.75, False, -2)); put(near[k - 2], slide_whistle(.55, False, -15)); put(near[k - 2] + .55, explosion(1.0, -11), .5); put(near[k - 2], clang(-12, 900, .3))
    for key in cfg["cards"]:
        put(ev[key][0], sfx.tap(-7)); c = cfg["cards"][key]
        for k, r in enumerate(c["rows"]):
            put(r[1], sfx.beep(330 + 70 * k, .06, -15)); put(r[1], sfx.tap(-9))
        put(c["joke"], sfx.pop(-8))
    # last, scared; the stands
    a = t0("w_last"); bed(a, t1("w_last"), (104, 109), -19, .97)
    for k in range(18):                                                                   # teeth, or bolts
        put(a + .12 + .105 * k, clang(-23, 1250 + 160 * (k % 2), .05))
    a = t0("w_bear"); put(a, cheer(ev["spot"] - a, -25)); put(ev["spot"] - .12, boing(-14, 130, .35)); put(ev["spot"] + .05, sfx.thump(.4, -5)); put(ev["shout"] - .12, sfx.whoosh(.2, True, -14)); put(ev["shout"], sfx.impact(.8, db=-9)); put(ev["shout2"], sfx.impact(.8, db=-9)); put(ev["shout2"] + .3, cheer(t1("w_bear") - ev["shout2"] - .3, -17))
    for k in range(3):
        put(ev["shout2"] + .22 + .455 * k, sfx.thump(.25, -10))
    # he hears it
    a = t0("w_boost"); bed(a, ev["boosts"], (104, 110), -19, 1.1); put(ev["heard"], sfx.shimmer(.8, -17)); put(ev["boosts"], sfx.impact(1.2, db=-3)); put(ev["boosts"], sfx.shimmer(1.0, -11)); put(ev["boosts"], sfx.riser(ev["launch"] - ev["boosts"], -9)); put(ev["launch"], rocket(t1("w_boost") - ev["launch"], -7)); put(ev["launch"], sfx.impact(1.0, db=-3)); put(ev["launch"], explosion(.6, -11), .3)
    # one after the other
    a = t0("c_four"); bed(a, t1("c_four"), (150, 158, 166), -16, 1.12); put(a, rocket(t1("c_four") - a, -15))
    for k, p in enumerate(ev["passes"]):
        put(p - .18, sfx.whoosh(.36, k % 2 == 0, -6)); put(p, bell(1047 * 2 ** (k * 2 / 12), .6, -9)); put(p + .02, sfx.screech(.22, -18), .1)
    a = t0("c_war"); bed(a, t1("c_war"), (142, 151, 160, 169), -14, 1.12)
    for w in ev["war"]:
        put(w - .45, clang(-10, 520, .35)); put(w - .45, sfx.thump(.2, -9)); put(w - .15, sfx.whoosh(.35, True, -8)); put(w, sfx.pop(-10))
    a = t0("c_two"); bed(a, t1("c_two"), (160, 171), -16, 1.1); put(ev["tilt"][0], sfx.screech(.8, -12), .4); put(ev["tilt"][0], slide_whistle(.6, True, -13)); put(ev["between"] - .2, sfx.whoosh(.5, True, -6)); put(ev["tilt"][1], sfx.thump(.3, -3)); put(ev["tilt"][1], clang(-9, 420, .4))
    a = t0("c_wall"); bed(a, t1("c_wall"), (163, 174, 182), -16, 1.12); put(ev["wall"][0], gravel(ev["wall"][1] - ev["wall"][0], -11), .3)
    for k, p in enumerate(x for x, q in cfg["position"] if ev["wall"][0] < x < ev["wall"][1]):
        put(p - .12, sfx.whoosh(.24, k % 2 == 0, -9)); put(p, bell(1047 * 2 ** (k * 2 / 12), .5, -10))
    put(ev["wall"][1], sfx.thump(.35, -4))
    a = t0("c_curve"); bed(a, t1("c_curve"), (152, 161, 172), -15, 1.1); put(a + .1, sfx.screech(1.2, -15), .4); put(ev["dive"][0] - .1, sfx.whoosh(.35, True, -9)); put(ev["dive"][1] - .5, sfx.screech(1.0, -9), .4); put(ev["dive"][1] - .5, slide(1.1, -11), .4)
    for k, p in enumerate((36.90, 37.10, 37.30)):
        put(p, bell(1319 * 2 ** (k * 2 / 12), .5, -10))
    # face to face
    a = t0("f_face"); bed(a, t1("f_face"), (150, 160), -19, .95); put(ev["through"], sfx.whoosh(.4, True, -8)); put(a + 1.25, sfx.impact(1.4, f0=70, f1=26, db=-3)); put(a + 1.25, rumble(1.3, -11), .4); tank(a + 1.2, t1("f_face"), -14); put(a + 1.5, servo(1.0, 160, 330, -9)); put(a + 1.3, tick(1.5, -15))
    for n in ("f_left", "f_hair", "f_under", "f_hit"):
        tank(t0(n), boom[-1] if n == "f_hit" else t1(n), -19); bed(t0(n), boom[-1] if n == "f_hit" else t1(n), (156, 166), -20, 1.08)
    put(t0("f_hair"), servo(.4, 200, 360, -13)); put(t0("f_under"), servo(.4, 220, 390, -13)); put(near[2] - .55, sfx.screech(.4, -13), .2); put(t0("f_hit"), servo(.7, 150, 420, -9)); put(t0("f_hit"), tick(fire[5] - t0("f_hit"), -14))
    put(boom[5] + .1, sfx.whoosh(1.0, True, -8)); put(ev["fire6_card"][1], sfx.whoosh(.8, True, -7))
    # the flight, the landing
    a = t0("f_moon"); put(a, sfx.whoosh(1.4, False, -10)); put(a, sfx.norm(sfx.band(sfx.noise(4.6), 200, 900) * np.minimum(sfx.tt(4.6) / .8, 1), -30)); put(ev["over"] - .2, sfx.shimmer(1.0, -12)); put(ev["over"], bell(2093, 1.0, -12)); put(t0("f_land") - .15, slide_whistle(.5, False, -13))
    put(ev["land"], sfx.impact(1.4, db=-1)); put(ev["land"], crash(.7, -9)); put(ev["land"], sfx.screech(.7, -11), .3); put(ev["land"] + .2, rocket(t1("f_land") - ev["land"] - .2, -14)); bed(ev["land"], t1("f_land"), (150, 160), -17, 1.15)
    for k in range(3):                                                                    # the trigger of an empty gun
        put(ev["click"] + .16 * k, clang(-9, 1500, .06)); put(ev["click"] + .16 * k, sfx.tap(-8))
    # the line
    a = t0("f_line"); bed(a, ev["cross"], (164, 175), -15, 1.15); put(a, sfx.riser(ev["cross"] - a, -11)); tank(a + .8, ev["cross_tank"] + .8, -17); put(ev["cross"], sfx.impact(1.4, db=-2)); put(ev["cross"], bell(1047, 1.2, -8)); put(ev["cross"], bell(1319, 1.2, -10)); put(ev["cross"] + .06, bell(1568, 1.4, -10)); put(ev["cross"], cheer(t1("f_line") - ev["cross"] + .3, -12)); put(ev["cross"], explosion(.7, -13), .4)
    for t in (ev["cross_tank"], ev["cross_tank"] + .30):
        put(t, sfx.tap(-7)); put(t, bell(784, .7, -14))
    a = t0("b_end"); put(a, cheer(ev["standing"] - a + .6, -16))
    for k in range(7):
        put(a + .02 + .5 * k, sfx.thump(.3, -9))
    put(ev["send"][0], sfx.pop(-6)); put(ev["send"][0] + .1, sfx.whoosh(.5, True, -13)); put(ev["standing"], sfx.impact(1.2, db=-5))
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
