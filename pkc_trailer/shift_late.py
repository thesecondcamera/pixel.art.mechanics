"""Rev counter, lettering and video of "When do you shift?" over renders/shift_late (pkc_anim/shift_late.py). When the video is stopped, the needle judges the shift.

    .venv/bin/python -I pkc_trailer/shift_late.py --stills 0,60 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import functools, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import NAVY, WHITE, paste, text_img  # noqa: E402

arg = PC.arg; FR = arg("--frames", os.path.join(ROOT, "renders/shift_late")); FPS, N, CTA, P0, P1, HOLD = 30, 270, 229, 10, 111, 8
ROUNDS = [(0, 1), (118, 2), (187, 3)]                                                                   # first frame, positions per frame
RANK = [(9000, "TOO EARLY", (110, 120, 160)), (12000, "SAFE", (31, 191, 85)), (14000, "FAST", (255, 190, 10)), (15000, "INSANE", (240, 32, 44))]      # below these revs; 15,000 and the engine is gone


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
    """The rev counter: an arc with a green, a yellow and a red part, a needle, the revs and the verdict."""
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); paste(im, text_img("WHEN DO", WHITE, 5), 272, 138, "mm"); paste(im, text_img("YOU SHIFT?", (255, 214, 40), 6), 274, 198, "mm")
    if f >= CTA:
        o = int(3 * abs(math.sin((f - CTA) / FPS * 4.2))); PC.plate(d, 270, 284 - o, 24 * 16 + 36, 50, (255, 110, 24)); paste(im, text_img("COMMENT YOUR RPM", WHITE, 3, shadow=False), 271, 285 - o, "mm"); return im.resize((1080, 1920), Image.NEAREST)
    PC.plate(d, 270, 284, 24 * 12 + 30, 42, NAVY); paste(im, text_img("TAP TO SHIFT", WHITE, 3, outline=None, shadow=False), 271, 285, "mm"); rpm = round((6000 + 9000 * (1 - max(left, 0))) / 50) * 50; n, c = next((n, c) for m, n, c in RANK if rpm < m) if left > 0 else ("BOOM!", (255, 60, 50)); cx, cy, r0, r1 = 270, 806, 128, 156
    d.pieslice([cx - r1 - 8, cy - r1 - 8, cx + r1 + 8, cy + r1 + 8], 176, 364, fill=(5, 6, 15, 235)); val = lambda v: 180 + 180 * (v - 6000) / 10000                                                      # noqa: E731
    for v in range(6000, 16000, 250):
        on = v <= rpm or left <= 0; q = next((q for m, _, q in RANK if v < m), (240, 32, 44)); q = q if on else tuple(int(x * .28) for x in q); k0, k1 = math.radians(val(v) + .7), math.radians(val(v + 250) - .7); d.polygon([(cx + r * math.cos(k), cy + r * math.sin(k)) for r, k in ((r0, k0), (r1, k0), (r1, k1), (r0, k1))], fill=(*q, 255))
    k = math.radians(val(rpm) if left > 0 else 352 + 6 * math.sin(f * 2.7)); u, w = math.cos(k), math.sin(k); d.polygon([(cx + 106 * u - 5 * w, cy + 106 * w + 5 * u), (cx + (r1 + 6) * u, cy + (r1 + 6) * w), (cx + 106 * u + 5 * w, cy + 106 * w - 5 * u)], fill=(255, 255, 255, 255), outline=(5, 6, 15, 255))
    if left > 0:
        paste(im, text_img(f"{rpm:,}", WHITE, 4), cx + 2, cy - 44, "mm"); paste(im, text_img("RPM", (150, 160, 200), 2), cx + 1, cy - 16, "mm"); PC.plate(d, cx, cy + 22, 24 * len(n) + 40, 42, c); paste(im, text_img(n, WHITE, 3, shadow=False), cx + 1, cy + 23, "mm")
    else:
        paste(im, text_img("BOOM!", (255, 70, 56), 7), cx + 2, cy + 6, "mm")
    for i in range(3):
        PC.plate(d, 270 + (i - 1) * 62, 870, 50, 16, (255, 214, 40) if i < rd else (52, 58, 84), 3)
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    p, rd = state(f); im, left = base(p); im = im.copy()
    if left <= 0 and f < CTA:                                                                            # the engine is gone: everything shakes
        k = 26 * math.exp(left * 9); im = im.transform((1080, 1920), Image.AFFINE, (.97, 0, 16 + k * math.sin(f * 2.4), 0, .97, 28 + k * math.cos(f * 3.1)), Image.BICUBIC)
    o = overlay(f, left, rd); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]          # frame numbers here
    elif "--cover" in sys.argv:
        frame(64).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/shift_late_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(N / FPS), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
