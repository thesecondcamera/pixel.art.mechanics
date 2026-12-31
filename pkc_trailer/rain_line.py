"""Lines, rain, lettering and video of "Which line in rain?" over renders/rain_line (pkc_anim/rain_line.py).
Up to T_TOP the frames are rendered. After it one plate stands still and the three lines are drawn here, on the ground plane, under the kart.

    .venv/bin/python -I pkc_trailer/rain_line.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
from __future__ import annotations
import functools, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import pass_choice as PC  # noqa: E402
from pkc_trailer.overlays import INK, NAVY, WHITE, ease_out, paste, text_img  # noqa: E402

arg = PC.arg; FR = arg("--frames", os.path.join(ROOT, "renders/rain_line")); FPS, N = 30, 326; DUR = N / FPS; RISE, TOP, CTA = 2.3, 3.0, 9.15; LAST = round(TOP * FPS)
GROW = {"A": (3.05, 4.5), "B": (4.9, 6.6), "C": (7.2, 8.6)}; SAY = {"A": "RACING LINE", "B": "WIDE OUTSIDE", "C": "TIGHT INSIDE"}; COL = PC.COL; plate, badge, tag = PC.plate, PC.badge, PC.tag; W, H = 1080, 1920
TITLE, ANIM, MIX, HOW, ORDER = ("WHICH LINE IN", 4, "RAIN?", 9), "rain_line", "rain_line_mix.wav", 1.74, "CAB"; WET = True             # pkc_trailer/defend.py sets its own
YOUDY = 52; SPOT = {"A": (-7.35, -3.0), "B": (6.6, 7.0), "C": (3.8, -1.2)}


def spline(pts):
    src = open(os.path.join(ROOT, "pkc_anim/pass_choice.py")).read(); a = src.index("def spline"); ns = {"np": np}; exec(src[a:src.index("LINES = ")], ns); return ns["spline"](pts)          # that module needs Blender


def points():
    src = open(os.path.join(ROOT, f"pkc_anim/{ANIM}.py")).read(); a = src.index("PTS = {"); ns = {}; exec(src[a:src.index("\n}", a) + 2], ns); return ns["PTS"]


@functools.lru_cache(1)
def still():
    """The plate, the kart's mask, and for each line two maps: metres along it and metres beside it."""
    j = json.load(open(os.path.join(FR, f"f_{LAST:04d}.json"))); A = []
    for (x, y), (u, v) in j["ground"]:
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
    M = np.linalg.svd(np.array(A))[2][-1].reshape(3, 3); inv = np.linalg.inv(M); yy, xx = np.mgrid[0:H, 0:W]; q = np.stack([(xx + .5) / W, (yy + .5) / H, np.ones((H, W))], -1) @ inv.T; g = q[..., :2] / q[..., 2:]; maps = {}
    for k, v in points().items():
        P, s = spline(v); lo = (g[..., 1] > -48) & (g[..., 1] < 13) & (abs(g[..., 0]) < 14); d, i = cKDTree(P).query(g[lo], distance_upper_bound=1.5); ok = np.isfinite(d); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.full((H, W), -1., np.float32); D = np.full((H, W), 9., np.float32); i2 = np.where(ok, i, 0); along = ((g[lo] - P[i2]) * T[i2]).sum(1); S[lo] = np.where(ok, s[i2] + along, -1); D[lo] = np.where(ok, d, 9); n = P[:, 1].argmax(); maps[k] = (S, D, float(np.interp(-10.0, P[:n, 1], s[:n])), float(s[np.where(P[:, 1] > -40)[0][-1]]), P, s)
    base = np.asarray(Image.open(os.path.join(FR, f"f_{LAST:04d}.jpg")).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255; mask = np.asarray(Image.open(os.path.join(FR, "kart.png")).resize((W, H), Image.LANCZOS), np.float32)[..., 3:] / 255
    return base, mask, maps, M, j


def ground(M, p):
    q = M @ np.array([*p, 1]); return q[0] / q[2] * 540, q[1] / q[2] * 960


def scene(t):
    base, mask, maps, M, j = still(); im = base.copy(); on = [q for q in "ABC" if GROW[q][0] <= t < GROW[q][1] + .25]; heads = {}
    for i, k in enumerate("ABC"):
        S, D, cut, end, P, s = maps[k]; a, b = GROW[k]; u = min(max((t - a) / (b - a), 0), 1); h = cut + (end - cut) * u * u * (3 - 2 * u); pw = (1.2 if k in on else .5) if on else 1.0
        if t >= CTA:
            pw = 1 + .3 * max(0, math.sin((t - CTA) * 2 * math.pi / 1.5 - i * 2.094))
        lit = np.clip((h - S) / .05 + .5, 0, 1) * (S > 0); c = np.array(COL[k], np.float32) / 255; core = np.clip((.36 - D) / .035 + .5, 0, 1) * lit; glow = np.clip(1 - D / 1.4, 0, 1) ** 2.2 * .55 * lit * min(pw, 1.2); chev = ((S + D * 1.8 - t * 4) / 1.7 % 1 < .36)[..., None] * .85
        im = im + (1 - im) * glow[..., None] * c; col = (c * (1 - chev) + chev) * min(pw, 1.15); im = im * (1 - core[..., None]) + np.clip(col, 0, 1) * core[..., None]; n = min(int(np.searchsorted(s, h)), len(P) - 1); heads[k] = ground(M, P[n])
    im = im * (1 - mask) + base * mask; return Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)), heads


def grade(im):
    im = im.filter(ImageFilter.UnsharpMask(1.6, 70, 2)); a = np.asarray(im, np.float32) / 255; s = np.asarray(im.resize((270, 480), Image.BOX), np.float32) / 255; hot = s * np.clip((s.max(2) - .80) / .2, 0, 1)[..., None]
    g = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BICUBIC); a = 1 - (1 - a) * (1 - np.asarray(g, np.float32) / 255 * .5); y = np.linspace(0, 1, H)[:, None, None]; return Image.fromarray((np.clip(a * (1 - .28 * np.clip(.42 - y, 0, 1) / .42), 0, 1) * 255).astype(np.uint8))


FOEDY = 52                                                                # None: no RIVAL tag (two rivals side by side)
R = np.random.RandomState(3); DROPS = [(R.rand(), R.rand(), R.uniform(.7, 1.6), R.uniform(.35, 1)) for _ in range(230)]; RING = [(R.uniform(-10.4, 10.4), R.uniform(-20, 10.4), R.rand(), R.uniform(.8, 1.5)) for _ in range(500)]


def rain(im, t):
    o = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(o); slow = t if t < TOP else TOP + (t - TOP) * .55
    if t >= TOP:                                                                                           # rings where the drops land
        M = still()[3]
        for x, y, ph, sp in RING:
            r = math.hypot(x, max(y, 0)); a = (slow * sp + ph) % 1
            if 3.1 < r < 10.5 and a < .7:
                u, v = ground(M, (x, y)); q = 3 + 20 * a; d.ellipse([2 * u - q, 2 * v - q * .7, 2 * u + q, 2 * v + q * .7], outline=(214, 230, 255, int(120 * (1 - a / .7))), width=2)
    for x, y, sp, al in DROPS:
        L = 70 * sp if t < TOP else 46 * sp; yy = ((y + slow * 1.9 * sp) % 1.1 - .05) * H; xx = ((x + slow * .12) % 1.1 - .05) * W; d.line([xx, yy, xx - L * .10, yy - L], fill=(214, 230, 255, int(105 * al)), width=3 if al > .7 else 2)
    im.paste(o, (0, 0), o); return im


def overlay(t, j, heads):
    im = Image.new("RGBA", (540, 960)); d = ImageDraw.Draw(im); k = 1 + .10 * math.exp(-max(t - HOW, 0) * 7) * (t >= HOW); paste(im, text_img(TITLE[0], WHITE, TITLE[1]), 272, 138, "mm"); w = text_img(TITLE[2], (255, 214, 40), TITLE[3]); w = w.resize((int(w.width * k), int(w.height * k)), Image.NEAREST); paste(im, w, 274, 203, "mm")
    on = next((q for q, (a, b) in GROW.items() if a <= t < {"A": GROW["B"][0], "B": GROW["C"][0], "C": CTA}[q]), None)
    if t < GROW["A"][0]:
        for i, q in enumerate("ABC"):
            badge(im, q, 200 + 72 * i, 298, 4)
    elif on:
        u = t - GROW[on][0]; o = int(8 * math.exp(-u * 14)); n = 24 * len(SAY[on]); b = n + 62; x0 = 270 - b // 2; plate(d, 270, 298 - o, b, 44, NAVY); d.rectangle([x0, 276 - o, x0 + 44, 320 - o], fill=(*COL[on], 255)); paste(im, text_img(on, INK, 4, outline=None, shadow=False), x0 + 24, 300 - o, "mm"); paste(im, text_img(SAY[on], WHITE, 3, outline=None, shadow=False), x0 + 53 + n // 2, 299 - o, "mm")
    else:
        u = t - CTA; o = int(3 * abs(math.sin(u * 4.2))); plate(d, 270, 298 - o, 476, 50, (255, 110, 24)); paste(im, text_img("COMMENT", WHITE, 4, shadow=False), 160, 300 - o, "mm")
        for i, q in enumerate("ABC"):
            badge(im, q, 328 + 64 * i, 298 - o, 4, .18 * (int(u / .5) % 3 == i))
    if t < 1.05:                                                                                          # then the lines bend away from under them
        for q, x, y in zip(ORDER, (.17, .50, .83), (.74, .775, .74)):
            badge(im, q, x * 540, y * 960, 5)
    if t >= TOP:
        x, y = j["you"][0] * 540, j["you"][1] * 960; tag(im, x, y + YOUDY, "YOU", (32, 84, 230)); [tag(im, f[0] * 540, f[1] * 960 + FOEDY, "RIVAL", (214, 36, 44)) for f in (j.get("foe"),) if f and FOEDY]; M = still()[3]
        for q, (a, b) in GROW.items():
            if t >= a:
                h, s = heads[q], ground(M, SPOT[q]); v = ease_out(min(max((t - b + .1) / .35, 0), 1)); hot = t > CTA and int((t - CTA) / .5) % 3 == "ABC".index(q); badge(im, q, min(max(h[0] + (s[0] - h[0]) * v, 34), 506), h[1] + (s[1] - h[1]) * v, 4, .35 * math.exp(-(t - a) * 8) + .2 * hot)
    return im.resize((W, H), Image.NEAREST)


def frame(f):
    t = f / FPS
    if f < LAST:
        j = json.load(open(os.path.join(FR, f"f_{f:04d}.json"))); im, heads = Image.open(os.path.join(FR, f"f_{f:04d}.jpg")).convert("RGB").resize((W, H), Image.LANCZOS), None
    else:
        im, heads = scene(t); j = still()[4]
    im = grade(im); im = rain(im, t) if WET else im; o = overlay(t, j, heads); im.paste(o, (0, 0), o); return im


def main():
    if "--stills" in sys.argv:
        out = sys.argv[-1]; os.makedirs(out, exist_ok=True); [frame(round(float(x) * FPS)).save(os.path.join(out, f"s_{round(float(x) * FPS):04d}.png")) for x in arg("--stills").split(",")]
    elif "--cover" in sys.argv:
        frame(round(9.4 * FPS)).save(arg("--cover"), quality=93)
    else:
        from multiprocessing import Pool
        c = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", os.path.join(ROOT, "renders", MIX), "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-maxrate", "20M", "-bufsize", "30M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", f"{DUR:.4f}", "-movflags", "+faststart", arg("--video")], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for im in pool.imap(frame, range(N), 4):
                c.stdin.write(im.tobytes())
        c.stdin.close(); sys.exit(c.wait())


if __name__ == "__main__":
    main()
