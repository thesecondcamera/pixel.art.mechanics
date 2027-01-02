"""Driver's seat of a kart, close up: two boots on the two pedals, and two gloves on the wheel (transparent background).

    .venv/bin/python -I pkc_render/kart_feet.py feet --press 0,.5,1 --out DIR   |   wheel --angles -40,0,40 --out DIR   [--samples 24] [--threads 4] [--scale 1]"""
from __future__ import annotations
import argparse, math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_render import bench as B  # noqa: E402


def loft(name, rings, mat, n=28, p=2.4, sub=1, parent=None):
    """Skin over rings (centre, half width along x, half height along the other axis, direction): superellipse sections."""
    bm = bmesh.new(); R = []
    for c, a, b, d in rings:
        d = Vector(d).normalized(); u = Vector((1, 0, 0)); u = (u - d * u.dot(d)).normalized(); w = d.cross(u); row = []
        for i in range(n):
            t = 2 * math.pi * i / n; x, y = math.cos(t), math.sin(t); row.append(bm.verts.new(Vector(c) + u * a * math.copysign(abs(x) ** (2 / p), x) + w * b * math.copysign(abs(y) ** (2 / p), y)))
        R.append(row)
    for q, r in zip(R, R[1:]):
        for i in range(n):
            bm.faces.new((q[i], q[(i + 1) % n], r[(i + 1) % n], r[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub; o.parent = parent; return o


def empty(loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("e", None); o.location = loc; o.parent = parent; bpy.context.collection.objects.link(o); return o


def child(o, p):
    o.parent = p; return o


PROF = [(-.10, .10, .10, .34), (-.05, .165, .05, .50), (.10, .185, .05, .62), (.26, .185, .05, .60), (.44, .19, .05, .48), (.64, .215, .05, .375), (.86, .235, .05, .305), (1.04, .215, .06, .25), (1.16, .15, .08, .20), (1.21, .07, .10, .16)]      # boot: y, half width, bottom, top


def prof(y):
    for a, b in zip(PROF, PROF[1:]):
        if y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0]); return [a[i] + (b[i] - a[i]) * t for i in range(4)]


class Feet:
    def __init__(self):
        M = B.material; orange = M("suede", "#F2500F", 0, .62, .1, .35, 9); white = M("sole", "#F1F2F4", 0, .45, .08); navy = M("suit", "#27357A", 0, .8, .08, .5, 7); dark = M("rubber", "#15161C", 0, .6, .1, .3, 8); steel = M("steel", "#C9CED6", 1, .22, .09, 0, 5, (1, 7, 1)); gold = M("gold", "#FFC91F", 0, .45, .08); red = M("red", "#E0202A", .2, .3, .05, 0, 4, coat=.5); green = M("green", "#18B552", .2, .3, .05, 0, 4, coat=.5); tray = M("tray", "#7E889A", .85, .42, .05, .05, 9); frame = M("frame", "#F2500F", .3, .28, .05, 0, 4, coat=.7); black = M("black", "#22242C", .6, .4, .1)
        self.boots, self.pedals, self.lamps = [], [], []
        f = B.box("tray", (0, .9, -.06), (3.5, 4.6, .08), tray, .02)
        for i in range(-3, 4):                                                                          # pressed ribs along the tray
            if abs(i) != 0:
                B.box("rib", (i * .46, 2.1, -.01), (.10, 1.9, .05), tray, .024)
        for s in (-1, 1):
            B.tube("rail", [(s * 1.62, -2, .12), (s * 1.62, 1.2, .12), (s * 1.50, 2.1, .12), (s * 1.18, 3.0, .12)], .12, frame)
            for y in (-.9, .5, 1.9):
                B.lathe("bolt", [(.075, 0), (.075, .05), (.05, .07), (.01, .07)], steel, (s * 1.36, y, -.02), n=6).rotation_euler = (-math.pi / 2, 0, 0)
        B.tube("cross", [(-1.2, 3.0, .14), (1.2, 3.0, .14)], .12, frame); B.tube("column", [(0, .75, 1.06), (0, 2.5, .30)], .07, steel); c = B.lathe("joint", [(.13, -.12), (.13, .12)], black, (0, .80, 1.04)); c.rotation_euler = (-.41, 0, 0)
        for s, col, leg in ((-1, red, 1), (1, green, 1)):
            x = s * .60; P = empty((x, .88, .05)); self.pedals.append(P); child(B.tube("arm", [(s * .05, 0, 0), (s * .05, .03, .42), (0, .0, .80), (0, -.03, 1.12)], .055, steel), P); child(B.lathe("hub", [(.10, -.17), (.10, .17)], black), P).rotation_euler = (0, 0, math.pi / 2)
            out = B.fillet([(-.33, -.36), (.33, -.36), (.33, .40), (-.33, .40)], .09); holes = [B.circle(.045, 20, a, b) for a in (-.2, 0, .2) for b in (.03, .21)]; pl = child(B.plate("face", [out] + holes, .07, steel, .018), P); pl.location = (0, -.06, .96); pl.rotation_euler = (.20, 0, 0)
            bar = child(B.plate("grip", [B.fillet([(-.29, .27), (.29, .27), (.29, .35), (-.29, .35)], .03)], .05, col, .015), P); bar.location = (0, -.115, .96); bar.rotation_euler = (.20, 0, 0)
            H = empty((x, .10, .03)); self.boots.append(H); H.rotation_euler = (0, 0, 0)
            loft("boot", [((0, y, (a + b) / 2), w, (b - a) / 2, (0, 1, 0)) for y, w, a, b in PROF], orange, parent=H, p=2.5)
            loft("sole", [((0, y, .035), w * 1.05 + .004, .045, (0, 1, 0)) for y, w, a, b in PROF], white, parent=H, p=3.2); loft("toe", [((0, y, (a + b) / 2 - .01), w + .008, (b - a) / 2 - .002, (0, 1, 0)) for y, w, a, b in [prof(.93 + i * .045) for i in range(6)] + [PROF[-1]]], white, parent=H, p=2.5)
            for y0, y1, m in ((.40, .52, gold), (.60, .66, dark), (.72, .78, dark)):                         # strap and laces follow the boot
                loft("band", [((0, y, (a + b) / 2 + .004), w + .012, (b - a) / 2 + .010, (0, 1, 0)) for y, w, a, b in [prof(y0 + (y1 - y0) * i / 3) for i in range(4)]], m, parent=H, p=2.5)
            loft("side", [((0, y, .20), w + .006, .035, (0, 1, 0)) for y, w, a, b in [prof(-.02 + i * .1) for i in range(10)]], white, parent=H, p=4)
            loft("collar", [((0, .10, .58), .195, .175, (0, -.2, 1)), ((0, .08, .68), .20, .18, (0, -.25, 1)), ((0, .06, .74), .17, .15, (0, -.25, 1))], dark, parent=H)
            k = empty((x, .10, .03)); L = [((0, .07, .60), .155, .14, (0, -.3, 1)), ((0, -.02, .86), .19, .18, (0, -.5, 1)), ((s * .03, -.35, 1.18), .27, .26, (0, -1, .7)), ((s * .08, -.95, 1.52), .36, .35, (0, -1, .45)), ((s * .12, -1.9, 1.80), .46, .45, (0, -1, .2))]
            lg = loft("leg", L, navy, parent=H, p=2.1, sub=2); st = loft("pipe", [((c[0] + s * a * .93, c[1], c[2]), .05, b * .30, d) for c, a, b, d in L], frame, parent=H, sub=2)
            self.lamps.append(B.light("glow", (x, .55, 2.0), (x, .85, .9), .6, 0, "#FF2A2A" if s < 0 else "#20FF70"))

    def pose(self, l, r):
        for k, P, H, g in zip((l, r), self.pedals, self.boots, self.lamps):
            P.rotation_euler = (-(.02 + .30 * k), 0, 0); H.rotation_euler = (math.radians(50 - 15 * k), 0, 0); H.location.y = .10 + .07 * k; g.data.energy = 34 * k


class Wheel:
    def __init__(self):
        M = B.material; suede = M("rim", "#17181E", 0, .85, .08, .6, 12); alloy = M("alloy", "#2A2D38", .8, .35, .1); frame = M("orange", "#F2500F", .3, .28, .05, 0, 4, coat=.7); glove = M("glove", "#F2500F", 0, .7, .08, .5, 9); pad = M("pad", "#15161C", 0, .6, .1, .4, 9); white = M("white", "#F1F2F4", 0, .5); navy = M("suit", "#27357A", 0, .8, .08, .5, 7); steel = M("steel", "#C9CED6", 1, .25, .08); scr = M("screen", "#05070C", 0, .15, .02, coat=1)
        T = self.T = empty(); out = B.fillet([(-1.16, .62), (-.55, .80), (.55, .80), (1.16, .62), (1.20, -.40), (.66, -.92), (-.66, -.92), (-1.20, -.40)], .42, 10); t = child(B.tube("rim", [(x, 0, z) for x, z in out] + [(out[0][0], 0, out[0][1])], .115, suede), T); t.data.splines[0].use_cyclic_u = True
        for s in (-1, 1):
            p = child(B.plate("spoke", [B.fillet([(s * .30, .16), (s * 1.10, .15), (s * 1.10, -.08), (s * .30, -.16)][::s], .05), B.circle(.05, 20, s * .88, .03)], .07, alloy, .02), T)
        child(B.plate("spoke3", [B.fillet([(-.15, -.2), (.15, -.2), (.12, -.88), (-.12, -.88)], .04)], .07, alloy, .02), T); child(B.plate("hub", [B.circle(.36)], .16, alloy, .03), T)
        b = child(B.plate("dash", [B.fillet([(-.62, -.34), (.62, -.34), (.62, .36), (-.62, .36)], .08)], .20, frame, .035), T); b.location = (0, -.14, .16); q = child(B.plate("screen", [B.fillet([(-.53, -.26), (.53, -.26), (.53, .28), (-.53, .28)], .04)], .05, scr, .01), T); q.location = (0, -.235, .16)
        for a in (-.57, .57):
            for c in (-.13, .45):
                child(B.lathe("sc", [(.03, 0), (.03, -.02), (.01, -.02)], steel, (a, -.245, c), n=6), T)
        self.arms = []
        for s in (-1, 1):
            H = empty((s * 1.18, 0, .10), T); self.arms.append(H)
            loft("palm", [((s * .03, -.10, -.36), .12, .11, (0, 0, 1)), ((s * .05, -.13, -.24), .155, .14, (0, 0, 1)), ((s * .07, -.14, -.02), .165, .125, (0, 0, 1)), ((s * .07, -.13, .18), .15, .105, (0, 0, 1)), ((s * .06, -.11, .28), .10, .07, (0, 0, 1))], glove, parent=H, sub=2)
            loft("back", [((s * .09, -.235, -.16), .07, .035, (0, 0, 1)), ((s * .10, -.235, .0), .085, .04, (0, 0, 1)), ((s * .10, -.21, .14), .07, .035, (0, 0, 1))], pad, parent=H, sub=2)
            for i, z in enumerate((-.20, -.055, .09, .23)):                                                # fingers go round the far side of the rim
                r = .076 - .005 * (i in (0, 3)); u = [(s * .13, -.14, z), (s * .21, -.07, z + .012), (s * .235, .04, z + .015), (s * .18, .15, z), (s * .05, .20, z), (s * -.08, .17, z), (s * -.14, .07, z)]; child(B.tube("finger", u, r, glove), H); child(B.tube("seam", [u[1], ((u[1][0] + u[2][0]) / 2 + s * .006, -.015, z + .013)], r * 1.06, pad), H); child(B.tube("tip", [(s * -.12, .11, z), (s * -.145, .055, z)], r * 1.04, pad), H)
            child(B.tube("thumb", [(s * .02, -.17, -.26), (s * -.06, -.20, -.12), (s * -.13, -.19, .02), (s * -.15, -.16, .13)], .078, glove), H); child(B.tube("nail", [(s * -.14, -.178, .05), (s * -.152, -.158, .14)], .084, white), H)
            E = Vector((s * 1.9, -1.9, -2.0)); W = Vector((s * .05, -.16, -.40)); self.arms.append((s, H, E, W, {"glove": pad, "white": white, "navy": navy, "frame": frame})); self.limbs = []

    def pose(self, a):
        self.T.rotation_euler = (math.radians(-22), a, 0) if 0 else (Matrix.Rotation(math.radians(-22), 4, "X") @ Matrix.Rotation(a, 4, "Y")).to_euler(); bpy.context.view_layer.update()
        for o in self.limbs:
            bpy.data.objects.remove(o)
        self.limbs = []
        for it in self.arms:
            if isinstance(it, tuple):
                s, H, E, W, m = it; w = H.matrix_world @ W; d = (E - w); L = d.length; d.normalize(); q = lambda t: w + d * t + Vector((0, 0, -.10 * math.sin(math.pi * min(t / L, 1))))                       # noqa: E731
                self.limbs += [loft("cuff", [(q(-.06), .145, .125, d), (q(.10), .165, .15, d), (q(.34), .20, .18, d), (q(.40), .19, .17, d)], m["glove"], sub=2), loft("band", [(q(.13), .176, .160, d), (q(.24), .190, .172, d)], m["white"]), loft("sleeve", [(q(.33), .17, .15, d), (q(.5), .225, .21, d), (q(1.1), .29, .27, d), (q(1.9), .36, .34, d), (q(L), .42, .40, d)], m["navy"], sub=2)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what"); ap.add_argument("--press", default="0,1"); ap.add_argument("--angles", default="0"); ap.add_argument("--out", default="/tmp/kf"); ap.add_argument("--samples", type=int, default=24); ap.add_argument("--threads", type=int, default=4); ap.add_argument("--scale", type=float, default=1); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    sc, cam = B.scene(a.samples, a.threads); r = sc.render; r.resolution_percentage = int(100 * a.scale); cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    if a.what == "feet":
        r.resolution_x, r.resolution_y = 1080, 1040; t = (0, .7, .6); B.light("sky", (-1.5, 3.2, 5.0), t, 2.6, 330, "#FFF1DC"); B.light("cool", (3.6, .5, 3.4), t, 1.2, 130, "#9CCBFF", 3); B.light("back", (-3.4, -1.0, 2.6), t, 1.2, 90, "#FFB070", 3); B.light("top", (0, -1.5, 5.5), (0, .4, .8), 2.0, 150)
        S = Feet(); B.aim(cam, (0, -2.55, 3.95), (0, .62, .52), 41, 40, (0, .7, .8))
        for k in a.press.split(","):
            S.pose(float(k), float(k)); r.filepath = os.path.join(a.out, f"feet_{float(k):.2f}.png"); bpy.ops.render.render(write_still=True)
    else:
        r.resolution_x, r.resolution_y = 1080, 720; r.film_transparent = True; r.image_settings.color_mode = "RGBA"; t = (0, 0, 0); B.light("sun", (-3.5, 1.0, 5.0), t, 1.6, 700, "#FFE9CC"); B.light("cool", (4.5, -2.0, 2.5), t, 1.5, 150, "#9CCBFF", 3); B.light("front", (0, -5, 3.5), t, 3.0, 420)
        S = Wheel(); B.aim(cam, (0, -4.6, 1.75), (0, -.2, -.33), 38, 60, (0, -.1, 0))
        for k in a.angles.split(","):
            S.pose(math.radians(float(k))); r.filepath = os.path.join(a.out, f"wheel_{int(float(k)):+03d}.png"); bpy.ops.render.render(write_still=True)
