"""Floating name tags ("up tags") drawn in the 2D graphics layer at the internal pixel resolution.

Rules (user decision 4: tags only where they do not make the frame messy; shots choose
tags = off | hero | all):
  * the pointer always sits exactly above its kart's projected tag_anchor;
  * the nearest `full_names` karts get the full username, the others a compact chip (position + colour),
    like broadcast graphics do for distant cars;
  * overlapping tags first slide sideways (the pointer stays over the kart), then stack straight up
    with a vertical 1 px leader in the kart colour; if nothing fits the tag is dropped.
"""
from __future__ import annotations
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {
    "ps2p": (os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf"), 8),
    "silk": (os.path.join(ROOT, "assets/fonts/Silkscreen-Regular.ttf"), 8),
}
NAVY = (11, 16, 48)
_cache = {}


def _font(key):
    if key not in _cache:
        path, size = FONTS[key]
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tag_box(username: str, color_hex: str, position: int | None = None, style: str = "full",
            max_w: int = 150) -> Image.Image:
    """The tag body (no pointer), pixel-perfect at internal resolution. style: full | chip."""
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    pos = f"P{position}" if position else None
    if style == "chip":
        runs = [(pos or "", _font("ps2p"), "white")]
    else:
        text = username.upper()
        f = _font("ps2p") if d0.textlength(text, font=_font("ps2p")) <= max_w else _font("silk")
        runs = ([(pos, f, "col")] if pos else []) + [(text, f, "white")]
    boxes = [d0.textbbox((0, 0), r[0], font=r[1]) for r in runs]
    th = max(b[3] - b[1] for b in boxes)
    stripe, pad, sep = 2, 3, 4
    tw = sum(b[2] - b[0] for b in boxes) + sep * (len(runs) - 1)
    w, h = stripe + pad + tw + pad, th + 2 * pad
    im = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.fontmode = "1"
    col = _hex(color_hex)
    d.rectangle([0, 0, w + 1, h + 1], fill=(*NAVY, 230), outline=(0, 0, 0, 255))
    d.rectangle([1, 1, stripe, h], fill=(*col, 255))
    x = 1 + stripe + pad
    for (txt, fnt, c), b in zip(runs, boxes):
        y = 1 + pad + (th - (b[3] - b[1])) // 2 - b[1]
        d.text((x - b[0], y), txt, font=fnt, fill=(*col, 255) if c == "col" else (255, 255, 255, 255))
        x += b[2] - b[0] + sep
    return im


def layout_tags(width: int, tags, full_names: int = 2, gap: int = 2, margin: int = 2, max_rows: int = 2):
    """tags: list of dict(x, y, depth, username, color_hex, position[, kart_box]); (x, y) = anchor pixel at
    internal resolution (y down); kart_box = (x0, y0, x1, y1) screen box of the kart: no tag may cover a
    kart. Per tag (nearest first): full name if within the full_names quota, else/then a compact chip;
    positions: slide sideways, then one row up with a vertical leader; else drop."""
    W = width
    order = sorted(tags, key=lambda t: t["depth"])
    ptr = PTR
    karts = [tuple(int(round(v)) for v in t["kart_box"]) for t in order if t.get("kart_box")]
    placed, plan = [], []

    def hits(b):
        return any(not (b[2] <= o[0] or b[0] >= o[2] or b[3] <= o[1] or b[1] >= o[3]) for o in placed + karts)

    def try_place(t, im):
        ax, ay = int(round(t["x"])), int(round(t["y"]))
        lo = max(margin, ax - im.width + 5); hi = min(W - im.width - margin, ax - 4)   # pointer stays inside
        if lo > hi:
            return None
        centred = min(max(ax - im.width // 2, lo), hi)
        xs = sorted(range(lo, hi + 1), key=lambda x: abs(x - centred))
        for k in range(max_rows):
            y = ay - gap - ptr - im.height - k * (im.height + 3)
            if y < margin:
                return None
            for x in xs:
                box = (x - 1, y - 1, x + im.width + 1, y + im.height + ptr + 1)
                lead = (ax, y + im.height, ax + 1, ay - gap)      # the leader itself must not cross a tag
                if not hits(box) and (k == 0 or not hits(lead)):
                    return x, y, k, box
        return None

    # 1) every kart reserves a compact chip right above itself  2) the nearest `full_names` karts are
    #    upgraded to the full username only where it fits without displacing anyone
    slots = {}
    for i, t in enumerate(order):
        im = tag_box(t["username"], t["color_hex"], t.get("position"), "chip")
        r = try_place(t, im)
        if r:
            placed.append(r[3]); slots[i] = (im, r)
    for i, t in enumerate(order[:full_names]):
        old_box = slots[i][1][3] if i in slots else None
        if old_box:
            placed.remove(old_box)
        im = tag_box(t["username"], t["color_hex"], t.get("position"), "full")
        r = try_place(t, im)
        if r:
            placed.append(r[3]); slots[i] = (im, r)
        elif old_box:
            placed.append(old_box)
    return [(order[i], im, r[0], r[1], r[2]) for i, (im, r) in sorted(slots.items())]


PTR = 3


def draw_tags(frame: Image.Image, tags, **kw) -> Image.Image:
    """Lay out (see layout_tags) and draw the tags onto a copy of frame (internal resolution)."""
    out = frame.convert("RGBA")
    gap = kw.get("gap", 2)
    plan = layout_tags(out.width, tags, **kw)
    ptr = PTR
    d = ImageDraw.Draw(out)
    for t, im, x, y, k in plan:                                  # pointers and leaders under every tag
        ax, ay = int(round(t["x"])), int(round(t["y"]))
        col = _hex(t["color_hex"])
        base = y + im.height
        if k > 0:
            d.line([ax, base + ptr, ax, ay - gap], fill=(*col, 255))
        for j in range(ptr):
            d.line([ax - (ptr - 1 - j), base + j, ax + (ptr - 1 - j), base + j], fill=(*NAVY, 230))
        d.point((ax, base + ptr - 1), fill=(*col, 255))
    for t, im, x, y, k in reversed(plan):                        # nearest kart's tag on top
        out.alpha_composite(im, (x, y))
    return out


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    bg = Image.new("RGBA", (360, 140), (70, 110, 60, 255))
    tags = [dict(x=230, y=120, depth=12, username="the.longest_username_ever_2026", color_hex="#E0A82E", position=3),
            dict(x=145, y=110, depth=16, username="pixel.art.mechanics", color_hex="#2FE0F0", position=2),
            dict(x=205, y=105, depth=21, username="ab", color_hex="#E8333A", position=1)]
    for t in tags:
        t["kart_box"] = (t["x"] - 6, t["y"], t["x"] + 6, t["y"] + 8)
        ImageDraw.Draw(bg).rectangle(t["kart_box"], fill=(20, 20, 20, 255))
    draw_tags(bg, tags).resize((1080, 420), Image.NEAREST).save(os.path.join(out, "tags_test.png"))
    print("ok")
