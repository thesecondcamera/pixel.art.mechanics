"""Compositor of the reel "Race 4, part 2": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race4_part2.py --preview 6    # whatever is in renders/race4_part2/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race4_part2.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png | --cover 58.0 out.png

As part 1, but when the song begins the graphics of the race go away: two black bands, the words, nothing else. What the two
remember is seen through old film; the face in the fire is laid over the explosion.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race4_part2 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_look import garage  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer import race4_part1 as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, SMALL, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race4_part2")
O_FROM, O_LEN = F.CFG["open"]["from"], F.CFG["open"]["len"]
VOICE = {"M": (255, 176, 84), "H": (255, 142, 142), "K": (255, 176, 176), "L": (255, 208, 110)}


def film(im, t, first):
    """Old film: warm, darker towards the corners, with dust; it opens from white."""
    a = np.asarray(im.convert("RGB")).astype(np.float32); g = a.mean(2, keepdims=True); a = (a * .72 + g * np.array([1.12, .98, .74]) * .28) * np.array([1.05, 1.0, .88]) + np.array([10, 4, 0]); y, x = np.mgrid[0:H, 0:W]; d = np.hypot((x - W / 2) / (W * .62), (y - H / 2) / (H * .60)); lv = np.floor(np.clip(d - .72, 0, .5) * 8 + ((x + y) % 2) * .5) / 8; a *= (1 - .9 * lv)[..., None]; rng = np.random.default_rng(int(t * 12))
    for _ in range(5):
        i, j = rng.integers(0, H - 8), rng.integers(0, W - 4); a[i:i + rng.integers(1, 7), j:j + rng.integers(1, 3)] = rng.choice([250, 40])
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); u = t - first
    if u < .22:
        dither_mix(im, (255, 240, 214), 1 - u / .22)
    return im


class Reel(P1.Reel):
    def __init__(self, cfg, idx):
        R1.Reel.__init__(self, cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.T = {ln["id"]: ln for ln in self.cfg["voice"]["lines"]}; self.gold = {k for k, (_, c) in self.drivers.items() if garage.ENTRIES[c].get("gold")}; self.M = cfg["M"]

    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 25 karts as 25 lamps."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < .45 for x in outs.values()) and int(t * 16) % 2 == 0; fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 4", CREAM), 23, 80); paste(im, ps("PART 2", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(self.drivers):
            hit = 0 <= t - outs.get(pid, 1e9) < .45 and int(t * 16) % 2 == 0; fill(im, 15 + 12 * i, 95, 10, 7, WHITE if hit else (84, 14, 28) if self.out(pid, t) else self.col(pid))

    def standing(self, im, t):
        """The classification: 18 across the line, 7 who went out, and how to be in the next one."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .84)); rows = F.standing(); n = len(F.LEFT)
        fill(im, 10, 76, 310, 26, GOLD); paste(im, ps("RACE 4", INK, 2), 15, 78); paste(im, ps("FINAL", INK), 314, 78, "rt"); paste(im, ps("RESULT", INK), 314, 89, "rt"); fill(im, 10, 104, 190, 14, GREEN); paste(im, ps(f"{n} FINISH", INK), 15, 105); fill(im, 202, 104, 118, 14, RED); paste(im, ps(f"{len(rows) - n} OUT", WHITE), 207, 105)
        for i, (p, _) in enumerate(rows):
            j = i if i < n else i - n; k = ease_out((u - .014 * j - (.12 if i >= n else 0)) / .10)
            if k <= 0:
                continue
            d = int((1 - k) * 330)
            if i < n:
                x, y = 10 - d, 120 + 18 * j; fill(im, x, y, 190, 17, (120, 90, 10) if i == 0 else NAVY); fill(im, x + 24, y, 4, 17, self.col(p)); q = ps(str(i + 1), GOLD if i < 3 else (160, 160, 210)); paste(im, q, x + 2, y + (17 - q.height) // 2); q = fit_text(self.name(p), GOLD if p in self.gold or i == 0 else WHITE, 156, styles=SMALL, outline=None); paste(im, q, x + 31, y + (17 - q.height) // 2)
            else:
                x, y = 202 + d, 120 + 22 * j; fill(im, x, y, 118, 20, (52, 16, 30)); fill(im, x, y, 4, 20, self.col(p)); q = fit_text(self.name(p), (238, 196, 204), 108, styles=SMALL, outline=None); paste(im, q, x + 7, y + (20 - q.height) // 2)
        if u > .4:
            a = np.asarray(im).copy(); y = 120 + 18 * (int((u - .4) * 16) % n); a[y:y + 17, 10:200, :3] = np.clip(a[y:y + 17, 10:200, :3].astype(int) + 60, 0, 255); im.paste(Image.fromarray(a, im.mode))
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if int(t * 3) % 2 == 0 else CYAN); paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    def bands(self, im, k):
        """The song: two black bands close on the picture."""
        h = int(54 * ease_out(np.clip(k, 0, 1)))
        if h > 0:
            fill(im, 0, 0, W, h, INK); fill(im, 0, H - h, W, h, INK)

    def frame(self, t):
        if t < O_LEN:                                      # the tears first: why?
            fr, shot, im = self.picture(O_FROM + t); self.stamp(im, t, 0.0, 9, ["ONE BROTHER", "HAS TO STAY"], 402, RED, 3)
            if t > O_LEN - .10:
                dither_mix(im, INK, (t - O_LEN + .10) / .10)
            return im
        return self.story(t - O_LEN)

    def face_in_fire(self, im, t):
        """The face comes up out of the explosion and goes back into it."""
        S = F.SHOT; a, b = S["x_face"]["t0"], S["x_face"]["t1"]
        if a <= t < a + .55:
            im2 = self.picture(a - 1 / 60)[2].convert("RGB"); u = (t - a) / .55; e = np.asarray(im2).astype(np.float32); f = np.asarray(im.convert("RGB")).astype(np.float32); y, x = np.mgrid[0:H, 0:W]; thr = ((x * 7 + y * 13) % 16) / 16 * .35 + np.hypot((x - W / 2) / W, (y - H * .47) / H) * .9; im = Image.fromarray(np.where((thr < u * 1.15)[..., None], f, np.clip(e * (1 + .25 * u), 0, 255)).astype(np.uint8))
        rng = np.random.default_rng(7); fl = np.asarray(im.convert("RGB")).astype(np.float32); y, x = np.mgrid[0:H, 0:W]; h = 86 + 26 * np.sin(x / 17 + 9 * t) + 20 * np.sin(x / 7.3 - 14 * t + 1) + 12 * np.sin(x / 3.1 + 21 * t); d = (y - (H - 34 - h - 60 * np.abs(x / W - .5) * 2)) / 34
        for lo, col in ((0, (226, 62, 28)), (.9, (255, 128, 30)), (2.0, (255, 206, 84))):       # tongues of fire in front of him
            fl[d > lo] = col
        im = Image.fromarray(fl.astype(np.uint8))
        for i in range(26):
            p = (t * rng.uniform(.35, .8) + rng.uniform()) % 1; xx = int((rng.uniform() + .05 * np.sin(5 * t + i)) * W); yy = int(H * (1 - p)); fill(im, xx % W, yy, 2 + i % 2, 2 + i % 2, (255, 206, 84) if i % 3 else (255, 128, 30))
        if t > b - .16:
            dither_mix(im, (255, 214, 120), (t - b + .16) / .16)
        return im

    def story(self, t):
        ev, T, M = self.ev, self.T, self.M; fr, shot, im = self.picture(t)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if t >= M:
            if shot[0] == "k":
                im = film(im, t, F.SHOT[shot]["t0"]).convert("RGBA")
            elif shot == "x_face":
                im = self.face_in_fire(im, t).convert("RGBA")
            for t0, dur, col in ((ev["launch"], .10, WHITE), (ev["boom"], .22, (255, 236, 190)), (ev["cross"], .12, WHITE)):
                if 0 <= t - t0 < dur:
                    dither_mix(im, col, 1 - (t - t0) / dur)
            c = ev["champ"]; self.bands(im, (t - M) / .5 if t < c else 1 - (t - c) / .25); k = float(np.clip((t - c) / .10, 0, 1))
            if t >= c:
                self.stamp(im, t, c, ev["standing"], ["NEW CHAMPION"], 392, RED, 3); q = fit_text(self.name(F.DRV), GOLD, 320, styles=(("ps2p", 3), ("ps2p", 2)), outline=INK); paste(im, q, CX, 440 + int((1 - k) * 20), "mt")
            self.draw_captions(im, t); return im
        boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
        if shot in self.cfg["tags"]:
            self.tags(im, fr, [p for p in self.drivers if p not in star and p not in self.cfg["untagged"] and not self.out(p, t) and self.in_sight(fr, p)], boxes, self.cfg["tags"][shot])
        self.strip(im, t); self.count(im, t, boxes); st = lambda a, b, s, col=RED, k=4, y=116: self.stamp(im, t, a, b, s, y, col, k)                      # noqa: E731
        st(ev["land"] - .05, F.SHOT["j_out"]["t1"], ["MISSED!"], RED, 5); st(ev["bite"] - .05, F.SHOT["s_in"]["t1"], ["CRRRRK!"], RED, 5)
        for i, x in enumerate(ev["rams"]):
            st(x, x + .42, [("BAM!", "BAM!!", "BAM!!!")[i]], ((255, 140, 40), (255, 100, 40), RED)[i], 5 + (i == 2))
        for t0, dur, col in ((ev["land"], .05, WHITE), (ev["plant"], .07, WHITE), *((x, .05, WHITE) for x in (*ev["slice"], *ev["strafe"], *ev["rams"])), (ev["bite"], .08, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, (1 - (t - t0) / dur) * .8)
        if t > M - .12:
            dither_mix(im, INK, (t - M + .12) / .12)
        self.draw_captions(im, t); return im

    def draw_captions(self, im, t):
        """Each row of a caption pops with its word; the voices of the two are never silent on screen."""
        L = [x for x in self.cfg["voice"]["lines"] if x.get("caption")]
        for i, x in enumerate(L):
            on = x["pops"]; end = min(max(x["t1"] + .25, on[-1] + .7), L[i + 1]["pops"][0] if i + 1 < len(L) else 1e9, self.ev["standing"])
            if on[0] <= t < end:
                lines = x["caption"].split("|")
                if len(lines) == 4:
                    lines, on = (lines[2:], on[2:]) if t >= on[2] else (lines[:2], on[:2])
                y = (470 if t >= self.M else 494) - 24 * len(lines); hot = VOICE.get(x["who"], GOLD)
                for k, (s, a) in enumerate(zip(lines, on)):
                    if t >= a:
                        paste(im, fit_text(s, hot if k == len(lines) - 1 else WHITE, 312, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1))), CX, y + 24 * k + int((1 - ease_out((t - a) / .10)) * 7), "mt")
                return


def cover(reel, t, path):
    """The still for the cover: the picture, the race, the promise. Everything between y 70 and 570 stays in the 3:4 of the grid."""
    fr, shot, im = reel.picture(t); q = fit_text("RACE 4", GOLD, 336, styles=(("ps2p", 5), ("ps2p", 4))); paste(im, q, 180, 84, "mt"); y = 84 + q.height + 4; fill(im, 100, y, 160, 30, INK); fill(im, 103, y + 3, 154, 24, RED); paste(im, ps("PART 2", WHITE, 2), 180, y + 4, "mt")
    for i, (s, c) in enumerate((("ONE BROTHER", WHITE), ("HAS TO STAY", CYAN))):
        paste(im, fit_text(s, c, 340, styles=(("ps2p", 3), ("ps2p", 2))), 180, 474 + 36 * i, "mt")
    im.convert("RGB").resize((W * 3, H * 3), Image.NEAREST).save(path); print("[race4_part2] wrote", path)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG")); ap.add_argument("--cover", nargs=2, metavar=("TIME", "PNG"), help="one moment of the story, without captions")
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)"); ap.add_argument("--anim", default=os.path.join(OUT, "anim")); ap.add_argument("--out", default=None); a = ap.parse_args(); cfg = dict(F.CFG); cfg["duration"] = cfg["duration"] + O_LEN; reel = Reel(cfg, FrameIndex(a.anim))
    if a.cover:
        cover(reel, float(a.cover[0]), a.cover[1]); return
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1]); return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(cfg["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else "race4_part2") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n, crf=22); print("[race4_part2] wrote", out)


if __name__ == "__main__":
    main()
