"""Audio of the reel "Race 4, part 2" -> renders/race4_part2/audio/mix.wav, and mix_nosong.wav (voices and effects only).

    .venv/bin/python -I pkc_audio/race4_part2_audio.py

Up to the event "M@0" it is a race like the others. Then the song plays from its first bar to the end without a cut; it only steps
back a little under the words, and the race is heard from far away. The song itself is not in the repository
(config/race4_part2.yaml, song.file): without it both files are the same.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race4_part2 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, loudnorm_2pass, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402
from pkc_audio.race3_robot_audio import step  # noqa: E402
from pkc_audio.race4_part1_audio import fire, gallop, heart, jet, minigun, neigh, saw, wind  # noqa: E402

OUT = os.path.join(ROOT, "renders/race4_part2/audio")
SR = 48000


def far(x, hi=520):
    """Heard through a wall."""
    return sfx.band(x, 30, hi)


def mix_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); S, M = F.SHOT, cfg["M"]

    def add(t, x, g=0.0):
        x = x * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    a, b = int(S["h_look"]["t0"] * SR), int(cfg["events"]["rams"][0] * SR); y[a:b] *= .25; add(S["h_look"]["t0"], dread((b - a) / SR), 1.0); add(S["s_in"]["t0"], dread(M - S["s_in"]["t0"]), 0.0); i, k = int(M * SR), int(.25 * SR); y[i - k:i] *= np.linspace(1, 0, k)[:, None]; y[i:] = 0; sf.write(p, np.clip(y, -1, 1), SR)


def song(cfg):
    """The song from M to the end, as an array as long as the reel; None if the file is not here."""
    p = os.path.join(ROOT, cfg["song"]["file"])
    if not os.path.exists(p):
        return None
    s, sr = sf.read(p, dtype="float32", always_2d=True); assert sr == SR; n = int(cfg["duration"] * SR); i = int(cfg["M"] * SR); q = s[int(cfg["song"]["start"] * SR):][:n - i].copy(); q = np.tanh(q / np.abs(q).max() * 2.1) * .80; g = np.ones(len(q), np.float32)
    for ln in cfg["voice"]["lines"]:                       # it steps back under a voice, slowly
        if ln["t1"] > cfg["M"]:
            t = np.arange(len(q)) / SR + cfg["M"]; w = np.clip((t - ln["t"] + .22) / .20, 0, 1) * np.clip((ln["t1"] + .30 - t) / .30, 0, 1); g = np.minimum(g, 1 - (.50 if ln["who"] != "N" else .58) * w)
    q *= g[:, None]; k = int(.6 * SR); q[-k:] *= np.linspace(1, 0, k)[:, None]; out = np.zeros((n, 2), np.float32); out[i:i + len(q)] = q; return out


def build_sfx(cfg):
    ev, dur, S, M, bar = cfg["events"], cfg["duration"], F.SHOT, cfg["M"], cfg["song"]["bar"]; track = np.zeros(sfx.n_(dur + 4)); t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])

    def put(t, x, fade=0.0, g=1.0):
        x = np.asarray(x, float).copy() * g
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(130, 139), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)

    def away(t):
        put(t, sfx.impact(1.0, db=-2)); put(t, crash(.8, -3)); put(t + .05, sfx.whoosh(.6, False, -7)); put(t + .15, slide_whistle(.6, True, -16)); put(t + .95, gravel(.4, -10), .2)

    def grind(a, b, db=-8):
        d = b - a; put(a, sfx.screech(d, db - 3), .1); put(a, sfx.norm(sfx.band(sfx.noise(d), 900, 5200)[:sfx.n_(d)] * (1 + .6 * np.sign(np.sin(2 * np.pi * 27 * sfx.tt(d)[:sfx.n_(d)]))), db - 4), .1)
    # they land on nothing
    t = ev["land"]; put(0, sfx.whoosh(.5, False, -3)); bed(0, t1("j_out"), (54, 61, 128, 141), -12, 1.2)
    for k in range(6):
        put(t + .05 * k, sfx.impact(.7, f0=90 - 5 * k, f1=30, db=-5 - k)); put(t + .05 * k, crash(.5, -9))
    put(t + .05, sfx.screech(.7, -9), .3)
    # wheels
    a, p = t0("s_up"), ev["plant"]; bed(a, t1("s_cut"), (128, 139), -18, 1.15); put(a, saw(p - a, 720, -13), .05); put(p - .5, servo(.48, 420, 110, -7)); put(p, clang(0, 180, .9)); put(p, sfx.impact(1.2, db=-1)); put(p, saw(t1("s_cut") - p, 560, -9, .5), .1); grind(p, p + .5, -8); put(p + .02, slide_whistle(.4, True, -12)); put(p + .2, servo(.4, 90, 240, -9))
    for t in ev["slice"]:
        put(t - .25, sfx.whoosh(.27, True, -4)); put(t - .05, saw(.45, 900, -1, 1.0), .12); put(t + .06, clang(-6, 520, .5)); away(t)
    # the gun
    a, f = t0("g_fire"), ev["fire_on"]; s = ev["strafe"]; bed(a, t1("g_hit"), (54, 61, 138), -16, 1.1); put(a, jet(t1("g_hit") - a, 260, 460, -16), .3); put(max(f - .35, 0), servo(.34, 200, 620, -8)); put(f, minigun(s[3] + .2 - f, 34, -7), .06)
    for k, t in enumerate(np.arange(f + .15, t1("g_fire"), .23)):
        put(t, bell(2400 + 300 * (k % 3), .25, -19)); put(t, clang(-17, 1500 + 200 * (k % 2), .12))
    for x in (.5, 1.2, 1.9):
        put(f + x, sfx.screech(.4, -10), .2)
    for t in s:
        put(t, explosion(1.1, -1), .4); away(t)
    # fire beside the tank
    a, b = t0("h_side"), t1("h_side"); bed(a, b, (54, 61, 132), -17, 1.1); put(a, gallop(b - a, .37, -5)); put(a, fire(b - a, -17), .2); put(a + .15, neigh(1.0, 920, -6)); a, b = t0("h_look"), t1("h_look"); bed(a, b, (52, 58), -25, 1.0); put(a, far(gallop(b - a, .44, -8)), .1); put(a, heart(b - a - .3, .62, -3)); put(a + .1, sfx.whoosh(.35, True, -9)); put(ev["rams"][0] - .55, sfx.riser(.5, -8))
    bed(t0("h_ram"), t1("h_ram"), (54, 61, 140), -15, 1.15)
    for i, t in enumerate(ev["rams"]):
        put(t - .15, sfx.whoosh(.17, True, -5)); put(t, clang(-1, 170 - 18 * i, .9)); put(t, sfx.impact(1.2, f0=95, f1=26, db=-1 + .5 * i)); put(t, crash(.7, -4)); grind(t, t + .3, -8)
    put(ev["rams"][2] + .15, neigh(.7, 1000, -8)); a, b = t0("w_watch"), t1("w_watch"); bed(a, b, (146, 158, 171, 183), -11, 1.18)
    for k in range(8):
        put(a + .12 + .24 * k, sfx.whoosh(.32, k % 2 == 0, -8))
    put(a + .2, sfx.screech(.4, -14), .2); put(a, cheer(b - a, -17), .5)
    # steel in steel
    a, z = t0("s_in"), ev["bite"]; bed(a, M, (54, 61, 128), -17, 1.08); put(a, saw(z - a, 700, -11), .05); put(z - .55, sfx.riser(.5, -7)); put(z, clang(0, 120, 1.2)); put(z, sfx.impact(1.5, f0=110, f1=24, db=1)); put(z, saw(M - z + .3, 900, -5, .9), .35); grind(z, M, -7)
    # the song: everything else is far away
    a = t0("m_real"); L8 = ev["launch"]; put(a, sfx.impact(1.8, f0=60, f1=22, db=-5)); put(a, heart(bar * .95, .74, -8)); put(a, far(saw(L8 - a, 420, -26, .6)), .2); put(a, far(rumble(L8 - a, -26)), .2)
    for n in ("m_no", "m_dream", "m_go"):
        put(t0(n), far(sfx.impact(.8, db=-17)))
    for n, w in (("k_play", (.5, 1.0, 1.6, 2.3)), ("k_both", (.35, .7, 1.0)), ("k_tube", (.4, .9)), ("k_win", (.2, .45))):
        for x in w:                                        # a toy on a carpet
            put(t0(n) + x, sfx.tap(-19)); put(t0(n) + x + .06, sfx.tap(-23))
    put(t0("k_play") + .2, sfx.engine([(0, 210), (.7, 330), (1.4, 260)], 1.4, db=-33), .4); put(t0("k_tube") + .9, sfx.pop(-16)); put(t0("k_win") + .35, bell(1568, .9, -20)); put(t0("c_climb"), far(clang(-10, 210, .5), 900)); put(t0("c_climb") + .7, far(clang(-12, 190, .5), 900)); put(t0("c_tears"), far(wind(bar / 2, -20), 900), .3); p = ev["press"]; put(p - 1.0, heart(.8, .5, -4)); put(p, sfx.tap(-3)); put(p, clang(-10, 640, .25)); put(p - .9, sfx.riser(1.1, -13))
    put(L8, explosion(2.6, 0), 1.2); put(L8, sfx.impact(2.0, f0=90, f1=20, db=0)); put(L8 + .05, sfx.whoosh(1.4, True, -5)); a = t0("x_fire") + .8; put(a, wind(ev["cross"] - a, -19, 220, 1300), .8); z = ev["boom"]; put(z - .5, sfx.riser(.5, -12)); put(z, explosion(3.6, -1), 2.0); put(z, sfx.impact(2.4, f0=80, f1=18, db=0)); put(z + .1, far(crash(1.3, -6), 1600)); put(t0("x_face"), fire(bar * .75, -20), .4); put(t0("x_face") + .25, heart(1.6, .80, -7))
    c = ev["cross"]; put(c - .35, sfx.whoosh(.8, True, -5)); put(c, sfx.impact(1.6, f0=70, f1=24, db=-4)); put(c, cheer(5.0, -14), 2.0); put(c + .02, sfx.shimmer(1.8, -13)); t = ev["champ"]; put(t, sfx.impact(1.3, db=-5)); put(t, cheer(3.6, -11), 1.5)
    for k, q in enumerate((1047, 1319, 1568, 2093)):
        put(t + .07 * k, bell(q, 1.3, -16))
    e = ev["standing"]; put(e, sfx.impact(1.1, db=-9))
    for k in range(18):
        put(e + .016 * k, sfx.key(-19))
    put(ev["cta"] + .15, bell(1319, .9, -14)); put(ev["cta"] + .27, bell(1760, 1.0, -14))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.06); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def opening(cfg, name, extra):
    """The tears first, without a voice; then the story."""
    o = cfg["open"]; rd = lambda q: sf.read(os.path.join(OUT, q), always_2d=True)[0]; y, x = rd("story_" + name), rd("sfx.wav") * .8; i, n = int(o["from"] * SR), int(round(o["len"] * SR)); x = x[i:i + n].copy()       # noqa: E731
    if extra is None:
        d = np.concatenate([dread(o["len"], -12), np.zeros(SR)])[:n]; x += np.stack([d, d], 1)
    else:
        x += extra[i:i + n]
    h = heart(o["len"], .62, -4)[:n]; x[:len(h)] += h[:, None]; x = np.tanh(x * .22 / np.sqrt(np.mean(x ** 2))); k = int(.10 * SR); x[:240] *= np.linspace(0, 1, 240)[:, None]; x[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(os.path.join(OUT, name), np.concatenate([x, y]).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = {**F.CFG}; cfg["voice"] = {**cfg["voice"], "lines": [{k: v for k, v in ln.items() if k not in ("tempo", "cut")} for ln in cfg["voice"]["lines"]]}; _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    mix_music(cfg); build_sfx(cfg); A.mix(cfg, True, "story_mix_nosong.wav"); s = song(cfg); opening(cfg, "mix_nosong.wav", None)
    if s is None:
        print("[audio] the song is not here: mix.wav has none"); sf.write(os.path.join(OUT, "mix.wav"), *sf.read(os.path.join(OUT, "mix_nosong.wav"))); return
    y, _ = sf.read(os.path.join(OUT, "mix_pre.wav"), always_2d=True, dtype="float32"); n = min(len(y), len(s)); z = y[:n] + s[:n]; pk = np.abs(z).max(); z = np.tanh(z * .95) if pk > 1 else z; p = os.path.join(OUT, "with_song.wav"); sf.write(p, z, SR); loudnorm_2pass(p, os.path.join(OUT, "story_mix.wav"), I=-14.0, TP=-1.0, LRA=11.0); opening(cfg, "mix.wav", s); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
