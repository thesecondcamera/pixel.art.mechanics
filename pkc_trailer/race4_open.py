"""Compositor of the reel "Race 4: entries open": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race4_open.py --preview 6     # 10 pictures a second, from whatever is rendered
    .venv/bin/python -I pkc_trailer/race4_open.py --part 0/4      # the final, in parts (60 fps, no sound)
    ... --stills 2.7,15.3 out.png                                 # a contact sheet of single moments
    ... --cover out.png                                           # the still for the cover, 1080x1920

New here: the board of the driving game that scrolls down to its maker, the clock of the lap, the map with the shortcut, the
comment field, the names of who has already won.
"""
from __future__ import annotations
import argparse
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race4_open as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import race1 as P1  # noqa: E402
from pkc_trailer import race2_part1 as R1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.race1 import encode, fill  # noqa: E402
from pkc_trailer.race2_part1 import SMALL, ps  # noqa: E402

OUT = os.path.join(ROOT, "renders/race4_open")
ORANGE, GREY, FIRE = (255, 122, 60), (150, 152, 190), ((255, 90, 30), (255, 178, 46), (255, 246, 200))
BIGTXT = (("ps2p", 3), ("ps2p", 2), ("silkb", 2), ("ps2p", 1))
clock = lambda ms: f"{ms // 60000}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"                                    # noqa: E731
RH, TOP, ROWS = 25, 128, 9                                 # the board: height of a row, first row, rows in sight


def star_img(s, col=GOLD, edge=(150, 84, 0)):
    """A pixel star s pixels wide."""
    y, x = np.mgrid[0:s, 0:s] + .5; x, y = (x - s / 2) / (s / 2), (y - s / 2 - .04 * s) / (s / 2); a = np.arctan2(x, -y); r = np.hypot(x, y); k = np.abs((a / (2 * np.pi / 5)) % 1 - .5) * 2; edge_r = 1.0 * .5 / (.5 * k + (1 - k) * 1.0); m = r < edge_r
    out = np.zeros((s, s, 4), np.uint8); out[m] = (*col, 255); out[m & (r > edge_r * .80)] = (*edge, 255); return Image.fromarray(out, "RGBA")


class Reel(R1.Reel):
    def __init__(self, cfg, idx):
        self.cfg, self.idx, self.ev, self.drivers = cfg, idx, cfg["events"], cfg["drivers"]; self.fx = FX(self.ev, F.plan, F.particles); self.T = {ln["id"]: ln["t"] for ln in cfg["voice"]["lines"]}; self.end = {ln["id"]: ln["t1"] for ln in cfg["voice"]["lines"]}
        self.rows = [(i + 1, n, ms) for i, (n, ms) in enumerate(cfg["times"])]; self.me = next(i for i, r in enumerate(self.rows) if r[1] == self.drivers[F.DEV][0]); self.gold = {self.drivers[k][0] for k in cfg["winners"].values()}
        self.track = F.LAP; self.map = self.make_map()

    # ------------------------------------------------------------------------------------ the board
    def row(self, im, y, pos, name, time, me=False, hot=False, x0=14, x1=316, lo=0, hi=999):
        if y + RH <= lo or y >= hi:
            return
        q = Image.new("RGBA", (x1 - x0, RH - 2), (*(RED if me else NAVY), 255)); fg = WHITE if me else GOLD if name in self.gold else CREAM
        paste(q, ps(str(pos), WHITE if me else GOLD if pos <= 3 else GREY), 24, 6, "rt"); paste(q, fit_text(name, fg, 172, styles=SMALL, outline=None), 32, 6); paste(q, ps(time, WHITE if me else CREAM), x1 - x0 - 5, 6, "rt")
        if hot:
            q = Image.fromarray(np.dstack([np.clip(np.asarray(q)[..., :3].astype(int) + 70, 0, 255).astype(np.uint8), np.asarray(q)[..., 3]]), "RGBA")
        a, b = max(0, lo - y), min(RH - 2, hi - y)
        if b > a:
            q = q.crop((0, a, q.width, b)); im.paste(q, (x0, y + a), q)

    def board(self, im, t):
        """Down the board of race 3, from the fastest to the one who made it."""
        ev = self.ev; a = ev["board"]
        if not a <= t < F.SHOT["p_pass"]["t1"]:
            return
        u = t - a; k = ease_out(u / .16); dy = int((1 - k) * -330); n = len(self.rows); last = n - ROWS; x = np.clip((t - ev["scroll"]) / (ev["bottom"] - ev["scroll"]), 0, 1); s = .55 * min(max(t - a - .3, 0), ev["scroll"] - a - .3); s0 = .55 * (ev["scroll"] - a - .3); s = s0 + (last - s0) * (x * x * (3 - 2 * x)) if t >= ev["scroll"] else s
        there = t >= ev["bottom"]; j = int(round(3 * np.sin(70 * t))) if ev["bottom"] <= t < ev["bottom"] + .35 else 0; y0 = TOP + dy; h = ROWS * RH
        fill(im, 8, y0 - 48, 314, h + 54, INK); fill(im, 10, y0 - 46, 310, 24, CYAN); paste(im, ps("BEST LAPS", INK, 2), 16, y0 - 44); paste(im, ps("RACE 3", INK), 314, y0 - 39, "rt"); paste(im, ps("ALL OF YOU", GREY), 16, y0 - 16); paste(im, ps("LAP", GREY), 311, y0 - 16, "rt")
        for i, (p, name, ms) in enumerate(self.rows):
            y = y0 + int(round((i - s) * RH)); me = i == self.me
            if y0 - RH < y < y0 + h:
                self.row(im, y + 1, p, name, clock(ms), me, me and there and int(t * 8) % 2 == 0, 14 + (j if me else 0), 316 + (j if me else 0), y0, y0 + h)
        if there:                                                                          # the fact, big
            z = ease_out((t - ev["bottom"]) / .10); s_ = f"P{self.me + 1} OF {n}"; q = text_img(s_, RED if int(t * 7) % 2 else WHITE, scale=4 if z > .9 else 5); paste(im, q, CX, 382, "mt")

    # ------------------------------------------------------------------------------------ the lap
    def make_map(self):
        """The circuit, seen from above, and the lap of the maker on it."""
        c = F.track_frame(np.arange(0, F.LAP, 12.0))[0][:, :2]; lo, hi = c.min(0), c.max(0); k = 138 / (hi[0] - lo[0]); to = lambda p: np.stack([(p[:, 0] - lo[0]) * k + 10, (hi[1] - p[:, 1]) * k + 10], 1)                      # noqa: E731
        return to(c), to

    def lap(self, im, t):
        ev = self.ev; go, l_ = ev["go"], ev["line"]
        if not go <= t < F.SHOT["z_fin"]["t1"]:
            return
        ms = int(round(min(t - go, 2.0) * 1000)); done = t >= l_; q = text_img(clock(ms), GOLD if done and int(t * 8) % 2 else WHITE, scale=4); fill(im, 26, 82, 278, 44, INK); fill(im, 28, 84, 274, 40, (150, 40, 214) if done else NAVY); paste(im, q, CX, 87, "mt")
        if not done and not F.SHOT["a_air"]["t0"] <= t < F.SHOT["z_fin"]["t0"]:                                                                       # the map: the road, and the way it goes
            pts, to = self.map; w, h = 158, int(pts[:, 1].max()) + 12; x0, y0 = 14, 134; fill(im, x0 - 2, y0 - 2, w + 4, h + 4, WHITE); fill(im, x0, y0, w, h, INK)
            for (x, y) in np.concatenate([a + (b - a) * np.linspace(0, 1, 4)[:, None] for a, b in zip(pts, np.roll(pts, -1, 0))]):
                fill(im, x0 + int(x), y0 + int(y), 2, 2, GREY)
            m = to(F.lap_xyz(np.linspace(go, t, 60))[0][:, :2])
            for i, (x, y) in enumerate(m):
                fill(im, x0 + int(x) - 1, y0 + int(y) - 1, 3, 3, FIRE[(i + int(t * 20)) % 2])
            fill(im, x0 + int(m[-1][0]) - 2, y0 + int(m[-1][1]) - 2, 5, 5, FIRE[2])
        elif done:
            u = t - l_ - .16
            if u > 0:                                                                      # the board again, with another first row
                y = 134 - int((1 - ease_out(u / .12)) * 60); fill(im, 8, y, 314, 4 + 3 * RH, INK); self.row(im, y + 3, 1, self.drivers[F.DEV][0], "0:02.000", True, int(t * 8) % 2 == 0)
                for i in (0, 1):
                    self.row(im, y + 3 + RH * (i + 1), i + 2, self.rows[i][1], clock(self.rows[i][2]))

    # ------------------------------------------------------------------------------------ race 4
    def entries(self, im, y, u, k=1.0):
        j = int((1 - ease_out(u / .10)) * 16); fill(im, 26 - j, y - j, 278 + 2 * j, 92 + 2 * j, WHITE); fill(im, 29 - j, y + 3 - j, 272 + 2 * j, 86 + 2 * j, RED)
        paste(im, text_img("RACE 4", WHITE, scale=4, fnt="ps2p", outline=None), CX, y + 7, "mt"); paste(im, ps("ENTRIES OPEN", GOLD, 2), CX, y + 57, "mt")

    def comment(self, im, t):
        """The comment, typed and sent."""
        ev = self.ev; a = ev["field"]
        if not a <= t < F.SHOT["o_drop"]["t1"]:
            return
        d = int((1 - ease_out((t - a) / .14)) * 90); y = 92 - d; n = int(np.clip((t - ev["type"]) / .12 + 1, 0, 4)) if t >= ev["type"] else 0; sent = t >= ev["post"]; fill(im, 10, y, 310, 62, INK); fill(im, 12, y + 2, 306, 58, CREAM if not sent else WHITE); fill(im, 20, y + 13, 36, 36, F.garage.ENTRIES["kart101"]["hex"] and (255, 95, 178)); paste(im, ps("Y", INK, 2), 38, y + 20, "mt")
        paste(im, ps("YOUR-NAME", (96, 92, 130)), 66, y + 8); txt = "KART"[:n]
        if txt:
            paste(im, ps(txt, INK, 3), 66, y + 22)
        elif not sent:
            paste(im, ps("ADD A COMMENT...", (170, 166, 190)), 66, y + 31)
        if not sent and int(t * 4) % 2 == 0:
            fill(im, 66 + 24 * n + 1, y + 24, 3, 26, INK)
        hot = ev["post"] - .10 <= t < ev["post"] + .10; fill(im, 238, y + 21, 70, 28, INK); fill(im, 240, y + 23, 66, 24, GOLD if hot else (47, 203, 90) if sent else CYAN); paste(im, ps("SENT" if sent else "POST", INK), 273, y + 29, "mt")

    def hall(self, im, t):
        """The three who have it already, one after the other."""
        a = self.ev["hall"]; b = F.SHOT["g_star"]["t1"]
        if a <= t < b:
            paste(im, ps("ONLY 3 HAVE IT", WHITE, 2), CX, 88, "mt")
            for i, (race, k) in enumerate(self.cfg["winners"].items()):
                u = t - a - .16 * i
                if u > 0:
                    d = int((1 - ease_out(u / .12)) * 330) * (1 if i % 2 else -1); y = 114 + 32 * i; fill(im, 24 + d, y, 282, 29, GOLD); fill(im, 26 + d, y + 2, 278, 25, INK); s = star_img(23); im.paste(s, (30 + d, y + 3), s); paste(im, ps(str(race), (36, 18, 4)), 42 + d, y + 8, "mt")
                    q = fit_text(self.drivers[k][0], GOLD, 236, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None); paste(im, q, 62 + d, y + 14 - q.height // 2)

    def label(self, im, t, fr):
        """The name over the viewer's kart: white, then gold."""
        shot = self.idx.shot_of(fr)
        if shot not in ("g_name", "o_drop") or (shot == "o_drop" and t < self.ev["kart_land"] + .15) or t >= F.SHOT["g_name"]["t1"]:
            return
        g = t - self.ev["gold"]; a = fr.anchors.get(f"kart:{F.WON if g >= 0 else F.YOU}")
        if a:
            col = GOLD if g >= 0 else WHITE; k = 3 if 0 <= g < .10 else 2; q = ps("YOUR-NAME", col if not 0 <= g < .06 else WHITE, k); y = int(np.clip(a[1] - 34, 160, 400)); x = int(np.clip(a[0], 100, 230)); w = q.width + 14; fill(im, x - w // 2 - 2, y - 2, w + 4, q.height + 12, col); fill(im, x - w // 2, y, w, q.height + 8, INK); paste(im, q, x, y + 4, "mt")

    # ------------------------------------------------------------------------------------ words
    def captions(self, im, t):
        L = [x for x in self.cfg["voice"]["lines"] if x.get("caption")]
        for i, x in enumerate(L):
            if x["t"] <= t < min(x["t1"] + .30, L[i + 1]["t"] if i + 1 < len(L) else 1e9, x.get("until", 1e9)):
                big = x["id"][0] == "b"; lines = x["caption"].split("|"); y = x.get("y", 452 if len(lines) == 2 else 466)
                if big and "y" not in x:                                                                    # the sentence that hangs: one large line
                    y = 440 - 17 * (len(lines) - 1)
                for k, s in enumerate(lines):
                    a = x["t"] + (x.get("second", .5 * (x["t1"] - x["t"])) if k else 0)
                    if t >= a:
                        j = int((1 - ease_out((t - a) / .10)) * (18 if big else 8)); hot = x["id"] in ("b4", "b5"); paste(im, fit_text(s, FIRE[int(t * 14) % 2] if hot else GOLD if k == len(lines) - 1 else WHITE, 312, styles=(("ps2p", 4), *BIGTXT) if big else BIGTXT[1:]), CX, y + (36 if big else 22) * k - j, "mt")
                return

    def frame(self, t):
        ev, S = self.ev, F.SHOT; fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy(); self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth); st = lambda a, b, s, col=RED, k=4, y=116: self.stamp(im, t, a, b, s, y, col, k)                      # noqa: E731
        if shot == "e_enough":                                  # the word shakes with the voice
            u = max(t - ev["scream"], 0); j = int(round(4 * np.exp(-u / .5) * np.sin(80 * t))); q = fit_text("ENOUGH!", WHITE if int(t * 14) % 2 and u < .5 else RED, 330, styles=(("ps2p", 6), ("ps2p", 5), ("ps2p", 4)), outline=INK); paste(im, q, CX + 14 + j, 392 + (j // 2), "mt")
        self.board(im, t)
        if shot == "a_air" and "me" in fr.anchors:                                           # so small from up there: an arrow says who it is
            x, y = fr.anchors["me"][:2]; q = ps("ME", INK, 2); x, y = int(np.clip(x, 30, W - 30)), int(np.clip(y, 250, H - 40)); fill(im, x - 23, y - 44, 46, 26, INK); fill(im, x - 21, y - 42, 42, 22, CYAN); paste(im, q, x, y - 39, "mt")
            for k in range(7):
                fill(im, x - 7 + k, y - 18 + k, 15 - 2 * k, 1, CYAN)
        self.lap(im, t); st(ev["line"] + .55, S["z_fin"]["t1"], ["TOTALLY", "LEGAL"], (30, 150, 70), 3, 400)
        if ev["open"] <= t < S["o_open"]["t1"]:
            self.entries(im, 96, t - ev["open"])
        self.comment(im, t); st(ev["kart_land"], ev["kart_land"] + 1.25, ["YOUR KART!"], (40, 70, 210), 3, 176)
        self.label(im, t, fr); st(ev["star"], ev["hall"] - .06, ["WIN RACE 4"], (206, 144, 20), 3, 100); self.hall(im, t)
        if shot == "y_end" and t >= self.T["e2"] - .05:
            fill(im, 8, 92, 314, 4 + RH, INK); self.row(im, 95, 1, self.drivers[F.DEV][0], "0:02.000", True, int(t * 6) % 2 == 0)
        for t0, dur, col in ((ev["slam"], .07, WHITE), (ev["clang"], .07, WHITE), *((x, .06, WHITE) for x in ev["jets"]), (ev["ignite"], .10, ORANGE), (ev["go"], .10, WHITE), (ev["line"], .12, GOLD), (ev["open"], .07, WHITE), (ev["kart_land"], .06, CYAN), (ev["gold"], .10, GOLD), (ev["star"], .08, GOLD), (ev["blast"], .06, ORANGE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, (1 - (t - t0) / dur) * .6)
        self.captions(im, t); return im

    def cover(self, t):
        fr = self.idx.at(t); im = fr.img.copy(); self.fx.draw(im, self.idx.shot_of(fr), fr.meta["t"], fr.meta, fr.depth); o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.entries(o, 96, 9.0); b = o.getbbox(); o = o.crop(b); im.paste(o, ((W - o.width) // 2, 96), o); return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--preview", type=int, default=0, metavar="N"); ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG")); ap.add_argument("--cover", nargs=2, metavar=("TIME", "PNG")); ap.add_argument("--part", default="0/1"); ap.add_argument("--anim", default=os.path.join(OUT, "anim")); ap.add_argument("--out", default=None); a = ap.parse_args(); reel = Reel(F.CFG, FrameIndex(a.anim))
    if a.cover:
        reel.cover(float(a.cover[0])).convert("RGB").resize((W * 3, H * 3), Image.NEAREST).save(a.cover[1]); return
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]; c = min(6, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1]); return
    fps = 60 // a.preview if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps)); out = a.out or os.path.join(OUT, ("preview" if a.preview else "race4_open") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, bool(a.preview), N * k // n, N * (k + 1) // n, crf=20); print("[race4_open] wrote", out)


if __name__ == "__main__":
    main()
