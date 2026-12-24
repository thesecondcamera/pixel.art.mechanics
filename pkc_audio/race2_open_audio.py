"""Audio of the reel "Race 2: entries open": the commentator, the track, effects, mix -> renders/race2_open/audio/mix.wav

    .venv/bin/python -I pkc_audio/race2_open_audio.py

Voice pieces are cut out of the group takes (config/race2_open.yaml, `cut`). Effects read the same events as the picture.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_open as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, rocket, slide, slide_whistle, splat  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo, theremin  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_open/audio")
SR = 48000


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], {x["name"]: x for x in cfg["shots"]}; track = np.zeros(sfx.n_(dur + 3))

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(120, 128), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * 0.98)], d, db=-14) for x in f), db), 0.05)

    def click(t, db=-4):
        put(t, sfx.tap(db)); put(t, sfx.key(db - 3))
    t0 = lambda n: S[n]["t0"]                                        # noqa: E731
    # the pack storms past, two karts bang wheels, one flies over us
    put(0.0, sfx.impact(1.0, db=-5)); bed(0.0, t0("o_drift"), (150, 161, 172), -12, 1.05)
    for k, x in enumerate((0.13, 0.30, 0.46, 0.61, 0.78, 0.95, 1.11, 1.27)):
        put(x - 0.14, sfx.whoosh(0.30, bool(k % 2), -9)); put(x - 0.10, sfx.engine([(0, 190), (0.10, 178), (0.30, 128)], 0.30, db=-13) * np.hanning(sfx.n_(0.30)))
    a = t0("o_drift"); put(a, slide(1.4, -13), 0.3); put(a + 0.05, sfx.screech(1.3, -19), 0.3); bed(a, t0("o_leap"), (142, 151), -17)
    for k in ("bang1", "bang2"):
        put(ev[k], clang(-9, 540, 0.4)); put(ev[k], sfx.thump(0.3, -7))
    a = t0("o_leap"); bed(a, ev["touch"], (146, 153), -18); put(a, sfx.whoosh(0.9, True, -7)); put(ev["touch"], sfx.impact(1.0, db=-3)); put(ev["touch"], crash(0.6, -11)); put(ev["touch"] + 0.10, rocket(0.7, -8), 0.2)
    # race 1: a sound each
    n = [x[0] for x in cfg["nods"]]
    for x in n:
        put(x - 0.10, sfx.whoosh(0.22, True, -12)); put(x, sfx.impact(0.6, db=-7))
    put(n[0], gravel(0.5, -8), 0.2); put(n[0] + 0.2, splat(-5)); put(n[1], theremin(0.75, -12), 0.1); put(n[2], rumble(1.05, -7), 0.15); put(n[2] + 0.55, splat(-8))
    put(n[3], servo(0.45, 300, 520)); put(n[3] + 0.29, clang(-8, 700, 0.4)); put(n[3] + 0.5, servo(0.45, 420, 640)); put(n[4] + 0.06, explosion(1.1, -3), 0.3); put(n[4] + 0.55, explosion(0.9, -4), 0.3); put(n[4] + 0.55, crash(0.6, -8)); put(n[5] + 0.19, clang(-4, 310, 0.6)); put(n[5] + 0.19, sfx.impact(0.7, db=-4))
    # the grid
    a = t0("o_open"); put(a, sfx.whoosh(1.2, False, -16)); put(ev["open"] - 0.75, sfx.riser(0.75, -11)); put(ev["open"], sfx.impact(1.3, db=-2)); put(ev["open"] + 0.1, cheer(1.4, -17))
    for k in range(F.SLOTS):
        put(ev["open"] + 0.045 * k, sfx.beep(392 * 2 ** (k / 12), 0.06, -17))
    # the phone
    for k in ("tap_follow", "tap_field", "tap_post", "tap_link", "tap_row", "tap_garage", "tap_user", "tap_pin", "tap_get", "tap_paint", "tap_lines", "tap_chevron", "tap_lights", "tap_neon", "tap_save", "tap_case"):
        click(ev[k], -6)
    for k in ("phone", "dm", "museum"):
        put(ev[k], sfx.whoosh(0.25, True, -13))
    for k in range(4):
        put(ev["type"] + 0.13 * k, sfx.key(-5))
    put(ev["tap_post"] + 0.05, sfx.whoosh(0.25, True, -14)); put(ev["reply"], bell(1319, 0.6, -13)); put(ev["reply"] + 0.12, sfx.impact(0.6, db=-9)); put(ev["reply"] + 0.09, bell(1760, 0.7, -13)); put(ev["dm_msg"], bell(1175, 0.5, -12)); put(ev["dm_msg"] + 0.10, bell(1568, 0.7, -12))
    for a, n, d in ((ev["tap_user"] + 0.08, 9, 0.045), (ev["tap_pin"] + 0.08, 6, 0.07)):
        for k in range(n):
            put(a + d * k, sfx.key(-13))
    put(ev["tap_link"] + 0.06, sfx.whoosh(0.2, True, -17)); put(ev["tap_row"] + 0.06, sfx.whoosh(0.3, True, -14)); put(ev["tap_get"] + 0.05, sfx.whoosh(0.35, True, -11)); put(ev["tap_get"] + 0.05, sfx.engine([(0, 90), (0.2, 150), (0.6, 100)], 0.6, db=-17) * np.hanning(sfx.n_(0.6)))
    for k, f in (("tap_paint", 784), ("tap_chevron", 988), ("tap_neon", 1319)):
        put(ev[k] + 0.03, bell(f, 0.5, -15))
    put(ev["tap_save"] + 0.04, bell(1568, 0.7, -11)); put(ev["tap_save"] + 0.04, sfx.shimmer(0.5, -15))
    # the kart
    put(ev["kart_drop"], slide_whistle(ev["kart_land"] - ev["kart_drop"], False, -13)); put(ev["kart_land"], sfx.impact(1.0, db=-3)); put(ev["kart_land"], crash(0.7, -12)); put(ev["kart_land"] + 0.06, boing(-12, 150)); put(ev["kart_land"] + 0.5, sfx.engine([(0, 80), (0.3, 160), (0.8, 100)], 0.8, db=-15) * np.hanning(sfx.n_(0.8)))
    a = t0("o_live"); put(a, sfx.impact(0.9, db=-6)); bed(a, S["o_live"]["t1"], (166, 174), -14, 1.12); put(a + 0.2, slide(1.2, -17), 0.4)
    # the code and the boost
    a = t0("o_code"); bed(a, ev["boost"], (136, 143, 151), -21); put(ev["ticket"], sfx.pop(-8)); put(ev["bubble"], sfx.pop(-7))
    for k in range(10):
        put(ev["bubble"] + 0.05 * k, sfx.key(-13))
    put(ev["boost"] - 0.5, sfx.riser(0.5, -11)); put(ev["boost"], sfx.impact(1.2, db=-3)); put(ev["boost"], rocket(1.9, -6), 0.5); bed(ev["boost"], S["o_code"]["t1"], (178, 187), -14, 1.18)
    for d in (0.55, 0.95, 1.35, 1.7):
        put(ev["boost"] + d - 0.12, sfx.whoosh(0.3, False, -8))
    # again
    a = t0("o_again"); bed(a, S["o_again"]["t1"], (92, 97), -25, 1.0); put(a + 0.2, A.birds(0.9, -22)); put(ev["bubble2"], sfx.pop(-7))
    for k in range(4):
        put(ev["bubble2"] + 0.05 * k, sfx.key(-10))
    put(ev["kart2_drop"], slide_whistle(ev["kart2_land"] - ev["kart2_drop"], False, -13)); put(ev["kart2_land"], sfx.impact(1.1, db=-3)); put(ev["kart2_land"], clang(-11, 280)); put(ev["kart2_land"] + 0.06, boing(-10, 150))
    # the museum, the full grid
    put(ev["museum"] + 0.1, sfx.whoosh(0.9, False, -19)); put(ev["tap_case"] + 0.05, sfx.whoosh(0.8, True, -13)); put(ev["tap_case"] + 1.0, bell(1319, 1.3, -14)); put(ev["final"] - 0.6, sfx.riser(0.6, -12)); put(ev["final"], sfx.impact(1.3, db=-3)); put(ev["final"] + 0.05, cheer(3.2, -18))
    bed(ev["final"], dur, (88, 95, 103), -19, 1.25); put(ev["click9"], sfx.impact(0.9, db=-4)); put(ev["click9"] + 0.02, sfx.shimmer(0.7, -15)); put(ev["look"], sfx.thump(0.3, -9)); put(49.55, sfx.engine([(0, 100), (0.4, 175), (1.0, 120)], 1.0, db=-12) * np.hanning(sfx.n_(1.0)))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / 0.89); k = sfx.n_(0.12); x[-k:] *= np.linspace(1, 0, k)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG
    _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    R1.build_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
