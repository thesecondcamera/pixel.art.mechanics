"""Lettering, sound and video of the three quizzes over the frames of pkc_anim/quiz.py.

    .venv/bin/python -I pkc_trailer/quiz.py follow|count|gravity --stills 0,5 DIR | --cover OUT.jpg | --video OUT.mp4   [--frames DIR]"""
from __future__ import annotations
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
import soundfile as sf
from scipy.signal import resample_poly
NAME = sys.argv[1]; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import quiz as Q  # noqa: E402
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import INK, NAVY, WHITE, paste, text_img  # noqa: E402

arg = PC.arg; PC.FR = FR = arg("--frames", os.path.join(ROOT, "renders/quiz_" + NAME)); FPS, DUR = 30, Q.DURS[NAME]; YEL = (255, 214, 40); ORA = (255, 110, 24)
TAKE = {"follow": "kart_follow", "count": "count_overtakes", "gravity": "gravity_race"}[NAME]
SAY = {"follow": {"a1": .05, "a2": 1.02, "b1": 7.95}, "count": {"a1": .05, "a2": 1.22, "b1": 8.75, "b2": 9.5}, "gravity": {"a1": .05, "a2": 1.8, "b1": 5.98, "b2": 8.8}}[NAME]
HEAD = {"follow": (("WHICH ONE", 5), ("IS YOU?", 8)), "count": (("HOW MANY", 5), ("OVERTAKES?", 6)), "gravity": (("NO ENGINE", 5), ("WHO WINS?", 7))}[NAME]
END = {"follow": 7.95, "count": 8.7, "gravity": 8.75}[NAME]; COL = PC.COL


def head(im, k=1.0):
    (a, s), (b, z) = HEAD; paste(im, text_img(a, WHITE, s), 272, 132, "mm"); w = text_img(b, YEL, z); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST); paste(im, w, 273, 194, "mm")


def pill(im, txt, c, y=258, s=3, ink=WHITE, o=0):
    d = ImageDraw.Draw(im); w = 8 * s * len(txt); PC.plate(d, 270, y - o, w + 26, 8 * s + 18, c); paste(im, text_img(txt, ink, s, outline=None, shadow=False), 271, y + 1 - o, "mm")


def overlay(t, j):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); K = [(x * 540, y * 960) for x, y in j["karts"]]; u = t - END; head(im, 1 + .08 * math.exp(-max(u, 0) * 7) * (u >= 0)); hop = int(3 * abs(math.sin(max(u, 0) * 4.2)))
    if NAME == "follow":
        if t < 1.85:
            x, y = K[Q.HERO]; b = int(5 * math.sin(t * 9)); x = int(x); y = int(y) - 78 + b; PC.plate(d, x, y, 112, 40, (32, 84, 230)); paste(im, text_img("YOU", WHITE, 4, outline=None, shadow=False), x + 2, y + 2, "mm")
            for q, c in ((17, INK), (12, YEL)):
                d.polygon([(x - q, y + 28), (x + q, y + 28), (x, y + 28 + q + 4)], fill=(*c, 255))
        pill(im, "DON'T LOSE IT", NAVY) if t < END else pill(im, "COMMENT 1-5", ORA, s=4, o=hop)
        if u >= 0:
            for i, (x, y) in enumerate(sorted(K)):
                if u > .10 * i:
                    PC.plate(d, int(x), int(y) + 74, 46, 46, YEL); paste(im, text_img(str(i + 1), INK, 4, outline=None, shadow=False), int(x) + 2, int(y) + 76, "mm")
    elif NAME == "count":
        pill(im, "FAKES DON'T COUNT", NAVY) if t < END else pill(im, "COMMENT A NUMBER", ORA, s=3, o=hop)
        if u >= 0:
            k = 1 + .5 * math.exp(-u * 8); w = text_img("?", YEL, 18); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST); paste(im, w, 272, 560, "mm")
    else:
        G = (Q.GO - .0,); c = [Q.GO - 1.42, Q.GO - .95, Q.GO - .48, Q.GO]; n = sum(t >= x for x in c)
        if t < 1.75:
            pill(im, "JUST GRAVITY", NAVY)
        elif u >= 0:
            pill(im, "COMMENT A, B OR C", ORA, s=3, o=hop)
        else:
            pill(im, {0: "SAME START, SAME FINISH", 1: "3", 2: "2", 3: "1", 4: "GO!"}[n], NAVY if n < 4 else (32, 170, 80), s=2 if n == 0 else 4)
        for i, (q, on) in enumerate((("A", 1.8), ("B", 3.15), ("C", 4.45))):
            hot = on <= t < on + 1.2 or (u >= 0 and int(u / .4) % 3 == i); x, y = j["ramps"][q][1]; PC.badge(im, q, x * 540 - 118, y * 960 - (62 if q != "A" else 74), 5, .35 * hot)
            w = (t - on) / 1.15
            if 0 <= w <= 1.25:                                                                             # a light runs down the ramp being named
                L = j["path"][q]; pts = [(L[int(e)][0] * 540, L[int(e)][1] * 960) for e in np.linspace(0, len(L) - 1, 60)]
                for m in range(9):
                    e = w - m * .03
                    if 0 <= e <= 1:
                        X, Y = pts[int(e * 59)]; r = 9 - m; d.rectangle([X - r, Y - 8 - r, X + r, Y - 8 + r], fill=(255, 255, 255, 255 - 25 * m))
            if on <= t < Q.GO:
                txt = {"A": "STRAIGHT", "B": "CURVED", "C": "STRAIGHT DOWN"}[q]; PC.tag(im, min(x * 540 - 118, 528 - 8 * len(txt)), y * 960 - (62 if q != "A" else 74) - 46, txt, (24, 30, 76))
        if u >= 0:
            for (x, y) in K:
                paste(im, text_img("?", YEL, 5), int(x) + 60, int(y) + 2, "mm")
    return im.resize((1080, 1920), Image.NEAREST)


PC.overlay = overlay


def frame(f):
    """The picture, plus for the still camera of the ramps a slow push and a lean towards what is being named."""
    if NAME != "gravity":
        return PC.frame(f)
    with open(os.path.join(FR, f"f_{f:04d}.json")) as h:
        j = json.load(h)
    t = f / FPS; e = lambda a, b: Q.ss((t - a) / .35) * (1 - Q.ss((t - b) / .35)); g = [e(a, b) for a, b in ((1.7, 3.05), (3.05, 4.35), (4.35, 5.9), (Q.GO - .1, 99))]       # noqa: E731
    z = 1 + .012 * t / 10 + .10 * sum(g[:3]) + .16 * g[3]; cx, cy = .5 - .42 * g[3], .58 - .22 * g[0] + .12 * g[2] + .02 * g[3]; tr = lambda q: [cx + (q[0] - cx) * z, cy + (q[1] - cy) * z]     # noqa: E731
    im = PC.picture(f); w, h_ = 1080 / z, 1920 / z; x0, y0 = cx * (1080 - w), cy * (1920 - h_); im = im.resize((1080, 1920), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h_))
    j["karts"] = [tr(q) for q in j["karts"]]; j["ramps"] = {k: [tr(q) for q in v] for k, v in j["ramps"].items()}; j["path"] = {k: [tr(q) for q in v] for k, v in j["path"].items()}
    o = overlay(t, j); im.paste(o, (0, 0), o); return im


def sound(out):
    from pkc_audio import sfx
    from pkc_audio.bench_audio import Mix
    m = Mix(DUR); v = np.zeros(int(DUR * 48000)); D = os.path.join(ROOT, f"cache/vo_gemini/Orus/fl_{TAKE}")
    for k, t in SAY.items():
        a, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float64"); a = resample_poly(a, 48000 // sr, 1); a = a / np.abs(a).max() * .8; i = int(t * 48000); a = a[:len(v) - i]; v[i:i + len(a)] += a
    fade = lambda x, a, b: (lambda y, i, j: (y.__setitem__(slice(0, i), y[:i] * np.linspace(0, 1, i)), y.__setitem__(slice(-j, None), y[-j:] * np.linspace(1, 0, j)), y)[2])(np.array(x, float), int(a * 48000), int(b * 48000))     # noqa: E731
    eng = lambda f, d, db: fade(sfx.norm(sfx.engine([(0, f), (d * .5, f * 1.07), (d, f)], d, db=-12), db), .03, .25)                 # noqa: E731
    m.put(0, sfx.impact(.8, db=-9))
    if NAME == "follow":
        [m.put(0, eng(f, DUR, db)) for f, db in ((150, -18), (158, -20))]; [m.put(a, sfx.whoosh(d, n % 2 == 0, -12)) for n, (a, d, p, q) in enumerate(Q.SWAPS)]; m.put(1.85, sfx.pop(-8)); [m.put(END + .1 * i, sfx.pop(-10)) for i in range(5)]
    elif NAME == "count":
        [m.put(0, eng(f, 8.8, db)) for f, db in ((146, -18), (157, -19), (169, -21))]; [m.put(a, sfx.whoosh(.8, True, -14)) for a, *_ in Q.PASS + Q.FAKE]
    else:
        [m.put(x, sfx.pop(-10)) for x in (1.8, 3.15, 4.45)]; [m.put(Q.GO - x, sfx.beep(660, .12, -15)) for x in (1.42, .95, .48)]; m.put(Q.GO, sfx.beep(1320, .25, -13)); m.put(Q.GO, sfx.whoosh(.85, True, -8)); m.put(Q.GO + .85, sfx.impact(.7, db=-9))
    m.put(END, sfx.thump(.4, -8)); m.put(END + .02, sfx.shimmer(.8, -19)); [m.put(END + .7 + .7 * i, sfx.thump(.3, -10)) for i in range(2)]; m.put(DUR - .5, sfx.riser(.5, -15))
    sf.write("/tmp/v_%s.wav" % NAME, v, 48000); m.write("/tmp/v_%s.wav" % NAME, out)


if __name__ == "__main__":
    if "--stills" in sys.argv:
        o = sys.argv[-1]; os.makedirs(o, exist_ok=True); [frame(round(float(x) * FPS)).resize((540, 960)).save(os.path.join(o, f"s_{round(float(x) * FPS):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(round({"follow": .4, "count": 4.4, "gravity": .5}[NAME] * FPS)).save(arg("--cover"), quality=93)
    else:
        wav = os.path.join(ROOT, f"renders/quiz_{NAME}_mix.wav"); sound(wav)
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(DUR), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        from multiprocessing import Pool
        with Pool(4) as pool:
            for im in pool.imap(frame, range(round(DUR * FPS)), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
