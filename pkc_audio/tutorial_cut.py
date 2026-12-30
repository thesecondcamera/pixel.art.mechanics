"""Joins the takes of the tutorial, shortens the silences and lays every word on the clock -> voice.wav, clock.json.
The words come from Whisper (w0.json...), their spelling from config/tutorial.yaml."""
import difflib
import json
import os
import re

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "cache/vo_gemini/Orus/tutorial"); O = os.path.join(ROOT, "renders/tutorial/audio"); os.makedirs(O, exist_ok=True)
V = yaml.safe_load(open(os.path.join(ROOT, "config/tutorial.yaml")))["voice"]["takes"]; TEMPO = 1.08
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("cart", "kart"))  # noqa: E731
HEAR = {"onto": "under", "When": "Win,", "11": "eleven", "12": "twelve"}; CUT0 = (15.215, 16.2); IN, LINE, CHAP = .24, .42, .60      # longest silence inside a line, between lines, around a chapter title
tr, clock, T = [np.zeros(0)], [], .12
for n, L in enumerate(V):
    a, sr = sf.read(f"{D}/take_{n}.wav")
    if n == 0:                                                                # "under the reel" was read "onto the reel": taken out
        a = a.copy(); a[int(CUT0[0] * sr):int(CUT0[1] * sr)] = 0; k = int(.03 * sr); a[int(CUT0[0] * sr) - k:int(CUT0[0] * sr)] *= np.linspace(1, 0, k)
    W = [(HEAR.get(w, w) if n == 2 or w != "When" else w, s, e) for w, s, e in json.load(open(f"{D}/w{n}.json")) if n or not CUT0[0] - .02 <= s < CUT0[1]]; S = [(x["id"], w) for x in L for w in x["text"].split()]
    m = difflib.SequenceMatcher(None, [norm(w) for w, _, _ in W], [norm(w) for _, w in S], False); at = {}
    for b in m.get_matching_blocks():
        for k in range(b.size):
            at[b.b + k] = W[b.a + k]
    miss = [S[k] for k in range(len(S)) if k not in at]; print("take", n, "not matched:", miss)
    hop = sr // 100; env = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, "same"))[::hop]; loud = env > env.max() * .022; loud = np.convolve(loud, np.ones(5), "same") > 0     # 20 ms of care around speech
    runs, i = [], 0
    while i < len(loud):
        j = i
        while j < len(loud) and loud[j] == loud[i]:
            j += 1
        runs.append((bool(loud[i]), i * hop, min(j * hop, len(a)))); i = j
    first = {}
    for k, (i_, w) in enumerate(S):
        if i_ not in first and k in at:
            first[i_] = at[k][1]
    ids = [x["id"] for x in L]; chap = lambda i_: i_[1] == "1" and i_ != "a1"  # noqa: E731
    mp, t = [], T                                                             # (old time, new time) at each border
    for on, s, e in runs:
        d = (e - s) / sr
        if not on:
            nx = [i_ for i_ in ids if s / sr - .15 < first.get(i_, -9) < e / sr + .35]
            lim = IN if not nx else CHAP if chap(nx[0]) or (ids.index(nx[0]) and chap(ids[ids.index(nx[0]) - 1])) else LINE
            lim = {"d5": 1.15, "e4": .6}.get(nx[0] if nx else "", lim)                    # room for "And more!" and for the total
            if s == 0:
                lim = CHAP if n else 0
            if e >= len(a):
                lim = 0
            d = min(d, lim) if lim or s == 0 or e >= len(a) else d
        x = a[s:s + int(d * sr)] if on else np.zeros(int(d * sr)); mp += [(s / sr, t), (e / sr, t + len(x) / sr)]; tr.append(x); t += len(x) / sr
    T = t; ox, nx_ = zip(*mp); f = lambda q: float(np.interp(q, ox, nx_))  # noqa: E731
    for x in L:
        ws = [[S[k][1], f(at[k][1]), f(at[k][2])] for k in range(len(S)) if S[k][0] == x["id"] and k in at]; clock.append({"id": x["id"], "words": ws})
y = np.concatenate([np.zeros(int(.12 * sr))] + tr); sf.write("/tmp/v.wav", y, sr); os.system(f"ffmpeg -v error -y -i /tmp/v.wav -af atempo={TEMPO} {O}/voice.wav")
for c in clock:
    c["words"] = [[w, round(s / TEMPO, 3), round(e / TEMPO, 3)] for w, s, e in c["words"]]; c["t"] = c["words"][0][1]; c["end"] = c["words"][-1][2]
dur = round(len(y) / sr / TEMPO + 1.6, 2); json.dump({"duration": dur, "lines": clock}, open(O + "/clock.json", "w"), indent=0); print(dur, *[f"{c['id']}:{c['t']:.2f}-{c['end']:.2f}" for c in clock])
