"""Compositor of the reel "Race 2, part 2": rendered frames + stars, snow, particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race2_part2.py --preview 6    # whatever is in renders/race2_part2/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race2_part2.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                 # a contact sheet of single moments

The night, the cards, the plates and the stamps are those of part 1 (pkc_trailer.race2_part1.Reel). New here: the place of
the hero, the fan's speech bubble and plate, the shots counted, the podium, the classification of twenty-five.
"""
from __future__ import annotations
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_part2 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, SMALL, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_part2")
LIME = (150, 236, 84)


class Reel(R1.Reel):
    def __init__(self, cfg, idx):
        super().__init__(cfg, idx); self.fx = FX(self.ev, F.plan, F.particles)
        self.fan = cfg["fan"]["username"].upper(); self.hero = cfg["hero"]

    # -------------------------------------------------------------------------------------- the strip
    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 25 karts as 25 lamps that go out."""
        outs = self.cfg["out_at"]; run = sorted(self.drivers); n = len(run) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < .45 for x in outs.values()) and int(t * 16) % 2 == 0
        fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 2", CREAM), 23, 80); paste(im, ps("PART 2", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(run):
            x = 15 + i * 12; out = self.out(pid, t); hit = 0 <= t - outs.get(pid, 1e9) < .45 and int(t * 16) % 2 == 0
            fill(im, x, 95, 11, 7, WHITE if hit else (84, 14, 28) if out else self.col(pid))
            if out and not hit:
                for d in range(5):
                    fill(im, x + 3 + d, 96 + d, 2, 1, RED); fill(im, x + 7 - d, 96 + d, 2, 1, RED)

    def place(self, im, t):
        """The place of the hero, bottom left, dropping with every pass."""
        now = None
        for on, p in self.cfg["position"]:
            if t >= on:
                prev, now, since = now, p, t - on
        if now is None or t >= self.ev["cross"] or any(a <= t < b for a, b in self.cfg["place_off"]):
            return
        up = now < (prev or now); k = ease_out(since / .12); s = f"P{now}"; big = 4 if now > 1 else 5; q = text_img(s, GOLD if now <= 3 else WHITE, scale=big); j = int((1 - k) * 12) if up else 0
        x, y = 12, 112; fill(im, x - 1, y - 1, q.width + 12, q.height + 6, INK); fill(im, x, y, 4, q.height + 4, LIME if up and since < .5 else CYAN); paste(im, q, x + 7, y + 2 - j)
        if up and since < .5:
            for i in range(9):                                                                # a green arrow up
                fill(im, x + q.width + 22 - i, y + 8 + i - j, 2 * i + 1, 1, LIME)
            fill(im, x + q.width + 19, y + 17 - j, 7, 10, LIME)

    # --------------------------------------------------------------------------------------- moments
    def hook(self, im, t):
        for t0, t1, s, col, y, k in ((0.0, 1.55, "25 KARTS", CYAN, 112, 4), (.70, 1.55, "1 TANK", GOLD, 154, 6)):
            if t0 <= t < t1:
                q = text_img(s, col, scale=k); q = q if q.width < 316 else fit_text(s, col, 312, styles=(("ps2p", 5), ("ps2p", 4), ("ps2p", 3))); paste(im, q, CX, y - int((1 - ease_out((t - t0 + .05) / .10)) * 24), "mt")

    def who(self, im, t, fr):
        """The friend's plate, under his chin: another colour than the drivers, because he has no kart."""
        a = fr.anchors.get("fan")
        if a is None or not (self.ev["shout"] <= t < F.SHOT["w_bear"]["t1"] or F.SHOT["b_end"]["t0"] <= t < self.ev["standing"]):
            return
        t0 = self.ev["shout"] if t < 20 else F.SHOT["b_end"]["t0"]; q = fit_text(self.fan, INK, 290, styles=(("ps2p", 2), ("silkb", 2)), outline=None); w = q.width + 12; x = CX - w // 2; y = 366 + int((1 - ease_out((t - t0) / .12)) * 20)
        fill(im, x - 2, y - 2, w + 4, q.height + 10, INK); fill(im, x, y, w, q.height + 6, LIME); paste(im, q, CX, y + 3, "mt")

    def shout(self, im, t, fr):
        """What he yells, in a bubble with teeth."""
        ev = self.ev
        for t0, t1, rows in ((ev["shout"], F.SHOT["w_bear"]["t1"], ((0.0, self.hero + "!", RED, 4), (ev["shout2"] - ev["shout"], "GO WIN", INK, 3), (ev["shout2"] - ev["shout"] + .35, "THIS THING!", INK, 2))), (ev["proud"], ev["standing"], ((0.0, "THAT'S MY", INK, 3), (.45, "FRIEND!", RED, 4)))):
            if not t0 <= t < t1:
                continue
            a = fr.anchors.get("fan", (180, 300)); u = t - t0; k = min(ease_out(u / .14), 1); n = sum(u >= r[0] for r in rows); hh = sum(10 * r[3] + 6 for r in rows[:n]); cy = 118 + hh // 2; rx, ry = 146 * k, (hh / 2 + 9) * k
            yy, xx = np.mgrid[0:H, 0:W]; dx, dy = np.abs(xx - CX), np.abs(yy - cy); jag = 4 + 3 * (((xx + yy + int(t * 12) * 5) // 7) % 2); m = (dx < rx + jag - 6) & (dy < ry + jag - 6)
            v = np.clip((yy - cy - ry) / max(a[1] - 6 - cy - ry, 1), 0, 1); mid = CX + 34 + (a[0] - CX - 34) * v; m |= (yy >= cy + ry - 4) & (yy < a[1] - 6) & (np.abs(xx - mid) < 13 * (1 - v)) & (k > .9)
            e = m.copy()
            for d in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                e |= np.roll(np.roll(m, d[0], 0), d[1], 1)
            x = np.asarray(im).copy(); x[e, :3] = INK; x[m, :3] = WHITE; im.paste(Image.fromarray(x, "RGBA")); y = cy - hh // 2 + 2
            for on, s, col, big in rows[:n]:
                z = int((1 - ease_out((u - on) / .10)) * 8); q = fit_text(s, col, 276, styles=[("ps2p", i) for i in range(big, 1, -1)] + [("silkb", 2)], outline=None); paste(im, q, CX, y + z, "mt"); y += 10 * big + 6

    def boosted(self, im, t):
        """The boost, and whose it is."""
        u = t - self.ev["boosts"]; end = F.SHOT["w_boost"]["t1"]
        if u < 0 or t >= end:
            return
        a = np.asarray(im).copy(); rng = np.random.default_rng(int(t * 20))
        for _ in range(26 if t >= self.ev["launch"] else 12):
            ang = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(210, 300); L = rng.uniform(40, 120); c = CYAN if rng.random() < .3 else WHITE
            for r in np.arange(r0, r0 + L):
                x, y = int(180 + r * math.cos(ang) * .72), int(300 + r * math.sin(ang) * 1.15)
                if 0 <= x < W and 0 <= y < H:
                    a[y, x, :3] = c
        im.paste(Image.fromarray(a, "RGBA")); d = int((1 - ease_out(u / .10)) * 30); paste(im, text_img("FRIEND", WHITE, scale=4), CX, 112 - d, "mt"); paste(im, text_img("BOOST!", CYAN, scale=4), CX, 154 - d, "mt")
        if u > .30:
            q = fit_text("FROM " + self.fan, INK, 296, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None); w = q.width + 12; fill(im, CX - w // 2 - 2, 198, w + 4, q.height + 8, INK); fill(im, CX - w // 2, 200, w, q.height + 4, LIME); paste(im, q, CX, 202, "mt")

    def shots(self, im, t):
        """Four shells, top right: they go out one after the other."""
        a, b = F.SHOT["f_face"]["t0"] + 1.3, self.ev["fire6_card"][0]
        if not a <= t < b:
            return
        fill(im, 236, 112, 84, 34, INK)
        for i, f in enumerate(self.ev["fire"][2:]):
            x = 242 + 19 * i; gone = t >= f; c = (70, 66, 96) if gone else GOLD if i < 3 else RED; hot = 0 <= t - f < .3 and int(t * 16) % 2 == 0
            fill(im, x + 3, 116, 8, 3, WHITE if hot else c); fill(im, x + 1, 119, 12, 5, WHITE if hot else c); fill(im, x, 124, 14, 18, WHITE if hot else c); fill(im, x, 138, 14, 2, INK)
            if gone and not hot:
                for d in range(12):
                    fill(im, x + 1 + d, 122 + d, 2, 1, RED); fill(im, x + 12 - d, 122 + d, 2, 1, RED)

    def podium(self, im, t):
        """Who crosses the line, as it happens."""
        ev = self.ev
        if not ev["cross"] <= t < F.SHOT["f_line"]["t1"]:
            return
        for i, (p, t0) in enumerate(((F.HERO, ev["cross"]), (F.DRIVER, ev["cross_tank"]), (F.GUNNER, ev["cross_tank"] + .30))):
            if t >= t0:
                x = 10 - int((1 - ease_out((t - t0) / .10)) * 330); h = 40 if i == 0 else 27; y = 110 + (0 if i == 0 else 42 + 29 * (i - 1)); fill(im, x, y, 310, h, GOLD if i == 0 else NAVY); fill(im, x, y, 6, h, self.col(p)); c = INK if i == 0 else WHITE
                paste(im, ps(str(i + 1), c, 3 if i == 0 else 2), x + 14, y + (2 if i == 0 else 1)); paste(im, fit_text(self.name(p), c, 256, styles=(("ps2p", 3), ("ps2p", 2), ("silkb", 2)) if i == 0 else (("ps2p", 2), ("silkb", 2)), outline=None), x + 48, y + (3 if i == 0 else 1))

    def send(self, im, t):
        """The moment to pass on."""
        a, b = self.ev["send"]
        if a <= t < b:
            y = 402 + int((1 - ease_out((t - a) / .12)) * 60); ov.panel(im, 11, y, 308, 82, fill=WHITE, border=INK, alpha=1.0)
            paste(im, ps("SEND THIS TO YOUR", INK), 165, y + 9, "mt"); paste(im, ps("LOUDEST", RED, 2), 150, y + 25, "mt"); paste(im, ps("FRIEND", RED, 2), 150, y + 50, "mt"); x, z = 280 + int(3 * math.sin(8 * t)), y + 62 - int(3 * abs(math.sin(8 * t)))
            for i in range(20):                                                               # a paper plane
                fill(im, x - 6 + i, z - 1 - i // 2, 1, max(1, 14 - i * 14 // 20), CYAN if i > 4 else (10, 150, 170))

    def standing(self, im, t):
        """The result: the 18 who finished, the 7 who went out tonight, and how many went out in part 1."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .84)); rows = F.standing(); run = [p for p, k in rows if k]; out = [p for p, k in rows if not k]; old = len(self.cfg["everybody"]) - len(self.drivers)
        fill(im, 10, 76, 310, 26, CYAN); paste(im, ps("RACE 2", INK, 2), 15, 78); paste(im, ps("FINAL", INK), 314, 78, "rt"); paste(im, ps("RESULT", INK), 314, 89, "rt")

        def row(p, x, y, w, h, on, col, bg, num=None, side=-1):
            k = ease_out((u - on) / .10)
            if k > 0:
                x += side * int((1 - k) * 330); fill(im, x, y, w, h, bg); fill(im, x + (22 if num else 0), y, 4, h, self.col(p)); z = 28 if num else 7
                if num:
                    paste(im, ps(str(num), GOLD if num < 4 else (160, 160, 210)), x + 2, y + (h - 12) // 2)
                paste(im, fit_text(self.name(p), col, w - z - 2, styles=((("ps2p", 2), ("silkb", 2)) if w > 300 else ()) + SMALL, outline=None), x + z, y + (h - (22 if w > 300 else 12)) // 2)
        for i, p in enumerate(run[:3]):
            row(p, 10, 104 + 27 * i, 310, 25, .05 * i, GOLD if i == 0 else WHITE, (64, 50, 14) if i == 0 else NAVY, i + 1)
        for i, p in enumerate(run[3:]):
            row(p, 10, 186 + 17 * i, 172, 16, .15 + .012 * i, WHITE, NAVY, i + 4)
        fill(im, 184, 186, 136, 16, RED); paste(im, ps(f"OUT TONIGHT {len(out)}", WHITE), 252, 188, "mt")
        for i, p in enumerate(out):
            row(p, 184, 204 + 27 * i, 136, 25, .25 + .02 * i, (244, 208, 214), (64, 18, 32), side=1)
        fill(im, 184, 394, 136, 46, (40, 14, 28)); paste(im, ps(f"{old} MORE", (214, 170, 184)), 252, 403, "mt"); paste(im, ps("OUT IN PART 1", (214, 170, 184)), 252, 419, "mt")
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); on = int(t * 3) % 2 == 0; fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if on else CYAN); paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    # ------------------------------------------------------------------------------------------ frame
    def frame(self, t):
        ev = self.ev; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); end = {k: v["t1"] for k, v in F.SHOT.items()}
        self.night(im, t, fr); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if shot == "w_boost":
            self.boosted(im, t)
        if not self.card(im, t, fr) and not (shot == "f_line" and t >= ev["cross"]):
            boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
            if shot in self.cfg["tags"]:
                self.tags(im, fr, [p for p in self.drivers if p not in star and p not in self.cfg["untagged"] and not self.out(p, t)], boxes, self.cfg["tags"][shot])
        self.strip(im, t); self.hook(im, t); self.place(im, t); self.shots(im, t); self.podium(im, t); self.shout(im, t, fr); self.who(im, t, fr); self.send(im, t)
        self.stamp(im, t, ev["land"] + .15, end["f_land"], ["LAST TO 1ST!"], 400, GREEN, 2)
        self.stamp(im, t, ev["near"][0] + .12, end["f_left"], ["MISSED!"], 430, GREEN, 4); self.stamp(im, t, ev["near"][1] + .10, end["f_hair"], ["BY A HAIR!"], 430, GREEN, 3); self.stamp(im, t, ev["near"][2], end["f_under"], ["UNDER IT!"], 430, GREEN, 3)
        for t0, dur, col in (*((x, .05, (255, 220, 150)) for x in ev["fire"]), *((x, .12, WHITE) for x in ev["boom"][:2] + ev["boom"][-1:]), (ev["launch"], .14, CYAN), *((x, .04, WHITE) for x in ev["passes"]), (ev["land"], .10, WHITE), (ev["cross"], .12, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 1 - (t - t0) / dur)
        if not ev["send"][0] <= t < ev["send"][1] and not ev["boom"][-1] <= t < end["f_hit"]:
            self.draw_captions(im, t)
        return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(); reel = Reel(F.CFG, FrameIndex(os.path.join(OUT, "anim")))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps))
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race2_part2") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n)
    print("[race2_part2] wrote", out)


if __name__ == "__main__":
    main()
