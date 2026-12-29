"""Pixel-art look, dashboard graphics and captions of "5 dashboard lights", on the frames of pkc_anim/dash_lights.py.

    .venv/bin/python -I pkc_trailer/dash_lights.py --stills 0.2,4.6 out_dir     # some frames, x3
    .venv/bin/python -I pkc_trailer/dash_lights.py --video out.mp4 [--audio mix.wav]
    .venv/bin/python -I pkc_trailer/dash_lights.py --cover cover.png"""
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
from pkc_anim import dash_lights as D  # noqa: E402
from pkc_look.color import bayer, linear_to_oklab, oklab_to_srgb, srgb_to_linear  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, INK, NAVY, WHITE, ease_out, panel, paste, text_img  # noqa: E402

FR = os.path.join(ROOT, "renders/dash_lights/frames"); PAL = os.path.join(ROOT, "renders/dash_lights/palettes.json")
RED, AMBER, GREEN, DIM = (255, 66, 54), (255, 184, 28), (52, 224, 130), (58, 62, 104)
W, H, FPS, S, P, WORD, DUR = D.W, D.H, D.FPS, D.S, D.P, D.WORD, D.DUR


# --------------------------------------------------------------------------------------------------- the look
def grade(rgb):
    lin = srgb_to_linear(rgb.astype(np.float32) / 255); lum = lin.max(-1, keepdims=True); hot = lin * np.clip((lum - .55) / .45, 0, 1)
    lin = lin + .34 * np.stack([gaussian_filter(hot[..., c], 5) + .6 * gaussian_filter(hot[..., c], 13) for c in range(3)], -1)
    lab = linear_to_oklab(np.clip(lin, 0, 4)).astype(np.float32); L = np.clip(.5 + (lab[..., 0] - .5) * 1.10, 0, 1); return np.stack([L, lab[..., 1] * 1.12, lab[..., 2] * 1.12], -1)


def palettes():
    """One fixed set of 56 colours per road, taken from its own frames: no colour changes from frame to frame."""
    by = {}
    for f in sorted(os.listdir(FR)):
        if f.endswith(".json"):
            with open(os.path.join(FR, f)) as h:
                by.setdefault(json.load(h)["env"], []).append(f[:-5])
    out = {}
    for e, fs in by.items():
        pts = np.concatenate([grade(np.asarray(Image.open(os.path.join(FR, f + ".png")).convert("RGB")))[::5, ::5].reshape(-1, 3) for f in fs[::max(len(fs) // 24, 1)]])
        k = np.round(pts / .035).astype(int); _, i, n = np.unique(k, axis=0, return_index=True, return_counts=True); pts = np.repeat(pts[i], np.ceil(n ** .35).astype(int), axis=0)                  # rare colours count too
        c, _ = kmeans2(pts, 56, iter=25, minit="++", seed=2); out[e] = c.tolist()
    with open(PAL, "w") as h:
        json.dump(out, h)


_T = {}


def stylise(rgb, env):
    if env not in _T:
        with open(PAL) as h:
            c = np.array(json.load(h)[env], np.float32)
        _T[env] = (c, cKDTree(c), np.round(np.clip(oklab_to_srgb(c), 0, 1) * 255).astype(np.uint8))
    c, tr, u8 = _T[env]; lab = grade(rgb).reshape(-1, 3); _, nn = tr.query(lab, k=2); a, b = c[nn[:, 0]], c[nn[:, 1]]; seg = b - a; s2 = np.maximum((seg ** 2).sum(-1), 1e-9); t = np.clip(((lab - a) * seg).sum(-1) / s2, 0, 1)
    m = bayer(4); thr = .5 + (np.tile(m, (H // 4 + 1, W // 4 + 1))[:H, :W].ravel() - .5) * .8; return u8[np.where((np.sqrt(s2) < .11) & (t > thr), nn[:, 1], nn[:, 0])].reshape(H, W, 3)


# --------------------------------------------------------------------------------------------------- the lights
def icon_mask(name):
    """48 x 36 pixels, drawn large and reduced without grey."""
    k = 10; im = Image.new("L", (48 * k, 36 * k)); d = ImageDraw.Draw(im); q = lambda *v: [x * k for x in v]; w = int(2.6 * k)
    L = lambda pts, c=255, wd=w: d.line([(x * k, y * k) for x, y in pts], fill=c, width=int(wd), joint="curve")
    Q = lambda pts, c=255: d.polygon([(x * k, y * k) for x, y in pts], fill=c)
    if name == "oil":
        Q([(12, 14), (29, 14), (33, 18), (44, 10), (46, 12), (33, 27), (12, 27)]); d.rectangle(q(18, 9, 23, 14), fill=255); d.rectangle(q(14, 7, 27, 9.6), fill=255); L([(12, 17), (5, 13), (4, 18), (12, 23)]); d.ellipse(q(42.4, 20, 46.6, 26), fill=255); Q([(44.5, 15.5), (42.7, 22), (46.3, 22)])
    elif name == "heat":
        d.rounded_rectangle(q(21, 2, 27, 22), 3 * k, fill=255); d.ellipse(q(18.5, 16, 29.5, 27), fill=255)
        for y in (5, 10, 15):
            d.rectangle(q(27, y, 33, y + 2), fill=255)
        for y in (25, 31):
            L([(x, y + 1.6 * math.sin(x * .62)) for x in np.arange(3, 16.5, .5)]); L([(x, y + 1.6 * math.sin(x * .62)) for x in np.arange(32, 45.5, .5)])
        L([(x, 31 + 1.6 * math.sin(x * .62)) for x in np.arange(14, 34, .5)])
    elif name == "battery":
        d.rectangle(q(5, 9, 43, 31), fill=255); d.rectangle(q(8, 12, 40, 28), fill=0); d.rectangle(q(9, 5, 16, 9), fill=255); d.rectangle(q(32, 5, 39, 9), fill=255); d.rectangle(q(12, 19, 20, 21.6), fill=255); d.rectangle(q(28, 19, 36, 21.6), fill=255); d.rectangle(q(30.7, 16.2, 33.3, 24.4), fill=255)
    elif name == "engine":
        o = [(13, 10), (19, 10), (19, 7), (15, 7), (15, 4), (29, 4), (29, 7), (25, 7), (25, 10), (32, 10), (36, 14), (39, 14), (39, 11), (43, 11), (43, 27), (39, 27), (39, 24), (36, 24), (36, 30), (19, 30), (14, 26), (10, 26), (10, 21), (7, 21), (7, 26), (4, 26), (4, 12), (7, 12), (7, 18), (10, 18), (10, 13)]
        Q(o); Q([(15, 13), (31, 13), (34.5, 16.5), (34, 27), (20, 27), (15.5, 23.5), (12.8, 23.5), (12.8, 15)], 0)
    else:                                                                                                   # the horseshoe: a tyre cut open
        L([(13, 28), (8.5, 20), (9, 12), (14, 4)]); L([(35, 28), (39.5, 20), (39, 12), (34, 4)]); L([(12, 28.6), (36, 28.6)]); [d.rectangle(q(x, 29, x + 2.8, 33), fill=255) for x in (12.5, 18, 23, 28, 33)]; d.rectangle(q(22.4, 7, 25.6, 18), fill=255); d.rectangle(q(22.4, 21, 25.6, 24.2), fill=255)
    return np.asarray(im.resize((48, 36), Image.BOX)) > 118


_I = {}


def icon(name, color, scale=2, lit=True):
    key = (name, color, scale, lit)
    if key not in _I:
        m = _I.setdefault(name, icon_mask(name)) if not isinstance(_I.get(name), np.ndarray) else _I[name]; c = color if lit else DIM; big = np.pad(np.kron(m, np.ones((scale, scale), bool)), 12); a = np.zeros((*big.shape, 4), np.uint8); a[..., :3] = c
        if lit:
            g = np.clip(gaussian_filter(big.astype(np.float32), 4) * 1.5, 0, .75); lv = np.floor(g * 5 + .5) / 5; a[..., 3] = (lv * 190).astype(np.uint8)
        a[big, 3] = 255; a[big, :3] = c
        if lit:                                                                                              # a hot heart
            a[..., :3][big] = np.minimum(np.array(c) + 26, 255)
        _I[key] = Image.fromarray(a, "RGBA")
    return _I[key]


def cluster(im, cx, cy, name, color, lit, pop=1.0, scale=2):
    """The light in its piece of dashboard."""
    w, h = int((48 * scale + 22) * pop), int((36 * scale + 18) * pop); panel(im, cx - w // 2, cy - h // 2, w, h, (10, 12, 28), color if lit else DIM, 1.0)
    if lit:                                                                                                  # a second line, so that it burns
        panel(im, cx - w // 2 - 2, cy - h // 2 - 2, w + 4, h + 4, (10, 12, 28), color, 0.0, False)
    paste(im, icon(name, color, scale, lit), cx, cy, "mm")


# --------------------------------------------------------------------------------------------------- words
def title(im, a, b, cb, t):
    k = ease_out(t / .18); x = int(14 - 30 * (1 - k)); ImageDraw.Draw(im).rectangle([x, 80, x + 2, 95], fill=(*CYAN, 255)); p = text_img(a + " ", WHITE, 2); paste(im, p, x + 5, 76); paste(im, text_img(b, cb, 2), x + 5 + 16 * (len(a) + 1), 76)


def chunks():
    out = []
    for p in D.CLOCK["phrases"]:
        cur = []
        for w in p["words"]:
            if cur and (len(cur) == 4 or len(" ".join(x[0] for x in cur + [w])) > (20 if w[0][-1] in ".,?" else 16) or cur[-1][0][-1] in ".,?"):
                out.append(cur); cur = []
            cur.append(w)
        if len(cur) == 1 and out and out[-1][0][1] >= p["t"] and len(out[-1]) >= 3 and out[-1][-1][0][-1] not in ".,?":
            cur.insert(0, out[-1].pop())                                                                    # never a word alone if it can be helped
        out.append(cur)
    return out


CH = chunks()


def caption(im, t, y=226, hot=CYAN):
    cur = None
    for i, c in enumerate(CH):
        nx = CH[i + 1][0][1] if i + 1 < len(CH) else DUR; end = min(nx, c[-1][2] + .45); end = min([end] + [x for x in S.values() if x > c[-1][1]])        # words never outlive their road
        if c[0][1] - .04 <= t < end - .001:
            cur = c
    if not cur:
        return
    ws = [w[0].upper() for w in cur]; n = len(" ".join(ws)); x = 180 - n * 8; act = max([i for i, w in enumerate(cur) if t >= w[1] - .04] or [0]); dy = -2 if t < cur[0][1] + .04 else 0
    for i, w in enumerate(ws):
        paste(im, text_img(w, hot if i == act else WHITE, 2), x - 4, y + dy); x += 16 * (len(w) + 1)


def label(im, at, xy, txt, color, t):
    """A plate tied to a part of the car."""
    if t < 0:
        return
    k = ease_out(t / .16); w = 16 * len(txt) + 12; h = 25; x, y = int(min(max(xy[0] - w // 2, 8), 342 - w)), xy[1]; d = ImageDraw.Draw(im); ax, ay = map(int, at); bx = min(max(ax, x + 4), x + w - 5); by = y if ay < y else y + h
    ex, ey = int(ax + (bx - ax) * k), int(ay + (by - ay) * k)
    for o, c in ((-1, INK), (2, INK), (0, color), (1, color)):
        d.line([ax + o, ay, ex + o, ey], fill=(*c, 255), width=1)
    d.rectangle([ax - 4, ay - 4, ax + 4, ay + 4], fill=(*INK, 255)); d.rectangle([ax - 3, ay - 3, ax + 3, ay + 3], fill=(*color, 255)); d.rectangle([ax - 1, ay - 1, ax + 1, ay + 1], fill=(*WHITE, 255))
    if k > .6:
        panel(im, x, y, w, h, NAVY, color, 1.0); paste(im, text_img(txt, WHITE, 2, outline=None), x + 3, y + 2)


def chip(im, cx, y, txt, color, t, mark=None):
    if t < 0:
        return
    m = 20 if mark else 0; w = 16 * len(txt) + 12 + m; y = int(y + 10 * (1 - ease_out(t / .15))); x = cx - w // 2; panel(im, x, y, w, 25, NAVY, color, 1.0); paste(im, text_img(txt, WHITE, 2, outline=None), x + 3 + m, y + 2)
    if mark:
        d = ImageDraw.Draw(im); d.rectangle([x + 5, y + 5, x + 19, y + 19], fill=(*color, 255)); [d.line([x + 8, y + 12 + o, x + 11, y + 15 + o, x + 16, y + 9 + o], fill=(*INK, 255)) for o in (0, 1)]


def stamp(im, cx, cy, txt, color, t, scale=4):
    if t < 0:
        return
    s = scale + (1 if t < .05 else 0); paste(im, text_img(txt, color, s), cx, cy, "mm")


def no_sign(im, cx, cy, r=11):
    d = ImageDraw.Draw(im); d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], fill=(*INK, 255)); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*WHITE, 255), outline=(*RED, 255), width=3); d.line([cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7], fill=(*RED, 255), width=3)


LIGHT = {"oil": RED, "heat": RED, "battery": RED, "engine": AMBER, "tire": AMBER}; ORDER = list(LIGHT)
TITLES = {"oil": ("OIL", "PRESSURE", RED), "heat": ("ENGINE", "TEMPERATURE", RED), "battery": ("CHARGING", "SYSTEM", RED), "engine": ("CHECK", "ENGINE", AMBER), "tire": ("TIRE", "PRESSURE", AMBER)}


def bar(im, y, lit, t):
    """The five lights side by side."""
    for i, n in enumerate(ORDER):
        on = lit.get(n, 0); x = 12 + 63 * i; panel(im, x, y, 58, 44, (10, 12, 28), LIGHT[n] if on else DIM, 1.0); paste(im, icon(n, LIGHT[n], 1, bool(on)), x + 29, y + 22, "mm")


def overlay(rgb, t, meta):
    im = Image.fromarray(rgb).convert("RGBA"); n = meta["shot"]; at = meta["at"]; u = t - S[n]; blink = (t * 2.6) % 1 < .55; g = lambda *k: WORD[k]
    top = np.asarray(im).copy(); f = np.clip((150 - np.arange(H)) / 150, 0, 1)[:, None] * .45; top[..., :3] = (top[..., :3] * (1 - f[..., None])).astype(np.uint8); im = Image.fromarray(top, "RGBA")
    if n in TITLES:
        title(im, *TITLES[n], u + (n == "oil")); lit = True if n != "engine" or t < P["d3"] else (t * 3.6) % 1 < .55; pop = 1.0 if n == "oil" else 1 + .22 * (1 - ease_out(u / .15)); cluster(im, 180, 164, n, LIGHT[n], lit, pop); paste(im, text_img(f"{ORDER.index(n) + 1}/5", WHITE, 3), 288, 164, "mm")
    if n == "oil":
        if t < P["a2"] - .1:
            stamp(im, 180, 470, "STOP", RED, t - g("a1b", "stop"), 5)
        label(im, at["pan"], (120, 474), "NO OIL", RED, t - g("a2", "oil"))
    elif n == "heat":
        if t < P["b5"] - .1:
            label(im, at["radiator"], (180, 474), "OVERHEATING", RED, (t - g("b2", "overheating")) if t < P["b3"] else -1); chip(im, 180, 452, "PULL OVER", GREEN, t - P["b3"], True); chip(im, 180, 481, "ENGINE OFF", GREEN, t - P["b4"], True)
        else:
            label(im, at["cap"], (180, 474), "NEVER OPEN HOT", RED, t - g("b5", "never"))
            if t > g("b5", "open"):
                no_sign(im, int(at["cap"][0]), int(at["cap"][1]))
    elif n == "battery":
        if t < P["c3"] - .1:
            label(im, at["battery"], (110, 466), "NOT GUILTY", GREEN, t - g("c2", "not"))
        elif t < P["c4"]:
            label(im, at["alternator"], (220, 462), "ALTERNATOR", RED, t - g("c3", "alternator"))
            if t > g("c3", "charging"):
                paste(im, text_img("NOT CHARGING", RED, 1), 220, 496, "mm")
        else:
            v = 12.6 - 2.4 * D.sm(t, P["c4"] + .2, S["engine"] - .2); c = GREEN if v > 12 else AMBER if v > 11.2 else RED; panel(im, 104, 452, 152, 40, NAVY, c, 1.0); paste(im, text_img(f"{v:4.1f} V", c, 2, outline=None), 116, 456)
            [ImageDraw.Draw(im).rectangle([112 + 14 * i, 480, 122 + 14 * i, 486], fill=(*(c if i < (v - 10) / 2.6 * 10 else DIM), 255)) for i in range(10)]
    elif n == "engine":
        chip(im, 180, 470, "BOOK A CHECK", AMBER, (t - g("d2", "steady")) if t < P["d3"] - .1 else -1)
        label(im, at["cyl"], (180, 256), "MISFIRE", RED, (t - g("d4", "misfiring")) if t < g("d4", "can") else -1); label(im, at["cat"], (180, 470), "CATALYTIC CONVERTER", RED, t - g("d4", "cook"))
    elif n == "tire":
        if t < P["e3"]:
            label(im, at["tyre"], (150, 470), "LOW ON AIR", AMBER, t - g("e2", "tires"))
        else:
            chip(im, 180, 470, "ADD AIR FIRST", GREEN, t - P["e3"], True)
    elif n == "recap":
        if t < D.R1:
            i = min(int((t - D.R0) / D.CUT), 4); title(im, *(("FIVE", "LIGHTS", CYAN) if t < P["f2"] - .1 else ("ONE", "RULE", CYAN)), 1); bar(im, 440, {k: j <= i for j, k in enumerate(ORDER)}, t)
        elif t < P["f5"] - .1:
            title(im, "RED =", "STOP", RED, t - D.R1); bar(im, 440, {"oil": 1, "heat": 1, "battery": 1, "engine": blink}, t); stamp(im, 180, 170, "STOP", RED, t - P["f4"], 6)
        else:
            title(im, "YELLOW =", "SOON", AMBER, t - P["f5"] + .1); bar(im, 440, {"engine": 1, "tire": 1}, t)
    else:
        for i, k in enumerate(ORDER):
            q = (t * 2.2 + i * .37) % 1 < .7; x, y = ((62, 180, 298)[i], 112) if i < 3 else ((121, 239)[i - 3], 164); panel(im, x - 29, y - 22, 58, 44, (10, 12, 28), LIGHT[k] if q else DIM, 1.0); paste(im, icon(k, LIGHT[k], 1, q), x, y, "mm")
        z = t - g("g1", "ignores")
        if z > 0:
            bx, by = int(at["roof"][0]) + 10, int(at["roof"][1]) - 34 + int(2 * math.sin(t * 7)); panel(im, bx - 102, by - 13, 204, 25, CREAM, INK, 1.0); ImageDraw.Draw(im).polygon([(bx - 14, by + 11), (bx - 2, by + 11), (bx - 14, by + 21)], fill=(*CREAM, 255)); paste(im, text_img("THIS IS FINE", INK, 2, outline=None), bx - 100, by - 11)
        e = t - WORD["g1", "them"] - .1
        if e > 0:
            y = int(474 + 10 * (1 - ease_out(e / .2))); panel(im, 14, y - 20, 332, 44, CYAN, INK, 1.0); paste(im, text_img("FOLLOW", INK, 2, outline=None), 182, y - 8, "mm"); paste(im, text_img("@PIXEL.ART.MECHANICS", INK, 2, outline=None), 182, y + 12, "mm")
    caption(im, t, 226, {"engine": AMBER, "tire": AMBER}.get(n, CYAN)); return im.convert("RGB")


def make(f):
    b = os.path.join(FR, f"f_{f:05d}")
    with open(b + ".json") as h:
        m = json.load(h)
    return np.asarray(overlay(stylise(np.asarray(Image.open(b + ".png").convert("RGB")), m["env"]), f / FPS, m))


def main(a):
    if not os.path.exists(PAL) or "--palettes" in a:
        palettes()
    if a[0] == "--stills":
        os.makedirs(a[2], exist_ok=True)
        for x in [x for x in a[1].split(",") if os.path.exists(os.path.join(FR, f"f_{int(round(float(x) * FPS)):05d}.json"))]:
            Image.fromarray(np.kron(make(int(round(float(x) * FPS))), np.ones((3, 3, 1), np.uint8))).save(os.path.join(a[2], f"s_{float(x):06.2f}.png"))
    elif a[0] == "--cover":
        b = os.path.join(FR, f"f_{int(38.2 * FPS):05d}")
        im = Image.fromarray(stylise(np.asarray(Image.open(b + ".png").convert("RGB")), "coast")).convert("RGBA"); panel(im, 20, 122, 320, 76, (232, 51, 58), WHITE, 1.0); paste(im, text_img("5 LIGHTS", WHITE, 4, outline=None), 184, 148, "mm"); paste(im, text_img("WHICH ONE IS ON?", (255, 217, 59), 2, outline=None), 182, 182, "mm")
        for i, k in enumerate(ORDER):
            panel(im, 12 + 68 * i, 212, 62, 48, (10, 12, 28), LIGHT[k], 1.0); paste(im, icon(k, LIGHT[k], 1), 43 + 68 * i, 236, "mm")
        Image.fromarray(np.kron(np.asarray(im.convert("RGB")), np.ones((3, 3, 1), np.uint8))).save(a[1])
    elif a[0] == "--video":
        au = a[a.index("--audio") + 1] if "--audio" in a else None; cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + (["-i", au, "-c:a", "aac", "-b:a", "256k"] if au else []) + ["-vf", "scale=1080:1920:flags=neighbor:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-maxrate", "40M", "-bufsize", "60M", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", a[1]]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        with ProcessPoolExecutor(4) as ex:
            for x in ex.map(make, range(int(round(DUR * FPS))), chunksize=8):
                p.stdin.write(x.tobytes())
        p.stdin.close(); p.wait()


if __name__ == "__main__":
    main(sys.argv[1:])
