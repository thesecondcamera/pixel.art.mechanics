"""Compositor of the reel "Race 1, part 1": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race1.py --preview    # renders/race1/anim_preview -> preview.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/race1.py              # renders/race1/anim -> race1_part1.mp4 (60 fps)
    ... --stills 2.7,15.3 out.png                         # a contact sheet of single moments

What this reel adds to the look of pkc_trailer.formation: the driver's name is the biggest thing on screen
(`heroes` in config/race1.yaml: a large plate that follows the kart and turns red when it is out), elimination cards
that name everybody who went in one go, and the strip of 32 karts that empties while you watch.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race1 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer.animatic import H, SCALE, W, dither_mix  # noqa: E402
from pkc_trailer.compose import AnimFrame, FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, GREY, INK, LAV, NAVY, RED, WHITE, ease_out, hex_rgb, paste, text_img  # noqa: E402

OUT = os.path.join(ROOT, "renders/race1")
BIG = (("ps2p", 2), ("silkb", 2), ("ps2p", 1))


def fill(im, x, y, w, h, col):
    im.paste((*col, 255), (max(int(x), 0), max(int(y), 0), max(min(int(x + w), W), 0), max(min(int(y + h), H), 0)))


def cross(s=2, col=RED, edge=WHITE):
    """The red X of the eliminated, 9x9 pixels times s."""
    a = np.zeros((11, 11), bool)
    for i in range(9):
        for d in (0, 1):
            a[1 + i, 1 + min(i + d, 8)] = a[1 + i, 1 + max(8 - i - d, 0)] = True
    o = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            o |= np.roll(np.roll(a, dy, 0), dx, 1)
    x = np.zeros((11, 11, 4), np.uint8); x[o] = (*edge, 255); x[a] = (*col, 255)
    return Image.fromarray(x, "RGBA").resize((11 * s, 11 * s), Image.NEAREST)


class RetimedIndex(FrameIndex):
    """The frames of the second cut: output frame -> (shot, position), or the nearest position rendered."""

    def __init__(self, root, edit):
        self.root, self.edit, self._cache, self.have = root, edit, {}, {}
        for n in {n for n, _ in edit}:
            self.have[n] = np.array(sorted(int(p[1:6]) for p in os.listdir(os.path.join(root, n)) if p.endswith("_px.png")))

    def at(self, t, fps=60):
        n, x = self.edit[min(int(round(t * fps)), len(self.edit) - 1)]
        h = self.have[n]; k = (n, int(h[np.abs(h - x).argmin()]))
        if k not in self._cache:
            self._cache.clear(); self._cache[k] = AnimFrame(os.path.join(self.root, n, f"f{k[1]:05d}"))
        return self._cache[k]


class Reel:
    def __init__(self, cfg, idx, timing=None):
        self.cfg, self.ev, self.idx = cfg, cfg["events"], idx
        self.pal, self.drivers = cfg["palette_hex"], cfg["drivers"]
        self.fx = FX(self.ev, F.plan, F.particles)
        self.captions = self.caption_windows(timing)
        self.cards = []                                        # from, frozen until, to, [(kart, its row's moment)], joke, its moment, props
        for k, c in cfg["cards"].items():
            a, b = self.ev[k]; n = len(c["karts"])
            self.cards.append((a, b, c.get("to", b + c["stay"]), list(zip(c["karts"], c.get("rows", [a + 0.07 * i for i in range(n)]))), c["line"],
                               c.get("joke", a + 0.07 * n), c.get("props", [])))
        self.cards += [(s["t0"], s["t0"], s["t1"], [(s["kart"], s["t0"])], s["line"], s["t0"] + 0.07, []) for s in cfg["stamps"]]

    def name(self, pid):
        return self.drivers[pid][0].upper()

    def plate(self, pid, color, room, **kw):
        """The name as large as it goes: one that only fits small is broken at an underscore into two large lines."""
        nm = self.name(pid); im = fit_text(nm, color, room, styles=BIG, **kw)
        cuts = [i for i, c in enumerate(nm) if c in "_." and 2 < i < len(nm) - 3]
        if im.height > 12 or not cuts:
            return im
        i = min(cuts, key=lambda i: max(i, len(nm) - i))
        a, b = (fit_text(x, color, room, styles=BIG, **kw) for x in (nm[:i], nm[i:]))
        both = Image.new("RGBA", (max(a.width, b.width), a.height + b.height - 4)); both.alpha_composite(a); both.alpha_composite(b, (0, a.height - 4))
        return both

    def col(self, pid):
        return hex_rgb(self.pal[self.drivers[pid][1]]) if self.drivers[pid][1] != "black" else LAV

    def out(self, pid, t):
        return t >= self.cfg["out_at"].get(pid, 1e9)

    # ------------------------------------------------------------------------------------ captions
    def caption_windows(self, timing):
        ends = {p["id"]: p["t1"] for p in (timing or {}).get("lines", [])}
        out = []
        for ln in self.cfg["voice"]["lines"]:
            if ln.get("caption"):
                out.append([ln.get("caption_from", ln["t"]), ends.get(ln["id"], ln["t"] + 0.9), ln["caption"].split("|"), ln.get("caption_scale", 2)])
        out += [[p["t0"], p["t1"], [p["text"]], 3] for p in self.cfg["pops"]]
        out.sort(key=lambda a: a[0])
        for a, b in zip(out, out[1:]):
            a[1] = min(a[1] + 0.35, b[0])
        for a in out:                                          # nothing hangs over a cut into silence
            if a[0] < self.ev["boom"] < a[1]:
                a[1] = self.ev["boom"]
        return out

    def draw_captions(self, im, t):
        for t0, t1, lines, scale in self.captions:
            if t0 <= t < t1:
                n = sum(len(x) for x in lines); acc = 0; step = 10 * scale + 1
                y = 474 - step * len(lines)
                for i, s in enumerate(lines):
                    on = t0 + max(t1 - 0.35 - t0, 0) * 0.80 * acc / n        # each line pops as it is said
                    acc += len(s)
                    if t >= on:
                        k = ease_out((t - on) / 0.10)
                        img = fit_text(s, GOLD if i == len(lines) - 1 else WHITE, 300, styles=[("ps2p", k_) for k_ in range(scale, 1, -1)] + [("silkb", 2), ("ps2p", 1)])
                        paste(im, img, CX, y + i * step + int((1 - k) * 7), "mt")
                return

    # -------------------------------------------------------------------------------------- names
    def heroes(self, im, t, fr):
        """Big plates: the name above its kart, stacked upwards when two would touch, red with an X once it is out."""
        boxes = []
        for h in self.cfg["heroes"]:
            if not h["t0"] <= t < h["t1"]:
                continue
            for pid in h["karts"]:
                a = fr.anchors.get(f"kart:{pid}")
                if a is None or a[2] < 0.4 or not (-90 <= a[0] < W + 90) or not (-60 <= a[1] < H - 60):
                    continue
                dead = self.out(pid, t)
                k = ease_out((t - max(h["t0"], self.cfg["out_at"][pid] if dead else 0)) / 0.12)
                lab = self.plate(pid, WHITE if dead else CREAM, 296 - (22 if dead else 0), outline=None)
                w, hh = lab.width + 10 + (22 if dead else 0), lab.height + 6
                x = min(max(a[0], ov.SAFE["left"] + w / 2), ov.SAFE["right"] - w / 2)
                y = min(max(a[1] - 10, 112 + hh), 430)
                y0 = y
                for b in sorted(boxes, key=lambda b: -b[3]):
                    if not (x + w / 2 < b[0] or x - w / 2 > b[2] or y < b[1] or y - hh > b[3]):
                        y = b[1] - 3
                if y - hh < 108:                                # no room above: below instead
                    y = max(b[3] for b in boxes) + hh + 3 if boxes else 108 + hh
                boxes.append((x - w / 2, y - hh, x + w / 2, y))
                c = self.col(pid); X = int(x - w / 2); Y = int(y - hh - (1 - k) * 8)
                if y0 - y > 4 and abs(a[0] - x) < w / 2 + 40:                             # a leader down to the kart
                    lx = min(max(int(a[0]), X + 4), X + int(w) - 6)
                    fill(im, lx - 1, y, 4, max(a[1] - y - 2, 0), INK); fill(im, lx, y, 2, max(a[1] - y - 3, 0), c)
                fill(im, X - 1, Y - 1, w + 4, hh + 4, INK)
                fill(im, X, Y, w, hh, c)
                fill(im, X + 2, Y + 2, w - 4, hh - 4, RED if dead else NAVY)
                if dead:
                    paste(im, cross(2, WHITE, INK), X + 4, Y + (hh - 22) // 2)
                paste(im, lab, X + 5 + (22 if dead else 0), Y + 3)
        return boxes

    def tags(self, im, fr, pids, boxes=(), max_depth=14.0):
        """Everybody else in the shot: the same full username, small."""
        boxes = list(boxes)
        for a, pid in sorted(((fr.anchors[f"kart:{p}"], p) for p in pids if f"kart:{p}" in fr.anchors), key=lambda q: q[0][2]):
            if not (0.6 < a[2] < max_depth) or not (-10 <= a[0] < W + 10) or not (100 < a[1] < 440):
                continue
            lab = text_img(self.name(pid), CREAM, fnt="ps2p", outline=None)
            w, h = lab.width + 6, 14
            x = min(max(a[0], ov.SAFE["left"] + w / 2), ov.SAFE["right"] - w / 2); y = max(a[1] - 4, 124)
            if any(not (x + w / 2 < b[0] or x - w / 2 > b[2] or y < b[1] or y - h > b[3]) for b in boxes):
                continue
            boxes.append((x - w / 2, y - h, x + w / 2, y))
            ov.panel(im, int(x - w / 2), int(y - h), w, h, border=self.col(pid), alpha=1.0, shadow=False)
            paste(im, lab, x, y - h + 1, "mt")

    # ------------------------------------------------------------------------------------ the strip
    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 32 karts as 32 lamps that go out."""
        outs = self.cfg["out_at"]; n = len(self.drivers) - sum(t >= x for x in outs.values())
        recent = [x for x in outs.values() if 0 <= t - x < 0.45]
        fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, text_img("RACE 1", CREAM, fnt="ps2p", outline=None), 23, 80)
        paste(im, text_img("PART 1", GOLD, fnt="ps2p", outline=None), 78, 80)
        hot = recent and int(t * 16) % 2 == 0
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        paste(im, text_img(f"{n} LEFT", WHITE if hot else CYAN, fnt="ps2p", outline=None), 316, 80, "rt")
        for i, pid in enumerate(sorted(self.drivers)):
            x = 14 + i * 9 + i // 2 * 1 - i // 4
            if self.out(pid, t):
                hit = t - outs[pid] < 0.45 and int(t * 16) % 2 == 0
                fill(im, x, 95, 8, 7, WHITE if hit else (70, 14, 26))
                if not hit:
                    for d in range(5):
                        fill(im, x + 1 + d, 96 + d, 2, 1, RED); fill(im, x + 5 - d, 96 + d, 2, 1, RED)
            else:
                fill(im, x, 95, 8, 7, self.col(pid))

    # ------------------------------------------------------------------------------- freeze cards
    def kept(self, ob, fr, karts, props):
        """The pixels of a freeze card that keep their colours."""
        return np.isin(ob, karts + props)

    def card(self, im, t, fr):
        for a, frozen_to, b, rows, line, joke, props in self.cards:
            if not a <= t < b:
                continue
            if t < frozen_to:                                     # everything but the stars goes flat navy
                m = self.kept(np.load(fr.base + "_p.npz")["obj"], fr, [1000 + p for p, _ in rows], props)
                x = np.asarray(im).copy()
                lum = x[..., :3].astype(int) @ np.array([3, 6, 1]) // 10
                duo = np.where(lum[..., None] > 150, np.array([52, 48, 108]), np.where(lum[..., None] > 85, np.array([30, 30, 76]), np.array(NAVY)))
                ys, xs = np.nonzero(m)
                if len(ys):
                    yy, xx = np.mgrid[0:H, 0:W]
                    ray = np.floor((np.arctan2(yy - ys.mean(), xx - xs.mean()) + math.floor(t * 12) * 0.09) / (2 * np.pi / 22)) % 2 == 0
                    duo = np.where(ray[..., None], np.minimum(duo + 16, 255), duo)
                    o = np.zeros_like(m)
                    for dy in range(-2, 3):
                        for dx in range(-2, 3):
                            o |= np.roll(np.roll(m, dy, 0), dx, 1)
                    duo = np.where((o & ~m)[..., None], 255, duo)
                x[..., :3] = np.where(m[..., None], x[..., :3], duo)
                im.paste(Image.fromarray(x.astype(np.uint8), "RGBA"))
            y = 110
            for pid, on in rows:                                  # one row per victim: X, name
                ui = t - on
                if ui < 0:
                    break
                dx = int((1 - ease_out(ui / 0.09)) * -160)
                nm = self.plate(pid, WHITE, 276); rh = max(30, nm.height + 6)
                fill(im, 0, y, nm.width + 40 + dx, rh, NAVY); fill(im, 0, y + rh - 2, nm.width + 40 + dx, 2, self.col(pid))
                paste(im, cross(2), 11 + dx, y + rh // 2 - 12)
                paste(im, nm, 36 + dx, y + (rh - nm.height) // 2)
                y += rh + 2
            if t > joke:
                ln = fit_text(line, INK, 300, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1)), outline=None)
                ov.panel(im, 11, y + 2, ln.width + 9, ln.height + 6, fill=GOLD, border=INK, alpha=1.0)
                paste(im, ln, 16, y + 4)
            return True
        return False

    # ---------------------------------------------------------------------------------- small parts
    def titles(self, im, t):
        for c in self.cfg["titles"]:
            if not c["t0"] <= t < c["t1"]:
                continue
            u = t - c["t0"]; k = ease_out(u / 0.10); ls = c["text"].split("|")
            if c.get("stamp"):                                     # slammed on like a rubber stamp
                ims = [text_img(s, WHITE, scale=3, fnt="ps2p", outline=None) for s in ls]
                w = max(i.width for i in ims) + 14; h = 36 * len(ls) + 8; j = int((1 - k) * 14)
                fill(im, CX - w // 2 - 3 - j, 122 - j, w + 6 + 2 * j, h + 6 + 2 * j, WHITE); fill(im, CX - w // 2 - j, 125 - j, w + 2 * j, h + 2 * j, RED)
                for i, q in enumerate(ims):
                    paste(im, q, CX, 131 + 36 * i, "mt")
            else:
                for i, s in enumerate(ls):
                    paste(im, text_img(s, (GOLD, CYAN)[i % 2], scale=4), CX, 118 + 46 * i - int((1 - k) * 24), "mt")

    def bubble(self, im, t, t0, y, sub=None, who="your-friend", code=None):
        """The comment that does it: somebody else writes the driver's code. The code itself is never fully readable."""
        u = t - t0
        if u < 0:
            return
        code = code or self.cfg["code_example"]; typed = code[:int(u / 0.035) + 1]
        x, w, h = 24, 288, 46; yy = y + int((1 - ease_out(u / 0.14)) * 40)
        ov.panel(im, x, yy, w, h, fill=WHITE, border=INK, alpha=1.0)
        fill(im, x + 6, yy + 7, 32, 32, CYAN); ov.icon(im, "helmet", x + 12, yy + 13, NAVY, 3)
        paste(im, text_img(who, (50, 50, 85), fnt="ps2p", outline=None), x + 46, yy + 5)
        paste(im, text_img(typed, NAVY, scale=2, fnt="ps2p", outline=None), x + 44, yy + 18)
        if sub:
            paste(im, text_img(sub, GOLD, fnt="ps2p"), CX, yy + h + 4, "mt")

    def boost(self, im, t):
        u = t - self.ev["boost"]
        if u < 0:
            return
        a = np.asarray(im).copy(); rng = np.random.default_rng(int(t * 20))
        for _ in range(26):                                        # speed lines from the edges
            ang = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(210, 300); L = rng.uniform(40, 120); c = CYAN if rng.random() < 0.3 else WHITE
            for r in np.arange(r0, r0 + L):
                x, y = int(180 + r * math.cos(ang) * 0.72), int(300 + r * math.sin(ang) * 1.15)
                if 0 <= x < W and 0 <= y < H:
                    a[y, x, :3] = c
        im.paste(Image.fromarray(a, "RGBA"))
        k = ease_out(u / 0.10); d = int((1 - k) * 30)
        paste(im, text_img("FRIEND", WHITE, scale=4), CX, 112 - d, "mt"); paste(im, text_img("BOOST!", CYAN, scale=4), CX, 154 - d, "mt")

    def cone(self, im, t, fr):
        """The saucer's tractor beam, down to the tarmac, behind the kart it is taking."""
        a, g, k = fr.anchors.get("ufo"), fr.anchors.get("ground"), fr.anchors.get("kart:16")
        if a is None or g is None or not self.ev["lift"] - 0.30 <= t < self.ev["sucked"] + 0.12:
            return
        s = ease_out((t - self.ev["lift"] + 0.30) / 0.2)
        yy, xx = np.mgrid[0:H, 0:W]; top, bot = a[1] + 6, g[1] + 4
        v = (yy - top) / max(bot - top, 1); half = (16 + 46 * v) * s; mid = a[0] + (g[0] - a[0]) * v
        d = np.abs(xx - mid); inside = (v >= 0) & (v <= 1) & (d < half)
        behind = fr.depth > (k[2] if k else a[2]) - 0.7
        ring = ((yy + int(t * 120)) % 22) < 3
        th = ov.BAYER4[yy % 4, xx % 4]
        m = inside & behind & (th < np.where(ring, 0.85, 0.40)); x = np.asarray(im).copy()
        x[m, :3] = (120, 250, 245); x[inside & behind & (d < half * 0.35) & (th < 0.35), :3] = (235, 255, 250)
        im.paste(Image.fromarray(x, "RGBA"))

    def twinkle(self, im, t, fr):
        u = t - self.ev["gone"]; a = fr.anchors.get("star")
        if 0 <= u < 0.55:
            x, y = (int(a[0]), int(a[1])) if a and 0 < a[0] < W and 0 < a[1] < H else (180, 300)
            r = int(46 * math.sin(math.pi * min(u / 0.5, 1)))
            for i in range(-r, r + 1):
                w = max(1, int(5 * (1 - abs(i) / max(r, 1)) ** 2))
                fill(im, x + i, y - w // 2, 1, w, WHITE); fill(im, x - w // 2, y + i, w, 1, WHITE)

    def left_list(self, im, t):
        """The fifteen survivors, by name: worth a pause and a screenshot."""
        u = t - self.ev["list_in"]
        if u < 0 or t >= self.ev["cta_code"]:
            return
        fill(im, 10, 109, 310, 26, CYAN)
        paste(im, text_img(f"{len(F.LEFT)} KARTS LEFT", INK, scale=2, fnt="ps2p", outline=None), CX, 111, "mt")
        for i, pid in enumerate(F.LEFT):
            if u < 0.035 * i:
                break
            x, y = 10 + 155 * (i % 2), 137 + 15 * (i // 2)
            fill(im, x, y, 154, 14, NAVY); fill(im, x, y, 4, 14, self.col(pid))
            nm = fit_text(self.name(pid), CREAM, 146, styles=(("ps2p", 1), ("silkb", 1), ("silk", 1)), outline=None)
            paste(im, nm, x + 6, y + 1)

    def cta(self, im, t):
        """What to do with a code, at the top: the pack and what chases it stay in sight."""
        u = t - self.ev["cta_code"]
        if u < 0 or t >= self.ev["list_out"]:
            return
        boost = t >= self.ev["cta_boost"]; y = 109 - int((1 - ease_out(u / 0.15)) * 60)
        ov.panel(im, 10, y, 310, 116 if boost else 80, fill=NAVY, border=GOLD, alpha=1.0)
        paste(im, text_img("COMMENT A CODE", GOLD, scale=2, fnt="ps2p"), CX, y + 5, "mt")
        self.bubble(im, t, self.ev["cta_code"], y + 29)
        if boost:
            on = int(t * 4) % 2 == 0
            fill(im, 14, y + 81, 302, 31, CYAN if on else INK)
            paste(im, text_img("BOOST IN PART 2", INK if on else CYAN, scale=2, fnt="ps2p", outline=None), CX, y + 85, "mt")

    def finale(self, im, t):
        u = t - self.ev["stamp"]
        if u < 0:
            return
        k = ease_out(u / 0.10); j = int((1 - k) * 40)
        fill(im, 0, 116 - j // 4, W, 92, INK); fill(im, 0, 118 - j // 4, W, 2, GOLD); fill(im, 0, 204 - j // 4, W, 2, GOLD)
        paste(im, text_img("TO BE", WHITE, scale=3), CX, 124 - j, "mt"); paste(im, text_img("CONTINUED", GOLD, scale=4), CX, 158 - j, "mt")
        if u > 0.30:
            fill(im, 28, 440, 282, 38, CYAN)
            paste(im, text_img("RACE 1 PART 2", INK, scale=2, fnt="ps2p", outline=None), CX, 447, "mt")

    def standing(self, im, t):
        """The last picture: a timing screen with all 32, who is still racing on top, who is out below."""
        u = t - self.ev["standing"][0]
        im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), 0.72))
        fill(im, 10, 78, 310, 30, CYAN); paste(im, text_img("STANDINGS", INK, scale=2, fnt="ps2p", outline=None), 16, 82)
        paste(im, text_img("RACE 1", INK, fnt="ps2p", outline=None), 314, 82, "rt"); paste(im, text_img("AFTER PART 1", INK, fnt="ps2p", outline=None), 314, 94, "rt")
        rows = F.standing(); n = len(F.LEFT)
        for i, (pid, gap) in enumerate(rows[:n]):
            k = ease_out((u - 0.015 * i) / 0.10)
            if k <= 0:
                break
            x, y = 10 - int((1 - k) * 330), 110 + 17 * i; first = i == 0
            fill(im, x, y, 310, 16, (54, 44, 16) if first else NAVY); fill(im, x, y, 26, 16, GOLD if first else CREAM); fill(im, x + 28, y, 5, 16, self.col(pid))
            paste(im, text_img(str(i + 1), INK, fnt="ps2p", outline=None), x + 14, y + 2, "mt")
            paste(im, fit_text(self.name(pid), GOLD if first else WHITE, 190, styles=(("ps2p", 1), ("silkb", 1)), outline=None), x + 37, y + 2)
            paste(im, text_img("LEADER" if first else f"+{gap:.3f}", GOLD if first else LAV, fnt="ps2p", outline=None), x + 307, y + 2, "rt")
        y0 = 110 + 17 * n + 3
        if u > 0.25:
            fill(im, 10, y0, 310, 14, RED); paste(im, text_img(f"OUT  {len(rows) - n} KARTS", WHITE, fnt="ps2p", outline=None), 16, y0 + 1)
        for j, (pid, _) in enumerate(rows[n:]):
            if u < 0.28 + 0.012 * j:
                break
            x, y = 10 + 150 * (j // 9), y0 + 16 + 12 * (j % 9); w = 160 if j >= 9 else 148
            fill(im, x, y, w, 11, (44, 16, 30)); fill(im, x + 20, y, 3, 11, self.col(pid))
            paste(im, text_img(str(n + 1 + j), (255, 120, 120), fnt="ps2p", outline=None), x + 1, y - 1)
            paste(im, fit_text(self.name(pid), (214, 200, 214), w - 25, styles=(("ps2p", 1), ("silkb", 1), ("silk", 1)), outline=None), x + 25, y - 1)

    # --------------------------------------------------------------------------------------- frame
    def frame(self, t):
        ev = self.ev
        fr = self.idx.at(t); shot = self.idx.shot_of(fr)
        im = fr.img.copy()
        if shot == "r1_ufo":
            self.cone(im, t, fr)
        self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if shot == "r1_boost":
            self.boost(im, t)
        if shot == "r1_ramp":
            self.twinkle(im, t, fr)
        if "standing" in ev and t >= ev["standing"][0] - 1e-6:
            self.standing(im, t)
            if t - ev["standing"][0] < 0.08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"][0]) / 0.08)
            return im
        held = self.card(im, t, fr)
        if not held:
            boxes = self.heroes(im, t, fr)
            star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
            if shot in self.cfg["tags"] if "tags" in self.cfg else shot not in ("r1_sit", "r1_final", "r1_dive") or (shot == "r1_dive" and 0.98 <= t < ev["boom"]) or (shot == "r1_final" and ev["cta_code"] <= t < ev["stamp"]):
                self.tags(im, fr, [p for p in self.drivers if p not in star and not self.out(p, t)], boxes, 16.0)
        self.strip(im, t)
        self.titles(im, t)
        if shot == "r1_go" and t < ev["go"] + 0.05:
            self.lamps(im, t)
        if shot == "r1_boost":
            fr_ = self.cfg.get("boost_friend", {})
            self.bubble(im, t, ev["code_pop"], 420, "A FRIEND COMMENTED THE CODE", fr_.get("username", "your-friend"), fr_.get("code"))
        if shot == "r1_final":
            self.left_list(im, t); self.cta(im, t); self.finale(im, t)
        for t0, dur, col in ((ev["boom"], 0.12, WHITE), (ev["go"], 0.06, (190, 255, 190)), (ev["strike"], 0.10, WHITE), (ev["through"], 0.06, CYAN), (ev["crash"], 0.12, WHITE),
                             (ev["hit1"], 0.05, WHITE), (ev["hit2"], 0.07, WHITE), (ev["clang"], 0.10, WHITE), (ev["flat1"], 0.05, WHITE), (ev["flat2"], 0.05, WHITE), (ev["flat3"], 0.07, WHITE),
                             (ev["boost"], 0.14, CYAN), (ev["sucked"], 0.08, (200, 255, 250)), (ev["chomp"], 0.08, WHITE), (ev["stamp"], 0.08, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 1 - (t - t0) / dur)
        self.draw_captions(im, t)
        return im

    def lamps(self, im, t):
        """The five start lights, below the strip."""
        for i, on in enumerate(self.ev["lights"]):
            x = 54 + i * 46
            ov.panel(im, x, 118, 38, 38, fill=INK, border=GREY, alpha=1.0)
            a = np.asarray(im).copy(); yy, xx = np.mgrid[0:H, 0:W]
            lit = on <= t < self.ev["go"]
            a[(xx - x - 19) ** 2 + (yy - 137) ** 2 <= 180, :3] = RED if lit else (52, 20, 30)
            if lit:
                a[(xx - x - 15) ** 2 + (yy - 132) ** 2 <= 9, :3] = (255, 170, 150)
            im.paste(Image.fromarray(a, "RGBA"))


def encode(reel, out, audio, fps, preview, a=None, b=None, crf=18):
    dur = reel.cfg["duration"]; n0, n1 = 0 if a is None else a, int(round(dur * fps)) if b is None else b
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}"]
    cmd += ["-vf", f"scale={W * SCALE}:{H * SCALE}:flags=neighbor", "-c:v", "libx264", "-preset", "medium", "-crf", "24" if preview else str(crf),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n0, n1):
        p.stdin.write(reel.frame(i / fps).convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed ({p.returncode})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--audio", default=os.path.join(OUT, "audio/mix.wav"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--clear", action="store_true", help="the slower second cut (pkc_anim.race1_clear)")
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)")
    ap.add_argument("--frames", default=None, help="rendered frames directory")
    a = ap.parse_args()
    if a.clear:
        from pkc_anim import race1_clear as C
        cfg, timing = C.build_cfg(); reel = Reel(cfg, RetimedIndex(a.frames or os.path.join(OUT, "anim_clear"), C.EDIT), {"lines": timing})
    else:
        tj = os.path.join(OUT, "audio/timing.json")
        timing = json.load(open(tj)) if os.path.exists(tj) else None
        reel = Reel(F.CFG, FrameIndex(a.frames or os.path.join(OUT, "anim_preview" if a.preview or a.stills else "anim")), timing)
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]
        c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 30 if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(reel.cfg["duration"] * fps))
    out = a.out or os.path.join(OUT, "preview.mp4" if a.preview else "race1_part1_clear.mp4" if a.clear else "race1_part1.mp4")
    audio = os.path.join(OUT, "audio_clear/mix.wav") if a.clear else a.audio
    encode(reel, out, audio if n == 1 else None, fps, a.preview, N * k // n, N * (k + 1) // n)
    print("[race1] wrote", out)


if __name__ == "__main__":
    main()
