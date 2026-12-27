"""Compositor of the reel "Race 3, part 1", second script: rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race3_robot.py --preview 6    # whatever is in renders/race3_robot/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race3_robot.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                 # a contact sheet of single moments

Plates and stamps are those of race 2; strip and classification those of the first script (pkc_trailer.race3_part1). New:
the four friends and the upgrades of the robot, what is left of it on its bar, the counter of who is out.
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
from pkc_anim import race3_robot as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer import race3_part1 as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, ps, sprite  # noqa: E402

P1.F = F                                                  # the strip and the classification read the events of this script
OUT = os.path.join(ROOT, "renders/race3_robot")
LIME, ORANGE = (150, 236, 84), (255, 122, 80)
UP = ("LEGS", "ARMS", "ARMOR", "WEAPONS")
HUE = dict(zip(UP, (CYAN, LIME, GOLD, ORANGE)))
ICONS = {"LEGS": ["..xx.xx..", "..xx.xx..", "..xx.xx..", "..xx.xx..", "...x.x...", "..xx.xx..", "..xx.xx..", ".xxx.xxx.", "xxxx.xxxx"],
         "ARMS": [".xxx.xxx.", "xxxx.xxxx", "xx.x.x.xx", "xx.....xx", "xx.....xx", "xx.....xx", "xxx...xxx", "xxx...xxx", ".x.....x."],
         "ARMOR": ["xxx...xxx", "xxxxxxxxx", "xxxx.xxxx", "xxx...xxx", "xxxx.xxxx", ".xxxxxxx.", ".xxxxxxx.", "..xxxxx..", "....x...."],
         "WEAPONS": ["....x....", "...xxx...", "...xxx...", "...x.x...", "...xxx...", "..xxxxx..", ".xxxxxxx.", ".x..x..x.", "...x.x..."]}


class Reel(P1.Reel):
    cut = 1
    captions_up = F.SHOT["g_grid"]["t1"]                  # until then the captions stay high, over the grid

    def __init__(self, cfg, idx):
        R1.Reel.__init__(self, cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.friends = [f.upper() for f in cfg["friends"][cfg["hero"]]]

    def fastest(self, im, t):
        """The one on pole, and the lap that put them there."""
        a, b = 1.50, F.SHOT["g_grid"]["t1"]
        if a <= t < b:
            d = int((1 - ease_out((t - a) / .12)) * 330); ms = F.LAPS.get(F.GUN, 0); s = f"{ms // 60000}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"; y = 112; fill(im, 10 - d, y, 310, 46, INK); fill(im, 12 - d, y + 2, 306, 42, (150, 40, 214)); paste(im, ps("POLE POSITION", WHITE), 20 - d, y + 9); paste(im, ps("FASTEST LAP", (226, 190, 255)), 20 - d, y + 26); paste(im, ps(s, GOLD, 2), 312 - d, y + 16, "rt")

    def friends_in(self, im, t):
        """Four comments, four upgrades; then the upgrades light up as the robot puts them on."""
        ev = self.ev; end = F.SHOT["y_boost"]["t1"]
        if ev["codes"][0] <= t < end:
            for i, (c, who, p) in enumerate(zip(ev["codes"], self.friends, UP)):
                if t >= c:
                    d = int((1 - ease_out((t - c) / .12)) * 330) * (1 if i % 2 else -1); y = 112 + 40 * i; fill(im, 8 + d, y, 314, 38, INK); fill(im, 10 + d, y + 2, 310, 34, WHITE); fill(im, 10 + d, y + 2, 36, 34, HUE[p]); paste(im, sprite(ICONS[p], {"x": INK}, 3), 15 + d, y + 6)
                    paste(im, fit_text(who, INK, 256, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None), 52 + d, y + 4); paste(im, ps(f"BOOST {i + 1}: ROBOT {p}", (110, 60, 160)), 52 + d, y + 25)
        elif end <= t < F.SHOT["y_morph"]["t1"]:
            at = ev["clanks"][:4]; now = max((i for i in range(4) if t >= at[i]), default=-1)
            for i, p in enumerate(UP):
                x = 10 + 40 * i; on = i <= now; hot = i == now and t - at[i] < .5 and int(t * 12) % 2 == 0; fill(im, x, 110, 37, 37, WHITE if hot else INK); fill(im, x + 2, 112, 33, 33, HUE[p] if on else (52, 48, 84)); paste(im, sprite(ICONS[p], {"x": INK if on else (96, 92, 130)}, 3), x + 5, 115)
            if now >= 0 and t - at[now] < .75:
                j = int((1 - ease_out((t - at[now]) / .10)) * 26); paste(im, fit_text("+" + UP[now], HUE[UP[now]], 312, styles=(("ps2p", 4), ("ps2p", 3))), CX, 156 - j, "mt")

    def count(self, im, t, shot):
        """How many it has cost so far, big for a moment after each blow."""
        n = sum(t >= x for x in self.cfg["out_at"].values()); last = max((x for x in self.cfg["out_at"].values() if x <= t), default=-9)
        if 0 < n < 34 and t - last < .55:
            k = 4 if t - last < .07 else 3; paste(im, text_img(f"{n} OUT", RED if int(t * 14) % 2 else WHITE, scale=k), 316, 112, "rt")

    def draw_captions(self, im, t):
        """Each line of a caption pops with its word (`pops`), a little lower than in the other reels: here the karts are where the words were."""
        L = [x for x in self.cfg["voice"]["lines"] if x.get("caption")]
        for i, x in enumerate(L):
            on = x["pops"]; end = min(max(x["t1"], on[-1] + .7), on[-1] + 1.3, L[i + 1]["pops"][0] if i + 1 < len(L) else 1e9, self.ev["standing"])
            if on[0] <= t < end:
                lines = x["caption"].split("|")
                if len(lines) == 4:                               # two pages, or it hides the robot
                    lines, on = (lines[2:], on[2:]) if t >= on[2] else (lines[:2], on[:2])
                y = 172 if t < self.captions_up else 498 - 21 * len(lines)
                for k, (s, a) in enumerate(zip(lines, on)):
                    if t >= a:
                        paste(im, fit_text(s, GOLD if k == len(lines) - 1 else WHITE, 312, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1))), CX, y + 21 * k + int((1 - ease_out((t - a) / .10)) * 7), "mt")
                return

    def frame(self, t):
        ev = self.ev; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth); S = F.SHOT
        if t >= ev["standing"]:
            self.standing(im, t)
            if self.cut == 2 and (u := t - ev["standing"] - .75) > 0:                       # a light runs down the two lists: nothing stands still
                a = np.asarray(im).copy()
                for x, y, w, h in ((10, 120 + 13 * (int(u * 13) % 25), 186, 12), (198, 120 + int(9.55 * (int(u * 18) % 34)), 122, 9)):
                    a[y:y + h, x:x + w, :3] = np.clip(a[y:y + h, x:x + w, :3].astype(int) + 70, 0, 255)
                im.paste(Image.fromarray(a, im.mode))
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if shot[0] != "g" and shot not in ("y_boost", "y_morph") and (a := fr.anchors.get("eyes")):         # its name goes over the head of the robot, not on its chest
            z = max(a[2], 1.0); fr.anchors = {**fr.anchors, f"kart:{F.HERO}": [a[0], a[1] - 900.0 / z, a[2], *a[3:]]}
        boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
        if shot in self.cfg["tags"]:
            far = self.cfg["tags"][shot]
            for i, p in enumerate(self.cfg["tags_first"].get(shot, ())):                    # as if they were the nearest
                if (q := fr.anchors.get(f"kart:{p}")) and q[2] < far:
                    fr.anchors = {**fr.anchors, f"kart:{p}": [q[0], q[1], .61 + .001 * i, *q[3:]]}
            self.tags(im, fr, [p for p in self.drivers if p not in star and p != F.HERO and p not in self.cfg["untagged"] and not self.out(p, t)], boxes, far)
        self.strip(im, t); self.fastest(im, t); self.friends_in(im, t); self.count(im, t, shot)
        st = lambda a, b, s, col=RED, k=4, y=116: self.stamp(im, t, a, b, s, y, col, k)                      # noqa: E731
        st(0.0, 1.45, ["59 KARTS", "1 ROBOT"] if self.cut == 1 else ["59 KARTS"], RED); st(ev["go"], ev["go"] + .8, ["GO!"], GREEN, 6); st(ev["roar"], S["y_roar"]["t1"], ["ROBOT!"], RED, 5); st(S["t_tank"]["t0"] + .85, S["t_tank"]["t1"] + .25, ["TANK MODE"], (40, 70, 210), 3); st(ev["break"], ev["break"] + 1.1, ["TRACK", "BROKEN!"], ORANGE, 4); st(ev["hat"] + .1, S["c_rope"]["t1"], ["A ROPE?!"], (168, 98, 46), 4)
        st(S["t_fire3"]["t1"] - 1.25, S["t_fire3"]["t1"], ["34 OUT"], RED, 5); st(S["e_face"]["t0"] + .15, S["e_face"]["t0"] + 1.7, ["25 LEFT"], GREEN, 4); st(S["e_face"]["t0"] + 1.9, ev["standing"], ["ROBOT", "VS TANK" if self.cut == 1 else "OR TANK?"], NAVY, 4)
        if self.cut == 2 and t >= S["e_face"]["t0"] + 2.4:
            fill(im, 20, 226, 320, 22, INK); fill(im, 22, 228, 316, 18, GOLD if int(t * 3) % 2 else CYAN); paste(im, ps("SEND IT TO A FRIEND: WHO WINS?", INK), CX, 233, "mt")
        for t0, dur, col in ((ev["go"], .06, WHITE), *((c, .05, c2) for c, c2 in zip(ev["codes"], (CYAN, LIME, GOLD, ORANGE))), *((c, .05, WHITE) for c in ev["clanks"]), (ev["roar"], .08, GOLD), *((x, .05, WHITE) for x in ev["stomp"]), *((x, .06, WHITE) for x in ev["slam"]), (ev["break"], .12, ORANGE), (ev["crash"], .08, WHITE), (ev["fire"], .07, GOLD),
                             (ev["boom"], .12, WHITE), (ev["clack"][2], .07, WHITE), *((x, .06, WHITE) for x in ev["booms"])):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, (1 - (t - t0) / dur) * .85)
        self.draw_captions(im, t)
        return im


class Cut2(Reel):
    """The reviewed cut: a glimpse of the robot first, then the story from the grid."""
    cut = 2

    def frame(self, t):
        o = self.cfg["cut2"]["open"]
        if t >= o["len"]:
            return super().frame(t - o["len"])
        x = o["from"] + t; fr = self.idx.at(x); im = fr.img.copy(); self.fx.draw(im, self.idx.shot_of(fr), fr.meta["t"], fr.meta, fr.depth); self.stamp(im, t, .55, 9, o["stamp"], 412, RED, 4)
        if t > o["len"] - .12:
            dither_mix(im, WHITE, (t - o["len"] + .12) / .12)
        return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--cut", type=int, default=2, choices=(1, 2), help="1: as first delivered; 2: after the virality review"); ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)"); ap.add_argument("--anim", default=os.path.join(OUT, "anim")); ap.add_argument("--out", default=None); a = ap.parse_args(); cfg = dict(F.CFG)
    if a.cut == 2:
        cfg["duration"] = cfg["cut2"]["open"]["len"] + cfg["cut2"]["until"]
    reel = (Cut2 if a.cut == 2 else Reel)(cfg, FrameIndex(a.anim))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(cfg["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else f"race3_robot_cut{a.cut}") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav" if a.cut == 1 else "audio/mix_cut2.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n, crf=22); print("[race3_robot] wrote", out)


if __name__ == "__main__":
    main()
