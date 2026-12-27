"""Records the commentator of "Race 3, part 2": one request per group of lines, cut at the pauses that best fit the
length of each line, checked by ear (Gemini transcribes every piece).

    .venv/bin/python -I pkc_audio/race3_jungle_voice.py A B C     # record these groups again
    .venv/bin/python -I pkc_audio/race3_jungle_voice.py --check   # put the re-cut lines together, transcribe all

Pieces go to cache/vo_gemini/<voice>/<take>/ (git-ignored: they say participants' names).
"""
from __future__ import annotations
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import vo_check, vo_gemini  # noqa: E402

with open(os.path.join(ROOT, "config/race3_jungle.yaml")) as _f:
    CFG = yaml.safe_load(_f)
with open(os.path.join(ROOT, CFG["nicknames"])) as _f:
    NICK = {f"n{k}": v for k, v in yaml.safe_load(_f).items()}; NICK["hero"] = NICK[f"n{CFG['hero']}"]
V = CFG["voice"]
LINES = [{**ln, "text": ln["text"].format(**NICK)} for ln in V["lines"]]
DIR = os.path.join(ROOT, "cache/vo_gemini", V["gemini_voice"], V["take"])


def cut(a, sr, texts):
    """The n-1 pauses (0.18 s or more) that share the speech out like the letters of the lines; longer pauses preferred."""
    hop = int(sr * 0.01); env = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
    loud = env > max(env.max() * 0.03, 1e-4); on = np.flatnonzero(loud); a0, a1 = on[0], on[-1] + 1
    gaps, i = [], a0
    while i < a1:
        if not loud[i]:
            j = i
            while not loud[j]:
                j += 1
            if j - i >= 18:
                gaps.append((i, j))
            i = j
        i += 1
    n = len(texts); size = np.array([len(t) + 4 for t in texts], float); speech = np.concatenate([[0], np.cumsum(loud)])
    want = size / size.sum() * loud.sum(); starts = [a0] + [g[1] for g in gaps]; ends = [g[0] for g in gaps] + [a1]
    m = len(starts); best = np.full((n + 1, m + 1), 1e18); back = np.zeros((n + 1, m + 1), int); best[0, 0] = 0
    for k in range(1, n + 1):
        for e in range(k, m + 1):
            for s in range(k - 1, e):
                d = speech[ends[e - 1]] - speech[starts[s]]
                inner = sum(gaps[g][1] - gaps[g][0] for g in range(s, e - 1))              # a long pause inside a line is unlikely
                c = best[k - 1, s] + ((d - want[k - 1]) / (0.35 * want[k - 1])) ** 2 + inner / 25
                if c < best[k, e]:
                    best[k, e], back[k, e] = c, s
    out, e = [], m
    for k in range(n, 0, -1):
        s = back[k, e]; out.append(a[max(starts[s] * hop - int(.01 * sr), 0):ends[e - 1] * hop + int(.10 * sr)]); e = s
    return out[::-1]


def record(group):
    lines = [ln for ln in LINES if ln["group"] == group]; path = os.path.join(DIR, f"take_{group}.wav")
    a, sr = vo_gemini.synth([(ln["text"], ln["note"]) for ln in lines], V["gemini_voice"]); sf.write(path, a, sr)
    for ln, p in zip(lines, cut(a, sr, [x["text"] for x in lines])):
        sf.write(os.path.join(DIR, ln["id"] + ".wav"), p, sr)
    return f"{group}: {len(lines)} pieces, {len(a) / sr:.1f} s"


def recut():
    """config `recut`: a line made of parts of other pieces, .05 s apart -> <name>.wav"""
    for name, parts in V.get("recut", {}).items():
        x = []
        for f, a, b in parts:
            y, sr = sf.read(os.path.join(DIR, f + ".wav")); y = y[int(a * sr):int(b * sr)].copy(); k = int(.01 * sr); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); x += [y, np.zeros(int(.05 * sr))]
        sf.write(os.path.join(DIR, name + ".wav"), np.concatenate(x[:-1]), sr)


def check(only=None):
    lines = [ln for ln in LINES if not only or ln["group"] in only]
    clips = [(ln["id"], *sf.read(os.path.join(DIR, ln.get("file", ln["id"]) + ".wav"), dtype="float32")) for ln in lines]
    res = {r["clip"]: r for r in vo_check.transcribe(clips)}
    for k, (ln, (_, a, sr)) in enumerate(zip(lines, clips)):
        r = res.get(k + 1) or {"heard": "?"}
        print(f"{ln['id']:4s} {len(a) / sr:5.2f} s  {ln['text']!r}  heard {r['heard']!r}{'  (start cut)' if r.get('start_cut') else ''}")


def main(argv):
    os.makedirs(DIR, exist_ok=True); vo_gemini.PROFILE = V["profile"]; vo_gemini.MODEL = "gemini-3.8-flash-tts"      # the lite model hung on 2026-12-26
    groups = [g for g in argv if not g.startswith("-")]
    if groups:
        vo_gemini.client()
        with ThreadPoolExecutor(4) as ex:
            for line in ex.map(record, groups):
                print("[voice]", line)
    recut()
    if "--nocheck" not in argv:
        check(groups)


if __name__ == "__main__":
    main(sys.argv[1:])
