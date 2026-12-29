"""Graphics and captions of "Why does it go clunk?", on the frames of pkc_anim/park_clunk.py. Same options as car_habits.py:
    PKC_FRAMES=renders/park_clunk/frames .venv/bin/python -I pkc_trailer/park_clunk.py --video out.mp4 --audio mix.wav"""
from __future__ import annotations
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.environ.setdefault("PKC_FRAMES", "renders/park_clunk/frames")
from pkc_anim import park_clunk as D  # noqa: E402  (first: it sets the clock)
from pkc_trailer import car_habits as T  # noqa: E402
from pkc_trailer.car_habits import AMBER, CYAN, GREEN, INK, RED, WHITE, chip, ease_out, label, panel, paste, text_img  # noqa: E402

W, H = T.W, T.H; YELLOW = (255, 217, 59); g = lambda *k: D.WORD[k]


def burst(im, x, y, u):
    """CLUNK! in a comic star."""
    if not 0 <= u < .75:
        return
    k = 1.25 - .25 * ease_out(u / .10); d = ImageDraw.Draw(im); a0 = .1 + .05 * math.sin(u * 40) * math.exp(-u * 6)
    for r, c in ((1.10, INK), (1.0, RED), (.84, YELLOW)):
        d.polygon([(x + math.cos(a0 + math.pi * i / 14) * r * k * (128 if i % 2 else 96), y + math.sin(a0 + math.pi * i / 14) * r * k * (58 if i % 2 else 40)) for i in range(28)], fill=(*c, 255))
    paste(im, text_img("CLUNK!", INK, 3, outline=None), x, y, "mm")


def overlay(rgb, t, meta):
    im = Image.fromarray(rgb).convert("RGBA"); n = meta["shot"]; at = meta["at"]
    top = np.asarray(im).copy(); f = np.clip((150 - np.arange(H)) / 150, 0, 1)[:, None] * .45; top[..., :3] = (top[..., :3] * (1 - f[..., None])).astype(np.uint8); im = Image.fromarray(top, "RGBA")
    if n == "fix":
        paste(im, text_img("HOW TO", WHITE, 3), 180, 124, "mm"); paste(im, text_img("STOP IT", GREEN, 4), 180, 166, "mm")
    else:
        paste(im, text_img("WHY DOES IT GO", WHITE, 3), 180, 124, "mm"); paste(im, text_img("CLUNK?", YELLOW, 4), 180, 166, "mm")
    if n == "ask":
        burst(im, 180, 500, t - D.HITS[0])
    elif n == "drop":
        if t < g("b1", "locks"):
            label(im, at["pawl"], (180, 474), "PARKING PAWL", YELLOW, t - g("b1", "hook"))
        else:
            label(im, at["disc"], (180, 474), "LOCKED", RED, t - g("b1", "locks") - .3)
    elif n == "lean":
        label(im, at["pawl"], (180, 474), "ALL THE WEIGHT", RED, t - g("c1", "leans") - .2)
    elif n == "snap":
        burst(im, 180, 500, t - D.HITS[1])
    elif n == "fix":
        chip(im, 180, 446, "1 PARKING BRAKE", GREEN, t - g("e1", "parking")); chip(im, 180, 476, "2 PARK", GREEN, t - g("e1", "then"))
    else:
        y = int(474 + 10 * (1 - ease_out((t - D.S["end"]) / .2))); panel(im, 14, y - 20, 332, 44, CYAN, INK, 1.0); paste(im, text_img("FOLLOW", INK, 2, outline=None), 182, y - 8, "mm"); paste(im, text_img("@PIXEL.ART.MECHANICS", INK, 2, outline=None), 182, y + 12, "mm")
    T.caption(im, t, CYAN); return im.convert("RGB")


T.overlay = overlay
if __name__ == "__main__":
    T.main(sys.argv[1:])
