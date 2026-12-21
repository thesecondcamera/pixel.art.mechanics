"""Compose the trailer from the rendered shot frames (pkc_anim.render), the 2D overlays and the mix.

    .venv/bin/python -I pkc_trailer/compose.py --preview      # renders/anim_preview -> preview_m4.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/compose.py                # renders/anim -> trailer.mp4 (60 fps, final)

Per output frame: the pixel-art frame of that instant (in preview, the latest rendered frame at or before
it), particle FX, the overlays of pkc_trailer.overlays driven by the frame's own data (screen anchors of
karts, the prize, the slots; depth for occlusion; race time for the live timing tower), flashes, then a
x3 nearest-neighbour upscale to 1080x1920 and the audio mix. The 3D cameras carry their own impact shake,
so no 2D shake is added here.
"""
from __future__ import annotations
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer.animatic import H, SCALE, W, Overlays, Still, dither_mix, edit, load_cfg, review_strip  # noqa: E402


# ------------------------------------------------------------------------------------------ frames
class AnimFrame:
    """One rendered frame: pixel-art image, meta (anchors, race time), passes on demand."""

    def __init__(self, base):
        self.base = base
        self.img = Image.open(base + "_px.png").convert("RGBA")
        with open(base + ".json") as f:
            self.meta = json.load(f)
        self.anchors = self.meta.get("anchors", {})
        self._p = None

    @property
    def depth(self):
        if self._p is None:
            p = np.load(self.base + "_p.npz")
            d = p["depth"].astype(np.float32); d[d >= 6.0e4] = 1e10
            self._p = d
        return self._p


class FrameIndex:
    """Global frame number -> rendered frame base path, over every shot directory."""

    def __init__(self, root):
        self.paths = {}
        for p in glob.glob(os.path.join(root, "*", "f*_px.png")):
            m = re.search(r"f(\d{5})_px\.png$", p)
            self.paths[int(m.group(1))] = p[:-len("_px.png")]
        self.shots = {k: os.path.basename(os.path.dirname(v)) for k, v in self.paths.items()}
        self.keys = np.array(sorted(self.paths))
        self._cache = {}

    def shot_of(self, fr):
        return os.path.basename(os.path.dirname(fr.base))

    def at(self, t, fps=60):
        f = int(round(t * fps))
        k = self.keys[max(0, np.searchsorted(self.keys, f, side="right") - 1)]
        if k not in self._cache:
            self._cache.clear()
            self._cache[k] = AnimFrame(self.paths[k])
        return self._cache[k]


# ---------------------------------------------------------------------------------------- overlays
class LiveOverlays(Overlays):
    """The animatic overlays, fed by the current rendered frame instead of a still."""

    def __init__(self, cfg, stills):
        super().__init__(cfg, stills)
        from pkc_anim.shots import race
        self.R = race()
        self.fr = None

    def draw(self, im, t, seg, fr):
        self.fr = fr
        if seg[3]["kind"] == "prize" and "prize" in fr.anchors:
            ev = self.ev
            ov.secret_prize(im, t - ev["prize_hit"], fr.depth > 1000.0, fr.anchors["prize"],
                            title_at=ev["prize_title"] - ev["prize_hit"], question_at=ev["prize_question"] - ev["prize_hit"])
            return
        super().draw(im, t, seg)

    def tutorial(self, im, t):
        ev, a = self.ev, self.fr.anchors.get("slot0")
        if t >= ev["phone_out"] + 0.2 and a is not None:   # the beam builds up over pole position
            k = min(1.0, (t - ev["phone_out"] - 0.2) / max(ev["kart_drop"] - ev["phone_out"] - 0.2, 1e-3))
            ov.beam(im, t, a, self.fr.depth, a[2], strength=0.3 + 0.5 * k)
        self.phone.draw(im, t)
        if t >= ev["phone_out"]:
            ov.drivers_counter(im, 0, t, blink=False)

    def kart_drop(self, im, t, still):
        ev = self.ev
        u, c = self.drivers[0]
        landed = t >= ev["kart_land"]
        a = self.fr.anchors.get("kart:1") or self.fr.anchors.get("slot0")
        if t < ev["kart_land"] + 0.15 and a is not None:
            ov.beam(im, t - ev["kart_drop"], a, self.fr.depth, a[2], strength=1.0 if not landed else 0.5)
        ov.drivers_counter(im, 1 if landed else 0, t)
        if landed:
            ov.kart_assigned(im, t - ev["kart_land"], u, self.pal[c], number=1, x=14, y=446)

    def race(self, im, t, still, t0):
        sim_t = self.fr.meta.get("sim_t")
        if sim_t is None:
            return
        R = self.R
        st = R.at([sim_t]); s = st["s"][0]
        order = np.argsort(-s)
        lead = R.s[:, order[0]]
        prev = list(np.argsort(-R.at([max(sim_t - 1.5, 0.0)])["s"][0]))
        rows, changed = [], set()
        sim_q = sim_t - (t - math.floor(t * 4) / 4)                 # gaps tick four times a second
        s_q = R.at([sim_q])["s"][0]
        for i, j in enumerate(order[:6]):
            pid = R.pids[j]
            gap = max(0.0, float(sim_q - np.interp(s_q[j], lead, R.t)))
            rows.append((self.name(pid), self.hexof(pid), "LEADER" if i == 0 else f"+{gap:.3f}"))
            if prev.index(j) > i:
                changed.add(self.name(pid))
        ov.leaderboard(im, t - t0, rows, lap="LAP 1/5", changed=changed or None)
        if still in ("race_overtake", "race_corner", "race_side"):
            self.tags(im, self.fr, max_depth=12.0 if still != "race_corner" else 40.0)

    def cta(self, im, t):
        self.st = dict(self.st, cta_grid=self.fr)
        super().cta(im, t)


# -------------------------------------------------------------------------------------------- main
def frame(t, cfg, segs, idx, ovl, strip, fx=None):
    seg = next((s for s in segs if s[0] <= t < s[1]), segs[-1])
    ev = cfg["events"]
    fr = idx.at(t)
    im = fr.img.copy()
    if fx is not None:                                   # particles at the rendered frame's own time
        fx.draw(im, idx.shot_of(fr), fr.meta["t"], fr.meta, fr.depth)
    if t < ev["engine_start"]:
        im = Image.new("RGBA", (W, H), (*ov.INK, 255))
    ovl.draw(im, t, seg, fr)
    for t0, dur, col in ((ev["drop"], 0.20, ov.WHITE), (ev["kart_land"], 0.12, (200, 255, 250)),
                         (ev["prize_hit"], 0.10, ov.GOLD)):
        if 0 <= t - t0 < dur:
            dither_mix(im, col, 1 - (t - t0) / dur)
    if strip:
        review_strip(im, t, seg)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-fx", action="store_true")
    a = ap.parse_args()
    cfg = load_cfg()
    fps = a.fps or (30 if a.preview else 60)
    src = os.path.join(ROOT, "renders/anim_preview" if a.preview else "renders/anim")
    out = a.out or os.path.join(ROOT, "renders/trailer", "preview_m4.mp4" if a.preview else "trailer.mp4")
    idx = FrameIndex(src)
    segs = edit(cfg)
    stills = {n: Still(n) for n in {s[2] for s in segs} | {"drop_air", "reveal_aerial", "empty_straight", "prize"}}
    ovl = LiveOverlays(cfg, stills)
    from pkc_anim.fx import FX
    fx = None if a.no_fx else FX(cfg["events"])
    dur = cfg["duration"]
    n = int(round(dur * fps))
    audio = os.path.join(ROOT, "renders/trailer/audio/trailer_mix.wav")
    crf = "18" if a.preview else "14"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * SCALE}x{H * SCALE}",
           "-r", str(fps), "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", crf, "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / fps
        im = frame(t, cfg, segs, idx, ovl, strip=a.preview, fx=fx)
        p.stdin.write(im.convert("RGB").resize((W * SCALE, H * SCALE), Image.NEAREST).tobytes())
        if i % (fps * 5) == 0:
            print(f"[compose] {t:5.1f}s / {dur:.1f}s", flush=True)
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed ({p.returncode})")
    print("[compose] wrote", out)


if __name__ == "__main__":
    main()
