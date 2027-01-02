"""Lettering and video of "Count the blue karts".

    .venv/bin/python -I pkc_trailer/duck_count/over.py DIR --stills 0,100 OUT | --video OUT.mp4 | --cover OUT.jpg     (DIR: info.json and out/)"""
from __future__ import annotations
import glob, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import NAVY, WHITE, paste, text_img  # noqa: E402

D = sys.argv[1]; I = json.load(open(os.path.join(D, "info.json"))); N, FPS = I["N"], 30; GOLD, BLUE = (255, 214, 40), (86, 150, 255); ST = {}
for p in glob.glob(os.path.join(D, "out/st_*.json")):
    a = int(os.path.basename(p)[3:7]); ST.update({a + i: q for i, q in enumerate(json.load(open(p)))})
ease = lambda x: 1 - (1 - min(1, max(0, x))) ** 3                                                     # noqa: E731


def big(im, s, c, k, y, u=1.0):
    o = text_img(s, c, k); q = .6 + .4 * ease(u / .14); paste(im, o.resize((max(1, int(o.width * q)), max(1, int(o.height * q))), Image.NEAREST), 272, y, "mm")


def overlay(f):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); t = f / FPS
    if t < 7.9:
        big(im, "COUNT THE", WHITE, 5, 134); big(im, "BLUE KARTS", BLUE, 6, 194)
        if t < 3:
            PC.plate(d, 270, 252, 24 * 11 + 30, 42, NAVY); paste(im, text_img("DON'T BLINK", GOLD, 3, outline=None, shadow=False), 271, 253, "mm")
    elif t < 9:
        big(im, "GOT YOUR", WHITE, 6, 136, t - 7.9); big(im, "NUMBER?", GOLD, 7, 204, t - 7.9)
    elif t < 11:
        big(im, "IT'S", WHITE, 6, 134, t - 9); big(im, str(I["blues"]), BLUE, 15, 236, t - 9.06)
    elif t < 12.65:
        big(im, "HOW DID", WHITE, 6, 136, t - 11); big(im, "YOU MISS", GOLD, 6, 200, t - 11)
    elif t < 15.2:
        big(im, "THE", WHITE, 6, 130, t - 12.65); big(im, "DUCK?!", GOLD, 9, 210, t - 12.65); u = t - 12.65
        if u < 2.3 and f in ST:                                                                   # square pixels in a ring around the driver
            x, y, z, on = ST[f][I["duck"]]; r = 78 * (1.5 - .5 * ease(u / .25)) + 4 * math.sin(u * 9)
            for i in range(20):
                a = i * math.pi / 10 + u * 1.4; X, Y = x / 2 + r * math.cos(a), y / 2 + r * math.sin(a); d.rectangle([X - 6, Y - 6, X + 6, Y + 6], fill=(5, 6, 15, 255)); d.rectangle([X - 4, Y - 4, X + 4, Y + 4], fill=(255, 110, 24, 255) if i % 2 else (255, 255, 255, 255))
    else:
        u = t - 15.2; big(im, "GO BACK", WHITE, 6, 134, u); big(im, "AND LOOK", GOLD, 6, 198, u)
        if u > 1.5:
            o = int(3 * abs(math.sin(u * 4.2))); PC.plate(d, 270, 260 - o, 24 * 16 + 36, 50, (255, 110, 24)); paste(im, text_img("SEND TO A FRIEND", WHITE, 3, shadow=False), 271, 261 - o, "mm")
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    im = Image.open(os.path.join(D, f"out/{min(f, N - 1):04d}.jpg")).convert("RGB"); o = overlay(f); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    arg = PC.arg
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(6).save(arg("--cover"), quality=92)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/duck_count_mix.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "12M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", str(N / FPS), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
