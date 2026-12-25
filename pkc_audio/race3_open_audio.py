"""Audio of the reel "Race 3: entries open": the commentator, the track, effects, mix -> renders/race3_open/audio/mix.wav

    .venv/bin/python -I pkc_audio/race3_open_audio.py

Effects read the same events as the picture.
"""
from __future__ import annotations
import json
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race3_open as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import rocket, slide, slide_whistle  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_open/audio")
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
    with open(os.path.join(ROOT, cfg["film"], "log_corner.json")) as f:
        lap = json.load(f)

    def drifts(a, b, u0, db):
        """The tyres, where the filmed lap holds the drift button; u0 is the moment of the recording at a."""
        on = [bool(x[0] & 16) for x in lap[int(u0 * 60):int((u0 + b - a) * 60)]] + [False]; k0 = None
        for k, v in enumerate(on):
            if v and k0 is None:
                k0 = k
            if not v and k0 is not None:
                if k - k0 > 8:
                    d = (k - k0) / 60; put(a + k0 / 60, slide(d, db), 0.08); put(a + k0 / 60, sfx.screech(d, db - 7), 0.08)
                k0 = None
    # the game below, the race above; then the race alone
    put(0.0, sfx.impact(0.9, db=-6)); bed(0.0, 1.40, (118, 124), -17, 1.10); drifts(0.0, 1.40, 0.35, -15); put(1.22, sfx.whoosh(0.35, True, -8)); bed(1.40, t0("o_open"), (150, 161, 172), -13, 1.06); put(1.45, slide(0.8, -13), 0.2)
    put(ev["here"] - 0.45, sfx.riser(0.45, -11)); put(ev["here"], sfx.impact(1.2, db=-2)); put(ev["here"], rocket(0.9, -6), 0.2)
    # the grid opens
    put(ev["open"], sfx.impact(1.3, db=-3)); put(ev["open"] + 0.1, cheer(1.4, -17))
    for k in range(F.O.SLOTS):
        put(ev["open"] + 0.045 * k, sfx.beep(392 * 2 ** (k / 12), 0.06, -17))
    # the phone
    for k in ("tap_follow", "tap_field", "tap_post", "tap_play", "tap_user", "tap_start", "tap_best", "tap_champ"):
        click(ev[k], -16 if k in ("tap_play", "tap_user") else -6)            # softer under a word
    for k in ("phone", "web", "board", "champ"):
        put(ev[k], sfx.whoosh(0.25, True, -13))
    for k in range(4):
        put(ev["type"] + 0.13 * k, sfx.key(-5))
    for k in range(9):
        put(ev["tap_user"] + 0.08 + 0.055 * k, sfx.key(-13))
    put(ev["reply"], bell(1319, 0.6, -13)); put(ev["reply"] + 0.09, bell(1760, 0.7, -13)); put(ev["reply"] + 0.12, sfx.impact(0.6, db=-9)); put(ev["turn"], sfx.whoosh(0.5, True, -7)); put(ev["game"] - 0.05, sfx.thump(0.3, -7))
    # the lap: idling on the line, the lights, the corners, the last metres
    bed(ev["game"], ev["go"], (62, 66), -20, 1.12)
    for k in range(3):
        put(ev["go"] - 1.5 + 0.5 * k, sfx.beep(523, 0.14, -13))
    put(ev["go"], sfx.beep(1047, 0.4, -11)); put(ev["go"], sfx.screech(0.5, -17), 0.2); put(ev["go"], sfx.engine([(0, 90), (0.4, 170), (0.8, 150)], ev["corner"] - ev["go"], db=-13))
    put(ev["corner"] - 0.05, sfx.whoosh(0.3, True, -10)); bed(ev["corner"], ev["finish"], (128, 134), -16, 1.08); drifts(ev["corner"], ev["finish"], 0.0, -13)
    b = cfg["tape"]["boost_at"]; put(b - 0.4, sfx.riser(0.4, -12)); put(b, sfx.impact(1.0, db=-4)); put(b, rocket(0.9, -7), 0.3)
    put(ev["finish"], sfx.engine([(0, 170), (0.3, 190), (0.8, 120)], 0.8, db=-12), 0.3); put(ev["line"], sfx.impact(0.8, db=-5)); put(ev["line"] + 0.05, bell(1319, 0.6, -11)); put(ev["line"] + 0.15, bell(1976, 0.8, -11)); put(ev["line"] + 0.05, cheer(1.3, -17))
    # laps become points: four notes that climb
    a = t0("r_row"); put(a, sfx.whoosh(0.4, True, -11)); bed(a, ev["launch"], (70, 74, 79), -23, 1.25)
    put(ev["count0"], sfx.thump(0.4, -4)); put(ev["count0"] + 0.02, slide_whistle(0.5, False, -14))
    for k, f in ((1, 523), (2, 784), (3, 1319)):
        put(ev[f"count{k}"], sfx.impact(0.5 + 0.25 * k, db=-10 + 2 * k)); put(ev[f"count{k}"], bell(f, 0.8, -10))
    put(ev["count3"], sfx.shimmer(0.7, -14)); a = ev["launch"]; put(a - 0.3, sfx.riser(0.3, -12)); put(a, sfx.impact(1.1, db=-4)); put(a, sfx.screech(0.8, -16), 0.3); bed(a, t0("o_code"), (150, 166, 181), -13, 1.15); put(a + 0.1, rocket(1.3, -10), 0.4)
    # the friend's code
    a = t0("o_code"); bed(a, ev["boost"], (136, 143, 151), -21); put(ev["ticket"], sfx.pop(-8)); put(ev["bubble"], sfx.pop(-7))
    for k in range(10):
        put(ev["bubble"] + 0.05 * k, sfx.key(-13))
    put(ev["boost"] - 0.5, sfx.riser(0.5, -11)); put(ev["boost"], sfx.impact(1.2, db=-3)); put(ev["boost"], rocket(1.2, -6), 0.3); bed(ev["boost"], ev["champ"], (178, 187), -14, 1.18); put(ev["boost"] + 0.14, bell(1047, 0.5, -12)); put(ev["boost"] + 0.26, bell(1568, 0.7, -12))
    for d in (0.43, 0.83):
        put(ev["boost"] + d, sfx.whoosh(0.3, False, -8))
    # the championship, the full grid
    put(ev["tap_champ"] + 0.10, bell(1175, 0.6, -13)); put(ev["tap_champ"] + 0.22, bell(1568, 0.9, -13)); put(ev["tap_champ"] + 0.1, cheer(1.8, -20))
    put(ev["final"] - 0.6, sfx.riser(0.6, -12)); put(ev["final"], sfx.impact(1.3, db=-3)); put(ev["final"] + 0.05, cheer(3.2, -18)); bed(ev["final"], dur, (88, 95, 103), -19, 1.25)
    put(ev["click9"], sfx.impact(0.9, db=-4)); put(ev["click9"] + 0.02, sfx.shimmer(0.7, -15)); put(ev["look"], sfx.thump(0.3, -9))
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
