"""Five roads for "5 dashboard lights": a neon city, a desert at sunset, a snowy pass, a tunnel, a coast at sunrise. Every road is one tile,
repeated and moved under a car that stays at the origin (Road.move)."""
from __future__ import annotations
import math
import random

import bpy

from pkc_render import glass_car as G
from pkc_render.glass_car import Mesh, hexlin, material

L, NT = 48.0, 9                      # length of a tile, tiles
LOOK = {                             # sky: (elevation 0..1 of the ramp, colour); sun: colour, strength, (elevation, azimuth)
    "city":   dict(sky=[(0, "#FF4FA0"), (.10, "#8A2FB0"), (.30, "#2A1C74"), (1, "#0A0C34")], k=.75, fog=("#5B2A8C", 120, .85), sun=("#8FA0FF", 1.6, (50, 200)), amb=1.0),
    "desert": dict(sky=[(0, "#FFC45A"), (.08, "#FF7A3C"), (.28, "#C23A6E"), (.6, "#4A2470"), (1, "#22164E")], k=1.0, fog=("#E8693F", 190, .80), sun=("#FFB070", 3.2, (20, 245)), amb=1.0),
    "snow":   dict(sky=[(0, "#5FD0C8"), (.12, "#2E7FB8"), (.4, "#17337C"), (1, "#081238")], k=.8, fog=("#3C86B4", 110, .85), sun=("#A8C8FF", 2.2, (42, 160)), amb=1.0),
    "tunnel": dict(sky=[(0, "#1A1024"), (1, "#0A0814")], k=.6, fog=("#6A3012", 70, .85), sun=("#FFB060", 0.0, (60, 180)), amb=.6),
    "circuit": dict(sky=[(0, "#2E6FA8"), (.10, "#2A3F92"), (.35, "#1C1F62"), (1, "#0A0B2C")], k=.8, fog=("#26407C", 130, .85), sun=("#9FB8FF", 1.5, (48, 205)), amb=1.0),
    "coast":  dict(sky=[(0, "#FFE08A"), (.08, "#FF9F7A"), (.25, "#F06AA0"), (.55, "#7A5AD0"), (1, "#3A3FA8")], k=1.05, fog=("#FF9A84", 200, .75), sun=("#FFD9A0", 3.0, (24, 120)), amb=1.0),
}


def sky(env):
    c = LOOK[env]; w = bpy.data.worlds.new(env); w.use_nodes = True; N, K = w.node_tree.nodes, w.node_tree.links; N.clear()
    t = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); r = N.new("ShaderNodeValToRGB"); b = N.new("ShaderNodeBackground"); o = N.new("ShaderNodeOutputWorld")
    K.new(t.outputs["Generated"], s.inputs[0]); K.new(s.outputs["Z"], r.inputs[0]); K.new(r.outputs[0], b.inputs[0]); K.new(b.outputs[0], o.inputs[0]); b.inputs[1].default_value = c["k"]
    e = r.color_ramp.elements
    while len(e) < len(c["sky"]):
        e.new(.5)
    for q, (p, h) in zip(e, c["sky"]):
        q.position = p
    for q, (p, h) in zip(e, c["sky"]):
        q.position = p; q.color = (*hexlin(h), 1)
    bpy.context.scene.world = w


class Road:
    def __init__(self, env):
        self.env = env; c = LOOK[env]; f = c["fog"]; G.FOG.update(color=hexlin(f[0]), scale=f[1], max=f[2]); sky(env); self.rng = random.Random(env); self.flakes = []
        M = lambda n, h, r=.8, e=0.0, **k: material(f"{env}_{n}", h, r, emit=e, fog=True, **k)
        self.M = M; asphalt = M("asphalt", {"desert": "#4A3A48", "snow": "#3E4A66", "tunnel": "#3A3038", "coast": "#544A62"}.get(env, "#34304E"), .38 if env in ("city", "tunnel") else .65)
        dark = M("patch", "#26233A", .7); white = M("white", "#F2F0FF", .6, .35); yellow = M("yellow", "#FFC21A", .6, .45)
        t = Mesh(); h = L / 2; t.quad((-5.9, -h, 0), (2.3, -h, 0), (2.3, h, 0), (-5.9, h, 0), asphalt)
        for x in (-5.55, 1.75):
            t.box((x, 0, .004), (.13, L, .008), white)
        for i in range(8 if env != "circuit" else 0):
            t.box((-1.90, -h + 6 * i + 1.5, .005), (.14, 2.6, .01), yellow)
        for _ in range(14):
            t.box((self.rng.uniform(-5, 1.4), self.rng.uniform(-22, 22), .002), (self.rng.uniform(.3, 1.4), self.rng.uniform(.5, 2.6), .004), dark)
        getattr(self, "_" + env)(t); o = t.build("tile_0"); self.tiles = [o]
        for i in range(1, NT):
            q = bpy.data.objects.new(f"tile_{i}", o.data); bpy.context.scene.collection.objects.link(q); self.tiles.append(q)
        s = bpy.data.lights.new("sun", "SUN"); s.color = hexlin(c["sun"][0]); s.energy = c["sun"][1]; s.angle = .05; so = bpy.data.objects.new("sun", s); el, az = (math.radians(v) for v in c["sun"][2]); so.rotation_euler = (math.pi / 2 - el, 0, az); bpy.context.scene.collection.objects.link(so); self.move(0)

    def move(self, d, t=0.0):
        for i, o in enumerate(self.tiles):
            o.location.y = ((i * L - d + L * NT / 2) % (L * NT)) - L * NT / 2
        for o, (x, y, z, vx, vz, w) in self.flakes:
            o.location = (((x + vx * t + .4 * math.sin(w + t)) + 7) % 14 - 7, ((y - d) + 12) % 24 - 12, (z - vz * t) % 7)

    # ---------------------------------------------------------------------------------------------- the places
    def _ground(self, t, mat, x0=2.3, x1=140, z=-.03, left=True):
        t.quad((x0, -L / 2, z), (x1, -L / 2, z), (x1, L / 2, z), (x0, L / 2, z), mat)
        if left:
            t.quad((-x1, -L / 2, z), (-5.9, -L / 2, z), (-5.9, L / 2, z), (-x1, L / 2, z), mat)

    def _rail(self, t, x, mat, post, h=.62):
        t.box((x, 0, h), (.06, L, .22), mat)
        for i in range(16):
            t.box((x + (.05 if x > 0 else -.05), -L / 2 + 3 * i + 1, h / 2), (.09, .09, h), post)

    def _city(self, t):
        M, r = self.M, self.rng; self._ground(t, M("side", "#2A2850")); wall = [M(f"wall{i}", c, .9) for i, c in enumerate(("#2A2560", "#38246C", "#1E2A62"))]
        win = [M(f"win{i}", c, .6, 2.2) for i, c in enumerate(("#FFD36B", "#FF6FB5", "#5FE9FF"))]; neon = [M(f"neon{i}", c, .5, 7) for i, c in enumerate(("#FF3E9E", "#17E6F0", "#FFB52E"))]
        for s, x0 in ((1, 4.0), (-1, 7.6)):
            y = -L / 2
            while y < L / 2 - 2:
                d = r.uniform(5, 9); d = min(d, L / 2 - y); w = 9; h = r.uniform(7, 25); x = s * (x0 + w / 2 + r.uniform(0, 2.5)); m = r.choice(wall); t.box((x, y + d / 2, h / 2), (w, d - .5, h), m); fx = x - s * (w / 2 + .03); wm = r.choice(win)
                for k in range(int(h / 1.7) - 1):
                    for j in range(int((d - 1) / 1.25)):
                        if r.random() < .48:
                            yy = y + .9 + 1.25 * j; zz = 1.9 + 1.7 * k; t.box((fx, yy, zz), (.05, .7, .85), wm if r.random() < .8 else r.choice(win))
                            if zz > 1 and r.random() < .5:
                                for side in (0, 1):
                                    t.box((x - s * (w / 2 - 1.2 - 1.4 * (j % 5)), y + (.22 if side == 0 else d - .22), zz), (.7, .05, .85), wm)
                if r.random() < .75:
                    q = r.choice(neon); z = r.uniform(3, min(h, 9)); t.box((fx - s * .35, y + d / 2, z), (.12, .5, 2.6), q); t.box((fx - s * .42, y + d / 2, z), (.05, .22, 2.0), win[0])
                t.box((fx, y + d / 2, h - .15), (.12, d - .5, .12), r.choice(neon)); y += d
        self._lamps(t, "#FF9BE0")
        for x in (2.45, -6.05):
            t.box((x, 0, .08), (.3, L, .2), M("kerb%d" % (x > 0), "#6A5FB0", .7)); t.box((x, 0, .19), (.06, L, .03), neon[1] if x > 0 else neon[0])

    def _lamps(self, t, color, xs=(2.9, -6.5)):
        pole = self.M("pole", "#1C2038", .6); lamp = self.M("lamp", color, .4, 14)
        for i, y in enumerate((-12, 12)):
            for x in xs:
                s = -1 if x > 0 else 1; t.tube((x, y, 0), (x, y, 5.2), .06, pole, n=6).box((x + s * .6, y, 5.2), (1.3, .08, .08), pole).box((x + s * 1.1, y, 5.12), (.6, .22, .07), lamp)

    def _circuit(self, t):
        """A race track at night: kerbs, tyre walls, a grandstand, floodlights."""
        M, r = self.M, self.rng; self._ground(t, M("grass", "#1F5A4A", .95)); red, wh = M("kred", "#E8333A", .5, .25), M("kwhite", "#F4F1E4", .5, .25)
        for i in range(24):
            for x in (2.02, -5.80):
                t.box((x, -L / 2 + 2 * i + 1, .02), (.46, 2.0, .06), red if i % 2 else wh)
        wall = M("wall", "#33407E", .8); band = [M(f"band{i}", c, .6, .9) for i, c in enumerate(("#17E6F0", "#FF4FA0", "#FFC21A"))]; ty = M("tyres", "#171A2C", .9)
        for x in (4.2, -7.9):
            s = 1 if x > 0 else -1; t.box((x, 0, .45), (.25, L, .9), wall)
            for i in range(6):
                t.box((x - s * .14, -L / 2 + 8 * i + 4, .55), (.03, 5.6, .42), band[i % 3])
            for i in range(40):
                t.tube((x - s * .42, -L / 2 + 1.2 * i + .6, 0), (x - s * .42, -L / 2 + 1.2 * i + .6, .5), .26, red if i % 5 == 0 else ty, n=8)
        crowd = [M(f"crowd{i}", c, .8, .7) for i, c in enumerate(("#FF6FB5", "#FFD36B", "#5FE9FF", "#F4F1E4", "#8A6BFF"))]; st = M("stand", "#232A5E", .9); roof = M("roof", "#E9EEF7", .5, .6)
        for s, x0 in ((-1, -10.0), (1, 6.4)):
            for k in range(6):
                t.box((x0 + s * k * 1.0, 0, .7 + .45 * k), (1.0, L - 8, 1.0), st)
                for j in range(46):
                    if r.random() < .7:
                        t.box((x0 + s * k * 1.0, -L / 2 + 4.6 + .86 * j, 1.45 + .45 * k), (.34, .42, .55), r.choice(crowd))
            t.box((x0 + s * 3.4, 0, 6.6), (6.4, L - 8, .22), st).box((x0 + s * .2, 0, 6.6), (.14, L - 8, .3), roof)
        self._lamps(t, "#DFF4FF", (3.6, -7.2))

    def _desert(self, t):
        M, r = self.M, self.rng; sand = M("sand", "#D9824A", .95); self._ground(t, sand); rock = [M("rock0", "#A8483C", .95), M("rock1", "#C75F40", .95)]; cactus = M("cactus", "#2F8F5B", .8)
        for _ in range(26):
            s = r.choice((-1, 1)); x = s * r.uniform(5, 30) - (4 if s < 0 else 0); k = r.uniform(.3, 1.2); t.box((x, r.uniform(-22, 22), k * .25), (k, k * 1.2, k * .6), r.choice(rock), .6, r.random() * 3)
        for x, y, h in ((4.6, -14, 2.6), (6.8, 3, 3.4), (4.4, 17, 2.2), (-8.4, -6, 3.0), (-10.5, 13, 3.8), (-8, 21, 2.2)):
            t.tube((x, y, 0), (x, y, h), .22, cactus, .19, 8)
            for s, z in ((1, .5), (-1, .62)):
                t.tube((x, y, h * z), (x + s * .65, y, h * z), .14, cactus, n=8).tube((x + s * .65, y, h * z - .05), (x + s * .65, y, h * z + .9), .14, cactus, n=8)
        for x, y, w, h in ((24, -12, 11, 9), (38, 10, 17, 14), (-30, 4, 13, 12), (-48, -14, 20, 17)):
            z = 0
            for i in range(3):
                q = h * (.45, .33, .22)[i]; k = (1, .8, .66)[i]; t.box((x, y, z + q / 2), (w * k, w * k * .8, q), rock[i % 2], .88, .3 * i); z += q
        post = M("wpost", "#6A3A30", .9)
        for i in range(8):
            for x in (3.1, -6.8):
                t.box((x, -L / 2 + 6 * i + 3, .4), (.10, .10, .8), post)
        for x in (3.1, -6.8):
            t.box((x, 0, .62), (.03, L, .03), post)

    def _snow(self, t):
        M, r = self.M, self.rng; snow = M("snow", "#DCEBFF", .9); self._ground(t, snow); tr = M("trunk", "#3A2A34", .9); gr = [M("pine0", "#1E5F63", .9), M("pine1", "#2A7468", .9)]; rock = M("rock", "#4A5F92", .95)
        for x in (2.75, -6.35):
            for i in range(24):
                k = r.uniform(.6, 1.1); t.box((x + r.uniform(-.1, .3) * (1 if x > 0 else -1), -L / 2 + 2 * i + 1, .16), (k, 2.3, .4 * k), snow, .55)
        for _ in range(30):
            s = r.choice((-1, 1)); x = s * r.uniform(5.2, 24) - (3.6 if s < 0 else 0); y = r.uniform(-23, 23); h = r.uniform(3, 6.5); t.tube((x, y, 0), (x, y, h * .3), .16, tr, n=6); g = r.choice(gr)
            for i in range(3):
                z = h * (.18 + .25 * i); q = h * (.30 - .07 * i); t.tube((x, y, z), (x, y, z + h * .36), q, g, .02, 7).tube((x, y, z + h * .16), (x, y, z + h * .365), q * .58, snow, .02, 7)
        for x, y, w, h in ((44, -8, 30, 26), (60, 14, 36, 36), (-48, 6, 32, 30), (-72, -12, 40, 40)):
            t.tube((x, y, 0), (x, y, h), w * .62, rock, .5, 6).tube((x, y, h * .55), (x, y, h * 1.01), w * .30, snow, .4, 6)
        self._rail(t, 2.35, M("rail", "#FF6A4A", .5), M("rp", "#33406A", .7)); self._lamps(t, "#BFE8FF", (3.6,))
        fl = material("flake", "#FFFFFF", .5, emit=1.6)
        for i in range(90):
            k = r.uniform(.018, .04); o = Mesh().box((0, 0, 0), (k, k, k), fl).build(f"flake{i}"); self.flakes.append((o, (r.uniform(-7, 7), r.uniform(-12, 12), r.uniform(0, 7), r.uniform(-.8, .2), r.uniform(.9, 1.7), r.random() * 6)))

    def _tunnel(self, t):
        M = self.M; n = 16; wall = M("wall", "#6A4A48", .7); tile = M("tiles", "#C08A5A", .5); rib = M("rib", "#3A2830", .8); lamp = M("lamp", "#FFA63E", .4, 11); cx, rx, rz = -1.8, 5.6, 5.4
        P = [(cx + rx * math.cos(math.pi * i / n), rz * math.sin(math.pi * i / n)) for i in range(n + 1)]; h = L / 2
        for i, ((x0, z0), (x1, z1)) in enumerate(zip(P, P[1:])):
            t.quad((x0, -h, z0), (x0, h, z0), (x1, h, z1), (x1, -h, z1), tile if i in (0, 1, n - 1, n - 2) else wall)
        for k in range(8):
            y = -h + 6 * k + 3
            for (x0, z0), (x1, z1) in zip(P, P[1:]):
                t.tube((cx + (x0 - cx) * .985, y, z0 * .985), (cx + (x1 - cx) * .985, y, z1 * .985), .11, rib, n=5)
            for a in (.30, .70):
                t.box((cx + (rx - .3) * math.cos(math.pi * a), y + 3, (rz - .3) * math.sin(math.pi * a)), (.55, 1.9, .12), lamp)
        for x in (2.75, -6.3):
            t.box((x, 0, .12), (.8, L, .26), rib); t.box((x - (.41 if x > 0 else -.41), 0, .20), (.03, L, .05), M("strip%d" % (x > 0), "#17E6F0", .5, 3))
        arrow = M("exit", "#2FE07A", .5, 3)
        t.box((3.35, 8, 1.7), (.06, .9, .45), arrow)

    def _coast(self, t):
        M, r = self.M, self.rng; self._ground(t, M("sand", "#F0C08A", .95), x1=60, left=False); sea = M("sea", "#3A78C8", .12); foam = M("foam", "#FFF0E0", .6, .4)
        t.quad((-160, -L / 2, -1.6), (-5.9, -L / 2, -1.6), (-5.9, L / 2, -1.6), (-160, L / 2, -1.6), sea); t.box((-6.15, 0, -.8), (.5, L, 1.6), M("cliff", "#A8687A", .9))
        for _ in range(60):
            t.box((-r.uniform(8, 60), r.uniform(-23, 23), -1.58), (r.uniform(.12, .3), r.uniform(1, 4), .02), foam)
        tr = M("trunk", "#8A5A52", .9); lf = [M("leaf0", "#1F9A6E", .8), M("leaf1", "#2FB56A", .8)]
        for x, y, h in ((4.1, -17, 5.2), (4.8, -5, 6.2), (4.0, 8, 5.6), (5.2, 19, 6.6), (9, -10, 7), (11, 12, 6)):
            pts = [(x + .5 * (i / 4) ** 2, y, h * i / 4) for i in range(5)]; t.pipe(pts, .13, tr, 7); top = pts[-1]
            for i in range(8):
                a = 2 * math.pi * i / 8 + y; dx, dy = math.cos(a), math.sin(a); m = lf[i % 2]; w = .28
                a0 = (top[0], top[1], top[2]); b1 = (top[0] + dx * 1.2 - dy * w, top[1] + dy * 1.2 + dx * w, top[2] + .30); b2 = (top[0] + dx * 1.2 + dy * w, top[1] + dy * 1.2 - dx * w, top[2] + .30); c = (top[0] + dx * 2.3, top[1] + dy * 2.3, top[2] - .75); t.poly([a0, b1, c, b2], [(0, 1, 2, 3)], m)
        self._rail(t, -5.95, M("rail", "#FFF4E6", .5), M("rp", "#FF6A7A", .7), .55)
        hut = [M("hut0", "#FF6FA0", .8), M("hut1", "#2FC4C8", .8), M("hut2", "#FFC24A", .8)]; roof = M("hroof", "#FFF4E6", .8)
        for i, y in enumerate((-20, -11, 1, 14)):
            t.box((9.5 + i % 2, y, 1.2), (3, 3, 2.4), hut[i % 3]).box((9.5 + i % 2, y, 2.75), (3.6, 3.6, .8), roof, .2)
        o = Mesh(); n = 40; q = material("sundisc", "#FFF0B0", .5, emit=2.2)
        o.poly([(-14 + 26 * math.cos(2 * math.pi * i / n), 0, 24 + 26 * math.sin(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], q)
        for y in (-205, 205):
            s = o.build("sun_disc"); s.location.y = y
