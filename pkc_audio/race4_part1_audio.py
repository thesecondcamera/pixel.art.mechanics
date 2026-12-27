"""Audio of the reel "Race 4, part 1": the plot in the garage, the powers, the clouds, five duels, everybody -> renders/race4_part1/audio/mix.wav

    .venv/bin/python -I pkc_audio/race4_part1_audio.py

Effects read the same events as the picture (config/race4_part1.yaml). The first moment of the file is a copy of the last jump.
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race4_part1 as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import clang, gravel, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402
from pkc_audio.race3_robot_audio import hiss, horn, step  # noqa: E402

OUT = os.path.join(ROOT, "renders/race4_part1/audio")
SR = 48000


def jet(d, f0, f1, db=-8):
    """A turbine that spins up: a whine of two tones over air."""
    t = sfx.tt(d); f = f0 + (f1 - f0) * (t / d) ** 1.6; p = 2 * np.pi * np.cumsum(f) / SR; x = .5 * np.sin(p) + .3 * np.sin(1.503 * p) + .2 * np.sin(2.01 * p) + .9 * sfx.band(sfx.noise(d), 500, 5200)[:len(t)] * (.2 + .8 * t / d)
    return sfx.norm(x * np.minimum(t / .05, 1) * np.minimum((d - t) / .05, 1), db)


def fire(d, db=-20):
    """Crackle."""
    t = sfx.tt(d); rng = np.random.default_rng(5); x = np.zeros(len(t))
    for i in rng.integers(0, max(len(t) - 900, 1), int(38 * d)):
        k = rng.integers(200, 900); x[i:i + k] += rng.uniform(.2, 1) * rng.normal(0, 1, k) * np.exp(-np.arange(k) / (k / 5))
    return sfx.norm(sfx.band(x, 700, 7000) + .35 * sfx.band(sfx.noise(d), 90, 500)[:len(t)], db)


def saw(d, f=640.0, db=-9, load=0.0):
    """A circular saw: teeth on air, a whine that sinks when it bites (load 0..1)."""
    t = sfx.tt(d); g = f * (1 + .02 * np.sin(2 * np.pi * 5 * t)) * (1 - .28 * load * np.exp(-((t / d - .5) / .28) ** 2)); p = np.cumsum(g) / SR; x = sum((2 * ((k * p) % 1) - 1) * a for k, a in ((1, .5), (2.01, .35), (3.98, .3))); return sfx.norm(sfx.band(x, 300, 7000) + .5 * sfx.band(sfx.noise(d)[:len(t)], 3000, 9000) * (.6 + .4 * np.sign(np.sin(2 * np.pi * 47 * t))), db)


def hoof(db=-6):
    """One hoof on asphalt."""
    d = .11; t = sfx.tt(d); x = np.sin(2 * np.pi * (320 - 900 * t) * t) * np.exp(-t / .018) + .6 * sfx.band(sfx.noise(d)[:len(t)], 900, 3400) * np.exp(-t / .010); y = sfx.norm(x, db); z = sfx.thump(.11, db - 3); n = min(len(y), len(z)); y[:n] += z[:n]; return y


def gallop(d, every=.40, db=-7):
    """Two horses: groups of three beats, twice, not together."""
    x = np.zeros(sfx.n_(d + .2))
    for off, g in ((0.0, 1.0), (.17, .7)):
        for a in np.arange(off, d, every):
            for k, q in enumerate((0, .10, .19)):
                h = hoof(db - 2 * (k == 1)) * g; i = sfx.n_(a + q); h = h[:max(len(x) - i, 0)]; x[i:i + len(h)] += h
    return x


def neigh(d=1.1, f=900.0, db=-6):
    """A horse that means it: a shaking voice that climbs, then falls."""
    t = sfx.tt(d); u = t / d; g = f * (.65 + .75 * np.sin(np.pi * np.minimum(u * 1.15, 1)) ** .8) * (1 + .10 * np.sin(2 * np.pi * 13 * t)); p = 2 * np.pi * np.cumsum(g) / SR; x = (np.sin(p) + .6 * np.sin(2 * p + .4) + .4 * np.sin(3 * p) + .22 * np.sin(5 * p)) * (.7 + .3 * np.sin(2 * np.pi * 13 * t)) + .35 * sfx.band(sfx.noise(d)[:len(t)], 1200, 5200); return sfx.norm(np.tanh(1.3 * x) * np.minimum(t / .05, 1) * np.clip((d - t) / (.45 * d), 0, 1), db)


def minigun(d, rate=34.0, db=-4):
    """Many barrels: a burst every 1/rate s, on a motor."""
    t = sfx.tt(d); ph = (t * rate) % 1 / rate; e = np.exp(-ph / .007); x = e * (sfx.band(sfx.noise(d)[:len(t)], 200, 6500) + 1.2 * np.sin(2 * np.pi * 95 * ph)); y = sfx.norm(np.tanh(2 * x), db); m = servo(d, 260, 300, db - 14)[:len(y)]; y[:len(m)] += m; return y


def murmur(d, voices=7, db=-24):
    """People who whisper together."""
    rng = np.random.default_rng(4); t = sfx.tt(d); x = np.zeros(len(t))
    for _ in range(voices):
        r, p, lo = rng.uniform(3.2, 5.6), rng.uniform(0, 6.28), rng.uniform(500, 1300); x += sfx.band(sfx.noise(d)[:len(t)] * rng.choice([-1, 1]), lo, lo * 2.6) * np.clip(np.sin(2 * np.pi * r * t + p) + .4 * np.sin(2 * np.pi * r * .37 * t), 0, None)
    return sfx.norm(x, db)


def whistle(notes, db=-17):
    """Somebody whistles as if nothing had happened. notes: (seconds, hertz)."""
    out = []
    for d, f in notes:
        t = sfx.tt(d); out.append((np.sin(2 * np.pi * f * t + .35 * np.sin(2 * np.pi * 6 * t)) + .04 * sfx.noise(d)[:len(t)]) * np.minimum(t / .02, 1) * np.clip((d - t) / .04, 0, 1) if f else np.zeros(len(t)))
    return sfx.norm(np.concatenate(out), db)


def heart(d, every=.62, db=-3):
    x = np.zeros(sfx.n_(d + .5))
    for a in np.arange(0, d, every):
        for q, g in ((0, 0), (.17, -5)):
            h = sfx.thump(.32, db + g); i = sfx.n_(a + q); h = h[:len(x) - i]; x[i:i + len(h)] += h
    return x


def wind(d, db=-18, lo=180, hi=900):
    t = sfx.tt(d); return sfx.norm(sfx.band(sfx.noise(d)[:len(t)], lo, hi) * (.7 + .3 * np.sin(2 * np.pi * .4 * t)), db)


def mix_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); ev, S = cfg["events"], F.SHOT

    def add(t, x, g=0.0):
        x = x * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    add(0.0, dread(S["p_shh"]["t0"]), -2.0); add(S["p_stare"]["t0"], dread(S["r_go"]["t0"] - S["p_stare"]["t0"]), 1.0); add(S["e_look"]["t0"] - .3, dread(ev["ram"][0] - S["e_look"]["t0"]), 2.0); add(S["g_two"]["t0"], dread(S["g_leap"]["t0"] - S["g_two"]["t0"]), -2.0)
    for a, b, g in ((S["f_tip"]["t1"] - 1.0, ev["slam"], .35), (S["f_duel"]["t0"] + .6, ev["boom"], .28), (S["g_two"]["t0"], S["g_leap"]["t0"], .22), (ev["leap"] + .15, ev["standing"], .35)):                         # the music holds its breath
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
        put(t, sfx.impact(1.0, db=-2)); put(t, crash(.8, -3)); put(t, explosion(.8, -7), .4); put(t + .05, sfx.whoosh(.6, False, -7)); put(t + .15, slide_whistle(.6, True, -17)); put(t + .95, gravel(.4, -10), .2)
    # the garage: whispers, then nothing at all, a drop of water, somebody whistles
    hush = L["a4"]["t"] + .55; put(0, sfx.impact(1.2, db=-5)); put(0, wind(hush, -30)); put(.2, murmur(hush - .2), .05)
    for t in (t0("p_ring"), t0("p_plan")):
        put(t, sfx.whoosh(.3, True, -15))
    for k in range(9):
        put(hush + .05 + .06 * k, sfx.tap(-13 - (k % 3) * 2))
    put(hush, sfx.screech(.25, -17), .1); put(hush + .30, clang(-16, 900, .3)); a = t0("p_walk"); put(a - .1, whistle(((.16, 1050), (.16, 1180), (.30, 1400), (.14, 0), (.16, 1180), (.34, 1050))), 0); put(a + 3.1, whistle(((.16, 1400), (.16, 1250), (.4, 1050)), -20)); put(a + 2.0, sfx.pop(-20)); put(a + 2.35, bell(1900, .5, -26))
    for k, t in enumerate(np.arange(hush + .5, t1("p_walk"), .36)):
        put(t, sfx.tap(-9 if k % 2 else -11)); put(t, sfx.thump(.10, -15))
    for k in range(7):
        put(t0("p_stare") + .08 * k, sfx.tap(-15))
    put(t0("p_stare") + .5, sfx.impact(1.4, f0=60, f1=26, db=-6)); put(L["a7"]["t"], heart(1.2, .55, -6))
    # the start
    g = ev["go"]; put(g - .9, sfx.riser(.9, -10)); bed(t0("r_go"), t1("r_go"), (120, 133, 147, 158), -12, 1.45); put(g, sfx.screech(.9, -9), .4); put(g, cheer(3.4, -13), 1.0); put(g, horn(.7, 98, -11)); bed(t0("r_side"), t1("r_side"), (150, 163, 171), -12, 1.15)
    for k in range(8):
        put(t0("r_side") + .30 + .17 * k, sfx.whoosh(.30, k % 2 == 0, -7))
    # saws
    a, sp = ev["arms"], ev["spin"]; bed(t0("r_saw"), t1("r_saw"), (128, 139), -19); put(t0("r_saw") + .1, sfx.pop(-6)); put(a, servo(.55, 110, 420, -6)); put(a, hiss(.4, -13)); put(a + .55, clang(-6, 300, .4)); put(a + .75, clang(-5, 360, .4)); put(a + .8, saw(max(sp - a - .8, .2) + .1, 380, -14), .05); put(sp, saw(t1("r_saw") - sp, 720, -9)); put(sp, sfx.impact(.8, db=-6))
    a, b = t0("r_cut"), t1("r_cut"); bed(a, b, (134, 147), -18, 1.1); put(a, saw(b - a, 700, -16), .2)
    for t in ev["slice"]:
        put(t - .28, sfx.whoosh(.30, True, -5)); put(t - .05, saw(.42, 880, -2, 1.0), .12); away(t)
    # horses
    a, t = t0("r_fire"), ev["ignite"]; bed(a, t1("r_fire"), (126, 137), -19); put(a + .1, sfx.pop(-6)); put(t - 1.0, sfx.riser(1.0, -11)); put(t - .8, rumble(1.6, -10), .6); put(t, explosion(1.3, -2), .5); put(t, fire(t1("r_run") - t, -17), .3); put(t + .12, neigh(1.15, 900, -4)); put(t + .5, gallop(t1("r_fire") - t - .5, .40, -8))
    a, b = t0("r_run"), t1("r_run"); bed(a, b, (138, 149), -18, 1.1); put(a, gallop(b - a, .36, -5)); put(a + .1, neigh(.8, 1050, -9))
    for t in ev["trample"]:
        put(t - .06, hoof(0)); put(t, hoof(0)); away(t)
    put(b - .9, neigh(.8, 980, -9))
    # it flies
    a, t, q = t0("r_lift"), ev["lift"], ev["gun_out"]; bed(a, t, (132, 144), -18); put(a + .1, sfx.pop(-6)); put(t - .35, servo(.35, 200, 90, -9)); put(t - .05, sfx.impact(1.1, db=-4)); put(t, jet(t1("r_gun") - t, 240, 520, -12), .3); put(t, sfx.whoosh(.9, True, -4)); put(q - .05, servo(.4, 130, 520, -7)); put(q + .3, clang(-4, 420, .3)); put(q + .35, servo(max(t1("r_lift") - q - .35, .2), 220, 620, -11))
    s = ev["strafe"]; put(s[0] - .45, minigun(s[2] + .70 - s[0], 34, -4), .05)
    for t in s:
        put(t, explosion(1.0, -2), .4); away(t); put(t - .2, clang(-10, 1500, .15))
    # the tank
    a, c = t0("r_tank"), ev["clack"]; bed(a, c[0], (92, 101), -17); put(a, sfx.impact(1.2, f0=60, f1=28, db=-7))
    for k in range(9):
        put(a + .27 + .13 * k, sfx.pop(-8)); put(a + .27 + .13 * k, bell(660 * 2 ** (k / 12), .35, -15))
    put(c[0] - .7, servo(.65, 90, 260, -8)); put(c[0] - .4, sfx.riser(.4, -9))
    for i, t in enumerate(c):
        put(t - .25, servo(.22, 140, 300, -8)); put(t, clang(-1, 150 + 26 * i, .9)); put(t, sfx.impact(1.2, f0=95, f1=28, db=-1)); put(t, step(1.0, -5))
    put(c[2] + .05, horn(1.3, 44, -4)); put(c[2], cheer(2.4, -13), .9); bed(c[0], t1("r_tank"), (52, 59, 66), -14, 1.15)
    # racing
    a, b = t0("c_pass"), t1("c_two"); bed(a, b, (150, 162, 173), -13, 1.16)
    for t in (ev["pass"] - .3, ev["pass"] + .5, t0("c_two")):
        put(t, sfx.whoosh(.55, True, -4))
    put(ev["pass"] - .4, sfx.screech(.5, -10), .2); put(ev["pass"] - .9, jet(1.8, 260, 480, -15), .4); t = ev["two"]; put(t - .15, sfx.screech(.4, -8), .2); put(t, sfx.norm(sfx.band(sfx.noise(1.9), 2500, 8000), -17), .1); put(t, slide_whistle(.5, True, -13)); put(t + 1.95, sfx.thump(.4, -2)); put(t + 1.95, sfx.screech(.3, -10), .1); put(t + 2.0, cheer(1.2, -15), .5)
    # the road stands up, the clouds
    a, r = t0("d_rise"), ev["rise"]; bed(a, t1("d_climb"), (120, 131, 142), -16, 1.3); put(r - .3, rumble(3.6, -4), 1.0); put(r, horn(1.4, 40, -6))
    for i in range(15):
        put(r + .10 * i, step(.6, -6)); put(r + .10 * i + .05, clang(-15, 170 * 2 ** (i / 9), .25))
    put(t0("d_climb"), wind(t1("e_wheel") - t0("d_climb"), -19), .6); put(t0("d_climb"), slide_whistle(1.6, True, -20)); o = ev["out_of"]; put(o - .8, sfx.riser(.8, -8)); put(o, sfx.whoosh(1.0, True, -2)); put(o, sfx.shimmer(1.8, -9)); put(o + .2, bell(1047, 1.6, -14)); put(o + .35, bell(1319, 1.6, -14)); put(o + .5, bell(1568, 1.8, -14)); bed(t0("d_cloud"), t1("e_wheel"), (138, 150), -21, 1.05)
    m = ev["melt"]; put(m, sfx.fall(.36, -8)); put(m, hiss(1.8, -9)); put(m, rumble(2.4, -9), .8); put(m + .1, slide_whistle(1.2, False, -15)); put(t0("e_fall"), hiss(t1("e_fall") - t0("e_fall"), -17), .3)
    for i, t in enumerate(ev["fall"]):
        put(t - .1, hiss(.5, -7), .2); put(t, sfx.pop(-3)); put(t, sfx.impact(.7, f0=80, f1=30, db=-7)); put(t + .03, slide_whistle(1.0, False, -7)); put(t + .9, sfx.thump(.3, -15))
    t = ev["wheel"]; put(t - .55, sfx.screech(.6, -5), .1); put(t - .5, hiss(.5, -10)); put(t, sfx.thump(.3, -3)); put(t, jet(.9, 260, 520, -11), .3); put(t + .1, sfx.whoosh(.6, True, -5)); bed(t0("e_down"), t1("e_down"), (150, 161), -14, .8); put(t0("e_down"), sfx.whoosh(1.0, False, -5)); put(t0("e_down"), rumble(1.0, -13), .3)
    # looks
    a, b = t0("e_look"), t0("f_bro"); bed(a, t1("f_bro"), (84, 92), -26, 1.0); E = t1("e_look") - a
    for q in (0, .27, .52, .77):
        put(a + q * E, sfx.whoosh(.22, True, -9)); put(a + q * E + .05, sfx.thump(.4, -4))
    n = L["f0"]["t"]; put(n - .12, sfx.impact(1.4, f0=70, f1=26, db=-3)); q = L["f0"]["t1"] + .05
    for i in range(3):
        put(q + i * (b - q) / 3, sfx.whoosh(.22, True, -6)); put(q + i * (b - q) / 3, sfx.engine([(0, 90), (.25, 190), (.5, 130)], .5, db=-13), .15)
    put(b, heart(t1("f_bro") - b, .5, -5))
    # duels
    def grind(a, b, db=-8):
        put(a, sfx.screech(b - a, db - 2), .1); put(a, sfx.norm(sfx.band(sfx.noise(b - a), 900, 5200) * (1 + .6 * np.sign(np.sin(2 * np.pi * 27 * sfx.tt(b - a))))[:sfx.n_(b - a)], db - 4), .1)
    bed(t0("f_ram"), t1("f_tip"), (54, 61, 122, 133), -16, 1.1); t, z = ev["ram"][0], ev["crush"]; put(t - .5, sfx.engine([(0, 140), (.5, 230)], .5, db=-9), .05); put(t, clang(-1, 190, .8)); put(t, sfx.impact(1.1, db=-1)); put(t, crash(.7, -5)); grind(t, t + .8); put(z - .3, sfx.whoosh(.32, True, -2)); put(z, clang(0, 130, 1.0)); put(z, sfx.impact(1.3, f0=100, f1=26, db=0)); put(z, explosion(1.2, -3), .4); away(z + .02)
    j, z = ev["jump"], ev["bat"]; put(j - .35, sfx.engine([(0, 150), (.35, 260)], .35, db=-9), .05); put(j, sfx.whoosh(max(z - j, .3), True, -5)); put(j, slide_whistle(max(z - j, .3), True, -12)); put(z - .32, servo(.30, 180, 520, -5)); put(z - .25, sfx.whoosh(.28, True, 0)); put(z, clang(0, 520, 1.2)); put(z, sfx.impact(1.3, f0=120, f1=32, db=0)); put(z, crash(.8, -5)); put(z + .08, cheer(1.6, -13), .6); put(z + .1, slide_whistle(1.3, True, -9)); put(z + 1.35, bell(2637, .8, -12))
    w, z = ev["wedge"], ev["slam"]; put(w, clang(-1, 170, .8)); put(w, sfx.impact(1.1, db=-1)); grind(w, t0("f_lean"), -9); put(w, servo(t0("f_lean") - w, 70, 230, -9), .1); put(w, rumble(z - w, -9), .2)
    for k in range(6):
        put(w + .4 + .5 * k, clang(-13, 230 + 50 * k, .2))
    grind(t0("f_lean"), z - .3, -14); put(z - .8, sfx.riser(.7, -8)); put(z - .30, sfx.whoosh(.32, False, 0)); put(z, sfx.impact(1.8, f0=110, f1=22, db=1)); put(z, clang(-1, 110, 1.2)); put(z, step(1.6, 0)); put(z + .01, crash(1.0, -2)); put(z + .12, crash(.9, -3)); put(z + .12, explosion(1.1, -5), .4); put(z + .3, cheer(1.4, -14), .6)
    a, b = t0("f_duel"), ev["fire"]; bed(a, a + 1.4, (120, 131), -17, 1.4); put(a, wind(b - a, -20), .1); put(a + .95, sfx.whoosh(.25, True, -8)); put(a + 1.0, heart(b - a - 1.0, .66, -2)); put(b, sfx.impact(1.2, f0=120, f1=26, db=0)); put(b, explosion(.6, -2), .2); put(b + .02, sfx.whoosh(.3, True, -4)); z = ev["boom"]; put(z, explosion(2.4, 1), 1.0); put(z, sfx.impact(1.8, f0=90, f1=22, db=0)); put(z, crash(1.2, -5)); put(z + .1, sfx.fall(.36, -10)); put(z + .3, sfx.whoosh(1.3, False, -5)); put(z + 1.0, sfx.whoosh(.9, True, -5)); put(z + 1.1, cheer(1.6, -15), .7)
    # everybody
    a, b = t0("g_all"), t1("g_two"); bed(a, t1("g_all"), (118, 131, 144, 157, 166), -10, 1.12); bed(t0("g_two"), b, (112, 125), -21, 1.04); put(a, gallop(t1("g_all") - a, .37, -10)); put(a + .2, neigh(.9, 960, -9)); put(a, saw(t1("g_all") - a, 690, -18), .2); put(a, jet(t1("g_all") - a, 280, 480, -17), .2); put(a + .1, horn(1.2, 49, -7)); put(a, rumble(t1("g_all") - a, -10), .3); put(t0("g_two"), heart(b - t0("g_two"), .62, -3))
    a, z, e = t0("g_leap"), ev["leap"], ev["standing"]; bed(a, z, (140, 153, 167), -11, 1.35); put(z - .7, sfx.riser(.7, -6)); put(z, sfx.impact(1.4, db=-1))
    for k in range(6):
        put(z - .12 + .06 * k, sfx.engine([(0, 160 + 14 * k), (.3, 320), (.6, 240)], .6, db=-15), .2)
    put(z, neigh(1.3, 700, -8)); put(z + .1, saw(1.0, 420, -14), .3); put(z + .15, sfx.whoosh(max(e - z - .15, .5), False, -4)); put(z + .2, heart(max(e - z - .4, .4), .75, -1)); put(e - .6, sfx.riser(.6, -8)); put(e, sfx.impact(1.3, db=-2)); put(e, clang(-6, 160, .9))
    for k in range(25):
        put(e + .014 * k, sfx.key(-16))
    put(ev["cta"] + .15, bell(1319, .9, -12)); put(ev["cta"] + .27, bell(1760, 1.0, -12))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.06); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def opening(cfg):
    """The jump of the end, without the commentator, then the story from its start."""
    o = cfg["open"]; rd = lambda q: sf.read(os.path.join(OUT, q), always_2d=True)[0]; y, x = rd("story.wav"), rd("music.wav") * .5 + rd("sfx.wav"); i, n = int(o["from"] * SR), int(round(o["len"] * SR)); x = x[i:i + n].copy(); x = np.tanh(x * .22 / np.sqrt(np.mean(x ** 2)))      # noqa: E731
    k = int(.10 * SR); x[:240] *= np.linspace(0, 1, 240)[:, None]; x[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(os.path.join(OUT, "mix.wav"), np.concatenate([x, y]).astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = {**F.CFG}; cfg["voice"] = {**cfg["voice"], "lines": [{k: v for k, v in ln.items() if k not in ("tempo", "cut")} for ln in cfg["voice"]["lines"]]}; _, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    mix_music(cfg); build_sfx(cfg); A.mix(cfg, True, "story.wav"); opening(cfg); print("[audio] wrote", os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    main()
