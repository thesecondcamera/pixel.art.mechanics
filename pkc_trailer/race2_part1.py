"""Compositor of the reel "Race 2, part 1": rendered frames + stars, snow, particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race2_part1.py --preview 6    # whatever is in renders/race2_part1/anim, 10 pictures a second
    .venv/bin/python -I pkc_trailer/race2_part1.py --part 0/4     # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                 # a contact sheet of single moments

Name plates and elimination cards are those of race 1 (pkc_trailer.race1.Reel). New here: the strip of 50, the night sky,
the thought bubble, the two boosts, the eyes in the dark, the classification of fifty.
"""
from __future__ import annotations
import argparse
import copy
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race2_part1 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer import race1 as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_part1")
GREEN = (46, 196, 92)
SMALL = (("ps2p", 1), ("silkb", 1), ("silk", 1))

# a child who has just seen what is in the sack
KID = ["....hhhhhh....", "...hhhhhhhh...", "..hhhhhhhhhh..", "..hssssssssh..", ".hsskksskkssh.", ".hsskksskkssh.", ".ssssssssssss.", ".srrssssssrrs.", ".ssmmmmmmmmss.", "..ssmwwwwmss..", "...ssmmmmss...", "....ssssss....", "..gggggggggg..",
       "sggggggggggggs", "sggggggggggggs"]
KID_COL = {"h": (122, 70, 34), "s": (255, 206, 160), "k": (24, 22, 48), "r": (255, 140, 130), "m": (140, 24, 40), "w": WHITE, "g": GREEN}


def ps(s, col, k=1, **kw):
    return text_img(s, col, scale=k, fnt="ps2p", outline=kw.get("outline"))


def sprite(rows, cols, k):
    a = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in cols:
                a[y, x] = (*cols[c], 255)
    return Image.fromarray(a, "RGBA").resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST)


class Reel(P1.Reel):
    def __init__(self, cfg, idx):
        cfg = copy.deepcopy(cfg); cfg["pops"], cfg["stamps"] = [], []
        for c in cfg["cards"].values():
            c["karts"], c["rows"], c["stay"] = [r[0] for r in c["rows"]], [r[1] for r in c["rows"]], 0
        super().__init__(cfg, idx)
        self.fx = FX(self.ev, F.plan, F.particles); rng = np.random.default_rng(12)
        z = rng.uniform(.03, 1, 760); a = rng.uniform(0, 2 * np.pi, 760); r = np.sqrt(1 - z * z)
        self.stars = np.stack([r * np.cos(a), r * np.sin(a), z], 1); self.star = np.stack([rng.uniform(0, 1, 760) ** 3, rng.uniform(0, 6.28, 760)], 1)
        self.snow = np.concatenate([rng.uniform(0, 1, (420, 3)), rng.uniform(.6, 1.4, (420, 1)), rng.uniform(0, 6.28, (420, 1))], 1); self._toy = None

    def caption_windows(self, timing):
        import soundfile as sf
        for ln in self.cfg["voice"]["lines"]:                       # until when each line is heard
            d = sum(b - a for a, b in ln["parts"]) if ln.get("parts") else sf.info(ln["path"]).duration - .10 if os.path.exists(ln["path"]) else 1.0
            ln["t1"] = ln["t"] + d / ln.get("tempo", 1.0)
        out = [[ln.get("caption_from", ln["t"]), ln["t1"], ln["caption"].split("|"), ln.get("caption_scale", 2)] for ln in self.cfg["voice"]["lines"] if ln.get("caption")]
        for a, b in zip(out, out[1:]):
            a[1] = min(a[1] + 0.35, b[0], max(a[1], next((s["t1"] for s in self.cfg["shots"] if s["t0"] <= a[0] < s["t1"]), 1e9)))
        return out

    # -------------------------------------------------------------------------------------- the night
    def night(self, im, t, fr):
        """Stars where nothing is in front of the sky, and a little snow in the air of the shot (it stops with the action)."""
        a = np.asarray(im).copy(); VP = np.array(fr.meta["view_proj"]); cam = np.array(fr.meta["camera"]["matrix_world"])[:3, 3]; dep = fr.depth
        h = np.c_[cam + self.stars * 5000.0, np.ones(len(self.stars))] @ VP.T; ok = h[:, 3] > 0; w = np.where(ok, h[:, 3], 1); x, y = ((h[:, 0] / w + 1) / 2 * W).astype(int), ((1 - h[:, 1] / w) / 2 * H).astype(int)
        for i in np.flatnonzero(ok & (x >= 1) & (x < W - 1) & (y >= 1) & (y < H - 1)):
            q = a[y[i], x[i], :3].astype(int); b, ph = self.star[i]
            if dep[y[i], x[i]] > 1000 and q[0] < 110 and q[1] < 110:
                s = .62 + .38 * math.sin(t * (1.5 + 3 * b) + ph); c = np.clip(q + (np.array([215, 215, 255]) - q) * (.35 + .65 * b) * s, 0, 255).astype(np.uint8); a[y[i], x[i], :3] = c
                if b > .62 and s > .7:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        a[y[i] + dy, x[i] + dx, :3] = np.clip(q + (c.astype(int) - q) * .5, 0, 255)
        ta = fr.meta["t"]; box = np.array([18.0, 18.0, 9.0]); s = self.snow; p = s[:, :3] * box + np.stack([.5 * np.sin(1.1 * ta + s[:, 4]), .5 * np.cos(.9 * ta + s[:, 4]), -1.3 * s[:, 3] * ta], 1)
        p = cam + (p - cam + box / 2) % box - box / 2; h = np.c_[p, np.ones(len(p))] @ VP.T; ok = h[:, 3] > .5; w = np.where(ok, h[:, 3], 1); x, y = ((h[:, 0] / w + 1) / 2 * W).astype(int), ((1 - h[:, 1] / w) / 2 * H).astype(int)
        for i in np.flatnonzero(ok & (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)):
            if dep[y[i], x[i]] > w[i]:
                k = 2 if w[i] < 3.2 else 1; a[y[i]:y[i] + k, x[i]:x[i] + k, :3] = (238, 240, 255) if w[i] < 6 else (190, 196, 240)
        im.paste(Image.fromarray(a, "RGBA"))

    # -------------------------------------------------------------------------------------- the strip
    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 50 karts as 50 lamps that go out."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < 0.45 for x in outs.values()) and int(t * 16) % 2 == 0
        fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 2", CREAM), 23, 80); paste(im, ps("PART 1", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, ps(f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(sorted(self.drivers)):
            x = 15 + i * 6; hit = 0 <= t - outs.get(pid, 1e9) < 0.45 and int(t * 16) % 2 == 0
            fill(im, x, 95, 5, 7, WHITE if hit else (84, 14, 28) if self.out(pid, t) else self.col(pid))
            if self.out(pid, t) and not hit:
                for d in range(3):
                    fill(im, x + 1 + d, 97 + d, 1, 1, RED); fill(im, x + 3 - d, 97 + d, 1, 1, RED)

    def kept(self, ob, fr, karts, props):
        return np.isin(ob, karts) | (np.isin(ob, props) & (fr.depth < 11.0))           # the foot, not the trees behind it

    def card(self, im, t, fr):
        """While he is still collecting, only the last three names, so that the list never hides him; then all five."""
        keep = self.cards
        self.cards = [(a, b, c, rows if b > a or t >= joke else [r for r in rows if r[1] <= t][-3:], line, joke, props) for a, b, c, rows, line, joke, props in keep]
        on = super().card(im, t, fr); self.cards = keep
        return on

    # --------------------------------------------------------------------------------------- moments
    def hook(self, im, t):
        ev = self.ev
        for t0, t1, s, col, y, k in ((0.0, 2.45, "50 PILOTS", GOLD, 114, 4), (ev["one"], 2.45, "1 WINNER", CYAN, 158, 4), (ev["you"], ev["go"] - .02, "IT MIGHT BE", WHITE, 166, 3), (ev["you"] + .35, ev["go"] - .02, "YOU!", GOLD, 200, 6)):
            if t0 <= t < t1:
                q = text_img(s, col, scale=k); q = q if q.width < 316 else fit_text(s, col, 312, styles=(("ps2p", 4), ("ps2p", 3))); paste(im, q, CX, y - int((1 - ease_out((t - t0 + .05) / .10)) * 24), "mt")
        if ev["go"] <= t < ev["go"] + .9:
            paste(im, text_img("GO!", GREEN, scale=7), CX, 120 - int((1 - ease_out((t - ev["go"]) / .10)) * 24), "mt")

    def toy(self):
        """A kart cut out of the reel itself, as he sees it."""
        if self._toy is None:
            fr = self.idx.at(self.ev["toy_frame"]); ob = np.load(fr.base + "_p.npz")["obj"]; m = ob == 1000 + int(self.ev["toy_kart"]); ys, xs = np.nonzero(m); a = np.asarray(fr.img).copy(); a[..., 3] = np.where(m, 255, 0)
            a[..., :3] = np.clip(a[..., :3].astype(int) * 1.25 + 8, 0, 255); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; o = np.zeros((a.shape[0] + 4, a.shape[1] + 4, 4), np.uint8); o[2:-2, 2:-2] = a; k = o[..., 3] > 0; e = k.copy()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    e |= np.roll(np.roll(k, dy, 0), dx, 1)
            o[e & ~k] = (*INK, 255); q = Image.fromarray(o, "RGBA"); s = min(108 / q.width, 84 / q.height); self._toy = q.resize((int(q.width * s), int(q.height * s)), Image.NEAREST) if s < 1 else q
        return self._toy

    def thought(self, im, t, fr):
        """The cloud over his head: a kart, a ribbon round it, a happy child."""
        u = t - self.ev["bubble"]; a = fr.anchors.get("santa")
        if u < 0 or a is None:
            return
        k = min(ease_out(u / .16), 1.0); cx, cy, rx, ry = 165, 172, 148 * k, 56 * k; yy, xx = np.mgrid[0:H, 0:W]; m = np.zeros((H, W), bool); wob = 1.5 * math.sin(5 * t)
        for i in range(13):
            g = 2 * np.pi * i / 13; m |= (xx - cx - rx * .80 * math.cos(g)) ** 2 + (yy - cy - ry * .62 * math.sin(g) - wob * math.sin(3 * g)) ** 2 < (30 * k) ** 2
        m |= ((xx - cx) / max(rx * .88, 1)) ** 2 + ((yy - cy) / max(ry * .85, 1)) ** 2 < 1
        for f, r in ((.30, 10), (.62, 7), (.88, 4)):                                         # smaller and smaller, down to the hat
            bx, by = cx + 26 + (a[0] - cx - 26) * f, cy + 62 + (a[1] - 16 - cy - 62) * f; m |= (xx - bx) ** 2 + (yy - by - wob * f) ** 2 < (r * min(u / .1, 1)) ** 2
        e = m.copy()
        for d in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            e |= np.roll(np.roll(m, d[0], 0), d[1], 1)
        x = np.asarray(im).copy(); x[e, :3] = INK; x[m, :3] = WHITE; x[m & ~np.roll(m, -5, 0), :3] = (200, 206, 240); im.paste(Image.fromarray(x, "RGBA"))
        if u < .16:
            return
        q = self.toy(); hop = int(4 * abs(math.sin(7 * t))); x0, y0 = 100, cy + 40; paste(im, q, x0, y0 - hop, "mb"); g = u - .85
        if g > 0:                                                                            # the ribbon and its bow
            j = int((1 - ease_out(g / .12)) * 30); hh = q.height; fill(im, x0 - 4, y0 - hop - hh + 2, 8, hh - 4, RED); fill(im, x0 - 2, y0 - hop - hh + 2, 2, hh - 4, (255, 130, 130)); by = y0 - hop - hh - 2 - j
            for sg in (-1, 1):
                for i in range(15):
                    h_ = 3 + int(5 * math.sin(math.pi * min(i / 11, 1))) if i < 12 else 2; fill(im, x0 + sg * (i + 2) - (sg < 0), by - h_, 1, 2 * h_, RED); fill(im, x0 + sg * (i + 2) - (sg < 0), by - h_, 1, 2, (255, 130, 130))
            fill(im, x0 - 4, by - 5, 8, 10, (190, 24, 40))
        if u > .60:
            paste(im, ps("TOYS!", RED, 3), 226, 124, "mt")
        if u > 1.10:
            z = int((1 - ease_out((u - 1.1) / .12)) * 20); paste(im, sprite(KID, KID_COL, 3), 248, 205 + z - int(5 * abs(math.sin(9 * t))), "mb")
            for i in range(9):                                                               # a heart
                w_ = (4, 8, 9, 9, 8, 6, 4, 2, 0)[i]; yh = 168 + 2 * i - int(3 * math.sin(6 * t)); fill(im, 190 - w_, yh, 2 * w_, 2, RED)
                if i == 0:
                    fill(im, 189, yh, 2, 2, WHITE)

    def boosted(self, im, t):
        u = t - self.ev["boosts"]
        if not 0 <= u or t >= self.ev["merge"]:
            return
        a = np.asarray(im).copy(); rng = np.random.default_rng(int(t * 20))
        for _ in range(26):
            ang = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(210, 300); L = rng.uniform(40, 120); c = CYAN if rng.random() < .3 else WHITE
            for r in np.arange(r0, r0 + L):
                x, y = int(180 + r * math.cos(ang) * .72), int(300 + r * math.sin(ang) * 1.15)
                if 0 <= x < W and 0 <= y < H:
                    a[y, x, :3] = c
        im.paste(Image.fromarray(a, "RGBA")); d = int((1 - ease_out(u / .10)) * 30); paste(im, text_img("FRIEND", WHITE, scale=4), CX, 112 - d, "mt"); paste(im, text_img("BOOST x2", CYAN, scale=4), CX, 154 - d, "mt")

    def stamp(self, im, t, t0, t1, lines, y=122, col=RED, k=3):
        if t0 <= t < t1:
            j = int((1 - ease_out((t - t0) / .10)) * 14); ims = [ps(s, WHITE, k) for s in lines]; w = max(i.width for i in ims) + 14; h = 12 * k * len(ls) if (ls := lines) else 0; h += 8
            fill(im, CX - w // 2 - 3 - j, y - 3 - j, w + 6 + 2 * j, h + 6 + 2 * j, WHITE); fill(im, CX - w // 2 - j, y - j, w + 2 * j, h + 2 * j, col)
            for i, q in enumerate(ims):
                paste(im, q, CX, y + 6 + 12 * k * i, "mt")

    def send(self, im, t):
        """The moment to pass on."""
        a, b = self.ev["send"]
        if a <= t < b:
            j = int((1 - ease_out((t - a) / .12)) * 60); y = 402 + j; ov.panel(im, 11, y, 308, 82, fill=WHITE, border=INK, alpha=1.0)
            paste(im, ps("SEND THIS TO SOMEONE", INK), 165, y + 9, "mt"); paste(im, ps("WHO ATE", RED, 2), 165, y + 25, "mt"); paste(im, ps("TOO MUCH", RED, 2), 165, y + 50, "mt")
            x, z = 280 + int(3 * math.sin(8 * t)), y + 62 - int(3 * abs(math.sin(8 * t)))                                # a paper plane
            for i in range(20):
                fill(im, x - 6 + i, z - 1 - i // 2, 1, max(1, 14 - i * 14 // 20), CYAN if i % 20 > 4 else (10, 150, 170))

    def eyes(self, im, t):
        """Something in the trees."""
        u = t - self.ev["eyes"]
        if 0 <= u and t < F.SHOT["o_spin"]["t1"]:
            h = 0 if .30 < u < .36 else min(int(u / .025), 7)
            for x in (176, 226):
                for i in range(-9, 10):
                    v = int(h * math.sqrt(max(1 - (i / 10) ** 2, 0)))
                    if v:
                        fill(im, x + i, 164 - v, 1, 2 * v, GOLD if abs(i) < 7 else (240, 122, 30))
                fill(im, x - 1, 164 - h, 3, 2 * h, INK)

    def twinkle(self, im, t, fr):
        u = t - self.ev["gone"]; a = fr.anchors.get("gone")
        if 0 <= u < .5 and a:
            x, y = int(a[0]), int(np.clip(a[1], 116, H - 1)); r = int(44 * math.sin(math.pi * u / .5))
            for i in range(-r, r + 1):
                w = max(1, int(5 * (1 - abs(i) / max(r, 1)) ** 2)); fill(im, x + i, y - w // 2, 1, w, WHITE); fill(im, x - w // 2, y + i, w, 1, WHITE)

    def standing(self, im, t):
        """The timing screen: the 25 still in it on the left, the 25 who are out on the right, and how to be in the next one."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), .80)); rows = F.standing(); n = len(F.LEFT)
        fill(im, 10, 76, 310, 26, CYAN); paste(im, ps("RACE 2", INK, 2), 15, 78); paste(im, ps("AFTER", INK), 314, 78, "rt"); paste(im, ps("PART 1", INK), 314, 89, "rt")
        fill(im, 10, 104, 172, 14, GREEN); paste(im, ps(f"{n} STILL IN", INK), 15, 105); fill(im, 184, 104, 136, 14, RED); paste(im, ps(f"{len(rows) - n} OUT", WHITE), 189, 105)
        for i, (pid, gap) in enumerate(rows):
            j = i % n; k = ease_out((u - .012 * j - (.18 if i >= n else 0)) / .10); y = 120 + 13 * j
            if k <= 0:
                continue
            d = int((1 - k) * 330)
            if i < n:
                x = 10 - d; fill(im, x, y, 172, 12, (54, 44, 16) if i == 0 else NAVY); fill(im, x + 20, y, 4, 12, self.col(pid)); paste(im, ps(str(i + 1), GOLD if i < 3 else (160, 160, 210)), x + 1, y)
                paste(im, fit_text(self.name(pid), GOLD if i == 0 else WHITE, 144, styles=SMALL, outline=None), x + 26, y)
            else:
                x = 184 + d; fill(im, x, y, 136, 12, (52, 16, 30)); fill(im, x, y, 4, 12, self.col(pid)); paste(im, fit_text(self.name(pid), (232, 188, 196), 122, styles=SMALL, outline=None), x + 7, y)
        c = t - self.ev["cta"]
        if c > 0:
            d = int((1 - ease_out(c / .12)) * 60); on = int(t * 3) % 2 == 0; fill(im, 10, 447 + d, 310, 46, INK); fill(im, 12, 449 + d, 306, 42, GOLD if on else CYAN)
            paste(im, ps("COMMENT KART", INK, 2), CX, 451 + d, "mt"); paste(im, ps("AND RACE NEXT", INK), CX, 476 + d, "mt")

    # ------------------------------------------------------------------------------------------ frame
    def frame(self, t):
        ev = self.ev; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy()
        self.night(im, t, fr); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < .08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / .08)
            return im
        if shot == "o_spin":
            self.eyes(im, t)
        if shot == "s_away":
            self.twinkle(im, t, fr)
        if shot == "t_merge" and t >= ev["tank"] and (a := fr.anchors.get(f"kart:{F.DRIVER}")):       # the lower name below, clear of the gun
            fr.anchors = {**fr.anchors, f"kart:{F.DRIVER}": [a[0], F.CFG["low_plate"], *a[2:]]}
        for k, name in enumerate(("r_jaw1", "r_jaw2")):                       # above the head, not over the mouth
            if shot == name and t > ev["bite"][k] + .4 and (a := fr.anchors.get(f"kart:{F.JAWS[k]}")):
                fr.anchors = {**fr.anchors, f"kart:{F.JAWS[k]}": [a[0], a[1] - 46, *a[2:]]}
        if not self.card(im, t, fr):
            boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
            if shot in self.cfg["tags"]:
                self.tags(im, fr, [p for p in self.drivers if p not in star and p not in self.cfg["untagged"] and p != (F.YOU if shot == "g_pov" else -1) and not self.out(p, t)], boxes, self.cfg["tags"][shot])
        self.strip(im, t); self.hook(im, t)
        if shot == "g_pov" and t < ev["go"] + .05:
            self.lamps(im, t)
        if shot == "s_think":
            self.thought(im, t, fr)
        if shot == "t_boost":
            self.boosted(im, t)
        if shot == "o_poop":
            self.send(im, t)
        self.stamp(im, t, ev["tank"], F.SHOT["t_merge"]["t1"], ["TANK MODE!"])
        self.stamp(im, t, ev["trex"], F.SHOT["r_enter"]["t1"], ["T-REX!"], 400, k=5)
        self.stamp(im, t, F.SHOT["g_end"]["t0"], ev["standing"], ["25 LEFT"], 116, GREEN, 4)
        for t0, dur, col in ((ev["go"], .06, (190, 255, 190)), (ev["bang"], .08, WHITE), (ev["boosts"], .14, CYAN), (ev["clank"][0], .05, WHITE), (ev["clank"][1], .06, WHITE), (ev["clank"][2], .10, WHITE), *((x, .05, (255, 220, 150)) for x in ev["fire"]), *((x, .12, WHITE) for x in ev["boom"]),
                             (ev["tree"], .10, WHITE), (ev["dig"], .06, WHITE), (ev["shove"][1], .08, WHITE), (ev["stomp"], .12, WHITE), *((x, .10, WHITE) for x in ev["bite"]), *((x, .04, GOLD) for x in ev["grab"])):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 1 - (t - t0) / dur)
        if not ev["send"][0] <= t < ev["send"][1] and not (shot == "r_enter" and t >= ev["trex"]):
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
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race2_part1") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n)
    print("[race2_part1] wrote", out)


if __name__ == "__main__":
    main()
