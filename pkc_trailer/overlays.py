"""2D trailer graphics drawn at the internal pixel resolution (360x640), upscaled with the frame.

Pixel fonts only (Press Start 2P / Silkscreen, 8 px native, no anti-aliasing), integer scales, the
logo palette (navy panels, cyan accents, cream text, gold highlights). Everything stays inside the
Instagram Reels safe area (UI covers the top ~73, bottom ~140 and right ~40 internal pixels).
Each function draws onto an RGBA PIL image `im` for time `t` (seconds since the overlay started).
"""
from __future__ import annotations
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {"ps2p": os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf"),
         "silk": os.path.join(ROOT, "assets/fonts/Silkscreen-Regular.ttf"),
         "silkb": os.path.join(ROOT, "assets/fonts/Silkscreen-Bold.ttf")}
NAVY = (11, 16, 48); INK = (5, 6, 15); CYAN = (16, 240, 240); CREAM = (244, 240, 224); GOLD = (255, 217, 59)
LAV = (144, 144, 208); GREY = (92, 88, 120); RED = (232, 51, 58); WHITE = (255, 255, 255)
SAFE = dict(left=10, right=320, top=76, bottom=498)


def hex_rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


_font_cache = {}


def font(name="ps2p"):
    if name not in _font_cache:
        _font_cache[name] = ImageFont.truetype(FONTS[name], 8)
    return _font_cache[name]


def text_img(text, color=CREAM, scale=1, fnt="ps2p", outline=INK, shadow=True):
    """Crisp pixel text: 8 px glyphs without anti-aliasing, 1 px outline, optional drop shadow, x scale."""
    f = font(fnt)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(math.ceil(d0.textlength(text, font=f))) + 4; h = 12
    m = Image.new("L", (w, h)); d = ImageDraw.Draw(m); d.fontmode = "1"
    d.text((2, 2), text, font=f, fill=255)
    a = np.asarray(m) > 127
    out = np.zeros((h, w, 4), np.uint8)
    if outline is not None:
        o = np.zeros_like(a)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o |= np.roll(np.roll(a, dy, 0), dx, 1)
        if shadow:
            o |= np.roll(np.roll(o, 1, 0), 1, 1)
        out[o] = (*outline, 255)
    out[a] = (*color, 255)
    img = Image.fromarray(out, "RGBA")
    return img.resize((w * scale, h * scale), Image.NEAREST) if scale > 1 else img


def paste(im, src, x, y, anchor="lt", alpha=1.0):
    w, h = src.size
    x = int(round(x - (w / 2 if anchor[0] == "m" else w if anchor[0] == "r" else 0)))
    y = int(round(y - (h / 2 if anchor[1] == "m" else h if anchor[1] == "b" else 0)))
    if alpha < 1.0:
        a = np.asarray(src).copy(); a[..., 3] = (a[..., 3] * dither_alpha(a.shape[:2], alpha, x, y)).astype(np.uint8)
        src = Image.fromarray(a, "RGBA")
    im.alpha_composite(src, (x, y)) if x >= 0 and y >= 0 else im.paste(src, (x, y), src)
    return x, y, w, h


BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def dither_alpha(shape, alpha, ox=0, oy=0):
    """Ordered-dither transparency (pixel-art fades instead of smooth alpha): 0/1 mask."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    return (BAYER4[(yy + oy) % 4, (xx + ox) % 4] < alpha).astype(np.float32)


def panel(im, x, y, w, h, fill=NAVY, border=CYAN, alpha=0.92, shadow=True):
    a = np.asarray(im).copy()
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    if shadow:
        sx0, sy0, sx1, sy1 = min(x0 + 2, W), min(y0 + 2, H), min(x1 + 2, W), min(y1 + 2, H)
        a[sy0:sy1, sx0:sx1, :3] = (a[sy0:sy1, sx0:sx1, :3] * 0.45).astype(np.uint8)
    m = dither_alpha((y1 - y0, x1 - x0), alpha, x0, y0) > 0
    reg = a[y0:y1, x0:x1]
    reg[m, :3] = fill
    if border is not None:
        a[y0, x0:x1, :3] = border; a[y1 - 1, x0:x1, :3] = border
        a[y0:y1, x0, :3] = border; a[y0:y1, x1 - 1, :3] = border
    im.paste(Image.fromarray(a, "RGBA"))


def ease_out(t):
    t = min(max(t, 0.0), 1.0); return 1 - (1 - t) ** 3


# 7x7 icons (1 = colour)
ICONS = {
    "heart": ["0110110", "1111111", "1111111", "1111111", "0111110", "0011100", "0001000"],
    "plus": ["0001000", "0001000", "0001000", "1111111", "0001000", "0001000", "0001000"],
    "bubble": ["1111111", "1000001", "1011101", "1000001", "1111111", "0110000", "0100000"],
    "check": ["0000001", "0000011", "0000110", "1001100", "1111000", "0110000", "0000000"],
    "helmet": ["0011100", "0111110", "1111111", "1100011", "1111111", "1111110", "0111100"],
}


def icon(im, name, x, y, color, scale=1):
    a = np.asarray(im).copy()
    for r, row in enumerate(ICONS[name]):
        for c, v in enumerate(row):
            if v == "1":
                a[y + r * scale:y + (r + 1) * scale, x + c * scale:x + (c + 1) * scale, :3] = color
                a[y + r * scale:y + (r + 1) * scale, x + c * scale:x + (c + 1) * scale, 3] = 255
    im.paste(Image.fromarray(a, "RGBA"))


# ------------------------------------------------------------------------------------------ elements
def comment_card(im, t, username, color_key, color_hex, ticks=(0.35, 0.70, 1.05), y=392, compact=False, alpha=1.0):
    """Example comment: avatar, @handle, colour word + swatch, LIKE / FOLLOW / COMMENT ticks. EXAMPLE label."""
    if t < 0:
        return
    k = ease_out(t / 0.18)
    yy = int(y + (1 - k) * 14)
    col = hex_rgb(color_hex)
    if compact:
        w, h = 236, 22
        x = 14
        panel(im, x, yy, w, h, alpha=0.9 * alpha)
        icon(im, "helmet", x + 4, yy + 7, col)
        paste(im, text_img("@" + username, CREAM, fnt="silk", shadow=False), x + 14, yy + 4, alpha=alpha)
        paste(im, text_img(color_key.upper(), col, fnt="silkb", shadow=False), x + w - 60, yy + 4, alpha=alpha)
        icon(im, "check", x + w - 12, yy + 7, CYAN)
        return
    w, h = 250, 64
    x = 14
    panel(im, x, yy, w, h, alpha=0.93)
    # avatar
    panel(im, x + 6, yy + 6, 20, 20, fill=INK, border=col, alpha=1.0, shadow=False)
    icon(im, "helmet", x + 13, yy + 13, col)
    paste(im, text_img("@" + username, CREAM), x + 32, yy + 5)
    paste(im, text_img("commented:", LAV, fnt="silk", shadow=False), x + 32, yy + 17)
    swatch_x = x + 32 + 64
    paste(im, text_img(color_key.upper(), col, scale=1), swatch_x, yy + 16)
    ex = text_img("EXAMPLE", INK, fnt="silkb", outline=None)
    panel(im, x + w - ex.size[0] - 4, yy - 6, ex.size[0] + 2, 11, fill=LAV, border=None, alpha=1.0, shadow=False)
    paste(im, ex, x + w - ex.size[0] - 3, yy - 6)
    labels = (("heart", "LIKE"), ("plus", "FOLLOW"), ("bubble", "COMMENT"))
    cx = x + 8
    for (ic, lab), tt in zip(labels, ticks):
        on = t >= tt
        c = CYAN if on else GREY
        icon(im, ic, cx, yy + 44, c)
        lbl = text_img(lab, c, fnt="silkb", shadow=False)
        paste(im, lbl, cx + 10, yy + 40)
        cx += 12 + lbl.size[0]
        if on:
            icon(im, "check", cx - 2, yy + 44, GOLD)
        cx += 12


def drivers_counter(im, n, t=1.0, blink=False):
    x, y = 14, 84
    panel(im, x, y, 98, 30)
    paste(im, text_img("DRIVERS", LAV, fnt="silkb", shadow=False), x + 6, y + 3)
    num = f"{n:03d}"
    color = GOLD if n > 0 else (RED if (not blink or int(t * 4) % 2 == 0) else GREY)
    paste(im, text_img(num, color, scale=2), x + 6, y + 12)


def title(im, t):
    """'PIXEL KART / CHAMPIONSHIP' slam on the drop + handle."""
    k = ease_out(t / 0.12)
    s1 = text_img("PIXEL KART", WHITE, scale=3, outline=INK)
    s2 = text_img("CHAMPIONSHIP", CYAN, scale=2, outline=INK)
    off = int((1 - k) * -30)
    paste(im, s1, 168, 118 + off, "mt")
    paste(im, s2, 168, 152 + off, "mt")
    if t > 0.5:
        paste(im, text_img("EPISODE 0  -  MONZA", GOLD, fnt="silkb"), 168, 176, "mt", alpha=min(1, (t - 0.5) / 0.3))


def secret_prize(im, t, bg_mask, anchor, title_at=2.0, question_at=5.1):
    """Gold rays behind the object (background pixels only); SECRET PRIZE at title_at, ??? at question_at."""
    H, W = bg_mask.shape
    cx, cy = anchor[0], anchor[1]
    yy, xx = np.mgrid[0:H, 0:W]
    ang = np.arctan2(yy - cy, xx - cx) + t * 0.25
    r = np.hypot(yy - cy, xx - cx)
    wedge = (np.floor(ang / (2 * np.pi / 18)) % 2 == 0)
    fade = np.clip(1 - r / 330, 0, 1) * min(1.0, t / 0.8)
    a = np.asarray(im).copy()
    on = bg_mask & wedge & (BAYER4[yy % 4, xx % 4] < fade * 0.55)
    a[on, :3] = (150, 92, 24)
    on2 = bg_mask & ~wedge & (BAYER4[yy % 4, xx % 4] < fade * 0.22)
    a[on2, :3] = (90, 50, 20)
    im.paste(Image.fromarray(a, "RGBA"))
    if t > title_at:
        k = ease_out((t - title_at) / 0.15)
        paste(im, text_img("SECRET", GOLD, scale=3), 168, 96 + int((1 - k) * -20), "mt")
        paste(im, text_img("PRIZE", GOLD, scale=3), 168, 124 + int((1 - k) * -20), "mt")
    if t > question_at:
        q = text_img("???", WHITE, scale=4)
        paste(im, q, 168, 452, "mt", alpha=0.5 + 0.5 * (int(t * 3) % 2))


def kart_assigned(im, t, username, color_hex, number=1, x=14, y=122):
    if t < 0:
        return
    k = ease_out(t / 0.15)
    panel(im, x, y, 170, 34, border=GOLD)
    paste(im, text_img(f"KART #{number:03d}", GOLD), x + 6, y + 5)
    paste(im, text_img("ASSIGNED", CYAN), x + 6 + int((1 - k) * 20), y + 18)
    sw = Image.new("RGBA", (10, 10), (*hex_rgb(color_hex), 255))
    paste(im, sw, x + 154, y + 6)


def beam(im, t, anchor, depth, kart_depth, strength=1.0):
    """Drop beam: a column of light from the top of frame to the falling kart (behind it)."""
    H, W = depth.shape
    cx = anchor[0]
    yy, xx = np.mgrid[0:H, 0:W]
    width = 16 + 3 * math.sin(t * 20)
    d = np.abs(xx - cx)
    core = (d < width * 0.35); halo = (d < width)
    behind = depth > kart_depth + 0.5
    above = yy < anchor[1] + 6
    a = np.asarray(im).copy()
    m1 = halo & behind & above & (BAYER4[yy % 4, xx % 4] < 0.45 * strength)
    a[m1, :3] = (120, 250, 245)
    m2 = core & behind & above & (BAYER4[yy % 4, xx % 4] < 0.9 * strength)
    a[m2, :3] = (230, 255, 250)
    im.paste(Image.fromarray(a, "RGBA"))


def leaderboard(im, t, rows, lap="LAP 1/5", changed=None):
    """F1-style timing tower: position, colour stripe, name, gap. rows: [(username, colour_hex, gap)]."""
    x, y, w = 12, 84, 146
    panel(im, x, y, w, 14, fill=INK, border=None, alpha=1.0)
    paste(im, text_img("PKC", GOLD, fnt="silkb", shadow=False), x + 4, y + 2)
    paste(im, text_img(lap, CREAM, fnt="silkb", shadow=False), x + w - 4, y + 2, "rt")
    for i, (u, c, gap) in enumerate(rows):
        ry = y + 15 + i * 12
        appear = ease_out((t - 0.05 * i) / 0.2)
        if appear <= 0:
            continue
        panel(im, x, ry - 1, int(w * appear), 13, fill=INK, border=None, alpha=1.0, shadow=False)  # dark rule between rows
        panel(im, x, ry, int(w * appear), 11, fill=NAVY, border=None, alpha=1.0, shadow=False)   # opaque: dither speckles over bright scenery
        if appear < 1:
            continue
        pc = GOLD if i == 0 else CREAM
        paste(im, text_img(f"{i + 1}", pc, fnt="silkb", outline=None), x + 3, ry)
        stripe = Image.new("RGBA", (2, 9), (*hex_rgb(c), 255)); paste(im, stripe, x + 14, ry + 1)
        g = text_img(gap, LAV, fnt="silk", outline=None)
        room = w - 18 - g.width - 5                        # the name never runs into the gap column
        name = fit_name(u.upper(), room)
        paste(im, text_img(name, CREAM, fnt="silk", outline=None), x + 18, ry)
        paste(im, g, x + w - 1, ry, "rt")
        if changed and u in changed and int(t * 6) % 2 == 0:
            icon(im, "plus", x + w + 2, ry + 2, (47, 203, 90))


def fit_name(name, room, fnt="silk"):
    """Shorten a username until it fits `room` pixels, ending in '.' when cut."""
    if text_img(name, CREAM, fnt=fnt, outline=None).width <= room:
        return name
    while len(name) > 3 and text_img(name + ".", CREAM, fnt=fnt, outline=None).width > room:
        name = name[:-1]
    return name.rstrip("-_.") + "."


def lights(im, t_on, t):
    """Five start-light pods, each with two red lamps; lamp i lights at t_on[i]."""
    x0, y = 84, 84
    for i in range(5):
        x = x0 + i * 32
        panel(im, x, y, 26, 44, fill=INK, border=GREY, alpha=1.0)
        lit = t >= t_on[i]
        for j in range(2):
            cy = y + 12 + j * 20
            col = RED if lit else (52, 20, 30)
            a = np.asarray(im).copy()
            yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
            m = (xx - (x + 13)) ** 2 + (yy - cy) ** 2 <= 49
            a[m, :3] = col
            if lit:
                m2 = (xx - (x + 11)) ** 2 + (yy - (cy - 2)) ** 2 <= 2
                a[m2, :3] = (255, 160, 140)
            im.paste(Image.fromarray(a, "RGBA"))


def rules_card(im, t, cfg, palette_hex, step_times):
    """HOW TO GET YOUR KART: three big steps (tick on the spoken word), the colour grid, the rules."""
    rc = cfg
    k = ease_out(t / 0.2)
    x, y, w, h = 14, 150 + int((1 - k) * 20), 300, 240
    panel(im, x, y, w, h, border=GOLD)
    paste(im, text_img(rc["title"], GOLD, fnt="ps2p"), x + w // 2, y + 8, "mt")
    for i, stp in enumerate(rc["steps"]):
        on = t >= step_times[i]
        icon(im, ("heart", "plus", "bubble")[i], x + 12, y + 28 + i * 24, CYAN if on else GREY, scale=2)
        paste(im, text_img(f"{i + 1}. {stp}", CREAM if on else GREY, scale=2), x + 34, y + 25 + i * 24)
        if on:
            icon(im, "check", x + w - 22, y + 31 + i * 24, GOLD, scale=1)
    gy = y + 116
    paste(im, text_img(rc.get("grid_title", "PICK YOUR COLOR:"), LAV, fnt="silkb", shadow=False), x + 12, gy - 13)
    for i, cn in enumerate(rc["colors"]):
        cx = x + 12 + (i % 4) * 72; cy = gy + (i // 4) * 16
        sw = Image.new("RGBA", (9, 9), (*hex_rgb(palette_hex[cn.lower()]), 255))
        paste(im, sw, cx, cy + 1)
        paste(im, text_img(cn, CREAM, fnt="silkb", outline=None), cx + 12, cy)
    ny = gy + 54
    for i, n in enumerate(rc["notes"]):
        paste(im, text_img(n, CYAN if i < 3 else GOLD, fnt="silkb", shadow=False), x + 12, ny + i * 13)


def slot_label(im, t, anchor):
    """Blinking YOUR SLOT label over the empty glowing grid slot, kept inside the safe area."""
    if anchor is None:
        return
    lab = text_img("YOUR SLOT", CYAN, scale=1)
    w = lab.size[0]
    x = min(max(anchor[0], SAFE["left"] + w / 2), SAFE["right"] - w / 2)
    y = anchor[1] - 10
    if int(t * 3) % 2 == 0:
        paste(im, lab, x, y, "mb")
    # arrow down to the slot
    a = np.asarray(im).copy()
    ax, ay = int(round(anchor[0])), int(round(y + 1))
    for r in range(4):
        a[ay + r, ax - 3 + r:ax + 4 - r, :3] = GOLD
        a[ay + r, ax - 3 + r:ax + 4 - r, 3] = 255
    im.paste(Image.fromarray(a, "RGBA"))


def end_card(im, t, logo):
    a = np.asarray(im).copy()
    H, W = a.shape[:2]
    m = dither_alpha((H, W), min(0.85, t / 0.3))
    a[m > 0, :3] = (a[m > 0, :3] * 0.15 + np.array(NAVY) * 0.85).astype(np.uint8)
    im.paste(Image.fromarray(a, "RGBA"))
    if t > 0.1:
        paste(im, logo, 168, 120, "mt")
    if t > 0.25:
        paste(im, text_img("YOUR KART", GOLD, scale=2), 168, 270, "mt")
        paste(im, text_img("IS WAITING", GOLD, scale=2), 168, 292, "mt")
    if t > 0.6:
        paste(im, text_img("COMMENT YOUR COLOR", CREAM), 168, 330, "mt")
    if t > 0.9:
        paste(im, text_img("@PIXEL.ART.MECHANICS", CYAN), 168, 352, "mt")


def tag_chip(im, anchor, username, color_hex):
    """Small floating name chip over a kart (wide shots), kept inside the safe area."""
    if anchor is None or anchor[2] <= 0:
        return
    lab = text_img(username.upper()[:16], CREAM, fnt="silkb", outline=None)
    w = lab.size[0] + 8
    x = min(max(anchor[0], SAFE["left"] + w / 2), SAFE["right"] - w / 2)
    y = anchor[1]
    panel(im, int(x - w / 2), int(y - 14), w, 11, fill=NAVY, border=hex_rgb(color_hex), alpha=0.95, shadow=False)
    paste(im, lab, x, y - 14, "mt")
