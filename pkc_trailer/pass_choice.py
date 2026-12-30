"""Lettering and video of "How do you pass?" over renders/pass_choice (pkc_anim/pass_choice.py).

    .venv/bin/python -I pkc_trailer/pass_choice.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer.overlays import INK, NAVY, WHITE, ease_out, paste, text_img  # noqa: E402

arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d                            # noqa: E731
FR = arg("--frames", os.path.join(ROOT, "renders/pass_choice")); FPS, DUR = 30, 10.5; RISE, TOP, CTA = 2.25, 2.95, 8.05
GROW = {"A": (2.95, 4.15), "B": (4.45, 5.75), "C": (6.2, 7.7)}; COL = {"A": (22, 217, 255), "B": (255, 200, 20), "C": (255, 60, 165)}; SAY = {"A": "DIVE INSIDE", "B": "GO AROUND", "C": "WAIT, CUT BACK"}


def picture(f):
    im = Image.open(os.path.join(FR, f"f_{f:04d}.jpg")).convert("RGB").resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2)); a = np.asarray(im, np.float32) / 255
    s = np.asarray(im.resize((270, 480), Image.BOX), np.float32) / 255; hot = s * np.clip((s.max(2) - .80) / .2, 0, 1)[..., None] * np.clip((s.max(2) - s.min(2) - .35) / .3, 0, 1)[..., None]
    g = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).resize((1080, 1920), Image.BICUBIC); a = 1 - (1 - a) * (1 - np.asarray(g, np.float32) / 255 * .55)
    y = np.linspace(0, 1, 1920)[:, None, None]; a = a * (1 - .28 * np.clip(.42 - y, 0, 1) / .42)                                   # the top a little darker, behind the words
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def plate(d, x, y, w, h, c, b=4):
    d.rectangle([x - w // 2 - b, y - h // 2 - b, x + w // 2 + b, y + h // 2 + b], fill=(*INK, 255)); d.rectangle([x - w // 2, y - h // 2, x + w // 2, y + h // 2], fill=(*c, 255))


def badge(im, k, x, y, s=4, pop=0.0):
    d = ImageDraw.Draw(im); w = int((8 * s + 14) * (1 + .5 * pop)); plate(d, int(x), int(y), w, w, COL[k]); paste(im, text_img(k, INK, s, outline=None, shadow=False), int(x) + s // 2, int(y) + s // 2, "mm")


def tag(im, x, y, txt, c):
    d = ImageDraw.Draw(im); plate(d, int(x), int(y), 16 * len(txt) + 10, 24, c, 3); paste(im, text_img(txt, WHITE, 2, outline=None, shadow=False), int(x) + 1, int(y) + 1, "mm")


def overlay(t, j):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); p = lambda q: (q[0] * 540, q[1] * 960)     # noqa: E731
    k = 1 + .10 * math.exp(-max(t - 1.6, 0) * 7) * (t >= 1.6); paste(im, text_img("HOW DO YOU", WHITE, 5), 272, 138, "mm"); w = text_img("PASS?", (255, 214, 40), 9); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST); paste(im, w, 274, 203, "mm")
    on = next((q for q, (a, b) in GROW.items() if a <= t < {"A": GROW["B"][0], "B": GROW["C"][0], "C": CTA}[q]), None)
    if t < TOP:
        for i, q in enumerate("ABC"):
            badge(im, q, 200 + 72 * i, 298, 4)
    elif on:
        u = t - GROW[on][0]; o = int(8 * math.exp(-u * 14)); n = 24 * len(SAY[on]); W = n + 62; x0 = 270 - W // 2; plate(d, 270, 298 - o, W, 44, NAVY); d.rectangle([x0, 276 - o, x0 + 44, 320 - o], fill=(*COL[on], 255)); paste(im, text_img(on, INK, 4, outline=None, shadow=False), x0 + 24, 300 - o, "mm"); paste(im, text_img(SAY[on], WHITE, 3, outline=None, shadow=False), x0 + 53 + n // 2, 299 - o, "mm")
    else:
        u = t - CTA; o = int(3 * abs(math.sin(u * 4.2))); plate(d, 270, 298 - o, 476, 50, (255, 110, 24)); x = 48; paste(im, text_img("COMMENT", WHITE, 4, shadow=False), x + 112, 300 - o, "mm")
        for i, q in enumerate("ABC"):
            hot = int(u / .5) % 3 == i; badge(im, q, 328 + 64 * i, 298 - o, 4, .18 * hot)
    if t < RISE:
        for q, x, y in (("A", .20, .74), ("B", .50, .765), ("C", .80, .74)):
            badge(im, q, x * 540, y * 960, 5)
    if t > TOP - .1:
        tag(im, *(lambda q: (q[0] - 2, q[1] + 50))(p(j["you"])), "YOU", (32, 84, 230)); tag(im, *(lambda q: (q[0] - 2, q[1] - 46))(p(j["foe"])), "RIVAL", (214, 36, 44))
        for q, (a, b) in GROW.items():
            if t >= a:
                h, s = p(j["heads"][q]), p(j["spots"][q]); v = ease_out(min(max((t - b + .1) / .35, 0), 1)); hot = t > CTA and int((t - CTA) / .5) % 3 == "ABC".index(q); badge(im, q, max(h[0] + (s[0] - h[0]) * v, 34), h[1] + (s[1] - h[1]) * v, 4, .35 * math.exp(-(t - a) * 8) + .2 * hot)
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    with open(os.path.join(FR, f"f_{f:04d}.json")) as h:
        j = json.load(h)
    im = picture(f); o = overlay(f / FPS, j); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(round(float(x) * FPS)).save(os.path.join(out, f"s_{round(float(x) * FPS):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(round(8.2 * FPS)).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/pass_choice_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(DUR), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(round(DUR * FPS)), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
