"""Counter, lettering and video of "How late do you swerve?" over renders/swerve_late (pkc_anim/swerve_late.py). When the video is stopped, the counter says how much room was left.

    .venv/bin/python -I pkc_trailer/swerve_late.py --stills 0,60 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import functools, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import NAVY, WHITE, paste, text_img  # noqa: E402

arg = PC.arg; FR = arg("--frames", os.path.join(ROOT, "renders/swerve_late")); FPS, N, CTA, P0, P1, HOLD = 30, 270, 229, 10, 111, 8
ROUNDS = [(0, 1), (118, 2), (187, 3)]                                                                   # first frame, positions per frame
RANK = [(0, "CRASH!", (255, 60, 50)), (2, "INSANE", (240, 32, 44)), (5, "BRAVE", (255, 190, 10)), (9, "SAFE", (31, 191, 85)), (99, "TOO EARLY", (110, 120, 160))]


def state(f):
    """Position on screen and round."""
    if f >= CTA:
        return P0, 3
    r = max(i for i, (a, _) in enumerate(ROUNDS) if f >= a - (8 if i else 0)); a, st = ROUNDS[r]; return min(P1, P0 + max(f - a, 0) * st), r + 1


@functools.lru_cache(110)
def base(p):
    im = Image.open(os.path.join(FR, f"f_{p:03d}.jpg")).convert("RGB").resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2)); a = np.asarray(im, np.float32) / 255; y = np.linspace(0, 1, 1920)[:, None, None]
    return Image.fromarray((np.clip(a * (1 - .22 * np.clip(y - .7, 0, 1) / .3), 0, 1) * 255).astype(np.uint8)), json.load(open(os.path.join(FR, f"f_{p:03d}.json")))["left"]


def overlay(f, left, rd):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); paste(im, text_img("HOW LATE DO", WHITE, 5), 272, 138, "mm"); paste(im, text_img("YOU SWERVE?", (255, 214, 40), 5), 274, 198, "mm")
    if f >= CTA:
        o = int(3 * abs(math.sin((f - CTA) / FPS * 4.2))); PC.plate(d, 270, 284 - o, 24 * 16 + 36, 50, (255, 110, 24)); paste(im, text_img("COMMENT YOUR GAP", WHITE, 3, shadow=False), 271, 285 - o, "mm"); return im.resize((1080, 1920), Image.NEAREST)
    PC.plate(d, 270, 284, 24 * 13 + 30, 42, NAVY); paste(im, text_img("TAP TO SWERVE", WHITE, 3, outline=None, shadow=False), 271, 285, "mm"); n, c = next((n, c) for m, n, c in RANK if left <= m)
    if left > 0:
        paste(im, text_img(f"{left:.2f}m", WHITE, 9), 274, 744, "mm"); PC.plate(d, 270, 812, 24 * len(n) + 40, 42, c); paste(im, text_img(n, WHITE, 3, shadow=False), 271, 813, "mm")
    else:
        paste(im, text_img("CRASH!", (255, 70, 56), 9), 274, 760, "mm")
    for i in range(3):
        PC.plate(d, 270 + (i - 1) * 62, 862, 50, 16, (255, 214, 40) if i < rd else (52, 58, 84), 3)
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    p, rd = state(f); im, left = base(p); im = im.copy()
    if left < 0 and f < CTA:                                                                            # off the track: everything shakes
        k = 20 * math.exp(left / 1.6); im = im.transform((1080, 1920), Image.AFFINE, (.97, 0, 16 + k * math.sin(f * 2.4), 0, .97, 28 + k * math.cos(f * 3.1)), Image.BICUBIC)
    o = overlay(f, left, rd); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]          # frame numbers here
    elif "--cover" in sys.argv:
        frame(56).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/swerve_late_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(N / FPS), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
