"""Compositor of the reel "Race 1, part 2": rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/race1_part2.py --preview     # renders/race1_part2/anim_preview -> preview.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/race1_part2.py --part 0/4    # the final, in parts (60 fps, no sound), encoded at the same time
    ... --stills 2.7,15.3 out.png                                # a contact sheet of single moments

Name plates, elimination cards and captions are those of part 1 (pkc_trailer.race1.Reel). New here: the strip of 15, the
friend's comment, the photo finish (a blown-up still of p2_line), the phone scene (phone_tour), the final classification.
"""
from __future__ import annotations
import argparse
import copy
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race1_part2 as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer import race1 as P1  # noqa: E402
from pkc_trailer.animatic import H, W, dither_mix  # noqa: E402
from pkc_trailer.compose import FrameIndex  # noqa: E402
from pkc_trailer.formation import CX, fit_text  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, INK, LAV, NAVY, RED, WHITE, ease_out, paste, text_img  # noqa: E402
from pkc_trailer.phone_tour import Tour  # noqa: E402
from pkc_trailer.race1 import BIG, cross, fill  # noqa: E402

OUT = os.path.join(ROOT, "renders/race1_part2")


def ps(s, col, k=1):
    return text_img(s, col, scale=k, fnt="ps2p", outline=None)


class Reel(P1.Reel):
    def __init__(self, cfg, idx):
        cfg = copy.deepcopy(cfg); cfg["pops"], cfg["stamps"] = [], []
        for c in cfg["cards"].values():
            c["karts"], c["rows"], c["stay"] = [r[0] for r in c["rows"]], [r[1] for r in c["rows"]], 0
        super().__init__(cfg, idx)
        self.fx = FX(self.ev, F.plan, F.particles); self.tour = Tour(os.path.join(ROOT, cfg["tour"]), self.ev, cfg["site"])

    def caption_windows(self, timing):
        out = [[ln.get("caption_from", ln["t"]), ln["t1"], ln["caption"].split("|"), ln.get("caption_scale", 2)] for ln in self.cfg["voice"]["lines"] if ln.get("caption")]
        for a, b in zip(out, out[1:]):
            a[1] = min(a[1] + 0.35, b[0], max(a[1], next((s["t1"] for s in self.cfg["shots"] if s["t0"] <= a[0] < s["t1"]), 1e9)))
        return out

    def strip(self, im, t):
        """Top bar: which race, how many are left, and the 15 karts as 15 lamps that go out."""
        outs = self.cfg["out_at"]; n = len(F.LEFT) - sum(t >= x for x in outs.values()); hot = any(0 <= t - x < 0.45 for x in outs.values()) and int(t * 16) % 2 == 0
        fill(im, 10, 78, 310, 27, INK)
        if int(t * 2) % 2 == 0:
            fill(im, 15, 84, 5, 5, RED)
        paste(im, ps("RACE 1", CREAM), 23, 80); paste(im, ps("PART 2", GOLD), 78, 80)
        if hot:
            fill(im, 222, 79, 97, 13, RED)
        over = t >= self.ev["cross"]
        paste(im, ps("FINISH" if over else f"{n} LEFT", WHITE if hot else CYAN), 316, 80, "rt")
        for i, pid in enumerate(F.LEFT):
            x = 14 + i * 20 + i // 3; dead = self.out(pid, t)
            fill(im, x, 95, 18, 7, (70, 14, 26) if dead else self.col(pid))
            if dead:
                for d in range(5):
                    fill(im, x + 6 + d, 96 + d, 2, 1, RED); fill(im, x + 10 - d, 96 + d, 2, 1, RED)

    def title(self, im, t):
        if t < 2.1:
            k = ease_out((t + 0.05) / 0.10); j = int((1 - k) * 24)
            paste(im, text_img("RACE 1", GOLD, scale=4), CX, 114 - j, "mt"); paste(im, text_img("PART 2", CYAN, scale=4), CX, 158 - j, "mt")

    def comment(self, im, t):
        """The comment that decides the race, as it was written; the code is never fully readable."""
        u = t - self.ev["code_pop"]
        if u < 0 or t >= self.ev["cut_face"]:
            return
        fr = self.cfg["friend"]; y = 414 + int((1 - ease_out(u / 0.14)) * 40); at = "@" + self.drivers[F.WINNER][0]
        ov.panel(im, 14, y, 304, 74, fill=WHITE, border=INK, alpha=1.0)
        fill(im, 20, y + 7, 32, 32, CYAN); ov.icon(im, "helmet", 26, y + 13, NAVY, 3)
        paste(im, ps(fr["username"], (50, 50, 85)), 60, y + 5)
        n = int(u / 0.022)
        paste(im, ps("FIGHTING FOR"[:n], NAVY), 60, y + 20); paste(im, ps(at[:max(n - 12, 0)], (22, 80, 190)), 60, y + 33)
        paste(im, ps(fr["code"][:max(n - 12 - len(at), 0)], NAVY, 2), 60, y + 46)

    def boosted(self, im, t):
        u = t - self.ev["boost"]
        if 0 <= u and t < self.ev["cut_face"]:
            d = int((1 - ease_out(u / 0.10)) * 30)
            paste(im, text_img("FRIEND", WHITE, scale=4), CX, 112 - d, "mt"); paste(im, text_img("BOOST!", CYAN, scale=4), CX, 154 - d, "mt")

    def winner(self, im, t):
        u = t - self.ev["cross"] - 0.10
        if u < 0:
            return
        k = ease_out(u / 0.12); j = int((1 - k) * 60)
        fill(im, 0, 114 - j, W, 80, INK); fill(im, 0, 116 - j, W, 3, GOLD); fill(im, 0, 189 - j, W, 3, GOLD)
        paste(im, fit_text(self.name(F.WINNER), GOLD, 320, styles=BIG), CX, 124 - j, "mt"); paste(im, text_img("WINS RACE 1!", WHITE, scale=2), CX, 156 - j, "mt")

    def photo(self, t):
        """The photo finish: the frame of the crossing, enlarged on the line. A cyan hair marks it."""
        u = t - self.ev["photo"][0]; fr = self.idx.at(self.ev["cross"]); im = fr.img.copy()
        a = np.asarray(im).astype(int); g = (a[..., :3] @ np.array([3, 6, 1]) // 10)[..., None]
        a[..., :3] = np.clip(a[..., :3] * 0.62 + (g * np.array([0.42, 0.42, 0.56])), 0, 255); im = Image.fromarray(a.astype(np.uint8), "RGBA")
        s = fr.anchors["seat"]; z = 2 if u > 0.10 else 1; x0 = y0 = 0
        if z == 2:
            x0, y0 = int(np.clip(s[0] - 105, 0, W - W // 2)), int(np.clip(s[1] - 165, 0, H - H // 2))
            im = im.crop((x0, y0, x0 + W // 2, y0 + H // 2)).resize((W, H), Image.NEAREST)
        m = lambda p: (int((p[0] - x0) * z), int((p[1] - y0) * z))          # noqa: E731
        lx = m(s)[0] + 1
        fill(im, lx - 1, 108, 4, H - 108, INK); fill(im, lx, 108, 2, H - 108, CYAN)
        fill(im, 10, 78, 310, 30, CREAM); paste(im, ps("PHOTO FINISH", INK, 2), CX, 83, "mt")
        if u > 0.25:
            for (pid, gap, pt, dy, col) in ((F.WINNER, "0.000", m(s), -112, GOLD), (F.RIVAL, "+0.003", m(s), -88, WHITE)):
                lab = fit_text(self.name(pid), INK, 200, styles=(("ps2p", 1),), outline=None); w = lab.width + 62; x = 12; y = pt[1] + dy
                fill(im, x - 2, y - 2, w + 4, 20, INK); fill(im, x, y, w, 16, col); paste(im, lab, x + 4, y + 2); paste(im, ps(gap, INK), x + w - 3, y + 2, "rt")
        if u > 0.05:
            k = ease_out((u - 0.05) / 0.12); j = int((1 - k) * 12)
            lab = text_img("BY A BUTT!", WHITE, scale=3, fnt="ps2p", outline=None); w = lab.width + 18; y = 440
            fill(im, CX - w // 2 - 3 - j, y - 3 - j, w + 6 + 2 * j, 44 + 2 * j, WHITE); fill(im, CX - w // 2 - j, y - j, w + 2 * j, 38 + 2 * j, RED); paste(im, lab, CX, y + 7, "mt")
        for k_ in (0.0, 0.10):
            if 0 <= u - k_ < 0.08:
                dither_mix(im, WHITE, 1 - (u - k_) / 0.08)
        return im

    def museum(self, im, t, fr):
        """The winner's name on the plaque, and race 2."""
        x, y, _ = fr.anchors["plaque"]; u = t - self.ev["soon"]; j = int((1 - ease_out(u / 0.10)) * 14)
        paste(im, fit_text(self.name(F.WINNER), (74, 40, 20), 190, styles=(("ps2p", 1),), outline=None, shadow=False), x, y - 7, "mt")
        fill(im, 28 - j, 112 - j, 274 + 2 * j, 86 + 2 * j, WHITE); fill(im, 31 - j, 115 - j, 268 + 2 * j, 80 + 2 * j, RED)
        paste(im, text_img("RACE 2", WHITE, scale=4, fnt="ps2p", outline=None), CX, 120, "mt"); paste(im, ps("OPENS SOON", GOLD, 2), CX, 166, "mt")

    def standing(self, im, t):
        """The classification of the whole race: the three who finished, the twelve of part 2, the seventeen of part 1."""
        u = t - self.ev["standing"]; im.paste(Image.blend(im.convert("RGB"), Image.new("RGB", im.size, INK), 0.78)); rows = F.standing()
        fill(im, 10, 78, 310, 28, CYAN); paste(im, ps("RACE 1", INK, 2), 16, 81); paste(im, ps("FINAL RESULT", INK), 314, 86, "rt")
        medal = (GOLD, (208, 208, 240), (240, 122, 30)); y = 108
        for i, (pid, txt) in enumerate(rows):
            k = ease_out((u - 0.012 * i) / 0.10)
            if k <= 0:
                break
            j = int((1 - k) * 330)
            if i < 3:
                fill(im, 10 - j, y, 310, 25, (54, 44, 16) if i == 0 else NAVY); fill(im, 10 - j, y, 26, 25, medal[i]); fill(im, 38 - j, y, 5, 25, self.col(pid))
                paste(im, ps(str(i + 1), INK, 2), 23 - j, y + 2, "mt"); paste(im, fit_text(self.name(pid), medal[i], 205, styles=(("silkb", 2), ("ps2p", 1)), outline=None), 48 - j, y - 1)
                paste(im, ps(txt, medal[i]), 317 - j, y + 7, "rt"); y += 27
            elif i < 15:
                fill(im, 10 - j, y, 310, 13, NAVY); fill(im, 10 - j, y, 26, 13, (120, 116, 160)); fill(im, 38 - j, y, 5, 13, self.col(pid))
                paste(im, ps(str(i + 1), INK), 23 - j, y, "mt"); paste(im, fit_text(self.name(pid), WHITE, 200, styles=(("ps2p", 1), ("silkb", 1)), outline=None), 48 - j, y)
                paste(im, ps("OUT", (255, 120, 120)), 317 - j, y, "rt"); y += 14
            else:
                q = i - 15
                if q == 0:
                    y += 2; fill(im, 10, y, 310, 13, RED); paste(im, ps("OUT IN PART 1", WHITE), 16, y); y += 15
                x, yy = 10 + 150 * (q // 9), y + 12 * (q % 9); w = 160 if q >= 9 else 148
                fill(im, x, yy, w, 11, (44, 16, 30)); fill(im, x + 20, yy, 3, 11, self.col(pid)); paste(im, ps(str(i + 1), (255, 120, 120)), x + 1, yy - 1)
                paste(im, fit_text(self.name(pid), (214, 200, 214), w - 25, styles=(("ps2p", 1), ("silkb", 1), ("silk", 1)), outline=None), x + 25, yy - 1)

    def frame(self, t):
        ev = self.ev
        if ev["photo"][0] <= t < ev["photo"][1]:
            return self.photo(t)
        if ev["tour"] <= t < ev["soon"]:
            return self.tour.frame(t)                                  # this one is 1080 x 1920
        fr = self.idx.at(t); shot = self.idx.shot_of(fr); im = fr.img.copy()
        if shot == "p2_nitro" and t >= ev["nitro"] + 0.2:
            fr.anchors["kart:31"] = fr.anchors["sitter"]
        self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if t >= ev["standing"]:
            self.standing(im, t)
            if t - ev["standing"] < 0.08:
                dither_mix(im, WHITE, 1 - (t - ev["standing"]) / 0.08)
            return im
        if shot == "p2_museum":
            self.museum(im, t, fr)
        elif not self.card(im, t, fr):
            boxes = self.heroes(im, t, fr); star = {p for h in self.cfg["heroes"] if h["t0"] <= t < h["t1"] for p in h["karts"]}
            if shot == "p2_tyre" and t < 4.1:
                self.tags(im, fr, [p for p in F.LEFT if p not in star], boxes, 13.0)
        if shot not in ("p2_museum", "p2_sky"):
            self.strip(im, t)
        self.title(im, t)
        if shot == "p2_code":
            self.comment(im, t); self.boosted(im, t)
        if shot in ("p2_line", "p2_win"):
            self.winner(im, t)
        for t0, dur, col in ((ev["bite"], 0.06, WHITE), (ev["flop"], 0.10, WHITE), (ev["hit_ufo"], 0.08, CYAN), (ev["back"], 0.12, WHITE), (ev["nitro"], 0.10, (255, 200, 120)), (ev["rammed"], 0.12, WHITE),
                             (ev["tutu"], 0.12, WHITE), (ev["clang"], 0.10, WHITE), (ev["clang2"], 0.05, WHITE), (ev["boost"], 0.12, CYAN), (ev["land"], 0.10, WHITE), (ev["cross"], 0.10, WHITE), (ev["soon"], 0.07, WHITE)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 1 - (t - t0) / dur)
        self.draw_captions(im, t)
        return im


def encode(reel, out, audio, fps, preview, a, b):
    """Like race1.encode, for frames of two sizes: the reel's pixels and the phone scene in full resolution."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{3 * W}x{3 * H}", "-r", str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-t", f"{reel.cfg['duration']:.3f}"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "24" if preview else "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        f = reel.frame(i / fps).convert("RGB")
        p.stdin.write((f if f.width == 3 * W else f.resize((3 * W, 3 * H), Image.NEAREST)).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit(f"ffmpeg failed ({p.returncode})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--part", default="0/1", help="k/n: only the k-th of n parts, without sound (to encode in parallel)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    reel = Reel(F.CFG, FrameIndex(os.path.join(OUT, "anim_preview" if a.preview or (a.stills and not os.path.isdir(os.path.join(OUT, "anim"))) else "anim")))
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB").resize((W, H), Image.LANCZOS if F.EV["tour"] <= float(x) < F.EV["soon"] else Image.NEAREST) for x in a.stills[0].split(",")]; c = min(8, len(ims)); sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps = 30 if a.preview else 60; k, n = (int(x) for x in a.part.split("/")); N = int(round(F.CFG["duration"] * fps))
    out = a.out or os.path.join(OUT, ("preview" if a.preview else "race1_part2") + (f"_{k}" if n > 1 else "") + ".mp4")
    encode(reel, out, os.path.join(OUT, "audio/mix.wav") if n == 1 else None, fps, a.preview, N * k // n, N * (k + 1) // n)
    print("[race1_part2] wrote", out)


if __name__ == "__main__":
    main()
