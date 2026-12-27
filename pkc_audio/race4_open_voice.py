"""Records the voice of "Race 4: entries open": one request per group of lines, cut at the longest pauses, checked by Gemini.

    .venv/bin/python -I pkc_audio/race4_open_voice.py A B     # record these groups again
    .venv/bin/python -I pkc_audio/race4_open_voice.py         # only transcribe what is there
"""
from __future__ import annotations
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import vo_check, vo_gemini  # noqa: E402

with open(os.path.join(ROOT, "config/race4_open.yaml")) as _f:
    V = yaml.safe_load(_f)["voice"]
DIR = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])


def record(group):
    lines = [ln for ln in V["lines"] if ln["group"] == group]
    a, sr = vo_gemini.synth([(ln["text"], ln["note"]) for ln in lines], V["gemini_voice"]); sf.write(os.path.join(DIR, f"take_{group}.wav"), a, sr)
    parts, gaps = vo_gemini.split(a, sr, len(lines))
    for ln, p in zip(lines, parts):
        sf.write(os.path.join(DIR, ln["id"] + ".wav"), p, sr)
    return f"{group}: {len(lines)} pieces, {len(a) / sr:.1f} s, pauses {[round(g, 2) for g in gaps]}"


def main(groups):
    os.makedirs(DIR, exist_ok=True); vo_gemini.PROFILE = V["profile"]; vo_gemini.client()
    with ThreadPoolExecutor(4) as ex:
        for line in ex.map(record, groups):
            print("[voice]", line, flush=True)
    lines = [ln for ln in V["lines"] if not groups or ln["group"] in groups]
    clips = [(ln["id"], *sf.read(os.path.join(DIR, ln["id"] + ".wav"), dtype="float32")) for ln in lines]
    heard = {r["clip"]: r["heard"] for r in vo_check.transcribe(clips)}
    for k, (ln, (_, a, sr)) in enumerate(zip(lines, clips)):
        print(f"{ln['id']:3s} {len(a) / sr:5.2f} s  {ln['text']!r}  heard {heard.get(k + 1)!r}")


if __name__ == "__main__":
    main(sys.argv[1:])
