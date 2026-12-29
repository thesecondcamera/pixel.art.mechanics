"""Pixel-art look, captions and labels of "Why does a kart spit fire?", on the frames of pkc_anim/fire_kart.py.

    .venv/bin/python -I pkc_trailer/fire_kart.py --stills 0.2,4.6 out_dir     # some frames, x3
    .venv/bin/python -I pkc_trailer/fire_kart.py --video out.mp4 [--audio mix.wav] [--palettes]
    .venv/bin/python -I pkc_trailer/fire_kart.py --cover cover.png"""
from __future__ import annotations
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.cluster.vq import kmeans2
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim import fire_kart as D  # noqa: E402
from pkc_look.color import bayer, linear_to_oklab, oklab_to_srgb, srgb_to_linear  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, INK, NAVY, WHITE, ease_out, panel, paste, text_img  # noqa: E402

FR = os.environ.get("FIRE_FRAMES", os.path.join(ROOT, "renders/fire_kart/frames")); PAL = os.path.join(FR, "palettes.json"); os.makedirs(os.path.join(ROOT, "renders/fire_kart"), exist_ok=True)
RED, FIRE, AMBER, DIM, GREEN = (255, 66, 54), (255, 122, 30), (255, 200, 40), (58, 62, 104), (52, 224, 130)
W, H, FPS, P, E, WORD, DUR = D.W, D.H, D.FPS, D.P, D.E, D.WORD, D.DUR


# --------------------------------------------------------------------------------------------------- the look
def grade(rgb):
    lin = srgb_to_linear(rgb.astype(np.float32) / 255); lum = lin.max(-1, keepdims=True); hot = lin * np.clip((lum - .55) / .45, 0, 1)
    lin = lin + .26 * np.stack([gaussian_filter(hot[..., c], 5) + .6 * gaussian_filter(hot[..., c], 13) for c in range(3)], -1)
    lab = linear_to_oklab(np.clip(lin, 0, 4)).astype(np.float32); L = np.clip(.5 + (lab[..., 0] - .5) * 1.10, 0, 1); return np.stack([L, lab[..., 1] * 1.12, lab[..., 2] * 1.12], -1)


def palettes():
    """One fixed set of 60 colours for the track and one for the cutaway: no colour changes from frame to frame."""
    by = {}
    for f in sorted(os.listdir(FR)):
        if f.startswith("f_") and f.endswith(".json"):
            with open(os.path.join(FR, f)) as h:
                by.setdefault(json.load(h)["env"], []).append(f[:-5])
    out = {}
    for e, fs in by.items():
        pts = np.concatenate([grade(np.asarray(Image.open(os.path.join(FR, f + ".png")).convert("RGB")))[::5, ::5].reshape(-1, 3) for f in fs[::max(len(fs) // 26, 1)]])
        k = np.round(pts / .035).astype(int); _, i, n = np.unique(k, axis=0, return_index=True, return_counts=True); pts = np.repeat(pts[i], np.ceil(n ** .35).astype(int), axis=0); c, _ = kmeans2(pts, 60, iter=25, minit="++", seed=2); out[e] = c.tolist()
    with open(PAL, "w") as h:
        json.dump(out, h)


_T = {}


def stylise(rgb, env):
    if env not in _T:
        with open(PAL) as h:
            c = np.array(json.load(h)[env], np.float32)
        _T[env] = (c, cKDTree(c), np.round(np.clip(oklab_to_srgb(c), 0, 1) * 255).astype(np.uint8))
    c, tr, u8 = _T[env]; lab = grade(rgb).reshape(-1, 3); _, nn = tr.query(lab, k=2); a, b = c[nn[:, 0]], c[nn[:, 1]]; seg = b - a; s2 = np.maximum((seg ** 2).sum(-1), 1e-9); t = np.clip(((lab - a) * seg).sum(-1) / s2, 0, 1)
    thr = .5 + (np.tile(bayer(4), (H // 4 + 1, W // 4 + 1))[:H, :W].ravel() - .5) * .8; return u8[np.where((np.sqrt(s2) < .11) & (t > thr), nn[:, 1], nn[:, 0])].reshape(H, W, 3)


# --------------------------------------------------------------------------------------------------- words
def chunks():
    out = []
    for p in D.CLOCK["phrases"]:
        cur = []
        for w in p["words"]:
            if cur and (len(cur) == 4 or len(" ".join(x[0] for x in cur + [w])) > (20 if w[0][-1] in ".,?" else 16) or cur[-1][0][-1] in ".,?"):
                out.append(cur); cur = []
            cur.append(w)
        if len(cur) == 1 and out and out[-1][0][1] >= p["t"] and len(out[-1]) >= 3 and out[-1][-1][0][-1] not in ".,?":
            cur.insert(0, out[-1].pop())
        out.append(cur)
    return out


CH = chunks()


def caption(im, t, y=474):
    cur = None
    for i, c in enumerate(CH):
        nx = CH[i + 1][0][1] if i + 1 < len(CH) else DUR + 1; end = min(nx, c[-1][2] + .40)
        if c[0][1] - .04 <= t < end - .001 or (i == 0 and t < c[0][1]):
            cur = c
    if not cur:
        return
    ws = [w[0].upper() for w in cur]; n = len(" ".join(ws)); x = 180 - n * 8; act = max([i for i, w in enumerate(cur) if t >= w[1] - .04] or [0]); dy = -2 if cur[0][1] < t < cur[0][1] + .04 else 0
    for i, w in enumerate(ws):
        paste(im, text_img(w, (FIRE if w.strip(".,") in ("FIRE", "FUEL", "BOOM", "HOT", "BANG", "OFF") else CYAN) if i == act else WHITE, 2), x - 4, y + dy); x += 16 * (len(w) + 1)


def title(im, t):
    """The question, from the first frame to the last."""
    for i, (a, c) in enumerate((("WHY DOES A KART", WHITE), ("SPIT FIRE?", FIRE))):
        s = (2, 3)[i]; paste(im, text_img(a, c, s), 180, (92, 119)[i], "mm")


def label(im, at, xy, txt, color, t):
    if t < 0:
        return
    k = ease_out(t / .16); w = 16 * len(txt) + 12; h = 25; x, y = int(min(max(xy[0] - w // 2, 8), 352 - w)), xy[1]; d = ImageDraw.Draw(im); ax, ay = map(int, at); bx = min(max(ax, x + 4), x + w - 5); by = y if ay < y else y + h
    ex, ey = int(ax + (bx - ax) * k), int(ay + (by - ay) * k)
    for o, c in ((-1, INK), (2, INK), (0, color), (1, color)):
        d.line([ax + o, ay, ex + o, ey], fill=(*c, 255), width=1)
    d.rectangle([ax - 4, ay - 4, ax + 4, ay + 4], fill=(*INK, 255)); d.rectangle([ax - 3, ay - 3, ax + 3, ay + 3], fill=(*color, 255)); d.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=(*WHITE, 255))
    if k > .6:
        panel(im, x, y, w, h, NAVY, color, 1.0); paste(im, text_img(txt, WHITE, 2, outline=None), x + 3, y + 2)


def chip(im, cx, y, txt, color, t, fill=NAVY, ink=WHITE):
    if t < 0:
        return
    w = 16 * len(txt) + 12; y = int(y + 10 * (1 - ease_out(t / .15))); x = cx - w // 2; panel(im, x, y, w, 25, fill, color, 1.0); paste(im, text_img(txt, ink, 2, outline=None), x + 3, y + 2)


def pedal(im, thr, t):
    """The gas gauge: ten bars, full or empty."""
    x, y = 14, 146; c = GREEN if thr > .5 else RED; n = int(round(thr * 8)); panel(im, x, y, 132, 25, NAVY, c, 1.0); paste(im, text_img("GAS", WHITE, 2, outline=None), x + 2, y + 2); d = ImageDraw.Draw(im)
    if n == 0 and (t * 3) % 1 < .6:
        paste(im, text_img("OFF", RED, 2, outline=None), x + 70, y + 2)
    for i in range(8 if n else 0):
        d.rectangle([x + 58 + 9 * i, y + 6, x + 64 + 9 * i, y + 18], fill=(*(c if i < n else DIM), 255))


def legend(im, t):
    if t < 0:
        return
    k = ease_out(t / .2); y = int(438 + 8 * (1 - k)); d = ImageDraw.Draw(im)
    for x, c, s in ((20, CYAN, "AIR"), (262, AMBER, "FUEL")):
        d.ellipse([x - 1, y - 1, x + 13, y + 13], fill=(*INK, 255)); d.ellipse([x, y, x + 12, y + 12], fill=(*c, 255)); paste(im, text_img(s, c, 2), x + 16, y - 6)


def burst(im, at, t):
    """BOOM, one step at a time like a comic."""
    if not 0 <= t < .62:
        return
    s = 7 if t < .05 else 6; paste(im, text_img("BOOM", AMBER if int(t * 30) % 4 < 2 and t < .2 else WHITE, s), 180, 196, "mm")


def overlay(rgb, t, m):
    im = Image.fromarray(rgb).convert("RGBA"); at = m["at"]; g = lambda *k: WORD[k]   # noqa: E731
    top = np.asarray(im).copy(); f = np.clip((165 - np.arange(H)) / 165, 0, 1)[:, None] * .40; top[..., :3] = (top[..., :3] * (1 - f[..., None])).astype(np.uint8)
    if D.BOOM <= t < D.BOOM + .07:                                                                           # two white frames
        top[..., :3] = (top[..., :3] * .35 + np.array((255, 236, 170)) * .65).astype(np.uint8)
    im = Image.fromarray(top, "RGBA"); title(im, t)
    if t < P["a3"] - .1 or P["b1"] <= t < P["c4"]:
        pedal(im, m["throttle"], t)
    if D.FZ <= t < P["b1"] - .1:
        chip(im, 180, 180, "TIME: PAUSED", CYAN, t - D.FZ)
    if P["b1"] <= t < P["b5"] - .1:
        legend(im, t - P["b2"])
    if P["b5"] <= t < P["c1"] - .05:
        label(im, at["throttle"], (246, 178), "SHUT", RED, t - D.LIFT - .12); legend(im, t - P["b6"])
    if t < P["c4"]:
        label(im, at["plug"], (92, 176) if t < P["b5"] else (180, 176), "SPARK" if t < P["b5"] else "NO BANG", AMBER if t < P["b5"] else RED, (t - g("b3", "spark") if t < P["b4"] else -1) if t < P["b5"] else t - g("c2", "nothing"))
    if P["c4"] <= t < P["d1"]:
        label(im, at["ex"], (180, 178), "UNBURNED FUEL", AMBER, (t - g("c4", "leaves")) if t < P["c5"] else -1); chip(im, 180, 180, "SCORCHING HOT", RED, t - g("c5", "scorching"))
    if P["d1"] <= t < D.BOOM:
        label(im, at["tail"], (180, 180), "FRESH AIR", CYAN, t - g("d1", "fresh"))
    burst(im, at["flame"], t - D.BOOM)
    if P["e1"] <= t < P["e4"] - .05:
        chip(im, 180, 176, "NOT POWER", RED, (t - g("e1", "not")) if t < g("e2", "wasted") else -1); chip(im, 180, 176, "WASTED FUEL", AMBER, t - g("e2", "wasted"))
    if P["e4"] <= t < E["e4"] + .30:
        chip(im, 180, 176, "SEND IT TO THEM", AMBER, t - P["e4"], AMBER, INK)
        if g("e4", "does") < t < g("e4", "same") + .08:
            x, y = int(min(max(at["helmet"][0] + 26, 84), 270)), int(at["helmet"][1]) - 40; panel(im, x - 74, y - 13, 148, 25, CREAM, INK, 1.0); ImageDraw.Draw(im).polygon([(x - 40, y + 11), (x - 26, y + 11), (x - 40, y + 21)], fill=(*CREAM, 255)); paste(im, text_img("MEDIUM..." if t < g("e4", "exactly") else "WELL DONE", INK, 2, outline=None), x - 73, y - 11)
    caption(im, t); return im.convert("RGB")


def make(f):
    b = os.path.join(FR, f"f_{f:05d}")
    with open(b + ".json") as h:
        m = json.load(h)
    return np.asarray(overlay(stylise(np.asarray(Image.open(b + ".png").convert("RGB")), m["env"]), f / FPS, m))


big = lambda a: Image.fromarray(np.kron(a, np.ones((3, 3, 1), np.uint8)))   # noqa: E731


def main(a):
    if not os.path.exists(PAL) or "--palettes" in a:
        palettes()
    if a[0] == "--stills":
        os.makedirs(a[2], exist_ok=True)
        for x in a[1].split(","):
            f = int(round(float(x) * FPS))
            if os.path.exists(os.path.join(FR, f"f_{f:05d}.json")):
                big(make(f)).save(os.path.join(a[2], f"s_{float(x):06.2f}.png"))
    elif a[0] == "--cover":
        b = os.path.join(FR, f"f_{int(round((D.BOOM + .20) * FPS)):05d}"); im = Image.fromarray(stylise(np.asarray(Image.open(b + ".png").convert("RGB")), "day")).convert("RGBA")
        panel(im, 14, 126, 332, 98, NAVY, FIRE, 1.0); paste(im, text_img("WHY DO KARTS", WHITE, 2, outline=None), 182, 148, "mm"); paste(im, text_img("SPIT", FIRE, 4, outline=None), 92, 190, "mm"); paste(im, text_img("FIRE?", AMBER, 4, outline=None), 258, 190, "mm"); big(np.asarray(im.convert("RGB"))).save(a[1])
    elif a[0] == "--video":
        au = a[a.index("--audio") + 1] if "--audio" in a else None; cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + (["-i", au, "-c:a", "aac", "-b:a", "256k"] if au else []) + ["-vf", "scale=1080:1920:flags=neighbor:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-maxrate", "40M", "-bufsize", "60M", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", a[1]]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with ProcessPoolExecutor(4) as ex:
            for x in ex.map(make, range(int(round(DUR * FPS))), chunksize=8):
                p.stdin.write(x.tobytes())
        p.stdin.close(); p.wait()


if __name__ == "__main__":
    main(sys.argv[1:])
