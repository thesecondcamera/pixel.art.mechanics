"""Film and lettering of "Follow your kart" over renders/spin_cups (pkc_anim/spin_cups.py); the shuffle is in spin_plan.py.

    .venv/bin/python -I pkc_trailer/spin_cups.py --stills 0,60 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]   (stills in frames)"""
from __future__ import annotations
import functools, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import INK, NAVY, WHITE, paste, text_img  # noqa: E402
from pkc_trailer.spin_plan import END, FIRST, FPS, LEVELS, N, START, steps, turned, cell_xy, P  # noqa: E402

arg = PC.arg; FR = arg("--frames", os.path.join(ROOT, "renders/spin_cups")); DUR = 30.0; FN = round(DUR * FPS); W, H = 1080, 1920
OFF, PICK, SHOW = 3.25, 23.1, 27.3; STEPS = steps(); GOLD, ORANGE, BG = (255, 214, 40), (255, 122, 28), np.array((9, 10, 24), np.float32)
NAMES = ["", "LIGHTS OUT", "FASTER", "IT FAKES", "FLOOR SPINS", "FLAT OUT!"]
ss = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0), 1))                               # noqa: E731


@functools.lru_cache(24)
def img(name):
    a = np.asarray(Image.open(os.path.join(FR, name + ".jpg")).convert("RGB"), np.float32); n = a.shape[0]; e = (np.abs(np.arange(n) / n - .5)) ** 4; e = np.clip((.5 - (e[:, None] + e[None]) ** .25) / .115, 0, 1); m = (e * e * (3 - 2 * e))[..., None]; return a * m + BG * (1 - m)


@functools.lru_cache(1)
def cells():
    return {(int(k[0]), int(k[1])): (v[0], 1 - v[1]) for k, v in json.load(open(os.path.join(FR, "cells.json"))).items()}


def between(a, b, w):
    """A moment between two rendered frames: both are moved along the optical flow, so nothing looks doubled."""
    import cv2
    g = [cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY) for x in (a, b)]; D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F, G = D.calc(g[0], g[1], None), D.calc(g[1], g[0], None); n = a.shape[0]; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    mv = lambda im, f, q: cv2.remap(im, xx - f[..., 0] * q, yy - f[..., 1] * q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)                                   # noqa: E731
    return mv(a, F, w) * (1 - w) + mv(b, G, 1 - w) * w


def arena(t):
    """The sixteen karts at this moment: a rendered frame, or two mixed."""
    lit = t < OFF + .25; x, name = 0.0, None
    for a, d, k, s, f, n in STEPS:
        if a <= t < a + d:
            v = (t - a) / d; u = .42 * math.sin(math.pi * v) ** 2 if f else ss(v); x = (u if s > 0 else 1 - u) * N; name = k
    def get(i):
        i = int(i) % N; return img(("lit0" if t < STEPS[0][0] + STEPS[0][1] * .5 else "lit1") if lit and i == 0 else "rest" if i == 0 else f"{'lit' if lit else name}_{i:02d}")
    i = 2 * math.floor(x / 2); w = (x - i) / 2; im = get(i) if w < .04 else between(get(i), get(i + 2), w)
    if lit and t > OFF:
        q = ss((t - OFF) / .22); im = im * (1 - q) + img("rest") * q
    if t >= SHOW:
        q = ss((t - SHOW) / .2); cx, cy = cells()[END]; n = im.shape[0]; yy, xx = np.mgrid[0:n, 0:n] / n; m = np.clip(1.5 - np.hypot(xx - cx, yy - cy) / .085, 0, 1)[..., None]; im = im * (1 - q) + img("lit9") * (.34 + .66 * m) * q
    return im


def view(t):
    """Zoom, roll (radians) and the point of the arena that sits in the middle of the frame."""
    th = 2 * math.pi * ss((t - 15.5) / (22.9 - 15.5)); rest = 1.215 / (abs(math.cos(th)) + abs(math.sin(th))) ** .88; up = ss((t - .25) / 1.45); c = cells()[START]
    z = 2.35 + (rest - 2.35) * up; cx, cy = c[0] + (.5 - c[0]) * up, c[1] + (.505 - c[1]) * up
    if t >= PICK:
        z *= 1 + .025 * ss((t - PICK) / 4)
    return z, th, cx, cy


CX, CY = 540, 1075


def to_screen(p, V, n):
    z, th, cx, cy = V; z *= 1152 / n; dx, dy = (p[0] - cx) * n * z, (p[1] - cy) * n * z; return CX + dx * math.cos(th) - dy * math.sin(th), CY + dx * math.sin(th) + dy * math.cos(th)


def overlay(t, V, n):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); lv = sum(t >= a - .35 for a, _, _ in LEVELS) - 1; lv = max(lv, 1)
    if t >= PICK:
        for i, c in enumerate(sorted(cells(), key=lambda c: (-c[1], c[0]))):
            k = ss((t - PICK - .35 - i * .025) / .15)
            if k <= 0:
                continue
            x, y = to_screen(cells()[c], V, n); x, y = x / 2, y / 2 + 4; on = t >= SHOW and c == END; y -= 36 * on
            if t >= SHOW and not on:
                continue
            s = 3 if on else 2; r = (21 if on else 15) * k; PC.plate(d, int(x), int(y), int(2 * r + 2), int(2 * r), ORANGE if on else NAVY, 2); paste(im, text_img(str(i + 1), WHITE, s, outline=INK if on else None, shadow=False), int(x) + 1, int(y) + 1, "mm")
    if t < OFF:
        paste(im, text_img("DON'T LOSE", WHITE, 5), 272, 138, "mm"); paste(im, text_img("YOUR KART", GOLD, 6), 274, 203, "mm")
    elif t < PICK:
        a = LEVELS[lv][0] - .35 if lv > 1 else OFF; o = 1 + .25 * math.exp(-(t - a) * 9); paste(im, text_img(f"LEVEL {lv}", WHITE, 4), 272, 130, "mm"); w = text_img(NAMES[lv], (GOLD, GOLD, GOLD, GOLD, (255, 110, 60))[lv - 1] if lv else GOLD, 5); w = w.resize((int(w.width * min(o, 528 / w.width)), int(w.height * min(o, 528 / w.width))), Image.NEAREST); paste(im, w, 274, 190, "mm")
        for i in range(5):
            PC.plate(d, 270 + (i - 2) * 62, 238, 52, 14, GOLD if i < lv - 1 else (ORANGE if i == lv - 1 else (44, 50, 82)), 2)
    elif t < SHOW:
        paste(im, text_img("WHICH ONE", WHITE, 5), 272, 138, "mm"); paste(im, text_img("IS YOURS?", GOLD, 6), 274, 203, "mm"); PC.plate(d, 270, 262, 24 * 13 + 34, 42, ORANGE); paste(im, text_img("PICK A NUMBER", WHITE, 3, shadow=False), 271, 263, "mm"); q = 1 - (t - PICK) / (SHOW - PICK); w = int(346 * q); d.rectangle([97, 292, 97 + 346, 300], fill=(*INK, 255)); d.rectangle([97, 292, 97 + w, 300], fill=(*GOLD, 255))
    else:
        paste(im, text_img("DID YOU", WHITE, 5), 272, 138, "mm"); paste(im, text_img("GET IT?", GOLD, 7), 274, 203, "mm"); o = int(3 * abs(math.sin((t - SHOW) * 4.2))); PC.plate(d, 270, 268 - o, 516, 42, ORANGE); paste(im, text_img("WHICH LEVEL LOST YOU?", WHITE, 3, shadow=False), 271, 269 - o, "mm")
    return im.resize((W, H), Image.NEAREST)


def frame(f):
    t = f / FPS; a = arena(t); n = a.shape[0]; V = view(t); z, th, cx, cy = V; z *= 1152 / n; c, s = math.cos(th) / z, math.sin(th) / z
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).transform((W, H), Image.AFFINE, (c, s, cx * n - c * CX - s * CY, -s, c, cy * n + s * CX - c * CY), Image.BICUBIC, fillcolor=tuple(int(v) for v in BG))
    im = im.filter(ImageFilter.UnsharpMask(1.8, 80, 2)); x = np.asarray(im, np.float32) / 255; q = np.asarray(im.resize((270, 480), Image.BOX), np.float32) / 255; hot = q * np.clip((q.max(2) - .78) / .2, 0, 1)[..., None] * np.clip((q.max(2) - q.min(2)) * 3, .15, 1)[..., None]
    g = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8)).resize((W, H), Image.BICUBIC); x = 1 - (1 - np.clip(x * 1.12, 0, 1)) * (1 - np.asarray(g, np.float32) / 255 * .8); y = np.linspace(0, 1, H)[:, None, None]; x *= 1 - .72 * (1 - ss((t - .5) / 1.1)) * np.clip((.30 - y) / .12, 0, 1); im = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)); o = overlay(t, V, n); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(0).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/spin_cups_mix.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", f"{DUR:.4f}", "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(FN), 6):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
