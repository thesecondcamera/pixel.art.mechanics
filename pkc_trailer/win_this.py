"""Lettering and video of "How do you win this?" over renders/win_this (pkc_anim/win_this.py): every frame is rendered, the letters ride on their lines.

    .venv/bin/python -I pkc_trailer/win_this.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
import math, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import rain_line as R  # noqa: E402

R.FR = R.arg("--frames", os.path.join(ROOT, "renders/win_this")); R.N = 290; R.DUR = R.N / 30; R.RISE, R.TOP, R.CTA = 98, 99, 8.6; R.LAST = R.N + 1
R.GROW = {"A": (3.5, 4.7), "B": (4.75, 6.2), "C": (6.25, 8.5)}; R.SAY = {"A": "GO LEFT", "B": "GO RIGHT", "C": "STAY AND WAIT"}
R.TITLE, R.ANIM, R.MIX, R.HOW, R.ORDER, R.WET = ("HOW DO YOU", 5, "WIN THIS?", 6), "win_this", "win_this_mix.wav", 2.28, "", False; SPOT = {"A": (.155, .735), "C": (.5, .775), "B": (.845, .735)}; plain = R.overlay


def overlay(t, j, heads):
    im = plain(t, j, heads).resize((540, 960), Image.NEAREST); on = next((q for q, (a, b) in R.GROW.items() if a <= t < b), None)
    for q, (x, y) in SPOT.items():
        R.badge(im, q, x * 540, y * 960, 5, .35 * math.exp(-max(t - R.GROW[q][0], 0) * 6) + .12 if q == on else (.2 if t > R.CTA and int((t - R.CTA) / .4) % 3 == "ABC".index(q) else 0))
    return im.resize((1080, 1920), Image.NEAREST)


R.overlay = overlay
if __name__ == "__main__":
    R.main()
