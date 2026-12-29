"""Puts "Race 6: entries open" together: the filmed game (frames in FILM), titles, captions, points.
    python -I pkc_trailer/race6_open.py --film DIR --still 9.2 out.png | --part 0/4 --out DIR | --cover out.png"""
import argparse
import glob
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H, FPS = 1080, 1920, 60
C = json.load(open(os.path.join(ROOT, "renders/race6_open/audio/clock.json"))); DUR = C["duration"]; L = {x["id"]: x for x in C["lines"]}; T = lambda i: L[i]["t"]          # noqa: E731
WORDS = [(w, t, x["id"]) for x in C["lines"] for w, t in x["words"]]
ap = argparse.ArgumentParser(); ap.add_argument("--film"); ap.add_argument("--still", nargs="*"); ap.add_argument("--part"); ap.add_argument("--out"); ap.add_argument("--cover"); A = ap.parse_args()
INK, CREAM, YEL, RED, GRN, CYA, ORA = "#050919", "#F4F0E0", "#FFD93B", "#E8333A", "#2FCB5A", "#10F0F0", "#FF7A2B"
_f = {}


def font(s, k="p"):
    if (s, k) not in _f:
        _f[s, k] = ImageFont.truetype(os.path.join(ROOT, "assets/fonts", {"p": "PressStart2P-Regular.ttf", "s": "Silkscreen-Bold.ttf"}[k]), s)
    return _f[s, k]


def text(im, xy, s, size, fill=CREAM, k="p", anchor="mm", edge=None, shadow=True):
    d = ImageDraw.Draw(im); e = max(4, size // 8) if edge is None else edge; x, y = xy; f = font(size, k)
    if shadow:
        d.text((x, y + e), s, font=f, fill=INK, anchor=anchor, stroke_width=e, stroke_fill=INK)
    d.text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=e, stroke_fill=INK)


def back(u):
    """0..1 with a little overshoot."""
    u = min(max(u, 0), 1); return 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2


def ease(u):
    u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


def sprite(im, s, cx, cy, scale=1.0, rot=0):
    if scale <= .02:
        return
    if scale != 1:
        s = s.resize((max(1, round(s.width * scale)), max(1, round(s.height * scale))), Image.NEAREST)
    if rot:
        s = s.rotate(rot, expand=True, resample=Image.BICUBIC)
    im.paste(s, (round(cx - s.width / 2), round(cy - s.height / 2)), s)


CNT, _c = {}, {}


def film(tag, u, fps=60):
    if tag not in CNT:
        CNT[tag] = sorted(glob.glob(f"{A.film}/{tag}/*.jpg"))
    n = CNT[tag]; p = n[min(max(int(u * fps + 1e-4), 0), len(n) - 1)]
    if p not in _c:
        if len(_c) > 8:
            _c.clear()
        _c[p] = Image.open(p).convert("RGB")
    im = _c[p]; return im.copy()


def night(im):
    return Image.fromarray(np.clip(255 * (np.asarray(im, np.float32) / 255) ** .84 * 1.06, 0, 255).astype(np.uint8))


# ---- the cuts: name, from, how to draw the picture under everything
w = {k: t for k, t, i in WORDS if i in ("a1", "a2")}
CUT = [("a1", 0.0), ("a2", w["PLACE"]), ("a3", 1.32), ("a4", 1.95), ("b1", T("b1") - .03), ("v1", T("b2")), ("joust", T("b3") - .02), ("pull", T("c1") - .04), ("d1", T("d1") - .04), ("d2", T("d2")), ("d3", T("d3") - .02),
       ("d4", T("d4") - .06), ("phone", T("e1") - .08), ("strips", T("f1") - .08), ("g", T("g1") - .06), ("h", T("h1") - .08), ("end", DUR)]
NEON = {"a2", "a4", "d2", "d3", "d4"}
PIS = json.load(open(os.path.join(ROOT, "renders/race6_open/piston.json")))
FINAL = {"sm": ("REEL CIRCUIT", 7), "sp": ("PISTON VILLAGE", 9), "sn": ("NEON CITY", 12)}


def card(s, label="YOU COMMENT", sent=False, full=None):
    c = Image.new("RGBA", (920, 176), (0, 0, 0, 0)); d = ImageDraw.Draw(c); d.rectangle((0, 0, 919, 175), fill=INK); d.rectangle((8, 8, 911, 167), fill=CREAM); d.rectangle((24, 28, 143, 147), fill="#FF5FB2"); d.text((84, 90), "Y", font=font(72), fill=INK, anchor="mm")
    d.text((168, 26), label, font=font(30, "s"), fill="#6b6480"); n = len(full or s); z = 60 if n <= 9 else 40 if n <= 16 else 36; d.text((168, 114), s, font=font(z), fill=INK, anchor="lm")
    if sent:
        d.rectangle((728, 44, 890, 132), fill=GRN); d.text((809, 86), "SENT", font=font(34), fill=INK, anchor="mm")
    return c


def typed(s, t, t0, d):
    n = int(np.clip((t - t0) / d, 0, 1) * len(s)); return s[:n] + ("_" if n < len(s) or int(t * 4) % 2 else "")


def redbox(im, y=250, k=1.0):
    b = Image.new("RGBA", (924, 300), CREAM); d = ImageDraw.Draw(b); d.rectangle((10, 10, 913, 289), fill=RED); d.text((466, 116), "RACE 6", font=font(116), fill="#fff", anchor="mm"); d.text((466, 226), "ENTRIES OPEN", font=font(56), fill=YEL, anchor="mm"); sprite(im, b, 540, y + 150, k)


def caption(im, t, y=1530):
    """Two or three words at a time, the one being said in yellow."""
    G = groups()
    for g in G:
        if g[0][1] - .03 <= t < g[-1][3]:
            size = 58; f = font(size); ws = [q[0] for q in g]; wd = [f.getlength(x) for x in ws]; sp = 40; tot = sum(wd) + sp * (len(ws) - 1)
            if tot > 960:
                size = int(size * 960 / tot); f = font(size); wd = [f.getlength(x) for x in ws]; sp = 32; tot = sum(wd) + sp * (len(ws) - 1)
            x = 540 - tot / 2
            for (s, t0, t1, _, i), wi in zip(g, wd):
                on = t0 - .03 <= t < t1; col = YEL if on else CREAM; pop = 4 if on and t - t0 < .08 else 0
                if s.startswith("DONE"):
                    return
                text(im, (x, y - pop), s, size, col, anchor="lm", edge=8); x += wi + sp
            return


_g = None


def groups():
    global _g
    if _g is None:
        _g = []
        for x in C["lines"]:
            if x["id"] == "a1":
                continue
            ws = x["words"]; cur = []
            for k, (s, t0) in enumerate(ws):
                t1 = ws[k + 1][1] if k + 1 < len(ws) else x["end"]; cur.append([s, t0, t1, 0, x["id"]]); n = sum(len(c[0]) + 1 for c in cur); nxt = len(ws[k + 1][0]) if k + 1 < len(ws) else 0
                if len(cur) == 3 or n + nxt > 16 or k + 1 == len(ws):
                    _g.append(cur); cur = []
        for a, b in zip(_g, _g[1:]):
            a[-1][3] = min(b[0][1] - .03, a[-1][2] + .35)
        _g[-1][-1][3] = DUR
    return _g


def piston_lines(im, u, t):
    """The road seen from above, drawn over the picture once the camera has stopped."""
    a = (t - T("c2") + .06) / .55
    if a <= 0:
        return
    Hc = 1080 - max(0, u - 1.2) * 22; dy = 75 * math.sin(2 * math.pi * 1.7 * (t - T("c3"))) * min(1, (t - T("c3")) / .1) if t > T("c3") else 0; k = 960 / math.tan(math.radians(30)) / Hc; n = len(PIS["x"]); m = max(2, int(n * min(1, a))); pts = [(540 + x * k, 960 + dy + (z - 68.7) * k) for x, z in zip(PIS["x"][:m], PIS["z"][:m])]
    if a >= 1:
        pts.append(pts[0]); pts.append(pts[1])
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if a >= 1:
        d.polygon(pts, fill=(16, 240, 240, int(70 * min(1, (a - 1) * 4))))
    d.line(pts, fill=CYA, width=26, joint="curve"); gl = lay.filter(ImageFilter.GaussianBlur(20)); d.line(pts, fill="#ffffff", width=9, joint="curve"); im.paste(gl, (0, 0), gl); im.paste(gl, (0, 0), gl); im.paste(lay, (0, 0), lay)
    if t > T("c2") + .75:
        for i, (s, x, y, tx, ty) in enumerate((("RINGS", 206, 330, 330, 560), ("PIN", 880, 960, 610, 745), ("ROD", 860, 1230, 640, 1140))):
            q = (t - T("c2") - .75 - i * .13) / .16
            if q > 0:
                ImageDraw.Draw(im).line((x, y, tx, ty + dy), fill=INK, width=14); ImageDraw.Draw(im).line((x, y, tx, ty + dy), fill=YEL, width=7); text(im, (x, y), s, round(44 * max(.1, back(q))), YEL)


def phone(im, t, t0, t1):
    mid = (t0 + t1) / 2; tag = "ph1" if t < mid else "ph2"; u = t - (t0 if t < mid else mid); s = film(tag, u, 30); bg = s.resize((W * 3, H), Image.BILINEAR).crop((W, 0, 2 * W, H)).filter(ImageFilter.GaussianBlur(28)); bg = ImageEnhance.Brightness(bg).enhance(.55); im.paste(bg, (0, 0))
    if tag == "ph2":
        s = night(s)
    pw, ph = 980, round(980 * s.height / s.width); s = s.resize((pw, ph), Image.LANCZOS); f = Image.new("RGBA", (pw + 72, ph + 56), (0, 0, 0, 0)); d = ImageDraw.Draw(f); d.rounded_rectangle((0, 0, pw + 71, ph + 55), 62, fill="#c8d0dc"); d.rounded_rectangle((6, 6, pw + 65, ph + 49), 57, fill="#0a0d1c")
    m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), 34, fill=255); f.paste(s, (36, 28), m); q = back((t - t0) / .22); sprite(im, f, 540, 900 + (1 - q) * 700, 1, 90 * (1 - min(1, (t - t0) / .22)))
    text(im, (540, 390), "PLAY IT", 104, CREAM); text(im, (540, 520), "RIGHT NOW", 84, YEL)
    if t > t0 + .5:
        text(im, (540, 1270), "FREE. NO APP. LINK IN BIO", 36, CYA)


def strips(im, t, t0):
    ImageDraw.Draw(im).rectangle((0, 0, W, H), fill="#0b1030"); four = ease((t - T("f7") + .05) / .25); y0, tot = 372, 960; h = round(tot / (3 + four)); add = (t - T("f5")) / .5; done = T("f3") + .1; F4 = [T("f3") + .55, T("f4") + .1, T("f4") + .55]
    for i, k in enumerate(("sm", "sp", "sn")):
        inn = back((t - t0 - .09 * i) / .25); s = film(k, t - t0)
        if s.width != W:
            s = s.resize((W, round(s.height * W / s.width)), Image.NEAREST)
        if k == "sn":
            s = night(s)
        hh = h - 12; c = (s.height - hh) // 2 + round(18 * (1 - four)); c = min(max(c, 0), s.height - hh); s = s.crop((0, c, W, c + hh)); y = y0 + i * h; x = round((1 - inn) * W * (1 if i % 2 else -1)); im.paste(s, (x, y)); d = ImageDraw.Draw(im); d.rectangle((x, y - 6, x + W, y), fill=CREAM)
        n, p = FINAL[k]; d.rectangle((x, y, x + 24 + font(30).getlength(n) + 24, y + 58), fill=INK); d.text((x + 24, y + 32), n, font=font(30), fill=CREAM, anchor="lm"); q = (t - F4[i]) / .16
        if q > 0:
            z = max(.1, back(q)); text(im, (x + 860, y + h / 2 + 12), f"+{p}", round(92 * z), YEL)
    if four > .02:
        y = y0 + 3 * h; s = film("h2", .5).crop((0, 860, W, 860 + h)); im.paste(s, (0, y + round((1 - four) * 260))); text(im, (400, y + h / 2 + (1 - four) * 260), "TRACK 4 = ?", 52, CREAM); text(im, (860, y + h / 2 + 6 + (1 - four) * 260), "+?", 92, YEL)
    d = ImageDraw.Draw(im); y = y0 + tot + 2; d.rectangle((0, y - 6, W, H), fill="#0b1030"); d.rectangle((0, y - 6, W, y), fill=CREAM); d.rectangle((0, 0, W, y0 - 6), fill="#0b1030"); d.rectangle((0, y0 - 6, W, y0), fill=CREAM)
    if t < done:
        text(im, (540, 296), "3 TRACKS, 3 SCORES", 52, CREAM)
    elif t < T("f5"):
        text(im, (540, 262), "SLOWEST LAP = 1 POINT", 42, CREAM); text(im, (540, 328), "FASTEST LAP = THE MOST", 42, YEL)
    elif t < T("f7"):
        text(im, (540, 296), "7 + 9 + 12 = 28", 58, YEL); text(im, (540, 232), "FOR EXAMPLE", 30, CREAM, "s", edge=5)
    else:
        text(im, (540, 296), "NEW TRACK, NEW SCORE", 48, CREAM)
    if add > 0:                                                               # the bar of power fills with the total
        v = ease(add * .8); extra = .16 * ease((t - T("f8")) / .3); d.rectangle((60, y + 14, 1020, y + 84), fill=INK); d.rectangle((68, y + 22, 1012, y + 76), fill="#2a2f52"); x1 = 68 + 944 * (.62 * v + extra); d.rectangle((68, y + 22, x1, y + 76), fill=GRN if not extra else ORA); d.text((90, y + 50), "RACE POWER", font=font(30), fill=INK if v > .5 else CREAM, anchor="lm")


def frame(t):
    i = max(k for k, (_, a) in enumerate(CUT) if t >= a - 1e-6); name, t0 = CUT[i]; t1 = CUT[i + 1][1]; u = t - t0; im = Image.new("RGB", (W, H))
    if name == "phone":
        phone(im, t, t0, t1)
    elif name == "strips":
        strips(im, t, t0)
    else:
        im = film("h2" if name == "h" else name, u * .5 + .08 if name == "joust" else u)     # the knights cross in slow motion
        if name in NEON:
            im = night(im)
        if name == "pull":                                                    # clearer and warmer from high up
            k = ease((u - .5) / .7)
            if k > 0:
                g = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.55)).enhance(1.6).filter(ImageFilter.UnsharpMask(3, 130, 2)); im = Image.blend(im, g, k)
    if name[0] == "a" or name in ("v1", "d2", "joust", "d3", "d4", "g"):          # every new world lands with a punch
        z = 1 + .09 * math.exp(-u / .06)
        if z > 1.004:
            a, b = round(W / z), round(H / z); im = im.crop(((W - a) // 2, (H - b) // 2, (W + a) // 2, (H + b) // 2)).resize((W, H), Image.BILINEAR)
        if u < .05 and t > .1:
            im = Image.blend(im, Image.new("RGB", (W, H), "#ffffff"), .55 if u < .017 else .25)
    if name[0] == "a":
        text(im, (540, 330), "NAME ANY", 118, CREAM); text(im, (540, 490), "PLACE", 170, YEL)
    if name in ("b1", "d1"):
        s = "medieval village" if name == "b1" else "future city"; q = back(u / .16); sprite(im, card(typed(s, t, t0 + .08, .5), full=s), 540, 400 - (1 - q) * 500)
    if name in ("v1", "d2") or (name in ("joust", "d3") and u < .25):
        a = t - (T("b2") if name in ("v1", "joust") else T("d2")); k = 1 + 1.6 * max(0, 1 - a / .09); st = Image.new("RGBA", (720, 250), (0, 0, 0, 0)); d = ImageDraw.Draw(st); d.rectangle((0, 0, 719, 249), fill=INK); d.rectangle((12, 12, 707, 237), outline=GRN, width=14); d.text((362, 130), "DONE", font=font(150), fill=GRN, anchor="mm"); sprite(im, st, 540, 420, k, 6)
    if name == "pull":
        piston_lines(im, u, t)
    if name == "d4" and u > .25:
        text(im, (540, 330), "YOU:", 80, CREAM); text(im, (540, 450), "A KART", 120, YEL)
    if name in ("v1", "joust", "d2", "d3", "d4"):
        text(im, (540, 1606), "REAL FOOTAGE OF THE GAME", 32, CREAM, "s", edge=5)
    if name == "g":
        redbox(im, 250, max(.05, back(u / .18)))
        if t > T("g2") - .05:
            a = t - T("g2"); q = back((a + .05) / .16); sprite(im, card("KART"[:max(0, int(a / .07))] if a < .3 else "KART", sent=a > .55, full="KART", label="1ST COMMENT"), 540, 700, max(.05, q))
    if name == "h":
        o = [(T("h3"), "grandma's kitchen"), (T("h4"), "my school"), (T("h5"), "the moon")]; cur = [x for x in o if t >= x[0] - .05]; text(im, (540, 262), "TRACK 4 IS YOURS", 56, YEL)
        s, a = (cur[-1][1], cur[-1][0]) if cur else ("", t); sprite(im, card(typed(s, t, a - .05, .36) if s else "_" if int(t * 4) % 2 else "", "2ND COMMENT: A PLACE", full=s or "x" * 12), 540, 420)
    caption(im, t); return im


if A.still:
    for k in range(0, len(A.still), 2):
        frame(float(A.still[k])).save(A.still[k + 1])
elif A.cover:
    u = 1.0; im = film("g", u); redbox(im, 288); im.save(A.cover)
elif A.part:
    p, n = map(int, A.part.split("/")); os.makedirs(A.out, exist_ok=True); N = round(DUR * FPS)
    for i in range(p, N, n):
        q = f"{A.out}/{i:05d}.jpg"
        if not os.path.exists(q) and not (os.environ.get("SKIP") and T("f1") - .1 <= i / FPS < T("g1")):
            frame(i / FPS).save(q, quality=96, subsampling=0)
