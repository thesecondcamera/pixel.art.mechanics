"""Lettering and final video of the bench reels, on the frames of pkc_anim/bench_reel.py (540 x 960, doubled).
One text zone at the top: the question first, then what the voice says.

    .venv/bin/python -I pkc_trailer/bench_reel.py --stills 0,5.4 out_dir | --video out.mp4 --audio mix.wav | --cover cover.jpg"""
from __future__ import annotations
import importlib
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer.overlays import CYAN, INK, WHITE, ease_out, paste, text_img  # noqa: E402

NAME = os.environ.get("PKC_BENCH", "reel"); D = importlib.import_module("pkc_anim.bench_" + NAME); FR = os.path.join(ROOT, os.environ.get("PKC_FRAMES", f"renders/bench_{NAME}/frames")); FPS, DUR, S, W = 24, D.DUR, D.S, D.WORD; YEL, GRN, RED = (255, 201, 40), (76, 230, 130), (255, 84, 60)


def chunks():
    out = []
    for p in D.CLOCK["phrases"]:
        cur = []
        for w in p["words"]:
            if cur and (len(" ".join(x[0] for x in cur + [w])) > 13 or cur[-1][0][-1] in ".,?!:"):
                out.append(cur); cur = []
            cur.append(w)
        out.append(cur)
    return out


CH = chunks()


def title(im, a, b, u, shiver=0):
    if shiver and u >= 0:
        u = min(u, .12) + .02 * math.sin(u * 90)
    k = 1 + (.22 * math.exp(-u * 9) if u >= 0 else 0); paste(im, text_img(a, WHITE, 4), 270, 176, "mm"); w = text_img(b, YEL, 7); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST)
    if u >= 0:
        w = w.rotate(5 * math.exp(-u * 6) * math.cos(u * 40), expand=True, resample=Image.NEAREST)
    paste(im, w, 270, 246, "mm")


def caption(im, t):
    cur = None
    for i, c in enumerate(CH):
        if c[0][1] - .04 <= t < (CH[i + 1][0][1] - .04 if i + 1 < len(CH) else DUR + 1):
            cur = c
    if cur:
        ws = [w[0].upper() for w in cur]; s = 5 if len(" ".join(ws)) <= 12 else 4; x = 270 - len(" ".join(ws)) * 4 * s; act = max([i for i, w in enumerate(cur) if t >= w[1] - .04] or [0]); pop = 6 if t < cur[0][1] + .02 else 0
        for i, w in enumerate(ws):
            paste(im, text_img(w, YEL if i == act else WHITE, s), x - s * 2, 196 + pop); x += 8 * s * (len(w) + 1)


def tag(im, at, xy, txt, c, u):
    """A plate tied to a part."""
    if u < 0:
        return
    k = ease_out(u / .16); w = 24 * len(txt) + 22; x = int(min(max(xy[0] - w // 2, 14), 526 - w)); y = xy[1]; d = ImageDraw.Draw(im); ax, ay = map(int, at); bx = min(max(ax, x + 8), x + w - 8); by = y if ay < y else y + 40; ex, ey = int(ax + (bx - ax) * k), int(ay + (by - ay) * k)
    d.line([ax, ay, ex, ey], fill=(*INK, 255), width=8); d.line([ax, ay, ex, ey], fill=(*c, 255), width=4); [d.rectangle([ax - r, ay - r, ax + r, ay + r], fill=(*q, 255)) for r, q in ((8, INK), (6, c), (2, WHITE))]
    if k > .6:
        d.rectangle([x - 4, y - 4, x + w + 4, y + 44], fill=(*INK, 255)); d.rectangle([x, y, x + w, y + 40], fill=(*c, 255)); paste(im, text_img(txt, INK, 3, outline=None, shadow=False), x + w // 2, y + 21, "mm")


def follow(im):
    y = 700; d = ImageDraw.Draw(im); d.rectangle([22, y - 34, 518, y + 38], fill=(*INK, 255)); d.rectangle([26, y - 30, 514, y + 34], fill=(*CYAN, 255)); paste(im, text_img("FOLLOW", INK, 3, outline=None, shadow=False), 270, y - 13, "mm"); paste(im, text_img("@PIXEL.ART.MECHANICS", INK, 3, outline=None, shadow=False), 270, y + 17, "mm")


def overlay(im, t, m):
    a = np.asarray(im.convert("RGBA")).astype(float); a[..., :3] *= (1 - .55 * np.clip((330 - np.arange(960)) / 330, 0, 1))[:, None, None]; im = Image.fromarray(a.astype(np.uint8), "RGBA"); n, at = m["shot"], m["at"]
    if hasattr(D, "overlay"):
        D.overlay(im, t, m, sys.modules[__name__]); return im.convert("RGB")
    if n == "ask":
        title(im, "WHY DOES IT GO", "CLUNK?", t - D.HITS[0]); return im.convert("RGB")
    if n == "snap" and 0 <= t - D.HITS[1] < .85:
        title(im, "", "CLUNK!", t - D.HITS[1])
    else:
        caption(im, t)
    if n == "drop" and t < D.SIDE:
        tag(im, at["pawl"], (270, 690), "PARKING PAWL", YEL, t - W["b1", "hook"])
    elif n == "drop":
        tag(im, at["wheel"], (270, 690), "LOCKED", RED, t - D.SIDE - .25)
    elif n == "lean" and t < W["c1", "leans"]:
        tag(im, at["weight"], (150, 690), "YOUR CAR", YEL, t - W["c1", "your"])
    elif n == "fix":
        tag(im, at["pad" if t < D.SETTLE else "pawl"], (270, 800 if t < D.SETTLE else 690), "1. BRAKE" if t < D.SETTLE else "2. PARK", GRN, t - (W["e1", "parking"] + .25 if t < D.SETTLE else D.SETTLE + .3))
    elif n == "end":
        follow(im)
    return im.convert("RGB")


def make(f):
    b = os.path.join(FR, f"b_{f:04d}")
    with open(b + ".json") as h:
        m = json.load(h)
    return overlay(Image.open(b + ".png"), f / FPS, m).resize((1080, 1920), Image.LANCZOS)


def main(a):
    if a[0] == "--stills":
        os.makedirs(a[2], exist_ok=True); [make(int(round(float(x) * FPS))).save(os.path.join(a[2], f"s_{float(x):06.2f}.png")) for x in a[1].split(",")]
    elif a[0] == "--cover":
        make(0).save(a[1], quality=93)
    else:
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", a[3], "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-maxrate", "18M", "-bufsize", "18M", "-g", "48", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", a[1]], stdin=subprocess.PIPE)
        for f in range(int(round(DUR * FPS))):
            p.stdin.write(np.asarray(make(f)).tobytes())
        p.stdin.close(); p.wait()


if __name__ == "__main__":
    main(sys.argv[1:])
