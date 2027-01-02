"""Shots of "Count the blue karts" -> plan.json.   python plan.py DIR
Count (the pack overtakes the camera kart's view), answer, the duck found again in slow motion, last look."""
import json, math, os, sys
D = sys.argv[1]; FPS = 30
BLUE = dict(base="#1E6BFF", line="center", lineColor="#FFFFFF", helmet="#FFFFFF", helmetColor="#1E6BFF"); mk = lambda b, l, h, n="twin": dict(base=b, line=n, lineColor=l, helmet=h, helmetColor=l)          # noqa: E731
RED, GREEN, WHITE, YEL, PINK, BLACK = mk("#E8262E", "#FFFFFF", "#FFFFFF"), mk("#1FB257", "#FFFFFF", "#F4F4F0", "edges"), mk("#F4F4F0", "#E8262E", "#E8262E", "center"), mk("#FFC814", "#15161C", "#15161C", "chevron"), mk("#FF4FA3", "#FFFFFF", "#FFFFFF"), mk("#23252E", "#FF7A1A", "#FF7A1A", "center")
# kart: look, second in which it passes the camera, metres to the right, speed gained (pieces of 2.5 m a second)
PACK = [(BLUE, -1.3, 1.6, 5.6), (YEL, -.75, -2.6, 5.4), (BLUE, -.3, 2.9, 6.6), (GREEN, .1, -3.0, 6.0), (RED, .75, 3.0, 6.4), (BLUE, 1.35, 2.3, 7.4), (GREEN, 1.75, -3.2, 6.2), (BLUE, 2.15, -1.9, 7.1), (WHITE, 2.35, 3.4, 6.6), (BLUE, 2.9, 2.4, 7.6), (YEL, 3.35, -2.9, 6.3), (BLACK, 3.9, -3.3, 6.5), (BLUE, 4.25, 3.1, 7.3), (BLUE, 5.05, 1.7, 7.4), ("duck", 5.2, -3.7, 7.0), (BLUE, 5.5, 3.5, 7.8), (RED, 6.35, -2.6, 6.6), (BLUE, 7.0, 2.2, 7.4), (GREEN, 7.35, -3.3, 6.4), (PINK, 7.9, 3.0, 6.8)]
karts = [dict(duck=True, look=mk("#F4F4F0", "#1FB257", "#FFFFFF", "twin")) if k == "duck" else dict(look=k) for k, *_ in PACK]; DUCK = [i for i, p in enumerate(PACK) if p[0] == "duck"][0]; BLUES = sum(p[0] is BLUE for p in PACK)
S0, VC = 22.0, 8.2                                                                                 # where the camera starts, its speed (pieces a second)


def pos(i, T):
    k, t, off, dv = PACK[i]; u = T - t; gain = dv * u if u < 2.2 else dv * 2.2 + dv * .45 * (u - 2.2); return S0 + VC * T + 1.2 + gain, off + .35 * math.sin(T * 1.7 + i * 2.1)


frames = []; T = 0.0
SH = [("count", 9.0, 1.0), ("answer", 2.0, 1.0), ("duck", 4.2, .42), ("front", 3.6, .5)]; t0 = {}; n = 0
for name, dur, rate in SH:
    t0[name] = n / FPS
    for f in range(round(dur * FPS)):
        u = f / FPS
        if name in ("count", "answer"):
            T = (0 if name == "count" else 9.0) + u
        elif name == "duck":
            T = 4.9 + u * rate
        else:
            T = 6.6 + u * rate
        F = dict(T=round(T, 4), dt=rate / FPS, k=[[round(x, 4) for x in pos(i, T)] for i in range(len(PACK))], n=[[round(x, 4) for x in pos(i, T + .12)] for i in range(len(PACK))]); s = S0 + VC * T
        F["c"] = [round(s, 4), 0, 2.35, round(s + 7.2, 4), 0, 1.35, 60]; F["blur"] = .45 * rate
        if name == "duck":                                                                         # the same moment, slower, and the lens goes in on the duck
            z = min(1, max(0, (u - .5) / 1.3)); z = z * z * (3 - 2 * z); d = F["k"][DUCK]; F["c"] = [round(s + 1.0 * z, 4), round(-1.6 * z, 4), 2.35 - .5 * z, round(s + 7.2 + (d[0] - s - 7.2) * z, 4), round(d[1] * z, 4), 1.35 - .1 * z, 60 - 30 * z]
        if name == "front":
            F["on"] = DUCK; a = math.pi + .75 - .5 * u / 3.6; F["orb"] = [round(a, 4), 4.4 - .5 * u, 1.45, .95]; F["c"][6] = 46; F["blur"] = .25
        frames.append(F); n += 1
json.dump(dict(karts=karts, frames=frames), open(os.path.join(D, "plan.json"), "w")); json.dump(dict(N=n, t0=t0, blues=BLUES, duck=DUCK, blue=[i for i, p in enumerate(PACK) if p[0] is BLUE], pas=[p[1] for p in PACK]), open(os.path.join(D, "info.json"), "w")); print("frames", n, n / FPS, "blue", BLUES, t0)
