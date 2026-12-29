"""Cuts the take of "Race 6: entries open" word by word, speeds it up, lays it on the clock -> voice.wav and clock.json.
Each piece: id, seconds in the take, the silence before it, its words with their time in the take (from Whisper)."""
import json
import os
import subprocess

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_race6_open"); OUT = os.path.join(ROOT, "renders/race6_open/audio"); TEMPO = 1.12
P = [("a1", 0, 1.12, .02, "NAME 0 ANY .26 PLACE .74"), ("a2", 1.44, 3.08, .06, "I'LL 1.46 TURN 1.62 IT 1.74 INTO 1.9 A 2.04 RACE 2.2 TRACK 2.55"),
     ("b1", 3.68, 4.55, .12, "MEDIEVAL 3.84 VILLAGE? 3.94"), ("b2", 5.30, 5.80, .10, "DONE. 5.34"), ("b3", 6.22, 7.42, .16, "WITH 6.26 REAL 6.38 JOUSTING 6.68"), ("b4", 7.48, 8.42, .05, "FOR 7.52 NO 7.8 REASON 7.96"),
     ("c1", 9.12, 9.95, .14, "AND 9.16 FROM 9.36 ABOVE... 9.52"), ("c2", 11.22, 12.62, .42, "IT'S 11.26 A 11.9 PISTON 12.06"), ("c3", 13.24, 13.95, .20, "YES. 13.26"), ("c4", 14.44, 15.34, .05, "I 14.48 NEED 14.84 HELP. 14.96"),
     ("d1", 16.08, 17.00, .16, "CITY 16.12 OF 16.28 THE 16.42 FUTURE? 16.54"), ("d2", 18.12, 18.64, .10, "DONE. 18.16"), ("d3", 19.06, 20.42, .16, "EVERYONE 19.1 HAS 19.36 A 19.58 FLYING 19.72 CAR 19.92"), ("d4", 21.04, 22.80, .06, "YOU 21.08 GET 21.36 A 22.22 KART. 22.4"),
     ("e1", 23.32, 26.32, .20, "AND 23.36 YOU 23.74 CAN 24.16 DRIVE 24.3 THEM 24.5 RIGHT 24.7 NOW 24.94 ON 25.34 YOUR 25.68 PHONE 25.84"),
     ("f1", 27.00, 27.82, .16, "THREE 27.04 TRACKS 27.34"), ("f2", 28.30, 29.46, .05, "THREE 28.34 CHANCES 28.56 TO 28.86 SCORE 29.12"), ("f3", 29.98, 31.12, .10, "THE 30 FASTER 30.34 YOUR 30.6 LAP 30.8"), ("f4", 31.54, 32.62, .05, "THE 31.58 MORE 31.74 POINTS 31.92 YOU 32.18 GET 32.36"),
     ("f5", 33.40, 34.06, .12, "ADD 33.44 THEM 33.52 ALL 33.64 UP: 33.76"), ("f6", 34.40, 35.80, .06, "THAT'S 34.44 YOUR 34.7 POWER 34.86 IN 35.16 THE 35.38 RACE 35.5"), ("f7", 36.40, 36.92, .12, "NEW 36.44 TRACK? 36.52"), ("f8", 37.28, 37.90, .06, "MORE 37.32 POINTS! 37.5"),
     ("g1", 38.74, 39.72, .16, "RACE 38.78 6 38.92 IS 39.14 OPEN! 39.34"), ("g2", 40.36, 41.52, .10, "COMMENT 40.4 KART 40.48 AND 40.76 YOU'RE 41.12 IN. 41.28"),
     ("h1", 42.10, 43.00, .20, "AND 42.14 THE 42.4 NEXT 42.48 TRACK? 42.64"), ("h2", 43.42, 43.92, .05, "YOU 43.46 CHOOSE. 43.6"), ("h3", 44.62, 45.34, .12, "GRANDMA'S 44.66 KITCHEN? 44.98"), ("h4", 45.90, 46.62, .10, "YOUR 45.94 SCHOOL? 46.22"), ("h5", 46.92, 47.40, .10, "THE 46.96 MOON? 47.04"),
     ("h6", 48.14, 48.70, .14, "COME 48.18 ON... 48.26")]

os.makedirs(OUT, exist_ok=True); a, sr = sf.read(os.path.join(D, "take.wav")); t, clock, track = 0.0, [], np.zeros(sr * 60)
for pid, s0, s1, gap, w in P:
    x = a[int(s0 * sr):int(s1 * sr)].copy(); n = int(.012 * sr); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); sf.write("/tmp/x.wav", x, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/x.wav", "-af", f"atempo={TEMPO}", "/tmp/y.wav"], check=True); y, _ = sf.read("/tmp/y.wav"); t += gap; i = int(t * sr); track[i:i + len(y)] += y; w = w.split()
    clock.append({"id": pid, "t": round(t, 3), "end": round(t + len(y) / sr, 3), "words": [[w[k], round(t + max(0, float(w[k + 1]) - s0) / TEMPO, 3)] for k in range(0, len(w), 2)]}); t += len(y) / sr
dur = round(t + .10, 2); sf.write(os.path.join(OUT, "voice.wav"), track[:int(dur * sr)], sr); json.dump({"duration": dur, "lines": clock}, open(os.path.join(OUT, "clock.json"), "w"), indent=0); print(dur, *[f"{c['id']}:{c['t']}" for c in clock])
