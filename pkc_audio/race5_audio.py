"""Audio of the reels "Race 5": engines first, then a coin, a wave, a die, a harpoon, a jet, a planet; a double, a line -> renders/race5_part<N>/audio/mix.wav

    .venv/bin/python -I pkc_audio/race5_audio.py 1

Effects read the same events as the picture (config/race5_part<N>.yaml). The first moment of the file is a copy of a later one.
"""
from __future__ import annotations
import importlib
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import clang, gravel, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402
from pkc_audio.race3_robot_audio import hiss, horn, step  # noqa: E402
from pkc_audio.race4_part1_audio import heart, jet, wind  # noqa: E402

PART = int(sys.argv[1]) if len(sys.argv) > 1 else 1
F = importlib.import_module(f"pkc_anim.race5_part{PART}")
OUT = os.path.join(ROOT, f"renders/race5_part{PART}/audio")
SR = 48000


def coin(db=-9):
    x = np.concatenate([bell(988, .09, db), bell(1319, .5, db)]); return x


def water(d, db=-6):
    """A lot of it: noise that swells, breaks and hisses out."""
    t = sfx.tt(d); return sfx.norm((sfx.band(sfx.noise(d)[:len(t)], 120, 1400) + .5 * sfx.band(sfx.noise(d)[:len(t)][::-1], 1800, 7000)) * np.minimum(t / .10, 1) * np.exp(-np.clip(t - .4, 0, None) / (d * .35)), db)


def twang(f=110.0, d=1.0, db=-3):
    """A rope that is suddenly tight."""
    t = sfx.tt(d); g = f * (1 + .5 * np.exp(-t / .05)) * (1 + .03 * np.sin(2 * np.pi * 9 * t)); p = 2 * np.pi * np.cumsum(g) / SR; return sfx.norm((np.sin(p) + .6 * np.sin(2 * p) + .4 * np.sin(3 * p) + .3 * np.sin(5 * p)) * np.exp(-t / (.3 * d)), db)


def mix_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); ev, S = cfg["events"], F.SHOT

    def add(t, x, g=0.0):
        x = x * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    if PART == 1:
        add(S["f_stare"]["t0"], dread(S["f_stare"]["t1"] - S["f_stare"]["t0"]), 0.0); hold = [(S["z_quiet"]["t0"] - .05, S["z_quiet"]["t1"], .0), (ev["hook2"], ev["face"], .3), (ev["taut"], ev["wrap"], .3)]
    else:
        add(S["g_door"]["t0"], dread(ev["poof"] - S["g_door"]["t0"]), -2.0); hold = [(ev["into"][1] + .25, ev["wheels"] - .1, .12), (ev["block"], ev["poof"], .30), (S["h_line"]["t0"], ev["line"], .10), (S["h_photo"]["t0"], S["h_photo"]["t0"] + .5, .5)]
    for a, b, g in hold:                                          # the music holds its breath
        i, j = int(a * SR), int(b * SR); k = int(.05 * SR); w = np.full(j - i, g, np.float32); w[:k] = np.linspace(1, g, k); w[-k:] = np.linspace(g, 1, k); y[i:j] *= w[:, None]
    sf.write(p, np.clip(y, -1, 1), SR)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], F.SHOT; L = {q["id"]: q for q in cfg["voice"]["lines"]}; track = np.zeros(sfx.n_(dur + 4)); t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])

    def put(t, x, fade=0.0, g=1.0):
        x = np.asarray(x, float).copy() * g
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(130, 139), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)

    def away(t, k=1.0):
        """A kart that is out: blow, scream of tyres, it lands somewhere."""
        put(t, sfx.impact(1.0, db=-2)); put(t, crash(.8, -3)); put(t, explosion(.8, -7), .4); put(t + .05, sfx.whoosh(.6, False, -7)); put(t + .15, slide_whistle(.6, True, -17)); put(t + .95, gravel(.4, -11), .2)

    def boost(t, n=1):
        for i in range(n):
            put(t + .38 * i, sfx.pop(-5)); put(t + .38 * i + .05, bell(1047 * 1.26 ** i, .5, -13))
    (one if PART == 1 else two)(cfg, ev, L, S, t0, t1, put, bed, away, boost)
    e = ev["standing"]; put(e - .5, sfx.riser(.5, -9)); put(e, sfx.impact(1.3, db=-2)); put(e, clang(-6, 160, .9))
    for k in range(24):
        put(e + .014 * k, sfx.key(-16))
    put(ev["cta"] + .10, bell(1319, .9, -12)); put(ev["cta"] + .22, bell(1760, 1.0, -12))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1
    for ln in cfg["voice"]["lines"]:                                # a step back while somebody speaks: the names come first
        i, j = sfx.n_(max(ln["t"] - .04, 0)), min(sfx.n_(ln["t1"] + .04), len(x)); k = sfx.n_(.04); w = np.full(j - i, .58); w[:k] = np.linspace(1, .58, k); w[-k:] = np.linspace(.58, 1, k); x[i:j] *= w
    x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.06); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def one(cfg, ev, L, S, t0, t1, put, bed, away, boost):
    g = ev["go"]; bed(0, t1("a_go"), (120, 133, 147, 158), -11, 1.45); put(g, sfx.screech(.9, -9), .4); put(g, sfx.impact(1.2, db=-3)); put(g, cheer(3.4, -13), 1.0); put(g, horn(.7, 98, -11)); bed(t0("a_side"), t1("a_side"), (150, 163, 171), -11, 1.15)
    for k in range(12):
        put(t0("a_side") + .35 + .19 * k, sfx.whoosh(.30, k % 2 == 0, -7))
    bed(t0("a_lead"), t1("a_lead"), (168, 176), -12, 1.10); put(t0("a_lead"), sfx.whoosh(.5, True, -4)); bed(t0("a_last"), t1("a_last"), (118, 178), -16, 1.2); put(t0("a_last"), sfx.impact(1.2, f0=60, f1=28, db=-6)); put(t0("a_last") + 1.2, jet(1.4, 220, 460, -14), .4)
    # the coin
    a, b, P = t0("b_coin"), ev["brake"], ev["pile"]; bed(a, b, (128, 137), -18, 1.0); put(a + .15, sfx.shimmer(1.4, -13)); put(a + .75, coin(-12)); put(b, sfx.screech(.65, -2), .15)
    for i, t in enumerate(P):
        put(t - .12, sfx.screech(.14, -8), .04); away(t); put(t, clang(-3, 200 + 40 * i, .5))
    put(P[-1] + .1, coin(-6))
    # the sign
    a, t = t0("c_sign"), ev["turn"]; bed(a, t1("c_sign"), (110, 121), -19, 1.05); put(t, clang(-3, 420, .5)); put(t, sfx.whoosh(.5, True, -5))
    for k in range(5):
        put(t + .05 + .09 * k, sfx.tap(-7 - k))
    for t in ev["astray"]:
        put(t - .45, sfx.whoosh(.5, True, -5)); put(t, gravel(.8, -5), .3); put(t + .05, slide_whistle(.7, False, -14)); put(t + .8, crash(.7, -7)); put(t + .8, sfx.thump(.4, -5))
    # the slipstream
    a, s = t0("d_tow"), ev["aside"]; bed(a, s, (148, 157, 166), -13, 1.28); put(a, wind(s - a, -16), .1); put(s - 1.0, sfx.riser(1.0, -8)); put(s, sfx.screech(.4, -4), .1); put(s, sfx.whoosh(.5, True, -3))
    for i, t in enumerate(ev["tyres"]):
        away(t); put(t, sfx.norm(sfx.band(sfx.noise(.4), 90, 700) * np.exp(-sfx.tt(.4) / .09), -2))
        for k in range(5):
            put(t + .25 + .11 * k, sfx.thump(.16, -8 - k))
    bed(t0("d_hit") + 1.0, t1("d_hit"), (134, 147), -18, 1.1)
    # the wave
    a, s = t0("e_pud"), ev["splash"]; bed(a, t1("e_wave"), (124, 136), -18, 1.06); put(s - .35, sfx.whoosh(.35, True, -4)); put(s, water(3.0, 0), .6); put(s, sfx.impact(1.4, f0=70, f1=26, db=-3)); put(s, rumble(1.8, -7), .6)
    for t in ev["washed"]:
        put(t, water(1.0, -4), .3); put(t, sfx.thump(.4, -3)); put(t, slide_whistle(.7, False, -11)); put(t + .1, crash(.5, -9))
    # eye to eye
    a, b = t0("f_stare"), t0("f_out"); bed(a, b, (88, 93), -20, 1.0); put(a, heart(b - a, .52, -4)); bed(b, ev["fence"][0], (140, 151), -15, 1.2)
    for t in ev["fence"]:
        put(t, sfx.impact(1.2, db=0)); put(t, crash(1.0, -1)); put(t + .03, sfx.norm(sfx.band(sfx.noise(.3), 300, 3500) * np.exp(-sfx.tt(.3) / .05), -2)); put(t + .06, sfx.whoosh(.6, False, -5))
    put(b + .35, sfx.tap(-14)); put(b + .7, sfx.tap(-14))
    # the die
    a, t, z = t0("g_dice"), ev["throw"], ev["four"]; bed(a, t1("g_four"), (130, 141), -19, 1.05)
    for k in range(5):
        put(a + .10 + .10 * k, sfx.tap(-9))
    put(t, sfx.whoosh(.6, True, -4)); put(t, slide_whistle(.5, True, -14))
    for k, d in enumerate((.68, .34, 0.0)):
        put(max(z - d, 0), sfx.thump(.35, -4 + 2 * k)); put(max(z - d, 0), clang(-14, 260, .2))
    put(z + .04, bell(1568, .9, -9)); put(z + .16, bell(2093, 1.0, -10))
    for t in ev["bowled"]:
        away(t); put(t, clang(-5, 330, .3))
    # racing
    a, b = t0("h_lead"), t1("h_climb"); bed(a, b, (156, 167, 178), -11, 1.12)
    for t in (ev["swap"] - 1.0, ev["swap"], ev["swap"] + .9, t0("h_mid") + .1, t0("h_mid") + .7, *(t0("h_low") + .5 + .16 * k for k in range(6)), *(t0("h_climb") + .2 * k for k in range(1, 14))):
        put(t, sfx.whoosh(.32, int(t * 7) % 2 == 0, -6))
    put(t0("h_mid"), sfx.screech(1.0, -11), .3); put(t0("h_climb"), jet(t1("h_climb") - t0("h_climb"), 260, 560, -12), .3); put(t0("h_climb") + 1.8, cheer(1.6, -14), .6)
    # the harpoon
    a = t0("y_show"); bed(a, t1("y_two"), (126, 136), -18, 1.05); boost(a + .18); put(a + 1.3, servo(.40, 120, 480, -6)); put(a + 1.62, clang(-3, 380, .5)); s, h = ev["shot0"], ev["hook0"]; put(s, sfx.impact(.7, db=-1)); put(s, hiss(.4, -6)); put(s, sfx.whoosh(max(h - s, .25), True, -3)); put(h, clang(-1, 620, .5)); put(h + .1, twang(130, .7, -8))
    for i, t in enumerate(ev["yank"]):
        put(t - .28, sfx.whoosh(.26, True, -6)); put(t, twang(150 + 30 * i, .7, -4)); put(t, sfx.screech(.45, -4), .1); put(t + .05, slide_whistle(.7, False, -8)); put(t + .32, sfx.whoosh(.45, False, 0)); put(t + .75, crash(.8, -4)); put(t + .75, sfx.impact(.9, db=-5))
    h, t = ev["hook2"], ev["face"]; put(h, clang(-5, 620, .3)); put(h + .05, twang(180, .5, -6)); put(max(t - .5, h), sfx.riser(.5, -6)); put(t, sfx.impact(1.6, f0=110, f1=26, db=1)); put(t, clang(0, 240, 1.2)); put(t, crash(1.0, -1)); put(t + .25, bell(2349, .9, -11)); put(t + .5, bell(1976, .9, -12)); put(t + .75, bell(2349, .9, -13)); bed(t0("y_face"), t1("y_face"), (126, 137), -20, 1.0)
    # the jet
    a, i = t0("z_jet"), ev["ignite"]; bed(a, i, (118, 128), -18, 1.05); boost(a + .80, 2); put(a + .95, servo(.35, 130, 500, -7)); put(a + 1.22, clang(-3, 300, .5)); put(a + 1.3, jet(i - a - 1.3, 180, 520, -13), .1); x = L["z1"]["t1"] - 1.0; put(x, slide_whistle(.7, False, -9)); e = t1("z_space")
    put(i, explosion(1.4, -1), .4); put(i, sfx.impact(1.4, db=0)); put(i, jet(e - i, 420, 980, -4), .05); put(i, rumble(e - i, -5), .05); q = i
    while q < t0("z_off"):
        put(q, sfx.screech(.42, -6), .1); put(q + .1, sfx.whoosh(.4, True, -7)); q += .60
    r = ev["ramp"]; put(r, sfx.impact(1.2, db=0)); put(r, crash(.7, -5)); put(r, slide_whistle(e - r, True, -7)); put(r, cheer(1.0, -14), .4)
    # nobody can hear an engine out there
    a, b = t0("z_quiet"), t1("z_quiet"); put(a, sfx.shimmer(b - a, -24)); put(a + .55, sfx.norm(sfx.band(sfx.noise(.16), 150, 900) * np.exp(-sfx.tt(.16) / .04), -12)); put(a + .95, sfx.norm(sfx.band(sfx.noise(.14), 150, 800) * np.exp(-sfx.tt(.14) / .03), -16)); put(L["z4"]["t1"] + .05, bell(2093, .6, -20))
    # the lamp post
    a, s, h, t, w = t0("w_blind"), ev["shot1"], ev["post"], ev["taut"], ev["wrap"]; bed(a, t, (124, 135), -16, 1.08)
    for k in range(3):
        put(a + .3 + .5 * k, sfx.screech(.25, -13), .1)
    put(s, sfx.impact(.7, db=-1)); put(s, hiss(.4, -6)); put(s, sfx.whoosh(h - s, True, -4)); put(h, clang(0, 880, 1.0)); put(t - .3, sfx.riser(.3, -6)); put(t, twang(92, 1.3, 0)); put(t, sfx.impact(1.3, db=0)); put(t + .1, sfx.screech(.5, -6), .1)
    for k in range(5):
        put(t + .32 + .13 * k, sfx.whoosh(.16, k % 2 == 0, -4))
    put(w, sfx.impact(1.2, db=-1)); put(w, crash(.9, -3)); put(w, clang(-2, 300, 1.0)); put(w, explosion(.8, -8), .4); put(w + .35, bell(2349, .8, -13)); a, b = t0("w_end"), ev["standing"]; bed(a, b, (160, 171, 182), -12, 1.12); put(a, sfx.whoosh(.6, True, -4)); put(a + .7, jet(b - a - .7, 260, 520, -14), .3); put(b - 1.6, cheer(1.6, -14), .5)


def two(cfg, ev, L, S, t0, t1, put, bed, away, boost):
    bed(0, t1("a_lap"), (150, 162, 173), -11, 1.12); put(0, bell(1568, .5, -8)); put(.22, bell(1568, .5, -8)); put(.44, bell(1568, .9, -8)); put(.05, cheer(3.0, -13), 1.0)
    for k in range(9):
        put(.45 + .19 * k, sfx.whoosh(.30, k % 2 == 0, -6))
    bed(t0("a_two"), t1("a_two"), (168, 176), -13, 1.08); put(t0("a_two"), sfx.whoosh(.5, True, -5))
    # one gap
    a, j = t0("b_three"), ev["jam"]; bed(a, j, (132, 141, 150), -13, 1.3); put(j - 1.0, sfx.riser(1.0, -8)); put(j - .3, sfx.screech(.3, -5), .05); put(j, sfx.impact(1.3, db=0)); put(j, clang(0, 170, 1.0)); put(j, crash(.8, -4)); put(j + .05, sfx.screech(ev["pop"][0] - j, -9), .1)
    for i, t in enumerate(ev["pop"]):
        put(t, sfx.pop(0)); away(t)
    # the mirror
    a, f = t0("c_mir"), ev["flash"]; bed(a, t1("c_blind"), (124, 134), -18, 1.05); put(a + .3, sfx.whoosh(.35, True, -8)); put(f - .5, sfx.whoosh(.4, True, -7)); put(f, sfx.shimmer(1.6, -4)); put(f, bell(2637, 1.4, -7)); put(f + .02, sfx.impact(1.0, db=-6))
    for t in ev["blind"]:
        put(t - .5, sfx.screech(.5, -6), .1); away(t)
    # the dust
    a, d = t0("d_dust"), ev["dust"]; bed(a, t1("d_dust"), (134, 146), -17, 1.1); put(d - .8, gravel(1.6, -2), .4); put(d - .3, rumble(1.6, -9), .5); i, w = ev["into"], ev["wheels"]; bed(t0("d_in"), i[1] + .1, (138, 147), -15, 1.2); put(t0("d_in"), wind(t1("d_in") - t0("d_in"), -19), .3)
    for t in i:
        put(t, sfx.whoosh(.35, True, -5))
    for k, t in enumerate(cfg["out_at"][q] for q in (32, 25)):
        put(t, crash(.7, -5)); put(t, sfx.impact(.8, db=-6)); put(t + .06, clang(-9, 240 + 60 * k, .4))
    for k in range(8):
        put(w + .06 * k, sfx.pop(-7)); put(w + .30 + .13 * k, sfx.thump(.14, -7 - .8 * k))
    put(w + .25, slide_whistle(.8, False, -12)); put(w + 1.05, bell(1976, .6, -15))
    # the wheel
    l, d = ev["loose"], ev["drop"]; bed(t0("e_loose"), t1("e_hits"), (136, 147), -17, 1.06)
    for k in range(4):
        put(l - .30 + .07 * k, sfx.tap(-6))
    put(l, sfx.pop(-1)); put(l, clang(-5, 700, .3)); put(l + .1, sfx.norm(sfx.band(sfx.noise(d - l), 2500, 8000), -12), .05); away(d); H = ev["hits"]
    for t in (H[0] - .35, H[1] - .75):
        put(t, sfx.thump(.3, -3)); put(t, slide_whistle(.35, True, -13))
    for t in H:
        put(t, clang(-1, 280, .6)); away(t)
    put(ev["twelve"], sfx.impact(1.2, db=-3)); bed(t0("e_left"), t1("e_left"), (158, 168), -14, 1.08)
    # five
    a, b = t0("f_five"), t1("f_five"); bed(a, b, (150, 162, 174), -13, 1.2); put(a, jet(b - a, 240, 640, -11), .4)
    for k, t in enumerate(ev["passes"]):
        put(t - .18, sfx.whoosh(.40, k % 2 == 0, -2)); put(t - .10, sfx.screech(.22, -9), .08); put(t, bell(784 * 2 ** ((0, 2, 4, 7, 12)[k] / 12), .5, -11))
    put(ev["passes"][-1] + .1, cheer(1.8, -13), .7)
    # the double
    a, s, c, z = t0("g_door"), ev["shut"], ev["split"], ev["poof"]; bed(a, t1("g_block"), (128, 139, 148), -18, 1.03); put(s, clang(-2, 120, 1.0)); put(s, sfx.impact(1.2, db=-3)); boost(t0("g_copy") + .15); put(c - .5, sfx.riser(.5, -7)); put(c, sfx.shimmer(1.3, -5)); put(c, sfx.whoosh(.6, True, -4)); put(c, bell(1175, .9, -10)); put(c + .10, bell(1175, .9, -10)); put(ev["block"] - .3, sfx.screech(.5, -7), .1); put(ev["block"], sfx.whoosh(.4, False, -6)); put(z - .6, heart(.6, .3, -4)); put(z, sfx.pop(2)); put(z, sfx.norm(sfx.band(sfx.noise(.9), 200, 2600) * np.exp(-sfx.tt(.9) / .16), -1)); put(z + .06, sfx.shimmer(.9, -11)); put(z + .1, jet(1.6, 320, 760, -7), .3); put(z + .15, sfx.whoosh(.8, True, -2)); a = t0("g_third"); bed(a, t1("g_third"), (156, 167), -13, 1.12); put(ev["third"], sfx.impact(1.2, db=-2)); put(ev["third"] - .4, cheer(2.6, -9), .8)
    # the brothers
    a, b = t0("h_duel"), t0("h_swap"); bed(a, b, (150, 156), -15, 1.12); put(a, wind(b - a, -20), .1); put(L["h1"]["t"] + 1.9, heart(b - L["h1"]["t"] - 1.9, .5, -3)); bed(b, t1("h_swap"), (170, 181), -10, 1.22)
    for k, t in enumerate(ev["leads"]):
        put(t - .15, sfx.whoosh(.40, k % 2 == 0, -1)); put(t, sfx.engine([(0, 190 + 14 * k), (.3, 340), (.6, 260)], .6, db=-10), .2); put(t, sfx.thump(.3, -4))
    a, z = t0("h_line"), ev["line"]; put(a, sfx.whoosh(.9, False, -3)); put(a + .1, heart(z - a - .15, .74, 0)); put(a, sfx.norm(sfx.engine([(0, 70), (z - a, 62)], z - a, db=-14), -20), .1); put(z - 1.2, sfx.riser(1.2, -7)); put(z, sfx.key(0)); put(z, sfx.impact(1.8, f0=100, f1=24, db=0)); put(z + .02, cheer(5.0, -7), 1.6); put(z, explosion(1.2, -10), .5); c = t0("h_photo"); put(c, sfx.key(-1)); put(c + .06, sfx.whoosh(.25, True, -9)); put(c + .12, sfx.pop(-6)); put(c + .37, sfx.pop(-6)); put(c + .4, bell(1568, 1.0, -10)); h = ev["champ"]; put(h, horn(1.2, 98, -9)); put(h, sfx.shimmer(2.0, -10)); put(h, step(.8, -10))
    for k, f in enumerate((784, 988, 1175, 1568)):
        put(h + .11 * k, bell(f, 1.1, -10))


def opening(cfg):
    """A moment of later, without the commentator, then the story from its start."""
    o = cfg["open"]; rd = lambda q: sf.read(os.path.join(OUT, q), always_2d=True)[0]; y, x = rd("story.wav"), rd("music.wav") * .5 + rd("sfx.wav"); i, n = int(o["from"] * SR), int(round(o["len"] * SR)); x = x[i:i + n].copy(); x = np.tanh(x * .22 / np.sqrt(np.mean(x ** 2)))      # noqa: E731
    k = int(.10 * SR); x[:240] *= np.linspace(0, 1, 240)[:, None]; x[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(os.path.join(OUT, "mix.wav"), np.concatenate([x, y]).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = {**F.CFG}; cfg["voice"] = {**cfg["voice"], "lines": [{k: v for k, v in ln.items() if k not in ("tempo", "cut")} for ln in cfg["voice"]["lines"]]}; _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    mix_music(cfg); build_sfx(cfg); A.mix(cfg, True, "story.wav"); opening(cfg); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
