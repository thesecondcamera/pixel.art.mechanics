"""Records the voice of the three driver wanted reels in one request (the free tier gives ten a day per model), cuts it at the longest
pauses and has it transcribed.    PKC_TTS=gemini-3.8-flash-lite-tts python -I pkc_audio/neon_s_bend_voice.py [check]"""
from __future__ import annotations
import os
import sys

import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import vo_check, vo_gemini  # noqa: E402

with open(os.path.join(ROOT, "config/driver_wanted.yaml")) as f:
    V = yaml.safe_load(f)["voice"]
D = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])


def main(check):
    os.makedirs(D, exist_ok=True); vo_gemini.PROFILE = V["profile"]; vo_gemini.MODEL = os.environ.get("PKC_TTS", vo_gemini.MODEL); L = V["lines"]
    if not check:
        a, sr = vo_gemini.synth([(x["text"], x["note"]) for x in L], V["gemini_voice"], 1); sf.write(os.path.join(D, "take.wav"), a, sr)
        parts, gaps = vo_gemini.split(a, sr, len(L)); print("pauses", [round(g, 2) for g in gaps])
        for x, p in zip(L, parts):
            sf.write(os.path.join(D, x["id"] + ".wav"), p, sr)
    clips = [(x["id"], *sf.read(os.path.join(D, x["id"] + ".wav"), dtype="float32")) for x in L]
    for x, (_, a, sr), r in zip(L, clips, sorted(vo_check.transcribe(clips), key=lambda r: r["clip"])):
        print(f"{x['id']} {len(a) / sr:5.2f} s {'ok ' if vo_check.words(r['heard']) == vo_check.words(x['text']) else 'BAD'} {r['heard']!r}")


main("check" in sys.argv[1:])
