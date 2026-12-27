"""Username decal artwork: white pixel lettering, black outline, soft drop shadow, transparent background.

Pure Pillow (no Blender), so the same images feed the 3D decals, the 2D graphics layer and driver cards.

Layout: the text is drawn once at the font's native 8 px grid, outlined, then the canvas is padded to
the decal surface's aspect ratio and upscaled by an integer factor (nearest neighbour), so the lettering
fills as much of the surface as possible and every design pixel stays a crisp square.
Candidates: one line, two lines split at the '.'/'_' nearest the middle, or (long names only) a split
in the middle of a word; the candidate with the largest on-surface letter height wins (with penalties
for splits so short names stay on one line).
"""
from __future__ import annotations
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_PATH = os.path.join(ROOT, "assets/fonts/PressStart2P-Regular.ttf")
_FONT = None

GLYPH = 8          # Press Start 2P em in px at native size
LINE_GAP = 2       # px between lines (outlines must not touch)
PAD = 3            # outline + shadow + 1 clear px (underscores sit on the last glyph row)
MAX_CAP = 0.62     # cap height may not exceed this fraction of the surface height
SPLIT_PENALTY = {"single": 1.0, "separator": 0.93, "middle": 0.70}


def font():
    global _FONT
    if _FONT is None:
        _FONT = ImageFont.truetype(FONT_PATH, GLYPH)
    return _FONT


def candidates(text: str):
    """All sensible arrangements: one line, every split after a '.'/'_' (separator stays at the end of
    line 1, the username is never altered), and a mid-word split for long names without good separators."""
    out = [("single", [text])]
    for i, ch in enumerate(text):
        if ch in "._-" and 0 < i < len(text) - 1:
            out.append(("separator", [text[:i + 1], text[i + 1:]]))
    if len(text) >= 11:
        h = (len(text) + 1) // 2
        out.append(("middle", [text[:h], text[h:]]))
    return out


def _block_size(lines):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = max(d.textlength(ln, font=font()) for ln in lines)
    h = GLYPH * len(lines) + LINE_GAP * (len(lines) - 1)
    return int(math.ceil(w)), h


def layout(username: str, aspect: float):
    """Pick the line arrangement maximising cap height as a fraction of the surface height."""
    text = username.upper()
    best = None
    for kind, lines in candidates(text):
        bw, bh = _block_size(lines)
        bw += 2 * PAD; bh += 2 * PAD
        # canvas (in design px) with the surface aspect that just contains the block
        ch = max(bh, bw / aspect)
        cap = 7.0 / ch                       # cap height fraction of the surface height
        score = cap * SPLIT_PENALTY[kind]
        if best is None or score > best[0]:
            best = (score, kind, lines, bw, bh, cap)
    return best


def render_decal(username: str, aspect: float, min_out_w: int = 1024, outline_px: int = 1, ink=(255, 255, 255)) -> Image.Image:
    """RGBA decal for a surface of the given aspect (width/height). Returns an image whose aspect
    matches the surface to within one design pixel, upscaled by an integer factor >= min_out_w wide.
    outline_px: 2 on a painted livery, where the letters need more black around them. ink: gold for who has won a race."""
    _, kind, lines, bw, bh, cap = layout(username, aspect)
    cw, ch = canvas(username, aspect)          # design px, respecting the aspect and the MAX_CAP clamp
    im = Image.new("L", (cw, ch), 0)
    d = ImageDraw.Draw(im); d.fontmode = "1"
    y = (ch - (bh - 2 * PAD)) // 2
    for ln in lines:
        lw = int(round(d.textlength(ln, font=font())))
        d.text(((cw - lw) // 2, y), ln, font=font(), fill=255)
        y += GLYPH + LINE_GAP
    glyph = np.array(im) > 0
    outline = ndi.binary_dilation(glyph, structure=np.ones((3, 3), bool), iterations=outline_px)
    shadow = np.zeros_like(outline); shadow[1:, 1:] = outline[:-1, :-1]; shadow &= ~outline
    rgba = np.zeros((ch, cw, 4), np.uint8)
    rgba[shadow] = (0, 0, 0, 150)
    rgba[outline] = (0, 0, 0, 255)
    rgba[glyph] = (*ink, 255)
    k = max(1, int(math.ceil(min_out_w / cw)))
    return Image.fromarray(rgba, "RGBA").resize((cw * k, ch * k), Image.NEAREST)


def canvas(username: str, aspect: float):
    """Design-pixel canvas (w, h) the decal is drawn on; the image maps 1:1 onto the decal surface."""
    _, kind, lines, bw, bh, cap = layout(username, aspect)
    ch = int(math.ceil(max(bh, bw / aspect, 7.0 / MAX_CAP)))
    cw = max(int(math.ceil(bw)), int(round(ch * aspect)))      # round after fixing ch: aspect error < 1 px
    return cw, ch


def info(username: str, aspect: float) -> dict:
    score, kind, lines, bw, bh, cap = layout(username, aspect)
    cw, ch = canvas(username, aspect)
    # on-surface sizes as fractions of the decal: letter (cap) height and glyph advance
    return dict(kind=kind, lines=lines, cap_fraction=round(7.0 / ch, 4), glyph_fraction=round(8.0 / cw, 4))


if __name__ == "__main__":
    import sys
    tests = ["ab", "pixel.art.mechanics", "the.longest_username_ever_2026", "kartqueen", "x_x", "marco_rossi93"]
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    rows = []
    for u in tests:
        for asp, label in ((4.3, "wing top"), (2.6, "rear panel")):
            rows.append((render_decal(u, asp, 900 if asp > 3 else 540), f"{u} [{label}] {info(u, asp)}"))
    H = sum(r[0].height + 16 for r in rows) + 10
    sheet = Image.new("RGBA", (1600, H), (150, 30, 40, 255)); dd = ImageDraw.Draw(sheet)
    y = 8
    for im, label in rows:
        dd.rectangle([8, y, 8 + im.width, y + im.height], outline=(255, 220, 0, 255))
        sheet.alpha_composite(im, (8, y)); dd.text((960, y + 4), label, fill=(255, 255, 0, 255))
        y += im.height + 16
    sheet.save(os.path.join(out, "decal_test_sheet.png")); print("ok")
