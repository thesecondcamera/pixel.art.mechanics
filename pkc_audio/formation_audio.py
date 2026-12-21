"""Audio of the "Formation lap" reel: music edit on matching beats, directed Gemini takes, sound effects, mix.

    .venv/bin/python -I pkc_audio/formation_audio.py              # everything -> renders/formation/audio/mix_cut2.wav
    .venv/bin/python -I pkc_audio/formation_audio.py --no-voice   # music + effects only (no Gemini key needed)
    .venv/bin/python -I pkc_audio/formation_audio.py --check      # transcribe the takes and compare with the script

Every line of the script has `max`, the seconds it may last; a take that runs over is sped up (pitch kept, at
most 15 %), anything longer is reported. Takes are cached in cache/vo_gemini/<voice>/fl_*/ (git-ignored: they
say participants' names).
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
from pkc_anim import formation as F  # noqa: E402
from pkc_audio import sfx, vo_gemini  # noqa: E402
from pkc_audio.trailer_audio import VO_CHAIN, ff, loudnorm_2pass, stretch  # noqa: E402

OUT = os.path.join(ROOT, "renders/formation/audio")
SR = 48000
MAX_TEMPO = 1.15


# ------------------------------------------------------------------------------------------- voice
def takes(cfg):
    v = cfg["voice"]
    vo_gemini.PROFILE = v["profile"]                       # the commentator, not the trailer announcer
    return vo_gemini.take(cfg, v["gemini_voice"], tag="fl_script", notes={ln["id"]: ln["note"] for ln in v["lines"]})


def build_vo(cfg):
    got, sr = takes(cfg), vo_gemini.SR
    track = np.zeros(int((cfg["duration"] + 1) * sr), np.float32)
    lines, warn = [], []
    for ln in cfg["voice"]["lines"]:
        a = got[ln["id"]].astype(np.float32)
        d = len(a) / sr - 0.10                              # the pieces carry 0.1 s of tail
        tempo = min(max(1.0, d / ln["max"]), MAX_TEMPO)
        if d / tempo > ln["max"] + 0.02:
            warn.append(f"{ln['id']} lasts {d / tempo:.2f} s, it has {ln['max']:.2f}")
        a = stretch(a, tempo)
        i = int(ln["t"] * sr); a = a[:len(track) - i]
        track[i:i + len(a)] += a
        lines.append({"id": ln["id"], "t0": ln["t"], "t1": round(ln["t"] + len(a) / sr - 0.10, 3), "tempo": round(tempo, 3), "text": ln["text"]})
    raw = os.path.join(OUT, "vo_raw.wav")
    sf.write(raw, track[:int(cfg["duration"] * sr)], sr)
    loudnorm_2pass(raw, os.path.join(OUT, "vo.wav"), I=-16.0, TP=-1.5, extra=VO_CHAIN)
    return lines, warn


# ------------------------------------------------------------------------------------------- music
def build_music(cfg):
    m = cfg["music"]; xf = m["crossfade"]
    src = os.path.join(OUT, "track.wav")
    ff("-i", os.path.join(ROOT, m["file"]), "-ar", str(SR), "-ac", "2", src)
    y, _ = sf.read(src, dtype="float32")
    n = int(cfg["duration"] * SR); out = np.zeros((n + SR, 2), np.float32); pos = 0; h = int(xf * SR / 2)
    for k, (a, b) in enumerate(m["segments"]):
        first, last = k == 0, k == len(m["segments"]) - 1
        i0, i1 = int(a * SR) - (0 if first else h), int(b * SR) + (0 if last else h)
        s = y[i0:i1].copy()
        if not first:
            s[:2 * h] *= np.sin(np.linspace(0, np.pi / 2, 2 * h))[:, None]
        if not last:
            s[-2 * h:] *= np.cos(np.linspace(0, np.pi / 2, 2 * h))[:, None]
        p = pos - (0 if first else h)
        out[p:p + len(s)] += s[:len(out) - p]
        pos += int(b * SR) - int(a * SR)
    out[:240] *= np.linspace(0, 1, 240)[:, None]
    sf.write(os.path.join(OUT, "music.wav"), out[:n] * 10 ** (m["gain_db"] / 20), SR)


# ----------------------------------------------------------------------------------------- effects
def slide(d, db=-14):
    """Tyres sliding: the trailer's screech, falling as the kart slows."""
    t = sfx.tt(d); u = t / d
    f = 1500 - 650 * u + 90 * np.sin(2 * np.pi * 9 * t)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = (0.55 * sfx.band(sfx.noise(d), 900, 3600) * (0.5 + 0.5 * tone) + 0.35 * tone) * (1 - u) ** 0.7
    return sfx.norm(x * np.minimum(t / 0.02, 1), db)


def clang(db=-10, f=620, d=0.7):
    """Struck metal: a few inharmonic partials."""
    t = sfx.tt(d)
    x = sum(np.sin(2 * np.pi * f * r * t) * np.exp(-t / (0.22 / r ** 0.6)) for r in (1, 1.51, 2.27, 3.11, 4.3))
    return sfx.norm(x + 0.6 * sfx.band(sfx.noise(d), lo=2500) * np.exp(-t / 0.01), db)


def crash(d=1.3, db=-4):
    x = sfx.band(sfx.noise(d), 90, 7000) * sfx.decay(d, 0.16)
    y = np.zeros(sfx.n_(d))
    for _ in range(14):                                          # debris
        i = sfx.n_(sfx.RNG.uniform(0.03, 0.8)); c = clang(-18 - 12 * i / len(y), sfx.RNG.uniform(400, 1800), 0.25)
        y[i:i + len(c)] += c[:len(y) - i]
    return sfx.norm(sfx.norm(x, -3) + 1.6 * y + sfx.norm(sfx.thump(d), -4), db)


def boing(db=-10, f0=190, d=0.55):
    t = sfx.tt(d)
    f = f0 * (1 + 0.9 * t / d) * (1 + 0.16 * np.sin(2 * np.pi * 17 * t) * np.exp(-t / 0.25))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return sfx.norm(x * np.exp(-t / 0.20) * np.minimum(t / 0.004, 1), db)


def splat(db=-9):
    d = 0.28
    return sfx.norm(sfx.band(sfx.noise(d), 250, 1800) * sfx.decay(d, 0.05) + 0.8 * sfx.sweep(420, 90, d) * sfx.decay(d, 0.06), db)


def slide_whistle(d, up=True, db=-15):
    t = sfx.tt(d); u = t / d if up else 1 - t / d
    f = 520 + 980 * u ** 1.3 + 14 * np.sin(2 * np.pi * 6 * t)
    return sfx.norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(t / 0.03, 1) * np.minimum((d - t) / 0.05, 1), db)


def gravel(d, db=-11):
    t = sfx.tt(d)
    grains = (sfx.RNG.random(len(t)) < 0.006).astype(float) * sfx.RNG.uniform(0.3, 1, len(t))
    x = sfx.band(np.convolve(grains, np.exp(-np.arange(160) / 30), "same") * sfx.noise(d), 500, 6500) + 0.25 * sfx.band(sfx.noise(d), 80, 500)
    return sfx.norm(x * np.minimum(t / 0.05, 1), db)


def birds(d, db=-24):
    """Two chirps in the silence."""
    out = np.zeros(sfx.n_(d))
    for t0 in (0.12, 0.24, 0.52):
        c = sfx.sweep(3300, 4500, 0.07) * np.hanning(sfx.n_(0.07)); i = sfx.n_(t0); out[i:i + len(c)] += c
    return sfx.norm(out, db)


def rocket(d, db=-7):
    t = sfx.tt(d)
    x = sfx.band(sfx.noise(d), 60, 1400) + 0.6 * sfx.band(sfx.noise(d), 1400, 7000) * np.exp(-t / 0.6)
    return sfx.norm(x * np.minimum(t / 0.02, 1) * np.exp(-t / 1.6) + 0.5 * sfx.sweep(80, 210, d) * np.exp(-t / 1.0), db)


def build_sfx(cfg, cut=2):
    ev, dur = cfg["events"], cfg["duration"]
    S = F.SHOT; track = np.zeros(sfx.n_(dur + 2))

    def put(t, x, fade=0.0):
        x = x.copy()
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(name, f=(120, 128), db=-19, a=None, b=None):
        a = S[name]["t0"] if a is None else a; b = S[name]["t1"] if b is None else b; d = b - a
        put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * 1.07), (d, x * 0.98)], d, db=-14) for x in f), db), 0.05)

    def freeze(key):                                                 # the world stops: a camera-shutter tick and a low hit
        put(ev[key][0], sfx.tap(-7)); put(ev[key][0] + 0.03, sfx.thump(0.4, -9))
        put(ev[key][1] - 0.06, sfx.whoosh(0.22, True, -15))

    # hook
    a0 = 0.0
    if cut == 2:                                                      # cold open: under the voice, so short and low
        c1, c2 = cfg["cut2"]["cold_open"]; a0 = c2["t1"]
        put(c1["t0"], crash(0.8, -9), 0.3); put(c2["t0"], sfx.whoosh(0.30, False, -12)); put(c2["t0"], slide_whistle(0.36, False, -17)); put(a0, sfx.tap(-9))
        for c in cfg["cut2"]["behind_phones"]:
            put(c["t0"], sfx.engine([(0, 126), (1.2, 138), (2.4, 122)], c["t1"] - c["t0"], db=-27), 0.2)
    bed("fl_hook", (128, 137), -15, a=a0, b=ev["hit"]); put(ev["hit"] - 0.5, slide(0.5, -19))
    put(ev["hit"], crash(1.0, -4)); put(ev["hit"], sfx.impact(1.2, db=-3)); put(ev["hit"] + 0.05, slide(1.0, -17), 0.2)
    freeze("hook_card"); put(ev["land"], sfx.thump(db=-3)); put(ev["land"], clang(-13, 480)); put(ev["land"] + 0.02, slide(0.33, -15))
    # drone through the pack: one pass per kart
    bed("fl_fpv", (112, 121), -21); bed("fl_chase", (126, 133, 141), -18)
    for pid, gap, _ in F.FPV:
        t = S["fl_fpv"]["t0"] + gap / 16.5
        if t < S["fl_fpv"]["t1"]:
            put(t - 0.22, sfx.engine([(0, 205), (0.20, 200), (0.30, 150), (0.5, 146)], 0.5, db=-15) * np.hanning(sfx.n_(0.5)))
            put(t - 0.18, sfx.whoosh(0.36, False, -17))
    for k in range(5):
        put(S["fl_chase"]["t0"] + k * 0.5 / 1.35, sfx.thump(0.25, -15))
    # wheel
    bed("fl_wheel", (118, 126), -20); put(S["fl_wheel"]["t0"] + 0.25, clang(-17, 900, 0.3)); put(S["fl_wheel"]["t0"] + 0.50, clang(-15, 980, 0.3))
    put(ev["wheel_off"], sfx.pop(-5)); put(ev["wheel_off"], clang(-10, 700)); freeze("wheel_card")
    for k, dt in enumerate((0.0, 0.24, 0.43, 0.58)):
        put(ev["wheel_card"][1] + 0.1 + dt, boing(-16 - 2 * k, 240 + 30 * k, 0.3))
    put(ev["wheel_card"][1] + 0.1, sfx.norm(sfx.band(sfx.noise(2.0), 900, 5000), -25), 0.8)
    put(ev["wheel_leads"], sfx.beep(988, 0.09, -14)); put(ev["wheel_leads"] + 0.10, sfx.beep(1319, 0.2, -13))
    # banana
    bed("fl_banana", (122, 130), -20, b=ev["slip"]); put(ev["throw"], slide_whistle(0.62, False, -16)); put(ev["throw"] + 0.70, splat(-14))
    put(ev["slip"], boing(-7, 170)); put(ev["slip"], slide(1.6, -12), 0.4); freeze("banana_card")
    # gravel
    bed("fl_gravel", (124, 131), -19, b=ev["gravel_in"]); put(ev["gravel_in"], sfx.thump(0.3, -8)); put(ev["gravel_in"], gravel(ev["tyres"] - ev["gravel_in"], -9))
    put(ev["tyres"], crash(1.2, -3)); put(ev["tyres"], sfx.impact(1.0, db=-5)); freeze("gravel_card")
    for k in range(4):
        put(ev["gravel_card"][1] + 0.08 + 0.09 * k, boing(-17 - k, 120 + 25 * k, 0.25))
    # fly
    bed("fl_fly", (120, 127), -20, b=ev["calm"][0] - 0.05); put(ev["takeoff"], boing(-9, 150)); put(ev["takeoff"], slide_whistle(0.77, True, -17)); freeze("fly_card")
    put(ev["fly_card"][1], slide_whistle(ev["fly_land"] - ev["fly_card"][1], False, -17)); put(ev["fly_land"], sfx.thump(db=-3)); put(ev["fly_land"], clang(-14, 520))
    # calm
    a, b = ev["calm"]; put(a, sfx.engine(64, b - a, db=-25), 0.05); put(a, birds(b - a))
    # phones
    for pre, clicks, keys in (("phone", ("click_field", "click_post"), "type_keys"), ("phone2", ("click2_post",), "type2_keys")):
        put(ev[f"{pre}_in"], sfx.whoosh(0.35, True, -15)); put(ev[f"{pre}_out"], sfx.whoosh(0.4, False, -15))
        for k in clicks:
            put(ev[k], sfx.tap(-9))
        for tk in ev[keys]:
            put(tk, sfx.key(-10))
    put(ev["click_post"] + 0.03, sfx.pop(-10)); put(ev["click2_post"] + 0.03, sfx.pop(-10))
    put(ev["phone_out"], sfx.beam(ev["kart_land"] - ev["phone_out"], db=-17), 0.05); put(ev["kart_drop"], sfx.fall(0.6))
    put(ev["kart_land"], sfx.thump(db=-3)); put(ev["kart_land"], sfx.impact(1.0, 80, 40, db=-7)); put(ev["banana_bonk"], boing(-9, 300, 0.4)); put(ev["banana_bonk"], splat(-12))
    # code ticket: slot machine, then the ding
    put(ev["code_in"], sfx.whoosh(0.3, True, -14))
    for k in range(9):
        put(ev["code_in"] + 0.15 + 0.065 * k, sfx.beep(700 + 60 * k, 0.03, -20))
    put(ev["code_reveal"], sfx.shimmer(1.2, -13)); put(ev["code_reveal"], sfx.beep(1568, 0.25, -15))
    # boost
    bed("fl_boost", (130, 138), -18, b=ev["boost"]); put(ev["boost"] - 0.6, sfx.riser(0.6, -10)); put(ev["boost"], sfx.impact(1.4, db=-3))
    put(ev["boost"], rocket(S["fl_boost"]["t1"] - ev["boost"] + 0.2), 0.3)
    put(ev["boost"], sfx.engine([(0, 150), (0.5, 260), (1.9, 330)], S["fl_boost"]["t1"] - ev["boost"], db=-13), 0.05)
    for k in range(5):
        put(ev["boost"] + 0.42 + 0.27 * k, sfx.whoosh(0.3, False, -14))
    # report: a tick per row, the wheel rolls in and falls over like a coin
    put(ev["report_in"], sfx.thump(0.4, -8))
    for k in range(14):
        put(ev["report_in"] + 0.06 * k, sfx.key(-17))
    f = ev["wheel_falls"]; put(S["fl_final"]["t0"] + 0.3, sfx.norm(sfx.band(sfx.noise(f - S["fl_final"]["t0"]), 600, 3000), -29), 0.3)
    put(f + 0.42, sfx.thump(0.3, -10))
    for k, dt in enumerate((0.57, 0.68, 0.76, 0.82)):
        put(f + dt, sfx.thump(0.2, -15 - 2 * k))
    x = track[:sfx.n_(dur)]
    x = x / max(1.0, np.max(np.abs(x)) / 0.89)
    sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def mix(cfg, voice, name="mix.wav"):
    dur = cfg["duration"]
    st = "aformat=sample_rates=48000:channel_layouts=stereo"
    ins = ["-i", os.path.join(OUT, "music.wav"), "-i", os.path.join(OUT, "sfx.wav")]
    if voice:
        ins += ["-i", os.path.join(OUT, "vo.wav")]
        fc = (f"[2:a]{st},apad,asplit=3[v1][v2][v3];[0:a]{st}[m];[1:a]{st},volume=1.1[x];"
              "[m][v1]sidechaincompress=threshold=0.035:ratio=6:attack=12:release=260[md];"
              "[x][v3]sidechaincompress=threshold=0.05:ratio=2.5:attack=8:release=160[xd];[md][v2][xd]amix=inputs=3")
    else:
        fc = f"[0:a]{st}[m];[1:a]{st},volume=1.1[x];[m][x]amix=inputs=2"
    fc += f":duration=first:normalize=0,alimiter=limit=0.6:attack=2:release=60:level=false,atrim=0:{dur}[out]"
    pre = os.path.join(OUT, "mix_pre.wav")
    ff(*ins, "-filter_complex", fc, "-map", "[out]", pre)
    loudnorm_2pass(pre, os.path.join(OUT, name), I=-14.0, TP=-1.0, LRA=11.0)


def check(cfg):
    from pkc_audio import vo_check
    got = takes(cfg); lines = cfg["voice"]["lines"]
    res = vo_check.transcribe([(ln["id"], got[ln["id"]], vo_gemini.SR) for ln in lines])
    bad = 0
    for ln, r in zip(lines, sorted(res, key=lambda x: x["clip"])):
        ok = vo_check.words(r["heard"].replace("14", "fourteen").replace("9", "nine")) == vo_check.words(ln["text"]) and not r.get("start_cut"); bad += not ok
        print("ok " if ok else "BAD", ln["id"], repr(ln["text"]), "heard:", repr(r["heard"]))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cut", type=int, default=2, choices=(1, 2), help="see pkc_trailer/formation.py")
    a = ap.parse_args()
    cfg = F.CFG; os.makedirs(OUT, exist_ok=True)
    if a.check:
        return 1 if check(cfg) else 0
    tj = os.path.join(OUT, "timing.json")
    if a.no_voice:
        if os.path.exists(tj):
            os.remove(tj)
    else:
        lines, warn = build_vo(cfg)
        with open(tj, "w") as f:
            json.dump({"lines": lines, "warnings": warn}, f, indent=1)
        for ln in lines:
            print(f"{ln['id']:6s} {ln['t0']:6.2f} -> {ln['t1']:6.2f} x{ln['tempo']}  {ln['text']}")
        for w in warn:
            print("WARNING:", w)
    name = f"mix_cut{a.cut}.wav"
    build_music(cfg); build_sfx(cfg, a.cut); mix(cfg, not a.no_voice, name)
    print("[audio] wrote", os.path.join(OUT, name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
