"""Audio of the nine test versions of "Pick a kart" -> renders/race2_more/audio/<version>/mix.wav

    .venv/bin/python -I pkc_audio/race2_more_audio.py [version ...]

A segment that plays at speed 1 brings the effects of the original reel along (renders/race2_pick/audio/sfx.wav: build it
first); the others get an engine and the sounds named in `sfx`.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import clang, gravel, splat  # noqa: E402
from pkc_audio.race1_audio import crash, rumble, theremin  # noqa: E402
from pkc_audio.race1_part2_audio import cheer  # noqa: E402
from pkc_trailer.race2_more import TAKES, load  # noqa: E402

SR = 48000
SONG = {"a": "assets/audio/music/apex_corner_sprint.mp3", "f": "assets/audio/music/final_lap_triumphs.mp3"}
SRC = {"m_bite": -3.61, "m_friday": None, "grid": None}                       # shot clock minus the original reel's clock


def engine(d, db=-17):
    return sfx.norm(sum(sfx.engine([(0, f), (d * .5, f * 1.04), (d, f)], d, db=-14) for f in (150, 161)), db)


def jaws():
    out = np.zeros(sfx.n_(1.9))
    for k, x in enumerate((0.0, 0.42, 0.80, 1.10, 1.32, 1.50, 1.64)):
        y = sfx.norm(np.sin(2 * np.pi * (65, 69)[k % 2] * sfx.tt(0.22)) * sfx.decay(0.22, 0.12), -5); i = sfx.n_(x); out[i:i + len(y)] += y
    return out


EXTRA = {"engine_long": lambda: [(0, engine(3.7, -14))], "engine_mid": lambda: [(0, engine(2.4))], "cheer_long": lambda: [(0, cheer(3.6, -15))], "theremin": lambda: [(0, theremin(0.5, -14))], "jaws": lambda: [(0, jaws())],
         "rumble": lambda: [(0, rumble(3.6, -7))] + [(0.3 + 0.62 * k, sfx.thump(0.4, -8)) for k in range(5)], "squash": lambda: [(0, splat(-2)), (0, sfx.impact(0.9, db=-4)), (0, crash(0.5, -10))], "chomp": lambda: [(0, splat(-4)), (0, sfx.impact(0.9, db=-5)), (0, gravel(0.4, -13))],
         "pop": lambda: [(0, sfx.pop(-4)), (0.5, sfx.whoosh(0.5, True, -9))], "anvil": lambda: [(0, clang(-2, 310, 0.9)), (0, sfx.impact(1.2, db=-4))], "tick": lambda: [(0, sfx.beep(1568, 0.12, -9)), (0, sfx.thump(0.2, -10))]}


def effects(c, out):
    stem = sf.read(os.path.join(ROOT, "renders/race2_pick/audio/sfx.wav"))[0][:, 0]; track = np.zeros(sfx.n_(c["duration"] + 3))

    def put(t, x):
        i = sfx.n_(max(t, 0)); x = np.asarray(x, float)[:len(track) - i]; track[i:i + len(x)] += x
    ends = [s[0] for s in c["segs"][1:]] + [c["duration"]]
    for (t0, shot, a, v), t1 in zip(c["segs"], ends):
        off = SRC.get(shot, 0.0); d = t1 - t0
        if v == 1 and off is not None and shot != "k_empty":
            x = stem[sfx.n_(a - off):sfx.n_(a - off + d)].copy()
            if shot == "m_bite":                                              # past the bite the original goes on to the next kart
                k = sfx.n_(max(3.40 - a, 0)); x[k:] = 0; put(t0 + 3.2 - a, engine(max(d - 3.2 + a, 0.3), -18))
        elif shot == "k_empty":
            x = engine(d, -30) * 0.7; seat = t0 + 24.62 - a
            if t0 <= seat < c["cta"]:
                put(seat, sfx.shimmer(0.7, -14))
        elif v == 0:
            x = np.zeros(sfx.n_(d))
        else:
            continue
        k = min(sfx.n_(0.015), len(x) // 2); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); put(t0, x)
        if t0:
            put(t0 - 0.06, sfx.whoosh(0.18, True, -13))
    for t, name in c.get("sfx", []):
        for dt, x in EXTRA[name]():
            put(t + dt, x)
    put(0, sfx.impact(0.9, db=-6)); put(c["cta"], sfx.impact(1.0, db=-5)); put(c["duration"] - 0.45, sfx.riser(0.45, -14))
    for r in c.get("send", []):
        put(r[0], sfx.pop(-8))
    x = np.tanh(track[:sfx.n_(c["duration"])] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / 0.89); k = sfx.n_(0.02); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(out, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def music(c, out):
    n = int(c["duration"] * SR); y = np.zeros((n, 2), np.float32); songs = {}
    for t, key, a, b, fade in c["music"]:
        if key not in songs:
            p = os.path.join(out, f"track_{key}.wav"); R1.ff("-i", os.path.join(ROOT, SONG[key]), "-ar", str(SR), "-ac", "2", p); songs[key] = sf.read(p, dtype="float32")[0]
        i = int(t * SR); s = songs[key][int(a * SR):int(b * SR)][:n - i].copy(); k = max(int(fade * SR), 1); s[:240] *= np.linspace(0, 1, 240)[:, None]; s[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None]; y[i:i + len(s)] += s
    sf.write(os.path.join(out, "music.wav"), y * 10 ** (-6 / 20), SR)


def main():
    with open(os.path.join(ROOT, "config/race2_more.yaml")) as f:
        names = sys.argv[1:] or list(yaml.safe_load(f))
    for name in names:
        c = load(name); out = os.path.join(ROOT, "renders/race2_more/audio", name); os.makedirs(out, exist_ok=True); A.OUT = R1.OUT = out
        lines = [{"id": f"{i}", "t": ln[0], "path": TAKES[ln[1]], "parts": [[ln[2], ln[3]]], "tempo": ln[6], "text": ln[4] or ""} for i, ln in enumerate(c["lines"])]
        cfg = {"duration": c["duration"], "voice": {"gemini_voice": "Orus", "take": "", "lines": lines}}; _, warn = R1.build_vo(cfg)
        effects(c, out); music(c, out); A.mix(cfg, True, "mix.wav"); print(name, "ok", warn)


if __name__ == "__main__":
    main()
