"""Records the commentator of "Race 3: entries open" (method and options: pkc_audio/race2_part1_voice.py).

    .venv/bin/python -I pkc_audio/race3_open_voice.py A B C D E F   # record these groups again
    .venv/bin/python -I pkc_audio/race3_open_voice.py --check       # transcribe the pieces and list their lengths
"""
from __future__ import annotations
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import race2_part1_voice as V1  # noqa: E402
from pkc_audio import vo_gemini  # noqa: E402

with open(os.path.join(ROOT, "config/race3_open.yaml")) as _f:
    V1.V = V = yaml.safe_load(_f)["voice"]
V1.LINES = [ln for ln in V["lines"] if ln["group"] in "ABCDEF"]          # the other pieces come from takes of earlier reels
V1.DIR = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])

if __name__ == "__main__":
    vo_gemini.MODEL = "gemini-3.8-flash-lite-tts"            # same voice and directions; the larger model can hang for hours
    V1.main(sys.argv[1:])
