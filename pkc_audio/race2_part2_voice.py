"""Records the commentator of "Race 2, part 2" (method and options: pkc_audio/race2_part1_voice.py), and the fan in the stands.

    .venv/bin/python -I pkc_audio/race2_part2_voice.py A B C D E FAN   # record these groups again
    .venv/bin/python -I pkc_audio/race2_part2_voice.py --check         # transcribe the pieces and list their lengths
"""
from __future__ import annotations
import os
import sys

import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import race2_part1_voice as V1  # noqa: E402
from pkc_audio import vo_gemini  # noqa: E402

with open(os.path.join(ROOT, "config/race2_part2.yaml")) as _f:
    CFG = yaml.safe_load(_f)
with open(os.path.join(ROOT, CFG["nicknames"])) as _f:
    NICK = {(k if k == "friend" else f"n{k}"): v for k, v in yaml.safe_load(_f).items()}
V1.V = V = CFG["voice"]
V1.LINES = [{**ln, "text": ln["text"].format(**NICK)} for ln in V["lines"] if ln["group"] != "FAN"]
V1.DIR = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])
FAN = [{**ln, "text": ln["text"].format(**NICK)} for ln in V["lines"] if ln["group"] == "FAN"]


def record_fan():
    """The fan has another voice and another character; one request per line."""
    keep = vo_gemini.PROFILE; vo_gemini.PROFILE = V["fan"]["profile"]
    for ln in FAN:
        a, sr = vo_gemini.synth([(ln["text"], ln["note"])], V["fan"]["gemini_voice"]); sf.write(os.path.join(V1.DIR, ln["id"] + ".wav"), V1.cut(a, sr, [ln["text"]])[0], sr)
        print("[voice] fan", ln["id"], f"{len(a) / sr:.1f} s")
    vo_gemini.PROFILE = keep


if __name__ == "__main__":
    vo_gemini.MODEL = "gemini-3.8-flash-lite-tts"            # same voice and directions; the larger model can hang for hours
    os.makedirs(V1.DIR, exist_ok=True); args = sys.argv[1:]
    if "FAN" in args:
        record_fan(); args.remove("FAN")
        V1.LINES = V1.LINES + FAN
    V1.main(args)
