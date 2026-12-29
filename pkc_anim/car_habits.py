"""Plans and renderer of "4 things your car hates" (config/car_habits.yaml, clock from pkc_audio/car_habits_cut.py): the glass car
of "5 dashboard lights" with a fuel tank and its pump, brake discs, and the finger that locks the gearbox in P.

    .venv/bin/python -I pkc_anim/car_habits.py --part 0/2 --threads 2          # all frames, resumable
    .venv/bin/python -I pkc_anim/car_habits.py --times 1.2,8.0 --out /tmp/x    # some stills
Writes <out>/f_00000.png and .json (where the parts are on the screen)."""
from __future__ import annotations
import argparse
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_anim.dash_lights import FPS, H, W, Stage, keys, mix, sm, travel  # noqa: E402

with open(os.path.join(ROOT, "cache/vo_gemini/Orus/fl_car_habits/clock.json")) as _f:
    CLOCK = json.load(_f)
S, DUR = CLOCK["shots"], CLOCK["duration"]; P = {p["id"]: p["t"] for p in CLOCK["phrases"]}
NAMES = list(S); END = {n: (S[NAMES[i + 1]] if i + 1 < len(NAMES) else DUR) for i, n in enumerate(NAMES)}
WORD = {(p["id"], w[0].lower().strip(".,?:")): w[1] for p in reversed(CLOCK["phrases"]) for w in reversed(p["words"])}
ENV = {"rev": "snow", "fuel": "desert", "brake": "coast", "park": "city", "end": "snow"}
START = (1.62, 2.35, 1.20, -.04, .93, .60)                                     # the engine shot starts and the video ends here
VROOM = .62                                                                  # seconds between two stabs of the throttle


def throttle(t):
    a = ((t + .07) % VROOM) / VROOM; return math.exp(-3.2 * a) * min(a / .07, 1)


def revs(t):
    """Crank angle of an engine that is being revved for no reason; the video ends on a whole number of stabs."""
    x = np.linspace(0, t, max(int(t * 120), 2)); return float(np.trapezoid([15 + 30 * throttle(v) for v in x], x))


def plan(t):
    n = [k for k in NAMES if t >= S[k] - 1e-6][-1]; T = S[n]; u = t - T; e = END[n]
    p = dict(xray=.96, lamps=1.0); inner = {}; fx = []; tilt = 0.0; ex = dict(fuel=.75, pump=0.0, disc=0.0, pawl=0.0, tank=0.0); d = 0.0; rev = t * 26
    if n in ("rev", "end"):
        q = u if n == "rev" else t - DUR; th = throttle(q % (VROOM * 100)); rev = revs(q % (VROOM * 100)) if n == "rev" else revs(u); hot = sm(t, P["a2"] + .6, WORD["a2", "metal"]) if n == "rev" else 1 - sm(t, P["e2"], DUR)
        p.update(shake=.045 * (.3 + th), bob=.014 * th, roll=.026 * th, look=0, wheel_ghost=("fr", .93), lamps=.22)
        inner = {"oil": ("#2E6BFF", 1.2, 0.0), "crank": (mix("#FFB070", "#FF3A10", hot), .8 + 1.0 * hot, 0.0), "radiator": ("#4FA8FF", .1, .93), "alternator": ("#FFB02E", .2, .85), "battery": ("#4A7CFF", .2, .85), **{f"piston{i}": (mix("#FF9A4A", "#FF1E08", max(hot, .85 * th)), 1.0 + 1.6 * max(hot, th), 0.0) for i in range(4)}}
        fx = [("smoke", (.44, -2.1, .33), .5 + .5 * th, 0), ("sparks", (0, .92, .84), .7 * th ** .6, 0)]
        if n == "rev":
            fx.append(("sparks", (0, .92, .60), .9 * hot * th ** .5, 0))
            cam = keys(t, [(T, START), (P["a2"], (1.72, 2.15, 1.10, 0, .92, .57)), (P["a2"] + .8, (1.78, 1.75, .92, .02, .93, .54)), (e, (1.55, 1.50, .84, .02, .93, .55))])
        else:
            b = 1 - sm(t, P["e2"] - .1, DUR - .1); p.update(look=.5 * math.sin(t * 6) * b, bob=.02 * abs(math.sin(t * 13)) * b + .010 * th); ex.update(fuel=.06, tank=b, pump=b, disc=b)
            fx += [("smoke", (.1, .9, .95), .9 * b, 0), ("flame", (.44, -2.1, .33), max(math.sin(t * 21), 0) ** 3 * b, 0), ("sparks", (0, .32, .55), .8 * b, 0)]
            cam = keys(t, [(T, (-2.9, 4.3, 1.8, 0, .1, .75)), (P["e2"] - .1, (-1.0, 5.6, 1.8, 0, .2, .75)), (DUR - .02, START)])
    elif n == "fuel":
        d, sp = travel(t, T, [(T, 20), (P["b2"] + 2.6, 20), (e, 5)]); hot = sm(t, WORD["b2", "low"] - .2, WORD["b2", "burn"]); ex.update(tank=1, fuel=.34 - .30 * sm(t, T, WORD["b2", "low"] + .3), pump=hot); p["lamps"] = 1 - .7 * hot; p["wheel_ghost"] = ("rl", .93 * sm(t, P["b2"] - .1, P["b2"] + .5))
        inner = {"belt": ("#33405C", .2)}; fx = [("smoke", (.05, -.90, .55), .7 * hot, sp), ("sparks", (.05, -.90, .50), .8 * hot, 0)]
        cam = keys(t, [(T, (-3.3, -4.6, 1.9, -.05, -.2, .75)), (P["b2"] - .1, (-3.0, -3.2, 1.5, 0, -.6, .60)), (P["b2"] + .9, (-2.05, -1.75, .95, .02, -.88, .45)), (e, (-1.75, -1.45, .82, .04, -.88, .45))])
    elif n == "brake":
        low = sm(t, WORD["c2", "use"], WORD["c2", "use"] + .5); d, sp = travel(t, T, [(T, 17), (WORD["c2", "stop"], 24), (WORD["c2", "use"], 27), (e, 13)]); hot = (.72 + .28 * sm(t, T, WORD["c2", "hot"] + .2)) * (1 - .60 * low); ex["disc"] = hot; tilt = .16
        p.update(brake=1.0 - low, pitch=-.02, xray=.75, wheel_ghost=("fl", .93))
        inner = {}; fx = [("smoke", (-.80, 1.22, .50), hot, sp), ("sparks", (-.83, 1.10, .30), .8 * hot, sp)]
        cam = keys(t, [(T, (-3.15, 2.75, .92, -.60, .98, .44)), (P["c2"] - .1, (-3.0, 2.6, .86, -.62, 1.02, .43)), (P["c2"] + .7, (-2.45, 2.15, .68, -.72, 1.18, .37)), (WORD["c2", "use"], (-2.30, 1.95, .62, -.72, 1.18, .37)), (WORD["c2", "use"] + .6, (-4.7, 2.6, 1.3, -.1, .35, .6)), (e, (-4.9, 2.2, 1.3, -.1, .35, .6))])
    else:
        slip = sm(t, WORD["d2", "holding"], WORD["d2", "car"]); safe = sm(t, P["d3"], P["d3"] + .35); w = (1 - safe) * (.3 + .7 * slip); d = -.022 * w * (1 + math.sin(t * 19)); ex.update(pawl=1, strain=w, safe=safe); tilt = -.20; rev = 0
        p.update(brake=safe, shake=0, look=.25 * math.sin(t * 5) * w, pitch=.012 * w * math.sin(t * 19)); inner = {"block": ("#7FA0C8", .3)}
        fx = [("sparks", (-.02, .36, .74), .85 * slip * (1 - safe), 0)]
        cam = keys(t, [(T, (-5.7, .1, 1.35, 0, .05, .72)), (P["d2"] - .15, (-5.3, .15, 1.25, 0, .1, .70)), (P["d2"] + .75, (-1.62, .44, .80, 0, .40, .60)), (P["d3"] - .1, (-1.36, .42, .76, 0, .40, .60)), (P["d3"] + .55, (-5.0, -.2, 1.3, 0, 0, .7)), (e, (-5.2, -.3, 1.3, 0, 0, .7))])
    return dict(env=ENV[n], shot=n, pose=dict(p, dist=d, rev=rev), cam=cam, tilt=tilt, inner=inner, fx=fx, ex=ex, t=t)


class Habits(Stage):
    def __init__(self, *a):
        super().__init__(*a); bpy, G = self.bpy, self.G; M = lambda n, c, **k: G.material(n, c, .4, xray=0, rim=c, **k); par = self.car.body; self.X = {}
        self.ghost = M("tank_glass", "#BFD8FF", ghost=.30); self.ghost.node_tree.nodes["xray"].outputs[0].default_value = 1
        self.amb = M("fuel_in", "#FFB52E", emit=.9); self.pump = M("pump", "#DDE8F5", emit=.4); self.disc = G.material("disc", "#C9D3E0", .35, .4, emit=.2); self.cal = G.material("caliper", "#FFD23A", .5, emit=.3); self.gear = M("pgear", "#8FC8FF", emit=.5); self.finger = M("pawl", "#FFD23A", emit=1.2)
        B = lambda: G.Mesh(); X = self.X
        X["tank"] = [B().box((0, -.88, .45), (1.00, .56, .34), self.ghost).build("tank", parent=par)]
        f = B().box((0, 0, .5), (.95, .51, 1), self.amb).build("fuel", parent=par); f.location = (0, -.88, .29); self.fuel = f; X["tank"].append(f)
        X["tank"].append(B().tube((.05, -.88, .30), (.05, -.88, .55), .075, self.pump, n=14).tube((.05, -.88, .55), (.05, -.88, .66), .03, self.pump).box((.05, -.88, .30), (.20, .20, .035), self.pump).build("pump", parent=par))
        X["disc"] = []
        for k, (x, y) in G.WHEELS.items():
            s = 1 if x > 0 else -1; X["disc"].append(B().tube((x - .015, y, G.R), (x + .015, y, G.R), .215, self.disc, n=26).tube((x - .05 * s, y, G.R), (x + .035 * s, y, G.R), .08, self.car.solid["hub"], n=14).build("disc" + k, parent=self.car.root)); X["disc"].append(B().box((x, y - .17, G.R + .07), (.11, .10, .19), self.cal).build("cal" + k, parent=self.car.root))
        g = B(); g.tube((-.035, 0, 0), (.035, 0, 0), .145, self.gear, n=24)
        for i in range(10):
            a = 2 * math.pi * i / 10; vs = [(x, math.cos(a + q) * r, math.sin(a + q) * r) for x in (-.035, .035) for q, r in ((-.16, .14), (-.10, .20), (.10, .20), (.16, .14))]; g.poly(vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], self.gear)
        self.pg = g.build("pgear", parent=par); self.pg.location = (0, .34, .50); shaft = B().tube((-.34, .34, .50), (.30, .34, .50), .035, self.gear).build("shaft", parent=par)
        k = B().poly([(x, y, z) for x in (-.04, .04) for y, z in ((.02, .03), (.02, -.03), (-.23, -.025), (-.25, -.10), (-.31, -.10), (-.32, .03))], [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], self.finger).tube((-.06, 0, 0), (.06, 0, 0), .035, self.finger)
        self.pw = k.build("pawl", parent=par); self.pw.location = (0, .63, .74); X["pawl"] = [self.pg, shaft, self.pw]

    @staticmethod
    def tint(m, color, glow, ghost=None):
        b = m.node_tree.nodes["B"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = glow
        if ghost is not None:
            m.node_tree.nodes["xray"].outputs[0].default_value = ghost

    def frame(self, t, base):
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Matrix, Vector
        pl = plan(t); ps = dict(pl["pose"]); d = ps["dist"]; x = pl["ex"]; ps["bob"] = ps.get("bob", 0) + (.006 * math.sin(d * .9) if abs(d) > 1 else 0); self.car.pose(**ps); self.road.move(d, t); n = pl["shot"]
        for k, v in self.G.INNER.items():
            self.car.set_inner(k, *pl["inner"].get(k, (v, .3, .55 if n in ("rev", "end") and k in ("block", "head") else .72)))
        for i in range(4):
            self.car.set_inner(f"piston{i}", *pl["inner"].get(f"piston{i}", (self.G.INNER["piston"], .3, .6)))
        for k in ("tank", "disc", "pawl"):
            for o in self.X[k]:
                o.hide_render = x[k] <= .01
        self.fuel.scale = (1, 1, max(.31 * x["fuel"], .004)); self.tint(self.amb, mix("#FFB52E", "#FF3A2A", sm(-x["fuel"], -.2, -.06)), .9); self.tint(self.pump, mix("#7FE8FF", "#FF2A1A", x["pump"]), .6 + 1.2 * x["pump"], 0)
        self.tint(self.disc, mix("#C9D3E0", "#FF3208", sm(x["disc"], .2, .66)), .2 + 2.0 * x["disc"]); st = x.get("strain", 0); self.pg.rotation_euler = (math.radians(18) + x.get("spin", 0) + .05 * st * math.sin(t * 19), 0, 0); self.pw.rotation_euler = (x.get("lift", 0) + .05 * st * math.sin(t * 19 + .4), 0, 0); self.tint(self.finger, mix(mix("#FFD23A", "#FF2A1A", st), "#34E082", x.get("safe", 0)), 1.0 + .6 * st, 0); self.tint(self.gear, mix("#8FC8FF", "#8FC8FF", 0), .5, 0)
        rim = .55 if n in ("rev", "end") else .9
        for m in self.car.shell.values():                                                                   # thinner glass where the engine is the show
            next(q for q in m.node_tree.nodes if q.type == "EMISSION").inputs[1].default_value = rim
        self.particles(pl); c = pl["cam"]; jit = np.array([math.sin(t * 5.1), math.sin(t * 4.3 + 1), math.sin(t * 6.2 + 2)]) * (.008 if 0 < t < DUR - .3 else 0); pos = Vector(c[:3] + jit); tgt = Vector(c[3:]); m = (tgt - pos).to_track_quat("-Z", "Y").to_matrix(); self.cam.location = pos; self.cam.rotation_euler = (m @ Matrix.Rotation(pl["tilt"], 3, "Z")).to_euler(); f = (tgt - pos).normalized(); side = f.cross(Vector((0, 0, 1)))
        for o, q in zip(self.key, (pos + side * 1.6 + Vector((0, 0, 1.4)), tgt + f * 3.0 - side * 1.8 + Vector((0, 0, 2.4)))):
            o.location = q; o.rotation_euler = (tgt - q).to_track_quat("-Z", "Y").to_euler()
        self.bpy.context.view_layer.update(); out = {}
        for k, v in {"pan": (0, .92, .27), "pistons": (0, .92, .62), "pump": (.05, -.88, .46), "tank": (-.4, -.88, .32), "disc": (-.83, 1.22, .335), "pawl": (0, .38, .72), "roof": (0, -.6, 1.5), "head": (-.34, -.34, 1.35)}.items():
            q = world_to_camera_view(self.sc, self.cam, self.car.root.matrix_world @ Vector(v)); out[k] = [round(q.x * W, 1), round((1 - q.y) * H, 1)]
        self.sc.render.filepath = base + ".tmp.png"; self.bpy.ops.render.render(write_still=True)
        with open(base + ".json", "w") as h:
            json.dump(dict(t=t, env=self.env, shot=n, at=out), h)
        os.replace(base + ".tmp.png", base + ".png")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--times"); ap.add_argument("--part", default="0/1"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--step", type=int, default=1); ap.add_argument("--out", default=os.path.join(ROOT, "renders/car_habits/frames")); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); fr = [int(round(float(x) * FPS)) for x in a.times.split(",")] if a.times else list(range(0, int(round(DUR * FPS)), a.step)); i, k = map(int, a.part.split("/")); base = lambda f: os.path.join(a.out, f"f_{f:05d}"); envs = {}
    for f in fr[i::k]:
        if a.force or not os.path.exists(base(f) + ".png"):
            envs.setdefault(plan(f / FPS)["env"], []).append(f)
    for e, fs in envs.items():
        st = Habits(e, a.samples, a.threads)
        for f in fs:
            st.frame(f / FPS, base(f))
        print("[done]", e, len(fs), flush=True)


if __name__ == "__main__":
    main()
