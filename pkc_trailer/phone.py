"""'How it works' demo: a pixel phone over the empty track, an EXAMPLE post, and a cursor that
comments a colour (typewriter), posts it, taps FOLLOW and the heart. Then the phone drops away.

A generic social-post layout in the project's own pixel style: no third-party logo or interface art.
Everything is driven by the `events` of config/trailer.yaml (phone_in, click_field, type_keys,
click_post, click_follow, click_like, phone_out) and drawn at the internal resolution (360x640).
"""
from __future__ import annotations
import math

import numpy as np
from PIL import Image

from pkc_trailer import overlays as ov
from pkc_trailer.overlays import CREAM, CYAN, GOLD, GREY, INK, LAV, NAVY, RED, WHITE, hex_rgb, text_img

PX, PY, PW, PH = 48, 118, 264, 364          # phone body on screen (inside the Reels safe area)
SX, SY, SW, SH = 6, 14, PW - 12, PH - 26    # screen rectangle inside the body
BODY = (26, 28, 58)
SCREEN = (10, 12, 28)

# layout inside the phone layer (layer coordinates); the actions the viewer must read are big
HEAD_Y = SY + 2
MEDIA = (SX, SY + 24, SW, 140)
ACT_Y = MEDIA[1] + MEDIA[3] + 6
CAP_Y = ACT_Y + 26
COM_Y = CAP_Y + 28
INPUT = (SX + 4, SY + SH - 36, SW - 8, 30)
FOLLOW_BTN = (SX + SW - 84, HEAD_Y + 2, 80, 17)
POST_BTN = (INPUT[0] + INPUT[2] - 42, INPUT[1] + 7, 38, 16)

CURSOR = ["X...........", "XX..........", "XWX.........", "XWWX........", "XWWWX.......", "XWWWWX......",
          "XWWWWWX.....", "XWWWWWWX....", "XWWWWWWWX...", "XWWWWWWWWX..", "XWWWWWXXXXX.", "XWWXWWX.....",
          "XWX.XWWX....", "XX..XWWX....", "X....XWWX...", ".....XWWX...", "......XX...."]


def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _rect(a, x, y, w, h, color, border=None):
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    a[y0:y1, x0:x1, :3] = color; a[y0:y1, x0:x1, 3] = 255
    if border is not None:
        a[y0, x0:x1, :3] = border; a[y1 - 1, x0:x1, :3] = border
        a[y0:y1, x0, :3] = border; a[y0:y1, x1 - 1, :3] = border


def _round_corners(a, x, y, w, h, r=2, clear=True):
    for dy in range(r):
        for dx in range(r - dy):
            for (cx, cy) in ((x + dx, y + dy), (x + w - 1 - dx, y + dy), (x + dx, y + h - 1 - dy),
                             (x + w - 1 - dx, y + h - 1 - dy)):
                if 0 <= cy < a.shape[0] and 0 <= cx < a.shape[1]:
                    a[cy, cx, 3] = 0 if clear else a[cy, cx, 3]


def _icon(a, name, x, y, color, scale=1, fill=None):
    rows = ov.ICONS[name] if name in ov.ICONS else ICONS2[name]
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            col = color if v == "1" else (fill if (v == "2" and fill is not None) else None)
            if col is not None:
                a[y + r * scale:y + (r + 1) * scale, x + c * scale:x + (c + 1) * scale, :3] = col
                a[y + r * scale:y + (r + 1) * scale, x + c * scale:x + (c + 1) * scale, 3] = 255


ICONS2 = {   # outline heart (1) with an interior (2) that fills when liked; paper plane
    "heart_o": ["0110110", "1221221", "1222221", "1222221", "0122210", "0012100", "0001000"],
    "plane": ["0000001", "0000111", "0011101", "1110010", "0001010", "0000110", "0000100"],
}


def _paste(layer, img, x, y, anchor="lt"):
    ov.paste(layer, img, x, y, anchor)


class PhoneDemo:
    def __init__(self, ev, media: Image.Image, commenter, color_key, color_hex, others):
        """media: a 360x640 pixel frame to crop the post image from; others: [(handle, colour_key, hex)]."""
        self.ev = ev
        self.set_media(media)
        self.user, self.ckey, self.chex = commenter, color_key, color_hex
        self.others = others
        self.post_text = "Comment a color = get a kart!"
        self.logo = None
        self.typed = color_key.lower()

    def set_media(self, frame):
        """The picture of the post; call it per frame to make the post a playing video."""
        mx, my, mw, mh = MEDIA
        self.media = frame.crop((180 - mw // 2, 230, 180 - mw // 2 + mw, 230 + mh)).convert("RGBA")

    # ------------------------------------------------------------------ phone layer
    def layer(self, t):
        ev = self.ev
        L = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        a = np.asarray(L).copy()
        _rect(a, 0, 0, PW, PH, BODY, border=LAV)
        _round_corners(a, 0, 0, PW, PH, r=4)
        _rect(a, PW // 2 - 18, 5, 36, 4, INK)                      # speaker slot
        _rect(a, SX, SY, SW, SH, SCREEN)
        # header: avatar, handle, FOLLOW
        _rect(a, SX + 4, HEAD_Y + 2, 16, 16, NAVY, border=CYAN)
        _icon(a, "helmet", SX + 8, HEAD_Y + 6, CYAN)
        followed = t >= ev["click_follow"]
        bx, by, bw, bh = FOLLOW_BTN
        if followed:
            _rect(a, bx, by, bw, bh, SCREEN, border=GREY)
        else:
            _rect(a, bx, by, bw, bh, CYAN)
        # media
        mx, my, mw, mh = MEDIA
        L = Image.fromarray(a, "RGBA")
        L.alpha_composite(self.media, (mx, my))
        a = np.asarray(L).copy()
        # action row: heart (fills on like), comment bubble, plane
        liked = t >= ev["click_like"]
        pop = liked and t - ev["click_like"] < 0.12
        hs = 4 if pop else 3
        hx, hy = SX + 6 - (3 if pop else 0), ACT_Y - (3 if pop else 0)
        _icon(a, "heart_o", hx, hy, RED if liked else CREAM, scale=hs, fill=RED if liked else None)
        _icon(a, "bubble", SX + 36, ACT_Y, CREAM, scale=3)
        _icon(a, "plane", SX + 66, ACT_Y, CREAM, scale=3)
        if liked:                                                 # pixel burst around the heart
            u = t - ev["click_like"]
            if u < 0.4:
                cx, cy = SX + 16, ACT_Y + 10
                for k in range(8):
                    ang = k * math.pi / 4
                    r = 9 + 40 * u
                    x, y = int(cx + r * math.cos(ang)), int(cy + r * math.sin(ang))
                    if 0 <= x < PW - 2 and 0 <= y < PH - 2:
                        a[y:y + 3, x:x + 3, :3] = RED if k % 2 else GOLD; a[y:y + 3, x:x + 3, 3] = 255
        L = Image.fromarray(a, "RGBA")
        # texts
        _paste(L, text_img("pixel.art.mechanics", CREAM, fnt="silkb", outline=None), SX + 24, HEAD_Y + 6)
        lab = "FOLLOWING" if followed else "FOLLOW"
        _paste(L, text_img(lab, CREAM if followed else INK, fnt="ps2p", outline=None), bx + bw // 2, by + 3, "mt")
        ex = text_img("EXAMPLE", INK, fnt="silkb", outline=None)
        b = np.asarray(L).copy(); _rect(b, mx + mw - ex.size[0] - 3, my + 3, ex.size[0] + 2, 11, LAV); L = Image.fromarray(b, "RGBA")
        _paste(L, ex, mx + mw - ex.size[0] - 2, my + 3)
        _paste(L, text_img("pixel.art.mechanics", CREAM, fnt="silkb", outline=None), SX + 4, CAP_Y)
        _paste(L, text_img(self.post_text, LAV, fnt="silk", outline=None), SX + 4, CAP_Y + 10)
        self._comments(L, t)
        self._input(L, t)
        return L

    def _comment_row(self, L, y, handle, ckey, chex, highlight=False, big=False):
        a = np.asarray(L).copy()
        if highlight:
            _rect(a, SX + 2, y - 3, SW - 4, 16, NAVY, border=CYAN)
        _icon(a, "helmet", SX + 5, y + 1, hex_rgb(chex))
        L.paste(Image.fromarray(a, "RGBA"))
        f = "ps2p" if big else "silkb"
        nm = text_img(handle, CREAM, fnt=f, outline=None)
        _paste(L, nm, SX + 15, y)
        _paste(L, text_img(ckey.lower(), hex_rgb(chex), fnt=f, outline=None), SX + 19 + nm.size[0], y)

    def _comments(self, L, t):
        ev = self.ev
        rows = list(self.others)
        posted = t >= ev["click_post"]
        y = COM_Y
        if posted:
            u = t - ev["click_post"]
            slide = int((1 - ov.ease_out(u / 0.18)) * 8)
            self._comment_row(L, y - slide, self.user, self.ckey, self.chex, highlight=u < 0.9, big=True)
            y += 17
        for h, ck, hx in rows[:3 - int(posted)]:
            self._comment_row(L, y, h, ck, hx)
            y += 15

    def _input(self, L, t):
        ev = self.ev
        x, y, w, h = INPUT
        focused = t >= ev["click_field"] and t < ev["click_post"]
        n = sum(1 for k in ev["type_keys"] if t >= k) if t < ev["click_post"] else 0
        txt = self.typed[:n]
        a = np.asarray(L).copy()
        _rect(a, x, y, w, h, INK, border=CYAN if focused else GREY)
        _icon(a, "helmet", x + 4, y + 11, hex_rgb(self.chex))
        px, py, pw, ph = POST_BTN
        _rect(a, px, py, pw, ph, CYAN if txt else SCREEN, border=None if txt else GREY)
        L.paste(Image.fromarray(a, "RGBA"))
        if txt:                                                   # typewriter, big: the colour is the point
            tim = text_img(txt, hex_rgb(self.chex), scale=2, fnt="ps2p", outline=INK, shadow=False)
            _paste(L, tim, x + 14, y + 3)
            cx = x + 14 + tim.size[0] - 4
        else:
            if not focused:
                _paste(L, text_img("Add a comment...", GREY, fnt="silk", outline=None), x + 16, y + 11)
            cx = x + 17
        if focused and int((t - ev["click_field"]) * 4) % 2 == 0:      # blinking caret
            a = np.asarray(L).copy(); a[y + 6:y + 24, cx:cx + 2, :3] = CYAN; a[y + 6:y + 24, cx:cx + 2, 3] = 255
            L.paste(Image.fromarray(a, "RGBA"))
        _paste(L, text_img("POST", INK if txt else GREY, fnt="ps2p", outline=None), px + pw // 2, py + 3, "mt")

    # ------------------------------------------------------------------ cursor
    def targets(self):
        ev = self.ev
        fx, fy, fw, fh = FOLLOW_BTN
        return [(ev["click_field"], (PX + INPUT[0] + 90, PY + INPUT[1] + 15)),
                (ev["click_post"], (PX + POST_BTN[0] + POST_BTN[2] // 2, PY + POST_BTN[1] + POST_BTN[3] // 2)),
                (ev["click_follow"], (PX + fx + fw // 2, PY + fy + fh // 2)),
                (ev["click_like"], (PX + SX + 16, PY + ACT_Y + 10))]

    def cursor_pos(self, t):
        ev = self.ev
        start = (330.0, 560.0)
        tg = self.targets()
        t_enter = ev["phone_in"] + 0.2
        prev_t, prev_p = t_enter, start
        for (tc, p) in tg:
            t_arrive = tc - 0.06
            t_leave = prev_t + (0.12 if prev_t != t_enter else 0.0)
            if t < t_arrive:
                u = _ease((t - t_leave) / max(t_arrive - t_leave, 1e-3))
                return (prev_p[0] + (p[0] - prev_p[0]) * u, prev_p[1] + (p[1] - prev_p[1]) * u)
            prev_t, prev_p = tc, p
        u = _ease((t - prev_t - 0.25) / 0.35)                       # leaves after the like
        return (prev_p[0] + (360 - prev_p[0]) * u, prev_p[1] + (600 - prev_p[1]) * u)

    def draw_cursor(self, im, t):
        ev = self.ev
        if t < ev["phone_in"] + 0.2 or t > ev["phone_out"] + 0.1:
            return
        x, y = self.cursor_pos(t)
        clicks = [tc for tc, _ in self.targets()]
        a = np.asarray(im).copy()
        H, W = a.shape[:2]
        for tc in clicks:                                           # touch ripple
            u = t - tc
            if 0 <= u < 0.28:
                r = 3 + 26 * u
                yy, xx = np.mgrid[0:H, 0:W]
                d = np.hypot(xx - x, yy - y)
                ring = (np.abs(d - r) < 1.0) & (ov.BAYER4[yy % 4, xx % 4] < 1 - u / 0.28)
                a[ring, :3] = CYAN
        pressed = any(0 <= t - tc < 0.08 for tc in clicks)
        ox, oy = int(round(x)) + (1 if pressed else 0), int(round(y)) + (1 if pressed else 0)
        for r, row in enumerate(CURSOR):
            for c, v in enumerate(row):
                if v == "." or not (0 <= oy + r < H and 0 <= ox + c < W):
                    continue
                a[oy + r, ox + c, :3] = INK if v == "X" else (WHITE if not pressed else (200, 240, 240))
        im.paste(Image.fromarray(a, "RGBA"))

    # ------------------------------------------------------------------ steps + composition
    def steps(self, im, t):
        """1 COMMENT / 2 FOLLOW / 3 LIKE across the top: the active step glows, done steps get a gold tick."""
        ev = self.ev
        items = [("COMMENT", ev["click_post"]), ("FOLLOW", ev["click_follow"]), ("LIKE", ev["click_like"])]
        x, w = 14, 98
        for i, (lab, tdone) in enumerate(items):
            done = t >= tdone
            active = not done and (i == 0 or t >= items[i - 1][1])
            ov.panel(im, x, 86, w, 24, fill=NAVY if not done else (20, 44, 52),
                     border=GOLD if done else (CYAN if active else GREY), alpha=0.95)
            c = GOLD if done else (CREAM if active else GREY)
            ov.paste(im, text_img(f"{i + 1} {lab}", c, fnt="ps2p", outline=None), x + 5, 93)
            if done:
                ov.icon(im, "check", x + w - 10, 94, GOLD)
            x += w + 6

    def offset(self, t):
        ev = self.ev
        if t < ev["phone_in"] + 0.25:
            return int((1 - ov.ease_out((t - ev["phone_in"]) / 0.25)) * 420)
        if t >= ev["phone_out"]:
            u = min((t - ev["phone_out"]) / 0.38, 1.0)
            return int(u ** 2.2 * 460)
        return 0

    def draw(self, im, t):
        ev = self.ev
        if t < ev["phone_in"]:
            return
        dim = 0.5 if t < ev["phone_out"] else 0.5 * max(0.0, 1 - (t - ev["phone_out"]) / 0.38)
        if dim > 0:
            a = np.asarray(im).copy()
            m = ov.dither_alpha(a.shape[:2], dim) > 0
            a[m, :3] = (a[m, :3] * 0.25).astype(np.uint8)
            im.paste(Image.fromarray(a, "RGBA"))
        oy = self.offset(t)
        if oy < 460:
            L = self.layer(t)
            ov.paste(im, L, PX, PY + oy)
        if t < ev["phone_out"]:
            self.steps(im, t)
        self.draw_cursor(im, t)
