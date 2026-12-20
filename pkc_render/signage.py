"""Original trackside artwork that replaces every real-brand texture in the circuit.

Designs are drawn at a low "design resolution" with pixel fonts (no anti-aliasing) and scaled up
nearest-neighbour to the original texture size, so the boards read as crisp pixel art in 3D.
Original alpha masks are preserved so board silhouettes/UV layouts are unchanged.

Usage: python -I pkc_render/signage.py <circuit.glb> <out_dir>
"""
from __future__ import annotations
import io, json, os, sys, zlib
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pkc_assets.glb import GLB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_PS = os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf")     # 8 px grid
FONT_SK = os.path.join(ROOT, "assets/fonts/Silkscreen-Bold.ttf")          # 8 px grid
PAL = yaml.safe_load(open(os.path.join(ROOT, "config/palette.yaml")))
B = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL["brand"].items()}
K = {k: tuple(int(v["hex"][i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL["kart_colors"].items()}

# Fictional sponsors: invented names only. (bg, fg, accent)
SPONSORS = [
    ("PIXEL KART", "CHAMPIONSHIP", B["navy"], B["gold"], B["cyan"]),
    ("PIXEL.ART", "MECHANICS", B["ink"], B["cyan"], B["orange"]),
    ("TURBO", "TORTELLINO", B["gold"], B["navy"], B["red"]),
    ("8-BIT", "BRAKES", B["red"], B["cream"], B["ink"]),
    ("VOXEL", "FUEL", B["violet"], B["cream"], B["gold"]),
    ("APEX", "ESPRESSO", B["cream"], B["ink"], B["orange"]),
    ("GRIDLOCK", "GELATO", B["pink"], B["ink"], B["cream"]),
    ("KERB APPEAL", "RACING TYRES", B["ink"], B["cream"], B["red"]),
    ("LOW-POLY", "LUBRICANTS", B["cyan"], B["ink"], B["violet"]),
    ("NITRO", "NONNA", B["orange"], B["ink"], B["cream"]),
    ("CHECKERED", "CAFE", B["cream"], B["ink"], B["ink"]),
    ("SLIPSTREAM", "SODA", B["indigo"], B["cyan"], B["pink"]),
    ("DITHER", "DYNAMICS", B["ink"], B["pink"], B["cyan"]),
    ("PALETTE", "PETROL", B["gold"], B["ink"], B["violet"]),
]
SLOGANS = [
    ("MOST WANTED", "DRIVER", B["ink"], B["red"], B["gold"]),
    ("RECRUITMENT", "KING", B["violet"], B["gold"], B["cream"]),
    ("THE PADDOCK", "IS GROWING", B["navy"], B["cyan"], B["orange"]),
    ("YOUR TEAM IS", "GETTING BIGGER", B["ink"], B["orange"], B["cyan"]),
    ("COMMENT", "YOUR COLOR", B["navy"], B["cream"], B["pink"]),
    ("YOUR KART", "IS WAITING", B["ink"], B["gold"], B["red"]),
    ("ARE YOU", "A RACER?", B["red"], B["cream"], B["ink"]),
]
STRIP_TEXTS = ["PIXEL KART CHAMPIONSHIP", "COMMENT YOUR COLOR", "LIKE  FOLLOW  RACE", "@PIXEL.ART.MECHANICS",
               "THE PADDOCK IS GROWING", "MOST WANTED DRIVER"]

# Textures that are generic (no brand) and stay as they are
KEEP = {"logoarro", "logoarro2", "logoblue", "sign050", "sign100", "sign200", "sign300", "tele01", "ren_yel",
        "grdr_white", "bbrdback", "roadsfn", "track_warning", "track_warning2"}


def needs_replacement(name: str) -> bool:
    if name in KEEP:
        return False
    return (name.startswith(("logo", "grdr_", "pbox")) or name.endswith("_box") or
            name in ("rmbl1", "victorywall", "digit1"))


def _seed(name):  # deterministic per texture
    return zlib.crc32(name.encode())


def font(path, px):
    return ImageFont.truetype(path, px)


def fit_text(d, text, path, box_w, box_h, max_px=64):
    best = None
    for px in range(8, max_px + 1, 8):              # pixel fonts stay crisp at multiples of 8
        f = font(path, px); l, t, r, b = d.textbbox((0, 0), text, font=f)
        if r - l <= box_w and b - t <= box_h:
            best = (f, r - l, b - t, l, t)
    if best is None:
        f = font(path, 8); l, t, r, b = d.textbbox((0, 0), text, font=f); best = (f, r - l, b - t, l, t)
    return best


def draw_centered(d, text, path, cx, cy, box_w, box_h, fill, shadow=None, max_px=64):
    f, w, h, l, t = fit_text(d, text, path, box_w, box_h, max_px)
    x, y = int(cx - w / 2 - l), int(cy - h / 2 - t)
    if shadow is not None:
        d.text((x + max(1, h // 8), y + max(1, h // 8)), text, font=f, fill=shadow)
    d.text((x, y), text, font=f, fill=fill)


def checker(d, x0, y0, x1, y1, cell, c1, c2):
    for yy in range(y0, y1, cell):
        for xx in range(x0, x1, cell):
            d.rectangle([xx, yy, xx + cell - 1, yy + cell - 1], fill=c1 if ((xx - x0) // cell + (yy - y0) // cell) % 2 == 0 else c2)


# ---------------------------------------------------------------- designs (draw at design resolution)
def design_board(w, h, s):
    top, bot, bg, fg, acc = s
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); d.fontmode = "1"
    bar = max(2, h // 10)
    d.rectangle([0, 0, w - 1, bar - 1], fill=acc); d.rectangle([0, h - bar, w - 1, h - 1], fill=acc)
    if w >= 3 * h:            # wide banner: emblem left, two lines right
        e = h - 2 * bar - 4
        ex = bar + 2
        d.rectangle([ex, bar + 2, ex + e, bar + 2 + e], fill=acc)
        d.polygon([(ex + e * 0.2, bar + 2 + e * 0.8), (ex + e * 0.5, bar + 2 + e * 0.2), (ex + e * 0.8, bar + 2 + e * 0.8)], fill=bg)
        tx = ex + e + 4; tw = w - tx - bar
        draw_centered(d, top, FONT_PS, tx + tw / 2, bar + (h - 2 * bar) * 0.33, tw, (h - 2 * bar) * 0.5, fg, shadow=acc)
        draw_centered(d, bot, FONT_SK, tx + tw / 2, bar + (h - 2 * bar) * 0.76, tw, (h - 2 * bar) * 0.38, fg)
    else:                     # compact board: stacked text
        draw_centered(d, top, FONT_PS, w / 2, h * 0.38, w - 2 * bar, h * 0.36, fg, shadow=acc)
        draw_centered(d, bot, FONT_SK, w / 2, h * 0.72, w - 2 * bar, h * 0.28, fg)
    return im


def design_vertical(w, h, s):
    im = design_board(h, w, s)                    # draw as landscape, rotate to portrait like the originals
    return im.rotate(90, expand=True)


def design_strip(w, h, text, bg, fg, acc):
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); d.fontmode = "1"
    f, tw, th, l, t = fit_text(d, text, FONT_PS, w, h - 4, max_px=max(8, (h - 4) // 8 * 8))
    x = 4
    while x < w:
        d.text((x - l, (h - th) / 2 - t), text, font=f, fill=fg)
        x += tw + th
        d.rectangle([x - th * 0.75, h / 2 - th / 4, x - th * 0.25, h / 2 + th / 4], fill=acc)
    return im


def design_garage(w, h, color_key, number):
    c = K[color_key]; dark = tuple(int(v * 0.55) for v in c)
    lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    light = B['cream'] if lum < 90 else tuple(min(255, int(v * 1.15 + 20)) for v in c)
    im = Image.new("RGB", (w, h), B["ink"]); d = ImageDraw.Draw(im); d.fontmode = "1"
    pw = w // 3
    for i in range(3):        # three roller-door panels in team colour
        x0 = i * pw + 1
        d.rectangle([x0, 1, x0 + pw - 3, int(h * 0.6)], fill=c)
        for yy in range(3, int(h * 0.6), 3):
            d.line([x0, yy, x0 + pw - 3, yy], fill=dark)
    d.rectangle([0, int(h * 0.62), w, h], fill=B["navy"])
    draw_centered(d, f"TEAM {color_key.upper()}", FONT_PS, w * 0.38, h * 0.81, w * 0.66, h * 0.26, light)
    draw_centered(d, f"{number:02d}", FONT_PS, w * 0.86, h * 0.81, w * 0.2, h * 0.3, B["gold"])
    return im


def design_secret_prize(w, h):
    im = Image.new("RGB", (w, h), B["ink"]); d = ImageDraw.Draw(im); d.fontmode = "1"
    cx, cy, r = w * (0.28 if w > h else 0.5), h * (0.5 if w > h else 0.38), min(w, h) * 0.32
    for k in range(6, 0, -1):       # stepped golden glow
        rr = r * (0.6 + 0.12 * k); col = tuple(int(a + (b - a) * (1 - k / 6)) for a, b in zip(B["indigo"], B["gold"]))
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)
    # trophy silhouette
    tw = r * 0.9
    d.polygon([(cx - tw / 2, cy - r * 0.55), (cx + tw / 2, cy - r * 0.55), (cx + tw * 0.32, cy + r * 0.05), (cx - tw * 0.32, cy + r * 0.05)], fill=B["ink"])
    d.rectangle([cx - tw * 0.08, cy + r * 0.05, cx + tw * 0.08, cy + r * 0.4], fill=B["ink"])
    d.rectangle([cx - tw * 0.3, cy + r * 0.4, cx + tw * 0.3, cy + r * 0.55], fill=B["ink"])
    draw_centered(d, "?", FONT_PS, cx, cy - r * 0.27, tw * 0.5, r * 0.45, B["gold"])
    if w > h:
        draw_centered(d, "SECRET", FONT_PS, w * 0.72, h * 0.36, w * 0.48, h * 0.3, B["gold"], shadow=B["red"])
        draw_centered(d, "PRIZE ???", FONT_PS, w * 0.72, h * 0.66, w * 0.48, h * 0.26, B["cream"])
    else:
        draw_centered(d, "SECRET", FONT_PS, w / 2, h * 0.80, w * 0.9, h * 0.1, B["gold"], shadow=B["red"])
        draw_centered(d, "PRIZE", FONT_PS, w / 2, h * 0.92, w * 0.9, h * 0.1, B["gold"], shadow=B["red"])
    return im


def design_sunset(w, h):
    im = Image.new("RGB", (w, h), B["ink"]); d = ImageDraw.Draw(im)
    sky = [B["ink"], B["navy"], B["indigo"], B["violet"], B["pink"], B["orange"], B["gold"]]
    hz = int(h * 0.66)
    for i, c in enumerate(sky):
        d.rectangle([0, int(hz * i / len(sky)), w, int(hz * (i + 1) / len(sky))], fill=c)
    sr = h * 0.28; sx = w * 0.62
    for yy in range(int(hz - sr), hz):               # striped retro sun
        if (yy // max(1, h // 24)) % 3 == 2 and yy > hz - sr * 0.6:
            continue
        dx = (sr ** 2 - (yy - hz) ** 2) ** 0.5 if sr ** 2 > (yy - hz) ** 2 else 0
        d.line([sx - dx, yy, sx + dx, yy], fill=B["gold"])
    pts = [(0, hz)]
    rng = np.random.default_rng(7)
    for x in range(0, w + 8, max(4, w // 16)):
        pts.append((x, hz - rng.integers(int(h * 0.05), int(h * 0.22))))
    pts.append((w, hz)); d.polygon(pts, fill=B["indigo"])
    d.rectangle([0, hz, w, h], fill=B["ink"])
    for i in range(1, 6):                             # perspective grid road
        y = hz + (h - hz) * (i / 6) ** 1.6; d.line([0, y, w, y], fill=B["violet"])
    for i in range(-6, 7):
        d.line([w / 2 + i * w * 0.02, hz, w / 2 + i * w * 0.18, h], fill=B["violet"])
    return im


def design_kart_poster(w, h):
    im = Image.new("RGB", (w, h), B["navy"]); d = ImageDraw.Draw(im); d.fontmode = "1"
    for i in range(0, w, max(2, w // 24)):            # speed lines
        y = (i * 37) % h; d.line([i, y, min(w, i + w // 6), y], fill=B["indigo"])
    kx, ky, kw, kh = w * 0.15, h * 0.42, w * 0.7, h * 0.26   # chunky kart silhouette
    d.rectangle([kx, ky + kh * 0.35, kx + kw, ky + kh * 0.7], fill=B["orange"])
    d.rectangle([kx + kw * 0.55, ky, kx + kw * 0.95, ky + kh * 0.25], fill=B["orange"])      # wing
    d.rectangle([kx + kw * 0.3, ky + kh * 0.05, kx + kw * 0.45, ky + kh * 0.4], fill=B["cream"])  # driver
    for wx in (kx + kw * 0.12, kx + kw * 0.78):
        d.ellipse([wx - kh * 0.28, ky + kh * 0.45, wx + kh * 0.28, ky + kh], fill=B["ink"])
    draw_centered(d, "YOUR KART", FONT_PS, w / 2, h * 0.18, w * 0.9, h * 0.16, B["gold"], shadow=B["red"])
    draw_centered(d, "IS WAITING", FONT_SK, w / 2, h * 0.84, w * 0.9, h * 0.14, B["cream"])
    return im


def design_step_repeat(w, h):
    im = Image.new("RGB", (w, h), B["navy"]); d = ImageDraw.Draw(im); d.fontmode = "1"
    cw, ch = max(24, w // 3), max(12, h // 6)
    for j, y in enumerate(range(0, h, ch)):
        for i, x in enumerate(range(-(j % 2) * cw // 2, w, cw)):
            col = [B["gold"], B["cyan"], B["pink"]][(i + j) % 3]
            draw_centered(d, "PKC", FONT_PS, x + cw / 2, y + ch / 2, cw * 0.8, ch * 0.7, col)
    return im


def design_timing_tower(w, h):
    im = Image.new("RGB", (w, h), B["ink"]); d = ImageDraw.Draw(im); d.fontmode = "1"
    draw_centered(d, "PKC", FONT_PS, w / 2, h * 0.06, w * 0.9, h * 0.08, B["gold"])
    keys = list(K)
    for i in range(10):
        y = h * 0.13 + i * h * 0.085
        d.rectangle([w * 0.06, y, w * 0.94, y + h * 0.07], fill=B["navy"])
        d.rectangle([w * 0.06, y, w * 0.14, y + h * 0.07], fill=K[keys[i % len(keys)]])
        draw_centered(d, f"{i + 1}", FONT_PS, w * 0.3, y + h * 0.035, w * 0.2, h * 0.05, B["cream"])
        draw_centered(d, "---", FONT_PS, w * 0.68, y + h * 0.035, w * 0.4, h * 0.05, B["cyan"])
    return im


def design_kerb(orig: Image.Image):
    """Left half of rmbl1 carried a painted tobacco chevron; repaint it as red/white kerb blocks."""
    im = orig.convert("RGB").copy(); w, h = im.size; d = ImageDraw.Draw(im)
    blk = w // 8
    for i in range(4):
        d.rectangle([i * blk, 0, (i + 1) * blk - 1, h - 1], fill=(220, 40, 40) if i % 2 == 0 else (240, 240, 235))
    return im


# ---------------------------------------------------------------- assignment
def make(name: str, orig: Image.Image, counters: dict) -> tuple[Image.Image, str]:
    W, H = orig.size
    if name == "rmbl1":
        return design_kerb(orig).convert("RGBA"), "kerb red/white blocks (left half)"
    a = np.array(orig)[:, :, 3]
    if (a < 128).mean() > 0.01:
        # draw only inside the largest *fully* opaque block; partial cut-outs elsewhere may trace old brand
        # lettering, so they are dropped (made transparent) by main() instead of being reused
        op = a >= 128
        rf = op.mean(1); rows = np.nonzero(rf >= 0.9 * rf.max())[0]
        cf = op[rows].mean(0); cols = np.nonzero(cf >= 0.9)[0]
        bx0, by0, bx1, by1 = cols.min(), rows.min(), cols.max() + 1, rows.max() + 1
    else:
        bx0, by0, bx1, by1 = 0, 0, W, H
    BW, BH = bx1 - bx0, by1 - by0
    S = int(max(1, min(4, min(BW, BH) // 48, BW // 100)))  # keep >= ~48 px short side and >= 100 px width for text
    w, h = max(8, BW // S), max(8, BH // S)
    r = BW / BH
    if name.endswith("_box") or name.startswith("pbox"):
        i = counters.setdefault("garage", 0); counters["garage"] += 1
        key = list(K)[i % len(K)]
        im, desc = design_garage(w, h, key, i + 1), f"garage board TEAM {key.upper()} #{i + 1:02d}"
    elif name == "victorywall":
        im, desc = design_step_repeat(w, h), "podium step-and-repeat PKC"
    elif name == "digit1":
        im, desc = design_timing_tower(w, h), "timing tower"
    elif name.startswith("grdr_") or r >= 7:
        i = counters.setdefault("strip", 0); counters["strip"] += 1
        sp = SPONSORS[i % len(SPONSORS)]
        im, desc = design_strip(w, h, STRIP_TEXTS[i % len(STRIP_TEXTS)], sp[2], sp[3], sp[4]), f"strip '{STRIP_TEXTS[i % len(STRIP_TEXTS)]}'"
    elif r <= 0.6:
        i = counters.setdefault("vert", 0); counters["vert"] += 1
        sp = SPONSORS[(i * 3 + 1) % len(SPONSORS)]
        im, desc = design_vertical(w, h, sp), f"vertical banner {sp[0]} {sp[1]}"
    elif 0.8 <= r <= 1.25:
        i = counters.setdefault("square", 0); counters["square"] += 1
        fn = [design_secret_prize, design_kart_poster, design_sunset, design_step_repeat][i % 4]
        im, desc = fn(w, h), fn.__name__.replace("design_", "picture: ")
    else:
        i = counters.setdefault("board", 0); counters["board"] += 1
        pool = SPONSORS + SLOGANS
        if i % 5 == 4:                 # every 5th landscape board is a picture
            fn = [design_secret_prize, design_sunset, design_kart_poster][(i // 5) % 3]
            im, desc = fn(w, h), fn.__name__.replace("design_", "picture: ")
        else:
            sp = pool[(i * 5) % len(pool)]
            im, desc = design_board(w, h, sp), f"board {sp[0]} {sp[1]}"
    canvas = Image.new("RGBA", (W, H), B["ink"] + (0,))
    canvas.paste(im.resize((BW, BH), Image.NEAREST).convert("RGBA"), (bx0, by0))
    return canvas, desc


def main(glb_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    g = GLB(glb_path); G = g.g
    counters, manifest = {}, {}
    for i, img in enumerate(G.images):
        name = img.name
        if not needs_replacement(name):
            continue
        orig = Image.open(io.BytesIO(g.image_bytes(i))).convert("RGBA")
        new, desc = make(name, orig, counters)
        a = np.array(orig)[:, :, 3]
        out = new.convert("RGBA")
        if (a < 128).mean() <= 0.01:                      # opaque originals stay fully opaque
            out.putalpha(255)
        out.save(f"{out_dir}/{name}.png")
        manifest[name] = dict(size=list(orig.size), design=desc)
    json.dump(manifest, open(f"{out_dir}/manifest.json", "w"), indent=1)
    print(f"{len(manifest)} textures replaced:", dict(sorted(counters.items())))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
