"""Compositor of the reel "Race 4, part 1": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race4_part1.py --preview 6    # whatever is in renders/race4_part1/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race4_part1.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                 # a contact sheet of single moments
    ... --cover 104.2 out.png                                     # the still for the cover, 1080x1920

Plates, stamps and captions are those of race 3. New: a glimpse of the last jump before the story, the friends whose comment
gave each power, gold names for who has already won a race.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race4_part1 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_look import garage  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer import race3_robot as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, SMALL, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race4_part1")
ORANGE, STEEL, LIME = (255, 122, 60), (120, 140, 200), (150, 236, 84)
O_FROM, O_LEN = F.CFG["open"]["from"], F.CFG["open"]["len"]


class Reel(P1.Reel):
    def __init__(self, cfg, idx):
        R1.Reel.__init__(self, cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.T = {ln["id"]: ln for ln in self.cfg["voice"]["lines"]}; self.gold = {k for k, (_, c) in self.drivers.items() if garage.ENTRIES[c].get("gold")}

    def caption_windows(self, timing):
        return []                                          # drawn by draw_captions, on the times of the config

    def plate(self, pid, color, room, **kw):
        nm = self.name(pid); cuts = [i for i, c in enumerate(nm) if c in "_." and 4 < i < len(nm) - 4]
        if len(nm) > 17 and cuts:                          # two large rows before one that cannot be read
            i = min(cuts, key=lambda i: max(i, len(nm) - i)); col = GOLD if pid in self.gold else color; a, b = (ps(x, col, 2) for x in (nm[:i], nm[i:])); both = Image.new("RGBA", (max(a.width, b.width), a.height + b.height - 4)); both.alpha_composite(a); both.alpha_composite(b, (0, a.height - 4)); return both
        return super().plate(pid, GOLD if pid in self.gold else color, room, **kw)

    def heroes(self, im, t, fr):
        """The big plates, higher than usual: under an open helmet there are eyes to be seen."""
        keep = fr.anchors; fr.anchors = {k: ([a[0], a[1] - 150.0 / max(a[2], 2.5), *a[2:]] if k.startswith("kart:") else a) for k, a in keep.items()}; boxes = super().heroes(im, t, fr); fr.anchors = keep; return boxes

    def in_sight(self, fr, p):
        """Is the driver itself in the picture, or is something in front (the tank, a neighbour)?"""
        a = fr.anchors.get(f"kart:{p}")
        if a is None or not (2 <= a[0] < W - 2 and 0 <= a[1] < H - 40):
            return True
        d = fr.depth; x, y, k = int(a[0]), int(a[1]), max(2, int(55 / max(a[2], 1.0))); q = d[y:y + 3 * k, max(x - k, 0):x + k + 1]; return q.size == 0 or float(np.mean(q < a[2] - 1.6)) < .7

    # ------------------------------------------------------------------------------------------ graphics
    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 46 karts as 46 lamps that go out."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < .45 for x in outs.values()) and int(t * 16) % 2 == 0; fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 4", CREAM), 23, 80); paste(im, ps("PART 1", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(sorted(self.drivers)):
            hit = 0 <= t - outs.get(pid, 1e9) < .45 and int(t * 16) % 2 == 0; fill(im, 15 + int(i * 6.55), 95, 5, 7, WHITE if hit else (84, 14, 28) if self.out(pid, t) else self.col(pid))

    def friend(self, im, t, t0, t1, pid, col):
        """The comment that did it: who wrote it."""
        if t0 <= t < t1:
            who = self.cfg["friends"][pid][0].upper(); d = int((1 - ease_out((t - t0) / .12)) * 330); fill(im, 10 - d, 110, 310, 46, INK); fill(im, 12 - d, 112, 306, 42, WHITE); fill(im, 12 - d, 112, 10, 42, col); paste(im, fit_text(who, INK, 284, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None), 28 - d, 115); paste(im, ps("COMMENTED THE FRIEND CODE", (110, 60, 160)), 28 - d, 139)

    def nine(self, im, t):
        """The friends of the two brothers, one after the other."""
        a, b = self.T["b8"]["t"] + .15, self.ev["clack"][0] + .10
        if a <= t < b:
            un = {self.drivers[k][0] for k in self.cfg["untagged"]}; who = [("A FRIEND" if f in un else f.upper()) for k in (F.DRV, F.GUN) for f in self.cfg["friends"][k]]; n = min(int((t - a) / .13) + 1, len(who))
            for i, w in enumerate(who[:n]):
                x, y = 10 + 156 * (i % 2), 110 + 19 * (i // 2); fill(im, x, y, 154, 18, INK); fill(im, x + 1, y + 1, 152, 16, WHITE); fill(im, x + 1, y + 1, 5, 16, (ORANGE, CYAN, GOLD, LIME)[i % 4]); q = fit_text(w, INK, 142, styles=SMALL, outline=None); paste(im, q, x + 9, y + 9 - q.height // 2)
            paste(im, text_img(f"x{n}", GOLD, scale=4), 316, 188, "rt")

    def count(self, im, t, boxes):
        n = len(self.drivers) - sum(t >= x for x in self.cfg["out_at"].values()); last = max((x for x in self.cfg["out_at"].values() if x <= t), default=-9)
        if n < len(self.drivers) and t - last < .55:
            y = 112
            for b in sorted(boxes, key=lambda b: b[1]):
                y = int(b[3]) + 5 if b[2] > 170 and b[1] < y + 36 and b[3] > y else y
            paste(im, text_img(f"{n} LEFT", RED if int(t * 14) % 2 else WHITE, scale=4 if t - last < .07 else 3), 316, y, "rt")

    def bar(self, im, t, a, b, lines, y=396):
        """A blinking panel that asks something of the viewer."""
        if a <= t < b:
            y += int((1 - ease_out((t - a) / .12)) * 40); fill(im, 9, y, 312, 54, INK); fill(im, 11, y + 2, 308, 50, GOLD if int(t * 3) % 2 else CYAN)
            for i, s in enumerate(lines):
                paste(im, fit_text(s, INK, 300, styles=(("ps2p", 2), ("silkb", 2)), outline=None), CX, y + 7 + 22 * i, "mt")

    def standing(self, im, t):
        """The 25 still in it with their points, the 21 who are out, and how to be in the next one."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .84)); rows = F.standing(); n = len(F.LEFT)
        fill(im, 10, 76, 310, 26, CYAN); paste(im, ps("RACE 4", INK, 2), 15, 78); paste(im, ps("AFTER", INK), 314, 78, "rt"); paste(im, ps("PART 1", INK), 314, 89, "rt"); fill(im, 10, 104, 186, 14, GREEN); paste(im, ps(f"{n} STILL IN", INK), 15, 105); paste(im, ps("PTS", INK), 192, 105, "rt"); fill(im, 198, 104, 122, 14, RED); paste(im, ps(f"{len(rows) - n} OUT", WHITE), 203, 105)
        for i, (p, pts) in enumerate(rows):
            j = i if i < n else i - n; k = ease_out((u - .012 * j - (.12 if i >= n else 0)) / .10)
            if k <= 0:
                continue
            d = int((1 - k) * 330)
            if i < n:
                x, y = 10 - d, 120 + 13 * j; fill(im, x, y, 186, 12, (92, 70, 12) if i == 0 else NAVY); fill(im, x + 20, y, 4, 12, self.col(p)); paste(im, ps(str(i + 1), GOLD if i < 3 else (160, 160, 210)), x + 1, y); paste(im, fit_text(self.name(p), GOLD if p in self.gold else WHITE, 132, styles=SMALL, outline=None), x + 26, y); paste(im, ps(str(pts), GOLD if pts else (110, 110, 150)), x + 184, y, "rt")
            else:
                x, y = 198 + d, 120 + int(15.45 * j); fill(im, x, y, 122, 14, (52, 16, 30)); fill(im, x, y, 4, 14, self.col(p)); q = fit_text(self.name(p), (238, 196, 204), 112, styles=SMALL, outline=None); paste(im, q, x + 7, y + (14 - q.height) // 2)
        if u > .5:                                                                          # a light runs down the two lists: nothing stands still
            a = np.asarray(im).copy()
            for x, y, w, h in ((10, 120 + 13 * (int((u - .5) * 16) % n), 186, 12), (198, 120 + int(15.45 * (int((u - .5) * 13) % (len(rows) - n))), 122, 14)):
                a[y:y + h, x:x + w, :3] = np.clip(a[y:y + h, x:x + w, :3].astype(int) + 60, 0, 255)
            im.paste(Image.fromarray(a, im.mode))
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if int(t * 3) % 2 == 0 else CYAN); paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    # ------------------------------------------------------------------------------------------ frame
    def picture(self, t):
        fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth); return fr, shot, im

    def frame(self, t):
        """The first moment is a glimpse of the last jump; then the story from its beginning."""
        if t < O_LEN:
            fr, shot, im = self.picture(O_FROM + t); self.stamp(im, t, 0.0, 9, ["2 BROTHERS", "VS 44 KARTS"], 402, RED, 3)
            if t > O_LEN - .10:
                dither_mix(im, INK, (t - O_LEN + .10) / .10)
            return im
        return self.story(t - O_LEN)

    def story(self, t):
        ev, T = self.ev, self.T; fr, shot, im = self.picture(t)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
        if shot in self.cfg["tags"] and not (shot == "p_stare" and t > T["a7"]["t"] - .35):
            self.tags(im, fr, [p for p in self.drivers if p not in star and p not in self.cfg["untagged"] and not self.out(p, t) and self.in_sight(fr, p) and (p not in (F.GUN, F.DRV) or t < ev["clack"][0])], boxes, self.cfg["tags"][shot])
        self.strip(im, t); self.count(im, t, boxes)
        for pid, a, b, col in ((F.SAW, T["b2"]["t"] + .10, ev["spin"] - .05, STEEL), (F.HORSE, T["b4"]["t"] + .10, ev["ignite"] + .10, ORANGE), (F.FLY, T["b6"]["t"] + .10, ev["lift"] + .20, CYAN)):
            self.friend(im, t, a, b, pid, col)
        self.nine(im, t); st = lambda a, b, s, col=RED, k=4, y=116: self.stamp(im, t, a, b, s, y, col, k)                      # noqa: E731
        st(ev["go"], ev["go"] + .8, ["GO!"], GREEN, 6); st(ev["go"] + .8, F.SHOT["r_side"]["t1"], ["46 KARTS"], NAVY, 4); st(ev["clack"][2], F.SHOT["r_tank"]["t1"], ["TANK MODE"], (40, 70, 210), 3); st(T["c1"]["t"], T["c1"]["t"] + .95, ["35 LEFT"], GREEN, 4); st(F.SHOT["e_down"]["t0"], F.SHOT["e_down"]["t1"], ["30 LEFT"], GREEN, 4); st(T["g1"]["t"], T["g1"]["t"] + 1.0, ["25 LEFT"], GREEN, 4)
        self.bar(im, t, T["g4"]["t"] + .20, ev["standing"], ["2 BROTHERS OR", "23 KARTS?"], 440)
        for t0, dur, col in ((ev["go"], .06, WHITE), *((x, .05, WHITE) for x in (*ev["slice"], *ev["trample"], *ev["strafe"], *ev["clack"], *ev["fall"])), (ev["ignite"], .12, ORANGE), (ev["lift"], .06, CYAN), (ev["ram"][0], .07, WHITE), (ev["crush"], .08, WHITE), (ev["bat"], .10, WHITE), (ev["wedge"], .06, WHITE), (ev["slam"], .10, WHITE), (ev["fire"], .06, GOLD), (ev["boom"], .12, WHITE), (ev["leap"], .10, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, (1 - (t - t0) / dur) * .8)
        self.draw_captions(im, t); return im

    def draw_captions(self, im, t):
        """Each row of a caption pops with its word; long ones are two pages."""
        L = [x for x in self.cfg["voice"]["lines"] if x.get("caption")]
        for i, x in enumerate(L):
            on = x["pops"]; end = min(max(x["t1"], on[-1] + .7), on[-1] + 1.3, L[i + 1]["pops"][0] if i + 1 < len(L) else 1e9, self.ev["standing"])
            if on[0] <= t < end:
                lines = x["caption"].split("|")
                if len(lines) == 4:
                    lines, on = (lines[2:], on[2:]) if t >= on[2] else (lines[:2], on[:2])
                y = 494 - 24 * len(lines); hot = {"B": CYAN, "A": CYAN, "M": ORANGE, "H": (255, 120, 120)}.get(x["who"], GOLD)              # each voice its colour
                for k, (s, a) in enumerate(zip(lines, on)):
                    if t >= a:
                        paste(im, fit_text(s, hot if k == len(lines) - 1 else WHITE, 312, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1))), CX, y + 24 * k + int((1 - ease_out((t - a) / .10)) * 7), "mt")
                return


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG")); ap.add_argument("--cover", nargs=2, metavar=("TIME", "PNG"), help="one moment of the story, without captions")
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)"); ap.add_argument("--anim", default=os.path.join(OUT, "anim")); ap.add_argument("--out", default=None); a = ap.parse_args(); cfg = dict(F.CFG); cfg["duration"] = cfg["duration"] + O_LEN; reel = Reel(cfg, FrameIndex(a.anim))
    if a.cover:
        cover(reel, float(a.cover[0]), a.cover[1]); return
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(cfg["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else "race4_part1") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n, crf=22); print("[race4_part1] wrote", out)


def cover(reel, t, path):
    """The still for the cover: the picture, the race, the question. Everything between y 70 and 430 stays in the 3:4 of the grid."""
    fr, shot, im = reel.picture(t); q = text_img("RACE 4", GOLD, scale=6); q = q if q.width < 340 else fit_text("RACE 4", GOLD, 336, styles=(("ps2p", 5), ("ps2p", 4))); paste(im, q, 180, 84, "mt"); y = 84 + q.height + 4; fill(im, 100, y, 160, 30, INK); fill(im, 103, y + 3, 154, 24, RED); paste(im, ps("PART 1", WHITE, 2), 180, y + 4, "mt")
    for i, (s, c) in enumerate((("2 BROTHERS", WHITE), ("VS EVERYBODY", CYAN))):
        paste(im, fit_text(s, c, 340, styles=(("ps2p", 3), ("ps2p", 2))), 180, 474 + 36 * i, "mt")
    im.convert("RGB").resize((W * 3, H * 3), Image.NEAREST).save(path); print("[race4_part1] wrote", path)


if __name__ == "__main__":
    main()
