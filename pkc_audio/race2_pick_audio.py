"""Audio of the reel "Pick a kart": the commentator, the track, effects, mix -> renders/race2_pick/audio/mix.wav

    .venv/bin/python -I pkc_audio/race2_pick_audio.py

Voice pieces are cut out of the group takes (config/race2_pick.yaml, `cut`). Effects read the same events as the picture.
The track stops dead on the anvil and comes back when the white kart crosses the line.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_pick as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, slide, slide_whistle, splat  # noqa: E402
from pkc_audio.race1_audio import crash, rumble, theremin  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_pick/audio")
SR = 48000


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], {x["name"]: x["t0"] for x in cfg["shots"]}; track = np.zeros(sfx.n_(dur + 3))

    def put(t, x, fade=0.0):
        x = np.asarray(x, float).copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f, db, up=1.05):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * 0.98)], d, db=-14) for x in f), db), 0.05)
    put(0.0, sfx.impact(1.0, db=-5)); bed(0.0, S["k_red"], (150, 161, 172), -15)
    for k in range(3):
        put(ev["count"] + 0.72 * k, sfx.beep(784, 0.14, -9)); put(ev["count"] + 0.72 * k, sfx.thump(0.3, -8))
    for x in (0.35, 1.40, 2.60):
        put(x, clang(-17, 540, 0.3))
    a = S["k_red"]; put(a, sfx.beep(1568, 0.30, -10)); put(a, sfx.impact(0.8, db=-7)); bed(a, ev["chomp"], (158, 167), -18)
    put(ev["fin"], gravel(ev["chomp"] - ev["fin"], -12), 0.1)
    for k, x in enumerate((0.0, 0.42, 0.72, 0.92, 1.05)):                                                  # two low notes, closer and closer
        put(ev["fin"] + x, sfx.norm(np.sin(2 * np.pi * (65, 69)[k % 2] * sfx.tt(0.22)) * sfx.decay(0.22, 0.12), -6))
    put(ev["chomp"] - 0.2, sfx.whoosh(0.4, True, -6)); put(ev["chomp"], splat(-3)); put(ev["chomp"], sfx.impact(1.1, db=-3)); put(ev["chomp"] + 0.05, crash(0.5, -10)); put(ev["chomp"] + 1.15, sfx.impact(0.7, db=-7)); put(ev["chomp"] + 1.15, gravel(0.4, -9), 0.2); put(ev["chomp"] + 1.45, boing(-13, 150))
    a = S["k_blue"]; bed(a, S["k_yellow"], (138, 146), -21); put(a + 0.2, sfx.whoosh(0.6, False, -11)); put(ev["lift"] - 0.35, theremin(ev["zip"] - ev["lift"] + 0.35, -13), 0.1); put(ev["lift"], slide_whistle(ev["sucked"] - ev["lift"], True, -16)); put(ev["sucked"], sfx.pop(-4)); put(ev["zip"], sfx.whoosh(0.5, True, -6))
    a = S["k_yellow"]; put(a, rumble(S["k_green"] - a, -7), 0.2); bed(a, ev["hit"], (152, 160), -19)
    for k in range(6):
        put(a + 0.5 + 0.62 * k, sfx.thump(0.4, -8))
    put(a + 0.7, slide(0.7, -15), 0.2); put(ev["hit"], splat(-2)); put(ev["hit"], sfx.impact(0.9, db=-4)); put(ev["hit"], crash(0.5, -10)); put(ev["hit"] + 0.75, splat(-13))
    a = S["k_green"]; bed(a, ev["clang"], (164, 174), -15, 1.10); put(a, cheer(ev["clang"] - a, -16), 0.02); put(ev["clang"] - 0.5, slide_whistle(0.5, False, -11)); put(ev["clang"], clang(-1, 310, 0.9)); put(ev["clang"], sfx.impact(1.3, db=-2)); put(ev["clang"], crash(0.8, -9)); put(ev["clang"] + 0.7, clang(-18, 700, 0.3))
    put(ev["clang"] + 0.55, A.birds(0.9, -20)); put(19.15, sfx.engine([(0, 52), (1.2, 58), (2.4, 56), (3.7, 50)], 3.7, db=-14), 0.6); put(ev["notice"], A.birds(0.9, -24))     # a small engine, taking its time
    put(ev["cross"], sfx.impact(1.2, db=-3)); put(ev["cross"], bell(1319, 0.9, -11)); put(ev["cross"] + 0.12, bell(1760, 1.0, -11)); put(ev["cross"], cheer(2.6, -12), 0.8)
    a = S["k_empty"]; put(a, sfx.whoosh(0.9, False, -15)); bed(a + 0.6, dur, (70, 74), -25, 1.0); put(ev["seat"], bell(1568, 0.7, -11)); put(ev["seat"], sfx.shimmer(0.7, -14)); put(ev["seat"] + 0.35, sfx.whoosh(1.4, True, -14))
    put(ev["cta"], sfx.impact(1.0, db=-5)); put(28.05, sfx.pop(-9)); put(dur - 0.55, sfx.riser(0.55, -13))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / 0.89); k = sfx.n_(0.02); x[-k:] *= np.linspace(1, 0, k)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG; _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    R1.build_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
