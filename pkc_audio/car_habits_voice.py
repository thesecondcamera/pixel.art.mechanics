"""Voice of "4 things your car hates": records groups with Gemini, cuts them, and times every word with Whisper (offline).

    .venv/bin/python -I pkc_audio/car_habits_voice.py A B C   # record these groups, then time the words
    .venv/bin/python -I pkc_audio/car_habits_voice.py         # only time the words -> words.json
"""
from __future__ import annotations
import json
import os
import sys

import numpy as np
import soundfile as sf
import yaml
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import vo_gemini  # noqa: E402

REEL = os.environ.get("PKC_REEL", "car_habits")                                                         # another reel with the same tools
with open(os.path.join(ROOT, f"config/{REEL}.yaml")) as _f:
    V = yaml.safe_load(_f)["voice"]
DIR = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])


def record(group):
    """group: a letter, or ALL for the whole script in one request."""
    lines = [ln for ln in V["lines"] if group in ("ALL", ln["group"])]
    a, sr = vo_gemini.synth([(ln["text"], ln["note"]) for ln in lines], V["gemini_voice"], retries=4)
    sf.write(os.path.join(DIR, f"take_{group}.wav"), a, sr); parts, gaps = vo_gemini.split(a, sr, len(lines), .09)
    for ln, p in zip(lines, parts):
        sf.write(os.path.join(DIR, ln["id"] + ".wav"), p, sr)
    print(f"[voice] {group}: {len(a) / sr:.1f} s, pauses {[round(g, 2) for g in gaps]}", flush=True)


def main(groups):
    os.makedirs(DIR, exist_ok=True); vo_gemini.PROFILE = V["profile"]
    for g in groups:
        record(g)
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8"); out = {}
    for ln in V["lines"]:
        a, sr = sf.read(os.path.join(DIR, ln["id"] + ".wav"), dtype="float32")
        a = np.concatenate([np.zeros(sr // 5, "f"), a, np.zeros(sr // 2, "f")])                             # room around it, no prompt: Whisper then writes what it hears
        seg, _ = m.transcribe(resample_poly(a, 2, 3) if sr == 24000 else a, word_timestamps=True, condition_on_previous_text=False)
        w = [(x.word.strip(), round(max(float(x.start) - .2, 0), 2), round(float(x.end) - .2, 2)) for s in seg for x in s.words]
        out[ln["id"]] = {"dur": round(len(a) / sr - .7, 3), "words": w}
        print(f"{ln['id']} {len(a) / sr - .7:5.2f} s {len(ln['text'].split())}/{len(w)}  {' '.join(x[0] for x in w)}")
    with open(os.path.join(DIR, "words.json"), "w") as f:
        json.dump(out, f, indent=0)
    print("total", round(sum(v["dur"] for v in out.values()), 1))


if __name__ == "__main__":
    main(sys.argv[1:])
