"""Audio of the reel "Race 3, part 1", second script: the commentator, the track, engine, robot, lava, rocket, tank, mix
-> renders/race3_robot/audio/mix.wav

    .venv/bin/python -I pkc_audio/race3_robot_audio.py

Effects read the same events as the picture (config/race3_robot.yaml).
"""
from __future__ import annotations
import os
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_anim import race3_robot as F  # noqa: E402
from pkc_audio import formation_audio as A  # noqa: E402
from pkc_audio import race1_audio as R1  # noqa: E402
from pkc_audio import sfx  # noqa: E402
from pkc_audio.formation_audio import clang, rocket, slide_whistle  # noqa: E402
from pkc_audio.race1_audio import crash, explosion, rumble, servo  # noqa: E402
from pkc_audio.race1_part2_audio import bell, cheer  # noqa: E402
from pkc_audio.race2_part2_audio import dread  # noqa: E402

OUT = os.path.join(ROOT, "renders/race3_robot/audio")
SR = 48000


def horn(d=1.1, f=55.0, db=-5):
    """The brass blast of a film trailer: a low chord that opens and shuts."""
    t = sfx.tt(d); env = np.minimum(t / .05, 1) * np.exp(-t / (d * .55)); x = sum(np.sin(2 * np.pi * f * k * m * t * (1 - .012 * t) + k) / k ** .75 for m in (1, 1.004, 1.5, 2.01) for k in range(1, 10)); return sfx.norm(np.tanh(1.6 * sfx.band(x, 40, 2400) / np.max(np.abs(x))) * env, db)


def roar(d=1.4, db=-4):
    """A machine that shouts: a falling growl, torn by a slow square, with metal in it."""
    t = sfx.tt(d); f = 150 * np.exp(-t / .9) + 48 + 10 * np.sin(2 * np.pi * 6 * t); ph = 2 * np.pi * np.cumsum(f) / SR; x = np.sign(np.sin(ph)) * .6 + np.sin(ph * .5) + .5 * np.sin(ph * 2.76); x = x * (1 + .6 * np.sign(np.sin(2 * np.pi * 31 * t))) + .9 * sfx.noise(d)[:len(t)] * (1 + np.sin(2 * np.pi * 43 * t)); return sfx.norm(np.tanh(1.5 * sfx.band(x, 60, 3200) / np.max(np.abs(x)) * 2) * np.minimum(t / .05, 1) * np.clip((d - t) / .5, 0, 1), db)


def step(k=1.0, db=-1):
    """Thirty tonnes on the asphalt: a deep blow, plates that ring, stones."""
    a, b, c = sfx.impact(.9 * k, f0=64, f1=24, db=db), clang(-15, 180, .35), sfx.norm(sfx.noise(.35) * np.exp(-sfx.tt(.35) / .09), -17); n = max(map(len, (a, b, c))); x = np.zeros(n)
    for q in (a, b, c):
        x[:len(q)] += q
    return x


def pistons(d, r0, r1, db=-8):
    """Single explosions of the engine, near: from r0 to r1 a second."""
    x = np.zeros(sfx.n_(d)); t = 0.0; rng = np.random.default_rng(4)
    while t < d - .05:
        n = sfx.n_(.09); q = np.arange(n) / SR; p = np.sin(2 * np.pi * (95 + 25 * rng.random()) * q) * np.exp(-q / .022) + .5 * rng.normal(0, 1, n) * np.exp(-q / .008); i = sfx.n_(t); x[i:i + n] += p[:len(x) - i]; t += 1 / (r0 + (r1 - r0) * t / d)
    return sfx.norm(x, db)


def boil(d, db=-15):
    """Lava: a low bubbling."""
    t = sfx.tt(d); x = sfx.band(sfx.noise(d)[:len(t)], 40, 260); rng = np.random.default_rng(8)
    for _ in range(int(d * 9)):
        i = rng.integers(0, max(len(x) - 6000, 1)); n = 5200; q = np.arange(n) / SR; x[i:i + n] += (1.6 * np.std(x) * np.sin(2 * np.pi * (70 + 260 * q / q[-1] + 40 * rng.random()) * q) * np.exp(-q / .03))[:len(x) - i]
    return sfx.norm(x, db)


def hiss(d=1.0, db=-10):
    t = sfx.tt(d); return sfx.norm(sfx.band(sfx.noise(d)[:len(t)], 1800, 9000) * np.exp(-t / (d * .4)), db)


def mix_music(cfg):
    R1.build_music(cfg); p = os.path.join(OUT, "music.wav"); y, _ = sf.read(p, dtype="float32"); ev, S = cfg["events"], F.SHOT
    for t, e, g in ((S["g_grid"]["t0"], S["g_flame"]["t1"] - .35, -8.0), (ev["quake"] - 1.4, ev["roar"], -4.0), (S["r_grab"]["t0"], ev["throw"][0], -7.0), (S["t_face"]["t0"], ev["drift"], -5.0), (S["e_face"]["t0"], ev["standing"], -3.0)):
        x = dread(e - t) * 10 ** (g / 20); i = int(t * SR); x = x[:len(y) - i]; y[i:i + len(x)] += np.stack([x, x], 1).astype(np.float32)
    for a, b, g in ((0.0, ev["go"], .55), (S["c_rope"]["t0"] + 1.0, ev["hat"] + .1, .35), (ev["fire"] + .15, ev["boom"], .45)):                       # the music holds its breath
        i, j = int(a * SR), int(b * SR); k = int(.04 * SR); w = np.full(j - i, g, np.float32); w[:k] = np.linspace(1, g, k); w[-k:] = np.linspace(g, 1, k); y[i:j] *= w[:, None]
    sf.write(p, np.clip(y, -1, 1), SR)


def build_sfx(cfg):
    ev, dur, S = cfg["events"], cfg["duration"], F.SHOT; track = np.zeros(sfx.n_(dur + 3)); t0, t1 = (lambda n: S[n]["t0"]), (lambda n: S[n]["t1"])

    def put(t, x, fade=0.0, g=1.0):
        x = np.asarray(x, float).copy() * g
        if fade:
            k = min(len(x), sfx.n_(fade)); x[-k:] *= np.linspace(1, 0, k)
        i = sfx.n_(max(t, 0)); track[i:i + len(x)] += x[:len(track) - i]

    def bed(a, b, f=(130, 139), db=-20, up=1.07):
        d = b - a; put(a, sfx.norm(sum(sfx.engine([(0, x), (d * .5, x * up), (d, x * .98)], d, db=-14) for x in f), db), .05)

    def walk(name, g=1.0, db=-3):
        """The steps of the robot, where the plan puts them."""
        B = F.plan(name).bot; a = float(F.act(S[name]["t0"]))
        for t in B.T:
            if -.02 <= t <= F.plan(name).t[-1] - a:
                u = float(np.interp(a + t, F.act(np.linspace(S[name]["t0"], S[name]["t1"], 600)), np.linspace(S[name]["t0"], S[name]["t1"], 600))); put(u, step(g, db)); put(u - .20, servo(.18, 120, 260, -17))
    # the grid
    put(0, sfx.impact(1.2, db=-5)); put(0, horn(1.6, 49, -9)); bed(0, ev["go"], (62, 71, 78), -19, 1.12); put(.2, cheer(4.0, -20), 1.0)
    for i, t in enumerate(ev["lights"]):
        put(t, sfx.beep(440, .22, -9)); put(t, sfx.thump(.2, -10))
    a = t0("g_engine"); put(a, sfx.whoosh(.4, True, -7)); put(a, pistons(t1("g_engine") - a + .1, 9, 26, -4), .05); bed(a, t1("g_engine"), (70, 105), -14, 1.35)
    for t in ev["puffs"]:
        put(t, explosion(.25, -8), .1); put(t, sfx.norm(sfx.engine([(0, 95), (.1, 190), (.28, 120)], .28, db=-10), -7), .05)
    put(ev["go"] - .9, sfx.riser(.9, -11)); g = ev["go"]; put(g, sfx.beep(880, .5, -8)); put(g, sfx.impact(1.3, db=-2)); put(g, sfx.screech(.9, -9), .4); put(g, sfx.norm(sfx.engine([(0, 90), (.8, 185), (1.6, 230)], 1.7, db=-8), -7), .4); put(g + .1, cheer(2.6, -13), .8)
    bed(t0("g_go"), t1("g_go"), (128, 141, 155, 167), -11, 1.2)
    for k in range(9):
        put(t0("g_go") + .75 + .11 * k, sfx.whoosh(.30, k % 2 == 0, -8))
    bed(t0("g_lead"), t1("g_lead"), (165, 176), -13, 1.12); put(t0("g_lead"), sfx.whoosh(.7, True, -6)); put(t0("g_lead") + 1.0, sfx.whoosh(.5, False, -9)); bed(t0("g_side"), t1("g_side"), (140, 151, 160), -13, 1.0)
    for x in (.42, .60, .80, .98, 1.10, 1.22, 1.34):
        put(t0("g_side") + x, sfx.whoosh(.34, True, -4))
    bed(t0("g_air"), t1("g_air"), (120, 131, 142), -17, 1.0); put(t0("g_air") + .1, sfx.whoosh(1.1, False, -7))
    # the four friends, the ground
    a = t0("y_boost"); bed(a, t1("y_boost"), (104, 111), -18, 1.35)
    for i, c in enumerate(ev["codes"]):
        put(c - .08, sfx.whoosh(.18, i % 2 == 0, -11)); put(c, sfx.pop(-5)); put(c, bell(784 * 2 ** (i * 3 / 12), .7, -10)); put(c, sfx.impact(.7, db=-7 + i))
    q = ev["quake"]; put(ev["codes"][3] + .2, sfx.riser(q - ev["codes"][3] - .2, -11)); put(ev["codes"][3], rumble(ev["roar"] - ev["codes"][3], -9), .5); put(q, sfx.impact(1.3, f0=60, f1=22, db=-4))
    # the transformation
    a = t0("y_morph"); C = ev["clanks"]; put(a, sfx.shimmer(1.0, -15))
    for k, c in enumerate(C):
        lead = .85
        for j in range(5):                                                               # plates that turn and lock
            put(c - lead + .17 * j, servo(.16, 170 + 60 * j + 30 * k, 420 + 70 * j, -11)); put(c - lead + .17 * j + .12, clang(-14, 500 + 170 * j, .12)); put(c - lead + .17 * j + .05, sfx.key(-8))
        put(c, clang(-3, 210 + 25 * k, .5)); put(c, sfx.impact(1.0, f0=70, f1=26, db=-3)); put(c, sfx.thump(.35, -5))
    put(ev["up"], servo(.7, 70, 210, -8)); put(ev["up"] + .3, horn(1.1, 49, -7)); r = ev["roar"]; put(r - .35, sfx.riser(.35, -11)); put(r, roar(1.25, -4), .3); put(r, horn(1.3, 41, -5)); put(r, sfx.impact(1.3, db=-3)); put(r, rumble(1.2, -7), .4)
    bed(t0("y_walk"), t1("y_walk"), (130, 141, 149), -15, 1.12); walk("y_walk", 1.0, -3)
    # hunted
    bed(t0("r_stomp"), t1("r_stomp"), (124, 133), -20); B = F.plan("r_stomp").bot
    for i, t in enumerate(ev["stomp"]):
        put(t - .32, sfx.whoosh(.32, True, -6)); put(t, step(1.3, 0)); put(t, crash(.7, -4)); put(t, explosion(.5, -9), .2); put(t - .30, servo(.26, 140, 300, -13))
    a = t0("r_grab"); bed(a, t1("r_grab"), (120, 128), -22); put(a, servo(.75, 200, 90, -9)); put(a + 1.3, servo(.6, 90, 240, -9))
    for t in ev["grab"]:
        put(t, clang(-4, 260, .4)); put(t, crash(.4, -9)); put(t + .05, sfx.screech(.4, -14), .2)
    put(t0("r_throw"), roar(.7, -11), .2)
    for i, t in enumerate(ev["throw"]):
        put(t - .30, servo(.22, 130, 380, -10)); put(t - .06, sfx.whoosh(.55, True, -2)); put(t, sfx.thump(.3, -5)); put(t + .08, slide_whistle(.5, False, -18))
    for i, t in enumerate(F.plan("r_throw").bot.T):
        pass
    bed(t0("r_dodge"), t1("r_dodge"), (158, 170), -14, 1.1); bed(t0("r_hit"), t1("r_hit"), (128, 137), -20)
    for t in ev["land"]:
        put(t - .45, slide_whistle(.42, False, -13)); put(t, sfx.impact(1.0, db=-3)); put(t, crash(.7, -5)); put(t + .02, sfx.screech(.4, -11), .2)
    put(ev["land"][0] - .1, sfx.whoosh(.7, True, -4)); put(ev["land"][1] - .05, sfx.whoosh(.5, False, -5))
    for t in ev["slam"]:
        put(t - .5, slide_whistle(.46, False, -11)); put(t, sfx.impact(1.1, db=-2)); put(t, crash(.9, -3)); put(t, explosion(.8, -7), .3)
        put(t + .44, crash(.6, -6)); put(t + .44, clang(-9, 330, .3))
    # the road breaks up
    bed(t0("l_run"), t1("l_run"), (148, 158, 167), -14, 1.14); walk("l_run", .95, -4); put(t0("l_run"), rumble(t1("l_run") - t0("l_run"), -11), .3)
    a, b = t0("l_break"), ev["break"]; bed(a, b, (140, 150), -19); walk("l_break", .9, -6); put(b - .75, servo(.45, 90, 330, -8)); put(b - .28, sfx.whoosh(.28, True, -2)); put(b, sfx.impact(1.6, f0=80, f1=20, db=0)); put(b, explosion(1.8, -2), .8); put(b, horn(1.5, 37, -5)); put(b, rumble(t1("l_jump") - b, -13), 1.0)
    for k in range(12):
        put(b + .06 + .085 * k, clang(-13 - .4 * k, 160 + 14 * k, .16)); put(b + .06 + .085 * k, sfx.thump(.25, -7 - .5 * k))
    put(b, boil(t1("l_jump") - b, -13), .6); bed(t0("l_pool"), t1("l_jump"), (132, 141, 152), -20, 1.0)
    for t in [*ev["sink"], *ev["slide"], *ev["splash"]]:
        put(t, sfx.thump(.35, -4)); put(t + .02, explosion(.6, -7), .3); put(t + .05, hiss(1.0, -9)); put(t - .25, sfx.screech(.3, -13), .15)
    t = ev["tilt"]; put(t - .15, clang(-6, 90, .9)); put(t, rumble(3.2, -6), 1.0); put(t, horn(1.2, 44, -8)); put(t + .1, servo(1.4, 60, 34, -12)); t = ev["leap"]; put(t - .7, sfx.riser(.7, -11)); put(t, sfx.whoosh(1.0, True, -3)); put(t, sfx.norm(sfx.engine([(0, 170), (.7, 250), (1.0, 235)], 1.0, db=-10), -10), .3); put(t + .35, sfx.whoosh(.6, False, -7)); put(ev["splash"][2] + .25, sfx.whoosh(.9, True, -2)); put(ev["splash"][2] + .3, roar(1.0, -9), .3)
    # the rope
    a = t0("c_rope"); bed(a, t1("c_yank"), (134, 143), -19); put(ev["hat"] - .5, slide_whistle(.4, False, -15)); put(ev["hat"], sfx.pop(-4))
    for k in range(int((ev["catch"] - ev["hat"]) / .264)):
        put(ev["hat"] + .1 + .264 * k, sfx.whoosh(.24, k % 2 == 0, -9))
    put(ev["loop"], sfx.whoosh(.9, True, -3)); put(ev["catch"], clang(-12, 900, .1)); put(ev["catch"], sfx.thump(.2, -5)); y = ev["yank"]; put(y, sfx.whoosh(.5, False, -2)); put(y, slide_whistle(.9, True, -9)); put(y, sfx.pop(-3)); x = ev["crash"]; put(x - .5, sfx.screech(.5, -9), .1); put(x, explosion(1.2, -2), .5); put(x, crash(1.0, -3)); put(x, sfx.impact(1.1, db=-2))
    # the rocket
    a = t0("m_fight"); bed(a, t1("m_fight"), (160, 171, 182), -13, 1.1); walk("m_fight", .8, -11)
    for k in range(6):
        put(a + (k + .5) / 2.8, clang(-9, 420 + 60 * (k % 3), .2)); put(a + (k + .5) / 2.8, sfx.screech(.18, -15), .1)
    a, f, b = ev["aim"], ev["fire"], ev["boom"]; put(t0("m_fire"), servo(.5, 90, 300, -7)); put(a, clang(-4, 330, .3)); put(a + .12, sfx.beep(1200, .07, -10)); put(a + .30, sfx.beep(1200, .07, -10)); put(a + .44, sfx.beep(1600, .10, -9)); put(f, explosion(.9, -3), .3); put(f, rocket(b - f, -3)); put(f, sfx.impact(1.0, db=-3)); put(b - .55, sfx.riser(.55, -8)); put(b, explosion(2.0, 0), .9); put(b, sfx.impact(1.6, f0=85, f1=20, db=0)); put(b, crash(1.3, -3)); put(b + .1, hiss(1.0, -14))
    # the tank
    bed(t0("t_face"), t1("t_face"), (140, 150, 161), -15, 1.1); walk("t_face", 1.0, -3); put(t0("t_face") + .3, roar(1.1, -9), .3); d = ev["drift"]; bed(t0("t_turn"), d, (160, 170), -14, 1.12); put(d, sfx.screech(1.1, -4), .3); put(d + .05, sfx.screech(1.0, -7), .3); put(d + .1, sfx.whoosh(.8, True, -5)); put(d + .85, sfx.thump(.4, -4)); put(d + .85, horn(.9, 65, -9))
    for k, t in enumerate(ev["clack"]):
        put(t - .22, servo(.2, 160 + 60 * k, 380 + 80 * k, -8)); put(t, clang(-2, 240 - 30 * k, .5)); put(t, sfx.impact(1.0, db=-3))
    put(ev["clack"][2] + .02, horn(1.0, 55, -5)); bed(t0("t_fire1"), t1("t_fire3") - 1.0, (74, 81), -19, 1.0)
    for f, b in zip(ev["shots"], ev["booms"]):
        put(f, sfx.impact(1.0, f0=110, f1=30, db=-1)); put(f, explosion(.4, -5), .2); put(f + .03, sfx.whoosh(b - f + .05, True, -6)); put(b, explosion(1.1, -2), .5); put(b, crash(.8, -5)); put(f + .30, clang(-13, 700, .15))
    put(ev["booms"][5], cheer(2.4, -14), .9)
    # face to face
    a = t0("e_face"); put(a, sfx.impact(1.2, f0=60, f1=24, db=-4)); put(a, horn(1.6, 41, -8)); bed(a, ev["standing"], (66, 73), -19, 1.05); put(a + 1.75, clang(-7, 150, .7)); put(a + 1.75, horn(1.7, 37, -6)); put(a + 2.4, servo(.6, 80, 200, -12)); put(ev["standing"] - .7, sfx.riser(.7, -11)); put(ev["standing"], sfx.impact(1.3, db=-4))
    for k in range(34):
        put(ev["standing"] + .014 * k, sfx.key(-17))
    put(ev["cta"], sfx.pop(-5)); put(ev["cta"], bell(1319, .9, -12)); put(ev["cta"] + .12, bell(1760, 1.0, -12)); put(dur - .75, sfx.whoosh(.75, True, -13))
    x = np.tanh(track[:sfx.n_(dur)] * 1.1) / 1.1; x = x / max(1.0, np.max(np.abs(x)) / .89); k = sfx.n_(.06); x[-k:] *= np.linspace(1, 0, k); sf.write(os.path.join(OUT, "sfx.wav"), np.stack([x, x], 1).astype(np.float32), SR)


def build_cut2(cfg):
    """The reviewed cut: the robot at work under one shouted line, a rewind, then the mix from its start -> mix_cut2.wav"""
    from scipy.signal import resample_poly
    o = cfg["cut2"]["open"]; n = int(o["len"] * SR); i = int(o["from"] * SR); rd = lambda q: sf.read(os.path.join(OUT, q), always_2d=True)[0]          # noqa: E731
    v, sr = sf.read(os.path.join(os.path.dirname(cfg["voice"]["lines"][0]["path"]), o["voice"])); v = resample_poly(v, SR, sr); mx = rd("mix.wav"); vo = np.zeros(n); k = int(.10 * SR); m = min(len(v), n - k); vo[k:k + m] = v[:m] / np.max(np.abs(v))
    bed = rd("sfx.wav")[i:i + n] * .55 + rd("music.wav")[i:i + n] * .35; w = np.abs(vo); duck = 1 - .55 * np.clip(np.convolve(w, np.ones(4800) / 4800, "same") / .08, 0, 1); r = np.zeros(n); q = sfx.riser(.45, -9); r[n - len(q):] += q[:n]
    x = np.tanh((bed * duck[:, None] + (vo * .62 + r * .5)[:, None]) * 1.1) / 1.1; rms = lambda y: np.sqrt(np.mean(y ** 2)); x *= rms(mx[:8 * SR]) * 1.25 / rms(x); x = np.clip(x, -.85, .85)                              # noqa: E731
    y = np.concatenate([x, mx[:int(cfg["cut2"]["until"] * SR)]]); f = int(.35 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; sf.write(os.path.join(OUT, "mix_cut2.wav"), y.astype(np.float32), SR)


def main():
    os.makedirs(OUT, exist_ok=True); A.OUT = R1.OUT = OUT; cfg = F.CFG; lines, warn = R1.build_vo(cfg)
    for w in warn:
        print("WARNING:", w)
    mix_music(cfg); build_sfx(cfg); A.mix(cfg, True, "mix.wav"); build_cut2(cfg); print("[audio] wrote", os.path.join(OUT, "mix.wav")); return lines


if __name__ == "__main__":
    main()
