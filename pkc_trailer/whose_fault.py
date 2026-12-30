"""Lettering and video of "Whose fault?" over renders/whose_fault (pkc_anim/whose_fault.py). Boxes and badges: pkc_trailer/pass_choice.py.

    .venv/bin/python -I pkc_trailer/whose_fault.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import INK, NAVY, WHITE, paste, text_img  # noqa: E402

arg = PC.arg; PC.FR = FR = arg("--frames", os.path.join(ROOT, "renders/whose_fault")); FPS, DUR = 30, 11.0; HIT, BACK, HOLD, CTA = 2.86, 3.95, 4.75, 9.24
ON = {"A": (5.02, 6.2), "B": (6.2, 7.31), "C": (7.31, CTA)}; SAY = {"A": "BLUE", "B": "RED", "C": "NOBODY"}
PC.COL.update({"A": (30, 150, 255), "B": (255, 52, 52), "C": (255, 200, 20)}); COL = PC.COL; plate, badge, tag = PC.plate, PC.badge, PC.tag


def overlay(t, j):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); p = lambda q: (q[0] * 540, q[1] * 960)     # noqa: E731
    k = 1 + .12 * math.exp(-max(t - 3.8, 0) * 7) * (t >= 3.8); paste(im, text_img("WHOSE", WHITE, 6), 272, 132, "mm"); w = text_img("FAULT?", (255, 214, 40), 9); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST); paste(im, w, 274, 203, "mm")
    on = next((q for q, (a, b) in ON.items() if a <= t < b), None)
    if t < BACK:
        for i, q in enumerate("ABC"):
            badge(im, q, 200 + 72 * i, 298, 4)
    elif t < ON["A"][0]:
        if int(t * 8) % 2 == 0 or t > HOLD:
            plate(d, 270, 298, 214, 44, (214, 36, 44)); [d.polygon([(x + 22, 284), (x, 298), (x + 22, 312)], fill=(255, 255, 255, 255)) for x in (176, 198)]; paste(im, text_img("REPLAY", WHITE, 3, outline=None, shadow=False), 302, 299, "mm")
    elif on:
        u = t - ON[on][0]; o = int(8 * math.exp(-u * 14)); n = 24 * len(SAY[on]); W = n + 62; x0 = 270 - W // 2; plate(d, 270, 298 - o, W, 44, NAVY); d.rectangle([x0, 276 - o, x0 + 44, 320 - o], fill=(*COL[on], 255)); paste(im, text_img(on, INK, 4, outline=None, shadow=False), x0 + 24, 300 - o, "mm"); paste(im, text_img(SAY[on], WHITE, 3, outline=None, shadow=False), x0 + 53 + n // 2, 299 - o, "mm")
    else:
        u = t - CTA; o = int(3 * abs(math.sin(u * 4.2))); plate(d, 270, 298 - o, 476, 50, (255, 110, 24)); paste(im, text_img("COMMENT", WHITE, 4, shadow=False), 160, 300 - o, "mm")
        for i, q in enumerate("ABC"):
            badge(im, q, 328 + 64 * i, 298 - o, 4, .18 * (int(u / .5) % 3 == i))
    if HIT <= t < HIT + .23:                                                                               # comic burst on the contact
        x, y = p(j["hit"]); u = (t - HIT) / .30; R = 34 + 56 * (1 - (1 - u) ** 3)
        for k, c in ((1.16, INK), (1, (255, 255, 255) if u < .25 else (255, 214, 40)), (.62, (255, 110, 24)), (.3, (255, 255, 255))):
            if k < 1 and u > .75:
                continue
            d.polygon([(x + math.cos(i * math.pi / 9) * R * k * (1 if i % 2 else .56), y + math.sin(i * math.pi / 9) * R * k * (1 if i % 2 else .56)) for i in range(18)], fill=(*c, 255))
    hot = int((t - CTA) / .5) % 3 if t > CTA else -1
    if t >= 2.4:
        b, r = p(j["blue"]), p(j["red"]); dy = 74 if t > HOLD - .3 else 60; tag(im, b[0] - 6, b[1] + dy if t < ON["A"][0] else b[1] - dy, "BLUE", (32, 84, 230)); tag(im, r[0] + 6, max(r[1] - dy, 352), "RED", (214, 36, 44))
    for i, q in enumerate("AB"):
        a = ON[q][0]
        if t >= a:
            x, y = p(j[q]); badge(im, q, min(max(x, 40), 500), min(y, 800), 5, .4 * math.exp(-(t - a) * 8) + .2 * (hot == i))
    if t >= ON["C"][0]:
        x, y = ((p(j["A"])[i] + p(j["B"])[i]) / 2 for i in (0, 1)); badge(im, "C", x, y, 5, .5 * math.exp(-(t - ON["C"][0]) * 8) + .2 * (hot == 2))
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    t = f / FPS; u = (t - BACK) / (HOLD - BACK); g = round((BACK + (HIT - BACK) * u * u * (3 - 2 * u)) * FPS) if 0 < u < 1 else f    # g: rendered frame, backwards in the replay
    with open(os.path.join(FR, f"f_{g:04d}.json")) as h:
        j = json.load(h)
    im = PC.picture(g)
    if HIT <= t < HIT + .16:                                                                               # the flash of the contact
        v = .2 * (1 - (t - HIT) / .16); im = Image.fromarray((255 * (1 - (1 - np.asarray(im, np.float32) / 255) * (1 - v * np.array([1, .93, .75], np.float32)))).astype(np.uint8))
    if BACK <= t < HOLD:                                                                                   # rewind: torn lines, like a tape
        a = np.asarray(im).copy(); r = np.random.RandomState(f)
        for _ in range(9):
            y = r.randint(0, 1840); h = r.randint(8, 70); a[y:y + h] = np.roll(a[y:y + h], r.randint(-70, 70), 1)
        a[::6] = (a[::6] * .72).astype(np.uint8); im = Image.fromarray(a)
    o = overlay(t, j); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(round(float(x) * FPS)).save(os.path.join(out, f"s_{round(float(x) * FPS):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(round(9.4 * FPS)).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/whose_fault_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(DUR), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(round(DUR * FPS)), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
