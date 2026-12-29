"""Compositor of the reels "Race 5", part 1 and part 2: rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race5.py 1 --preview 6     # whatever is in renders/race5_part1/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race5.py 1 --part 0/4      # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png | --cover 58.0 out.png

As race 4, with a photo of the finish and what somebody is worth in the driving game.
"""
from __future__ import annotations
import argparse
import importlib
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer import race4_part1 as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, SMALL, ps  # noqa: E402

ORANGE, PINK, WATER = (255, 122, 60), (255, 90, 168), (60, 170, 250)


class Reel(P1.Reel):
    def __init__(self, F, part, idx):
        from pkc_look import garage                                    # after F: the looks are those of this grid
        cfg = dict(F.CFG); self.F, self.part = F, part; self.O_FROM, self.O_LEN = cfg["open"]["from"], cfg["open"]["len"]; cfg["duration"] += self.O_LEN; R1.Reel.__init__(self, cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.T = {ln["id"]: ln for ln in self.cfg["voice"]["lines"]}; self.gold = {k for k, (_, c) in self.drivers.items() if garage.ENTRIES[c].get("gold")}

    # ------------------------------------------------------------------------------------------ graphics
    def strip(self, im, t):
        """Top bar: which race, how many are left, and the karts as lamps that go out."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < .45 for x in outs.values()) and int(t * 16) % 2 == 0; fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 5", CREAM), 23, 80); paste(im, ps(f"PART {self.part}", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt"); D = sorted(self.drivers); step = 301 / len(D)
        for i, pid in enumerate(D):
            hit = 0 <= t - outs.get(pid, 1e9) < .45 and int(t * 16) % 2 == 0; fill(im, 15 + int(i * step), 95, max(int(step) - 1, 4), 7, WHITE if hit else (84, 14, 28) if self.out(pid, t) else self.col(pid))

    def friends(self, im, t, t0, t1, pid, col):
        """The comments that did it: one after the other."""
        for i, who in enumerate(self.cfg["friends"][pid]):
            a = t0 + .38 * i
            if a <= t < t1:
                y = 110 + 48 * i; d = int((1 - ease_out((t - a) / .12)) * 330); fill(im, 10 - d, y, 310, 46, INK); fill(im, 12 - d, y + 2, 306, 42, WHITE); fill(im, 12 - d, y + 2, 10, 42, col); paste(im, fit_text(who.upper(), INK, 284, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None), 28 - d, y + 5); paste(im, ps("COMMENTED THE FRIEND CODE", (110, 60, 160)), 28 - d, y + 29)

    def score(self, im, t, a, b, big, small, y=392):
        """What the driving game thinks of somebody."""
        if a <= t < b:
            y += int((1 - ease_out((t - a) / .12)) * 60); fill(im, 45, y, 240, 58, INK); fill(im, 48, y + 3, 234, 52, NAVY); paste(im, ps(small, CYAN), 165, y + 7, "mt"); paste(im, fit_text(big, RED if int(t * 6) % 2 else WHITE, 220, styles=(("ps2p", 3), ("ps2p", 2))), 165, y + 21, "mt")

    def standing(self, im, t):
        """Who is in and who is out; and how to be in the next one."""
        F = self.F; u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .84)); rows = F.standing(); n = len(F.LEFT); last = self.part == 2; h1, h2 = (26, 32) if last else (14, 12); f1, f2 = (24, 28) if last else (13, 11); L = 154 if last else 186; X = 12 + L; R_ = 308 - L
        fill(im, 10, 76, 310, 26, GOLD if last else CYAN); paste(im, ps("RACE 5", INK, 2), 15, 78); paste(im, ps("FINAL" if last else "AFTER", INK), 314, 78, "rt"); paste(im, ps("RESULT" if last else "PART 1", INK), 314, 89, "rt"); fill(im, 10, 104, L, 14, GREEN); paste(im, ps(f"{n} FINISH" if last else f"{n} STILL IN", INK), 15, 105); fill(im, X, 104, R_ + 2, 14, RED); paste(im, ps(f"{len(rows) - n} OUT", WHITE), X + 5, 105)
        if not last:
            paste(im, ps("PTS", INK), 192, 105, "rt")
        for i, (p, pts) in enumerate(rows):
            j = i if i < n else i - n; k = ease_out((u - .012 * j - (.12 if i >= n else 0)) / .10)
            if k <= 0:
                continue
            d = int((1 - k) * 330)
            if i < n:
                x, y = 10 - d, 120 + h1 * j; fill(im, x, y, L, f1, (120, 90, 10) if i == 0 else NAVY); fill(im, x + 22, y, 4, f1, self.col(p)); q = ps(str(i + 1), GOLD if i < 3 else (160, 160, 210)); paste(im, q, x + 1, y + (f1 - q.height) // 2); q = fit_text(self.name(p), GOLD if p in self.gold or (last and i == 0) else WHITE, 124 if last else 130, styles=SMALL, outline=None); paste(im, q, x + 28, y + (f1 - q.height) // 2)
                if not last:
                    paste(im, ps(str(pts), GOLD if pts else (110, 110, 150)), x + 184, y, "rt")
            else:
                x, y = X + d, 120 + h2 * j; fill(im, x, y, R_ + 2, f2, (52, 16, 30)); fill(im, x, y, 4, f2, self.col(p)); q = fit_text(self.name(p), (238, 196, 204), R_ - 8, styles=SMALL, outline=None); q = q.crop(q.getbbox()); q = q if q.height <= f2 else q.resize((int(q.width * f2 / q.height), f2), Image.NEAREST); paste(im, q, x + 7, y + (f2 - q.height) // 2)
        if u > .4:                                                                          # a light runs down the lists: nothing stands still
            a = np.asarray(im).copy()
            for x, y, w, h in ((10, 120 + h1 * (int((u - .4) * 16) % n), L, f1), (X, 120 + h2 * (int((u - .4) * 14) % (len(rows) - n)), R_ + 2, f2)):
                a[y:y + h, x:x + w, :3] = np.clip(a[y:y + h, x:x + w, :3].astype(int) + 60, 0, 255)
            im.paste(Image.fromarray(a, im.mode))
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if int(t * 3) % 2 == 0 else CYAN); paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    # ------------------------------------------------------------------------------------------ frame
    def frame(self, t):
        """The first moment is a glimpse of what goes wrong; then the story from its beginning."""
        if t < self.O_LEN:
            fr, shot, im = self.picture(self.O_FROM + t); self.stamp(im, t, -1, 9, ["TOO MUCH", "BOOST"] if self.part == 1 else ["WHICH ONE", "IS REAL?"], 96, RED, 4)
            if t > self.O_LEN - .10:
                dither_mix(im, INK, (t - self.O_LEN + .10) / .10)
            return im
        return self.story(t - self.O_LEN)

    def photo(self, im, t):
        """The judges' picture: grey, a red line, two times."""
        t0 = self.F.SHOT["h_photo"]["t0"]; u = t - t0; a = np.asarray(im.convert("RGB")).astype(np.float32); g = a.mean(2, keepdims=True); im = Image.fromarray(np.clip(g * .75 + a * .25 + 8, 0, 255).astype(np.uint8)).convert("RGBA"); fill(im, 0, 0, W, 54, INK); fill(im, 0, H - 54, W, 54, INK); paste(im, ps("PHOTO FINISH", WHITE, 2), CX, 84, "mt"); k = ease_out(np.clip((u - .10) / .15, 0, 1))
        ms = [self.cfg["laps"][k_] for k_ in (self.F.M1, self.F.H1)]; f = lambda x: f"{x // 60000}:{x % 60000 / 1000:06.3f}"                                  # noqa: E731
        for i, (p, s) in enumerate(((self.F.M1, f(ms[0])), (self.F.H1, f"+{(ms[1] - ms[0]) / 1000:.3f}"))):
            if u > .10 + .25 * i:
                y = 496 + 38 * i; d = int((1 - ease_out((u - .10 - .25 * i) / .12)) * 330); fill(im, 10 - d, y, 310, 36, INK); fill(im, 12 - d, y + 2, 306, 32, (120, 90, 10) if i == 0 else NAVY); q = fit_text(self.name(p), GOLD, 190, styles=(("silkb", 2), ("ps2p", 1)), outline=None); q = q.crop(q.getbbox()); paste(im, q, 20 - d, y + 18 - q.height // 2); paste(im, ps(s, WHITE, 1 if i == 0 else 2), 312 - d, y + (12 if i == 0 else 7), "rt")
        if u < .10:
            dither_mix(im, WHITE, 1 - u / .10)
        return im

    def story(self, t):
        ev, T, S, F = self.ev, self.T, self.F.SHOT, self.F; fr, shot, im = self.picture(t)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if shot == "h_photo":
            return self.photo(im, t)
        boxes = self.heroes(im, t, fr) if shot not in ("h_champ", "h_line") else []; star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}; quiet = shot in ("z_quiet", "h_line", "h_champ")
        if shot in self.cfg["tags"]:
            self.tags(im, fr, [p for p in self.drivers if p not in star and p not in self.cfg["untagged"] and not self.out(p, t) and self.in_sight(fr, p)], boxes, self.cfg["tags"][shot])
        if not quiet:
            self.strip(im, t); self.count(im, t, boxes)
        st = lambda a, b, s, col=RED, k=4, y=116: self.stamp(im, t, a, b, s, y, col, k); fl = []                      # noqa: E731
        if self.part == 1:
            for pid, a, b, col in ((F.HARP, T["y1"]["t"] + .10, S["y_show"]["t1"], RED), (F.JET, T["z1"]["t"] + .75, S["z_jet"]["t0"] + 2.55, PINK)):
                self.friends(im, t, a, b, pid, col)
            rank = sum(1 for k in self.cfg["laps"] if k); ms = self.cfg["laps"][F.HARP]; self.score(im, t, T["y2"]["t"] + .85, T["y2"]["t"] + 2.0, f"{ms // 60000}:{ms % 60000 / 1000:06.3f}", f"BEST LAP: {self.worst(F.HARP)} OF {rank}", 116); self.score(im, t, T["z1"]["t"] + 2.35, S["z_jet"]["t1"], "0 POINTS", "DRIVING GAME", 116)
            st(ev["go"], ev["go"] + .8, ["GO!"], GREEN, 6); st(ev["go"] + .8, S["a_side"]["t0"], ["48 KARTS"], NAVY, 4); st(ev["four"], ev["bowled"][0] - .05, ["FOUR!"], RED, 5); st(ev["face"], S["y_face"]["t1"], ["BONK!"], RED, 5); st(ev["taut"], ev["wrap"], ["TWANG!"], ORANGE, 5); st(T["w2"]["t"], T["w2"]["t"] + 1.0, ["22 LEFT"], GREEN, 4)
            if shot == "h_climb":
                p = 11 + int(np.ceil(12 * (1 - np.clip((t - S["h_climb"]["t0"]) / (S["h_climb"]["t1"] - S["h_climb"]["t0"]) * 1.12, 0, 1)))); paste(im, text_img(f"P{p}", GOLD, scale=5), 316, 112, "rt")
            fl = [(ev["go"], .06, WHITE), *((x, .05, WHITE) for x in self.cfg["out_at"].values()), (ev["splash"], .07, WATER), (ev["turn"], .05, GOLD), (ev["shot0"], .05, WHITE), (ev["ignite"], .12, ORANGE), (ev["shot1"], .05, WHITE), (ev["taut"], .08, WHITE)]
        else:
            self.friends(im, t, T["g2"]["t"] + .05, ev["split"] + .15, F.TY, CYAN); st(0.0, 1.0, ["LAST LAP"], RED, 4); st(ev["jam"], ev["pop"][0], ["STUCK!"], ORANGE, 5); st(ev["twelve"], S["e_left"]["t1"], ["12 LEFT"], GREEN, 4); st(ev["poof"], S["g_block"]["t1"], ["POOF!"], (40, 130, 230), 5)
            if shot == "f_five":
                k = sum(t >= x for x in ev["passes"]); paste(im, text_img(f"P{11 - k}", GOLD, scale=6 if any(0 <= t - x < .10 for x in ev["passes"]) else 5), 316, 112, "rt")
            if shot == "g_third" and t >= ev["third"] - .6:
                paste(im, text_img("P3", GOLD, scale=7), 316, 112, "rt")
            fl = [*((x, .05, WHITE) for x in self.cfg["out_at"].values()), (ev["jam"], .06, WHITE), (ev["split"], .12, CYAN), (ev["poof"], .08, WHITE), *((x, .04, WHITE) for x in ev["leads"]), (ev["line"], .10, WHITE)]
            if 0 <= t - ev["flash"] < .62:                                                           # the sun, in the mirror, in everybody's eyes
                u = t - ev["flash"]; dither_mix(im, (255, 252, 232), 1.0 if u < .16 else max(1 - (u - .16) / .46, 0))
            if shot == "h_champ":
                k = float(np.clip((t - ev["champ"]) / .10, 0, 1)); self.stamp(im, t, ev["champ"], ev["standing"], ["FIRST TO WIN", "TWICE"], 396, RED, 3); q = fit_text(self.name(F.M1), GOLD, 320, styles=(("ps2p", 3), ("ps2p", 2)), outline=INK); paste(im, q, CX, 84 - int((1 - k) * 20), "mt")
        for t0, dur, col in fl:
            if 0 <= t - t0 < dur:
                dither_mix(im, col, (1 - (t - t0) / dur) * .8)
        self.draw_captions(im, t); return im

    def worst(self, pid):
        """The place of a driver by lap time only."""
        L = self.cfg["laps"]; return sorted((k for k in L if L[k]), key=lambda k: L[k]).index(pid) + 1


def cover(reel, t, path):
    """The still for the cover: the picture, the race, few words. Everything between y 70 and 570 stays in the 3:4 of the grid."""
    fr, shot, im = reel.picture(t); q = fit_text("RACE 5", GOLD, 336, styles=(("ps2p", 5), ("ps2p", 4))); paste(im, q, 180, 84, "mt"); y = 84 + q.height + 4; fill(im, 100, y, 160, 30, INK); fill(im, 103, y + 3, 154, 24, RED); paste(im, ps(f"PART {reel.part}", WHITE, 2), 180, y + 4, "mt")
    for i, (s, c) in enumerate(((("TOO MUCH", WHITE), ("BOOST", CYAN)) if reel.part == 1 else (("WHICH ONE", WHITE), ("IS REAL?", CYAN)))):
        paste(im, fit_text(s, c, 340, styles=(("ps2p", 4), ("ps2p", 3), ("ps2p", 2))), 180, 462 + 46 * i, "mt")
    im.convert("RGB").resize((W * 3, H * 3), Image.NEAREST).save(path); print("[race5] wrote", path)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("reel", type=int, choices=(1, 2)); ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG")); ap.add_argument("--cover", nargs=2, metavar=("TIME", "PNG"), help="one moment of the story, without captions")
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)"); ap.add_argument("--anim", default=None); ap.add_argument("--out", default=None); a = ap.parse_args(); OUT = os.path.join(ROOT, f"renders/race5_part{a.reel}"); F = importlib.import_module(f"pkc_anim.race5_part{a.reel}"); reel = Reel(F, a.reel, FrameIndex(a.anim or os.path.join(OUT, "anim")))
    if a.cover:
        cover(reel, float(a.cover[0]), a.cover[1]); return
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1]); return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(reel.cfg["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else f"race5_part{a.reel}") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n, crf=22); print("[race5] wrote", out)


if __name__ == "__main__":
    main()
