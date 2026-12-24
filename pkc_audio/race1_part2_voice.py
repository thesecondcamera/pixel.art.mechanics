"""Records the commentator of "Race 1, part 2": one request per group of lines, cut at the pauses, checked by ear
(Gemini transcribes every piece).

    .venv/bin/python -I pkc_audio/race1_part2_voice.py A B C D     # record these groups again
    .venv/bin/python -I pkc_audio/race1_part2_voice.py --check     # transcribe the pieces and list their lengths

Pieces go to cache/vo_gemini/<voice>/<take>/ (git-ignored: they say participants' names).
"""
from __future__ import annotations
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim.race1_part2 import load_cfg  # noqa: E402
from pkc_audio import vo_check, vo_gemini  # noqa: E402

CFG = load_cfg()
V = CFG["voice"]
DIR = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])


def record(group):
    lines = [ln for ln in V["lines"] if ln["group"] == group]
    a, sr = vo_gemini.synth([(ln["text"], ln["note"]) for ln in lines], V["gemini_voice"])
    sf.write(os.path.join(DIR, f"take_{group}.wav"), a, sr)
    parts, gaps = vo_gemini.split(a, sr, len(lines))
    for ln, p in zip(lines, parts):
        sf.write(os.path.join(DIR, ln["id"] + ".wav"), p, sr)
    return f"{group}: {len(parts)} pieces, shortest pause between two {min(gaps, default=0):.2f} s"


def check():
    clips = [(ln["id"], *sf.read(os.path.join(DIR, ln["id"] + ".wav"), dtype="float32")) for ln in V["lines"]]
    res = sorted(vo_check.transcribe(clips), key=lambda r: r["clip"])
    for ln, (_, a, sr), r in zip(V["lines"], clips, res):
        same = vo_check.words(r["heard"]) == vo_check.words(ln["text"]) and not r.get("start_cut")
        print(f"{'ok ' if same else '?? '} {ln['id']:4s} {len(a) / sr:5.2f} s  {ln['text']!r}  heard {r['heard']!r}{'  (start cut)' if r.get('start_cut') else ''}")


def main(argv):
    os.makedirs(DIR, exist_ok=True)
    vo_gemini.PROFILE = V["profile"]
    groups = [g for g in argv if not g.startswith("-")]
    if groups:
        vo_gemini.client()
        with ThreadPoolExecutor(4) as ex:
            for line in ex.map(record, groups):
                print("[voice]", line)
    check()


if __name__ == "__main__":
    main(sys.argv[1:])
