"""Audio of the reel "Race 1, part 2": the commentator, the track, effects, mix -> renders/race1_part2/audio/mix.wav

    .venv/bin/python -I pkc_audio/race1_part2_audio.py

Voice pieces are cut out of the group takes (config/race1_part2.yaml, `cut`). Effects read the same events as the picture.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race1_part2 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, rocket, slide, slide_whistle, splat  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo, theremin  # noqa: E402

OUT = os.path.join(ROOT, "renders/race1_part2/audio")
SR = 48000


def raspberry(d, db=-6, f0=150, f1=70):
    """Air leaving a tyre the size of a house."""
    t = sfx.tt(d); f = np.linspace(f0, f1, len(t)) * (1 + 0.18 * np.sin(2 * np.pi * 7 * t) + 0.08 * np.sin(2 * np.pi * 19 * t))
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t)); hiss = sfx.band(sfx.noise(d), 1500, 7000)
    return sfx.norm((sfx.band(x, 90, 2600) + 0.35 * hiss) * np.minimum(t / 0.02, 1) * np.minimum((d - t) / 0.06, 1), db)


def cheer(d, db=-12):
    t = sfx.tt(d); x = sum(sfx.band(sfx.noise(d), a, b) * (0.7 + 0.3 * np.sin(2 * np.pi * r * t + p)) for a, b, r, p in ((350, 900, 2.1, 0), (800, 1900, 3.3, 1), (1800, 3600, 2.7, 2)))
    return sfx.norm(x * np.minimum(t / 0.25, 1) * np.minimum((d - t) / 0.8, 1), db)


def bell(f, d=0.9, db=-14):
    t = sfx.tt(d); return sfx.norm(sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (3 + 2 * k)) / k for k in (1, 2, 3)), db)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], {x["name"]: x for x in cfg["shots"]}
    track = np.zeros(sfx.n_(dur + 3))

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(120, 128), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * 0.98)], d, db=-14) for x in f), db), 0.05)

    def freeze(key, n):
        a, b = ev[key]; put(a, sfx.tap(-6)); put(a + 0.03, sfx.thump(0.4, -9))
        for k in range(n):
            put(a + 0.07 * k + 0.02, sfx.beep(330 + 90 * k, 0.05, -17))
        put(b - 0.06, sfx.whoosh(0.22, True, -16))
    t0 = lambda n: S[n]["t0"]                                        # noqa: E731
    # the tyre, the shark, the balloon
    put(0.0, sfx.impact(1.2, db=-4)); bed(0.0, ev["bite"], (142, 151, 160), -19); put(0.0, rumble(ev["bite"], -9), 0.2)
    for k in range(7):
        put(0.52 + 0.62 * k, sfx.thump(0.4, -6 if k < 4 else -8))
    for k in range(6):
        put(0.75 + 0.36 * k, sfx.whoosh(0.26, False, -16))
    put(ev["bite"] - 0.34, gravel(0.4, -9), 0.15); put(ev["bite"], splat(-5)); put(ev["bite"], sfx.pop(-3)); put(ev["bite"] + 0.02, clang(-12, 300))
    put(ev["bite"] + 0.05, raspberry(ev["flop"] - ev["bite"] - 0.05, -9)); put(ev["flop"] - 0.45, slide_whistle(0.42, False, -16))
    put(ev["flop"], explosion(1.3, -4), 0.3); put(ev["flop"], splat(-4)); put(ev["flop"], sfx.impact(1.0, db=-3)); freeze("tyre_card", 3); put(ev["tyre_card"][1] + 0.05, raspberry(0.55, -17, 90, 45))
    # the arm and the aliens
    a = t0("p2_alien"); bed(a, ev["back"], (126, 133), -21); put(a, theremin(ev["hit_ufo"] - a, -20))
    for t, d, f in ((a + 0.12, 0.5, 300), (a + 0.55, 0.40, 380), (ev["grab"] + 0.10, 0.6, 320), (ev["grab"] + 0.75, 0.5, 420)):
        put(t, servo(d, f, f * 1.6))
    put(ev["grab"], clang(-8, 760, 0.4)); put(ev["throw"] - 0.14, sfx.whoosh(0.45, True, -6)); put(ev["throw"], slide_whistle(ev["hit_ufo"] - ev["throw"], True, -14))
    put(ev["hit_ufo"], explosion(1.0, -6), 0.4); put(ev["hit_ufo"], clang(-6, 520)); put(ev["hit_ufo"] + 0.35, theremin(ev["spit"] - ev["hit_ufo"] - 0.45, -13)); put(ev["spit"] - 0.5, sfx.riser(0.5, -11))
    put(ev["spit"], sfx.pop(-2)); put(ev["spit"], sfx.norm(sfx.sweep(2600, 300, 0.3) * sfx.decay(0.3, 0.2), -10)); put(ev["back"], explosion(1.5, -2), 0.4); put(ev["back"], crash(1.0, -6)); freeze("back_card", 2)
    # nitro
    a = t0("p2_nitro"); bed(a, ev["nitro"], (150, 158), -15, 1.2); put(ev["nitro"] - 0.45, sfx.riser(0.45, -11)); put(ev["nitro"], rocket(1.4, -5), 0.5); put(ev["nitro"], explosion(0.9, -7), 0.4); put(ev["nitro"] + 0.15, sfx.whoosh(0.5, False, -6))
    put(ev["nitro"] + 0.25, slide(1.5, -14), 0.5); put(ev["nitro"] + 2.0, A.birds(1.0, -19)); put(ev["nitro"] + 2.05, boing(-15, 260, 0.25)); put(ev["nitro"] + 2.30, sfx.engine([(0, 170), (0.35, 160), (0.8, 126)], 0.8, db=-15) * np.hanning(sfx.n_(0.8)))
    a = t0("p2_ghost"); bed(a, ev["rammed"], (138, 145), -18); put(a + 0.1, rocket(ev["rammed"] - a - 0.1, -10)); put(ev["rammed"] - 0.7, sfx.riser(0.7, -12)); put(ev["rammed"], explosion(1.6, -2), 0.4); put(ev["rammed"], crash(1.1, -5)); freeze("ghost_card", 2)
    # the ballet: slips, a music box, the end
    a = t0("p2_ballet"); bed(a, ev["slip"][0], (134, 141, 149), -17)
    for k, t in enumerate(ev["slip"]):
        put(t - 0.05, splat(-14)); put(t - 0.22, slide_whistle(0.20, True, -17)); put(t + 0.05, slide(0.7, -23), 0.3)      # quiet: a name is being said
    for k, f in enumerate((659, 784, 988, 1319, 988, 784, 659, 880, 1047, 1319, 1568, 1319)):
        put(ev["slip"][2] + 0.35 + 0.165 * k, bell(f, 0.8, -15))
    put(ev["tutu"], explosion(1.7, -2), 0.4); put(ev["tutu"], crash(1.2, -5)); freeze("tutu_card", 3)
    for k in range(3):
        put(ev["tutu_card"][0] + 0.25 + 0.16 * k, bell(1047 + 260 * k, 0.6, -13))
    # the anvil
    a = t0("p2_anvil"); bed(a, a + 1.62, (176, 184, 192), -13, 1.15); put(a + 1.62, A.birds(0.9, -21)); put(ev["clang"] - 0.75, sfx.whoosh(0.8, True, -10))
    for t, f, db in ((ev["clang"], 310, -2), (ev["clang2"], 392, -6)):
        put(t, clang(db, f, 0.75), 0.4); put(t, sfx.impact(0.7, db=db - 2), 0.4); put(t + 0.05, boing(-10, 170))
    put(ev["clang2"] + 0.1, raspberry(0.35, -18, 220, 130)); freeze("anvil_card", 2)
    # three, duel, corner
    a = t0("p2_three"); bed(a, a + 2.4, (156, 163), -15, 1.08); put(a + 2.3, sfx.whoosh(0.5, False, -11)); bed(a + 2.4, S["p2_three"]["t1"], (92,), -19, 1.0)
    for k in range(4):
        put(a + k / 2.6, clang(-15, 520 + 60 * (k % 3), 0.35))
    a, b = t0("p2_duel"), S["p2_corner"]["t1"]; bed(a, b, (172, 181, 190), -13, 1.12)
    for k in range(10):
        put(a + k / 3.6, clang(-13, 520 + 60 * (k % 3), 0.35)); put(a + k / 3.6, sfx.thump(0.2, -13))
    for t in ev["swap"]:
        put(t - 0.2, sfx.whoosh(0.4, False, -7))
    put(t0("p2_corner"), slide(1.8, -11), 0.3); put(t0("p2_corner") + 0.1, sfx.screech(1.5, -16), 0.3)
    # the comment, the boost that does not come, the friend
    a = t0("p2_code"); bed(a, ev["cut_face"], (150, 158), -20)
    for k in range(40):
        put(ev["code_pop"] + 0.022 * k, sfx.key(-13))
    put(ev["code_pop"], sfx.pop(-8)); put(ev["boost"], sfx.impact(1.2, db=-4)); put(ev["boost"], sfx.shimmer(1.0, -12)); put(ev["boost"] + 0.55, raspberry(0.18, -13, 180, 120))
    bed(ev["cut_face"], t0("p2_sky"), (96, 101), -24, 1.0); put(ev["cut_face"] + 0.3, A.birds(0.8, -20))
    put(t0("p2_sky") - 0.35, slide_whistle(ev["land"] - t0("p2_sky") + 0.30, False, -9)); put(ev["land"], splat(-3)); put(ev["land"], sfx.impact(1.2, db=-2)); put(ev["land"], clang(-10, 260)); put(ev["land"] + 0.08, boing(-7, 140))
    bed(ev["land"] + 0.3, 49.35, (160, 168), -16, 1.1)
    # the line: time stops, two heartbeats a second, the hit
    put(49.35, sfx.norm(sfx.sweep(300, 45, 1.0) * sfx.decay(1.0, 0.45), -9)); put(49.35, rumble(ev["cross"] - 49.35, -15), 0.1)
    for k in range(4):
        put(49.55 + 0.40 * k, sfx.thump(0.30, -7)); put(49.55 + 0.40 * k + 0.14, sfx.thump(0.25, -11))
    put(ev["cross"] - 0.7, sfx.riser(0.7, -12)); put(ev["cross"], sfx.impact(1.6, db=-2)); put(ev["cross"] + 0.05, cheer(4.3, -11)); bed(51.6, S["p2_win"]["t1"], (150, 158), -20)
    for k in range(5):
        put(ev["cross"] + 0.15 + 0.42 * k, sfx.pop(-10)); put(ev["cross"] + 0.2 + 0.42 * k, sfx.shimmer(0.5, -19))
    for t in (ev["photo"][0], ev["photo"][0] + 0.10):
        put(t, sfx.tap(-4)); put(t, sfx.key(-6))
    put(ev["photo"][0] + 0.02, splat(-9))
    # the phone: five taps, a page that opens, a hall, the name
    put(ev["tour"], sfx.whoosh(0.25, True, -13)); hall = ev["tap_museum"] + 0.10
    for k in ("tap_follow", "tap_link", "tap_row", "tap_museum", "tap_case"):
        put(ev[k], sfx.tap(-5)); put(ev[k], sfx.key(-8))
    put(ev["tap_follow"] + 0.05, sfx.pop(-9)); put(ev["tap_link"] + 0.06, sfx.whoosh(0.22, True, -17)); put(ev["tap_row"] + 0.06, sfx.whoosh(0.3, True, -14)); put(hall + 0.15, sfx.whoosh(1.0, False, -20))
    put(ev["tap_case"] + 0.05, sfx.whoosh(0.7, True, -13)); put(ev["tap_case"] + 1.15, bell(1319, 1.2, -13)); put(ev["tap_case"] + 1.15, sfx.shimmer(0.9, -18))
    put(ev["soon"] - 0.4, sfx.riser(0.4, -13)); put(ev["soon"], sfx.impact(1.2, db=-4))
    put(ev["standing"], sfx.impact(1.4, db=-3))
    for k in range(16):
        put(ev["standing"] + 0.024 * k, sfx.key(-17))
    put(ev["standing"] + 1.55, sfx.engine([(0, 150), (0.45, 142), (1.0, 112)], 1.0, db=-15) * np.hanning(sfx.n_(1.0)))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / 0.89); k = sfx.n_(0.25); x[-k:] *= np.linspace(1, 0, k)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG
    _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    R1.build_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav")
    print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
