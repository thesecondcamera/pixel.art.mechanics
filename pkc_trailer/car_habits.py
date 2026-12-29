"""Pixel-art look, graphics and captions of "4 things your car hates", on the frames of pkc_anim/car_habits.py.

    .venv/bin/python -I pkc_trailer/car_habits.py --stills 0.2,4.6 out_dir     # some frames, x3
    .venv/bin/python -I pkc_trailer/car_habits.py --video out.mp4 [--audio mix.wav]
    .venv/bin/python -I pkc_trailer/car_habits.py --cover cover.jpg"""
from __future__ import annotations
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import car_habits as D  # noqa: E402
from pkc_trailer import dash_lights as L  # noqa: E402
from pkc_trailer.dash_lights import AMBER, DIM, GREEN, RED, chip, label  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, INK, NAVY, WHITE, ease_out, panel, paste, text_img  # noqa: E402

L.FR = os.path.join(ROOT, os.environ.get("PKC_FRAMES", "renders/car_habits/frames")); L.PAL = L.FR.rstrip("/") + "_palettes.json"; FR = L.FR
W, H, FPS, S, P, WORD, DUR = D.W, D.H, D.FPS, D.S, D.P, D.WORD, D.DUR
ORDER = ["brake", "fuel", "rev", "park"]; COLOR = {"rev": RED, "fuel": AMBER, "brake": RED, "park": CYAN}
TITLES = {"rev": ("COLD", "ENGINE", RED), "fuel": ("EMPTY", "TANK", AMBER), "brake": ("HOT", "BRAKES", RED), "park": ("JUST", "IN PARK", CYAN)}


def icon_mask(name):
    """48 x 36 pixels, drawn large and reduced without grey."""
    k = 10; im = Image.new("L", (48 * k, 36 * k)); d = ImageDraw.Draw(im); q = lambda *v: [x * k for x in v]; pt = lambda a, r, y=22: (24 * k + r * k * math.cos(a), y * k - r * k * math.sin(a))
    if name == "rev":
        d.arc(q(8, 6, 40, 38), 180, 360, fill=255, width=3 * k); [d.line([pt(math.pi * i / 6, 9), pt(math.pi * i / 6, 13)], fill=255, width=2 * k) for i in range(1, 6)]; d.line([(24 * k, 25 * k), pt(.42, 14)], fill=255, width=3 * k); d.ellipse(q(20.5, 21, 27.5, 28), fill=255); d.rectangle(q(8, 30, 40, 32.6), fill=255)
    elif name == "fuel":
        d.rounded_rectangle(q(11, 3, 29, 32), 2 * k, fill=255); d.rectangle(q(14.5, 7, 25.5, 15), fill=0); d.rectangle(q(8, 31, 32, 34), fill=255); d.line([(x * k, y * k) for x, y in ((29, 18), (33, 18), (33, 27), (36, 29), (39, 27), (39, 12), (34, 6))], fill=255, width=int(2.6 * k), joint="curve")
    elif name == "brake":
        d.ellipse(q(10, 4, 38, 32), fill=255); d.ellipse(q(13, 7, 35, 29), fill=0); d.ellipse(q(15.5, 9.5, 32.5, 26.5), fill=255); d.ellipse(q(20.5, 14.5, 27.5, 21.5), fill=0); [d.ellipse([c - 1.3 * k for c in pt(math.pi * i / 3, 6.6, 18)] + [c + 1.3 * k for c in pt(math.pi * i / 3, 6.6, 18)], fill=0) for i in range(6)]; d.rounded_rectangle(q(35, 9, 42, 27), 2 * k, fill=255)
    else:
        d.ellipse(q(9, 3, 39, 33), fill=255); d.ellipse(q(12, 6, 36, 30), fill=0); d.rectangle(q(18.5, 10, 22, 27), fill=255); d.ellipse(q(18.5, 10, 31, 20.5), fill=255); d.ellipse(q(22, 13, 27.6, 17.5), fill=0); d.rectangle(q(18.5, 10, 22, 27), fill=255)
    return np.asarray(im.resize((48, 36), Image.BOX)) > 118


for _k in ORDER:
    L._I[_k] = icon_mask(_k)


def chunks():
    out = []
    for p in D.CLOCK["phrases"]:
        cur = []
        for w in p["words"]:
            if cur and (len(cur) == 4 or len(" ".join(x[0] for x in cur + [w])) > (20 if w[0][-1] in ".,?" else 16) or cur[-1][0][-1] in ".,?:"):
                out.append(cur); cur = []
            cur.append(w)
        if len(cur) == 1 and out and out[-1][0][1] >= p["t"] and len(out[-1]) >= 3 and out[-1][-1][0][-1] not in ".,?":
            cur.insert(0, out[-1].pop())
        out.append(cur)
    return out


CH = chunks()


def caption(im, t, hot):
    cur = None
    for i, c in enumerate(CH):
        nx = CH[i + 1][0][1] if i + 1 < len(CH) else DUR + 1; end = min([nx, c[-1][2] + .45] + [x for x in S.values() if x > c[-1][1]])
        if c[0][1] - .04 <= t < end - .001:
            cur = c
    if cur:
        ws = [w[0].upper() for w in cur]; x = 180 - len(" ".join(ws)) * 8; act = max([i for i, w in enumerate(cur) if t >= w[1] - .04] or [0]); dy = -2 if 0 < t < cur[0][1] + .04 else 0
        for i, w in enumerate(ws):
            paste(im, text_img(w, hot if i == act else WHITE, 2), x - 4, 226 + dy); x += 16 * (len(w) + 1)


def gauge(im, y, name, k, c, txt):
    """A small meter: name, ten blocks, a word."""
    panel(im, 84, y, 192, 44, NAVY, c, 1.0); paste(im, text_img(name, WHITE, 2, outline=None), 90, y + 3); paste(im, text_img(txt, c, 2, outline=None), 270 - 16 * len(txt), y + 3); d = ImageDraw.Draw(im)
    for i in range(10):
        d.rectangle([92 + 18 * i, y + 28, 105 + 18 * i, y + 36], fill=(*(c if i < k * 10 - .01 else DIM), 255))


def overlay(rgb, t, meta):
    im = Image.fromarray(rgb).convert("RGBA"); n = meta["shot"]; at = meta["at"]; u = t - S[n]; g = lambda *k: WORD[k]; blink = (t * 3) % 1 < .55
    top = np.asarray(im).copy(); f = np.clip((150 - np.arange(H)) / 150, 0, 1)[:, None] * .45; top[..., :3] = (top[..., :3] * (1 - f[..., None])).astype(np.uint8); im = Image.fromarray(top, "RGBA"); head = t < P["c2"] - .15
    if head:                                                                                                 # what the video is about, from frame 1
        paste(im, text_img("4 THINGS", (255, 217, 59), 4), 180, 124, "mm"); paste(im, text_img("YOUR CAR HATES", WHITE, 3), 180, 170, "mm")
    elif n in TITLES:
        L.title(im, *TITLES[n], u); L.cluster(im, 180, 164, n, COLOR[n], True, 1 + .22 * (1 - ease_out((u if n != "brake" else t - P["c2"] + .15) / .15))); paste(im, text_img(f"{ORDER.index(n) + 1}/4", WHITE, 3), 288, 164, "mm")
    if n == "rev":
        th = D.throttle(u); k = .2 + .8 * th
        if t < g("a2", "oil") - .05:
            gauge(im, 456, "RPM", k, RED if k > .55 else AMBER, f"{int(1 + 7.4 * th)}000")
        label(im, at["pan"], (126, 474), "COLD OIL", (80, 160, 255), (t - g("a2", "oil")) if t < g("a2", "it") else -1); label(im, at["pistons"], (180, 474), "METAL ON METAL", RED, t - g("a2", "it"))
    elif n == "fuel":
        if t < P["b2"]:
            gauge(im, 456, "FUEL", .12 if blink else 0, RED, "EMPTY")
        elif t < g("b2", "low"):
            label(im, at["pump"], (180, 474), "FUEL PUMP", CYAN, t - g("b2", "pump"))
        else:
            label(im, at["pump"], (180, 474), "NO COOLING", RED, t - g("b2", "low"))
    elif n == "brake":
        if t < g("c2", "use") - .05:
            label(im, at["disc"], (180, 474), "RED HOT", RED, t - g("c2", "hot"))
        else:
            chip(im, 180, 470, "LOWER GEAR", GREEN, t - g("c2", "use"), True)
    elif n == "park":
        if t < P["d3"] - .08:
            label(im, at["pawl"], (180, 474), "ALL THE WEIGHT", RED, t - g("d2", "metal"))
        else:
            chip(im, 180, 446, "1 PARKING BRAKE", GREEN, t - g("d3", "parking")); chip(im, 180, 476, "2 PARK", GREEN, t - g("d3", "then"))
    else:
        if t < P["e2"] - .12:
            for i, k in enumerate(ORDER):
                q = (t * 2.2 + i * .37) % 1 < .75; x = 63 + 78 * i; panel(im, x - 35, 116, 70, 48, (10, 12, 28), COLOR[k] if q else DIM, 1.0); paste(im, L.icon(k, COLOR[k], 1, q), x, 140, "mm")
            bx, by = int(at["roof"][0]) + 10, int(at["roof"][1]) - 34 + int(2 * math.sin(t * 7)); panel(im, bx - 38, by - 13, 76, 25, CREAM, INK, 1.0); ImageDraw.Draw(im).polygon([(bx - 14, by + 11), (bx - 2, by + 11), (bx - 14, by + 21)], fill=(*CREAM, 255)); paste(im, text_img("HELP", INK, 2, outline=None), bx - 34, by - 11)
            e = t - g("e1", "needs")
            if e > 0:
                y = int(474 + 10 * (1 - ease_out(e / .2))); panel(im, 14, y - 20, 332, 44, CYAN, INK, 1.0); paste(im, text_img("FOLLOW", INK, 2, outline=None), 182, y - 8, "mm"); paste(im, text_img("@PIXEL.ART.MECHANICS", INK, 2, outline=None), 182, y + 12, "mm")
    caption(im, t, AMBER if n == "fuel" else CYAN); return im.convert("RGB")


def make(f):
    b = os.path.join(FR, f"f_{f:05d}")
    with open(b + ".json") as h:
        m = json.load(h)
    return np.asarray(overlay(L.stylise(np.asarray(Image.open(b + ".png").convert("RGB")), m["env"]), f / FPS, m))


def main(a):
    if not os.path.exists(L.PAL) or "--palettes" in a:
        L.palettes()
    if a[0] == "--stills":
        os.makedirs(a[2], exist_ok=True)
        for x in a[1].split(","):
            Image.fromarray(np.kron(make(int(round(float(x) * FPS))), np.ones((3, 3, 1), np.uint8))).save(os.path.join(a[2], f"s_{float(x):06.2f}.png"))
    elif a[0] == "--cover":
        Image.fromarray(np.kron(make(int(.1 * FPS)), np.ones((3, 3, 1), np.uint8))).save(a[1], quality=93)
    elif a[0] == "--video":
        au = a[a.index("--audio") + 1] if "--audio" in a else None; cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + (["-i", au, "-c:a", "aac", "-b:a", "128k", "-ar", "48000"] if au else []) + ["-vf", "scale=1080:1920:flags=neighbor:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-maxrate", "18M", "-bufsize", "18M", "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", a[1]]        # Instagram takes at most 25 Mbps
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with ProcessPoolExecutor(4) as ex:
            for x in ex.map(make, range(int(round(DUR * FPS))), chunksize=8):
                p.stdin.write(x.tobytes())
        p.stdin.close(); p.wait()


if __name__ == "__main__":
    main(sys.argv[1:])
