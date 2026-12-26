"""Compositor of the reel "Race 3, part 1": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race3_part1.py --preview 6    # whatever is in renders/race3_part1/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race3_part1.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                 # a contact sheet of single moments

Plates, cards and stamps are those of race 2 (pkc_trailer.race2_part1.Reel). New here: the strip of 59, what the invading
games bring with them (cursor, dialog, score, GAME OVER, LINE CLEAR, a lost connection), the four friends and their
powers, the paused world, the classification of 59.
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
from pkc_anim import race3_part1 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import GREEN, SMALL, ps, sprite  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_part1")
LIME, GREY = (150, 236, 84), (150, 150, 186)
ARROW = ["k...........", "kk..........", "kwk.........", "kwwk........", "kwwwk.......", "kwwwwk......", "kwwwwwk.....", "kwwwwwwk....", "kwwwwwwwk...", "kwwwwwwwwk..", "kwwwwwkkkkk.", "kwwkwwk.....", "kwk.kwwk....", "kk..kwwk....", "k....kwwk...", ".....kwwk...", "......kk...."]
ICONS = {"GIANT": ["....x....", "...xxx...", "..xxxxx..", ".xxxxxxx.", "...xxx...", "...xxx...", "...xxx...", ".xxxxxxx.", ".xxxxxxx."],
         "PORTAL": ["..xxxxx..", ".xx...xx.", "xx..x..xx", "x..xxx..x", "x.xx.xx.x", "x..xxx..x", "xx..x..xx", ".xx...xx.", "..xxxxx.."],
         "ROCKETS": ["....x....", "...xxx...", "...xxx...", "...x.x...", "...xxx...", "..xxxxx..", ".xxxxxxx.", ".x..x..x.", "...x.x..."],
         "PAUSE": [".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx.", ".xxx.xxx."]}
POWERS = ("GIANT", "PORTAL", "ROCKETS", "PAUSE")
HUE = {"GIANT": GOLD, "PORTAL": CYAN, "ROCKETS": (255, 122, 80), "PAUSE": LIME}


class Reel(R1.Reel):
    def __init__(self, cfg, idx):
        super().__init__(cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.friends = [f.upper() for f in cfg["friends"][cfg["hero"]]]

    # -------------------------------------------------------------------------------------- the strip
    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 59 karts as 59 lamps that go out."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < .45 for x in outs.values()) and int(t * 16) % 2 == 0; fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 3", CREAM), 23, 80); paste(im, ps("PART 1", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(sorted(self.drivers)):
            x = 17 + i * 5; hit = 0 <= t - outs.get(pid, 1e9) < .45 and int(t * 16) % 2 == 0; fill(im, x, 95, 4, 7, WHITE if hit else (84, 14, 28) if self.out(pid, t) else self.col(pid))

    # ------------------------------------------------------------------------------- the invading games
    def hook(self, im, t):
        for t0, t1, s, col, y, k in ((0.0, 1.70, "10 KARTS", CYAN, 112, 4), (.75, 1.70, "1 BALL", GOLD, 154, 5), (self.ev["hit"] + .02, 2.44, "STRIKE!", GOLD, 116, 5)):
            if t0 <= t < t1:
                q = text_img(s, col, scale=k); q = q if q.width < 316 else fit_text(s, col, 312, styles=(("ps2p", 4), ("ps2p", 3))); paste(im, q, CX, y - int((1 - ease_out((t - t0 + .05) / .10)) * 24), "mt")

    def fastest(self, im, t):
        """The best lap of all, with its time."""
        a, b = F.SHOT["p_lead"]["t0"] + 1.10, F.SHOT["p_lead"]["t1"]
        if a <= t < b:
            d = int((1 - ease_out((t - a) / .12)) * 330); ms = F.LAPS[50]; fill(im, 10 - d, 112, 310, 52, INK); fill(im, 12 - d, 114, 306, 48, (150, 40, 214)); paste(im, ps("FASTEST LAP", WHITE), 22 - d, 118)
            s = f"{ms // 60000}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"; k = min((t - a) / .5, 1); s = s if k >= 1 else "".join(c if not c.isdigit() else str((int(t * 60) * (i + 3)) % 10) for i, c in enumerate(s)); paste(im, ps(s, GOLD if k >= 1 else CREAM, 3), 22 - d, 129)

    def dashes(self, im, x0, y0, x1, y1, t):
        for i in range(0, 2 * (x1 - x0 + y1 - y0), 1):
            if (i + int(t * 40)) % 8 < 5:
                w, h = x1 - x0, y1 - y0; x, y = (x0 + i, y0) if i < w else (x1, y0 + i - w) if i < w + h else (x1 - (i - w - h), y1) if i < 2 * w + h else (x0, y1 - (i - 2 * w - h)); fill(im, x, y, 2, 2, WHITE if (i // 8) % 2 else CYAN)

    def mouse(self, im, t, fr, shot):
        ev = self.ev; c = fr.anchors.get("cursor")
        if shot not in ("m_see", "m_bin") or c is None:
            return
        pressed = shot == "m_bin" and any(a <= t < b - .10 for a, b in zip(ev["click"][:2] + [ev["confirm"]], ev["drop"]))
        for i, pid in enumerate(F.G["trash"]):                                             # selected: a dashed frame round the kart
            a = fr.anchors.get(f"kart:{pid}"); on = ev["cursor"] + 1.25 if i == 0 and shot == "m_see" else ev["click"][i]
            if a and on <= t < ev["drop"][i] - .10 and a[2] > .5:
                r = int(np.clip(300 / a[2], 16, 74)); y = int(a[1] + r * .55); self.dashes(im, int(a[0]) - r, y - int(r * .8), int(a[0]) + r, y + int(r * .8), t)
        x, y = int(c[0]), int(c[1]); d = ev["dialog"]
        if shot == "m_bin" and d <= t < ev["confirm"] + .10:                               # the question; both answers are the same
            k = ease_out((t - d) / .10); w, h = int(300 * k), 112; X, Y = CX - w // 2, 330; fill(im, X - 2, Y - 2, w + 4, h + 4, INK); fill(im, X, Y, w, h, (214, 216, 236)); fill(im, X, Y, w, 18, (44, 60, 200))
            if k > .9:
                paste(im, ps("DELETE", WHITE), X + 6, Y + 3); paste(im, ps("X", WHITE), X + w - 6, Y + 3, "rt"); paste(im, ps("ARE YOU SURE?", INK, 2), CX, Y + 28, "mt"); hit = t >= ev["confirm"] - .06
                for j, bx in enumerate((X + 24, X + 164)):
                    fill(im, bx - 2, Y + 64, 116, 36, INK); fill(im, bx, Y + 66, 112, 32, (44, 60, 200) if j == 1 and hit else WHITE); paste(im, ps("YES", WHITE if j == 1 and hit else INK, 2), bx + 56, Y + 71, "mt")
                u = ease_out((t - d - .25) / .55); x, y = int(x + (X + 226 - x) * u), int(y + (Y + 86 - y) * u)
        if shot == "m_see" and t < ev["cursor"] - .02:
            return
        paste(im, sprite(ARROW, {"k": INK, "w": CYAN if pressed else WHITE}, 3), x, y)
        for a in ev["click"][:2] + [ev["confirm"]]:
            if 0 <= t - a < .18 and shot == "m_bin":
                r = int(10 + 130 * (t - a))
                for q in range(8):
                    g = q * math.pi / 4; fill(im, int(x + r * math.cos(g)) - 2, int(y + r * math.sin(g)) - 2, 4, 4, GOLD)
        for i, a in enumerate(ev["drop"]):
            b = fr.anchors.get("bin")
            if b and 0 <= t - a - .10 < .55 and shot == "m_bin":
                u = t - a - .10; paste(im, text_img("DELETED", RED, scale=3), min(int(b[0]), 200), int(b[1]) - 20 - int(50 * ease_out(u / .4)), "mt")

    def arcade(self, im, t, shot, fr):
        """The score of the old game; its GAME OVER; the full row."""
        ev = self.ev
        if shot in ("s_enter", "s_eat", "s_jump", "s_over") and t >= ev["snake"]:
            n = sum(t >= e for e in ev["eat"]); hot = any(0 <= t - e < .3 for e in ev["eat"]); y = 109; fill(im, 10, y, 152, 20, INK); fill(im, 12, y + 2, 148, 16, (24, 70, 40)); paste(im, ps("SNAKE", LIME), 17, y + 4); paste(im, ps(f"x{n}", GOLD if hot else WHITE), 156, y + 4, "rt"); h = fr.anchors.get("head")
            for i, e in enumerate(ev["eat"]):
                if h and 0 <= t - e < .45 and shot == "s_eat":
                    pid = F.G["snake"][i]; q = self.plate(pid, WHITE, 270); u = t - e; x = min(max(int(h[0]), 10 + q.width // 2), 318 - q.width // 2); yy = int(np.clip(h[1] - 34 - 40 * ease_out(u / .3), 134, 400)); paste(im, q, x, yy, "mt"); paste(im, text_img("+1", LIME, scale=3), x, yy - 30, "mt")
        if shot == "s_over" and t >= ev["game_over"]:
            for i, s in enumerate(("GAME", "OVER")):
                paste(im, text_img(s, RED if int(t * 8) % 2 else WHITE, scale=7), CX, 190 + 78 * i - int((1 - ease_out((t - ev["game_over"]) / .10)) * 30), "mt")
        if shot == "k_row" and ev["line"] <= t < ev["gone"] + .10:
            on = int((t - ev["line"]) / .075) % 2 == 0; paste(im, text_img("LINE", GOLD if on else WHITE, scale=6), CX, 116, "mt"); paste(im, text_img("CLEAR!", CYAN if on else WHITE, scale=6), CX, 176, "mt")

    def lagging(self, im, t, shot, fr):
        ev = self.ev
        if shot != "l_lag" or t < ev["lag"]:
            return
        u = t - ev["lag"]; a = np.asarray(im).copy(); k = fr.anchors.get("lag"); rng = np.random.default_rng(int(t * 12)); dead = t >= ev["dis"]
        if k and t < ev["dis"] + .30:                                                      # torn rows round the kart, more and more
            cy = int(k[1]) + 40
            for _ in range(5 + int(3 * u)):
                y = int(np.clip(cy + rng.integers(-70, 90), 110, 460)); hh = int(rng.integers(3, 12)); d = int(rng.integers(-26, 27)); a[y:y + hh, :, :3] = np.roll(a[y:y + hh, :, :3], d, 1); a[y:y + hh, :, int(rng.integers(0, 3))] = np.minimum(a[y:y + hh, :, 0].astype(int) + 30, 255)
        im.paste(Image.fromarray(a, "RGBA")); c = RED if dead else GOLD
        if k and not dead:
            x, y = int(np.clip(k[0], 40, 290)), int(max(k[1] - 34, 200))                         # no bars
            for i in range(4):
                hh = 6 + 6 * i; on = i < (1 if int(t * 4) % 2 else 0); fill(im, x - 22 + 11 * i, y - hh, 9, hh + 2, INK); fill(im, x - 21 + 11 * i, y - hh + 1, 7, hh, c if on else (90, 86, 116))
        s = "DISCONNECTED" if dead else "RECONNECTING" + "." * (1 + int(t * 4) % 3); fill(im, 18, 112, 296, 30, INK); fill(im, 20, 114, 292, 26, RED if dead else NAVY)
        q = fit_text(s, WHITE, 280, styles=(("ps2p", 2), ("silkb", 2)), outline=None); paste(im, q, CX, 117, "mt")

    def send(self, im, t):
        """The moment to pass on."""
        a, b = self.ev["send"]
        if a <= t < b:
            y = 402 + int((1 - ease_out((t - a) / .12)) * 60); ov.panel(im, 11, y, 308, 82, fill=WHITE, border=INK, alpha=1.0); paste(im, ps("SEND THIS TO THE FRIEND", INK), 165, y + 9, "mt"); paste(im, ps("WHO BLAMES", RED, 2), 145, y + 25, "mt"); paste(im, ps("THE LAG", RED, 2), 145, y + 50, "mt"); x, z = 280 + int(3 * math.sin(8 * t)), y + 62 - int(3 * abs(math.sin(8 * t)))
            for i in range(20):                                                               # a paper plane
                fill(im, x - 6 + i, z - 1 - i // 2, 1, max(1, 14 - i * 14 // 20), CYAN if i > 4 else (10, 150, 170))

    # ------------------------------------------------------------------------------------ the four friends
    def powers(self, im, t, shot):
        """Four friends, four powers: they come in as comments, then wait in the slots until they are used."""
        ev = self.ev; at = [ev["giant"] - .10, ev["portal"] - .10, ev["rockets"] - .10, ev["pause"] - .06]
        if shot == "f_boost":
            for i, (c, who, p) in enumerate(zip(ev["codes"], self.friends, POWERS)):
                if t >= c:
                    d = int((1 - ease_out((t - c) / .12)) * 330) * (1 if i % 2 else -1); y = 110 + 38 * i; fill(im, 8 + d, y, 314, 36, INK); fill(im, 10 + d, y + 2, 310, 32, WHITE); fill(im, 10 + d, y + 2, 34, 32, HUE[p]); paste(im, sprite(ICONS[p], {"x": INK}, 3), 14 + d, y + 5)
                    paste(im, fit_text(who, INK, 256, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None), 50 + d, y + 7)
            return
        if not shot.startswith("f_"):
            return
        now = max((i for i in range(4) if t >= at[i]), default=-1); y0 = 109
        for i, p in enumerate(POWERS):
            x = 10 + 40 * i; used = i < now or (i == now and t > at[i] + 1.6); hot = i == now and not used and int(t * 10) % 2 == 0; fill(im, x, y0, 37, 37, WHITE if hot else INK); fill(im, x + 2, y0 + 2, 33, 33, (52, 48, 84) if used else HUE[p]); paste(im, sprite(ICONS[p], {"x": (96, 92, 130) if used else INK}, 3), x + 5, y0 + 5)
        k = ("f_giant", "f_portal", "f_rocket", "f_pause").index(shot); t0 = at[k]; end = min(t0 + 1.05, F.SHOT[shot]["t1"])
        if t0 <= t < end:
            j = int((1 - ease_out((t - t0) / .10)) * 30); who = fit_text("FROM " + self.friends[k], INK, 296, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None); s = POWERS[k] + "!"
            paste(im, fit_text(s, HUE[POWERS[k]], 312, styles=(("ps2p", 5), ("ps2p", 4), ("ps2p", 3))), CX, 152 - j, "mt"); y = 208; w = who.width + 12; fill(im, CX - w // 2 - 2, y - 2, w + 4, who.height + 8, INK); fill(im, CX - w // 2, y, w, who.height + 4, HUE[POWERS[k]]); paste(im, who, CX, y + 2, "mt")

    def still(self, im, t, fr):
        """The paused world loses its colours; the hero does not."""
        ev = self.ev
        if not ev["pause"] <= t < ev["resume"]:
            return
        ob = np.load(fr.base + "_p.npz")["obj"]; keep = ob == 1000 + F.HERO; a = np.asarray(im).copy(); lum = (a[..., :3].astype(int) @ np.array([3, 6, 1]) // 10)[..., None]; g = np.clip(lum * np.array([.62, .66, .92]) + [14, 14, 34], 0, 255); g[::3] = g[::3] * .82
        a[..., :3] = np.where(keep[..., None], a[..., :3], g).astype(np.uint8); im.paste(Image.fromarray(a, "RGBA"))
        if t < ev["pause"] + .75 or int(t * 3) % 2 == 0:
            for x in (276, 300):
                fill(im, x - 2, 108, 18, 40, INK); fill(im, x, 110, 14, 36, WHITE)

    def duel(self, im, t):
        """Why: the points of the two, side by side."""
        a = self.ev["passes"][4] + .12
        if a <= t < F.SHOT["f_pause"]["t1"]:
            d = int((1 - ease_out((t - a) / .12)) * 330)
            for i, (p, tag) in enumerate(((F.HERO, "4 FRIENDS"), (50, "FASTEST LAP"))):
                y = 152 + 48 * i; sg = -1 if i == 0 else 1; x = 10 + sg * d; fill(im, x, y, 310, 46, INK); fill(im, x + 2, y + 2, 306, 42, GOLD if i == 0 else NAVY); fill(im, x + 2, y + 2, 6, 42, self.col(p)); c = INK if i == 0 else WHITE
                paste(im, fit_text(self.name(p), c, 218, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None), x + 14, y + 5); paste(im, ps(tag, c if i == 0 else CYAN), x + 14, y + 29); paste(im, ps(str(F.POINTS[p]), c, 3), x + 302, y + 3, "rt"); paste(im, ps("PTS", c), x + 302, y + 32, "rt")

    # ------------------------------------------------------------------------------------------- the end
    def standing(self, im, t):
        """The 25 still in it with their points, the 34 who are out, and how to be in the next one."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .84)); rows = F.standing(); n = len(F.LEFT)
        fill(im, 10, 76, 310, 26, CYAN); paste(im, ps("RACE 3", INK, 2), 15, 78); paste(im, ps("AFTER", INK), 314, 78, "rt"); paste(im, ps("PART 1", INK), 314, 89, "rt"); fill(im, 10, 104, 186, 14, GREEN); paste(im, ps(f"{n} STILL IN", INK), 15, 105); paste(im, ps("PTS", INK), 192, 105, "rt"); fill(im, 198, 104, 122, 14, RED); paste(im, ps(f"{len(rows) - n} OUT", WHITE), 203, 105)
        for i, (p, pts) in enumerate(rows):
            j = i if i < n else i - n; k = ease_out((u - .012 * j - (.15 if i >= n else 0)) / .10)
            if k <= 0:
                continue
            d = int((1 - k) * 330)
            if i < n:
                x, y = 10 - d, 120 + 13 * j; fill(im, x, y, 186, 12, (64, 50, 14) if i == 0 else NAVY); fill(im, x + 20, y, 4, 12, self.col(p)); paste(im, ps(str(i + 1), GOLD if i < 3 else (160, 160, 210)), x + 1, y); paste(im, fit_text(self.name(p), GOLD if i == 0 else WHITE, 132, styles=SMALL, outline=None), x + 26, y); paste(im, ps(str(pts), GOLD if pts else (110, 110, 150)), x + 184, y, "rt")
            else:
                x, y = 198 + d, 120 + int(9.55 * j); fill(im, x, y, 122, 9, (52, 16, 30)); fill(im, x, y, 3, 9, self.col(p)); q = fit_text(self.name(p), (238, 196, 204), 112, styles=(("silk", 1),), outline=None); paste(im, q, x + 6, y + (9 - q.height) // 2)
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); on = int(t * 3) % 2 == 0; fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if on else CYAN); paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    # ------------------------------------------------------------------------------------------ frame
    def frame(self, t):
        ev = self.ev; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); end = {k: v["t1"] for k, v in F.SHOT.items()}; self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if shot == "c_push" and (a := fr.anchors.get("kart:13")):                          # above the ears, not over the eyes
            fr.anchors = {**fr.anchors, "kart:13": [a[0], 150, *a[2:]]}
        self.still(im, t, fr); self.lagging(im, t, shot, fr); boxes = []
        if not self.card(im, t, fr):
            if not (shot == "f_pause" and t >= ev["passes"][4] + .12):                      # the two bars with the points say it then
                boxes = self.heroes(im, t, fr)
            star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
            if shot in self.cfg["tags"]:
                self.tags(im, fr, [p for p in self.drivers if p not in star and p not in self.cfg["untagged"] and not self.out(p, t)], boxes, self.cfg["tags"][shot])
        self.strip(im, t); self.hook(im, t); self.fastest(im, t); self.arcade(im, t, shot, fr); self.mouse(im, t, fr, shot); self.send(im, t); self.powers(im, t, shot); self.duel(im, t)
        self.stamp(im, t, ev["cat"], end["c_cat"], ["A CAT?!"], 116, k=4); self.stamp(im, t, F.SHOT["h_end"]["t0"], ev["standing"], ["25 LEFT"], 116, GREEN, 4)
        for t0, dur, col in ((ev["hit"], .10, WHITE), (ev["bite"], .08, WHITE), *((x, .05, WHITE) for x in ev["slam"]), (ev["close"], .06, WHITE), (ev["gone"], .12, WHITE), (ev["dis"], .08, RED), (ev["giant"], .10, GOLD), (ev["portal"], .16, CYAN), (ev["rockets"], .10, (255, 200, 140)), (ev["pause"], .10, WHITE),
                             (ev["resume"], .06, WHITE), (ev["cat"], .06, WHITE), *((x, .06, WHITE) for x in ev["swat"]), (ev["crash"], .12, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 1 - (t - t0) / dur)
        if not ev["send"][0] <= t < ev["send"][1]:
            self.draw_captions(im, t)
        return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview", type=int, default=0, metavar="N", help="one picture every N frames, small file"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)"); ap.add_argument("--anim", default=os.path.join(OUT, "anim")); ap.add_argument("--out", default=None); a = ap.parse_args(); reel = Reel(F.CFG, FrameIndex(a.anim))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else "race3_part1") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n); print("[race3_part1] wrote", out)


if __name__ == "__main__":
    main()
