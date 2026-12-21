"""Trailer audio from config/trailer.yaml: voice-over lines placed on the timeline, music edit, mix.

    .venv/bin/python -I pkc_audio/trailer_audio.py

Outputs renders/trailer/audio/: lines/Lxx.wav (raw TTS), vo.wav (processed, -16 LUFS), music.wav (edit),
trailer_mix.wav (48 kHz stereo, -14 LUFS, true peak -1 dB) + trailer_mix.mp3, timing.json (line ends,
overlap warnings). Procedural sound effects come from pkc_audio/sfx.py (sfx.wav), mixed in here.
"""
from __future__ import annotations
import json
import os
import subprocess
import tempfile
import sys

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402

OUT = os.path.join(ROOT, "renders/trailer/audio")
SR = 24000                                                   # both voices (Gemini and the local one) speak at 24 kHz
VO_CHAIN = ("highpass=f=90,equalizer=f=180:t=q:w=1.0:g=3,equalizer=f=3200:t=q:w=1.2:g=4,"
            "acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=4,"
            "asoftclip=type=tanh:threshold=0.9,aecho=0.8:0.5:38:0.12")


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def loudnorm_2pass(src, dst, I=-16.0, TP=-1.5, LRA=11.0, extra=""):
    """Two-pass EBU R128 normalisation (linear gain: no pumping across the silences between lines)."""
    pre = f"{extra}," if extra else ""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af",
                        f"{pre}loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    ff("-i", src, "-af",
       f"{pre}loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
       f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:"
       f"linear=true", "-ar", "48000", dst)
    return js


def stretch(a, tempo):
    """Pitch-preserving tempo change (rubberband) for small trims of a directed take; 1.0 = untouched."""
    if abs(tempo - 1.0) < 1e-3:
        return a
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.wav"), os.path.join(d, "out.wav")
        sf.write(src, a, SR)
        ff("-i", src, "-af", f"rubberband=tempo={tempo}:pitch=1:transients=crisp:formant=preserved:pitchq=quality",
           "-ar", str(SR), dst)
        return sf.read(dst, dtype="float32")[0]


def build_vo(cfg):
    v = cfg["voice"]
    os.makedirs(os.path.join(OUT, "lines"), exist_ok=True)
    dur = cfg["duration"]
    track = np.zeros(int((dur + 1.0) * SR), dtype=np.float32)
    timing, warnings = [], []
    gem = None
    if v.get("engine") == "gemini":               # directed takes, cached (see pkc_audio/vo_gemini.py)
        from pkc_audio import vo_gemini
        gem = vo_gemini.script(cfg, v["gemini_voice"])
    pieces = []                                   # every synthesised piece, in timeline order
    for ln in v["lines"]:
        parts = ln.get("parts") or [{"t": ln["t"], "text": ln["text"], "speed": ln.get("speed", 1.0),
                                     "tempo": ln.get("tempo", 1.0)}]
        line_parts = []
        for k, p in enumerate(parts):
            text = p["text"].format(opening_word=v.get("opening_word", "racer"))
            pid = ln["id"] if len(parts) == 1 else f"{ln['id']}{'abcdefgh'[k]}"
            if gem is not None:
                a = stretch(gem[pid].astype(np.float32), p.get("tempo", 1.0))
            else:
                from pkc_audio.vo_kokoro import say            # optional local voice, not installed everywhere
                a = say(text, v["voice"], p.get("speed", ln.get("speed", 1.0))).astype(np.float32)
            sf.write(os.path.join(OUT, "lines", f"{pid}.wav"), a, SR)
            i0 = int(round(p["t"] * SR))
            track[i0:i0 + len(a)] += a[:len(track) - i0]
            line_parts.append({"id": pid, "text": text, "t0": p["t"], "t1": round(p["t"] + len(a) / SR, 3)})
        pieces += line_parts
        timing.append({"id": ln["id"], "text": " ".join(x["text"] for x in line_parts),
                       "t0": line_parts[0]["t0"], "t1": line_parts[-1]["t1"],
                       "parts": line_parts if len(line_parts) > 1 else []})
    # each piece carries ~0.1 s of silent tail: warn when speech of one piece runs into the next
    for a, b in zip(pieces, pieces[1:]):
        if a["t1"] - 0.10 > b["t0"] - 0.05:
            warnings.append(f"{a['id']} ends at {a['t1']} but {b['id']} starts at {b['t0']}")
    if timing[-1]["t1"] > dur - 0.3:
        warnings.append(f"last line ends at {timing[-1]['t1']} (duration {dur})")
    raw = os.path.join(OUT, "vo_raw.wav")
    sf.write(raw, track[:int(dur * SR)], SR)
    loudnorm_2pass(raw, os.path.join(OUT, "vo.wav"), I=-16.0, TP=-1.5, extra=VO_CHAIN)
    return timing, warnings


def build_music(cfg):
    m = cfg["music"]; dur = cfg["duration"]
    a, b = m["muffle"]; f0, f1 = m["fade_out"]
    af = (f"volume={m['gain_db']}dB,"
          f"lowpass=f=520:enable='between(t,{a},{b})',volume=0.75:enable='between(t,{a},{b})',"
          f"afade=t=out:st={f0}:d={f1 - f0}")
    ff("-ss", str(m["start"]), "-t", str(dur), "-i", os.path.join(ROOT, m["file"]), "-af", af,
       "-ar", "48000", "-ac", "2", os.path.join(OUT, "music.wav"))
    # wind bed under the muffled bars ("this track is empty")
    wd = b - a + 0.8
    ff("-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.25:duration={wd}:sample_rate=48000",
       "-af", f"bandpass=f=700:width_type=o:w=2.2,tremolo=f=0.35:d=0.6,afade=t=in:d=0.5,afade=t=out:st={wd - 0.9}:d=0.9,"
       f"adelay={int(a * 1000)}|{int(a * 1000)},apad,atrim=0:{dur}", "-ac", "2", os.path.join(OUT, "wind.wav"))


def mix(cfg):
    dur = cfg["duration"]
    fc = ("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[m];"
          "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,apad[v];[v]asplit=2[v1][v2];"
          "[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.6[w];"
          "[3:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.85,apad[x];"
          "[m][v1]sidechaincompress=threshold=0.035:ratio=6:attack=12:release=320[md];"
          f"[md][v2][w][x]amix=inputs=4:duration=first:normalize=0,alimiter=limit=0.6:attack=2:release=60:level=false,"
          f"atrim=0:{dur}[out]")
    pre = os.path.join(OUT, "mix_pre.wav")
    ff("-i", os.path.join(OUT, "music.wav"), "-i", os.path.join(OUT, "vo.wav"), "-i", os.path.join(OUT, "wind.wav"),
       "-i", os.path.join(OUT, "sfx.wav"), "-filter_complex", fc, "-map", "[out]", pre)
    js = loudnorm_2pass(pre, os.path.join(OUT, "trailer_mix.wav"), I=-14.0, TP=-1.0, LRA=11.0)
    ff("-i", os.path.join(OUT, "trailer_mix.wav"), "-codec:a", "libmp3lame", "-b:a", "256k",
       os.path.join(OUT, "trailer_mix.mp3"))
    return js


def main():
    with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
        cfg = yaml.safe_load(f)
    os.makedirs(OUT, exist_ok=True)
    timing, warnings = build_vo(cfg)
    build_music(cfg)
    sfx.main()
    loud = mix(cfg)
    with open(os.path.join(OUT, "timing.json"), "w") as f:
        json.dump({"lines": timing, "warnings": warnings, "mix_input_loudness": loud}, f, indent=1)
    for t in timing:
        for p in (t["parts"] or [t]):
            print(f"{p['id']:4s} {p['t0']:6.2f} -> {p['t1']:6.2f}  {p['text']}")
    for w in warnings:
        print("WARNING:", w)


if __name__ == "__main__":
    main()
