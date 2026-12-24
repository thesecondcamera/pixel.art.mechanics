"""Compositor of the reel "Pick a kart": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race2_pick.py --stills 0,5.4,9 out.png [--frames anim_preview]
    .venv/bin/python -I pkc_trailer/race2_pick.py --preview                     # preview.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/race2_pick.py --part 0/4                    # the final, in parts (60 fps, no sound)
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_pick as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, hex_rgb, paste, text_img  # noqa: E402
from pkc_trailer.race1 import cross, fill  # noqa: E402
from pkc_trailer.race1_part2 import encode, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_pick")
FOUR = (F.RED, F.BLUE, F.YELLOW, F.GREEN)


class Reel:
    def __init__(self, cfg, idx):
        self.cfg, self.ev, self.idx = cfg, cfg["events"], idx; self.fx = FX(self.ev, F.plan, F.particles)
        self.hue = {p: hex_rgb(cfg["palette_hex"][c]) for p, (_, c) in cfg["drivers"].items()}; self.label = {p: n.upper() for p, (n, _) in cfg["drivers"].items()}
        self.captions = [(ln["t"], ln.get("until", ln["t1"] + 0.3), ln["caption"].split("|"), ln["t1"]) for ln in cfg["voice"]["lines"] if ln.get("caption")]
        self.captions = [(a, min(b, self.captions[i + 1][0]) if i + 1 < len(self.captions) else b, x, e) for i, (a, b, x, e) in enumerate(self.captions)]

    def ink(self, pid):
        return NAVY if pid in (F.YELLOW, F.GREEN, F.WHITE) else WHITE

    def draw_captions(self, im, t):
        for t0, t1, lines, said in self.captions:
            if t0 <= t < t1:
                scale = 3 if max(map(len, lines)) <= 12 else 2; step = 10 * scale + 2; y = (508 if t0 < 3 else 500) - step * len(lines)
                for i, s in enumerate(lines):
                    on = t0 + (said - t0) * 0.45 * i
                    if t >= on:
                        paste(im, fit_text(s, GOLD if i == len(lines) - 1 else WHITE, 312, styles=[("ps2p", k) for k in range(scale, 0, -1)]), CX, y + i * step + int((1 - ease_out((t - on) / 0.10)) * 8), "mt")

    def flag(self, im, x, y, txt, col, ink, scale=1, bob=0):
        """A plate with a tip that points down at (x, y)."""
        lab = ps(txt, ink, scale); w, h = lab.width + 10, lab.height + 6; x = int(min(max(x, w / 2 + 8), W - w / 2 - 8)); y = int(y) - h - 9 + bob
        fill(im, x - w // 2 - 2, y - 2, w + 4, h + 4, INK); fill(im, x - w // 2, y, w, h, col)
        for k in range(6):
            fill(im, x - 6 + k - 2, y + h + k, 16 - 2 * k, 2, INK); fill(im, x - 6 + k, y + h + k, 12 - 2 * k, 1, col)
        paste(im, lab, x, y + 4, "mt")

    def strip(self, im, t):
        """Who is left: the four that could be picked. The fifth kart is not listed, and nobody says so."""
        fill(im, 10, 78, 340, 26, INK)
        for i, p in enumerate(FOUR):
            x = 12 + 84 * i + (i > 0) * 1; gone = t >= self.cfg["out"][p][0]; c = tuple(int(v * 0.28) for v in self.hue[p]) if gone else self.hue[p]; fill(im, x, 80, 83, 22, c)
            if not gone:
                paste(im, ps(self.label[p], self.ink(p)), x + 42, 86, "mt")
            else:
                u = t - self.cfg["out"][p][0]; s = 5 if u < 0.05 else 4 if u < 0.10 else 2; q = cross(s); paste(im, q, x + 42, 91, "mm") if s == 2 else im.alpha_composite(q, (min(max(x + 42 - q.width // 2, 0), W - q.width), max(91 - q.height // 2, 0)))

    def stamp(self, im, a, b, u, col, ink, y=112):
        j = int((1 - ease_out(u / 0.10)) * 18); fill(im, CX - 140 - j, y - j, 280 + 2 * j, 80 + 2 * j, WHITE); fill(im, CX - 137 - j, y + 3 - j, 274 + 2 * j, 74 + 2 * j, col)
        paste(im, ps(a, ink, 2), CX, y + 10, "mt"); paste(im, fit_text(b, ink, 262, styles=[("ps2p", 4), ("ps2p", 3), ("ps2p", 2)], outline=None), CX, y + 34, "mt")

    def cone(self, im, t, fr):
        """The saucer's beam, down to the tarmac, behind the kart it is taking."""
        a, g, k = fr.anchors.get("ufo"), fr.anchors.get("ground"), fr.anchors.get(f"kart:{F.BLUE}")
        if a is None or not self.ev["lift"] - 0.30 <= t < self.ev["sucked"] + 0.12:
            return
        s = ease_out((t - self.ev["lift"] + 0.30) / 0.2); yy, xx = np.mgrid[0:H, 0:W]; top, bot = a[1] + 6, g[1] + 4; v = (yy - top) / max(bot - top, 1); half = (16 + 46 * v) * s
        d = np.abs(xx - a[0] - (g[0] - a[0]) * v); inside = (v >= 0) & (v <= 1) & (d < half) & (fr.depth > (k[2] if k else a[2]) - 0.7); th = ov.BAYER4[yy % 4, xx % 4]
        x = np.asarray(im).copy(); x[inside & (th < np.where(((yy + int(t * 120)) % 22) < 3, 0.85, 0.40)), :3] = (120, 250, 245); x[inside & (d < half * 0.35) & (th < 0.35), :3] = (235, 255, 250); im.paste(Image.fromarray(x, "RGBA"))

    def hook(self, im, t, fr):
        beat = int(3 * max(0.0, 1 - (t % 0.349) / 0.10)); paste(im, text_img("PICK A", WHITE, scale=3, fnt="ps2p"), CX, 116, "mt"); paste(im, text_img("KART!", GOLD, scale=6, fnt="ps2p"), CX, 146 - beat, "mt")
        for i, p in enumerate(FOUR):
            a = fr.anchors.get(f"kart:{p}")
            if a:
                self.flag(im, a[0], a[1] - 4, self.label[p], self.hue[p], self.ink(p), 1, int(t * 6 + i) % 2 * 2)
        u = t - self.ev["count"]
        if 0 <= u < 2.16:
            k = int(u / 0.72); v = u - 0.72 * k; paste(im, text_img(str(3 - k), (GOLD, (255, 138, 31), RED)[k], scale=9 if v > 0.07 else 11, fnt="ps2p"), CX, 392 if v > 0.07 else 384, "mt")

    def frame(self, t):
        ev = self.ev; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth); a = fr.anchors.get(f"kart:{F.WHITE}")
        if shot == "k_blue":
            self.cone(im, t, fr)
        if shot == "k_green" and ev["notice"] + 0.25 <= t < ev["cross"] and a and a[2] > 0:
            self.flag(im, a[0], a[1] + 14, "???", (244, 244, 240), NAVY, 2, int(t * 5) % 2 * 3)
        if shot == "k_empty":
            s = fr.anchors.get("seat")
            if s and t < ev["cta"] - 0.35 and t > 23.35:
                self.flag(im, s[0], s[1] - 6, "NOBODY" if t < ev["seat"] else "YOUR SEAT", (244, 244, 240) if t < ev["seat"] else CYAN, NAVY, 2, int(t * 5) % 2 * 3)
            u = t - ev["cta"]
            if u >= 0:
                j = int((1 - ease_out(u / 0.12)) * 16); on = int(u * 3) % 2 == 0 or u < 0.8; fill(im, CX - 154 - j, 78 - j, 308 + 2 * j, 140 + 2 * j, INK); fill(im, CX - 150 - j, 82 - j, 300 + 2 * j, 132 + 2 * j, WHITE if on else CYAN)
                paste(im, ps("COMMENT THE WORD", NAVY, 2), CX, 92, "mt"); paste(im, text_img("KART", RED if on else NAVY, scale=7, fnt="ps2p", outline=None), CX, 119, "mt"); paste(im, ps("RACE IN A FEW DAYS", NAVY, 2), CX, 187, "mt")
            if t >= 28.05:
                j = int((1 - ease_out((t - 28.05) / 0.12)) * 8); paste(im, text_img("SEND THIS TO", WHITE, scale=2, fnt="ps2p"), CX, 456 + j, "mt"); paste(im, text_img("WHOEVER PICKED RED", GOLD, scale=2, fnt="ps2p"), CX, 478 + j, "mt")
        else:
            self.strip(im, t)
        for p, (_, what, t0, t1) in self.cfg["out"].items():
            if t0 <= t < t1:
                self.stamp(im, self.label[p] + (" WAS" if p == F.GREEN else " GOT"), what, t - t0, self.hue[p], self.ink(p))
        if ev["cross"] <= t < 22.85:
            self.stamp(im, "THE WINNER IS", "WHITE?!", t - ev["cross"], (244, 244, 240), NAVY)
        if shot == "k_pick":
            self.hook(im, t, fr)
        cuts = [s["t0"] for s in self.cfg["shots"][1:]] + [ev["cut"]]
        for t0, d, col in [(x, 0.06, WHITE) for x in cuts] + [(ev["hit"], 0.08, WHITE), (ev["clang"], 0.10, WHITE), (ev["cross"], 0.10, GOLD), (ev["cta"], 0.10, CYAN)]:
            if 0 <= t - t0 < d:
                dither_mix(im, col, 0.8 * (1 - (t - t0) / d))
        self.draw_captions(im, t); return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)")
    ap.add_argument("--frames", default="anim", help="folder of the rendered frames under renders/race2_pick")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(); reel = Reel(F.CFG, FrameIndex(os.path.join(OUT, a.frames)))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1]); return
    fps = 30 if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps))
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race2_pick") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, a.preview, N * k // n, N * (k + 1) // n); print("[race2_pick] wrote", out)


if __name__ == "__main__":
    main()
