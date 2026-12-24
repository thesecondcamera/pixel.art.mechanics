"""The nine test versions of "Pick a kart": edits of rendered shots with their own words, from config/race2_more.yaml.

    .venv/bin/python -I pkc_trailer/race2_more.py v3_cosa_puo_andare_storto --stills 0,1.5,3 out.png
    .venv/bin/python -I pkc_trailer/race2_more.py v3_cosa_puo_andare_storto                             # mp4, after its audio

Shots keep the clock they were rendered with, so particles and the saucer's beam follow the cut by themselves.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_more as M  # noqa: E402
from pkc_anim import race2_pick as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import AnimFrame  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, hex_rgb, paste, text_img  # noqa: E402
from pkc_trailer.race1 import cross, fill  # noqa: E402
from pkc_trailer.race1_part2 import encode, ps  # noqa: E402
from pkc_trailer.race2_pick import FOUR, Reel as Pick  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_more")
FOLDER = {"k": os.path.join(ROOT, "renders/race2_pick"), "m": OUT}
TAKES = {g: os.path.join(ROOT, "cache/vo_gemini/Orus", d, f"take_{g}.wav") for g, d in zip("ABCDE", ("fl_race2_pick",) * 2 + ("fl_race2_more",) * 3)}


def load(name):
    with open(os.path.join(ROOT, "config/race2_more.yaml")) as f:
        c = yaml.safe_load(f)[name]
    for ln in c["lines"]:
        ln.extend([None] * (7 - len(ln)))
    c["said"] = [ln[0] + (ln[3] - ln[2]) / (ln[6] or 1.0) for ln in c["lines"]]
    return c


LOOP = 3.5                                                    # the four boxes play again after this long


class Shots:
    """(shot, time in its clock) -> rendered frame."""

    def __init__(self, sub="anim"):
        self.sub, self.keys, self.cache = sub, {}, {}

    def at(self, shot, t):
        d = os.path.join(FOLDER[shot[0]], self.sub, shot)
        if shot not in self.keys:
            self.keys[shot] = np.array(sorted(int(p[1:6]) for p in os.listdir(d) if p.endswith("_px.png")))
        k = self.keys[shot]; f = int(k[max(0, np.searchsorted(k, int(round(t * 60)), side="right") - 1)])
        if self.cache.get(shot, (None,))[0] != f:
            self.cache[shot] = (f, AnimFrame(os.path.join(d, f"f{f:05d}")))
        return self.cache[shot][1]


class Reel(Pick):
    def __init__(self, name, sub="anim"):
        self.c = c = load(name); self.cfg = {"duration": c["duration"]}; self.shots = Shots(sub); self.ev = F.EV; self.fx = FX(F.EV, M.plan, M.particles)
        self.hue = {p: hex_rgb(F.CFG["palette_hex"][col]) for p, (_, col) in F.DRIVERS.items()}; self.label = {p: n.upper() for p, (n, _) in F.DRIVERS.items()}
        self.named = {"white": (244, 244, 240), "cyan": CYAN, **{F.DRIVERS[p][1]: self.hue[p] for p in FOUR}}
        self.captions = [(ln[0], ln[5] or s + 0.3, ln[4].split("|"), s) for ln, s in zip(c["lines"], c["said"]) if ln[4]]

    # ------------------------------------------------------------------------------------ the picture
    def seg(self, t):
        return next(s for s in reversed(self.c["segs"]) if t >= s[0] - 1e-6)

    def picture(self, shot, src):
        fr = self.shots.at(shot, src); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if shot == "k_blue":
            self.cone(im, src, fr)
        elif shot == "m_ufo":                                    # the same beam, round another kart
            a = fr.anchors; keep = a.get(f"kart:{F.BLUE}"); a[f"kart:{F.BLUE}"] = a.get(f"kart:{M.UFO_KART}")
            if a[f"kart:{F.BLUE}"] is None:
                del a[f"kart:{F.BLUE}"]
            self.cone(im, src, fr)
            if keep:
                a[f"kart:{F.BLUE}"] = keep
        return im, fr

    def grid(self, t):
        im = Image.new("RGBA", (W, H), (*INK, 255))
        for i, (shot, a, hit, no, what) in enumerate(self.c["grid"]):
            end = {"m_shark": 6.20, "m_ufo": 10.55, "m_friday": 5.25, "k_green": 18.90}[shot]; again = t % LOOP; src = min(a + again, end); cell, _ = self.picture(shot, src); x, y = 180 * (i % 2), 104 + 228 * (i // 2); hue = self.hue[FOUR[i]]
            im.paste(cell.resize((180, 320), Image.BOX).crop((0, 40, 180, 268)), (x, y)); gone = a + t - hit
            for r in ((x, y, 180, 2), (x, y + 226, 180, 2), (x, y, 2, 228), (x + 178, y, 2, 228)):
                fill(im, *r, INK)
            pop = 1 if t < 0.08 * i else 0; fill(im, x + 8, y + 192, 30, 30, INK); fill(im, x + 10, y + 194, 26, 26, hue); paste(im, ps(no, NAVY if i > 1 else WHITE, 2 + pop), x + 24, y + 208, "mm")
            if gone >= 0.25:
                j = int((1 - ease_out((gone - 0.25) / 0.10)) * 8); lab = fit_text(what, NAVY if i > 1 else WHITE, 128, styles=[("ps2p", 2), ("silkb", 2), ("ps2p", 1)], outline=None); fill(im, x + 40 - j, y + 192 - j, 134 + 2 * j, 30 + 2 * j, INK); fill(im, x + 42 - j, y + 194 - j, 130 + 2 * j, 26 + 2 * j, hue); paste(im, lab, x + 107, y + 208, "mm")
        return im

    # ----------------------------------------------------------------------------------------- words
    def title(self, im, t, a, text):
        rows = text.split("|"); room = 330; k = 0.10; y = 112 if self.seg(t)[1] != "grid" else 38
        size = max(s for s in range(1, 7) if all(text_img(r, WHITE, scale=s, fnt="ps2p").width <= room for r in rows)); size = min(size, 6 if y > 100 else 3)
        for i, r in enumerate(rows):
            j = 0 if a <= 0 else int((1 - ease_out((t - a - 0.05 * i) / k)) * 14)
            paste(im, text_img(r, GOLD if i == len(rows) - 1 else WHITE, scale=size, fnt="ps2p"), W // 2, y + i * (11 * size + 2) - j, "mt")

    def sender(self, im, t, a, text):
        """The request to send the reel: a plate with the paper plane of the share button."""
        rows = text.split("|"); j = int((1 - ease_out((t - a) / 0.12)) * 14); y = 36 if self.seg(t)[1] == "grid" else 112 if t < self.c["cta"] else 452
        fill(im, 8 - j, y - j, 344 + 2 * j, 62 + 2 * j, INK); fill(im, 11 - j, y + 3 - j, 338 + 2 * j, 56 + 2 * j, WHITE); b = int(t * 4) % 2 * 2; x0, y0 = 20 + b, y + 16 - b; d = ImageDraw.Draw(im); pink = (225, 48, 108, 255)
        d.polygon([(x0, y0 + 10), (x0 + 32, y0), (x0 + 14, y0 + 18)], fill=pink); d.polygon([(x0 + 32, y0), (x0 + 22, y0 + 31), (x0 + 14, y0 + 18)], fill=(170, 28, 84, 255))
        style = next(q for q in (("ps2p", 2), ("silkb", 2), ("ps2p", 1)) if all(text_img(r, NAVY, scale=q[1], fnt=q[0], outline=None).width <= 286 for r in rows))
        for i, r in enumerate(rows):
            paste(im, text_img(r, NAVY, scale=style[1], fnt=style[0], outline=None), 202, y + (10 if len(rows) > 1 else 21) + 23 * i, "mt")

    def ring(self, im, t, a, fr):
        k = fr.anchors.get(f"kart:{F.WHITE}")
        if k is None or k[2] <= 0:
            return
        x, y = k[0], k[1] + 230.0 / k[2]; r = max(18.0, 420.0 / k[2]) * (1 + 1.6 * (1 - ease_out((t - a) / 0.18))); yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx - x, yy - y)
        px = np.asarray(im).copy(); px[..., :3][d > r + 2] = (px[..., :3][d > r + 2] * 0.45).astype(np.uint8); px[(d > r - 3) & (d < r + 3), :3] = INK; px[(d > r - 2) & (d < r + 2), :3] = GOLD; im.paste(Image.fromarray(px, "RGBA"))
        paste(im, text_img("5", GOLD, scale=4, fnt="ps2p"), min(max(x, 30), W - 30), y - r - 8, "mb")

    def panel(self, im, t):
        u = t - self.c["cta"]; j = int((1 - ease_out(u / 0.12)) * 16); on = int(u * 3) % 2 == 0 or u < 0.8; fill(im, CX - 154 - j, 78 - j, 308 + 2 * j, 140 + 2 * j, INK); fill(im, CX - 150 - j, 82 - j, 300 + 2 * j, 132 + 2 * j, WHITE if on else CYAN)
        paste(im, ps("COMMENT THE WORD", NAVY, 2), CX, 92, "mt"); paste(im, text_img("KART", RED if on else NAVY, scale=7, fnt="ps2p", outline=None), CX, 119, "mt"); paste(im, ps("RACE IN A FEW DAYS", NAVY, 2), CX, 187, "mt")

    def crossed(self, im, t):
        fill(im, 10, 78, 340, 26, INK)
        for i, p in enumerate(FOUR):
            x = 13 + 84 * i; u = t - self.c["strip"][p]; fill(im, x, 80, 83, 22, self.hue[p] if u < 0 else tuple(int(v * 0.28) for v in self.hue[p]))
            if u < 0:
                paste(im, ps(self.label[p], self.ink(p)), x + 42, 86, "mt")
            else:
                q = cross(5 if u < 0.05 else 4 if u < 0.10 else 2); im.alpha_composite(q, (min(max(x + 42 - q.width // 2, 0), W - q.width), max(91 - q.height // 2, 0)))

    def frame(self, t):
        c = self.c; t0, shot, a, v = self.seg(t); inside = lambda r: r[0] <= t < r[1]                                         # noqa: E731
        if shot == "grid":
            im, fr = self.grid(t), None
        else:
            im, fr = self.picture(shot, a + (t - t0) * v)
        for r in c.get("ring", []):
            if inside(r) and fr:
                self.ring(im, t, r[0], fr)
        if c.get("names") and inside(c["names"]) and fr:
            for i, p in enumerate(FOUR):
                k = fr.anchors.get(f"kart:{p}")
                if k:
                    self.flag(im, k[0], k[1] - 4, self.label[p], self.hue[p], self.ink(p), 1, int(t * 6 + i) % 2 * 2)
        for r in c.get("flag", []):
            k = fr.anchors.get(r[2]) if fr and inside(r) else None
            if k and k[2] > 0 and -20 < k[0] < W + 20:
                col = self.named[r[4]]; big = 2 if len(r[3]) < 16 else 1; self.flag(im, k[0], max(k[1] - (0 if r[2] != "giant" else 30), 215), r[3], col, WHITE if r[4] in ("red", "blue") else NAVY, big, int(t * 5) % 2 * 3)
        if "strip" in c and t < 19.25:
            self.crossed(im, t)
        for r in c.get("title", []):
            if inside(r):
                self.title(im, t, r[0], r[2])
        for r in c.get("plate", []):
            if inside(r):
                self.stamp(im, r[2], r[3], t - r[0], self.named[r[4]], WHITE if r[4] in ("red", "blue") else NAVY, c.get("plate_y", 112))
        if t >= c["cta"]:
            self.panel(im, t)
        for r in c.get("send", []):
            if inside(r):
                self.sender(im, t, r[0], r[2])
        for x, d, col in [(s[0], 0.06, WHITE) for s, q in zip(c["segs"][1:], c["segs"]) if s[1] != q[1]] + [(c["cta"], 0.10, CYAN)]:
            if 0 <= t - x < d:
                dither_mix(im, col, 0.8 * (1 - (t - x) / d))
        self.draw_captions(im, t); return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG")); ap.add_argument("--out", default=None)
    a = ap.parse_args(); reel = Reel(a.name)
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; sheet = Image.new("RGB", (W * len(ims), H))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * i, 0))
        sheet.save(a.stills[1]); return
    out = a.out or os.path.join(OUT, a.name + ".mp4"); encode(reel, out, os.path.join(OUT, "audio", a.name, "mix.wav"), 60, False, 0, int(round(reel.c["duration"] * 60))); print("[race2_more] wrote", out)


if __name__ == "__main__":
    main()
