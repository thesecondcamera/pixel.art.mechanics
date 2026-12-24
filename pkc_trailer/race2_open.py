"""Compositor of the reel "Race 2: entries open": rendered frames + particles + phone pages + graphics + mix.

    .venv/bin/python -I pkc_trailer/race2_open.py --stills 2.7,15.3 out.png     # single moments, from whatever is rendered
    .venv/bin/python -I pkc_trailer/race2_open.py --preview                     # preview.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/race2_open.py --part 0/4                    # the final, in parts (60 fps, no sound)

Plates and captions are those of part 1 (pkc_trailer.race1.Reel), cursor and phone frame those of part 2 (phone_tour).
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
from pkc_anim import race2_open as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer import race1 as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.phone import CURSOR  # noqa: E402
from pkc_trailer.phone_tour import smooth  # noqa: E402
from pkc_trailer.race1 import fill  # noqa: E402
from pkc_trailer.race1_part2 import encode, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race2_open")
Z, Y0, YW = 3, 110, 126                         # scale; top of an Instagram page and of a website page
STEPS = (("COMMENT", 12, 96), ("YOUR PIN", 112, 100), ("GARAGE", 216, 104))


class Phone:
    """What is on the phone at time t, and the cursor that does it."""

    def __init__(self, cfg):
        self.dir, self.ev, self.site = os.path.join(ROOT, cfg["film"]), cfg["events"], cfg["site"]; self.pos = {}
        for p in glob.glob(os.path.join(self.dir, "pos_*.json")):
            with open(p) as f:
                self.pos.update(json.load(f))
        self.still = {os.path.basename(p)[:-4]: Image.open(p).convert("RGB") for p in glob.glob(os.path.join(self.dir, "*.png"))}; self.cache = (None, None)
        self.clips = {k: sorted(glob.glob(os.path.join(self.dir, k + "_*.jpg"))) for k in ("home", "login", "edit", "museum")}
        e, q = self.ev, self.pos; at = lambda k, y: (q[k][0] + 4, q[k][1] + y)                                        # noqa: E731
        self.taps = [(e["tap_follow"], at("follow", Y0)), (e["tap_field"], at("field", Y0)), (e["tap_post"], at("post", Y0)), (e["tap_link"], at("link", Y0)), (e["tap_row"], at("row", Y0)), (e["tap_garage"], at("garage", YW)),
                     (e["tap_user"], at("user", YW)), (e["tap_pin"], at("pin_f", YW)), (e["tap_get"], at("get", YW)), (e["tap_paint"], at("paint", YW)), (e["tap_lines"], at("lines", YW)), (e["tap_chevron"], at("chevron", YW)),
                     (e["tap_lights"], at("lights", YW)), (e["tap_neon"], at("neon", YW)), (e["tap_save"], at("save", YW)), (e["tap_case"], at("case", YW))]

    def on(self, t):
        e = self.ev; return e["phone"] <= t < e["phone_out"] or e["dm"] <= t < e["web_out"] or e["museum"] <= t < e["final"]

    def clip(self, name, u):
        fs = self.clips[name]; p = fs[min(max(int(u * 60 + 1e-6), 0), len(fs) - 1)]
        if self.cache[0] != p:
            self.cache = (p, Image.open(p).convert("RGB"))
        return self.cache[1]

    def page(self, t):
        """-> picture, its top, is it the website, when this scene came up"""
        e, s = self.ev, self.still
        if t < e["phone_out"]:
            n = min(int((t - e["type"]) / 0.13) + 1, 4) if t >= e["type"] else 0
            k = "c3" if t >= e["reply"] else "c2" if t >= e["tap_post"] + 0.05 else f"t{n}" if t >= e["tap_field"] + 0.04 else "c1" if t >= e["tap_follow"] + 0.04 else "c0"
            return s[k], Y0, False, e["phone"]
        if t < e["profile"]:
            return s["d1" if t >= e["dm_msg"] else "d0"], Y0, False, e["dm"]
        if t < e["tap_row"] + 0.10:
            if t < e["tap_link"] + 0.06:
                return s["ig1"], Y0, False, e["profile"]
            k = ease_out((t - e["tap_link"] - 0.06) / 0.18); a = s["ig1"].point(lambda v: int(v * (1 - 0.67 * k))); top = 184 * Z
            a.paste(s["ig2"].crop((0, top, a.width, a.height)), (0, a.height - int((a.height - top) * k))); return a, Y0, False, e["profile"]
        if t < e["tap_garage"] + 0.10:
            return self.clip("home", t - e["tap_row"] - 0.10), YW, True, e["tap_row"] + 0.10
        if t < e["tap_get"] + 0.05:
            return self.clip("login", t - e["tap_garage"] - 0.10), YW, True, e["tap_garage"] + 0.10
        if t < e["web_out"]:
            return self.clip("edit", t - e["tap_get"] - 0.05), YW, True, 0
        return self.clip("museum", t - e["museum"]), YW, True, e["museum"]

    def cursor(self, t):
        e = self.ev; keys = [(e["phone"], (330, 560))]
        for a, p in self.taps:
            if a == e["tap_link"]:
                keys += [(e["phone_out"], (300, 470)), (e["dm"], (330, 540)), (e["dm_msg"] + 0.30, (330, 520)), (e["dm_msg"] + 0.75, (self.pos["pin"][0] + 6, self.pos["pin"][1] + Y0 + 8)), (e["profile"] + 0.05, (self.pos["pin"][0] + 6, self.pos["pin"][1] + Y0 + 8))]
            if a == e["tap_case"]:
                keys += [(e["museum"], (70, 380)), (e["museum"] + 0.10, (70, 380))]
            keys += [(a - 0.09, p), (a + 0.10, p)]
        keys += [(e["tap_case"] + 0.25, self.taps[-1][1]), (e["tap_case"] + 0.95, (292, 470))]
        for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
            if t0 <= t < t1:
                k = smooth((t - t0) / (t1 - t0)); return p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
        return keys[-1][1]

    def zoom(self, t):
        """A slow push towards what matters: scale and its fixed point, low-res px of the screen."""
        e = self.ev; f = lambda a, b, k: 1 + (k - 1) * smooth((t - a) / (b - a))                                       # noqa: E731
        if e["tap_field"] <= t < e["tap_post"] + 0.05:
            return f(e["tap_field"], e["tap_post"], 1.05), 180, self.pos["field"][1] + Y0
        if e["tap_post"] + 0.05 <= t < e["phone_out"]:
            return f(e["tap_post"], e["phone_out"], 1.05), 180, 200 + Y0
        if e["dm"] <= t < e["profile"]:
            return f(e["dm_msg"], e["profile"], 1.14), 40, self.pos["pin"][1] + Y0
        return 1.0, 0, 0

    def draw_cursor(self, im, t, came):
        k, fx, fy = self.zoom(t); go = lambda p: (fx + (p[0] - fx) * k, fy + (p[1] - fy) * k)                          # noqa: E731
        x, y = (int(round(v)) for v in go(self.cursor(t))); held = any(-0.03 <= t - k < 0.09 for k, _ in self.taps); a = np.asarray(im).copy(); yy, xx = np.mgrid[0:H, 0:W]
        for k_, p in self.taps:
            u = t - k_; p = go(p)
            if 0 <= u < 0.30 and k_ >= came - 0.01:
                d = np.hypot(xx - p[0], yy - p[1]); a[np.abs(d - 5 - 75 * u) < 3.0 * (1 - u / 0.30) + 0.5] = (*CYAN, 255)
        for r, row in enumerate(CURSOR):
            for c, v in enumerate(row):
                if v != ".":
                    q, w = y + 2 * r + held, x + 2 * c + held
                    a[max(q, 0):q + 2, max(w, 0):w + 2] = (*(INK if v == "X" else CYAN if held else WHITE), 255)
        im.paste(Image.fromarray(a, "RGBA"))

    def bar(self, im, t):
        e = self.ev
        if t >= e["museum"]:
            fill(im, 10, 78, 310, 26, GOLD); paste(im, ps("PRIZE MUSEUM", INK, 2), CX, 80, "mt"); return
        done = (e["tap_post"], e["dm_msg"] + 0.7, e["tap_save"])
        for i, (lab, x, w) in enumerate(STEPS):
            ok = t >= done[i]; now = not ok and (i == 0 or t >= done[i - 1]); c = GOLD if now else CYAN if ok else (70, 70, 110)
            fill(im, x, 78, w, 26, c); fill(im, x + 20, 80, w - 22, 22, NAVY); paste(im, ps(str(i + 1), INK), x + 10, 85, "mt")
            paste(im, fit_text(lab, CREAM if now or ok else (130, 130, 170), w - 24, styles=(("ps2p", 1), ("silkb", 1)), outline=None), x + 20 + (w - 22) // 2, 85, "mt")

    def frame(self, t, captions):
        e = self.ev; pg, y0, web, came = self.page(t); u = t - came; slide = int((1 - ease_out(u / 0.14)) * 70) if came else 0
        lo = Image.new("RGBA", (W, H), (*INK, 255)); fill(lo, 0, 0, W, 110, NAVY)
        if web:
            fill(lo, 0, 107, W, 19, (24, 28, 44)); fill(lo, 8, 109, W - 16, 15, (44, 50, 72)); paste(lo, text_img(self.site, WHITE, scale=1, fnt="silkb", outline=None), W // 2, 110, "mt")
        self.bar(lo, t); hi = lo.convert("RGB").resize((W * Z, H * Z), Image.NEAREST); k, fx, fy = self.zoom(t)
        if k > 1:
            a, b = fx - fx / k, (fy - y0) * (1 - 1 / k); pg = pg.resize(pg.size, Image.BICUBIC, box=(a * Z, b * Z, a * Z + pg.width / k, b * Z + pg.height / k))
        hi.paste(pg, (0, (y0 + slide) * Z)); over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        v = t - e["dm_msg"] - 0.70
        if v > 0 and t < e["profile"]:                                       # look here: four corners round the PIN
            x, y, w, h = self.pos["pin"]; x, y = int(fx + (x - w / 2 - fx) * k), int(fy + (y - h / 2 + Y0 - fy) * k); w, h = int(130 * k), int(h * k); g = int(10 * (1 - ease_out(v / 0.18))) + (int(v * 5) % 2) * 2 + 4
            for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                X, Y = (x - g, x + w + g)[sx], (y - g, y + h + g)[sy]; fill(over, X - (14 if sx else 0), Y - (3 if sy else 0), 14, 3, GOLD); fill(over, X - (3 if sx else 0), Y - (14 if sy else 0), 3, 14, GOLD)
        v = t - e["reply"] - 0.12
        if 0 <= v and t < e["phone_out"]:
            j = int((1 - ease_out(v / 0.10)) * 14); fill(over, 14 - j, 432 - j, 302 + 2 * j, 56 + 2 * j, WHITE); fill(over, 17 - j, 435 - j, 296 + 2 * j, 50 + 2 * j, RED)
            paste(over, ps("KART #004", WHITE, 2), CX, 438, "mt"); paste(over, ps("IS YOURS!", GOLD, 2), CX, 461, "mt")
        v = t - e["tap_case"] - 1.0
        if 0 <= v and t < e["final"]:                                                    # what goes in the empty case
            j = int((1 - ease_out(v / 0.12)) * 16); fill(over, 95 - j, 284 - j, 174 + 2 * j, 34 + 2 * j, INK); fill(over, 98 - j, 287 - j, 168 + 2 * j, 28 + 2 * j, GOLD)
            q = 98 + int(v * 260) % 420
            for d in range(28):
                if 98 <= q - d // 2 < 254:
                    fill(over, q - d // 2, 287 + d, 12, 1, (255, 240, 170))
            paste(over, ps("YOUR-NAME", (74, 40, 20), 2), 182, 291, "mt")
        captions(over, t); self.draw_cursor(over, t, came or e["tap_get"] + 0.05)
        for t0, col in ((e["phone"], WHITE), (e["dm"], WHITE), (e["museum"], WHITE), (e["tap_post"] + 0.05, CYAN), (e["tap_save"], CYAN)):
            if 0 <= t - t0 < 0.07:
                dither_mix(over, col, 1 - (t - t0) / 0.07)
        over = over.resize(hi.size, Image.NEAREST); hi.paste(over, (0, 0), over); return hi


class Reel(P1.Reel):
    def __init__(self, cfg, idx):
        cfg = copy.deepcopy(cfg); cfg |= {"pops": [], "stamps": [], "cards": {}, "titles": [], "out_at": {}, "code_example": "PKC-????"}
        super().__init__(cfg, idx); self.fx = FX(self.ev, F.plan, F.particles); self.phone = Phone(cfg)
        self.r1 = P1.Reel(P1.F.CFG, FrameIndex(os.path.join(ROOT, "renders/race1/anim")), None)                       # race 1, for what happened there

    def nod(self, t):
        """-> (since when, word, race 1's shot and time, seconds since the last cut) or None"""
        n = self.cfg["nods"]
        if not n[0][0] <= t < self.shot0("o_open"):
            return None
        t0, word, *cuts = [x for x in n if x[0] <= t][-1]; u = t - t0
        for shot, a, b in cuts:
            if u < b - a or shot is cuts[-1][0] and [shot, a, b] == cuts[-1]:
                return t0, word, shot, min(a + u, b - 0.5 / 60), u
            u -= b - a

    def shot0(self, name):
        return next(s["t0"] for s in self.cfg["shots"] if s["name"] == name)

    def weird(self, im_t):
        """One of race 1's moments under its name."""
        t0, word, shot, x, cut = self.nod(im_t); r1 = self.r1; fr = r1.idx.at(x); im = fr.img.copy(); r1.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if shot == "r1_ufo":
            r1.cone(im, x, fr)
        self.chip(im, im_t, "RACE 1", "THIS HAPPENED"); u = im_t - t0; k = ease_out(u / 0.09); j = int((1 - k) * 26); ls = word.split("|"); n = max(map(len, ls)); sc = 4 if n <= 9 else 3; h = 12 * sc
        for i, w in enumerate(ls):
            paste(im, fit_text(w, (GOLD, CYAN)[(i + len(ls)) % 2] if len(ls) > 1 else GOLD, 306, styles=[("ps2p", q) for q in (sc, 3, 2)]), CX, 106 + i * h - j, "mt")
        if cut < 0.06:
            dither_mix(im, WHITE, 0.7 * (1 - cut / 0.06))
        return im

    def caption_windows(self, timing):
        cuts = sorted([s["t0"] for s in self.cfg["shots"]] + [self.ev[k] for k in ("phone", "phone_out", "dm", "web_out", "museum", "final")] + [self.cfg["duration"]])
        out = [[ln.get("caption_from", ln["t"]), ln["t1"], ln["caption"].split("|"), ln.get("caption_scale", 2), ln.get("until"), ln.get("y")] for ln in self.cfg["voice"]["lines"] if ln.get("caption")]
        out = sorted(out + [[a, b, x.split("|"), 2, b, None] for a, b, x in self.cfg["captions"]], key=lambda a: a[0])
        for a, b in zip(out, out[1:] + [[1e9]]):
            if a[4]:
                a[1] = a[4]; continue
            a[1] = min(a[1] + 0.9, b[0], next(c for c in cuts if c > a[0] + 0.01))
        return out

    def draw_captions(self, im, t):
        for t0, t1, lines, scale, _, y in self.captions:
            if t0 <= t < t1:
                step = 10 * scale + 1; y = y or 496 - step * len(lines)
                for i, s in enumerate(lines):
                    on = t0 + max(t1 - 0.9 - t0, 0) * 0.9 * i / len(lines)                  # each line pops as it is said
                    if t >= on:
                        paste(im, fit_text(s, GOLD if i == len(lines) - 1 else WHITE, 306, styles=[("ps2p", k) for k in range(scale, 1, -1)] + [("ps2p", 1)]), CX, y + i * step + int((1 - ease_out((t - on) / 0.10)) * 7), "mt")
                return

    def chip(self, im, t, a="RACE 2", b="ENTRIES OPEN"):
        """Which reel this is, always there: race 2, entries open."""
        fill(im, 10, 78, 310, 18, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 16, 84, 6, 6, RED)
        paste(im, ps(a, GOLD), 28, 81); paste(im, ps(b, CYAN), 314, 81, "rt")

    def stamp(self, im, a, b, u, y=118):
        k = ease_out(u / 0.10); j = int((1 - k) * 16)
        fill(im, 26 - j, y - j, 278 + 2 * j, 92 + 2 * j, WHITE); fill(im, 29 - j, y + 3 - j, 272 + 2 * j, 86 + 2 * j, RED)
        paste(im, text_img(a, WHITE, scale=4, fnt="ps2p", outline=None), CX, y + 7, "mt"); paste(im, ps(b, GOLD, 2), CX, y + 57, "mt")

    def hook(self, im, t):
        """The first words, there from frame 0."""
        t2 = next(ln["t"] for ln in self.cfg["voice"]["lines"] if ln["id"] == "n2")
        if t < t2 - 0.06:
            j = int(3 * max(0.0, 1 - (t % 0.349) / 0.10))                                                    # a nudge on every beat
            paste(im, text_img("THE", WHITE, scale=2, fnt="ps2p"), CX, 104, "mt"); paste(im, text_img("WEIRDEST", GOLD, scale=4, fnt="ps2p"), CX, 124 - j, "mt"); paste(im, text_img("RACE", CYAN, scale=4, fnt="ps2p"), CX, 168 - j, "mt"); paste(im, text_img("IN THE WORLD", WHITE, scale=2, fnt="ps2p"), CX, 213, "mt")
        else:
            paste(im, text_img("BUT YOU WILL", WHITE, scale=2, fnt="ps2p"), CX, 112, "mt"); u = t - t2 - 0.52
            if u >= 0:
                j = int((1 - ease_out(u / 0.10)) * 26); paste(im, text_img("LOVE IT!", (255, 95, 178), scale=4, fnt="ps2p"), CX, 136 - j, "mt")

    def ticket(self, im, t):
        """The code, on paper; never a readable one."""
        u = t - self.ev["ticket"]
        if 0 <= u and t < self.ev["bubble"] - 0.05:
            d = int((1 - ease_out(u / 0.14)) * 70); y = 118 - d
            fill(im, 42, y - 2, 246, 66, INK); fill(im, 44, y, 242, 62, GOLD); fill(im, 48, y + 4, 234, 54, CREAM)
            for k in range(6):
                fill(im, 40, y + 5 + 10 * k, 6, 5, INK); fill(im, 284, y + 5 + 10 * k, 6, 5, INK)
            paste(im, ps("FRIEND CODE", (120, 90, 40)), CX, y + 9, "mt"); paste(im, ps("PKC-??????", INK, 2), CX, y + 27, "mt")

    def says(self, im, t, t0, t1, who, txt, y, note=None):
        """Somebody's comment, typed."""
        u = t - t0
        if u < 0 or t >= t1:
            return
        y += int((1 - ease_out(u / 0.14)) * 40); ov.panel(im, 14, y, 304, 52, fill=WHITE, border=INK, alpha=1.0); fill(im, 20, y + 9, 34, 34, CYAN); ov.icon(im, "helmet", 27, y + 16, NAVY, 3)
        paste(im, ps(who, (50, 50, 85)), 62, y + 6); paste(im, ps(txt[:int(u / 0.05) + 1], NAVY, 2), 61, y + 21)
        if note:
            paste(im, ps(note, WHITE), CX, y + 58, "mt")

    def frame(self, t):
        ev = self.ev
        if self.phone.on(t):
            return self.phone.frame(t, self.draw_captions)
        if self.nod(t):
            return self.weird(t)
        fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        self.heroes(im, t, fr)
        if shot not in ("o_open", "o_final") or t < ev["open"]:
            self.chip(im, t)
        if t < self.cfg["nods"][0][0]:
            self.hook(im, t)
        if shot == "o_open" and t >= ev["open"]:
            self.stamp(im, "RACE 2", "ENTRIES OPEN", t - ev["open"], 92)
        if shot == "o_code":
            self.ticket(im, t); self.says(im, t, ev["bubble"], ev["boost"] + 0.05, "your-friend", "PKC-??????", 118)
            if t >= ev["boost"]:
                self.boost(im, t)
        if shot == "o_again":
            if t < ev["bubble2"] - 0.1 and "sitter" in fr.anchors:
                a = fr.anchors["sitter"]; lab = ps("RACED IN RACE 1", CREAM, 2); w = lab.width + 12; x = int(min(max(a[0], 14 + w / 2), 318 - w / 2)); y = int(a[1]) - 44
                fill(im, x - w // 2 - 1, y - 1, w + 2, 32, INK); fill(im, x - w // 2, y, w, 30, (139, 60, 255)); fill(im, x - w // 2 + 2, y + 2, w - 4, 26, NAVY); paste(im, lab, x, y + 5, "mt")
            self.says(im, t, ev["bubble2"], ev["kart2_land"] + 0.10, "your-rival", "KART", 112)
        if shot == "o_final":
            self.final(im, t, fr)
        for t0, dur, col in ((self.shot0("o_drift"), 0.06, WHITE), (self.shot0("o_leap"), 0.06, WHITE), (ev["touch"], 0.07, WHITE), (self.shot0("o_open"), 0.08, WHITE), (ev["open"], 0.10, CYAN), (ev["kart_land"], 0.08, WHITE), (ev["web_out"], 0.10, WHITE),
                             (ev["boost"], 0.12, CYAN), (ev["kart2_land"], 0.08, WHITE), (ev["final"], 0.10, WHITE), (ev["click9"], 0.10, CYAN)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 0.8 * (1 - (t - t0) / dur))
        self.draw_captions(im, t); return im

    def final(self, im, t, fr):
        """One box is free; the word that fills it."""
        ev = self.ev; a = fr.anchors.get("slot")
        if t < ev["click9"]:
            self.stamp(im, "RACE 2", "ENTRIES OPEN", t - ev["final"], 92)
        else:
            u = t - ev["click9"]; k = ease_out(u / 0.12); j = int((1 - k) * 14); blink = int(u * 3) % 2 == 0 or u < 0.8
            fill(im, 22 - j, 92 - j, 286 + 2 * j, 104 + 2 * j, INK); fill(im, 25 - j, 95 - j, 280 + 2 * j, 98 + 2 * j, WHITE if blink else CYAN)
            paste(im, ps("COMMENT", NAVY, 2), CX, 101, "mt"); paste(im, text_img("KART", RED if blink else NAVY, scale=5, fnt="ps2p", outline=None), CX, 127, "mt")
        if a and t > ev["final"] + 0.9 and t < ev["look"]:
            lab = ps("YOUR SPOT", INK, 2); x, y = int(min(max(a[0] + 6, 94), 236)), int(a[1]) + 34 + int(t * 4) % 2 * 3
            fill(im, x - 82, y, 164, 30, INK); fill(im, x - 79, y + 3, 158, 24, CYAN); paste(im, lab, x, y + 4, "mt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)")
    ap.add_argument("--frames", default="anim", help="folder of the rendered frames under renders/race2_open")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(); reel = Reel(F.CFG, FrameIndex(os.path.join(OUT, a.frames)))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; ims = [i if i.width == W else i.resize((W, H), Image.LANCZOS) for i in ims]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1]); return
    fps = 30 if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps))
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race2_open") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, a.preview, N * k // n, N * (k + 1) // n); print("[race2_open] wrote", out)


if __name__ == "__main__":
    main()
