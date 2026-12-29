"""Edits the takes of "5 dashboard lights" into one voice track and writes the clock of the reel (cache/.../clock.json):
the start of every phrase, every word, every shot. Word times come from Whisper on the whole takes, pauses are ours."""
from __future__ import annotations
import json
import os

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_dash_lights"); SR = 48000; TEMPO = 1.05
# id, take, pause after, words with their times in the take
P = [
 ("a1", "A", .16, "If .08 .16 you .16 .24 see .24 .38 this .38 .56 red .56 .76 oil .76 1.00 can, 1.00 1.40"),
 ("a1b", "A", .30, "stop 1.72 2.00 the 2.00 2.22 car. 2.22 2.62"),
 ("a2", "A", .42, "No 3.30 3.42 oil 3.42 3.62 pressure 3.62 3.92 means 3.92 4.20 metal 4.20 4.56 grinding 4.56 4.90 on 4.90 5.12 metal. 5.12 5.55"),
 ("b1", "A", .24, "Red 6.22 6.36 thermometer? 6.36 6.90"),
 ("b2", "A", .20, "Your 7.48 7.64 engine 7.64 7.82 is 7.82 7.98 overheating. 7.98 8.62"),
 ("b3", "A", .12, "Pull 8.88 9.00 over, 9.00 9.38"),
 ("b4", "A", .22, "switch 9.56 9.74 it 9.74 9.92 off, 9.92 10.25"),
 ("b5", "A", .42, "and 10.74 10.92 never 10.92 11.14 open 11.14 11.40 a 11.40 11.52 hot 11.52 11.66 radiator 11.66 12.02 cap. 12.02 12.42"),
 ("c1", "B", .24, "Red 0.00 0.20 battery? 0.20 0.66"),
 ("c2", "B", .22, "It's 1.64 2.08 usually 2.08 2.44 not 2.44 2.72 the 2.72 2.88 battery. 2.88 3.32"),
 ("c3", "B", .14, "The 4.00 4.18 alternator 4.18 4.60 stopped 4.60 4.86 charging 4.86 5.18 it, 5.18 5.60"),
 ("c4", "B", .42, "so 6.42 6.76 your 6.76 6.90 car 6.90 7.08 is 7.08 7.20 running 7.20 7.40 on 7.40 7.62 borrowed 7.62 7.84 time. 7.84 8.30"),
 ("d1", "B", .24, "Check 10.14 10.28 engine 10.28 10.56 light? 10.56 10.88"),
 ("d2", "B", .28, "Steady 11.90 12.22 means 12.22 12.64 get 12.64 12.90 it 12.90 13.00 checked 13.00 13.20 soon. 13.20 13.58"),
 ("d3", "B", .24, "Flashing 14.96 15.34 means 15.34 15.60 pull 15.60 15.80 over. 15.80 16.22"),
 ("d4", "B", .42, "The 17.42 17.62 engine 17.62 17.82 is 17.82 17.96 misfiring, 17.96 18.64 and 18.64 19.08 it 19.08 19.18 can 19.18 19.30 cook 19.30 19.46 your 19.46 19.62 catalytic 19.62 20.06 converter. 20.06 20.46"),
 ("e1", "C", .24, "And 0.00 0.18 this 0.18 0.48 weird 0.48 1.12 horseshoe? 1.12 1.92"),
 ("e2", "C", .22, "One 3.00 3.34 of 3.34 3.44 your 3.44 3.54 tires 3.54 3.86 is 3.86 4.08 low 4.08 4.28 on 4.28 4.48 air. 4.48 4.82"),
 ("e3", "C", .42, "Check 5.22 5.38 it 5.38 5.48 before 5.48 5.68 you 5.68 5.82 go 5.82 5.98 fast. 5.98 6.46"),
 ("f1", "C", .14, "Five 7.46 7.76 lights, 7.76 8.20"),
 ("f2", "C", .26, "one 8.50 8.78 rule. 8.78 9.18"),
 ("f3", "C", .14, "Red 10.48 10.60 or 10.60 10.76 flashing, 10.76 11.24"),
 ("f4", "C", .28, "stop. 11.52 11.94"),
 ("f5", "C", .12, "Yellow, 12.58 13.02"),
 ("f6", "C", .40, "check 13.28 13.44 it 13.44 13.58 soon. 13.58 13.90"),
 ("g1", "C", 1.05, "Send 14.86 15.12 this 15.12 15.28 to 15.28 15.42 the 15.42 15.54 friend 15.54 15.74 who 15.74 15.92 ignores 15.92 16.28 all 16.28 16.60 of 16.60 16.72 them. 16.72 16.94"),
]
SHOT_OF = {"a": "oil", "b": "heat", "c": "battery", "d": "engine", "e": "tire", "f": "recap", "g": "end"}


def stretch(x, k):
    """Overlap-add time stretch that lines the grains up (WSOLA)."""
    n, h = 1920, 960; s = 480; win = np.hanning(n); out = np.zeros(int(len(x) / k) + 2 * n); norm = np.zeros_like(out); x = np.pad(x, (0, 2 * n)); pos = 0; prev = None
    for i in range(0, int((len(x) - 2 * n) / k), h):
        c = int(i * k)
        if prev is not None:
            ref = x[prev + h:prev + h + n]; lo = max(c - s, 0); seg = x[lo:c + s + n]
            c = lo + int(np.argmax(np.correlate(seg, ref, "valid")))if len(ref) == n and len(seg) > n else c
        g = x[c:c + n]; out[i:i + len(g)] += g * win[:len(g)]; norm[i:i + len(g)] += win[:len(g)]; prev = c
    return out / np.maximum(norm, .05)


def main():
    takes = {}
    for g in "ABC":
        a, sr = sf.read(os.path.join(D, f"take_{g}.wav"), dtype="float32"); takes[g] = resample_poly(a, SR // sr, 1)
    t, out, phrases, shots = 0.0, [], [], {}
    for pid, g, gap, ws in P:
        k = ws.split(); w = [(k[i], float(k[i + 1]), float(k[i + 2])) for i in range(0, len(k), 3)]
        a, b = max(w[0][1] - .04, 0), w[-1][2] + .04; x = stretch(takes[g][int(a * SR):int(b * SR)], TEMPO)[:int((b - a) / TEMPO * SR)]
        e = int(.008 * SR); x[:e] *= np.linspace(0, 1, e); x[-e * 3:] *= np.linspace(1, 0, e * 3)
        shots.setdefault(SHOT_OF[pid[0]], round(max(t - .10, 0) if t else 0.0, 3))
        phrases.append({"id": pid, "t": round(t, 3), "words": [(n, round(t + (p - a) / TEMPO, 3), round(t + (q - a) / TEMPO, 3)) for n, p, q in w]})
        out += [x, np.zeros(int(gap * SR))]; t += (len(x) + int(gap * SR)) / SR
    y = np.concatenate(out); y = y / np.max(np.abs(y)) * .8; sf.write(os.path.join(D, "voice.wav"), y.astype(np.float32), SR)
    dur = np.ceil(t * 30) / 30; clock = {"duration": round(float(dur), 4), "shots": shots, "phrases": phrases}
    with open(os.path.join(D, "clock.json"), "w") as f:
        json.dump(clock, f, indent=0)
    print("duration", dur, shots); print({p["id"]: p["t"] for p in phrases})


if __name__ == "__main__":
    main()
