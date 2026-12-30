"""Puts the website's tutorial "How it works" together: films of the real game and site, clips of past reels, cards, captions.
    python -I pkc_trailer/tutorial.py --film DIR --still 9.2 out.png | --part 0/4 --out DIR | --cover out.png"""
import argparse
import glob
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H, FPS = 1080, 1920, 30
C = json.load(open(os.path.join(ROOT, "renders/tutorial/audio/clock.json"))); DUR = C["duration"]; L = {x["id"]: x for x in C["lines"]}
ap = argparse.ArgumentParser(); ap.add_argument("--film"); ap.add_argument("--still", nargs="*"); ap.add_argument("--part"); ap.add_argument("--out"); ap.add_argument("--cover"); A = ap.parse_args()
INK, CREAM, YEL, RED, GRN, CYA, PNK, GOLD, NAVY = "#050919", "#F4F0E0", "#FFD93B", "#E8333A", "#2FCB5A", "#10F0F0", "#FF5FB2", "#FFC23C", "#0B1030"
_f, CNT, _c = {}, {}, {}


def T(i, k=0):
    """When word k of line i starts."""
    return L[i]["words"][k][1]


def font(s, k="p"):
    if (s, k) not in _f:
        _f[s, k] = ImageFont.truetype(os.path.join(ROOT, "assets/fonts", {"p": "PressStart2P-Regular.ttf", "s": "Silkscreen-Bold.ttf"}[k]), s)
    return _f[s, k]


def text(im, xy, s, size, fill=CREAM, k="p", anchor="mm", edge=None):
    d = ImageDraw.Draw(im); e = max(4, size // 8) if edge is None else edge; x, y = xy; f = font(max(4, round(size)), k); d.text((x, y + e), s, font=f, fill=INK, anchor=anchor, stroke_width=e, stroke_fill=INK); d.text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=e, stroke_fill=INK)


def fit(s, size, w, k="p"):
    return min(size, int(size * w / max(1, font(size, k).getlength(s))))


def back(u):
    u = min(max(u, 0), 1); return 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2


def ease(u):
    u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


def sprite(im, s, cx, cy, k=1.0, rot=0):
    if k <= .02:
        return
    if k != 1:
        s = s.resize((max(1, round(s.width * k)), max(1, round(s.height * k))), Image.NEAREST)
    if rot:
        s = s.rotate(rot, expand=True, resample=Image.BICUBIC)
    im.paste(s, (round(cx - s.width / 2), round(cy - s.height / 2)), s)


def film(tag, u, w=W, h=H):
    if tag not in CNT:
        CNT[tag] = sorted(glob.glob(f"{A.film}/{tag}/*.*g"))
    n = CNT[tag]; p = n[min(max(int(u * FPS + 1e-4), 0), len(n) - 1)]
    if p not in _c:
        if len(_c) > 10:
            _c.clear()
        im = Image.open(p).convert("RGB")
        if im.width < W and tag[:2] in ("m_", "g_", "mu"):
            im = im.resize((W, H), Image.NEAREST)
        if tag[:2] == "n_":
            im = Image.fromarray(np.clip(255 * (np.asarray(im, np.float32) / 255) ** .84 * 1.06, 0, 255).astype(np.uint8))
        _c[p] = im
    im = _c[p]; return im.copy() if (w, h) == (W, H) else im


def dim(im, k=.42, blur=16):
    return ImageEnhance.Brightness(im.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur / 4)).resize((W, H), Image.BILINEAR)).enhance(k)


def box(w, h, fill=CREAM, edge=8, rim=INK):
    b = Image.new("RGBA", (w, h), rim); ImageDraw.Draw(b).rectangle((edge, edge, w - 1 - edge, h - 1 - edge), fill=fill); return b


# ---- cards
def comment(s, label, who="Y", col=PNK, sent=False, full=None, w=920):
    c = box(w, 176); d = ImageDraw.Draw(c); d.rectangle((24, 28, 143, 147), fill=col); d.text((84, 92), who, font=font(72), fill=INK, anchor="mm"); d.text((168, 26), label, font=font(30, "s"), fill="#6b6480"); z = fit(full or s or "X", 60, w - 168 - (210 if sent is not None else 30)); d.text((168, 112), s, font=font(z), fill=INK, anchor="lm")
    if sent:
        d.rectangle((w - 192, 44, w - 30, 132), fill=GRN); d.text((w - 111, 90), "SENT", font=font(34), fill=INK, anchor="mm")
    return c


def typed(s, t, t0, d):
    n = int(np.clip((t - t0) / d, 0, 1) * len(s)); return s[:n] + ("_" if n < len(s) else "")


def bubble(who, s, col):
    c = box(560, 118); d = ImageDraw.Draw(c); d.rectangle((18, 18, 99, 99), fill=col); d.text((60, 62), who[0].upper(), font=font(44), fill=INK, anchor="mm"); d.text((118, 18), who, font=font(24, "s"), fill="#6b6480"); d.text((118, 78), s, font=font(fit(s, 36, 420)), fill=INK, anchor="lm"); return c


def dm(t):
    c = box(940, 720, NAVY, 10, CREAM); d = ImageDraw.Draw(c); d.rectangle((10, 10, 929, 104), fill=PNK); d.text((40, 60), "NEW MESSAGE", font=font(40), fill=INK, anchor="lm")
    d.text((50, 134), "pixel.art.mechanics", font=font(34, "s"), fill=CYA)
    for t0, y, a, b, col in ((T("b3", 6) - .05, 200, "YOUR PIN", "••••••", YEL), (T("b3", 9) - .05, 400, "YOUR FRIEND CODE", "PKC-••••••", GRN)):
        if t < t0:
            continue
        d.rectangle((40, y, 899, y + 170), fill="#1c2350"); d.text((66, y + 18), a, font=font(32, "s"), fill=CREAM); z = font(66 if len(b) < 8 else 62); x = 66
        for ch in b:                                                          # the font has no bullet: a square for every hidden character
            if ch == "•":
                d.rectangle((x + 8, y + 88, x + 44, y + 124), fill=col); x += 62
            else:
                d.text((x, y + 108), ch, font=z, fill=col, anchor="lm"); x += 64
    if t > T("b3", 11) - .05:
        d.text((470, 640), "SAME ONES FOR EVERY RACE", font=font(32), fill=CREAM, anchor="mm")
    return c


def phone(s, w, land=False):
    """A picture inside a phone."""
    h = round(w * s.height / s.width); s = s.resize((w, h), Image.LANCZOS); f = Image.new("RGBA", (w + 44, h + 44), (0, 0, 0, 0)); d = ImageDraw.Draw(f); d.rounded_rectangle((0, 0, w + 43, h + 43), 58, fill="#c8d0dc"); d.rounded_rectangle((5, 5, w + 38, h + 38), 54, fill="#0a0d1c"); m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 38, fill=255); f.paste(s, (22, 22), m); return f


STEPS = ["KART", "PAINT", "DRIVE", "POINTS", "RACE"]; CHAP = [T(x + "1") - .2 for x in "bcdef"]; HEAD = [("1", "GET", "A KART"), ("2", "MAKE IT", "YOURS"), ("3", "DRIVE", ""), ("4", "SCORE", "POINTS"), ("5", "WATCH", "THE RACE")]


def steps(im, t):
    """The five steps along the top: where we are."""
    on = sum(t >= c for c in CHAP)
    if not on or t >= CH1:
        return
    y = 46 - 140 * (1 - ease((t - CHAP[0] - .3) / .3)); d = ImageDraw.Draw(im); w = 192; x0 = (W - 5 * w - 4 * 8) // 2
    for i, s in enumerate(STEPS):
        x = x0 + i * (w + 8); cur = i == on - 1; d.rectangle((x - 4, y - 4, x + w + 4, y + 66), fill=INK); d.rectangle((x, y, x + w, y + 62), fill=YEL if cur else GRN if i < on - 1 else "#2a2f52"); d.text((x + w / 2, y + 33), s, font=font(26), fill=INK if i < on else "#8890c0", anchor="mm")


def chapter(im, t, i):
    u = t - CHAP[i]; n, a, b = HEAD[i]; im = ImageEnhance.Brightness(im).enhance(.80); k = back(u / .2); st = Image.new("RGBA", (330, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(st); d.rectangle((0, 0, 329, 329), fill=INK); d.rectangle((14, 14, 315, 315), fill=RED); d.text((172, 176), n, font=font(210), fill=CREAM, anchor="mm"); sprite(im, st, 540, 330, max(.05, k), 5 * (1 - min(1, u / .3)) - 3)
    t2 = L["bcdef"[i] + "1"]["words"][2][1]; q = back((t - t2 + .1) / .18)
    if t > t2 - .1:
        if b:
            text(im, (540, 610), a, 116 * max(.05, q), CREAM); text(im, (540, 750), b, fit(b, 124, 980) * max(.05, q), YEL)
        else:
            text(im, (540, 660), a, 168 * max(.05, q), YEL)
    return im


def reel(im_t, clips, t, y=930, w=700, x=540, tilt=0):
    """One of the past reels, playing inside a phone, over its own blurred picture."""
    k = max(i for i, c in enumerate(clips) if t >= c[1]); tag, t0 = clips[k]; s = film(tag, t - t0, 0, 0); im = dim(s.resize((W, H)), .5, 40); p = phone(s, w); sprite(im, p, x, y, 1, tilt); return im


# ---- the table of points (e2)
ROWS = [("DRIFTY", "1:58.204"), ("PISTON", "1:51.870"), ("SPARKY", "1:47.332"), ("YOU", "1:42.015"), ("TURBO", "1:39.664")]


def table(im, t):
    im = dim(im, .5); text(im, (540, 250), "ON EACH TRACK", 60, CREAM); w = [T("e2", 6), T("e2", 11), T("e2", 14), T("e2", 14) + .28, T("e2", 20) - .05]
    for i, (n, tm) in enumerate(ROWS):
        y = 1180 - i * 176; q = ease((t - T("e2") - .1 * i) / .25); b = box(980, 160, "#fff1b8" if n == "YOU" else CREAM); d = ImageDraw.Draw(b); d.text((36, 82), n, font=font(44), fill=INK, anchor="lm"); d.text((386, 82 if i not in (0, 4) else 58), tm, font=font(36), fill="#4a4470", anchor="lm"); on = t > w[i] - .05
        d.rectangle((752, 20, 960, 139), fill=(YEL if i < 4 else GRN) if on else "#cfc9b4")
        sprite(im, b, 540 + (1 - q) * 1100, y)
        if on:
            z = 60 * max(.1, back((t - w[i] + .05) / .16)); ImageDraw.Draw(im).text((906, y + 4), f"+{i + 1}", font=font(max(4, round(z))), fill=INK, anchor="mm")
        if i in (0, 4) and on:
            ImageDraw.Draw(im).text((436, y + 36), "SLOWEST" if i == 0 else "FASTEST", font=font(36, "s"), fill=RED if i == 0 else "#1c8a3c", anchor="lm")
    if t > T("e2", 22) - .1:
        q = back((t - T("e2", 22) + .1) / .18); b = box(980, 150, "#2a2f52", 8, RED); d = ImageDraw.Draw(b); d.text((36, 78), "NO LAP", font=font(44), fill=CREAM, anchor="lm"); d.text((906, 80), "0" if t > T("e2", 24) - .05 else "", font=font(60), fill=RED, anchor="mm"); sprite(im, b, 540, 1372, max(.05, q))
    return im


TR = [("o_zeus2", 9, .30), ("n_city", 12, .34), ("p_vill", 7, .30), ("m_low", 10, .27)]


def total(im, t):
    """The points of every track added up; a new track adds its own."""
    im = Image.new("RGB", (W, H), NAVY); t0 = T("e3"); h = 212; y0 = 230; d = ImageDraw.Draw(im); wh = [T("e3", 0), T("e3", 1), T("e3", 2), T("e3", 4), T("e3", 4) + .3]
    for i in range(5):
        y = y0 + i * (h + 10); q = ease((t - t0 + .25 - .06 * i) / .22); x = round((1 - q) * W * (1 if i % 2 else -1))
        if i < 4:
            k, p, c = TR[i]; s = film(k, t - t0 + .3, 0, 0).resize((W, H)); a = round(H * c); im.paste(s.crop((0, a, W, a + h)), (x, y))
        else:
            d.rectangle((x, y, x + W, y + h), fill="#123a86"); [d.line((x + g, y, x + g, y + h), fill="#2f6fe0", width=2) for g in range(0, W, 54)]; [d.line((x, y + g, x + W, y + g), fill="#2f6fe0", width=2) for g in range(0, h, 53)]; text(im, (x + 380, y + h / 2), "NEXT TRACKS", 50, CREAM)
        d.rectangle((x, y - 6, x + W, y), fill=CREAM)
        if t > wh[i] - .02:
            text(im, (x + 900, y + h / 2), f"+{p}" if i < 4 else "+?", 84 * max(.1, back((t - wh[i]) / .16)), YEL)
    v = ease((t - T("e3", 5)) / .7); y = y0 + 5 * (h + 10) + 24; d.rectangle((60, y, 1020, y + 104), fill=INK); d.rectangle((70, y + 10, 1010, y + 94), fill="#2a2f52"); d.rectangle((70, y + 10, 70 + 940 * .86 * v, y + 94), fill=GRN); d.text((96, y + 55), "YOUR RACE POWER", font=font(42), fill=INK if v > .72 else CREAM, anchor="lm"); return im


def friends(im, t):
    im = dim(im, .62, 10); q = back((t - T("e4") + .1) / .2); text(im, (540, 270), "FRIEND CODE", 84 * max(.05, q), CREAM); t1 = T("e4", 4)
    if t > t1 - .1:
        c = "PKC-YOURCODE"; sprite(im, comment(typed(c, t, t1, .9), "YOUR FRIEND COMMENTS", "F", CYA, t > T("e4", 9), c), 540, 480, max(.05, back((t - t1 + .1) / .2)))
    if t > T("e4", 11) - .1:
        sprite(im, comment("PKC-YOURCODE", "ANOTHER FRIEND", "A", GRN, True), 540, 690, max(.05, back((t - T("e4", 11) + .1) / .2)))
    if t > T("e4", 15) - .1:
        k = max(.05, back((t - T("e4", 15) + .1) / .2)); text(im, (540, 960), "+2  +2", 150 * k, YEL); text(im, (540, 1100), "POINTS FOR YOU", 50 * k, CREAM)
    return im


PTS = [25, 18, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1]


def champ(im, t):
    im = dim(im, .5); t0 = T("g2"); text(im, (540, 240), "DRIVERS'", 74, CREAM); text(im, (540, 340), "CHAMPIONSHIP", 74, GOLD)
    for i, p in enumerate(PTS):
        q = ease((t - t0 - .1 - .055 * i) / .2); c, r = i // 6, i % 6; b = box(470, 142, GOLD if i == 0 else CREAM); d = ImageDraw.Draw(b); d.text((36, 74), f"P{i + 1}", font=font(48), fill=INK, anchor="lm"); d.text((436, 74), str(p), font=font(56), fill="#4a4470" if i else INK, anchor="rm"); sprite(im, b, 290 + c * 500 + (1 - q) * (900 if c else -900), 500 + r * 154)
    if t > T("g2", 9) - .1:
        text(im, (540, 1424), "ONLY FOR GLORY", 48 * max(.05, back((t - T("g2", 9) + .1) / .2)), YEL)
    return im


def lap(im, t):
    """The best lap: a slower one changes nothing, a faster one takes its place."""
    q = back((t - T("d5", 2) + .1) / .2)
    if t < T("d5", 2) - .1:
        return
    a, b = T("d5", 7), T("d5", 11); v = "1:42.015" if t < b else "1:39.480"; b0 = box(900, 300, NAVY, 10, CREAM); d = ImageDraw.Draw(b0); d.text((450, 62), "YOUR BEST LAP", font=font(42), fill=CYA, anchor="mm"); d.text((450, 160), v, font=font(92), fill=YEL if t < b else GRN, anchor="mm")
    if t > a:
        d.text((450, 252), "SAVED" if t < b else "NEW BEST!", font=font(36), fill=GRN, anchor="mm")
    sprite(im, b0, 540, 350, max(.05, q) * (1 + .1 * max(0, 1 - abs(t - b) / .1)))


def mosaic(im, t, t0):
    """And more: the tracks there are, and room for the next ones."""
    im = Image.new("RGB", (W, H), INK); d = ImageDraw.Draw(im); cw, ch = 534, 472; cells = [("o_zeus2", .22), ("n_city", .22), ("p_vill", .12), ("m_low", .34)] + [None] * 4; order = [0, 1, None, 2, 3, None, None, None]; order = [0, None, 1, 2, None, 3, None, None]
    for i, o in enumerate(order):
        x, y = (i % 2) * (cw + 12), (i // 2) * (ch + 11); q = ease((t - t0 - .035 * i) / .16)
        if q <= 0:
            continue
        if o is not None:
            k, c = cells[o]; s = film(k, t - t0 + .2, 0, 0).resize((W, H)); s = s.crop((60, round(H * c), 1020, round(H * c) + round(960 * ch / cw))).resize((cw, ch))
        else:
            s = Image.new("RGB", (cw, ch), "#123a86"); e = ImageDraw.Draw(s); [e.line((g, 0, g, ch), fill="#2f6fe0", width=2) for g in range(0, cw, 45)]; [e.line((0, g, cw, g), fill="#2f6fe0", width=2) for g in range(0, ch, 45)]; text(s, (cw / 2, ch / 2 + 10), "?", 210 + 14 * math.sin(t * 7 + i), CYA)
        im.paste(s, (x, round(y + (1 - q) * 500)))
    k = back((t - T("d4", 1) + .06) / .16)
    if t > T("d4", 1) - .06:
        d = ImageDraw.Draw(im); h = 150 * max(.05, k); d.rectangle((0, 940 - h, W, 940 + h), fill=INK); d.rectangle((0, 940 - h + 12, W, 940 + h - 12), fill=RED); text(im, (540, 946), "AND MORE!", 108 * max(.05, k), YEL)
    return im


def login(im, t):
    q = back((t - T("c2", 3) + .1) / .2) if t > T("c2", 3) - .1 else 0; out = ease((t - T("c2", 9) + .15) / .2)
    if q > 0 and out < 1:
        b = box(860, 380, NAVY, 10, CREAM); d = ImageDraw.Draw(b); d.text((50, 40), "USERNAME", font=font(32, "s"), fill=CYA); d.rectangle((44, 86, 815, 170), fill=CREAM); d.text((66, 132), typed("your_name", t, T("c2", 5) - .1, .4), font=font(44), fill=INK, anchor="lm"); d.text((50, 196), "PIN", font=font(32, "s"), fill=CYA); d.rectangle((44, 242, 815, 326), fill=CREAM)
        for k in range(int(np.clip((t - T("c2", 8) + .1) / .3, 0, 1) * 6)):
            d.rectangle((70 + k * 58, 266, 106 + k * 58, 302), fill=INK)
        sprite(im, b, 540, 400 - out * 900, max(.05, q))
    for k, s in ((9, "PAINT"), (10, "LINES"), (11, "SHAPES"), (12, "HELMET"), (13, "LIGHTS")):
        a = T("c2", k) - .06; e = T("c2", k + 1) - .06 if k < 13 else L["c2"]["end"] + .45
        if a <= t < e:
            text(im, (540, 300), s, 110 * max(.05, back((t - a) / .15)), YEL)


def built(t, t0):
    """What you build above, what you see in the race below."""
    a = film("g_paint", t - G0); b = film("m_c3", t - t0); q = ease((t - T("c3", 6) + .15) / .3); y = round(H - (H // 2) * q); im = a if q < 1 else a.copy(); off = round(150 * q); im = Image.new("RGB", (W, H)); im.paste(a, (0, -off)); im.paste(b.crop((0, 700, W, 700 + H // 2)), (0, y)); ImageDraw.Draw(im).rectangle((0, y - 10, W, y), fill=CREAM)
    text(im, (540, 230), "YOU BUILD IT", 72, CREAM)
    if q > .5:
        text(im, (540, H // 2 + 90), "YOU RACE IT", 72, YEL)
    return im


def play(t, t0):
    """The page of the game on a phone, then the phone turns."""
    tn = T("d2", 6) - .05; u = (t - tn) / .4; g = film("ph_land", max(0, t - tn), 0, 0); m = film("ph_pit", t - t0, 0, 0); im = dim(film("n_city", t % 1.2), .5, 20)
    if u < .5:
        p = phone(m, 600); q = back((t - t0) / .25); sprite(im, p, 540, 930 + (1 - q) * 900, 1, -45 * ease(u * 2) ** 2)
    else:
        sprite(im, phone(g, 1000), 540, 880, 1, 45 * (1 - ease(u * 2 - 1)) ** 2)
    s, c = ("TAP PLAY", YEL) if t < T("d2", 2) - .05 else ("PICK A TRACK", YEL) if t < tn else ("TURN YOUR PHONE", YEL) if t < T("d2", 10) - .1 else ("NO APP NEEDED", GRN); text(im, (540, 205), s, fit(s, 78, 960), c)
    return im


def caption(im, t, y=1590):
    for g in GR:
        if g[0][1] - .03 <= t < g[-1][3]:
            size = 54; ws = [q[0].upper() for q in g]; f = font(size); sp = 36; tot = sum(f.getlength(x) for x in ws) + sp * (len(ws) - 1)
            if tot > 970:
                size = int(size * 970 / tot); f = font(size); sp = 30; tot = sum(f.getlength(x) for x in ws) + sp * (len(ws) - 1)
            x = 540 - tot / 2
            for (s, a, b, _), v in zip(g, ws):
                text(im, (x, y), v, size, YEL if a - .03 <= t < b else CREAM, anchor="lm", edge=7); x += f.getlength(v) + sp
            return


GR = []
for x in C["lines"]:
    if x["id"] in ("a1", "b1", "c1", "d1", "e1", "f1", "h1", "d4"):               # already written large on the screen
        continue
    ws, cur = x["words"], []
    for k, (s, a, b) in enumerate(ws):
        cur.append([s, a, ws[k + 1][1] if k + 1 < len(ws) else b + .3, 0]); n = sum(len(c[0]) + 1 for c in cur); nx = len(ws[k + 1][0]) if k + 1 < len(ws) else 0
        if n + nx > 20 or k + 1 == len(ws) or s[-1] in ".?!:" or (s[-1] == "," and len(cur) > 1):
            GR.append(cur); cur = []
for k in range(len(GR) - 1, 0, -1):                                          # no word left alone on the screen
    a, b = GR[k - 1], GR[k]
    if len(b) == 1 and a[-1][0][-1] not in ".?!:" and sum(len(q[0]) + 1 for q in a + b) < 28:
        a += b; del GR[k]
for a, b in zip(GR, GR[1:] + [[[0, DUR]]]):
    a[-1][3] = min(b[0][1] - .03, a[-1][2] + .4)

G0 = T("c2") - .18; CH1 = T("h1") - .18
CUT = [("open", 0), ("insta", T("a2") - .1), ("c1", CHAP[0]), ("comment", T("b2") - .16), ("dm", T("b3") - .19), ("again", T("b4") - .18), ("c2", CHAP[1]), ("garage", G0), ("built", T("c3") - .23), ("c3", CHAP[2]), ("phone", T("d2") - .15), ("vill", T("d3") - .17), ("city", T("d3", 5) - .13), ("gods", T("d3", 8) - .14),
       ("more", T("d4") - .13), ("lap", T("d5") - .15), ("bots", T("d6") - .16), ("c4", CHAP[3]), ("table", T("e2") - .2), ("total", T("e3") - .19), ("friends", T("e4") - .15), ("c5", CHAP[4]), ("race", T("f2") - .19), ("museum", T("g1") - .17), ("gold", T("g1", 11) - .14), ("star", T("g1", 14) - .1), ("champ", T("g2") - .16), ("all", CH1), ("end", T("h2") - .3), ("x", DUR)]
FLASH = {"c1", "c2", "c3", "c4", "c5", "vill", "city", "gods", "gold", "star"}


def frame(t):
    i = max(k for k, (_, a) in enumerate(CUT) if t >= a - 1e-6); n, t0 = CUT[i]; u = t - t0
    if n == "open":
        im = film("o_open", u); k = back((t - T("a1", 3) + .1) / .2)
        if t < T("a1", 3) - .1:
            text(im, (540, 380), "NEW HERE?", 110, CREAM)
        else:
            text(im, (540, 330), "HOW IT", 120 * max(.05, k), CREAM); text(im, (540, 480), "WORKS", 170 * max(.05, k), YEL)
    elif n == "insta":
        im = reel(None, [("r_ball", t0), ("r_saws", t0 + 1.9), ("r_tank", t0 + 3.7)], t, 850, 660)
        for k, (who, s, col, x, y) in enumerate((("anna", "KART", PNK, 320, 420), ("leo", "KART", CYA, 760, 640), ("max", "KART", YEL, 310, 860), ("mia", "KART", GRN, 770, 1080), ("you?", "...", CREAM, 540, 1320))):
            a = T("a2", 10) - .1 + .22 * k + (.35 if k == 4 else 0)
            if t > a:
                sprite(im, bubble(who, s if k < 4 else typed("KART?", t, a + .1, .4), col), x, y, max(.05, back((t - a) / .16)))
    elif n in ("c1", "c2", "c3", "c4", "c5"):
        k = int(n[1]) - 1; im = chapter(film(("n_ch1", "g_ch2", "n_ch3", "ch4", "m_end")[k], u), t, k)
    elif n == "comment":
        im = film("m_front", u); a = T("b2", 3) - .05; k = T("b2", 6) - .04
        text(im, (540, 230), "ENTRIES OPEN", 72, YEL)
        if t > a:
            sprite(im, comment(typed("KART", t, k, .3), "COMMENT UNDER THE REEL", sent=t > T("b2", 7) - .05, full="KART"), 540, 420, max(.05, back((t - a) / .2)))
        if t > T("b2", 9) - .05:
            text(im, (540, 620), "YOU'RE IN!", 92 * max(.05, back((t - T("b2", 9) + .05) / .16)), GRN)
    elif n == "dm":
        im = dim(film("m_front", 4.6 - u * .5), .55, 14); sprite(im, dm(t), 540, 640, max(.05, back(u / .22)))
        if t > T("b3", 14):
            text(im, (540, 1100), "CAN'T FIND IT? CHECK YOUR", 34, CREAM, "s", edge=5); text(im, (540, 1150), "MESSAGE REQUESTS ON INSTAGRAM", 34, CREAM, "s", edge=5)
    elif n == "again":
        im = film("p_grid", u); text(im, (540, 230), "NEXT RACE", 80, YEL); a = T("b4", 3) - .05; sprite(im, comment(typed("KART", t, a, .25), "COMMENT AGAIN", sent=t > T("b4", 5), full="KART"), 540, 410, max(.05, back((u - .1) / .2)))
    elif n == "garage":
        im = film("g_paint", u); login(im, t)
        if t < T("c2", 3) - .1:
            text(im, (540, 300), "THE GARAGE", 88, YEL)
    elif n == "built":
        im = built(t, t0)
    elif n == "phone":
        im = play(t, t0)
    elif n in ("vill", "city", "gods"):
        im = film({"vill": "p_vill", "city": "n_city", "gods": "o_zeus2"}[n], u)
    elif n == "more":
        im = mosaic(None, t, t0)
    elif n == "lap":
        im = film("o_jump", u); lap(im, t)
    elif n == "bots":
        im = film("n_race", u); text(im, (540, 230), "PRACTICE RACE", 68, CREAM)
        if t > T("d6", 5):
            text(im, (540, 340), "YOU VS 11 KARTS", 62, YEL)
        if t > T("d6", 8):
            text(im, (540, 440), "JUST FOR FUN: NO POINTS", 38, CYA)
    elif n == "table":
        im = table(film("m_rear", u), t)
    elif n == "total":
        im = total(None, t)
    elif n == "friends":
        im = friends(film("m_rear", u + .5), t)
    elif n == "race":
        im = reel(None, [("r_line", t0), ("r_domino", T("f2", 5) - .1), ("r_boom", T("f2", 7) - .1), ("r_robot", T("f2", 8) - .1), ("r_space", T("f2", 12) - .25)], t, 850, 740)
    elif n == "museum":
        im = film("mus", u + .5)
    elif n == "gold":
        im = film("mus", u + 3.4); text(im, (540, 250), "YOUR NAME", 96 * max(.05, back(u / .16)), GOLD); text(im, (540, 370), "IN GOLD, EVERYWHERE", 44, CREAM)
    elif n == "star":
        im = film("g_star", u); text(im, (540, 250), "WINNER'S STAR", 70 * max(.05, back(u / .16)), GOLD)
    elif n == "champ":
        im = champ(film("m_star", u), t)
    elif n == "all":
        S5 = [("COMMENT", "p_h", .0), ("PAINT", "g_paint", 4.6), ("DRIVE", "o_race", .0), ("SCORE", "n_race", 2.2), ("WIN", "m_star", 1.2)]; k = max([q for q in range(5) if t >= T("h1", q + 1) - .08] or [-1])
        if k < 0:
            im = film("m_end", u)
        else:
            s, tag, a = S5[k]; v = t - T("h1", k + 1) + .08; im = film(tag, a + v); z = 1 + .10 * math.exp(-v / .06); a_, b_ = round(W / z), round(H / z); im = im.crop(((W - a_) // 2, (H - b_) // 2, (W + a_) // 2, (H + b_) // 2)).resize((W, H)); text(im, (540, 380), s, fit(s, 170, 1000) * max(.3, back(v / .12)), GOLD if k == 4 else YEL)
            for q in range(k + 1):
                b = box(120, 120, GRN if q < k else YEL); ImageDraw.Draw(b).text((62, 64), str(q + 1), font=font(60), fill=INK, anchor="mm"); sprite(im, b, 540 + (q - 2) * 150, 590)
    else:
        im = film("m_end", u); lg = Image.open(os.path.join(A.film, "logo.png")).convert("RGBA").resize((300, 300), Image.LANCZOS); mk = Image.new("L", (1200, 1200), 0); ImageDraw.Draw(mk).ellipse((8, 8, 1191, 1191), fill=255); lg.putalpha(mk.resize((300, 300), Image.LANCZOS)); sprite(im, lg, 540, 330, max(.05, back(u / .2))); text(im, (540, 580), "SEE YOU", 104, CREAM); text(im, (540, 710), "ON THE GRID", 84, YEL)
        if u > .5:
            text(im, (540, 1330), "@pixel.art.mechanics", 42, CREAM); text(im, (540, 1420), "ENTRIES OPEN? COMMENT KART", 36, CYA)
    if n in FLASH and u < .07:
        im = Image.blend(im, Image.new("RGB", (W, H), "#ffffff"), .5 if u < .034 else .2)
    steps(im, t)
    if n != "end":
        caption(im, t)
    return im


if A.still:
    for k in range(0, len(A.still), 2):
        frame(float(A.still[k])).save(A.still[k + 1])
elif A.cover:
    im = film("o_open", 1.2); text(im, (540, 330), "HOW IT", 120, CREAM); text(im, (540, 480), "WORKS", 170, YEL); im.save(A.cover, quality=90)
elif A.part:
    p, n = map(int, A.part.split("/")); os.makedirs(A.out, exist_ok=True)
    lo, hi = map(int, os.environ.get("FRAMES", "0-99999").split("-"))               # to draw again only a stretch
    for i in range(p, round(DUR * FPS), n):
        if not lo <= i <= hi:
            continue
        frame(i / FPS).save(f"{A.out}/{i:05d}.jpg", quality=95, subsampling=0)
