"""The phone scene of "Race 1, part 2": a cursor follows the page, opens the link in bio, and walks into the website's museum.

Real pages at 1080 x 1920 (pkc_trailer/film_site.cjs writes data/local/web/film/), under a bar with the three steps. The
bar, the cursor and the marks are the reel's pixels, three times enlarged like everything else in it.
"""
from __future__ import annotations
import glob
import json
import os

import numpy as np
from PIL import Image

from pkc_trailer.animatic import H, W, dither_mix
from pkc_trailer.formation import fit_text
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, WHITE, ease_out, paste, text_img
from pkc_trailer.phone import CURSOR
from pkc_trailer.race1 import fill

Z = 3
CASE = (122, 326)                 # where the first case stands in the hall after the drag, css px of the page
PLATE = (120, 196, 103, 34)       # the engraved plate in the close view: x, y, w, h
STEPS = (("FOLLOW", 14, 86), ("LINK IN BIO", 104, 120), ("MUSEUM", 228, 88))


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Tour:
    def __init__(self, root, ev, site):
        self.dir, self.ev, self.site = root, ev, site
        load = lambda n: Image.open(os.path.join(root, n + ".png")).convert("RGB")                       # noqa: E731
        self.ig = [load(f"ig{i}") for i in range(3)]
        self.clips = {k: sorted(glob.glob(os.path.join(root, k + "_*.png"))) for k in ("home", "hall", "case")}
        with open(os.path.join(root, "pos.json")) as f:
            self.pos = json.load(f)
        self.cache = (None, None)

    def clip(self, name, u, fps=60):
        fs = self.clips[name]; p = fs[min(max(int(u * fps + 1e-6), 0), len(fs) - 1)]
        if self.cache[0] != p:
            self.cache = (p, Image.open(p).convert("RGB"))
        return self.cache[1]

    def page(self, t):
        """-> picture of the page, its top in low-res px, is it the website"""
        ev = self.ev
        if t < ev["tap_row"] + 0.10:
            if t < ev["tap_link"] + 0.06:
                return self.ig[t >= ev["tap_follow"] + 0.04], 110, False
            k = ease_out((t - ev["tap_link"] - 0.06) / 0.20); a = self.ig[1].point(lambda v: int(v * (1 - 0.67 * k))); top = 198 * Z
            a.paste(self.ig[2].crop((0, top, a.width, a.height)), (0, a.height - int((a.height - top) * k)))
            return a, 110, False
        if t < ev["tap_museum"] + 0.10:
            return self.clip("home", t - ev["tap_row"] - 0.10), 126, True
        if t < ev["tap_case"] + 0.05:
            return self.clip("hall", t - ev["tap_museum"] - 0.10), 126, True
        return self.clip("case", t - ev["tap_case"] - 0.05), 126, True

    def cursor(self, t):
        """Position in low-res px: rests on every target when it is tapped."""
        ev, p = self.ev, self.pos; at = lambda q, y: (q[0], q[1] + y)                                     # noqa: E731
        a, b, d = p["drag"]; hall = ev["tap_museum"] + 0.10
        keys = [(ev["tour"] + 0.10, (300, 600)), (ev["tap_follow"] - 0.10, at(p["follow"], 110)), (ev["tap_follow"] + 0.15, at(p["follow"], 110)), (ev["tap_link"] - 0.10, at(p["link"], 110)),
                (ev["tap_link"] + 0.20, at(p["link"], 110)), (ev["tap_row"] - 0.10, at(p["row"], 110)), (ev["tap_row"] + 0.20, at(p["row"], 110)), (ev["tap_museum"] - 0.10, at(p["museum"], 126)),
                (ev["tap_museum"] + 0.08, at(p["museum"], 126)), (hall + 0.15, at(a, 126)), (hall + 0.15 + d, at(b, 126)), (ev["tap_case"] - 0.08, at(CASE, 126)), (ev["tap_case"] + 0.35, at(CASE, 126)),
                (ev["tap_case"] + 0.95, (262, 372))]
        if t <= keys[0][0]:
            return keys[0][1]
        for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
            if t < t1:
                k = smooth((t - t0) / (t1 - t0)); return p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
        return keys[-1][1]

    def draw_cursor(self, im, t):
        ev = self.ev; x, y = (int(round(v)) for v in self.cursor(t)); taps = [ev[k] for k in ("tap_follow", "tap_link", "tap_row", "tap_museum", "tap_case")]
        hall = ev["tap_museum"] + 0.10; held = hall + 0.13 <= t < hall + 0.17 + self.pos["drag"][2] or any(-0.03 <= t - k < 0.09 for k in taps)
        a = np.asarray(im).copy(); yy, xx = np.mgrid[0:H, 0:W]
        for k in taps:
            u = t - k
            if 0 <= u < 0.34:
                d = np.hypot(xx - x, yy - y); a[(np.abs(d - 5 - 70 * u) < 2.6 * (1 - u / 0.34) + 0.5), :] = (*CYAN, 255)
        for r, row in enumerate(CURSOR):
            for c, v in enumerate(row):
                for i in range(4):                                       # twice the size of the trailer's: it is the guide here
                    q, w = y + 2 * r + i // 2 + held, x + 2 * c + i % 2 + held
                    if v != "." and 0 <= q < H and 0 <= w < W:
                        a[q, w] = (*(INK if v == "X" else CYAN if held else WHITE), 255)
        im.paste(Image.fromarray(a, "RGBA"))

    def bar(self, im, t):
        ev = self.ev; done = (ev["tap_follow"], ev["tap_row"], ev["tap_case"])
        for i, (lab, x, w) in enumerate(STEPS):
            ok = t >= done[i]; now = not ok and (i == 0 or t >= done[i - 1])
            fill(im, x, 78, w, 26, GOLD if now else CYAN if ok else (70, 70, 110)); fill(im, x + 2, 80, w - 4, 22, NAVY)
            fill(im, x + 2, 80, 16, 22, GOLD if now else CYAN if ok else (70, 70, 110)); paste(im, text_img(str(i + 1), INK, scale=1, fnt="ps2p", outline=None), x + 10, 85, "mt")
            paste(im, fit_text(lab, CREAM if now or ok else (130, 130, 170), w - 22, styles=(("ps2p", 1), ("silkb", 1)), outline=None), x + 20 + (w - 22) // 2, 85, "mt")

    def frame(self, t):
        pg, y0, web = self.page(t); u = t - self.ev["tour"]; slide = int((1 - ease_out(u / 0.16)) * 90)
        lo = Image.new("RGBA", (W, H), (*INK, 255)); fill(lo, 0, 0, W, 110, NAVY)
        if web:
            fill(lo, 0, 107, W, 19, (24, 28, 44)); fill(lo, 8, 109, W - 16, 15, (44, 50, 72)); paste(lo, text_img(self.site, WHITE, scale=1, fnt="silkb", outline=None), W // 2, 110, "mt")
        self.bar(lo, t); hi = lo.convert("RGB").resize((W * Z, H * Z), Image.NEAREST); hi.paste(pg, (0, (y0 + slide) * Z))
        over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        v = t - self.ev["tap_case"] - 1.15
        if v > 0:                                                         # look here: four corners round the engraved name
            x, y, w, h = PLATE; y += y0; g = int(10 * (1 - ease_out(v / 0.18))) + (int(v * 4) % 2) * 2 + 3
            for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                X, Y = (x - g, x + w + g)[sx], (y - g, y + h + g)[sy]
                fill(over, X - (14 if sx else 0), Y - (3 if sy else 0), 14, 3, GOLD); fill(over, X - (3 if sx else 0), Y - (14 if sy else 0), 3, 14, GOLD)
        self.draw_cursor(over, t)
        if u < 0.07:
            dither_mix(over, WHITE, 1 - u / 0.07)
        over = over.resize(hi.size, Image.NEAREST); hi.paste(over, (0, 0), over)
        return hi
