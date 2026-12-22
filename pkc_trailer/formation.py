"""Compositor of the "Formation lap" reel: rendered frames + particles + graphics + mix.

    .venv/bin/python -I pkc_trailer/formation.py --preview    # renders/formation/anim_preview -> preview.mp4 (30 fps)
    .venv/bin/python -I pkc_trailer/formation.py              # renders/formation/anim -> formation_lap.mp4 (60 fps)
    ... --stills 2.7,15.3 out.png                             # a contact sheet of single moments

Graphics specific to this reel: burnt-in captions (most people watch muted), freeze-frame name cards (each
one is somebody's kart, made to be shared), live name tags, the comment demo with the friend-code sequel,
the damage report that names every driver. Everything stays inside the Reels safe area (pkc_trailer.overlays).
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
from pkc_anim import formation as F  # noqa: E402
from pkc_anim.fx import FX  # noqa: E402
from pkc_trailer import overlays as ov  # noqa: E402
from pkc_trailer.animatic import H, SCALE, W, dither_mix  # noqa: E402
from pkc_trailer.compose import AnimFrame, FrameIndex  # noqa: E402
from pkc_trailer.overlays import CREAM, CYAN, GOLD, GREY, INK, LAV, NAVY, RED, WHITE, ease_out, hex_rgb, paste, text_img  # noqa: E402
from pkc_trailer.phone import PH, PX, PY, PhoneDemo  # noqa: E402

OUT = os.path.join(ROOT, "renders/formation")
CX = 168                                    # centre of the safe area (the right rail holds Instagram's buttons)
NEVER = 1e9


def fit_text(text, color, room, styles=(("ps2p", 2), ("silkb", 2), ("ps2p", 1), ("silkb", 1)), **kw):
    """The largest style in which `text` fits `room` pixels."""
    for fnt, sc in styles:
        im = text_img(text, color, scale=sc, fnt=fnt, **kw)
        if im.width <= room:
            return im
    return im


BANANA = 900                                                 # its pass index (pkc_render.props): always a co-star


def class_mask(fr, pid):
    p = np.load(fr.base + "_p.npz")
    return (p["obj"] == 1000 + pid) | (p["obj"] == BANANA)


def cfg_line(cfg, lid):
    """When a voice line starts."""
    return next(ln["t"] for ln in cfg["voice"]["lines"] if ln["id"] == lid)


class CodePhone(PhoneDemo):
    """The same phone, comment step only: the caller sets which text is typed and what the post says.
    `caption` = [(from time, text)], the instruction above the phone."""

    def __init__(self, ev, media, commenter, typed, color, others, caption):
        super().__init__(dict(ev, click_follow=NEVER, click_like=NEVER), media, commenter, typed, color, others)
        self.typed = typed; self.caption = caption

    def targets(self):
        return super().targets()[:2]

    def steps(self, im, t):
        text = [s for t0, s in self.caption if t >= t0][-1]
        lab = text_img(text, GOLD, scale=2, fnt="ps2p")
        ov.panel(im, CX - lab.width // 2 - 6, 82, lab.width + 12, 28, border=GOLD, alpha=1.0)
        paste(im, lab, CX, 87, "mt")


class Reel:
    def __init__(self, cfg, idx, timing=None, cut=2):
        """cut 1: the version approved as a preview. cut 2: after the virality review (config `cut2`): cold open,
        live footage behind and inside the phones, bigger jokes that stay after the freeze."""
        self.cfg, self.ev, self.idx, self.cut = cfg, cfg["events"], idx, cut
        self.replays = FrameIndex.__new__(FrameIndex); self.replays.__dict__.update(idx.__dict__, _cache={})
        self.pal, self.drivers = cfg["palette_hex"], cfg["drivers"]
        self.fx = FX(self.ev, F.plan, F.particles)
        ev, nk = self.ev, cfg["new_kart"]
        others = [(h, c, self.pal[c] if c != "black" else "#C9C6DC") for h, c in cfg["demo_comments"]]
        media = idx.at(self.ev["wheel_off"] - 0.1).img
        self.phone = CodePhone({k: ev[k] for k in ("phone_in", "click_field", "type_keys", "click_post", "phone_out")},
                               media, nk["username"], nk["color"], self.pal[nk["color"]], others,
                               [(0.0, "GRID STILL OPEN"), (cfg_line(cfg, "fl09a"), "COMMENT A COLOR")])
        e2 = dict(phone_in=ev["phone2_in"], click_field=ev["type2_keys"][0] - 0.12, type_keys=ev["type2_keys"],
                  click_post=ev["click2_post"], phone_out=ev["phone2_out"])
        media2 = idx.at(ev["phone_in"] + 1.0).img
        self.phone2 = CodePhone(e2, media2, "your-friend", cfg["code_example"], "#FFD93B", [], [(0.0, "FRIEND'S PHONE"), (cfg_line(cfg, "fl10c"), "UNDER A RACE VIDEO")])
        self.phone2.post_text = "RACE 1 - live from the track"
        self.captions = self.caption_windows(timing)

    def name(self, pid):
        return self.drivers[pid][0]

    def hexof(self, pid):
        return self.pal[self.drivers[pid][1]]

    # ------------------------------------------------------------------------------------ captions
    def caption_windows(self, timing):
        """[(t0, t1, [lines], scale)]: from the recorded take when it exists, else from the time each line is allowed."""
        ends = {p["id"]: p["t1"] for p in (timing or {}).get("lines", [])}
        out = []
        for ln in self.cfg["voice"]["lines"]:
            if ln.get("caption"):
                t1 = ends.get(ln["id"], ln["t"] + 0.85 * ln["max"])
                out.append([ln["t"], t1, ln["caption"].split("|"), ln.get("caption_scale", 2)])
        for a, b in zip(out, out[1:]):
            a[1] = min(a[1] + 0.30, b[0])
        out[-1][1] = self.cfg["duration"]
        if self.cut == 2:                                             # the calm kart gets its silence without leftovers
            for a in out:
                if a[0] < self.ev["calm"][0] < a[1]:
                    a[1] = self.ev["calm"][0]
        return out

    def draw_captions(self, im, t):
        for t0, t1, lines, scale in self.captions:
            if t0 <= t < t1:
                n = sum(len(x) for x in lines); acc = 0
                step = 10 * scale + 1
                y = 474 - step * len(lines)
                for i, s in enumerate(lines):
                    on = t0 + (t1 - 0.30 - t0) * 0.80 * acc / n              # each line pops as it is said
                    acc += len(s)
                    if t >= on:
                        k = ease_out((t - on) / 0.10)
                        last = i == len(lines) - 1
                        img = fit_text(s, GOLD if last else WHITE, 300, styles=[("ps2p", k_) for k_ in range(scale, 1, -1)] + [("silkb", 2), ("ps2p", 1)])
                        paste(im, img, CX, y + i * step + int((1 - k) * 7), "mt")
                return

    # --------------------------------------------------------------------------------------- tags
    def tags(self, im, fr, pids, max_depth=16.0, extra=()):
        """Full usernames above the karts, nearest first; a tag that would touch another one is skipped."""
        boxes = []
        items = sorted([(fr.anchors[f"kart:{p}"], self.name(p), self.hexof(p)) for p in pids if f"kart:{p}" in fr.anchors]
                       + list(extra), key=lambda x: x[0][2])
        for a, name, hx in items:
            if not (0.6 < a[2] < max_depth) or not (-30 <= a[0] < W + 30):
                continue
            lab = text_img(name.upper(), CREAM, fnt="ps2p" if a[2] < (12 if self.cut == 2 else 7) else "silkb", outline=None)
            w, h = lab.width + 8, 15
            x = min(max(a[0], ov.SAFE["left"] + w / 2), ov.SAFE["right"] - w / 2)
            y = min(max(a[1] - 4, 128), 420)
            box = (x - w / 2 - 1, y - h - 1, x + w / 2 + 1, y + 1)
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in boxes):
                continue
            boxes.append(box)
            ov.panel(im, int(x - w / 2), int(y - h), w, h, border=hex_rgb(hx), alpha=1.0, shadow=False)
            paste(im, lab, x, y - h + 2, "mt")

    # ------------------------------------------------------------------------------- freeze cards
    def card(self, im, t, fr):
        for key, c in self.cfg["cards"].items():
            a, b = self.ev[key]
            stay = self.cfg["cut2"]["card_stay"].get(key, 0.0) if self.cut == 2 else 0.0
            if not a <= t < b + stay:
                continue
            pid, u, frozen = c["kart"], t - a, t < b
            col = hex_rgb(self.hexof(pid)) if self.drivers[pid][1] != "black" else LAV
            if frozen and key.endswith("_card"):                          # everything but the star goes flat navy
                m = class_mask(fr, pid)
                x = np.asarray(im).copy()
                lum = x[..., :3].astype(int) @ np.array([3, 6, 1]) // 10
                duo = np.where(lum[..., None] > 150, np.array([52, 48, 108]), np.where(lum[..., None] > 85, np.array([30, 30, 76]), np.array(NAVY)))
                ys, xs = np.nonzero(m)
                if len(ys):                                              # comic rays from behind the kart
                    yy, xx = np.mgrid[0:H, 0:W]
                    ray = np.floor((np.arctan2(yy - ys.mean(), xx - xs.mean()) + math.floor(t * 12) * 0.09) / (2 * np.pi / 22)) % 2 == 0
                    duo = np.where(ray[..., None], np.minimum(duo + 16, 255), duo)
                    o = np.zeros_like(m)                                  # 2 px white outline, sticker style
                    for dy in range(-2, 3):
                        for dx in range(-2, 3):
                            o |= np.roll(np.roll(m, dy, 0), dx, 1)
                    duo = np.where((o & ~m)[..., None], 255, duo)
                x[..., :3] = np.where(m[..., None], x[..., :3], duo)
                im.paste(Image.fromarray(x.astype(np.uint8), "RGBA"))
            k = ease_out(u / 0.09)
            nm = fit_text(self.name(pid).upper(), WHITE, 292)
            big = self.cut == 2
            ln = fit_text(c["line"], INK, 316 if big else 280, styles=((("ps2p", 2), ("silkb", 2)) if big else ()) + (("ps2p", 1), ("silkb", 1)), outline=None)
            dx = int((1 - k) * -120)
            num = text_img(f"KART #{pid:03d}", col, fnt="ps2p")
            paste(im, num, 14 + dx, 82)
            x = np.asarray(im).copy(); y0 = 96
            x[y0:y0 + 30, 0:max(0, nm.width + 26 + dx), :3] = NAVY; x[y0 + 28:y0 + 30, 0:max(0, nm.width + 26 + dx), :3] = col
            im.paste(Image.fromarray(x, "RGBA"))
            paste(im, nm, 14 + dx, y0 + 3)
            if u > 0.06:
                ov.panel(im, 12, y0 + 34, ln.width + 10, ln.height + 6 if big else 16, fill=GOLD, border=INK, alpha=1.0)
                paste(im, ln, 17, y0 + 36)
            return True
        return False

    # ---------------------------------------------------------------------------------- small parts
    def bug(self, im, t):
        """Broadcast bug, top left: this is only the formation lap."""
        ov.panel(im, 12, 80, 128, 15, fill=INK, border=None, alpha=1.0)
        if int(t * 2) % 2 == 0:
            x = np.asarray(im).copy(); x[85:90, 17:22, :3] = RED; im.paste(Image.fromarray(x, "RGBA"))
        paste(im, text_img("LIVE", CREAM, fnt="silkb", outline=None), 25, 82)
        paste(im, text_img("FORMATION LAP", GOLD, fnt="silkb", outline=None), 52, 82)

    def counter(self, im, t, n):
        ov.drivers_counter(im, n, t)

    def ticket(self, im, t):
        """The driver's own code, as a golden ticket."""
        ev = self.ev
        u = t - ev["code_in"]
        if u < 0:
            return
        out = ease_out((t - ev["phone2_in"]) / 0.2) if t > ev["phone2_in"] else 0.0
        y = 112 + int((1 - ease_out(u / 0.18)) * -120) - int(out * 260)
        x, w, h = 22, 292, 104
        ov.panel(im, x, y, w, h, fill=GOLD, border=INK, alpha=1.0)
        a = np.asarray(im).copy()
        for k in range(y + 6, y + h - 4, 8):                                # perforated edges
            if 0 <= k < H - 4:
                a[k:k + 4, x + 5:x + 8, :3] = INK; a[k:k + 4, x + w - 8:x + w - 5, :3] = INK
        im.paste(Image.fromarray(a, "RGBA"))
        if y < -20:
            return
        paste(im, text_img("YOUR DRIVER CODE", INK, fnt="ps2p", outline=None), x + w // 2, y + 10, "mt")
        ov.panel(im, x + 16, y + 28, w - 32, 34, fill=NAVY, border=INK, alpha=1.0, shadow=False)
        code = self.cfg["code_example"]
        if t < ev["code_reveal"]:
            code = "PKC-" + "".join(("7XQ2MK9AZ" if self.cut == 1 or i % 2 else "#?*%#?*%#")[(int(t * 24) + 5 * i) % 9] for i in range(6))   # spins like a slot machine
        paste(im, text_img(code, CYAN, scale=2, fnt="ps2p"), x + w // 2, y + 34, "mt")
        paste(im, text_img("ONE PER KART - CHECK YOUR REPLIES", INK, fnt="silkb", outline=None), x + w // 2, y + 68, "mt")
        paste(im, text_img("GIVE IT TO A FRIEND", RED, fnt="ps2p", outline=None), x + w // 2, y + 84, "mt")

    def boost(self, im, t):
        u = t - self.ev["boost"]
        if u < 0:
            return
        a = np.asarray(im).copy()                                          # speed lines from the edges
        rng = np.random.default_rng(int(t * 20))
        for _ in range(26):
            ang = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(210, 300); L = rng.uniform(40, 120)
            for r in np.arange(r0, r0 + L):
                x, y = int(180 + r * math.cos(ang) * 0.72), int(300 + r * math.sin(ang) * 1.15)
                if 0 <= x < W and 0 <= y < H:
                    a[y, x, :3] = CYAN if rng.random() < 0.3 else WHITE
        im.paste(Image.fromarray(a, "RGBA"))
        k = ease_out(u / 0.10)
        paste(im, text_img("FRIEND", WHITE, scale=3), CX, 104 - int((1 - k) * 30), "mt")
        paste(im, text_img("BOOST!", CYAN, scale=3), CX, 134 - int((1 - k) * 30), "mt")
        nm = text_img(self.name(7).upper(), CREAM, fnt="ps2p")
        if u > 0.25:
            paste(im, nm, CX, 170, "mt")

    def report(self, im, t):
        """Damage report: every driver is on it (worth a pause, a screenshot, a share)."""
        u = t - self.ev["report_in"]
        if u < 0:
            return
        x, y, w = 12, 80, 300
        rep = self.cfg["damage_report"]
        ov.panel(im, x, y, w, 17, fill=RED, border=None, alpha=1.0)
        paste(im, text_img("DAMAGE REPORT", WHITE, fnt="ps2p"), x + 5, y + 2)
        paste(im, text_img("RACE 1 NEXT", WHITE, fnt="silkb", outline=None), x + w - 5, y + 3, "rt")
        for i, pid in enumerate(sorted(rep)):
            if u < 0.06 * i:
                break
            ry = y + 18 + i * 13
            ov.panel(im, x, ry, w, 13, fill=NAVY if i % 2 else (18, 24, 62), border=None, alpha=1.0, shadow=False)
            sw = Image.new("RGBA", (3, 11), (*(hex_rgb(self.hexof(pid)) if self.drivers[pid][1] != "black" else GREY), 255)); paste(im, sw, x + 3, ry + 1)
            f1, f2 = ("ps2p", "ps2p") if self.cut == 2 else ("silkb", "silk")
            paste(im, text_img(self.name(pid).upper(), CREAM, fnt=f1, outline=None), x + 9, ry + 1)
            good = pid in (1, 7, 9, 11)
            paste(im, text_img(rep[pid], CYAN if good else GOLD, fnt=f2, outline=None), x + w - 4, ry + 1, "rt")
        if u > 0.06 * len(rep) + 0.1:
            ry = y + 21 + len(rep) * 13
            on = int(t * 3) % 2 == 0
            ov.panel(im, x, ry, w, 40, fill=CYAN if on else NAVY, border=CYAN, alpha=1.0, shadow=False)
            c = INK if on else CYAN
            paste(im, text_img("#015  YOU?", c, fnt="ps2p", outline=None), x + w // 2, ry + 5, "mt")
            paste(im, text_img("COMMENT A COLOR", c, scale=2, fnt="ps2p", outline=None), x + w // 2, ry + 18, "mt")

    # -------------------------------------------------------------------------------------- replays
    def clip(self, t, clips):
        """Source time of a list of clips {t0, t1, src}: at reel time t play the footage from src on (freezes cut out)."""
        for c in clips:
            if c["t0"] <= t < c["t1"]:
                s = c["src"] + (t - c["t0"])
                for a, b in F.FREEZES:
                    if c["src"] < a <= s:
                        s += b - a
                return s
        return None

    def replay(self, src):
        """A frame of the reel's own footage with its particles, no graphics."""
        fr = self.replays.at(src)
        im = fr.img.copy()
        self.fx.draw(im, self.replays.shot_of(fr), fr.meta["t"], fr.meta, fr.depth)
        return im

    # --------------------------------------------------------------------------------------- frame
    def frame(self, t):
        ev, c2 = self.ev, self.cfg["cut2"]
        if self.cut == 2:
            src = self.clip(t, c2["cold_open"])
            if src is not None:                                       # the voice says "don't crash": everybody crashes
                im = self.replay(src)
                for c in c2["cold_open"][1:]:
                    if 0 <= t - c["t0"] < 0.05:
                        dither_mix(im, WHITE, 0.7)
                self.bug(im, t); self.draw_captions(im, t)
                return im
        fr = self.idx.at(t)
        shot = self.idx.shot_of(fr)
        im = fr.img.copy()
        self.fx.draw(im, shot, fr.meta["t"], fr.meta, fr.depth)
        if self.cut == 2:
            bg = self.clip(t, c2["behind_phones"])
            if bg is not None:
                im = self.replay(bg)
            for ph, key in ((self.phone, "in_phone"), (self.phone2, "in_phone2")):
                src = self.clip(t, c2[key])
                if src is not None:
                    ph.set_media(self.replay(src))
        held = self.card(im, t, fr)
        if not held:
            if shot == "fl_fpv":
                self.tags(im, fr, [p for p, *_ in F.FPV])
            elif shot == "fl_chase":
                self.tags(im, fr, [p for p, *_ in F.CHASE])
            elif shot == "fl_wheel":
                extra = [(fr.anchors["wheel"], "WHEEL  P1", "#FFD93B")] if t >= ev["wheel_leads"] else []
                self.tags(im, fr, [1, 5, 8] if t < ev["wheel_leads"] else [1], extra=extra)
            elif shot == "fl_fly":
                self.tags(im, fr, [4, 13])
            if t < ev["phone_in"]:
                self.bug(im, t)
        if shot == "fl_grid":
            if t >= ev["phone_out"] and "slot" in fr.anchors:
                a = fr.anchors["slot"]; ov.beam(im, t, a, fr.depth, a[2], strength=0.7)
            self.phone.draw(im, t)
        elif shot == "fl_drop":
            a = fr.anchors.get(f"kart:{F.NEW}") or fr.anchors["slot"]
            if t < ev["kart_land"] + 0.12:
                ov.beam(im, t, a, fr.depth, a[2], strength=1.0 if t < ev["kart_land"] else 0.5)
            landed = t >= ev["kart_land"]
            self.counter(im, t, len(self.cfg["real_karts"]) + int(landed))
        elif shot == "fl_code":
            self.ticket(im, t)
            self.phone2.draw(im, t)
        elif shot == "fl_boost":
            self.boost(im, t)
        elif shot == "fl_final":
            self.report(im, t)
        for t0, dur, col in ((c2["cold_open"][-1]["t1"] if self.cut == 2 else -1.0, 0.05, WHITE), (ev["hit"], 0.13, WHITE), (ev["tyres"], 0.08, WHITE), (ev["kart_land"], 0.12, (200, 255, 250)),
                             (ev["boost"], 0.14, CYAN)):
            if 0 <= t - t0 < dur:
                dither_mix(im, col, 1 - (t - t0) / dur)
        self.draw_captions(im, t)
        return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", nargs=2, metavar=("TIMES", "PNG"))
    ap.add_argument("--audio", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cut", type=int, default=2, choices=(1, 2))
    ap.add_argument("--frames", default=None, help="rendered frames directory")
    a = ap.parse_args()
    cfg = F.CFG
    tj = os.path.join(OUT, "audio/timing.json")
    timing = json.load(open(tj)) if os.path.exists(tj) else None
    final = os.path.join(OUT, "anim")
    reel = Reel(cfg, FrameIndex(a.frames or (os.path.join(OUT, "anim_preview") if a.preview or a.stills else final)), timing, a.cut)
    if a.stills:
        ims = [reel.frame(float(x)).convert("RGB") for x in a.stills[0].split(",")]
        c = min(8, len(ims))
        sheet = Image.new("RGB", (W * c, H * ((len(ims) + c - 1) // c)))
        for i, im in enumerate(ims):
            sheet.paste(im, (W * (i % c), H * (i // c)))
        sheet.save(a.stills[1])
        return
    fps, dur = (30 if a.preview else 60), cfg["duration"]
    out = a.out or os.path.join(OUT, "preview.mp4" if a.preview else "formation_lap.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-i", a.audio or os.path.join(OUT, f"audio/mix_cut{a.cut}.wav"), "-map", "0:v", "-map", "1:a", "-vf", f"scale={W * SCALE}:{H * SCALE}:flags=neighbor",
           "-c:v", "libx264", "-preset", "medium", "-crf", "24" if a.preview else "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(round(dur * fps))):
        p.stdin.write(reel.frame(i / fps).convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed ({p.returncode})")
    print("[formation] wrote", out)


if __name__ == "__main__":
    main()
