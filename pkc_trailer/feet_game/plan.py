"""Beats, blocks and speed of the feet game -> run.json (for the film) and plan.json (for lettering and sound).  python plan.py DIR   (DIR holds prof.json)"""
import json, os, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
D = sys.argv[1]; P = json.load(open(os.path.join(D, "prof.json"))); T, V = np.array(P["T"]), np.array(P["v"]); BPM, FPS = 140, 30; B = 60 / BPM
BR = [957, 976, 1003, 1030, 1056, 1084, 1110, 1132]; GAP = [4, 7, 6, 6, 6, 6, 4]; B0 = 9; b = [B0]
for g in GAP:
    b.append(b[-1] + g)
pt = [T[i] for i in BR]; END = b[-1] + 11; N = round(END * B * FPS)
at = PchipInterpolator([0] + [x * B for x in b] + [END * B], [pt[0] - b[0] * B * 1.0] + pt + [pt[-1] + 11 * B * 1.0])      # clock of the film -> clock of the lap
S = {4: [("B", 0, 1.25), ("G", 1.5, 3.5)], 7: [("B", 0, 1.25), ("G", 1.5, 2), ("G", 2.5, 3), ("G", 3.5, 6.5)]}
PAT = [S[4], S[7], [("B", 0, .5), ("B", 1, 1.5), ("G", 2, 5.5)], [("B", 0, 1.25), ("G", 1.5, 2), ("G", 2.5, 5.5)], [("B", 0, .5), ("B", 1, 1.5), ("G", 2, 2.5), ("G", 3, 5.5)], [("B", 0, 1), ("G", 1.5, 2), ("B", 2.5, 3), ("G", 3.5, 5.5)], S[4], [("B", 0, .5), ("B", 1, 1.5), ("G", 2, 5)]]
ev = [("G", 3, 4), ("G", 5, 8.5)] + [(k, x + a, x + z) for x, p in zip(b, PAT) for k, a, z in p]; ev = [dict(k=k, a=round(a * B, 4), z=round(z * B, 4)) for k, a, z in ev]
def press(k, t):                                                                                             # quick down, quick up
    return max([0] + [min(1, max(0, (t - e["a"] + .05) / .07), max(0, (e["z"] + .05 - t) / .07)) for e in ev if e["k"] == k])
run = []; s0 = None
for f in range(-30, N):
    t = f / FPS; p = float(at(t)); rate = float(at(t, 1)); s = float(np.interp(p, T, np.arange(len(T)))); v = float(np.interp(s, np.arange(len(V)), V)) * rate
    if f >= 0:
        run.append([round(s, 4), round(v, 2), round(press("B", t), 3), round(press("G", t), 3), round(9 - 5.6 * min(1, t / (N / FPS)) ** 1.2, 3)])
json.dump(run, open(os.path.join(D, "run.json"), "w")); json.dump(dict(beat=B, N=N, last=b[-1] + 5, ev=ev, run=run), open(os.path.join(D, "plan.json"), "w"))
print("frames", N, "seconds", round(N / FPS, 2), "blocks", len(ev), "speed", min(r[1] for r in run), max(r[1] for r in run), "b", b)
