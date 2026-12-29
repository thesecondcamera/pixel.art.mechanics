"""Lettering, sound and before/after for the look test of pkc_anim/bench_clunk.py."""
import math
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import park_clunk_audio as A, sfx  # noqa: E402
from pkc_trailer.overlays import WHITE, ease_out, paste, text_img  # noqa: E402

FPS, HIT = 24, 1.75; FR = os.path.join(ROOT, "renders/bench/frames"); YEL = (255, 201, 40)


def frame(f):
    t = f / FPS; im = Image.open(f"{FR}/b_{f:04d}.png").convert("RGBA"); a = np.asarray(im).astype(float); a[..., :3] *= (1 - .55 * np.clip((330 - np.arange(960)) / 330, 0, 1))[:, None, None]; im = Image.fromarray(a.astype(np.uint8), "RGBA"); u = t - HIT
    k = 1 + (.22 * math.exp(-u * 9) if u >= 0 else 0); paste(im, text_img("WHY DOES IT GO", WHITE, 4), 270, 176, "mm"); w = text_img("CLUNK?", YEL, 7); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST)
    if u >= 0:
        w = w.rotate(5 * math.exp(-u * 6) * math.cos(u * 40), expand=True, resample=Image.NEAREST)
    paste(im, w, 270, 246, "mm"); return im.convert("RGB").resize((1080, 1920), Image.LANCZOS)


def main(out, n=96):
    if n == 1:
        return frame(int(out.split("@")[1])).save(out.split("@")[0])
    N = 4 * 48000; bus = np.zeros(N + 48000); put = lambda t, x: bus.__setitem__(slice(int(t * 48000), int(t * 48000) + len(x)), bus[int(t * 48000):int(t * 48000) + len(x)] + x)
    t = .1
    while t < HIT - .15:
        k = t / HIT; put(t, sfx.norm(sfx.sweep(300 + 90 * k, 170, .30) * sfx.decay(.30, .12) + .6 * sfx.band(sfx.noise(.30), 500, 1800) * sfx.decay(.30, .08), -26 + 9 * k)); t += .42 - .2 * k
    put(HIT, A.clunk(-4)); put(HIT + .28, sfx.tap(-18)); put(HIT + .5, sfx.tap(-23)); w = "/tmp/bench.wav"; sf.write(w, np.stack([bus[:N]] * 2, 1), 48000)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", w, "-c:a", "aac", "-b:a", "128k", "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "16", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(n):
        p.stdin.write(np.asarray(frame(f)).tobytes())
    p.stdin.close(); p.wait()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 96)
