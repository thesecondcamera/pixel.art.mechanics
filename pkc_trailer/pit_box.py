"""Lettering, outline and video of "Stop it in the box!" over renders/pit_box (pkc_anim/pit_box.py). When the video is stopped on the right frame the outline is green and says PERFECT!

    .venv/bin/python -I pkc_trailer/pit_box.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import functools, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import INK, NAVY, WHITE, paste, text_img  # noqa: E402

arg = PC.arg; FR = arg("--frames", os.path.join(ROOT, "renders/pit_box")); FPS, N, MID = 30, 324, 30; CTA = 9.42
PASS = [(0, 1, 8, 1), (60, 1, 6, 1), (142, 2, 4, 2), (204, 5, 5, 3), (270, 10, 10, 4)]                      # first frame, positions per frame, first position, level
NAME = {1: "ROOKIE", 2: "DRIVER", 3: "PRO", 4: "ALIEN"}; COL = {1: (60, 200, 90), 2: (30, 150, 255), 3: (255, 200, 20), 4: (255, 60, 165)}


def where(f):
    """Position of the kart (None when the box is empty) and the level on screen."""
    lv, pos = 1, None
    for f0, st, p0, v in PASS:
        if f >= f0 - (22 if v > 1 else 0):
            lv = v
        p = p0 + (f - f0) * st
        if f >= f0 and p <= 60:
            pos = p
    return pos, lv


@functools.lru_cache(70)
def plate_img(p):
    im = Image.open(os.path.join(FR, "empty.jpg" if p is None else f"p_{p:03d}.jpg")).convert("RGB").resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2)); a = np.asarray(im, np.float32) / 255; y = np.linspace(0, 1, 1920)[:, None, None]
    return Image.fromarray((np.clip(a * (1 - .22 * np.clip(.42 - y, 0, 1) / .42) * (1 - .25 * np.clip(y - .72, 0, 1) / .28), 0, 1) * 255).astype(np.uint8))


@functools.lru_cache(2)
def outline(hit):
    m = Image.open(os.path.join(FR, "kart.png")).split()[3].resize((1080, 1920)).point(lambda v: 255 if v > 110 else 0); m = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9)); big = m.filter(ImageFilter.MaxFilter(13)); a = np.asarray(big, int) - np.asarray(m.filter(ImageFilter.MaxFilter(3)), int); e = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); g = e.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, int(v * 1.7))); c = (70, 255, 110) if hit else (255, 255, 255)
    o = Image.new("RGBA", (1080, 1920)); o.paste((*((70, 255, 110) if hit else (40, 200, 255)), 255), (0, 0), g); o.paste((*c, 255), (0, 0), e); return o


def overlay(f, pos, lv):
    t = f / FPS; im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); paste(im, text_img("STOP IT IN", WHITE, 5), 272, 138, "mm"); paste(im, text_img("THE BOX!", (255, 214, 40), 7), 274, 200, "mm")
    if t < CTA:
        o = int(3 * abs(math.sin(t * 5))); PC.plate(d, 270, 288 - o, 24 * 15 + 30, 42, NAVY); paste(im, text_img("HOLD THE SCREEN", WHITE, 3, outline=None, shadow=False), 271, 289 - o, "mm")
    else:
        o = int(3 * abs(math.sin((t - CTA) * 4.2))); PC.plate(d, 270, 288 - o, 24 * 18 + 36, 50, (255, 110, 24)); paste(im, text_img("COMMENT YOUR LEVEL", WHITE, 3, shadow=False), 271, 289 - o, "mm")
    f0 = next(a for a, _, _, v in PASS[::-1] if v == lv); k = 1 + .35 * math.exp(-max(f - f0 + 22, 0) / 4) * (lv > 1); w = text_img(f"LEVEL {lv}", COL[lv], 6); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST); paste(im, w, 272, 730, "mm"); paste(im, text_img(NAME[lv], WHITE, 3), 272, 780, "mm")
    for i in range(1, 5):
        x = 270 + (i - 2.5) * 62; PC.plate(d, int(x), 826, 50, 18, COL[i] if i <= lv else (52, 58, 84), 3)
    if pos == MID:
        PC.plate(d, 270, 372, 24 * 8 + 34, 44, (30, 160, 70)); paste(im, text_img("PERFECT!", WHITE, 3, outline=None, shadow=False), 271, 373, "mm")
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    pos, lv = where(f); im = plate_img(pos).copy(); o = outline(pos == MID); im.paste(o, (0, 0), o); v = overlay(f, pos, lv); im.paste(v, (0, 0), v); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]          # frame numbers here
    elif "--cover" in sys.argv:
        frame(PASS[1][0] + 30).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/pit_box_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(N / FPS), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
