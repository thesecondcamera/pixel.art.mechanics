"""Audio of the reel "Race 1, part 1": the commentator's take cut into pieces, two runs of the track, effects, mix.

    .venv/bin/python -I pkc_audio/race1_audio.py              # everything -> renders/race1/audio/mix.wav
    .venv/bin/python -I pkc_audio/race1_audio.py --no-voice   # music + effects only

The pieces live in cache/vo_gemini/<voice>/<take>/ (git-ignored: they say participants' names). Effects read the
same event times as the picture; the hits sit on the track's beat grid (config/race1.yaml, music.beat).
"""
from __future__ import annotations
import argparse
import json
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race1 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import boing, clang, gravel, rocket, slide, slide_whistle, splat  # noqa: E402
from pkc_audio.trailer_audio import VO_CHAIN, ff, loudnorm_2pass, stretch  # noqa: E402

OUT = os.path.join(ROOT, "renders/race1/audio")
SR = 48000
VSR = 24000
TAIL = 0.12                                             # silence the pieces carry at their end


def build_vo(cfg):
    v = cfg["voice"]; d = os.path.join(ROOT, "cache/vo_gemini", v["gemini_voice"], v["take"])
    track = np.zeros(int((cfg["duration"] + 3) * VSR), np.float32); lines, warn, end = [], [], (0.0, "")
    for ln in v["lines"]:
        a, sr = sf.read(ln.get("path") or os.path.join(d, ln.get("piece", ln["id"]) + ".wav"), dtype="float32"); tail = TAIL
        keep = ln.get("parts") or ln.get("keep")
        if keep:
            parts = []
            for x0, x1 in keep:
                p = a[int(x0 * sr):int(x1 * sr)].copy(); n = min(int(0.012 * sr), len(p) // 2)
                p[:n] *= np.linspace(0, 1, n); p[len(p) - n:] *= np.linspace(1, 0, n); parts.append(p)
            a = np.concatenate(parts); tail = TAIL if ln.get("parts") and not ln.get("keep") else 0.02
        if ln.get("max"):
            a = a[:int(ln["max"] * sr)].copy(); a[-120:] *= np.linspace(1, 0, 120); tail = 0.0
        if ln.get("tempo"):
            a = stretch(a, ln["tempo"])
        a = a * 10 ** (ln.get("gain_db", 0.0) / 20)
        i = int(ln["t"] * sr); track[i:i + len(a)] += a[:len(track) - i]
        t1 = ln["t"] + len(a) / sr - tail
        if ln["t"] < end[0] - 0.02:
            warn.append(f"{ln['id']} starts {end[0] - ln['t']:.2f} s before the end of {end[1]}")
        end = (t1, ln["id"]); lines.append({"id": ln["id"], "t0": ln["t"], "t1": round(t1, 3), "text": ln["text"]})
    raw = os.path.join(OUT, "vo_raw.wav"); sf.write(raw, track[:int(cfg["duration"] * VSR)], VSR)
    loudnorm_2pass(raw, os.path.join(OUT, "vo.wav"), I=-16.0, TP=-1.5, extra=VO_CHAIN)
    return lines, warn


def build_music(cfg):
    m = cfg["music"]; src = os.path.join(OUT, "track.wav")
    ff("-i", os.path.join(ROOT, m["file"]), "-ar", str(SR), "-ac", "2", src)
    y, _ = sf.read(src, dtype="float32"); n = int(cfg["duration"] * SR); out = np.zeros((n, 2), np.float32)
    for t, a, b, fade in m["clips"]:
        s = y[int(a * SR):int(b * SR)].copy(); k = int(fade * SR)
        s[:240] *= np.linspace(0, 1, 240)[:, None]; i = int(t * SR); s = s[:n - i]
        s[-k:] *= (np.cos(np.linspace(0, np.pi / 2, k)))[:, None]; out[i:i + len(s)] += s
    sf.write(os.path.join(OUT, "music.wav"), out * 10 ** (m["gain_db"] / 20), SR)


def crash(d=1.3, db=-4):
    """The formation lap's crash, cut to length (its debris needs a second)."""
    x = A.crash(max(d, 1.3), db)[:sfx.n_(d)]; k = sfx.n_(0.15); x[-k:] *= np.linspace(1, 0, k)
    return x


def explosion(d=2.0, db=-2):
    """A deep one: thump, noise that darkens, debris."""
    t = sfx.tt(d)
    x = sfx.band(sfx.noise(d), 40, 5200) * np.exp(-t / 0.22) + 0.8 * sfx.band(sfx.noise(d), 30, 420) * np.exp(-t / 0.55)
    y = sfx.norm(x, -3) + sfx.norm(sfx.sweep(120, 32, d) * np.exp(-t / 0.5), -3); c = crash(min(d, 1.3), -11)
    y[:len(c)] += c
    return sfx.norm(y, db)


def servo(d, f0=300, f1=520, db=-17):
    t = sfx.tt(d); f = np.interp(t / d, [0, 0.15, 0.85, 1], [f0, f1, f1 * 1.04, f0])
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f * 3.02) / SR) * 0.3
    return sfx.norm(sfx.band(x, 250, 4200) * np.minimum(t / 0.02, 1) * np.minimum((d - t) / 0.03, 1), db)


def theremin(d, db=-14):
    t = sfx.tt(d); f = 620 + 240 * np.sin(2 * np.pi * 0.9 * t) + 26 * np.sin(2 * np.pi * 6.5 * t)
    return sfx.norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(t / 0.08, 1) * np.minimum((d - t) / 0.08, 1), db)


def rumble(d, db=-12):
    t = sfx.tt(d)
    return sfx.norm(sfx.band(sfx.noise(d), 28, 170) * (0.75 + 0.25 * np.sin(2 * np.pi * 1.6 * t)) * np.minimum(t / 0.3, 1), db)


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

    def freeze(key, n):                                      # shutter, low hit, one tick per name, whoosh out
        a, b = ev[key]; put(a, sfx.tap(-6)); put(a + 0.03, sfx.thump(0.4, -9))
        for k in range(n):
            put(a + 0.07 * k + 0.02, sfx.beep(330 + 90 * k, 0.05, -17))
        put(b - 0.06, sfx.whoosh(0.22, True, -16))

    # grid: a dive past 13 idling karts, the stamp, the starter, the end of kart 25
    put(0.05, sfx.thump(0.4, -6)); put(0.06, sfx.tap(-6)); put(0.0, sfx.whoosh(0.6, False, -14)); bed(0.0, ev["boom"], (62, 71, 78), -23, 1.0)
    for k in range(7):
        put(0.30 + 0.17 * k + 0.012 * k * k, sfx.whoosh(0.26, False, -17))
    put(1.02, sfx.thump(0.35, -8)); put(ev["ignite"], sfx.starter(0.40, -9))
    put(ev["boom"], explosion(2.2, -1.5), 0.3); freeze("boom_card", 1)
    put(ev["boom_card"][1], slide_whistle(0.45, False, -20)); put(S["r1_sit"]["t0"] + 0.02, A.birds(1.0, -20))
    put(ev["body_falls"] - 0.36, slide_whistle(0.36, False, -17)); put(ev["body_falls"], crash(0.7, -7), 0.2); put(ev["body_falls"], clang(-9, 340))
    for k, dt in enumerate((0.0, 0.24, 0.40, 0.50, 0.56)):
        put(ev["wheel_falls"] + dt, boing(-14 - 2 * k, 230 + 25 * k, 0.25))
    # start
    bed(5.7, ev["go"], (118, 127, 139, 150), -17, 1.2)
    for t in ev["lights"]:
        put(t, sfx.beep(660, 0.11, -10))
    put(ev["go"], sfx.beep(1320, 0.40, -8)); put(ev["go"], slide(0.7, -14), 0.2); put(ev["go"], rocket(0.9, -9), 0.3)
    bed(ev["go"], S["r1_go"]["t1"], (165, 181, 197, 214), -12, 1.25)
    for k in range(4):
        put(ev["go"] + 0.28 + 0.13 * k, sfx.whoosh(0.22, False, -12))
    # reverse gear: the lorry beep, tyres, strike
    b = S["r1_strike"]["t0"]; bed(b, ev["strike"], (150, 158), -15, 1.35); put(b, slide(0.5, -18))
    for k in range(6):
        put(b + 0.10 + 0.385 * k, sfx.beep(1046, 0.18, -13))
    put(ev["strike"], explosion(1.4, -3), 0.3); put(ev["strike"], sfx.impact(1.0, db=-5)); freeze("strike_card", 4)
    for k in range(8):                                       # pins
        put(ev["strike"] + 0.01 + 0.027 * k, sfx.norm(sfx.band(sfx.noise(0.09), 700, 3200) * sfx.decay(0.09, 0.02), -9 - k * 0.6))
    for k, dt in enumerate((0.62, 0.78, 0.95)):
        put(ev["strike_card"][1] + dt, sfx.thump(0.3, -9)); put(ev["strike_card"][1] + dt, clang(-15, 420 + 90 * k))
    # door to door, straight through
    a, b = S["r1_door"]["t0"], S["r1_split"]["t1"]; bed(a, b, (156, 163, 171), -15, 1.1)
    for k in range(8):
        t = a + k / 3.1
        if t < ev["through"] - 0.4:
            put(t, clang(-13, 520 + 60 * (k % 3), 0.35)); put(t, sfx.thump(0.2, -13))
    put(S["r1_split"]["t0"] + 0.25, rocket(1.9, -8), 0.3); put(ev["through"] - 0.45, sfx.riser(0.45, -12)); put(ev["through"], sfx.whoosh(0.5, False, -6)); put(ev["through"], slide(0.6, -15))
    # staring
    a = S["r1_stare"]["t0"]; bed(a, ev["road_cut"], (132, 137), -20); put(a + 1.0, sfx.riser(ev["road_cut"] - a - 1.0, -17))
    bed(ev["road_cut"], ev["crash"], (150, 158), -15); put(ev["crash"] - 0.85, gravel(0.85, -9)); put(ev["crash"], explosion(1.6, -2), 0.3); put(ev["crash"], crash(1.2, -5)); freeze("crash_card", 2)
    # the arm
    a = S["r1_arm"]["t0"]; bed(a, S["r1_arm"]["t1"], (124, 131), -21)
    for t, d, f in ((a + 0.35, 0.55, 300), (a + 1.15, 0.75, 380), (ev["rip"] + 0.15, 0.5, 340)):
        put(t, servo(d, f, f * 1.6))
    put(ev["grab"], clang(-9, 760, 0.4))
    for k in range(4):                                        # an impact wrench
        put(ev["grab"] + 0.06 + 0.09 * k, sfx.key(-9)); put(ev["grab"] + 0.06 + 0.09 * k, clang(-19, 1250, 0.1))
    put(ev["rip"], sfx.pop(-4)); put(ev["rip"], clang(-8, 640)); put(ev["rip"] + 0.05, slide(0.9, -15), 0.3)
    put(ev["throw"] - 0.05, sfx.whoosh(0.42, True, -8)); put(ev["hit1"], explosion(0.5, -9), 0.3); put(ev["hit1"], clang(-14, 540, 0.3)); put(ev["hit2"], explosion(1.0, -8), 0.5); put(ev["hit2"], clang(-14, 700, 0.3)); freeze("three_card", 3)
    put(ev["three_card"][1] + 0.55, crash(0.7, -10), 0.3)
    # the anvil: whistle down, clang, silence, a kart drives past
    a = S["r1_anvil"]["t0"]; bed(a, ev["clang"], (112, 118), -21); put(ev["clang"] - 1.25, slide_whistle(1.22, False, -14))
    put(ev["clang"], clang(-2, 310, 0.75), 0.4); put(ev["clang"], clang(-7, 466, 0.6), 0.3); put(ev["clang"], sfx.impact(0.7, db=-4), 0.4); freeze("anvil_card", 1)
    put(ev["anvil_card"][1] + 0.35, sfx.engine([(0, 170), (0.35, 160), (0.8, 126)], 0.8, db=-15) * np.hanning(sfx.n_(0.8)))
    # the tyre
    a, b = S["r1_tyre"]["t0"], S["r1_tyre"]["t1"]; bed(a, b, (138, 146, 155), -20); put(a, rumble(b - a, -8), 0.2)
    for k in range(9):
        put(a + 0.5 + 0.62 * k, sfx.thump(0.35, -9))
    for k in (1, 2, 3):
        put(ev[f"flat{k}"], splat(-4)); put(ev[f"flat{k}"], sfx.thump(0.4, -4)); put(ev[f"flat{k}"], clang(-14, 380))
    put(ev["flat3"] - 0.75, slide_whistle(0.72, True, -19)); freeze("tyre_card", 3)
    # the boost
    a, b = S["r1_boost"]["t0"], S["r1_boost"]["t1"]
    for k in range(9):
        put(ev["code_pop"] + 0.035 * k, sfx.key(-10))
    put(ev["boost"] - 0.10, sfx.shimmer(1.0, -14)); put(ev["boost"], sfx.impact(1.4, db=-3)); put(ev["boost"], rocket(b - ev["boost"] + 0.1, -10), 0.3)
    put(ev["boost"], sfx.engine([(0, 150), (0.5, 260), (3.2, 340)], b - ev["boost"], db=-18), 0.05); put(ev["boost"] + 0.2, slide(1.5, -18), 0.3)
    for k in range(5):
        put(ev["boost"] + 0.62 + 0.42 * k, sfx.whoosh(0.3, False, -13))
    # the ramp: up, up, ting
    a = S["r1_ramp"]["t0"]; bed(a, ev["takeoff"], (160, 168), -14, 1.2); put(ev["takeoff"], boing(-8, 150)); put(ev["takeoff"], rocket(1.6, -7), 0.4)
    put(ev["takeoff"], slide_whistle(ev["gone"] - ev["takeoff"], True, -14)); put(ev["gone"], sfx.beep(2637, 0.5, -11)); put(ev["gone"], sfx.shimmer(0.6, -13))
    # the saucer
    a = S["r1_ufo"]["t0"]; bed(a, ev["lift"] + 0.2, (118, 124), -22); put(a, theremin(ev["zip"] - a, -15)); put(ev["lift"] - 0.3, sfx.beam(ev["sucked"] - ev["lift"] + 0.3, -14), 0.05)
    put(ev["sucked"], sfx.pop(-4)); put(ev["zip"], sfx.whoosh(0.5, True, -6)); put(ev["zip"], sfx.norm(sfx.sweep(500, 3200, 0.35) * sfx.decay(0.35, 0.15), -12))
    # the shark
    a = S["r1_shark"]["t0"]; put(a, gravel(ev["stop"] - a, -9), 0.2); put(a, slide(0.8, -19))
    for k, dt in enumerate((0.0, 0.34, 0.60, 0.78, 0.90)):    # two notes, faster and faster
        put(ev["fin"] + dt, sfx.norm(sfx.engine(41 if k % 2 == 0 else 43.6, 0.22, db=-10) * sfx.decay(0.22, 0.12), -11))
    put(ev["chomp"] - 0.12, gravel(0.5, -8), 0.2); put(ev["chomp"], sfx.impact(1.0, db=-3)); put(ev["chomp"], splat(-5)); put(ev["chomp"] + 0.02, clang(-10, 300)); freeze("shark_card", 1)
    put(ev["shark_card"][1] + 0.62, gravel(0.5, -10), 0.2); put(ev["shark_card"][1] + 0.62, sfx.thump(0.4, -7)); put(ev["shark_card"][1] + 0.74, sfx.pop(-7))
    # the fifteen
    a = S["r1_final"]["t0"]; bed(a, dur, (142, 151, 160), -20); put(a, rumble(dur - a, -13), 0.3); put(ev["list_in"], sfx.thump(0.4, -8))
    for k in range(15):
        put(ev["list_in"] + 0.035 * k, sfx.key(-17))
    put(ev["cta_code"] - 0.1, sfx.whoosh(0.3, True, -15)); put(ev["cta_code"], sfx.pop(-9))
    for k in range(10):
        put(ev["cta_code"] + 0.05 + 0.035 * k, sfx.key(-11))
    put(ev["cta_boost"], sfx.shimmer(0.9, -14)); put(ev["list_out"], sfx.whoosh(0.35, False, -14)); put(ev["stamp"] - 0.5, sfx.riser(0.5, -11))
    put(ev["stamp"], sfx.impact(1.4, db=-2)); put(ev["stamp"] + 0.30, sfx.tap(-8))
    for t in cfg.get("slow", []):                              # time slows down: a falling breath under the action
        put(t, sfx.norm(sfx.sweep(260, 60, 0.7) * sfx.decay(0.7, 0.30), -13)); put(t, sfx.whoosh(0.6, False, -17))
    x = track[:sfx.n_(dur)]; x = np.tanh(x * 1.1) / 1.1
    x = x / max(1.0, np.max(np.abs(x)) / 0.89); k = sfx.n_(0.25); x[-k:] *= np.linspace(1, 0, k)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--clear", action="store_true", help="the slower second cut (pkc_anim.race1_clear)"); a = ap.parse_args()
    global OUT
    cfg = F.CFG
    if a.clear:
        from pkc_anim import race1_clear as C
        cfg = C.build_cfg()[0]; OUT = os.path.join(ROOT, "renders/race1/audio_clear")
    os.makedirs(OUT, exist_ok=True); A.OUT = OUT; tj = os.path.join(OUT, "timing.json")
    if a.no_voice:
        if os.path.exists(tj):
            os.remove(tj)
    else:
        lines, warn = build_vo(cfg)
        with open(tj, "w") as f:
            json.dump({"lines": lines, "warnings": warn}, f, indent=1)
        for w in warn:
            print("WARNING:", w)
    build_music(cfg); build_sfx(cfg); A.mix(cfg, not a.no_voice, "mix.wav")
    print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
