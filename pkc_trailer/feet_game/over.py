"""Film of the feet game: village lap, wheel, feet, falling blocks and lettering.

    .venv/bin/python -I pkc_trailer/feet_game/over.py DIR --stills 0,100 OUT | --video OUT.mp4 | --cover OUT.jpg     (DIR: plan.json and out/ of the browser film)"""
from __future__ import annotations
import functools, glob, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import NAVY, WHITE, paste, text_img  # noqa: E402

D = sys.argv[1]; P = json.load(open(os.path.join(D, "plan.json"))); N, BEAT, EV, RUN, FPS = P["N"], P["beat"], P["ev"], P["run"], 30; LAST = P["last"] * BEAT; ART = os.path.join(ROOT, "renders/kart_feet")
SPLIT, FEET, HIT, LEAD, WY = 800, 940, 1130, 3.5 * BEAT, 318                                         # end of the view, top of the feet picture, line of the targets, seconds of warning, top of the wheel
COL = {"B": ((255, 52, 60), (120, 14, 28)), "G": ((40, 224, 104), (8, 92, 48))}; CX = {"B": (430, 362), "G": (650, 718)}; W = (150, 236)
SEAM = Image.fromarray(np.repeat((np.clip((np.arange(1080) - 455) / 170, 0, 1) * 255).astype(np.uint8)[None], 1040, 0))
ST = {}
for p in glob.glob(os.path.join(D, "out/st_*.json")):
    a = int(os.path.basename(p)[3:7]); ST.update({a + i: q[0] for i, q in enumerate(json.load(open(p)))})
SAY = [(5 * BEAT, 8 * BEAT, "HOLD IT!", "G"), (9 * BEAT, 10.3 * BEAT, "BRAKE!", "B"), (10.5 * BEAT, 12.5 * BEAT, "GO GO GO!", "G"), (20 * BEAT, 21.7 * BEAT, "TWICE!", "B"), (22 * BEAT, 25.4 * BEAT, "FULL GAS!", "G"), (32 * BEAT, 33.7 * BEAT, "AGAIN!", "B"), (38 * BEAT, 39.2 * BEAT, "FASTER!", "B"), (44 * BEAT, 47.4 * BEAT, "DON'T LIFT!", "G"), (48 * BEAT, 49.7 * BEAT, "LAST ONE!", "B")]
ease = lambda x: 1 - (1 - min(1, max(0, x))) ** 3                                                     # noqa: E731


def steer(f):
    k = [ST.get(min(max(f + i, 0), N - 1), 0) for i in range(-3, 4)]; return max(-38, min(38, -sum(k) / 7 * 62))


@functools.lru_cache(None)
def art(n):
    return Image.open(os.path.join(ART, n)).convert("RGBA" if n[0] == "w" else "RGB")


def screen_quad(a):
    """Corners of the little screen on the wheel, in the wheel picture (same camera as kart_feet.py)."""
    t, r = math.radians(-22), math.radians(a); q = []; cam = np.array((0, -4.6, 1.75)); fw = np.array((0, -.2, -.33)) - cam; fw = fw / np.linalg.norm(fw); rt = np.cross(fw, (0, 0, 1)); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
    for x, z in ((-.50, .41), (.50, .41), (.50, -.07), (-.50, -.07)):
        x1, y1, z1 = x * math.cos(r) + z * math.sin(r), -.262, -x * math.sin(r) + z * math.cos(r); y2, z2 = y1 * math.cos(t) - z1 * math.sin(t), y1 * math.sin(t) + z1 * math.cos(t); d = np.array((x1, y2, z2)) - cam; k = 38 / 36 * 1080 / d.dot(fw); q.append((540 + d.dot(rt) * k, 360 - d.dot(up) * k))
    return q


def warp(im, quad, size):
    A = []; w, h = im.size
    for (x, y), (u, v) in zip(quad, ((0, 0), (w, 0), (w, h), (0, h))):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return im.transform(size, Image.PERSPECTIVE, np.linalg.solve(np.array(A, float), np.array([c for p in ((0, 0), (w, 0), (w, h), (0, h)) for c in p], float)), Image.BICUBIC)


def dash(f):
    v, g = RUN[f][1], RUN[f][3]; im = Image.new("RGBA", (200, 96), (6, 10, 18, 255)); d = ImageDraw.Draw(im); k = (v - 17) / 22; rev = min(1, .35 + .65 * ((k * 2.3) % 1) * (.6 + .4 * g)); paste(im, text_img(str(round(v * 3.3)), WHITE, 5, outline=None, shadow=False), 74, 58, "mm"); paste(im, text_img("KM/H", (120, 220, 255), 1.5 if 0 else 2, outline=None, shadow=False), 164, 74, "mm")
    for i in range(12):
        on = i / 12 < rev; c = (40, 224, 104) if i < 7 else (255, 200, 20) if i < 10 else (255, 52, 60); d.rectangle([8 + i * 15.6, 8, 20 + i * 15.6, 24], fill=c if on else tuple(x // 6 for x in c))
    return im


def quad(k, t0, t1, f0=1.0):
    """Piece of a lane between two distances from the target (0 = target, 1 = top), half size."""
    p = []
    for u, s in ((t0, -1), (t0, 1), (t1, 1), (t1, -1)):
        y = HIT + (SPLIT - HIT) * u; c = CX[k][1] + (CX[k][0] - CX[k][1]) * u; w = (W[1] + (W[0] - W[1]) * u) * f0; p.append(((c + s * w / 2) / 2, y / 2))
    return p


def lanes(im, d, f):
    t = f / FPS
    for k in "BG":
        on = RUN[f][2 if k == "B" else 3]; d.polygon(quad(k, 0, 1), fill=(*[int(c * .55) for c in COL[k][1]], 205)); q = quad(k, 0, 1)
        for a, b in ((0, 3), (1, 2)):
            d.line([q[a], q[b]], fill=(*COL[k][0], 150), width=2)
        for e in EV:
            if e["k"] != k or e["z"] < t - .02 or e["a"] > t + LEAD:
                continue
            u0, u1 = max(0, (e["a"] - t) / LEAD), min(1, max(0, (e["z"] - t) / LEAD)); d.polygon(quad(k, u0, u1, .86), fill=(*COL[k][0], 255)); d.polygon(quad(k, u0, min(u1, u0 + .035), .86), fill=(255, 255, 255, 255))
            if e["a"] > t and u0 < .93:                                                              # the word rides on the front of the block
                y = (HIT + (SPLIT - HIT) * (u0 + .10)) / 2; c = (CX[k][1] + (CX[k][0] - CX[k][1]) * (u0 + .1)) / 2
                if u1 - u0 > .14:
                    paste(im, text_img({"B": "BRAKE", "G": "GAS"}[k], WHITE, 2, shadow=False), round(c), round(y), "mm")
        cx, cy = CX[k][1] / 2, HIT / 2; s = 1 + .07 * on; w, h = 122 * s, 44 * s
        if on:
            g = Image.new("RGBA", im.size); G = ImageDraw.Draw(g); [G.rectangle([cx - w / 2 - i * 5, cy - h / 2 - i * 5, cx + w / 2 + i * 5, cy + h / 2 + i * 5], fill=(*COL[k][0], 40)) for i in range(4, 0, -1)]; im.alpha_composite(g)
        PC.plate(d, cx, cy, int(w), int(h), COL[k][0] if on else NAVY); paste(im, text_img({"B": "BRAKE", "G": "GAS"}[k], WHITE if on else COL[k][0], 3, shadow=False), round(cx) + 1, round(cy) + 1, "mm")
        for e in EV:                                                                                # a ring of squares when a block lands
            a = t - e["a"]
            if e["k"] == k and 0 <= a < .30:
                for i in range(10):
                    an = i * math.pi / 5 + .3; r = 1 + ease(a / .30) * .9; x, y, z = cx + math.cos(an) * 66 * r, cy + math.sin(an) * 30 * r, 5 * (1 - a / .30) + 1; d.rectangle([x - z, y - z, x + z, y + z], fill=(255, 255, 255, 255) if i % 2 else (*COL[k][0], 255))


def overlay(f):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); t = f / FPS; end = t > LAST - .06
    lanes(im, d, f); d.rectangle([0, SPLIT // 2 - 4, 540, SPLIT // 2 + 3], fill=(5, 6, 15, 255)); d.rectangle([0, SPLIT // 2 - 2, 540, SPLIT // 2 + 1], fill=(255, 110, 24, 255))
    hits = sum(e["a"] <= t for e in EV); s = f"{hits}/{len(EV)}"; PC.plate(d, 62, 428, 24 * len(s) * 2 // 3 + 26, 34, NAVY); paste(im, text_img(s, (255, 214, 40), 2, shadow=False), 63, 429, "mm")
    if end:
        u = t - LAST; paste(im, text_img("HOW MANY", WHITE, 6), 272, 128, "mm"); paste(im, text_img(f"OUT OF {len(EV)}?", (255, 214, 40), 5), 273, 188, "mm")
        if u > .80:
            o = int(3 * abs(math.sin(u * 4.2))); PC.plate(d, 270, 246 - o, 24 * 16 + 36, 50, (255, 110, 24)); paste(im, text_img("SEND TO A FRIEND", WHITE, 3, shadow=False), 271, 247 - o, "mm")
    elif t < 4.7 * BEAT + .9 * 0:
        paste(im, text_img("FEET ON", WHITE, 7), 272, 124, "mm"); paste(im, text_img("THE FLOOR", (255, 214, 40), 6), 273, 190, "mm"); PC.plate(d, 270, 246, 24 * 14 + 30, 42, NAVY); paste(im, text_img("YOU'RE DRIVING", WHITE, 3, outline=None, shadow=False), 271, 247, "mm")
    else:
        for a, z, w, k in SAY:
            if a <= t < z:
                q = ease((t - a) / .12); o = text_img(w, COL[k][0], 6 if len(w) < 10 else 5); o = o.resize((max(1, int(o.width * (.6 + .4 * q))), max(1, int(o.height * (.6 + .4 * q)))), Image.NEAREST); paste(im, o, 272, 112, "mm")
    return im.resize((1080, 1920), Image.NEAREST)


def frame(f):
    f = min(f, N - 1); t = f / FPS; im = Image.new("RGB", (1080, 1920), (4, 8, 22)); im.paste(Image.open(os.path.join(D, f"out/{f:04d}.jpg")).convert("RGB"), (0, 0)); a = steer(f); n = int(round(a / 5) * 5); w = art(f"wheel_{n:+03d}.png"); bob = round(3 * math.sin(f * 1.9) + 10 * RUN[f][2] - 4 * RUN[f][3])
    w = w.copy(); s = warp(dash(f), screen_quad(n), w.size); w.alpha_composite(s); w = w.rotate(-(a - n), Image.BICUBIC, center=(540, 250)); w = w.resize((950, 633), Image.LANCZOS); im.paste(w, (65, WY + bob), w)
    pick = lambda k: art("feet_%.2f.png" % (round(k * 4) / 4))                                       # noqa: E731
    foot = pick(RUN[f][2]).copy(); foot = Image.composite(pick(RUN[f][3]), foot, SEAM); im.paste(Image.new("RGB", (1080, 1920 - SPLIT), foot.getpixel((540, 4))), (0, SPLIT)); im.paste(foot, (0, FEET)); o = overlay(f); im.paste(o, (0, 0), o); return im


if __name__ == "__main__":
    arg = PC.arg
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(int(x)).save(os.path.join(out, f"s_{int(x):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(8).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders/feet_game_mix.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "12M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", str(N / FPS), "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())
