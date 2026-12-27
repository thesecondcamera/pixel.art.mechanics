"""Compositor of the reel "Race 3, part 2": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race3_jungle.py --preview 6    # whatever is in renders/race3_jungle/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race3_jungle.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                  # a contact sheet of single moments

Plates, stamps and captions are those of part 1 (pkc_trailer.race3_robot). New: the strip of 25, the question of the first
seconds, the photo finish, the classification with what took each kart out.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
import soundfile as sf
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race3_jungle as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer import race3_robot as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, SMALL, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_jungle")
LIME, ORANGE, BLUE, BROWN = (150, 236, 84), (255, 122, 80), (40, 70, 210), (150, 88, 44)
CAUSE = {"poop": "BIRD POOP", "panther": "PANTHER", "banana": "BANANA", "vines": "VINES", "monkey1": "MONKEY", "monkey2": "MONKEY", "tank": "TANK", "skates": "SKATE"}


class Reel(P1.Reel):
    captions_up = 0.0

    def __init__(self, cfg, idx):
        for ln in cfg["voice"]["lines"]:
            ln["t1"] = ln["t"] + sf.info(ln["path"]).duration - .1
        R1.Reel.__init__(self, cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.friends = [f.upper() for f in cfg["friends"][cfg["hero"]]]; self.why = {p: CAUSE[g] for g, ps_ in cfg["groups"].items() for p in ps_}

    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 25 karts as 25 lamps that go out."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < .45 for x in outs.values()) and int(t * 16) % 2 == 0; fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 3", CREAM), 23, 80); paste(im, ps("PART 2", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(reversed(F.ORDER)):
            hit = 0 <= t - outs.get(pid, 1e9) < .45 and int(t * 16) % 2 == 0; fill(im, 15 + i * 12, 95, 11, 7, WHITE if hit else (84, 14, 28) if self.out(pid, t) else self.col(pid))

    def bar(self, im, t, a, b, lines, y=396):
        """A blinking panel that asks something of the viewer."""
        if a <= t < b:
            y += int((1 - ease_out((t - a) / .12)) * 40); fill(im, 9, y, 312, 54, INK); fill(im, 11, y + 2, 308, 50, GOLD if int(t * 3) % 2 else CYAN)
            for i, s in enumerate(lines):
                paste(im, fit_text(s, INK, 300, styles=(("ps2p", 2), ("silkb", 2)), outline=None), CX, y + 7 + 22 * i, "mt")

    def friends_in(self, im, t):
        """The four who commented the code of the winner."""
        ev = self.ev
        for i, (c, who) in enumerate(zip(ev["friends"], self.friends)):
            if c <= t < ev["standing"]:
                d = int((1 - ease_out((t - c) / .12)) * 330) * (1 if i % 2 else -1); y = 112 + 30 * i; fill(im, 30 + d, y, 270, 28, INK); fill(im, 32 + d, y + 2, 266, 24, WHITE); fill(im, 32 + d, y + 2, 8, 24, (CYAN, LIME, GOLD, ORANGE)[i]); q = fit_text(who, INK, 246, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None); paste(im, q, 46 + d, y + 14 - q.height // 2)

    def count(self, im, t, boxes):
        n = 25 - sum(t >= x for x in self.cfg["out_at"].values()); last = max((x for x in self.cfg["out_at"].values() if x <= t), default=-9)
        if n < 25 and t - last < .55:
            y = 112
            for b in sorted(boxes, key=lambda b: b[1]):                                     # under a plate that is up there already
                y = int(b[3]) + 5 if b[2] > 170 and b[1] < y + 36 and b[3] > y else y
            paste(im, text_img(f"{n} LEFT", RED if int(t * 14) % 2 else WHITE, scale=4 if t - last < .07 else 3), 316, y, "rt")

    def standing(self, im, t):
        """The five who finish, and what took each of the others out."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .86)); n = len(F.LEFT)
        fill(im, 10, 76, 310, 22, CYAN); paste(im, ps("RACE 3", INK, 2), 15, 77); paste(im, ps("FINAL RESULT", INK), 314, 82, "rt")
        for i, p in enumerate(F.ORDER):
            k = ease_out((u - .014 * i) / .10)
            if k <= 0:
                continue
            d = int((1 - k) * 330) * (1 if i % 2 else -1); inn = i < n; h = 17 if inn else 12; y = 101 + 18 * i if inn else 101 + 18 * n + 3 + 12.4 * (i - n); y = int(y); fill(im, 10 + d, y, 310, h - (0 if inn else 1), ((92, 70, 12), (70, 74, 100), (84, 50, 26), NAVY, NAVY)[i] if inn else (52, 16, 30)); fill(im, 34 + d, y, 5, h - (0 if inn else 1), self.col(p))
            paste(im, ps(str(i + 1), GOLD if i < 3 else (170, 170, 214)), 31 + d, y + (3 if inn else 0), "rt"); q = fit_text(self.name(p), GOLD if i == 0 else WHITE if inn else (238, 196, 204), 176, styles=SMALL, outline=None); paste(im, q, 44 + d, y + (h - q.height) // 2)
            s, c = (("WINNER", GOLD), ("2ND", WHITE), ("3RD", WHITE), ("4TH", CREAM), ("5TH", CREAM))[i] if inn else (self.why[p], (255, 120, 120)); paste(im, ps(s, c), 316 + d, y + (3 if inn else 0), "rt")
        if u > .5:                                                                          # a light runs down the list: nothing stands still
            i = int((u - .5) * 16) % 25; y = 101 + 18 * i if i < n else int(101 + 18 * n + 3 + 12.4 * (i - n)); a = np.asarray(im).copy(); q = a[y:y + (17 if i < n else 11), 10:320, :3]; q[:] = np.clip(q.astype(int) + 60, 0, 255); im.paste(Image.fromarray(a, im.mode))
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if int(t * 3) % 2 == 0 else CYAN); paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    def frame(self, t):
        ev = self.ev; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth); T = {ln["id"]: ln["t"] for ln in self.cfg["voice"]["lines"]}
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if a := fr.anchors.get("eyes"):                                                     # its name goes over the head of the robot
            z = max(a[2], 1.0); fr.anchors = {**fr.anchors, f"kart:{F.HERO}": [a[0], a[1] - 900.0 / z, a[2], *a[3:]]}
        boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
        if shot in self.cfg["tags"]:
            far = self.cfg["tags"][shot]
            for i, p in enumerate(self.cfg["tags_first"].get(shot, ())):                    # as if they were the nearest
                if (q := fr.anchors.get(f"kart:{p}")) and q[2] < far:
                    fr.anchors = {**fr.anchors, f"kart:{p}": [q[0], q[1], .61 + .001 * i, *q[3:]]}
            self.tags(im, fr, [p for p in self.drivers if p not in star and p not in (F.HERO, F.GUN, F.DRV) and p not in self.cfg["untagged"] and not self.out(p, t)], boxes, far)
        self.strip(im, t); self.friends_in(im, t); self.count(im, t, boxes)
        st = lambda a, b, s, col=RED, k=4, y=116: self.stamp(im, t, a, b, s, y, col, k)                      # noqa: E731
        st(0.0, T["a1"] + 1.95, ["ROBOT", "VS TANK"], RED, 4, 380); self.bar(im, t, T["a1"] + 1.98, T["a2"] - .10, ["ROBOT OR TANK?", "COMMENT NOW"])
        for i, x in enumerate(ev["hit"]):
            st(x, x + .75, [f"SHOT {i + 1}"], BLUE, 4)
        st(ev["away"] + .35, ev["away"] + 1.15, ["AWAY!"], GREEN, 5); st(T["d2"] + .05, T["d2"] + .92, ["PANTHER!"], (44, 30, 96), 4); st(ev["rise"], T["e2"] - .10, ["A BEAR?!"], BROWN, 4); st(T["h1"] + .02, T["h1"] + 1.4, ["15 LEFT"], GREEN, 4)
        st(T["i1"], T["i1"] + 1.30, ["MONKEY 1"], BROWN, 4); st(T["i2"], T["i2"] + 1.20, ["MONKEY 2"], BROWN, 4); st(T["k2"], T["k2"] + 1.60, ["7 LEFT"], GREEN, 4); st(ev["photo"], T["n1"] - .10, ["PHOTO", "FINISH"], RED, 4); st(T["n1"], T["n1"] + 2.70, ["WINNER!"], (206, 144, 20), 4)
        self.bar(im, t, *ev["send"], ["SEND IT TO WHO", "BET ON THE TANK"], 440)
        for t0, dur, col in (*((x, .07, WHITE) for x in ev["hit"]), *((x, .06, WHITE) for x in ev["pounce"]), *((x, .05, WHITE) for x in ev["ram"]), *((x, .07, GOLD) for x in ev["shots"]), *((x, .07, WHITE) for x in ev["booms"]), *((x, .06, WHITE) for x in ev["step"]), (ev["photo"], .16, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, (1 - (t - t0) / dur) * .85)
        self.draw_captions(im, t)
        return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)"); ap.add_argument("--anim", default=os.path.join(OUT, "anim")); ap.add_argument("--out", default=None); a = ap.parse_args(); cfg = dict(F.CFG); reel = Reel(cfg, FrameIndex(a.anim))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(10, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(cfg["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else "race3_jungle") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n, crf=22); print("[race3_jungle] wrote", out)


if __name__ == "__main__":
    main()
