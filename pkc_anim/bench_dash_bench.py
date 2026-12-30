"""Trial reel "5 dashboard lights", second version (docs/29): one failing part per light, in metal on the bench."""
from __future__ import annotations
import math
import os

import numpy as np

from pkc_anim.bench_run import Clock, blend, shaken, sm

NAME = "dash_bench"; CK = Clock(NAME); S, P, END, WORD, DUR = CK.S, CK.P, CK.END, CK.W, CK.DUR; CLOCK = CK.raw; g = lambda *k: WORD[k]; ORDER = list(S)
POP = g("b5", "open") - .05; STOP = g("c3", "stopped"); FLASH = P["d3"]; COOK = g("d4", "cook"); FLAT0, FLAT1 = P["e2"] - .5, g("e2", "low") + .3
SETS = {}


def crank_angle(t):
    """Fast on frame 1, it slows down as the bearing seizes."""
    ts = np.linspace(0, max(t, 1e-6), 60); v = np.interp(ts, [0, P["a1b"], P["a2"], g("a2", "grinding"), END["oil"]], [11, 11, 7, 6, 2.2]); return .5 + float(np.trapezoid(v, ts))


def plan(t):
    n = CK.shot(t); T, e = S[n], END[n]; q = dict(shot=n, sparks=[], at={}); u = (t - T) / (e - T); shake = -1
    if n == "oil":
        a = crank_angle(t); x, z = .46 * math.sin(a), 1.28 + .46 * math.cos(a); heat = .55 + .45 * sm(t, P["a2"], g("a2", "grinding")); kn = .012 * math.sin(t * 95) * heat
        cam = blend(((-1.9, -5.6, 2.8), (0, -.1, 2.45), 43), ((-1.35, -4.6, 2.3), (0, -.1, 2.12), 47), sm(t, 0, P["a2"])); cam = blend(cam, ((-.95, -3.9, 1.75), (0, -.2, 1.55), 48), sm(t, P["a2"] - .1, g("a2", "metal") + .5)); pw = .75 + .25 * sm(t, P["a2"], g("a2", "grinding"))
        q.update(set=(a, heat, kn), sparks=[((x + .30 * math.cos(b), -.34, z + .30 * math.sin(b)), (2.2 * math.cos(b), -1.2, 2.2 * math.sin(b) + .8), pw) for b in (.4, 2.6, 4.1, 5.6)], focus=(0, -.35, 1.6), at=dict(part=(x, -.34, z)))
    elif n == "heat":
        h = sm(t, T - .4, g("b2", "overheating")); off = sm(t, g("b4", "off"), e); cap = sm(t, POP, POP + .20) if t < POP + .2 else 1 + .25 * (t - POP - .2)
        cam = blend(((3.0, -6.6, 3.5), (.10, 0, 2.55), 36), ((2.2, -6.2, 3.2), (.15, 0, 2.5), 38), sm(t, T, P["b5"])); cam = blend(cam, ((2.3, -4.9, 4.5), (.85, 0, 3.95), 46), sm(t, P["b5"] - .25, P["b5"] + .45)); shake = t - POP if t >= POP else -1
        q.update(set=(.25 + .75 * h, .35 + .65 * h, 9 * (min(t, g("b4", "off")) - T) + 3 * sm(t, g("b4", "off"), g("b4", "off") + 1), cap if t >= POP else .05 * sm(t, P["b5"], POP), t), focus=(.4, -.3, 2.4) if t < P["b5"] else (.95, -.2, 3.5), at=dict(part=(-.35, -.2, 1.9), cap=(.95 + .16 * cap * (t >= POP), -.2, 3.60 + .95 * cap * (t >= POP)), neck=(.95, -.05, 3.50)), steam=1.0 if t >= POP else .25 * sm(t, g("b2", "overheating"), P["b3"]))
    elif n == "battery":
        run = min(t, STOP); d = STOP - T; sp = 15 * (run - T) + (15 * .30 * (1 - math.exp(-(t - STOP) / .10)) if t > STOP else 0)
        cam = blend(((-2.9, -5.6, 3.4), (-1.05, 0, 2.15), 42), ((-2.4, -5.1, 3.1), (-1.12, -.2, 2.1), 43), sm(t, T, P["c3"])); cam = blend(cam, ((.0, -5.0, 2.6), (1.12, -.3, 2.10), 46), sm(t, P["c3"] - .30, P["c3"] + .30)); cam = blend(cam, ((-.7, -7.6, 3.4), (-.28, 0, 2.35), 33), sm(t, P["c4"] - .15, P["c4"] + .7)); shake = t - STOP if t >= STOP else -1
        q.update(set=(sp,), focus=(-1.2, -.5, 1.8) if t < P["c3"] - .1 else (1.1, -.6, 1.7), at=dict(batt=(-1.35, -.62, 1.2), part=(1.12, -.95, 1.62)), sparks=[((1.12 + .43 * math.cos(b), -.75, 1.62 + .43 * math.sin(b)), (1.8 * math.cos(b), -1.2, 1.6 * math.sin(b) + 1), .8 * (1 - sm(t, STOP + .3, STOP + .7))) for b in (.5, 1.6, 2.7)] if STOP <= t < STOP + .7 else [])
    elif n == "engine":
        beat = max(math.sin((t - FLASH) * 17), 0) ** 3 if t > FLASH else 0; h = .85 * sm(t, FLASH, COOK + .5) + .10 * beat; spr = .10 + .90 * sm(t, FLASH, COOK + .5)
        cam = blend(((3.0, -5.8, 3.3), (0, 0, 2.55), 41), ((2.1, -5.5, 2.8), (0, 0, 2.5), 42), sm(t, T, FLASH)); cam = blend(cam, ((-1.5, -4.8, 2.6), (0, 0, 2.42), 45), sm(t, FLASH - .1, COOK + .3)); shake = (t - FLASH) % .37 + .12 if FLASH < t < COOK else -1
        q.update(set=(h if t > FLASH else 0, spr), focus=(0, -.35, 1.95), at=dict(part=(-.25, -.30, 1.75)), sparks=[((x, -.35, 1.95 + z), (x * 1.4, -3.4, 1.0 + z), .25 + .7 * beat) for x, z in ((-.4, .2), (.3, -.3), (.1, .45), (-.1, -.1), (.55, .2))] if t > FLASH else [])
    else:
        f = sm(t, FLAT0, FLAT1); cam = blend(((-2.7, -5.2, 1.7), (0, -.1, 1.45), 46), ((-1.9, -4.5, 1.15), (0, -.2, 1.30), 47), sm(t, T, P["e2"] + .4)); cam = blend(cam, ((1.5, -5.6, 2.0), (0, 0, 1.70), 44), sm(t, P["g1"] - .2, DUR))
        q.update(set=(f, 0), focus=(0, -.35, .9 if t < P["g1"] else 1.2), at=dict(part=(.0, -.42, .16), nail=(0, -.4, 1.2)))
    q["cam"] = shaken(cam, shake, .035); q["at"]["mid"] = q["focus"]; return q


def build(B):
    from pkc_render.bench_dash import Dash
    return Dash()


def pose(st, q):
    n = q["shot"]; st.show(n); st.sets[n].pose(*q["set"])


# ------------------------------------------------------------------------------------------------- lettering
LIT = {"oil": "R", "heat": "R", "battery": "R", "engine": "Y", "tire": "Y"}


def lamp(im, T, name, cx, cy, scale, on, pop=1.0):
    """A warning light in its piece of dashboard, in the page's pixels."""
    from PIL import Image, ImageDraw
    from pkc_trailer.dash_icons import icon_mask
    c = {"R": (255, 62, 48), "Y": (255, 184, 28)}[LIT[name]]; col = c if on else (58, 62, 78); w, h = 48 * scale + 10 * scale, 36 * scale + 8 * scale; p = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    for i in range(3 if on else 0):
        d.rectangle([8 - 4 * i, 8 - 4 * i, w + 15 + 4 * i, h + 15 + 4 * i], outline=(*c, 120 - 38 * i), width=4)
    d.rectangle([12, 12, w + 11, h + 11], fill=(9, 11, 24, 255), outline=(*col, 255), width=scale); a = np.kron(icon_mask(name), np.ones((scale, scale), bool)); x = np.zeros((*a.shape, 4), np.uint8); x[a] = (*col, 255); ic = Image.fromarray(x, "RGBA"); p.alpha_composite(ic, (12 + 5 * scale, 12 + 4 * scale))
    if pop != 1:
        p = p.resize((int(p.width * pop), int(p.height * pop)), Image.NEAREST)
    im.alpha_composite(p, (int(cx - p.width / 2), max(int(cy - p.height / 2), 0)))


_PF = []


def steam(im, at, k, t, big):
    """Soft puffs rising from a point of the frame."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    if not _PF:
        r = np.random.default_rng(5); y, x = np.mgrid[-1:1:160j, -1:1:160j]
        for _ in range(6):
            n = sum(gaussian_filter(r.normal(size=(160, 160)), s) * s for s in (4, 9, 18)); n = (n - n.min()) / (n.max() - n.min()); a = np.clip(1 - np.hypot(x, y), 0, 1) ** 1.1 * np.clip((n - .22) * 1.7, 0, 1); q = np.zeros((160, 160, 4), np.uint8); q[..., :3] = (np.array([232, 238, 248]) * (.72 + .28 * n[..., None])).astype(np.uint8); q[..., 3] = (a * 255).astype(np.uint8); _PF.append(Image.fromarray(q, "RGBA"))
    m, life = (54, .70) if big else (10, 1.6); lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for i in range(m):
        ph = (t / life + i * .618) % 1; j = math.sin(i * 12.9) ; s = int((64 + (420 if big else 170) * ph) * (1 + .2 * j)); x = at[0] + j * (34 + (190 if big else 60) * ph); y = at[1] + (-6 if big else 0) - (620 if big else 230) * ph ** (1.25 if big else .75); al = k * (.95 if big else .6) * min(ph * (30 if big else 9) + (.3 if big else 0), 1) * (1 - ph) ** 1.1; p = _PF[i % 6].resize((s, s), Image.BILINEAR); b = np.asarray(p).copy(); b[..., 3] = (b[..., 3] * al).astype(np.uint8); lay.alpha_composite(Image.fromarray(b, "RGBA"), (max(int(x - s / 2), 0), max(int(y - s / 2), 0))) if x - s / 2 < 540 and y - s / 2 < 960 and x > 0 and y > 0 else None
    im.alpha_composite(lay)


def overlay(im, t, m, T):
    n, at = m["shot"], m["at"]; u = t - S[n]
    if n == "heat":
        big = t >= POP; k = min((t - POP) * 9, 1) if big else .8 * sm(t, g("b2", "overheating"), P["b3"]) * (1 - sm(t, P["b5"], POP)); steam(im, at["neck"] if big else (at["part"][0] + 120, at["part"][1] - 120), k, t, big)
    blink = (t * 3.4) % 1 < .55; on = True if n != "engine" or t < FLASH else blink; last = n == "tire" and t >= P["g1"] - .1
    if last:
        for i, k in enumerate(ORDER):
            lamp(im, T, k, 62 + 104 * i, 118, 1, (t * 2.4 + i * .37) % 1 < .7, 1.6)
    else:
        lamp(im, T, n, 270, 118, 3, on, 1 + (.25 * math.exp(-u * 14) if n != "oil" else 0)); T.paste(im, T.text_img(f"{ORDER.index(n) + 1}/5", T.WHITE, 4), 440, 118, "mm")
    T.caption(im, t); tag = lambda p, txt, c, t0, y=800: T.tag(im, at[p], (270, y), txt, c, t - t0)
    if n == "oil":
        (tag("part", "NO OIL", T.RED, g("a2", "oil"), 850) if t >= P["a2"] else tag("part", "STOP NOW", T.RED, g("a1b", "stop")))
    elif n == "heat":
        if t < P["b3"]:
            tag("part", "TOO HOT", T.RED, g("b2", "overheating"))
        elif t < P["b5"] - .1:
            tag("part", "PULL OVER" if t < P["b4"] else "ENGINE OFF", T.GRN, P["b3"] if t < P["b4"] else P["b4"])
        else:
            tag("cap" if t < POP + .15 else "neck", "NEVER OPEN HOT", T.RED, g("b5", "never"))
    elif n == "battery":
        if t < P["c3"] - .15:
            tag("batt", "NOT GUILTY", T.GRN, g("c2", "not"))
        elif t < P["c4"]:
            tag("part", "ALTERNATOR", T.YEL if t < STOP else T.RED, g("c3", "alternator"))
        else:
            v = 12.6 - 2.4 * sm(t, P["c4"] + .1, END[n] - .1); tag("batt", f"{v:4.1f} VOLTS", T.GRN if v > 12 else T.YEL if v > 11.2 else T.RED, P["c4"])
    elif n == "engine":
        if t < FLASH - .05:
            tag("part", "BOOK A CHECK", T.YEL, g("d2", "steady"))
        elif t < P["d4"]:
            tag("part", "PULL OVER", T.RED, g("d3", "pull"))
        else:
            tag("part", "UNBURNED FUEL" if t < COOK else "CATALYST COOKED", T.RED, g("d4", "misfiring") if t < COOK else COOK)
    elif not last:
        tag("part", "LOW ON AIR", T.YEL, g("e2", "low"))
    elif t > g("g1", "them") + .12:
        T.follow(im)


def sound(m, D):
    from pkc_audio import sfx
    from pkc_audio.bench_audio import SR, clunk
    wh = lambda t, db=-19: m.put(t - .12, sfx.whoosh(.30, True, db))

    def ding(db=-15, f=1245):
        x = sfx.tt(.5); return sfx.norm((np.sin(2 * np.pi * f * x) + .4 * np.sin(2 * np.pi * f * 2.01 * x)) * np.exp(-x / .13) * np.minimum(x / .003, 1), db)

    def noise(t0, t1, lo, hi, db, mod=0):
        d = t1 - t0; x = sfx.tt(d); y = sfx.band(sfx.noise(d), lo, hi)[:len(x)] * np.minimum(x / .06, 1) * np.minimum((d - x) / .10, 1); m.put(t0, sfx.norm(y * (1 if not mod else .55 + .45 * np.sin(2 * np.pi * mod * x)), db))
    for n in ORDER:
        f = 1245 if LIT[n] == "R" else 988; m.put(S[n] + .02, ding(-14, f)); m.put(S[n] + .19, ding(-17, f)); (wh(S[n]) if n != "oil" else None)
    noise(0, P["a2"], 1500, 6500, -27, 11); noise(P["a2"], S["heat"] - .03, 1300, 6500, -20, 17); [m.put(k, sfx.thump(.12, -17)) for k in np.arange(.05, S["heat"] - .2, .30)]; m.put(g("a1b", "stop"), sfx.impact(.6, db=-14)); m.put(g("a2", "metal"), clunk(-15))
    noise(S["heat"], g("b4", "off"), 80, 700, -26); noise(g("b2", "overheating"), P["b5"], 3000, 10000, -28); m.put(P["b3"], sfx.tap(-15)); m.put(P["b4"], sfx.tap(-15)); m.put(POP, clunk(-9)); m.put(POP, sfx.impact(.5, db=-12)); noise(POP, S["battery"] + .05, 1800, 11000, -14)
    m.put(g("c2", "not"), sfx.pop(-14)); noise(P["c3"] - .3, STOP, 500, 3200, -26, 23); m.put(STOP, clunk(-8)); m.put(STOP + .03, sfx.screech(.4, -21)); m.put(P["c4"] + .1, sfx.fall(.9, -20))
    m.put(g("d2", "steady"), sfx.pop(-16)); t = FLASH; k = 0
    while t < END["engine"] - .15:
        m.put(t, sfx.thump(.16, -11 if k % 3 == 0 else -16)); (m.put(t, ding(-20, 988)) if k % 2 == 0 else None); t += (.21, .13, .29)[k % 3]; k += 1
    noise(P["d4"], END["engine"] - .03, 250, 2600, -22); m.put(COOK, sfx.impact(.6, db=-13)); noise(FLAT0, FLAT1, 3500, 12000, -18); m.put(FLAT1 - .1, sfx.thump(.3, -11)); m.put(g("g1", "send"), sfx.pop(-12)); [m.put(k, ding(-22, 1245 if i % 2 else 988)) for i, k in enumerate(np.arange(P["g1"], DUR - .3, .36))]; m.put(g("g1", "them") + .12, sfx.pop(-13)); m.put(DUR - .42, sfx.whoosh(.42, True, -17))
