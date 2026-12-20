"""Animatic: the storyboard stills cut on the music, with every 2D overlay, muxed with the trailer mix.

    .venv/bin/python -I pkc_trailer/animatic.py              # renders/trailer/animatic.mp4
    PKC_FPS=60 PKC_STILLS=1 .venv/bin/python -I pkc_trailer/animatic.py   # + PNG per shot change

Stills only (no animation yet). It fixes the timing, the shot order, the graphics layout and the
sync of voice, music and picture before anything expensive is rendered. Cuts, pixel-exact camera
shake, flashes and every overlay are driven by config/trailer.yaml (`shots`, `events`, `music.bars`),
the same data the animation and the sound effects will use.
"""
from __future__ import annotations
import math
import os
import subprocess
import sys
import json

import numpy as np
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer.phone import PhoneDemo  # noqa: E402

SB = os.path.join(ROOT, "renders/trailer/storyboard")
OUT = os.path.join(ROOT, "renders/trailer")
W, H, SCALE = 360, 640, 3


def load_cfg():
    with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
        cfg = yaml.safe_load(f)
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        pal = yaml.safe_load(f)
    cfg["palette_hex"] = {k: v["hex"] for k, v in pal["kart_colors"].items()}
    return cfg


class Still:
    """A storyboard frame: stylised pixel image + its json (anchors) + passes on demand."""

    def __init__(self, name):
        self.name = name
        self.img = Image.open(os.path.join(SB, name + "_px.png")).convert("RGBA")
        with open(os.path.join(SB, name + ".json")) as f:
            self.meta = json.load(f)
        self.anchors = self.meta.get("anchors", {})
        self._depth = None

    @property
    def depth(self):
        if self._depth is None:
            from pkc_look.frames import load_frame
            self._depth = load_frame(os.path.join(SB, self.name))["depth"]
        return self._depth


# ------------------------------------------------------------------------------------------- edit
def edit(cfg):
    """Shot list -> [(t0, t1, still, shot)] segments. Multi-still shots cut on bar lines, or on the
    shot's own `cuts` (bars and beats) when it has them."""
    ev, bars = cfg["events"], cfg["music"]["bars"]
    segs = []
    for sh in cfg["shots"]:
        st = sh["still"]
        if isinstance(st, str):
            segs.append((sh["t0"], sh["t1"], st, sh))
        elif sh["kind"] == "drop":
            # the kart falls on the bar and lands a beat later: cut to the wing on the impact
            segs += [(sh["t0"], ev["kart_land"], st[0], sh), (ev["kart_land"], sh["t1"], st[1], sh)]
        elif "cuts" in sh:
            cuts = sh["cuts"]
            assert len(cuts) == len(st) + 1 and abs(cuts[0] - sh["t0"]) < 1e-3 and abs(cuts[-1] - sh["t1"]) < 1e-3
            segs += [(a, b, s, sh) for a, b, s in zip(cuts, cuts[1:], st)]
        else:
            cuts = [b for b in bars if sh["t0"] - 1e-3 <= b <= sh["t1"] + 1e-3]
            if len(cuts) != len(st) + 1:
                cuts = list(np.linspace(sh["t0"], sh["t1"], len(st) + 1))
            segs += [(a, b, s, sh) for a, b, s in zip(cuts, cuts[1:], st)]
    return segs


# ------------------------------------------------------------------------------------- camera fx
def shake_events(cfg):
    """(t, amplitude px, decay s, frequency Hz): only real impacts kick the camera, and it settles fast.
    No constant shake: on a pixel grid any rumble reads as the whole picture jittering."""
    ev = cfg["events"]
    return [(ev["prize_hit"], 2.0, 0.12, 10.0), (ev["drop"], 3.0, 0.15, 11.0), (ev["kart_land"], 4.0, 0.15, 12.0)]


def shake(t, kicks, seg=None):
    dx = dy = 0.0
    for (t0, a, tau, f) in kicks:
        if 0 <= t - t0 < 5 * tau:
            u = t - t0
            env = a * math.exp(-u / tau)
            dx += env * math.sin(2 * math.pi * f * u)
            dy += env * 0.7 * math.cos(2 * math.pi * f * 1.3 * u)
    return int(round(dx)), int(round(dy))


def shifted(img, dx, dy):
    if dx == 0 and dy == 0:
        return img.copy()
    a = np.asarray(img)
    p = np.pad(a, ((8, 8), (8, 8), (0, 0)), mode="edge")
    dx, dy = max(-8, min(8, dx)), max(-8, min(8, dy))
    return Image.fromarray(p[8 - dy:8 - dy + H, 8 - dx:8 - dx + W].copy(), "RGBA")


def dither_mix(im, color, alpha):
    """Pixel-art fade towards a flat colour (ordered dither, no blending)."""
    if alpha <= 0:
        return
    a = np.asarray(im).copy()
    m = ov.dither_alpha((H, W), min(alpha, 1.0)) > 0
    a[m, :3] = color
    im.paste(Image.fromarray(a, "RGBA"))


# -------------------------------------------------------------------------------------- overlays
class Overlays:
    def __init__(self, cfg, stills):
        self.cfg, self.st = cfg, stills
        self.ev = cfg["events"]
        self.pal = cfg["palette_hex"]
        self.drivers = [(u, c) for u, c in cfg["demo_drivers"]]
        pr = stills["prize"]
        self.prize_bg = pr.depth > 1000.0
        logo = Image.open(os.path.join(ROOT, "assets/brand/logo_pixel_art_mechanics.png")).convert("RGBA")
        logo = logo.resize((140, 140), Image.LANCZOS)
        la = np.asarray(logo).copy(); la[..., 3] = np.where(la[..., 3] > 110, 255, 0)
        self.logo = Image.fromarray(la, "RGBA")
        # flood: 28 more comments, accelerating; counter follows the arrivals
        f0, f1 = self.ev["flood"]
        k = np.arange(28) / 27.0
        self.arrivals = f0 + 0.15 + (f1 - f0 - 0.55) * k ** 1.5
        # race order (pid) before / after the overtake: your-name takes the lead from your-rival
        self.order0 = [3, 1, 4, 2, 6, 5]
        self.order1 = [1, 3, 4, 2, 6, 5]
        u, c = self.drivers[0]
        others = [(self.drivers[k][0], self.drivers[k][1], self.pal[self.drivers[k][1]]) for k in (2, 3, 1)]
        self.phone = PhoneDemo(self.ev, stills["reveal_aerial"].img, u, c, self.pal[c], others)

    def hexof(self, pid):
        return self.pal[self.drivers[pid - 1][1]]

    def name(self, pid):
        return self.drivers[pid - 1][0]

    def draw(self, im, t, seg):
        ev, sh, still = self.ev, seg[3], seg[2]
        kind = sh["kind"]
        if kind == "prize":
            ov.secret_prize(im, t - ev["prize_hit"], self.prize_bg, self.st["prize"].anchors["prize"],
                            title_at=ev["prize_title"] - ev["prize_hit"],
                            question_at=ev["prize_question"] - ev["prize_hit"])
        elif kind == "reveal":
            ov.title(im, t - ev["drop"])
        elif kind == "empty":
            ov.drivers_counter(im, 0, t, blink=True)
        elif kind == "tutorial":
            self.tutorial(im, t)
        elif kind == "drop":
            self.kart_drop(im, t, still)
        elif kind == "flood":
            self.flood(im, t)
        elif kind == "race":
            self.race(im, t, still, sh["t0"])
        elif kind == "cta":
            self.cta(im, t)

    def tutorial(self, im, t):
        ev = self.ev
        if t >= ev["phone_out"] + 0.2:          # the sky opens: the beam builds up before the kart falls
            s = self.st["drop_air"]; a = s.anchors["kart:1"]
            k = min(1.0, (t - ev["phone_out"] - 0.2) / max(ev["kart_drop"] - ev["phone_out"] - 0.2, 1e-3))
            ov.beam(im, t, (a[0], 40 + 160 * k, a[2]), self.st["empty_straight"].depth, a[2], strength=0.3 + 0.5 * k)
        self.phone.draw(im, t)
        if t >= ev["phone_out"]:                 # the step pills leave with the phone; the counter is back
            ov.drivers_counter(im, 0, t, blink=False)

    def kart_drop(self, im, t, still):
        ev = self.ev
        u, c = self.drivers[0]
        landed = t >= ev["kart_land"]
        if still == "drop_air":
            s = self.st["drop_air"]; a = s.anchors["kart:1"]
            ov.beam(im, t - ev["kart_drop"], a, s.depth, a[2])
        ov.drivers_counter(im, 1 if landed else 0, t)
        if landed:
            ov.kart_assigned(im, t - ev["kart_land"], u, self.pal[c], number=1, x=14, y=446)

    def flood(self, im, t):
        n = int(np.sum(self.arrivals <= t))
        ov.drivers_counter(im, 1 + n, t)
        shown = list(range(max(0, n - 5), n))
        for j, k in enumerate(reversed(shown)):          # newest at the bottom
            pid = k + 2
            u, c = self.drivers[pid - 1]
            y = 452 - j * 25
            ov.comment_card(im, t - self.arrivals[k], u, c, self.pal[c], y=y, compact=True,
                            alpha=1.0 if j < 3 else 0.55)

    def race(self, im, t, still, t0):
        ev = self.ev
        order = self.order1 if t >= ev["overtake"] else self.order0
        q = math.floor(t * 4) / 4                       # the timing tower ticks four times a second
        rows = []
        for i, pid in enumerate(order):
            gap = "LEADER" if i == 0 else f"+{0.18 + 0.37 * i + 0.011 * i * (q - t0):.3f}"
            rows.append((self.name(pid), self.hexof(pid), gap))
        changed = {self.name(1)} if 0 <= t - ev["overtake"] < 1.5 else None
        ov.leaderboard(im, t - t0, rows, lap="LAP 1/5", changed=changed)
        if still == "race_overtake":                      # floating tags only in the wide shots:
            self.tags(im, self.st[still], max_depth=12.0)  # the two rivals of the overtake
        elif still == "race_corner":
            self.tags(im, self.st[still], max_depth=30.0)

    def tags(self, im, s, max_depth=30.0):
        boxes = []
        items = sorted(((a[2], k, a) for k, a in s.anchors.items() if k.startswith("kart:")), key=lambda x: x[0])
        for d, k, a in items:
            if d <= 0 or d > max_depth:
                continue
            pid = int(k.split(":")[1])
            w = len(self.name(pid)[:16]) * 5 + 12
            if not (0 <= a[0] < W) or a[1] < ov.SAFE["top"] + 100:
                continue                                   # kart off screen, or tag under the leaderboard
            cx = min(max(a[0], ov.SAFE["left"] + w / 2), ov.SAFE["right"] - w / 2)
            box = (cx - w / 2, a[1] - 16, cx + w / 2, a[1] - 2)
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in boxes):
                continue                                   # never stack tags: skip instead of clutter
            boxes.append(box)
            ov.tag_chip(im, a, self.name(pid), self.hexof(pid))

    def cta(self, im, t):
        ev = self.ev
        if t < ev["end_card"] + 0.3:                       # the end card covers them after that
            ov.lights(im, ev["lights"], t)
        if ev["rules_in"] <= t < ev["rules_out"]:
            ticks = [x - ev["rules_in"] for x in ev["rules_ticks"]]
            ov.rules_card(im, t - ev["rules_in"], self.cfg["rules_card"], self.pal, ticks)
        elif ev["rules_out"] <= t < ev["end_card"]:
            ov.slot_label(im, t, self.st["cta_grid"].anchors.get("slot"))
        if t >= ev["end_card"]:
            ov.end_card(im, t - ev["end_card"], self.logo)


def review_strip(im, t, seg):
    """Top strip for review notes only (under the Instagram UI in the real Reel)."""
    ov.panel(im, 0, 0, W, 14, fill=ov.INK, border=None, alpha=1.0, shadow=False)
    sh = seg[3]
    ov.paste(im, ov.text_img(f"ANIMATIC {sh['id']} {sh['name']}", ov.LAV, fnt="silkb", outline=None), 3, 1)
    ov.paste(im, ov.text_img(f"{t:05.2f}s", ov.CREAM, fnt="silkb", outline=None), W - 3, 1, "rt")


# -------------------------------------------------------------------------------------------- main
def frame(t, cfg, segs, stills, ovl, kicks):
    seg = next((s for s in segs if s[0] <= t < s[1]), segs[-1])
    ev = cfg["events"]
    if t < ev["engine_start"]:
        im = Image.new("RGBA", (W, H), (*ov.INK, 255))
    else:
        im = shifted(stills[seg[2]].img, *shake(t, kicks, seg))
        if t < ev["engine_start"] + 0.7:                       # hook fades up from black
            dither_mix(im, ov.INK, 1 - (t - ev["engine_start"]) / 0.7)
    ovl.draw(im, t, seg)
    for t0, dur, col in ((ev["drop"], 0.20, ov.WHITE), (ev["kart_land"], 0.12, (200, 255, 250)),
                         (ev["prize_hit"], 0.10, ov.GOLD)):
        if 0 <= t - t0 < dur:
            dither_mix(im, col, 1 - (t - t0) / dur)
    review_strip(im, t, seg)
    return im


def main():
    cfg = load_cfg()
    fps = int(os.environ.get("PKC_FPS", 30))
    save_stills = os.environ.get("PKC_STILLS") == "1"
    segs = edit(cfg)
    stills = {n: Still(n) for n in {s[2] for s in segs} | {"drop_air", "reveal_aerial", "empty_straight", "prize"}}
    ovl = Overlays(cfg, stills)
    kicks = shake_events(cfg)
    dur = cfg["duration"]
    n = int(round(dur * fps))
    audio = os.path.join(OUT, "audio/trailer_mix.wav")
    out = os.path.join(OUT, "animatic.mp4")
    sdir = os.path.join(OUT, "animatic_frames"); os.makedirs(sdir, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * SCALE}x{H * SCALE}",
           "-r", str(fps), "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last = None
    for i in range(n):
        t = i / fps
        im = frame(t, cfg, segs, stills, ovl, kicks)
        big = im.convert("RGB").resize((W * SCALE, H * SCALE), Image.NEAREST)
        p.stdin.write(big.tobytes())
        seg = next((s for s in segs if s[0] <= t < s[1]), segs[-1])
        if save_stills and seg is not last:
            big.save(os.path.join(sdir, f"{t:06.2f}_{seg[3]['id']}_{seg[2]}.png"))
        last = seg
        if i % (fps * 5) == 0:
            print(f"[animatic] {t:5.1f}s / {dur:.1f}s", flush=True)
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed ({p.returncode})")
    print("[animatic] wrote", out)


if __name__ == "__main__":
    main()
