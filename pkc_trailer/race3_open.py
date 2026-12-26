"""Compositor of the reel "Race 3: entries open": rendered frames, the screen recordings of the website, graphics, mix.

    .venv/bin/python -I pkc_trailer/race3_open.py --stills 2.7,15.3 out.png     # single moments, from whatever is rendered
    .venv/bin/python -I pkc_trailer/race3_open.py --preview                     # preview.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/race3_open.py --part 0/4                    # the final, in parts (60 fps, no sound)

Plates, chips and the pointer are those of pkc_trailer.race2_open. New: the game, held sideways, with its buttons repeated
large below it (they light up when the filmed lap presses them), and the cards that turn laps into points.
"""
from __future__ import annotations
import argparse
import copy
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race3_open as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import race1 as P1  # noqa: E402
from pkc_trailer import race2_open as R2  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.phone_tour import smooth  # noqa: E402
from pkc_trailer.race1 import fill  # noqa: E402
from pkc_trailer.race1_part2 import encode, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_open")
Z, Y0, YW, GH, GY = 3, R2.Y0, R2.YW, 166, 172             # scale; top of an Instagram page, of a website page; height and top of the game
PINK, GREEN = (255, 95, 178), (47, 203, 90)
KEYS = ((1, "<", 14, 50, CREAM), (2, ">", 70, 50, CREAM), (16, "DRIFT", 134, 66, PINK), (8, "BRAKE", 206, 66, (255, 122, 120)), (4, "GAS", 278, 66, GREEN))


class Phone(R2.Phone):
    """The recordings, and the pointer that taps them."""

    def __init__(self, cfg):
        self.dir, self.ev, self.site = os.path.join(ROOT, cfg["film"]), cfg["events"], cfg["site"]; self.pos, self.log, self.cache = {}, {}, (None, None)
        for p in glob.glob(os.path.join(self.dir, "pos_*.json")):
            with open(p) as f:
                self.pos.update(json.load(f))
        for k in ("lap", "corner", "finish"):
            with open(os.path.join(self.dir, f"log_{k}.json")) as f:
                self.log[k] = json.load(f)
        self.still = {os.path.basename(p)[:-4]: Image.open(p).convert("RGB") for p in glob.glob(os.path.join(self.dir, "*.png"))}
        self.clips = {k: sorted(glob.glob(os.path.join(self.dir, k + "_*.jpg"))) for k in ("home", "pit", "lap", "corner", "finish", "board", "home2", "champ")}
        e, q = self.ev, self.pos; at = lambda k, y: (q[k][0] + 4, q[k][1] + y)                                        # noqa: E731
        g = 360 / 844; best = (q["best"][0] * g + 2, q["best"][1] * g + GY)
        self.scenes = [  # from, to, [(tap, where)], where the pointer comes from and goes to
            (e["phone"], e["phone_out"], [(e["tap_follow"], at("follow", Y0)), (e["tap_field"], at("field", Y0)), (e["tap_post"], at("post", Y0))], (300, 470), (270, 470)),
            (e["web"], e["game"], [(e["tap_play"], at("play", YW)), (e["tap_user"], at("user", YW)), (e["tap_start"], at("start", YW))], (270, 420), (270, 560)),
            (e["line"] + 0.35, e["tap_best"] + 0.10, [(e["tap_best"], best)], (330, 420), best),
            (e["champ"], e["final"], [(e["tap_champ"], at("champ", YW))], (290, 300), (330, 560))]
        self.taps = [t for s in self.scenes for t in s[2]]

    def on(self, t):
        e = self.ev; return e["phone"] <= t < e["row"] or e["champ"] <= t < e["final"]

    def wide(self, t):
        """The recording of the game at t: name, frame number, or None."""
        e = self.ev
        for k, a, b in (("lap", e["game"], e["corner"]), ("corner", e["corner"], e["finish"]), ("finish", e["finish"], e["tap_best"] + 0.10)):
            if a <= t < b:
                return k, t - a
        return None

    def page(self, t):
        e, s = self.ev, self.still
        if t < e["phone_out"]:
            n = min(int((t - e["type"]) / 0.13) + 1, 4) if t >= e["type"] else 0
            k = "c3" if t >= e["reply"] else "c2" if t >= e["tap_post"] + 0.05 else f"t{n}" if t >= e["tap_field"] + 0.04 else "c1" if t >= e["tap_follow"] + 0.04 else "c0"
            return s[k], Y0, False, e["phone"]
        for k, a, b, came in (("home", e["web"], e["tap_play"] + 0.10, e["web"]), ("pit", e["tap_play"] + 0.10, e["game"], 0), ("board", e["board"], e["row"], e["board"]), ("home2", e["champ"], e["tap_champ"] + 0.10, e["champ"]), ("champ", e["tap_champ"] + 0.10, e["final"], 0)):
            if t < b:
                return self.clip(k, t - a), YW, True, came

    def cursor(self, t):
        for a, b, taps, p0, p1 in self.scenes:
            if a <= t < b:
                keys = [(a, p0)] + [x for k, p in taps for x in ((k - 0.09, p), (k + 0.10, p))] + [(taps[-1][0] + 0.8, p1)]
                for (t0, q0), (t1, q1) in zip(keys, keys[1:]):
                    if t0 <= t < t1:
                        k = smooth((t - t0) / (t1 - t0)); return q0[0] + (q1[0] - q0[0]) * k, q0[1] + (q1[1] - q0[1]) * k
                return keys[-1][1]
        return -99, -99

    def draw_cursor(self, im, t, came):
        if self.cursor(t)[0] >= 0:
            super().draw_cursor(im, t, came)

    def zoom(self, t):
        e = self.ev; f = lambda a, b, k: 1 + (k - 1) * smooth((t - a) / (b - a))                                       # noqa: E731
        if e["tap_field"] <= t < e["tap_post"] + 0.05:
            return f(e["tap_field"], e["tap_post"], 1.05), 180, self.pos["field"][1] + Y0
        if e["tap_post"] + 0.05 <= t < e["phone_out"]:
            return f(e["tap_post"], e["phone_out"], 1.05), 180, 200 + Y0
        return 1.0, 0, 0

    def bar(self, im, t):
        e = self.ev; lab = "ENTRIES OPEN" if t < e["phone_out"] else "NEW: DRIVE A LAP" if t < e["board"] else "BEST TIMES" if t < e["row"] else "NEW: CHAMPIONSHIP"
        fill(im, 10, 78, 310, 26, GOLD); paste(im, fit_text(lab, INK, 300, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None), CX, 80, "mt")

    def back(self, pic):
        """Behind the game: the same picture, large, dark and coarse."""
        h = 640; w = int(pic.width * h / pic.height); a = pic.resize((w // 6, h // 6), Image.BILINEAR).crop(((w // 6 - 60) // 2, 0, (w // 6 - 60) // 2 + 60, h // 6))
        return a.point(lambda v: int(v * 0.34)).resize((W * Z, H * Z), Image.NEAREST)

    def keys(self, im, b, y=352):
        for bit, lab, x, w, col in KEYS:
            on = bool(b & bit); d = 3 if on else 0; h = 64 if bit != 4 else 78
            fill(im, x + 4, y + 4, w, h, INK); fill(im, x + d, y + d, w, h, col); fill(im, x + 3 + d, y + 3 + d, w - 6, h - 6, col if on else NAVY); c = INK if on else CREAM
            if bit < 4:
                for k in range(11):                                            # an arrow, column by column
                    q = k if bit == 1 else 10 - k; fill(im, x + 14 + 2 * k + d, y + 32 - 2 * (q + 1) + d, 2, 4 * (q + 1), c)
            else:
                paste(im, ps(lab, c), x + w // 2 + d, y + h // 2 - 6 + d, "mt")

    def game(self, t, captions):
        name, u = self.wide(t); pic = self.clip(name, u); hi = self.back(pic); hi.paste(pic, (0, GY * Z)); over = Image.new("RGBA", (W, H), (0, 0, 0, 0)); e = self.ev
        fill(over, 0, GY - 3, W, 3, CREAM); fill(over, 0, GY + GH, W, 3, CREAM); self.bar(over, t)
        b, boost, _, _ = self.log[name][min(int(u * 60 + 1e-6), len(self.log[name]) - 1)]
        if t < e["line"]:
            self.keys(over, b)
        if name == "corner":
            v = t - F.CFG["tape"]["boost_at"]
            if 0 <= v < 0.65:
                j = int((1 - ease_out(v / 0.10)) * 26); paste(over, text_img("BOOST!", CYAN, scale=5, fnt="ps2p"), CX, GY + 30 - j, "mt")
        captions(over, t); self.draw_cursor(over, t, e["finish"])
        for t0, col in ((e["game"], WHITE), (e["go"], GREEN), (e["corner"], WHITE), (e["finish"], WHITE), (e["line"], GOLD), (F.CFG["tape"]["boost_at"], CYAN)):
            if 0 <= t - t0 < 0.08:
                dither_mix(over, col, 0.8 * (1 - (t - t0) / 0.08))
        over = over.resize(hi.size, Image.NEAREST); hi.paste(over, (0, 0), over); return hi

    def turning(self, t, captions):
        """The page is turned on its side: portrait to landscape."""
        k = smooth((t - self.ev["turn"] - 0.05) / 0.42); pg = self.page(t)[0]; b = 12; card = Image.new("RGBA", (pg.width + 2 * b, pg.height + 2 * b), (*INK, 255)); card.paste(pg, (b, b))
        z = 1 - 0.36 * smooth(k * 1.2); card = card.resize((int(card.width * z), int(card.height * z)), Image.BILINEAR).rotate(90 * k, Image.BICUBIC, expand=True)
        hi = self.back(self.clip("lap", 0)); y = (YW + (GY + GH / 2 - YW - 257) * k + 257) * Z; hi.paste(card, (int(180 * Z - card.width / 2), int(y - card.height / 2)), card)
        over = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.bar(over, t); u = t - self.ev["turn"] - 0.06
        if u > 0:
            j = int((1 - ease_out(u / 0.10)) * 20); paste(over, text_img("TURN", WHITE, scale=4, fnt="ps2p"), CX, 372 - j, "mt"); paste(over, text_img("YOUR PHONE!", GOLD, scale=3, fnt="ps2p"), CX, 416 - j, "mt")
        over = over.resize(hi.size, Image.NEAREST); hi.paste(over, (0, 0), over); return hi

    def frame(self, t, captions):
        e = self.ev
        if self.wide(t):
            return self.game(t, captions)
        if e["turn"] <= t < e["game"]:
            return self.turning(t, captions)
        pg, y0, web, came = self.page(t); u = t - came; slide = int((1 - ease_out(u / 0.14)) * 70) if came else 0
        lo = Image.new("RGBA", (W, H), (*INK, 255)); fill(lo, 0, 0, W, 110, NAVY)
        if web:
            fill(lo, 0, 107, W, 19, (24, 28, 44)); fill(lo, 8, 109, W - 16, 15, (44, 50, 72)); paste(lo, text_img(self.site, WHITE, scale=1, fnt="silkb", outline=None), W // 2, 110, "mt")
        self.bar(lo, t); hi = lo.convert("RGB").resize((W * Z, H * Z), Image.NEAREST); k, fx, fy = self.zoom(t)
        if k > 1:
            a, b = fx - fx / k, (fy - y0) * (1 - 1 / k); pg = pg.resize(pg.size, Image.BICUBIC, box=(a * Z, b * Z, a * Z + pg.width / k, b * Z + pg.height / k))
        hi.paste(pg, (0, (y0 + slide) * Z)); over = Image.new("RGBA", (W, H), (0, 0, 0, 0)); v = t - e["reply"] - 0.12
        if 0 <= v and t < e["phone_out"]:
            j = int((1 - ease_out(v / 0.10)) * 14); fill(over, 14 - j, 370 - j, 302 + 2 * j, 56 + 2 * j, WHITE); fill(over, 17 - j, 373 - j, 296 + 2 * j, 50 + 2 * j, RED)
            paste(over, ps("YOUR KART", WHITE, 2), CX, 376, "mt"); paste(over, ps("IS READY!", GOLD, 2), CX, 399, "mt")
        captions(over, t); self.draw_cursor(over, t, came or e["web"])
        for t0, col in ((e["phone"], WHITE), (e["web"], WHITE), (e["board"], CYAN), (e["champ"], WHITE), (e["tap_post"] + 0.05, CYAN)):
            if 0 <= t - t0 < 0.07:
                dither_mix(over, col, 1 - (t - t0) / 0.07)
        over = over.resize(hi.size, Image.NEAREST); hi.paste(over, (0, 0), over); return hi


class Reel(R2.Reel):
    def __init__(self, cfg, idx):
        cfg = copy.deepcopy(cfg); cfg |= {"pops": [], "stamps": [], "cards": {}, "titles": [], "out_at": {}, "code_example": "PKC-????"}
        P1.Reel.__init__(self, cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.phone = Phone(cfg)

    def caption_windows(self, timing):
        e = self.ev; cuts = sorted([s["t0"] for s in self.cfg["shots"]] + [e[k] for k in ("phone", "phone_out", "turn", "game", "corner", "finish", "board", "champ", "final")] + [self.cfg["duration"]])
        out = [[ln["t"], ln["t1"], ln["caption"].split("|"), ln.get("caption_scale", 2), ln.get("until"), 118 if e["game"] <= ln["t"] < e["board"] else ln.get("y")] for ln in self.cfg["voice"]["lines"] if ln.get("caption")]
        out = sorted(out + [[a, b, x.split("|"), 2, b, None] for a, b, x in self.cfg["captions"]], key=lambda a: a[0])
        for a, b in zip(out, out[1:] + [[1e9]]):
            a[1] = a[4] or min(a[1] + 0.9, b[0], next(c for c in cuts if c > a[0] + 0.12))
        return out

    def draw_captions(self, im, t):
        """Over a page of the website the words stand on a plate: the page has words of its own."""
        if self.phone.on(t) and not self.phone.wide(t):
            for t0, t1, lines, scale, _, y in self.captions:
                if t0 <= t < t1:
                    h = (10 * scale + 1) * len(lines); y = y or 496 - h; fill(im, 24, y - 8, 282, h + 12, INK); fill(im, 24, y - 8, 282, 3, GOLD)
        super().draw_captions(im, t)

    def chip(self, im, t, a="RACE 3", b="ENTRIES OPEN"):
        super().chip(im, t, a, b)

    def stamp(self, im, a, b, u, y=118):
        super().stamp(im, "RACE 3", b, u, y)

    def opening(self, im, t):
        """The phone below, the race above: the same kart in both."""
        t2 = next(ln["t"] for ln in self.cfg["voice"]["lines"] if ln["id"] == "a2"); k = smooth((t - t2 + 0.05) / 0.28); game = self.phone.clip("corner", t + 0.35)
        full = im.convert("RGB")
        if k < 1:                                                          # the race waits in its strip, darker, then opens to the whole screen
            y1 = int(326 + (H - 326) * k); src = int(138 * (1 - k)); back = Image.new("RGB", (W, H), NAVY); strip = full.crop((0, src, W, src + y1))
            back.paste(strip.point(lambda v: int(v * (0.62 + 0.38 * k))), (0, 0)); im.paste(back)
        hi = im.convert("RGB").resize((W * Z, H * Z), Image.NEAREST); w = int(W * (1 - 0.42 * k)); h = int(GH * w / W); x, y = (W - w) // 2 - int(20 * k), int(338 + 70 * k)
        over = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fill(over, x - 3, y - 3, w + 6, h + 6, GOLD if k < 1 else CREAM); fill(over, x, y, w, h, INK); up = over.resize(hi.size, Image.NEAREST); hi.paste(up, (0, 0), up)
        hi.paste(game.resize((w * Z, h * Z), Image.BILINEAR), (x * Z, y * Z)); over = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.chip(over, t)
        if k == 0:
            log = self.phone.log["corner"]; self.phone.keys(over, log[min(int((t + 0.35) * 60), len(log) - 1)][0], 520)
        if t < t2 - 0.03:
            d = 3 * (int(t * 6) % 2); paste(over, text_img("YOU DRIVE", WHITE, scale=3, fnt="ps2p"), CX, 246, "mt"); paste(over, text_img("HERE", GOLD, scale=5, fnt="ps2p"), CX - 22, 282, "mt")
            for q in range(12):
                fill(over, 249 + 2 * q, 293 + d + 2 * q, 54 - 4 * q, 5, INK)
            for q in range(12):
                fill(over, 252 + 2 * q, 295 + d + 2 * q, 48 - 4 * q, 2, GOLD)
        else:
            u = t - t2; j = int((1 - ease_out(u / 0.10)) * 22); paste(over, text_img("AND IT COUNTS", WHITE, scale=2, fnt="ps2p"), CX, 108 - j, "mt"); v = t - self.ev["here"] + 0.12
            if v >= 0:
                j = int((1 - ease_out(v / 0.10)) * 30); paste(over, text_img("HERE!", CYAN, scale=6, fnt="ps2p"), CX, 134 - j, "mt")
        if 0 <= t - self.ev["here"] < 0.08:
            dither_mix(over, CYAN, 0.8 * (1 - (t - self.ev["here"]) / 0.08))
        over = over.resize(hi.size, Image.NEAREST); hi.paste(over, (0, 0), over); return hi

    def points(self, im, t):
        """Who, with which lap, gets how much."""
        ev = self.ev; came = (ev["count0"] - 0.65, ev["count1"] - 0.85, ev["count2"] - 0.25, ev["count3"] - 0.95); i = sum(t >= c for c in came) - 1
        if i < 0:
            return
        pid, lap, n = self.cfg["points"][i]; u, v = t - came[i], t - ev[f"count{i}"]; d = int((1 - ease_out(u / 0.12)) * -200); col = self.col(pid)
        fill(im, 14 + d, 104, 306, 60, INK); fill(im, 17 + d, 107, 300, 54, NAVY); fill(im, 17 + d, 107, 10, 54, col)
        paste(im, ps(self.name(pid), CREAM), 36 + d, 111); paste(im, text_img(lap, RED if n == 0 else WHITE, scale=3 if n == 0 else 3, fnt="ps2p", outline=None), 34 + d, 125)
        if v >= 0:
            j = int((1 - ease_out(v / 0.10)) * 26); c = (RED, CREAM, CYAN, GOLD)[n]
            paste(im, text_img(str(n), c, scale=9, fnt="ps2p"), CX - 62, 172 - j, "mt"); paste(im, text_img("POINT" if n == 1 else "POINTS", c, scale=2, fnt="ps2p"), CX + 42, 210 - j, "mt")
            if n == 3:
                paste(im, text_img("THE MOST", GOLD, scale=2, fnt="ps2p"), CX + 42, 184 - j, "mt")

    def labels(self, im, t, fr):
        """Points over each kart; they climb like steps, so far karts do not hide each other's."""
        for pid, _, n in self.cfg["points"]:
            a = fr.anchors.get(f"kart:{pid}")
            if a is None or a[2] < 0.4:
                continue
            big = a[2] < 16; lab = ps(f"+{n}" if n else "0", INK, 3 if big else 2); w = lab.width + 10; x = int(min(max(a[0], 12 + w / 2), 318 - w / 2)); y = int(a[1] - (50 if big else 38) - 32 * n)
            fill(im, x - w // 2 - 2, y - 2, w + 4, lab.height + 8, INK); fill(im, x - w // 2, y, w, lab.height + 4, self.col(pid) if n else RED); paste(im, lab, x, y + 3, "mt")

    def frame(self, t):
        ev = self.ev
        if self.phone.on(t):
            return self.phone.frame(t, self.draw_captions)
        fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if shot == "r_hook":
            return self.opening(im, t)
        if shot == "o_open" and t >= ev["open"]:
            self.stamp(im, "", "ENTRIES OPEN", t - ev["open"], 92)
        elif shot != "o_final":
            self.chip(im, t, "NEW", "LAPS = POINTS") if shot in ("r_row", "r_launch") else self.chip(im, t)
        if shot == "r_row":
            self.points(im, t)
        if shot == "r_launch":
            self.labels(im, t, fr)
        if shot == "o_code":
            self.ticket(im, t); self.says(im, t, ev["bubble"], ev["boost"] + 0.05, "your-friend", "PKC-??????", 118); u = t - ev["boost"]
            if u >= 0:
                self.boost(im, t)
                if u > 0.12:
                    j = int((1 - ease_out((u - 0.12) / 0.10)) * 14); fill(im, 38 - j, 206 - j, 252 + 2 * j, 40 + 2 * j, INK); fill(im, 41 - j, 209 - j, 246 + 2 * j, 34 + 2 * j, GOLD); paste(im, ps("+2 POINTS", INK, 3), CX, 212, "mt")
        if shot == "o_final":
            self.final(im, t, fr)
            if t >= ev["click9"] + 0.25:
                lab = ps("RACED BEFORE? COMMENT AGAIN", WHITE); fill(im, 22, 200, 286, 20, INK); paste(im, lab, CX, 204, "mt")
        for t0, dur, col in ((self.shot0("o_open"), 0.08, WHITE), (ev["open"], 0.10, CYAN), (ev["row"], 0.08, WHITE), (ev["count3"], 0.08, GOLD), (ev["launch"], 0.08, WHITE), (self.shot0("o_code"), 0.06, WHITE),
                             (ev["boost"], 0.12, CYAN), (ev["final"], 0.10, WHITE), (ev["click9"], 0.10, CYAN)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 0.8 * (1 - (t - t0) / dur))
        self.draw_captions(im, t); return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(); reel = Reel(F.CFG, FrameIndex(os.path.join(OUT, "anim")))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; ims = [i if i.width == W else i.resize((W, H), Image.LANCZOS) for i in ims]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1]); return
    fps = 30 if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps))
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race3_open") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, a.preview, N * k // n, N * (k + 1) // n); print("[race3_open] wrote", out)


if __name__ == "__main__":
    main()
