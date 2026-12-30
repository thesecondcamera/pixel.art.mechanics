"""Three ten-second quizzes in the world of pass_choice.py: karts to follow, overtakes to count, ramps to compare.

    .venv/bin/python -I pkc_anim/quiz.py follow|count|gravity [--times 0,5 | --part 0/2] [--samples 8] [--scale .6667] [--threads 2] [--out DIR]
Where the camera stands still (count, gravity) the empty place is rendered once and only the karts afterwards.
`--check` prints the right answer, worked out from the same movement that is drawn."""
from __future__ import annotations
import argparse, json, math, os, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
FPS = 30
ss = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0.0), 1.0))                                      # noqa: E731
bump = lambda x: math.sin(math.pi * min(max(x, 0.0), 1.0)) ** 2                                            # noqa: E731

# ------------------------------------------------------------------ 1. follow your kart
LANE = [6.8 + 1.66 * (i - 2) for i in range(5)]; V1 = 13.5; Y1 = -168.0; HERO = 2
SWAPS = [(1.95, .62, 2, 3), (2.60, .56, 3, 4), (2.72, .56, 0, 1), (3.22, .54, 1, 2), (3.40, .54, 3, 4), (3.84, .50, 2, 3), (4.00, .46, 0, 1), (4.42, .46, 1, 2), (4.50, .46, 3, 4), (4.96, .44, 2, 3),
         (5.04, .44, 0, 1), (5.46, .60, 1, 3), (6.10, .42, 0, 1), (6.14, .42, 2, 3), (6.58, .56, 2, 4), (6.62, .40, 0, 1), (7.20, .42, 1, 2), (7.24, .42, 3, 4)]


def follow(t):
    """[(x, y, yaw)] of the five karts; a swap sends one of the two in front and the other behind."""
    lane = list(range(5)); X = [LANE[i] for i in range(5)]; Y = [0.0] * 5
    for n, (a, d, p, q) in enumerate(SWAPS):
        i, j = lane.index(p), lane.index(q); u = (t - a) / d
        if u <= 0:
            continue
        k = ss((u - .14) / .72); X[i], X[j] = LANE[p] + (LANE[q] - LANE[p]) * k, LANE[q] + (LANE[p] - LANE[q]) * k; f = 1 if n % 2 else -1; A = 1.2 if abs(p - q) == 1 else 2.05; e = min(1.0, 1.9 * math.sin(math.pi * min(u, 1))) if u < 1 else 0.0
        Y[i], Y[j] = A * f * e, -A * f * e; lane[i], lane[j] = q, p
    return X, Y, lane


# ------------------------------------------------------------------ 2. count the overtakes
V2, S2, GAP = 7.9, 86.5, 3.1; R0 = 6.8                                                                     # speed, start of the leader on the centre line (0 is y = -95)
PASS = [(1.30, 0, 1), (2.00, 2, 3), (3.05, 4, 5), (3.75, 1, 2), (4.05, 3, 4), (4.70, 0, 1), (5.05, 2, 3), (5.92, 1, 2), (6.25, 3, 4)]; D2 = .85
FAKE = [(2.55, 0, 1), (5.05, 4, 5)]; DF = 1.05


def count(t):
    """rank (0 = leader, not whole while passing) and side of each kart."""
    at = list(range(6)); rank = [float(i) for i in range(6)]; side = [0.0] * 6
    for a, p, q, d, real in sorted([(*x, D2, 1) for x in PASS] + [(*x, DF, 0) for x in FAKE]):
        u = (t - a) / d; i, j = at.index(p), at.index(q)
        if u <= 0:
            continue
        s = 1 if (p + int(a * 10)) % 2 else -1; w = math.sin(math.pi * min(max(u, 0), 1)) ** .8 if 0 < u < 1 else 0
        if real:
            k = ss(u); rank[i], rank[j] = p + k, q - k; side[i], side[j] = -1.15 * s * w, 1.15 * s * w; at[i], at[j] = q, p
        elif u < 1:
            rank[j] = q - .56 * bump(u); side[i], side[j] = -1.05 * s * w, 1.15 * s * w
    return rank, side


def centre(s, d):
    """Place and heading at distance s along the centre line, d metres to the outside."""
    if s < 95:
        return R0 + d, s - 95, 0.0
    a = (s - 95) / R0
    if a < math.pi:
        return (R0 + d) * math.cos(a), (R0 + d) * math.sin(a), a
    return -(R0 + d), -(s - 95 - math.pi * R0), math.pi


# ------------------------------------------------------------------ 3. no engine
L3, H3 = 10.0, 3.4; BASE = {"A": 8.4, "B": 4.65, "C": .75}; GO = 7.85


def profile(k):
    """The ramp as points (x, z), finely spaced: straight, sagging under the finish, almost sheer."""
    x = np.linspace(0, 1, 4001) ** 2 * L3
    if k == "A":
        z = H3 * (1 - x / L3)
    elif k == "B":
        z = H3 * (1 - x / L3) - 2.1 * np.sin(np.pi * (x / L3) ** .8)
    else:
        z = H3 * .5 * (1 - np.tanh((x - .75) / .42)); z = (z - z[-1]) * H3 / (z[0] - z[-1])
    return x, z


def roll(k):
    """(time, x, z, slope) without friction: speed comes only from the height lost."""
    x, z = profile(k); v = np.sqrt(np.maximum(2 * 9.81 * (z[0] - z), 0)); d = np.hypot(np.diff(x), np.diff(z)); t = np.r_[0, np.cumsum(2 * d / np.maximum(v[1:] + v[:-1], 1e-6))]
    return t, x, z, np.gradient(z, x)


DURS = {"follow": 10.2, "count": 10.5, "gravity": 10.4}


def check(name):
    if name == "follow":
        lane = follow(99)[2]; print("your kart ends in place", lane[HERO] + 1)
        for f in range(int(10 * FPS)):
            X, Y, _ = follow(f / FPS); hit = [(i, j) for i in range(5) for j in range(i) if abs(X[i] - X[j]) < 1.15 and abs(Y[i] - Y[j]) < 1.75]
            if hit:
                print("touch", round(f / FPS, 2), hit)
    elif name == "count":
        n = 0; prev = None
        for f in range(int(10.5 * 240)):
            r, w = count(f / 240); o = tuple(np.argsort(r)); n += prev is not None and o != prev; prev = o
            hit = [(i, j) for i in range(6) for j in range(i) if abs(r[i] - r[j]) * GAP < 2.15 and abs(w[i] - w[j]) < 1.45]
            if hit and f % 12 == 0:
                print("touch", round(f / 240, 2), hit)
        print("overtakes", n, "listed", len(PASS))
    else:
        print({k: round(float(roll(k)[0][-1]), 3) for k in "ABC"}, {k: round(float(profile(k)[1].min()), 2) for k in "ABC"})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--check", action="store_true"); ap.add_argument("--times"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--scale", type=float, default=.6667); ap.add_argument("--threads", type=int, default=0); ap.add_argument("--out"); a = ap.parse_args()
    if a.check:
        return check(a.name)
    import bpy
    from PIL import Image, ImageDraw, ImageFilter
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    from pkc_anim import pass_choice as W
    from pkc_render.kart_factory import make_kart, place, pose_wheels
    out = a.out or os.path.join(ROOT, "renders/quiz_" + a.name); os.makedirs(out, exist_ok=True); N = a.name
    if N == "follow":
        W.Y0 = -205.0
    sc, cam = W.build(karts=False, track=N != "gravity"); look = lambda p, q, lens: (setattr(cam, "location", Vector(p)), setattr(cam, "rotation_euler", (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()), setattr(cam.data, "lens", lens), bpy.context.view_layer.update())     # noqa: E731
    cols = {"follow": ["blue"] * 5, "count": ["red", "blue", "yellow", "cyan", "pink", "white"], "gravity": ["blue", "orange", "pink"]}[N]; K = [make_kart(sc, i + 1, {"follow": "?????", "count": "PIXEL", "gravity": "ABCABC"[i]}[N], c) for i, c in enumerate(cols)]
    if N == "gravity":
        side = {"A": "#16D9FF", "B": "#FFC814", "C": "#FF2FA0"}; road, wood, white, dark = W.mat("road", "#3A3E4A", .6), W.mat("post", "#5B648C", .6), W.mat("w3", "#F2F2EC", .5), W.mat("d3", "#141A38", .5)
        for k in "ABC":
            x, z = profile(k); x, z = np.r_[-2.3, x[::20], x[-1] + 1.5] - L3 / 2, np.r_[z[0], z[::20], z[-1]] + BASE[k]; m = W.mat("side" + k, side[k], .4); n = len(x); V = [(p, y, q - h) for y, h in ((-.95, 0), (.95, 0), (.95, .30), (-.95, .30)) for p, q in zip(x, z)]; F, I = [], []
            for r in range(4):
                for i in range(n - 1):
                    F.append((r * n + i, r * n + i + 1, (r + 1) % 4 * n + i + 1, (r + 1) % 4 * n + i)); I.append(0 if r == 0 else 1)
            W.mesh("ramp" + k, V, F, [road, m], I)
            W.cubes("posts" + k, [(px, 1.25, (BASE[k] + pz) / 2 - 2.0, .22, .22, 4.2 + pz, 0) for px in np.linspace(-6.9, 6.2, 6) for pz in (np.interp(px, x, z) - BASE[k] - .3,)], [wood])
            W.cubes("flag" + k, [(L3 / 2 + .1 + .19 * i, y, BASE[k] + .006, .19, .27, .012, (i + j) % 2) for i in range(4) for j, y in enumerate(np.arange(-.81, .9, .27))], [white, dark])
        W.cubes("wall", [(0, 2.0, 8.0, 15.4, .35, 17.5, 0)], [W.mat("wall", "#4A55A8", .85, color2="#414B98", scale=.5)])
    r = sc.render; r.engine = "CYCLES"; c = sc.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .05; c.max_bounces = 3; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transparent_max_bounces = 12; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.caustics_reflective = c.caustics_refractive = False
    r.use_persistent_data = True; w, h = int(1080 * a.scale), int(1920 * a.scale); r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "PNG"; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.1
    if a.threads:
        r.threads_mode = "FIXED"; r.threads = a.threads
    P = lambda p: (lambda q: (round(q.x, 5), round(1 - q.y, 5)))(world_to_camera_view(sc, cam, Vector(p)))              # noqa: E731
    roads = {k: roll(k) for k in "ABC"}

    def pose(t):
        info = {"t": t, "karts": []}
        if N == "follow":
            y = Y1 + V1 * t; X, Y, _ = follow(t); X2, Y2, _ = follow(t + .03); look((6.8 + .15 * math.sin(t * 1.3), y - 8.6, 7.4), (6.8, y + 1.7, 0), 33)
            for i, k in enumerate(K):
                yaw = -math.atan2((X2[i] - X[i]) / .03, V1 * 2.4); place(k, (X[i], y + Y[i], .006 * abs(math.sin(t * 50 + i))), yaw); pose_wheels(k, y, yaw * .5); info["karts"].append(P((X[i], y + Y[i], .9)))
        elif N == "count":
            look((4.6, -27.5, 32), (.35, -2.2, 0), 46); rk, sd = count(t); rk2, sd2 = count(t + .03)
            for i, k in enumerate(K):
                s = S2 + V2 * t - GAP * rk[i]; s2 = S2 + V2 * (t + .03) - GAP * rk2[i]; x, y, h_ = centre(s, sd[i]); slip = math.atan2(sd2[i] - sd[i], max(s2 - s, .02)); place(k, (x, y, 0), h_ - slip); k.scale = (1.34,) * 3; pose_wheels(k, s, .12 if 95 < s < 95 + math.pi * R0 else 0); info["karts"].append(P((x, y, .6)))
        else:
            look((0, -40, 8.6), (0, 0, 8.1), 104)
            for i, k in enumerate(K):
                k.scale = (1.3,) * 3; q = "ABC"[i]; T, x, z, g = roads[q]; u = min(max(t - GO, 0), .85); px, pz = float(np.interp(u, T, x)), float(np.interp(u, T, z)); shake = .012 * math.sin(t * 70 + i) * (GO - 1.6 < t < GO)
                XX, ZZ = np.r_[-3, x], np.r_[z[0], z]; back = np.linspace(px - 1.3, px, 400); bz = np.interp(back, XX, ZZ); at = int(np.argmin(np.abs(np.hypot(px - back, pz - bz) - 1.3)[:390])); rx, rz = float(back[at]), float(bz[at])      # both axles on the road
                k.location = ((px + rx) / 2 - L3 / 2, 0, (pz + rz) / 2 + BASE[q] + shake); k.rotation_mode = "XYZ"; k.rotation_euler = Vector((px - rx, 0, pz - rz)).to_track_quat("Y", "Z").to_euler(); pose_wheels(k, px); info["karts"].append(P((px - L3 / 2, 0, pz + BASE[q] + .5)))
            info["path"] = {q: [P((x_ - L3 / 2, -1, z_ + BASE[q])) for x_, z_ in zip(roads[q][1][::200], roads[q][2][::200])] for q in "ABC"}; info["ramps"] = {q: [P((-L3 / 2 - 1.9, -1, BASE[q] + H3)), P((L3 / 2 + .5, -1, BASE[q]))] for q in "ABC"}
        bpy.context.view_layer.update(); return info

    def shoot(path, box=None):
        r.use_border = r.use_crop_to_border = box is not None
        if box:
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = box[0] / w, box[2] / w, 1 - box[3] / h, 1 - box[1] / h
        r.filepath = path; bpy.ops.render.render(write_still=True)

    still = N != "follow"; i, n = map(int, a.part.split("/")); fr = [round(float(x) * FPS) for x in a.times.split(",")] if a.times else range(i, round(DURS[N] * FPS), n); last = {}
    if still:
        pose(0); [setattr(k, "location", (0, 0, -300)) for k in K]; bpy.context.view_layer.update(); shoot(os.path.join(out, f"plate{i}.png")); plate = Image.open(os.path.join(out, f"plate{i}.png")).convert("RGB")
    for f in fr:
        p = os.path.join(out, f"f_{f:04d}")
        if os.path.exists(p + ".json") and not a.times:
            continue
        t0 = time.time(); j = pose(f / FPS); tmp = p + ".tmp.png"
        if not still:
            shoot(tmp); im = Image.open(tmp).convert("RGB")
        else:
            m = int((.085 if N == "count" else .10) * w); B = [[max(int(x * w) - m, 0), max(int(y * h) - m, 0), min(int(x * w) + m, w), min(int(y * h) + m, h)] for x, y in j["karts"]]; B = [b for b in B if b[2] - b[0] > 12 and b[3] - b[1] > 12]; again = True
            while again:                                                                                  # boxes that touch become one
                again = False
                for u in range(len(B)):
                    for v in range(u):
                        if B[u][0] < B[v][2] and B[v][0] < B[u][2] and B[u][1] < B[v][3] and B[v][1] < B[u][3]:
                            B[v] = [min(B[u][0], B[v][0]), min(B[u][1], B[v][1]), max(B[u][2], B[v][2]), max(B[u][3], B[v][3])]; B.pop(u); again = True; break
                    if again:
                        break
            key = json.dumps([B, [[round(v, 4) for v in (*k.location, *k.rotation_euler)] for k in K]])
            if key == last.get("key"):
                im = last["im"]
            else:
                im = plate.copy()
                for b in B:
                    shoot(tmp, b); q = Image.open(tmp).convert("RGB"); mk = Image.new("L", q.size, 0); e = 7; ImageDraw.Draw(mk).rectangle([e if b[0] else -9, e if b[1] else -9, q.width - e if b[2] < w else q.width + 9, q.height - e if b[3] < h else q.height + 9], fill=255); im.paste(q, (b[0], b[1]), mk.filter(ImageFilter.GaussianBlur(3)))
                last = {"key": key, "im": im}
        im.save(p + ".jpg", quality=96); os.path.exists(tmp) and os.remove(tmp)
        with open(p + ".json", "w") as g:
            json.dump(j, g)
        print(f"[quiz] {N} {f} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
