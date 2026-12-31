"""Lamps, clock, lettering and video of "Beat the lights!" over renders/start_lights (pkc_anim/start_lights.py). When the video is stopped, the clock is the reaction time.

    .venv/bin/python -I pkc_trailer/start_lights.py --stills 0,60 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import functools, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import NAVY, WHITE, paste, text_img  # noqa: E402

arg = PC.arg; FR = arg("--frames", os.path.join(ROOT, "renders/start_lights")); FPS, N, GO, CTA = 30, 322, 36, 288
ROUNDS = [(0, 8, 54), (96, 6, 160), (194, 5, 252)]                                                     # first frame, frames between lamps, lights out
RANK = [(.25, "ALIEN", (255, 60, 165)), (.45, "PRO", (255, 200, 20)), (.70, "DRIVER", (30, 150, 255)), (1.0, "ROOKIE", (60, 200, 90)), (9, "ASLEEP", (170, 176, 200))]


def state(f):
    """Round, lamps lit, frames since lights out (None while waiting)."""
    if f >= CTA:
        return 3, 0, None
    r = max(i for i, (a, _, _) in enumerate(ROUNDS) if f >= a); a, st, out = ROUNDS[r]
    return r + 1, 0 if f >= out else min(5, 1 + (f - a) // st), f - out if out <= f < out + GO else None


@functools.lru_cache(45)
def base(k):
    im = Image.open(os.path.join(FR, f"f_{k:03d}.jpg")).convert("RGB").resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2)); a = np.asarray(im, np.float32) / 255; y = np.linspace(0, 1, 1920)[:, None, None]
    return Image.fromarray((np.clip(a * (1 - .18 * np.clip(y - .7, 0, 1) / .3), 0, 1) * 255).astype(np.uint8)), json.load(open(os.path.join(FR, f"f_{k:03d}.json")))["lamps"]


def lamps(im, L, on):
    r = (L[1][0] - L[0][0]) * 1080 * .39; g = Image.new("RGB", (1080, 1920)); d, e = ImageDraw.Draw(im), ImageDraw.Draw(g)
    for i, (x, y, _) in enumerate(L):
        x, y = x * 1080, y * 1920; lit = i < on; d.ellipse([x - r * 1.14, y - r * 1.14, x + r * 1.14, y + r * 1.14], fill=(6, 8, 16)); d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 28, 30) if lit else (50, 14, 22)); q = r * .45; d.ellipse([x - q, y - q * 1.2, x + q, y + q * .8], fill=(255, 120, 100) if lit else (74, 26, 36))
        if lit:
            e.ellipse([x - r * 1.3, y - r * 1.3, x + r * 1.3, y + r * 1.3], fill=(255, 40, 30))
    return ImageChops.screen(im, g.filter(ImageFilter.GaussianBlur(r * .9))) if on else im


def overlay(f, rd, on, k):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); t = f / FPS; paste(im, text_img("BEAT THE", WHITE, 5), 272, 138, "mm"); paste(im, text_img("LIGHTS!", (255, 214, 40), 8), 274, 203, "mm")
    if f >= CTA:
        o = int(3 * abs(math.sin((f - CTA) / FPS * 4.2))); PC.plate(d, 270, 298 - o, 24 * 17 + 36, 50, (255, 110, 24)); paste(im, text_img("COMMENT YOUR TIME", WHITE, 3, shadow=False), 271, 299 - o, "mm"); return im.resize((1080, 1920), Image.NEAREST)
    PC.plate(d, 270, 298, 24 * 17 + 30, 42, NAVY); paste(im, text_img("TAP AT LIGHTS OUT", WHITE, 3, outline=None, shadow=False), 271, 299, "mm")
    if k is None:
        paste(im, text_img("WAIT..." if on else "", (255, 90, 80), 6), 272, 744, "mm") if on else None
    else:
        s = k / FPS; n, c = next((n, c) for m, n, c in RANK if s <= m); paste(im, text_img(f"{s:.2f}s", WHITE, 9), 274, 744, "mm"); PC.plate(d, 270, 812, 24 * len(n) + 40, 42, c); paste(im, text_img(n, WHITE, 3, shadow=False), 271, 813, "mm")
    for i in range(3):
        PC.plate(d, 270 + (i - 1) * 62, 862, 50, 16, (255, 214, 40) if i < rd else (52, 58, 84), 3)
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    rd, on, k = state(f); im, L = base(0 if k is None else k + 1); im = im.copy()
    if k is None:                                                                                      # the wait: a slow push in and the shake of the engines
        z = 1 + .0006 * (f - (CTA if f >= CTA else ROUNDS[rd - 1][0])); w, h = 1080 / z, 1920 / z; x, y = (1080 - w) / 2 + (1.2 * math.sin(f * 2.1) if on else 0), (1920 - h) * .45; im = lamps(im, L, on).transform((1080, 1920), Image.AFFINE, (1 / z, 0, x, 0, 1 / z, y), Image.BICUBIC)
    else:
        im = lamps(im, L, 0)
    o = overlay(f, rd, on, k); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]          # frame numbers here
    elif "--cover" in sys.argv:
        frame(50).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/start_lights_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(N / FPS), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
