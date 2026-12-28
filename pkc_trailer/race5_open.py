"""Compositor of the reel "Race 5: entries open": the brain (a film, full resolution), rendered frames of the karts, the filmed
website, moments of the past races, graphics, mix.

    .venv/bin/python -I pkc_trailer/race5_open.py --cut                         # the moments of the past races -> data/local/clips5
    .venv/bin/python -I pkc_trailer/race5_open.py --stills 2.7,15.3 out.png     # single moments, from whatever is rendered
    .venv/bin/python -I pkc_trailer/race5_open.py --preview 3                   # 20 pictures a second
    .venv/bin/python -I pkc_trailer/race5_open.py --part 0/4                    # the final, in parts (60 fps, no sound)
    .venv/bin/python -I pkc_trailer/race5_open.py --cover 9.2 cover.png

Every frame is made at 1080x1920: pixel art and graphics are 360x640, three times as large; the brain and the website are not.
"""
from __future__ import annotations
import argparse
import functools
import glob
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race5_open as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import fill  # noqa: E402
from pkc_trailer.race2_part1 import ps  # noqa: E402

OUT, Z = os.path.join(ROOT, "renders/race5_open"), 3
PINK, GREEN, GREY, FIRE = (255, 95, 178), (47, 203, 90), (150, 152, 190), ((255, 90, 30), (255, 178, 46), (255, 246, 200))
BIG = (("ps2p", 5), ("ps2p", 4), ("ps2p", 3), ("ps2p", 2), ("silkb", 2)); MID = (("ps2p", 3), ("ps2p", 2), ("silkb", 2), ("ps2p", 1))
KEYS = ((1, "<", 14, 50, CREAM), (2, ">", 70, 50, CREAM), (16, "DRIFT", 134, 66, PINK), (8, "BRAKE", 206, 66, (255, 122, 120)), (4, "GAS", 278, 66, GREEN))
PAGE_Y, GAME_Y, GAME_H = 126, 172, 166
STEPS = ("COMMENT", "PAINT", "DRIVE", "SCORE")
POINTER = ("X.........", "XX........", "XoX.......", "XooX......", "XoooX.....", "XooooX....", "XoooooX...", "XooooooX..", "XoooooooX.", "XooooXXXXX", "XooXoX....", "XoX.XoX...", "XX..XoX...", "X....XoX..", ".....XX...")
smooth = lambda x: (lambda k: k * k * (3 - 2 * k))(min(max(x, 0.0), 1.0))                                   # noqa: E731
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


def jpg(p):
    return Image.fromarray(cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB))


# ============================================================================================ the brain
@functools.lru_cache(8)
def sans(s):
    return ImageFont.truetype(FONT, s)


def brain_frame(t):
    """Light that spills, a glow behind, sparks that jump off when it is all lit, and the plain words of a science film."""
    f = min(int(round(t * 60)), 164); p = lambda k: os.path.join(OUT, "brain", f"b{k:04d}.png")                 # noqa: E731
    if os.path.exists(p(f)):
        a = cv2.imread(p(f))
    else:                                                                               # preview: the nearest rendered one
        g = [int(os.path.basename(x)[1:5]) for x in glob.glob(p(0)[:-9] + "b*.png")]; a = cv2.imread(p(min(g, key=lambda k: abs(k - f))))
    a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB); a = cv2.resize(a, (1080, 1920), interpolation=cv2.INTER_LANCZOS4); a = cv2.copyMakeBorder(a, 120, 0, 0, 0, cv2.BORDER_REFLECT)[:1920]; q = cv2.resize(a, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
    hot = np.clip(q - 150, 0, None) * 1.1; near, far = cv2.GaussianBlur(hot, (0, 0), 5), cv2.GaussianBlur(q, (0, 0), 34); yy, xx = np.mgrid[0:480, 0:270]; ring = np.exp(-(((xx - 135) / 150) ** 2 + ((yy - 235) / 170) ** 2)); level = min(max((t - .15) / 1.9, 0), 1)
    beat = np.exp(-((t * 2.3) % 1) / .22); add = near * (.30 + .22 * level + .15 * beat) + far * (.28 + .22 * level) + ring[..., None] * np.array([46, 14, 92]) * (.6 + .4 * beat)
    out = cv2.add(a, np.clip(cv2.resize(add, (1080, 1920), interpolation=cv2.INTER_LINEAR), 0, 255).astype(np.uint8))
    if t > 1.75:                                                                        # lightning, new every three frames
        rng = np.random.default_rng(int(t * 20)); bolt = np.zeros((960, 540, 3), np.uint8)
        for _ in range(int(2 + 6 * min((t - 1.75) / .6, 1))):
            an = rng.uniform(0, 2 * np.pi); r = np.linspace(150, rng.uniform(300, 520), 11); side = np.cumsum(rng.normal(0, 13, 11)); pts = np.stack([270 + np.cos(an) * r - np.sin(an) * side, 460 + np.sin(an) * r * 1.1 + np.cos(an) * side], 1).astype(np.int32); c = [(120, 240, 255), (255, 130, 220), (255, 226, 120)][rng.integers(3)]
            cv2.polylines(bolt, [pts], False, c, 5, cv2.LINE_AA); cv2.polylines(bolt, [pts], False, (255, 255, 255), 2, cv2.LINE_AA)
        bolt = cv2.resize(cv2.addWeighted(bolt, 1.0, cv2.GaussianBlur(bolt, (0, 0), 9), 1.6, 0), (1080, 1920)); out = cv2.add(out, bolt)
    im = Image.fromarray(out); d = ImageDraw.Draw(im); L = F.CFG["voice"]["lines"][0]; k = (t - L["t"]) / (L["t1"] - L["t"])

    def words(s, y, size, col=(255, 255, 255), grow=1.0):
        d.text((540, y), s, font=sans(int(size * grow)), fill=col, anchor="mm", stroke_width=max(4, size // 14), stroke_fill=(6, 3, 18))
    words("What happens if you use", 236, 66); n = int(round(10 + 90 * smooth((t - .12) / (F.EV["full"] - .12)))); full = t >= F.EV["full"]; pop = 1 + (.28 * np.exp(-(t - F.EV["full"]) / .08) if full else 0)
    words(f"{n}%", 380, 190, (255, 226, 60) if full else (255, 255, 255), pop); words("of your brain?", 522, 66)
    if t > F.EV["cut"] - .10:                                                           # white, and gone
        im = Image.blend(im, Image.new("RGB", im.size, (255, 255, 255)), min((t - F.EV["cut"] + .10) / .10, 1) * .85)
    return im


# ============================================================================================ the reel
class Reel:
    def __init__(self, idx):
        self.cfg, self.ev, self.idx, self.drivers = F.CFG, F.EV, idx, F.DRIVERS; self.fx = FX(self.ev, F.plan, F.particles); self.T = {ln["id"]: ln for ln in F.CFG["voice"]["lines"]}; self.film = {}
        for d in (self.cfg["film"], self.cfg["film_lap"]):
            for p in sorted(glob.glob(os.path.join(ROOT, d, "*_[0-9][0-9][0-9][0-9].jpg"))):
                self.film.setdefault(os.path.basename(p)[:-9], []).append(p)
        with open(os.path.join(ROOT, self.cfg["film_lap"], "log_corner.json")) as f:
            self.log = json.load(f)
        self.past = {k: self.table(k) for k in ("montage", "power")}

    def table(self, k):
        t = F.SHOT["m_past" if k == "montage" else "m_power"]["t0"]; out = []
        for i, (_, _, d, z) in enumerate(self.cfg[k]):
            out.append((t, t + d, f"{k}{i}", z)); t += d
        return out

    @functools.lru_cache(4)
    def clip(self, name, i):
        L = self.film[name]; return jpg(L[min(max(i, 0), len(L) - 1)])

    # ------------------------------------------------------------------------------------ pieces
    @staticmethod
    def up(im):
        return im.convert("RGB").resize((W * Z, H * Z), Image.NEAREST)

    @staticmethod
    def over(hi, o):
        o = o.resize(hi.size, Image.NEAREST); hi.paste(o, (0, 0), o); return hi

    def word(self, im, s, y, t0, t, col=WHITE, styles=MID, room=326, plate=False):
        u = t - t0
        if u < 0:
            return
        q = fit_text(s, col, room, styles=styles); y -= int((1 - ease_out(u / .10)) * 22)
        if plate:
            fill(im, CX - q.width // 2 - 8, y - 4, q.width + 16, q.height + 6, INK)
        paste(im, q, CX, y, "mt")

    def box(self, im, y, u, a="RACE 5", b="ENTRIES OPEN"):
        """The red box of every entries reel."""
        j = int((1 - ease_out(u / .10)) * 16); fill(im, 26 - j, y - j, 308 + 2 * j, 92 + 2 * j, WHITE); fill(im, 29 - j, y + 3 - j, 302 + 2 * j, 86 + 2 * j, RED)
        paste(im, text_img(a, WHITE, scale=4, fnt="ps2p", outline=None), 180, y + 7, "mt"); paste(im, ps(b, GOLD, 2), 180, y + 57, "mt")

    def steps(self, im, k, t, t0):
        """Four steps, where we are: whoever sees the page for the first time knows how much is left."""
        for i, s in enumerate(STEPS):
            x = 8 + 87 * i; now = i == k; c = GOLD if now else CYAN if i < k else (74, 74, 116); d = int((1 - ease_out((t - t0) / .10)) * 8) if now else 0
            fill(im, x, 78 - d, 83, 25, INK); fill(im, x + 1, 79 - d, 81, 23, c); fill(im, x + 17, 81 - d, 63, 19, NAVY); paste(im, ps(str(i + 1), INK), x + 10, 86 - d, "mt"); paste(im, fit_text(s, WHITE if now else GREY, 62, styles=(("ps2p", 1), ("silkb", 1)), outline=None), x + 49, 86 - d, "mt")

    def pointer(self, im, x, y, t, taps):
        for t0, p in taps:
            u = t - t0
            if 0 <= u < .28:
                r = 4 + 70 * u; ImageDraw.Draw(im).ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=(*CYAN, 255), width=2)
        held = any(-.03 <= t - t0 < .08 for t0, _ in taps)
        for r, row in enumerate(POINTER):
            for c, v in enumerate(row):
                if v != ".":
                    fill(im, int(x) + 2 * c + held, int(y) + 2 * r + held, 2, 2, INK if v == "X" else CYAN if held else WHITE)

    def flash(self, im, t, L):
        for t0, d, col in L:
            if 0 <= t - t0 < d:
                dither_mix(im, col, .75 * (1 - (t - t0) / d))

    # ------------------------------------------------------------------------------------ past races
    def past_frame(self, kind, t):
        t0, t1, name, z = next((x for x in self.past[kind] if x[0] <= t < x[1]), self.past[kind][-1]); L = self.films(name); im = jpg_png(L[min(int((t - t0) * 60 + 1e-6), len(L) - 1)]); u = t - t0; k = z * (1 + .10 * np.exp(-u / .07) + .05 * u); w, h = W / k, H / k; y0 = min(136, H - h) if z > 1 else (H - h) / 2       # the old graphics are at the top
        x0 = W - w if z > 1.3 else (W - w) / 2; return im.resize((W * Z, H * Z), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h)), t0

    @functools.lru_cache(16)
    def films(self, name):
        return sorted(glob.glob(os.path.join(ROOT, self.cfg["clips"], name, "*.png")))

    def montage(self, t):
        hi, t0 = self.past_frame("montage", t); o = Image.new("RGBA", (W, H)); b = self.T["b2"]; a, d = b["t"], b["t1"] - b["t"]; hot = FIRE[int(t * 14) % 2]
        w = self.cfg["b2_words"]; now = sum(t >= a + x for x in w) - 1                                               # each word when it is shouted
        if t0 == self.past["montage"][5][0]:                                                    # a band over the old subtitle
            fill(o, 0, 402, W, 130, GOLD); fill(o, 0, 405, W, 124, INK)
        if now >= 0:
            s, y = (("WHEN YOU HAVE", 420), ("EPIC", 400), ("INSTAGRAM", 410), ("KART", 400), ("KART", 400))[now]; self.word(o, s, y, a + w[now] if now < 4 else 0, t, WHITE if now == 0 else hot if now == 1 else PINK if now == 2 else GOLD, (("ps2p", 7),) + BIG if now not in (0, 2) else BIG)
            if now == 4:
                self.word(o, "RACING!", 468, a + w[4], t, hot, (("ps2p", 6),) + BIG)
        self.flash(o, t, [(t0, .05, WHITE)]); return self.over(hi, o)

    def power(self, t):
        hi, t0 = self.past_frame("power", t); o = Image.new("RGBA", (W, H)); i = [x[0] for x in self.past["power"]].index(t0); s = self.cfg["power_names"][i]; self.steps(o, 3, t, -9)
        q = fit_text(s, INK, 300, styles=(("ps2p", 2), ("silkb", 2)), outline=None); j = int((1 - ease_out((t - t0) / .08)) * 60); fill(o, 0, 122, W, 30, INK); fill(o, 0, 124, W, 26, GOLD); paste(o, q, CX + j, 128, "mt")
        a = self.T["f3"]; self.word(o, "MORE POINTS", 440, a["t"], t, WHITE, BIG); self.word(o, "MORE POWER!", 480, a["t"] + .95, t, FIRE[int(t * 12) % 2], BIG); self.flash(o, t, [(t0, .05, WHITE)]); return self.over(hi, o)

    # ------------------------------------------------------------------------------------ the website
    def site(self, t):
        ev, T = self.ev, self.T; a = F.SHOT["w_site"]["t0"]
        if t >= ev["game"]:
            return self.game(t)
        pin = json.loads(self.read("pos_garage.json")); pit = json.loads(self.read("pos_pit.json")); at = lambda p, k: (p[k][0], p[k][1] + PAGE_Y)                     # noqa: E731
        if t < ev["enter"]:                                                                     # the door: name, PIN
            u = float(np.interp(t, [a, ev["user"] - .30, ev["user"] - .08, ev["user"] + .42, ev["pin"], ev["pin"] + .34, ev["enter"]], [0, 0, .25, .72, .82, 1.17, 1.68])); pg = self.clip("login", int(u * 60)); step = 1; taps = [(ev["user"] - .05, at(pin, "user")), (ev["pin"] - .03, at(pin, "pin")), (ev["enter"] - .10, at(pin, "get"))]
            path = [(a, (250, 560)), (ev["user"] - .15, taps[0][1]), (ev["user"] + .30, taps[0][1]), (ev["pin"] - .08, taps[1][1]), (ev["pin"] + .28, taps[1][1]), (ev["enter"] - .12, taps[2][1]), (ev["enter"], taps[2][1])]
        elif t < T["e1"]["t"] - .06:
            pg = self.clip("paint", int((t - ev["enter"]) / (T["e1"]["t"] - .06 - ev["enter"]) * 212)); step = 1; taps, path = [], None
        else:
            b = T["e1"]["t"] - .06; u = float(np.interp(t, [b, ev["name"] - .16, ev["name"], ev["name"] + .32, ev["game"]], [0, .30, .44, .92, 1.6])); pg = self.clip("pit", int(u * 60)); step = 2; taps = [(ev["name"] - .04, at(pit, "puser")), (ev["start"], at(pit, "start"))]; path = [(b, (260, 560)), (ev["name"] - .08, taps[0][1]), (ev["name"] + .25, taps[0][1]), (ev["start"] - .04, taps[1][1]), (ev["game"], taps[1][1])]
        lo = Image.new("RGBA", (W, H), (*NAVY, 255)); fill(lo, 0, 107, W, 19, (24, 28, 44)); fill(lo, 8, 109, W - 16, 15, (44, 50, 72)); paste(lo, text_img("pixelartmechanics.pages.dev", WHITE, scale=1, fnt="silkb", outline=None), W // 2, 110, "mt"); hi = self.up(lo)
        cut = a if t < ev["enter"] else ev["enter"] if step == 1 else T["e1"]["t"] - .06; sl = int((1 - ease_out((t - cut) / .14)) * 60); hi.paste(pg, (0, (PAGE_Y + sl) * Z)); o = Image.new("RGBA", (W, H)); self.steps(o, step, t, a if step == 1 else cut)
        if t < ev["enter"]:
            if t < ev["user"] - .32:
                self.sign(o, "LINK IN BIO", "OPEN THE GARAGE", t, T["d1"]["t"], T["d1"]["t"] + .60)
            for s, k, t1 in (("USERNAME", "user", ev["pin"] - .1), ("PIN", "pin", 99)):
                if ev[k] - .06 <= t < t1:
                    self.word(o, s, 238, ev[k] - .06, t, GOLD, BIG[1:])
        elif step == 1:
            self.word(o, "PAINT IT", 238, T["d2"]["t"], t, WHITE, BIG[1:]) if t < T["d2"]["t"] + .75 else self.word(o, "YOUR WAY!", 238, T["d2"]["t"] + .75, t, FIRE[int(t * 12) % 2], BIG[1:])
        else:
            self.word(o, "JUST YOUR", 236, ev["name"] - .10, t, WHITE, BIG[2:]); self.word(o, "USERNAME", 264, ev["name"] - .02, t, GOLD, BIG[2:])
        if path:
            i = max(k for k in range(len(path)) if path[k][0] <= t + 1e-6); q0 = path[i]; q1 = path[min(i + 1, len(path) - 1)]; k = smooth((t - q0[0]) / max(q1[0] - q0[0], 1e-3)); self.pointer(o, q0[1][0] + (q1[1][0] - q0[1][0]) * k, q0[1][1] + (q1[1][1] - q0[1][1]) * k, t, taps)
        self.flash(o, t, [(cut, .06, WHITE)]); return self.over(hi, o)

    @functools.lru_cache(4)
    def read(self, name):
        with open(os.path.join(ROOT, self.cfg["film"], name)) as f:
            return f.read()

    def sign(self, o, a, b, t, ta, tb):
        fill(o, 20, 268, 320, 92, INK); fill(o, 23, 271, 314, 86, GOLD); fill(o, 26, 274, 308, 80, NAVY); self.word(o, a, 282, ta, t, GOLD, BIG[2:], 300); self.word(o, b, 322, tb, t, WHITE, BIG[3:], 300)

    def game(self, t):
        """The lap, held sideways, with its buttons again below, large."""
        ev = self.ev; i = int(158 + (t - ev["boost"]) * 60); pic = self.clip("corner", i); h = 640; w = int(pic.width * h / pic.height); a = pic.resize((w // 6, h // 6), Image.BILINEAR).crop(((w // 6 - 60) // 2, 0, (w // 6 - 60) // 2 + 60, h // 6)); hi = a.point(lambda v: int(v * .42)).resize((W * Z, H * Z), Image.NEAREST); hi.paste(pic, (0, GAME_Y * Z)); o = Image.new("RGBA", (W, H))
        fill(o, 0, GAME_Y - 3, W, 3, CREAM); fill(o, 0, GAME_Y + GAME_H, W, 3, CREAM); self.steps(o, 2, t, -9); b = self.log[min(max(i, 0), len(self.log) - 1)][0]
        for bit, lab, x, w, col in KEYS:
            on = bool(b & bit); d = 3 if on else 0; h = 78 if bit == 4 else 64; y = 356; fill(o, x + 4, y + 4, w, h, INK); fill(o, x + d, y + d, w, h, col); fill(o, x + 3 + d, y + 3 + d, w - 6, h - 6, col if on else NAVY); c = INK if on else CREAM
            if bit < 4:
                for k in range(11):
                    q = k if bit == 1 else 10 - k; fill(o, x + 14 + 2 * k + d, y + 32 - 2 * (q + 1) + d, 2, 4 * (q + 1), c)
            else:
                paste(o, ps(lab, c), x + w // 2 + d, y + h // 2 - 6 + d, "mt")
        self.word(o, "ONE LAP", 118, ev["game"], t, WHITE, BIG[1:]); self.word(o, "ON YOUR PHONE", 450, ev["game"] + .35, t, GOLD, MID)
        if t >= ev["boost"]:
            self.word(o, "BOOST!", 214, ev["boost"], t, CYAN, BIG)
        self.flash(o, t, [(ev["game"], .07, WHITE), (ev["boost"], .08, CYAN)]); return self.over(hi, o)

    # ------------------------------------------------------------------------------------ comment, message, points
    def comment(self, im, t):
        ev = self.ev; a = ev["field"]
        if not a <= t < ev["dm"] + .02:
            return
        d = int((1 - ease_out((t - a) / .14)) * 90); y = 122 - d; n = int(np.clip((t - ev["type"]) / .11 + 1, 0, 4)) if t >= ev["type"] else 0; sent = t >= ev["post"]; fill(im, 14, y, 332, 66, INK); fill(im, 16, y + 2, 328, 62, CREAM); fill(im, 24, y + 14, 38, 38, PINK); paste(im, ps("Y", INK, 3), 44, y + 22, "mt"); paste(im, ps("YOUR-NAME", (96, 92, 130)), 72, y + 9); s = "KART"[:n]
        if s:
            paste(im, ps(s, INK, 4), 70, y + 22)
        elif not sent:
            paste(im, ps("ADD A COMMENT...", (150, 146, 176)), 72, y + 32)
        fill(im, 262, y + 22, 74, 30, INK); fill(im, 264, y + 24, 70, 26, GOLD if abs(t - ev["post"]) < .1 else GREEN if sent else CYAN); paste(im, ps("SENT" if sent else "POST", INK), 299, y + 32, "mt")

    def message(self, im, t):
        """The message everyone gets: PIN and friend code (invented ones)."""
        u = t - self.ev["dm"]
        if u < 0:
            return
        d = int((1 - ease_out(u / .12)) * 340); x = 22 + d; y = 122; fill(im, x, y, 316, 118, INK); fill(im, x + 3, y + 3, 310, 112, (44, 40, 92)); fill(im, x + 3, y + 3, 310, 22, PINK); paste(im, ps("DIRECT MESSAGE", INK), x + 12, y + 10); paste(im, ps("NOW", INK), x + 302, y + 10, "rt")
        paste(im, ps("YOUR PIN", GREY), x + 14, y + 36); paste(im, ps("481516", GOLD, 3), x + 14, y + 50); paste(im, ps("FRIEND CODE", GREY), x + 14, y + 84)
        if u > .30:
            paste(im, ps("PKC-7KART5", CYAN, 1), x + 14, y + 98); k = int((1 - ease_out((u - .30) / .1)) * 12); fill(im, x + 180 - k, y + 82 - k, 120 + 2 * k, 26 + 2 * k, GREEN); paste(im, ps("KEEP THEM!", INK), x + 240, y + 91, "mt")

    def points(self, im, t, fr):
        ev = self.ev; self.steps(im, 3, t, F.SHOT["p_points"]["t0"]); T = self.T["f1"]
        for i, ((pid, _), k, lap, c) in enumerate(zip(F.ROW, ("zero", "one", "two", "three"), ("NO LAP", "1:41.380", "1:35.612", "1:24.057"), (RED, CREAM, CYAN, GOLD))):
            a = fr.anchors.get(f"kart:{pid}")
            if a is None or a[2] < .4 or t < ev[k] - .10 or (i == 0 and t > ev["one"] - .10):
                continue
            u = t - ev[k] + .10; q = ps(("0", "+1", "+2", "+3")[i], INK, (4, 3, 3, 4)[i]); j = int((1 - ease_out(u / .10)) * 26); x = int(np.clip(a[0], 44, W - 44)); y = int(np.clip(a[1] - 70 - 8 * i, 150, 400)) - j; w = q.width + 12
            fill(im, x - w // 2 - 2, y - 2, w + 4, q.height + 8, INK); fill(im, x - w // 2, y, w, q.height + 4, c); paste(im, q, x, y + 4, "mt"); lab = ps(lap, WHITE); fill(im, x - lab.width // 2 - 4, y + q.height + 9, lab.width + 8, 15, INK); paste(im, lab, x, y + q.height + 12, "mt")
        mid = ev["one"] - .30
        if t < mid:
            self.word(im, "NO LAP", 446, T["t"], t, WHITE, BIG); self.word(im, "ZERO POINTS", 500, ev["zero"], t, RED, BIG)
        else:
            self.word(im, "FASTER LAP", 452, mid, t, WHITE, BIG); self.word(im, "MORE POINTS", 494, ev["three"] - .1, t, GOLD, BIG)

    def friend(self, im, t):
        ev = self.ev; self.steps(im, 3, t, -9); u = t - ev["code"]
        if t < ev["plus"]:
            d = int((1 - ease_out(u / .12)) * -330); y = 122; fill(im, 14 + d, y, 332, 66, INK); fill(im, 16 + d, y + 2, 328, 62, CREAM); fill(im, 24 + d, y + 14, 38, 38, CYAN); paste(im, ps("F", INK, 3), 44 + d, y + 22, "mt"); paste(im, ps("YOUR-FRIEND", (96, 92, 130)), 72 + d, y + 9); n = int(np.clip((u - .15) / .045, 0, 10)); paste(im, ps("PKC-7KART5"[:n], INK, 2), 72 + d, y + 28); fill(im, 264 + d, y + 6, 72, 18, GREEN if n == 10 else GREY); paste(im, ps("SENT" if n == 10 else "POST", INK), 300 + d, y + 11, "mt")
            self.word(im, "A FRIEND COMMENTS", 456, self.T["f2"]["t"], t, WHITE, MID); self.word(im, "YOUR CODE?", 486, self.T["f2"]["t"] + .6, t, CYAN, BIG[1:])
        else:
            self.word(im, "+2", 128, ev["plus"], t, FIRE[int(t * 14) % 2], (("ps2p", 12),)); self.word(im, "POINTS!", 232, ev["plus"] + .10, t, WHITE, BIG)

    # ------------------------------------------------------------------------------------ all together
    def frame(self, t):
        t += 1e-6; ev, S, T = self.ev, F.SHOT, self.T
        if t < S["b_smash"]["t0"]:
            return brain_frame(t)
        if S["m_past"]["t0"] <= t < S["r_open"]["t0"]:
            return self.montage(t)
        if S["w_site"]["t0"] <= t < S["p_points"]["t0"]:
            return self.site(t)
        if S["m_power"]["t0"] <= t < S["z_end"]["t0"]:
            return self.power(t)
        fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if shot == "b_smash":
            a = T["b1"]["t"]; self.word(im, "WHO GIVES", 432, a, t, WHITE, BIG); self.word(im, "A F**K", 474, a + .72, t, FIRE[int(t * 14) % 2], (("ps2p", 7),) + BIG)
        elif shot == "r_open":
            self.box(im, 96, t - ev["open"])
            self.word(im, "YOUR KART RACES", 194, ev["open"] + .40, t, WHITE, (("ps2p", 2),)); self.word(im, "IN MY REELS", 218, ev["open"] + .40, t, GOLD, (("ps2p", 2),))
        elif shot == "o_drop":
            self.steps(im, 0, t, S["o_drop"]["t0"]); self.comment(im, t); self.message(im, t)
            if t < ev["kart_land"]:
                self.word(im, "COMMENT", 448, T["c2"]["t"], t, WHITE, BIG); self.word(im, '"KART"', 488, T["c2"]["t"] + .45, t, GOLD, (("ps2p", 6),) + BIG)
            elif t < ev["dm"]:
                self.word(im, "YOUR KART!", 508, ev["kart_land"], t, FIRE[int(t * 12) % 2], BIG)
            else:
                self.word(im, "IN YOUR DMs", 508, ev["dm"] + .1, t, PINK, BIG)
        elif shot == "p_points":
            self.points(im, t, fr)
        elif shot == "f_friend":
            self.friend(im, t)
        elif shot == "z_end" and t < self.cfg["duration"] - .34:
            self.box(im, 96, t - S["z_end"]["t0"])
            if t < T["g2"]["t"] - .04:
                self.word(im, "USE YOUR BRAIN", 512, T["g1"]["t"], t, WHITE, BIG)
            else:
                self.word(im, "COMMENT", 446, T["g2"]["t"] - .04, t, WHITE, BIG); self.word(im, '"KART"', 486, ev["click"], t, FIRE[int(t * 12) % 2], (("ps2p", 7),) + BIG)
        self.flash(im, t, [(S["b_smash"]["t0"], .10, WHITE), (ev["smash"], .08, WHITE), (ev["open"], .08, WHITE), (S["o_drop"]["t0"], .06, WHITE), (ev["kart_land"], .08, CYAN), (S["p_points"]["t0"], .06, WHITE), (ev["three"], .07, GOLD), (S["f_friend"]["t0"], .06, WHITE), (ev["plus"], .12, FIRE[1]), (S["z_end"]["t0"], .08, WHITE), (ev["click"], .08, GOLD)]); return self.up(im)

    def cover(self, t):
        fr = self.idx.at(t); im = fr.img.copy(); self.fx.draw(im, self.idx.shot_of(fr), fr.meta["t"], fr.meta, fr.depth); self.box(im, 96, 9.0); return self.up(im)


@functools.lru_cache(8)
def jpg_png(p):
    return Image.open(p).convert("RGB")


def cut():
    """The moments of the past races as 360x640 pictures. Race 4 is drawn again from its frames, without its graphics."""
    reels = {}
    for kind in ("montage", "power"):
        for i, (src, a, d, _) in enumerate(F.CFG[kind]):
            out = os.path.join(ROOT, F.CFG["clips"], f"{kind}{i}"); os.makedirs(out, exist_ok=True); [os.remove(p) for p in glob.glob(out + "/*.png")]
            if src.endswith(".mp4"):
                subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(d + .05), "-i", os.path.join("/mnt/project-files", src), "-vf", "scale=360:640:flags=area", os.path.join(out, "%04d.png")], check=True); continue
            if src not in reels:
                M = __import__("pkc_anim." + src, fromlist=["x"]); reels[src] = (FrameIndex(os.path.join(ROOT, "renders", src, "anim")), FX(M.EV, M.plan, M.particles))
            idx, fx = reels[src]
            for k in range(int(d * 60) + 2):
                fr = idx.at(a + k / 60); im = fr.img.copy(); fx.draw(im, idx.shot_of(fr), fr.meta["t"], fr.meta, fr.depth); im.convert("RGB").save(os.path.join(out, f"{k:04d}.png"))
            print("[cut]", kind, i, src, flush=True)


def encode(reel, out, fps, a, b, crf, audio=None):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(fps), "-i", "-"] + (["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"] if audio else []) + ["-c:v", "libx264", "-preset", "veryfast" if crf > 20 else "medium", "-threads", "1", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(reel.frame(i / fps).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cut", action="store_true"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG")); ap.add_argument("--preview", type=int, default=0, metavar="N"); ap.add_argument("--part", default="0/1"); ap.add_argument("--cover", nargs=2, metavar=("TIME", "PNG")); ap.add_argument("--out"); a = ap.parse_args(); cv2.setNumThreads(1)
    if a.cut:
        return cut()
    reel = Reel(FrameIndex(os.path.join(OUT, "anim")))
    if a.cover:
        return reel.cover(float(a.cover[0])).save(a.cover[1])
    if a.stills:
        ims = [reel.frame(float(x)).resize((W, H), Image.LANCZOS) for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        return sheet.save(a.stills[1])
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps)); mix = os.path.join(OUT, "audio/mix.wav")
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race5_open") + (f"_{k}" if n > 1 else "") + ".mp4"); encode(reel, out, fps, N * k // n, N * (k + 1) // n, 27 if a.preview else 18, mix if n == 1 and os.path.exists(mix) else None); print("[race5_open] wrote", out)


if __name__ == "__main__":
    main()
