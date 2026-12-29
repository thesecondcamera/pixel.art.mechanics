"""Props of the formation-lap reel: banana, wrench, loose wheel, tyre. Built once per Stage, posed per frame
from plan.props["objects"][name] = (m, 8) x, y, z, rx, ry, rz (rad, XYZ Euler), scale, visible.

Each prop carries the pass index of a palette group that has its colours (pkc_render.passes.CLASS_INDEX):
the pixel-art step maps every surface to a palette, so a yellow prop needs a palette with yellows.
"""
from __future__ import annotations
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from pkc_render.passes import CLASS_INDEX
from pkc_render.storyboard import mesh_object, principled, torus


def _tube(bm, pts, radii, seg=7):
    """A closed tube through pts (list of Vector) with per-point radii."""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 1, 0))).normalized(); b = d.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * radii[i])
                      for k in range(seg)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def banana(name, col):
    """A banana 0.62 m long (arcade scale: it has to read at 360 px), lying curved in its local XZ plane."""
    bm = bmesh.new()
    R, n = 0.30, 13
    ang = [math.radians(200 + 140 * i / (n - 1)) for i in range(n)]
    pts = [Vector((R * math.cos(a), 0, R * math.sin(a) + R + 0.07)) for a in ang]
    rad = [0.022, 0.030, 0.052, 0.068, 0.078, 0.082, 0.083, 0.082, 0.078, 0.066, 0.048, 0.026, 0.020]
    _tube(bm, pts, rad)
    o = mesh_object(name, bm, principled("PKC_Banana", "#FFD93B", 0.0, 0.45), CLASS_INDEX["prize"], col)   # yellows only: "signs" has greens
    glow = o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs            # stays yellow against the sun
    glow["Emission Color"].default_value = (1.0, 0.55, 0.03, 1); glow["Emission Strength"].default_value = 0.35
    dark = principled("PKC_BananaTip", "#5A3A1A", 0.0, 0.7)
    o.data.materials.append(dark)
    for p in o.data.polygons:
        if p.center.x < -0.262 or p.center.x > 0.262:
            p.material_index = 1
    return o


def wrench(name, col):
    """A big open-ended spanner, 0.9 m, along local +Z."""
    bm = bmesh.new()

    def box(sx, sy, sz, x, z, rot=0.0):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x, 0, z)) @ Matrix.Rotation(rot, 4, "Y")
                              @ Matrix.Diagonal((sx, sy, sz, 1)))
    box(0.085, 0.045, 0.62, 0, 0.31)
    box(0.20, 0.055, 0.10, 0, 0.64)
    box(0.07, 0.055, 0.20, -0.085, 0.76, 0.20); box(0.07, 0.055, 0.20, 0.085, 0.76, -0.20)
    box(0.15, 0.055, 0.12, 0, 0.0)
    return mesh_object(name, bm, principled("PKC_Wrench", "#D8DCE8", 0.6, 0.35), CLASS_INDEX["signs"], col)


def tyre(name, col, white=False):
    """A tyre-wall tyre lying flat (axis Z), radius 0.36."""
    bm = bmesh.new()
    torus(bm, 0.25, 0.115, seg=18, sides=8, axis="Y")
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    m = principled("PKC_TyreRed" if white else "PKC_Tyre", "#CE2C38" if white else "#1A1A22", 0.0, 0.8)
    return mesh_object(name, bm, m, CLASS_INDEX["signs"], col)


def loose_wheel(name, col, pid):
    """A copy of kart `pid`'s rear wheel, painted by the same palette; it rolls about its local X."""
    src = bpy.data.objects[f"KART.{pid}.wheel_RL"]
    o = src.copy(); o.name = name; o.parent = None
    o.matrix_parent_inverse = Matrix.Identity(4)
    col.objects.link(o)
    o.rotation_mode = "XYZ"; o.pass_index = src.pass_index
    return o


# ------------------------------------------------------------------------------- race 1, part 1
def kart_part(name, col, pid, part):
    """A copy of one part of kart `pid` (its body, a wheel ...), free to fly off; same palette as the kart."""
    src = bpy.data.objects[f"KART.{pid}.{part}"]
    o = src.copy(); o.name = name; o.parent = None
    o.matrix_parent_inverse = Matrix.Identity(4)
    col.objects.link(o)
    o.rotation_mode = "XYZ"; o.pass_index = src.pass_index
    return o


def _cube(bm, size, loc, rot=(0, 0, 0)):
    from mathutils import Euler
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4()
                          @ Matrix.Diagonal((*size, 1)))


def _cone(bm, r1, r2, depth, loc, rot=(0, 0, 0), seg=16):
    from mathutils import Euler
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth,
                          matrix=Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4())


def arm_link(name, col, length, width=0.10):
    """One link of the mechanical arm: a yellow beam along local +Z with a dark joint at its foot."""
    bm = bmesh.new()
    _cube(bm, (width, width, length), (0, 0, length / 2))
    n = len(bm.faces)
    _cone(bm, width * 0.95, width * 0.95, width * 1.9, (0, 0, 0), (0, math.pi / 2, 0), 12)
    o = mesh_object(name, bm, principled("PKC_ArmYellow", "#FFC21E", 0.1, 0.45), CLASS_INDEX["signs"], col)
    o.data.materials.append(principled("PKC_ArmJoint", "#3A3E5C", 0.5, 0.4))
    for p in o.data.polygons[n:]:
        p.material_index = 1
    return o


def arm_claw(name, col):
    """Two hooked fingers, opening along local +Z."""
    bm = bmesh.new()
    _cube(bm, (0.30, 0.12, 0.08), (0, 0, 0.02))
    for sx in (-1, 1):
        _cube(bm, (0.06, 0.12, 0.26), (0.17 * sx, 0, 0.16), (0, 0.25 * sx, 0))
        _cube(bm, (0.06, 0.12, 0.16), (0.16 * sx, 0, 0.33), (0, -0.7 * sx, 0))
    return mesh_object(name, bm, principled("PKC_Claw", "#E0333C", 0.2, 0.4), CLASS_INDEX["signs"], col)


def anvil(name, col):
    """A cartoon anvil, 1.7 m long, standing on local z = 0."""
    bm = bmesh.new()
    _cube(bm, (1.00, 0.72, 0.20), (0, 0, 0.10)); _cube(bm, (0.50, 0.46, 0.40), (0, 0, 0.38))
    _cube(bm, (1.20, 0.66, 0.36), (0, 0, 0.74))
    _cone(bm, 0.24, 0.03, 0.62, (0.90, 0, 0.78), (0, math.pi / 2, 0), 14)
    return mesh_object(name, bm, principled("PKC_Anvil", "#5A6088", 0.55, 0.38), CLASS_INDEX["signs"], col)


def disc(name, col):
    """A flat black disc: the shadow of something falling."""
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=28, radius=1.0)
    return mesh_object(name, bm, principled("PKC_Shade", "#05060F", 0.0, 1.0), CLASS_INDEX["signs"], col)


def giant_tyre(name, col, R=2.7):
    """A monster-truck tyre rolling about its local X axis; origin at its centre."""
    bm = bmesh.new()
    prof = [(0.52, -0.30), (0.60, -0.38), (0.86, -0.40), (0.97, -0.33), (1.0, -0.15), (1.0, 0.15), (0.97, 0.33),
            (0.86, 0.40), (0.60, 0.38), (0.52, 0.30)]
    seg = 40; rings = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        rings.append([bm.verts.new((x * R, r * R * math.cos(a), r * R * math.sin(a))) for r, x in prof])
    for k in range(seg):
        r0, r1 = rings[k], rings[(k + 1) % seg]
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    for k in range(20):                                             # tread blocks
        a = 2 * math.pi * (k + 0.5) / 20
        for sx, da in ((-0.19, 0.0), (0.19, math.pi / 20)):
            _cube(bm, (0.30 * R, 0.20 * R, 0.10 * R), (sx * R, R * math.cos(a + da), R * math.sin(a + da)), (a + da - math.pi / 2, 0, 0))
    n = len(bm.faces)
    _cone(bm, 0.53 * R, 0.53 * R, 0.34 * R, (0, 0, 0), (0, math.pi / 2, 0), 24)       # rim
    n2 = len(bm.faces)
    for sx in (-1, 1):
        _cone(bm, 0.15 * R, 0.10 * R, 0.16 * R, (sx * 0.22 * R, 0, 0), (0, math.pi / 2 * sx, 0), 12)
        for k in range(5):
            a = 2 * math.pi * k / 5
            _cube(bm, (0.05 * R, 0.09 * R, 0.36 * R), (sx * 0.19 * R, 0.32 * R * math.sin(a), 0.32 * R * math.cos(a)), (-a, 0, 0))
    o = mesh_object(name, bm, principled("PKC_BigTyre", "#4A4660", 0.0, 0.85), CLASS_INDEX["signs"], col)
    o.data.materials.append(principled("PKC_BigRim", "#C2283A", 0.2, 0.45)); o.data.materials.append(principled("PKC_BigHub", "#FFD93B", 0.1, 0.4))
    for i, p in enumerate(o.data.polygons):
        p.material_index = 0 if i < n else 1 if i < n2 else 2
    return o


def ramp(name, col):
    """A stunt ramp, 3 m wide, rising along local +Y from the ground to 1.35 m in 4.2 m, striped."""
    bm = bmesh.new(); N = 7
    for k in range(N):
        y0, y1 = 4.2 * k / N, 4.2 * (k + 1) / N
        z0, z1 = 1.35 * (k / N) ** 1.6, 1.35 * ((k + 1) / N) ** 1.6
        v = [bm.verts.new(p) for p in ((-1.5, y0, z0), (1.5, y0, z0), (1.5, y1, z1), (-1.5, y1, z1),
                                       (-1.5, y0, -0.2), (1.5, y0, -0.2), (1.5, y1, -0.2), (-1.5, y1, -0.2))]
        for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7), (0, 4, 5, 1)):
            bm.faces.new([v[i] for i in f])
    o = mesh_object(name, bm, principled("PKC_RampA", "#FFD93B", 0.0, 0.5), CLASS_INDEX["signs"], col)
    o.data.materials.append(principled("PKC_RampB", "#CE2C38", 0.0, 0.5))
    for i, p in enumerate(o.data.polygons):
        p.material_index = (i // 6) % 2
    return o


def ufo(name, col):
    """A flying saucer, 5 m across: steel disc, cyan dome, a ring of yellow lights. Origin at its belly."""
    bm = bmesh.new()
    _cone(bm, 0.9, 2.5, 0.45, (0, 0, 0.22), seg=28); _cone(bm, 2.5, 1.1, 0.50, (0, 0, 0.69), seg=28)
    n = len(bm.faces)
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=1.05, matrix=Matrix.Translation((0, 0, 0.95)) @ Matrix.Diagonal((1, 1, 0.85, 1)))
    n2 = len(bm.faces)
    for k in range(12):
        a = 2 * math.pi * k / 12
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.17, matrix=Matrix.Translation((2.42 * math.cos(a), 2.42 * math.sin(a), 0.45)))
    o = mesh_object(name, bm, principled("PKC_UfoSteel", "#8A8FC0", 0.4, 0.35), CLASS_INDEX["signs"], col)
    glass = principled("PKC_UfoDome", "#10D2DA", 0.0, 0.15); lamp = principled("PKC_UfoLamp", "#FFD93B", 0.0, 0.4)
    for m, c, e in ((glass, (0.0, 0.9, 1.0, 1), 0.7), (lamp, (1.0, 0.7, 0.1, 1), 3.0)):
        i = m.node_tree.nodes["Principled BSDF"].inputs; i["Emission Color"].default_value = c; i["Emission Strength"].default_value = e
        o.data.materials.append(m)
    for i, p in enumerate(o.data.polygons):
        p.material_index = 0 if i < n else 1 if i < n2 else 2
    return o


def _loft(bm, rings, close0=True, close1=True):
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    m = len(vs[0]); faces = []
    for a, b in zip(vs, vs[1:]):
        for k in range(m):
            faces.append(bm.faces.new((a[k], a[(k + 1) % m], b[(k + 1) % m], b[k])))
    if close0:
        faces.append(bm.faces.new(vs[0][::-1]))
    if close1:
        faces.append(bm.faces.new(vs[-1]))
    return faces


def shark(name, col):
    """A great white, 5.4 m, nose along local +Y, mouth wide open. Origin mid-body. The jaws are two half shells
    around a red mouth, so a kart fits between the teeth."""
    bm = bmesh.new(); m = 16; mats = []

    def ring(y, w, h, z=0.0, a0=0.0, a1=2 * math.pi, closed=True):
        return [Vector((w * math.cos(a0 + (a1 - a0) * k / (m if closed else m - 1)), y,
                        z + h * math.sin(a0 + (a1 - a0) * k / (m if closed else m - 1)))) for k in range(m)]

    def add(faces, mat):
        mats.extend([mat] * len(faces))
    body = [(-2.7, .06, .10, .12), (-2.2, .16, .22, .08), (-1.4, .46, .52, .02), (-.5, .78, .82, 0), (.4, .92, .95, 0), (1.0, .95, .98, 0)]
    f = _loft(bm, [ring(y, w, h, z) for y, w, h, z in body], True, False); mats.extend([-1] * len(f))      # -1: grey above, white below
    # jaws: half shells hinged at y = 1.0, opened by ~32 degrees each
    for sgn, mat in ((1, 0), (-1, 1)):
        rings_o, rings_i = [], []
        for y, w, h in ((1.0, .95, .98), (1.6, .92, .80), (2.2, .76, .55), (2.7, .42, .26)):
            lift = sgn * (y - 1.0) * 0.62
            a0, a1 = (0, math.pi) if sgn > 0 else (math.pi, 2 * math.pi)
            rings_o.append(ring(y, w, h, lift, a0, a1, False)); rings_i.append(ring(y - 0.02, w * .88, h * .72, lift, a0, a1, False))
        for rr, mt in ((rings_o, mat), (rings_i, 2)):
            vs = [[bm.verts.new(p) for p in r] for r in rr]
            for a, b in zip(vs, vs[1:]):
                for k in range(m - 1):
                    bm.faces.new((a[k], a[k + 1], b[k + 1], b[k])); mats.append(mt)
            bm.faces.new(vs[-1]); mats.append(mt)
        for y, w in ((1.45, .90), (1.75, .86), (2.05, .77), (2.35, .62)):                    # teeth
            for sx in (-1, 1):
                n0 = len(bm.faces)
                _cone(bm, 0.085, 0.0, 0.26, (sx * w * .95, y, sgn * (y - 1.0) * 0.62 - sgn * 0.10), (math.pi if sgn > 0 else 0, 0, 0), 5)
                bm.faces.ensure_lookup_table(); mats.extend([3] * (len(bm.faces) - n0))
        for sx in (-.27, 0, .27):
            n0 = len(bm.faces)
            _cone(bm, 0.085, 0.0, 0.26, (sx, 2.68, sgn * 1.68 * 0.62 - sgn * 0.10), (math.pi if sgn > 0 else 0, 0, 0), 5)
            bm.faces.ensure_lookup_table(); mats.extend([3] * (len(bm.faces) - n0))
    add(_loft(bm, [[Vector((.86 * math.cos(2 * math.pi * k / m), 0.98, .88 * math.sin(2 * math.pi * k / m))) for k in range(m)],
                   [Vector((.3 * math.cos(2 * math.pi * k / m), 0.4, .3 * math.sin(2 * math.pi * k / m))) for k in range(m)]], False, True), 2)   # throat

    def fin(pts, th=0.05):
        a = [bm.verts.new(Vector(p) + Vector((th, 0, 0))) for p in pts]; b = [bm.verts.new(Vector(p) - Vector((th, 0, 0))) for p in pts]
        k = len(pts); ff = [bm.faces.new(a), bm.faces.new(b[::-1])]
        for i in range(k):
            ff.append(bm.faces.new((a[i], b[i], b[(i + 1) % k], a[(i + 1) % k])))
        add(ff, 0)
    fin([(0, .45, .85), (0, -.45, 1.85), (0, -.62, 1.75), (0, -.55, .75)])                  # dorsal
    fin([(0, -2.3, .15), (0, -3.15, 1.15), (0, -2.95, .25), (0, -3.05, -.75)])                # tail
    for sx in (-1, 1):                                                                       # pectorals
        a = [Vector((sx * .75, .4, -.35)), Vector((sx * 1.75, -.35, -.75)), Vector((sx * 1.60, -.60, -.75)), Vector((sx * .72, -.35, -.35))]
        vs = [bm.verts.new(p) for p in a] + [bm.verts.new(p + Vector((0, 0, .07))) for p in a]
        add([bm.faces.new([vs[i] for i in q]) for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))], 0)
        n0 = len(bm.faces)
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.10, matrix=Matrix.Translation((sx * .80, 1.45, .72)))
        bm.faces.ensure_lookup_table(); mats.extend([4] * (len(bm.faces) - n0))
    bm.faces.ensure_lookup_table()
    centres = [f.calc_center_median().z for f in bm.faces]
    o = mesh_object(name, bm, principled("PKC_SharkGrey", "#6A78B0", 0.0, 0.5), CLASS_INDEX["signs"], col)
    for nm, hx in (("PKC_SharkWhite", "#EDEBF2"), ("PKC_SharkMouth", "#A81E34"), ("PKC_SharkTooth", "#FFFFFF"), ("PKC_SharkEye", "#05060F")):
        o.data.materials.append(principled(nm, hx, 0.0, 0.5))
    for i, p in enumerate(o.data.polygons):
        mt = mats[i] if i < len(mats) else 0
        p.material_index = (0 if centres[i] > -0.12 else 1) if mt < 0 else mt
    return o


def fin(name, col):
    """Only the dorsal fin, for a shark that swims under the gravel."""
    bm = bmesh.new()
    pts = [(0, .55, -.1), (0, -.40, 1.0), (0, -.58, .92), (0, -.50, -.1)]
    a = [bm.verts.new(Vector(p) + Vector((.05, 0, 0))) for p in pts]; b = [bm.verts.new(Vector(p) - Vector((.05, 0, 0))) for p in pts]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(4):
        bm.faces.new((a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]))
    return mesh_object(name, bm, principled("PKC_SharkGrey", "#6A78B0", 0.0, 0.5), CLASS_INDEX["signs"], col)


# ------------------------------------------------------------------------------- race 1, part 2
def _painted(name, parts, col, index="signs"):
    """parts: [(material, fn(bm))] -> one object with a material per part."""
    bm = bmesh.new(); n = []; mats = []
    for m, fn in parts:
        fn(bm); mats.append(m); n.append(len(bm.faces))
    o = mesh_object(name, bm, mats[0], CLASS_INDEX[index], col)
    for m in mats[1:]:
        o.data.materials.append(m)
    k = 0
    for i, p in enumerate(o.data.polygons):
        while i >= n[k]:
            k += 1
        p.material_index = k
    return o


def _glow(name, hexstr, strength):
    m = principled(name, hexstr, 0.0, 0.5); i = m.node_tree.nodes["Principled BSDF"].inputs
    i["Emission Color"].default_value = i["Base Color"].default_value; i["Emission Strength"].default_value = strength
    return m


FALL_POSES = 8                  # one loop of the flailing


def _bend(a, b, towards, l1, l2):
    """Elbow or knee: the joint between a and b for bones l1 and l2, bent towards a direction."""
    d = b - a; D = np.linalg.norm(d); d /= D; D = min(D, (l1 + l2) * 0.999); x = (D * D + l1 * l1 - l2 * l2) / (2 * D)
    p = towards - d * (towards @ d)
    return a + d * x + p / np.linalg.norm(p) * math.sqrt(max(l1 * l1 - x * x, 0.0))


def friend_joints(pose):
    """Joints of the friend, sizes of a grown driver: thigh and shin 0.40, upper arm 0.29, forearm 0.26, hips to neck 0.47.
    "fall0".."fall7": head +Z, chest +Y, origin at the belly; arms windmill, legs pedal, knees only bend backwards.
    "cling": in the coordinates of a kart. Belly on the bodywork, head towards the driver, hands on the sides of the
    fairing, hips folded over the nose, knees on either side of it, feet braced on the front bumper."""
    v = lambda *p: np.array(p, float)                                      # noqa: E731
    if pose == "cling":
        def side(s):
            sh, ha, th, fo = v(.165 * s, .855, .655), v(.225 * s, .44, .45), v(.085 * s, 1.265, .785), v(.185 * s, 1.09, .275)
            return dict(sh=sh, el=_bend(sh, ha, v(1.0 * s, 0, -.5), .29, .26), ha=ha, th=th, kn=_bend(th, fo, v(.30 * s, -1, -.1), .40, .40), fo=fo, toe=v(.1 * s, -1, -.35))
        return dict(hip=v(0, 1.26, .80), neck=v(0, .81, .70), head=v(0, .665, .775), face=v(0, -.92, .25), L=side(-1), R=side(1))
    a = 2 * np.pi * int(pose[4:]) / FALL_POSES

    def side(s):
        q = a + (0 if s > 0 else np.pi)                                      # left and right half a turn apart
        up, fwd = .62 + .30 * np.cos(q), .30 + .42 * np.sin(q)
        d = v(.72 * s, fwd, up); d /= np.linalg.norm(d); sh = v(.165 * s, .0, .30); el = sh + .29 * d
        e = v(.18 * s, fwd * .6 + .35, up + .45); e /= np.linalg.norm(e)
        flex = .55 + .50 * np.sin(q + np.pi); knee = .75 + .45 * np.cos(q)    # hip flexion; the knee folds the shin back from the thigh
        t = v(.30 * s, np.sin(flex), -np.cos(flex)); t /= np.linalg.norm(t); th = v(.085 * s, 0, -.19); kn = th + .40 * t
        c = v(.12 * s, np.sin(flex - knee), -np.cos(flex - knee)); c /= np.linalg.norm(c)
        return dict(sh=sh, el=el, ha=el + .26 * e, th=th, kn=kn, fo=kn + .40 * c, toe=v(0, np.cos(flex - knee), np.sin(flex - knee) - .5))
    return dict(hip=v(0, 0, -.16), neck=v(0, .01, .31), head=v(0, .035, .50), face=v(0, 1, 0), L=side(-1), R=side(1))


def friend(name, col, pose):
    """A driver without a kart, cyan suit, built like the drivers of the karts. Poses: friend_joints()."""
    from pkc_render.kart_template import _blob, _limb
    suit, dark = principled("PKC_FriendSuit", "#10D2DA", 0.0, 0.6), principled("PKC_FriendDark", "#1E1C3A", 0.0, 0.6)
    shell, visor = principled("PKC_FriendHelmet", "#F4F4FF", 0.0, 0.25), principled("PKC_FriendVisor", "#101028", 0.2, 0.15)
    band = principled("PKC_FriendBand", "#E04AAA", 0.0, 0.5)
    J = friend_joints(pose); hip, neck = Vector(J["hip"]), Vector(J["neck"]); spine = (neck - hip).normalized(); tilt = math.atan2(-spine.y, spine.z)
    back = Vector((0, 0, 1)) if pose == "cling" else Vector((0, -1, 0))

    def body(bm):
        _blob(bm, hip.lerp(neck, 0.66), (0.185, 0.125, 0.205), tilt_x=tilt); _blob(bm, hip.lerp(neck, 0.30), (0.145, 0.112, 0.17), tilt_x=tilt)
        _blob(bm, hip, (0.158, 0.120, 0.125), tilt_x=tilt); _limb(bm, neck, Vector(J["head"]), 0.058)
        for k in "LR":
            j = {a: Vector(b) for a, b in J[k].items()}
            _blob(bm, j["sh"], (0.068, 0.068, 0.066)); _limb(bm, j["sh"], j["el"], 0.050); _limb(bm, j["el"], j["ha"], 0.042)
            _limb(bm, j["th"], j["kn"], 0.074); _limb(bm, j["kn"], j["fo"], 0.055)
            _blob(bm, j["th"] - spine * 0.035 + back * 0.026, (0.082, 0.084, 0.090))

    def ends(bm):
        for k in "LR":
            _blob(bm, Vector(J[k]["ha"]), (0.050,) * 3, segs=8, rings=6)
            f, d = Vector(J[k]["fo"]), Vector(J[k]["toe"]).normalized(); _limb(bm, f - d * 0.03, f + d * 0.13, 0.050)

    def belt(bm):
        c = hip.lerp(neck, 0.24); _blob(bm, c, (0.156, 0.122, 0.030), tilt_x=tilt)
    face = Vector(J["face"]).normalized()
    return _painted(name, [(suit, body), (dark, ends), (band, belt), (shell, lambda bm: _blob(bm, J["head"], (0.132, 0.145, 0.135), segs=16, rings=10)),
                           (visor, lambda bm: _blob(bm, Vector(J["head"]) + face * 0.075, (0.108, 0.072, 0.055), tilt_x=math.asin(face.z)))], col)


def _checks(bm, w, h, nx, nz, odd, place):
    for i in range(nx):
        for k in range(nz):
            if (i + k) % 2 == odd:
                x0, z0 = -w / 2 + w * i / nx, h * k / nz
                bm.faces.new([bm.verts.new(place(x, z)) for x, z in ((x0, z0), (x0 + w / nx, z0), (x0 + w / nx, z0 + h / nz), (x0, z0 + h / nz))])


def finish(name, col, half=5.7):
    """The finish line: a chequered strip on the tarmac that begins at local y = 0, and a chequered gantry over it."""
    ink, white, red = principled("PKC_FlagInk", "#0B1030", 0.0, 0.7), principled("PKC_FlagWhite", "#FFFFFF", 0.0, 0.7), principled("PKC_FlagRed", "#CE2C38", 0.0, 0.6)

    def flags(odd):
        def fn(bm):
            _checks(bm, 2 * half - 0.8, 1.2, 26, 3, odd, lambda x, z: Vector((x, z, 0.022)))
            for y in (-0.02, 0.42):
                _checks(bm, 2 * half, 1.05, 24, 3, odd, lambda x, z, y=y: Vector((x, y, 4.35 + z)))
        return fn

    def frame(bm):
        for sx in (-1, 1):
            _cube(bm, (0.36, 0.36, 5.4), (sx * half, 0.2, 2.7))
        _cube(bm, (2 * half, 0.36, 0.14), (0, 0.2, 4.27)); _cube(bm, (2 * half, 0.36, 0.14), (0, 0.2, 5.48))
    return _painted(name, [(ink, flags(0)), (white, flags(1)), (red, frame)], col)


def _ring(bm, R, r, M, seg=40, sides=8):
    old = set(bm.verts); torus(bm, R, r, seg=seg, sides=sides, axis="Y")          # not verts[n:]: freed slots are reused, the order is not the age
    bmesh.ops.transform(bm, matrix=M, verts=[v for v in bm.verts if v not in old])


def piston(name, col, what):
    """The golden piston of the website's museum (same shape), 0.9 m tall: "gold", "dark" or "orbit"."""
    tilt = Matrix.Translation((0, 0, 0.50)) @ Matrix.Rotation(-0.14, 4, "Y")

    def cyl(bm, r1, r2, h, z, M=Matrix.Identity(4)):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=30, radius1=r1, radius2=r2, depth=h, matrix=M @ Matrix.Translation((0, 0, z)))

    def gold(bm):
        cyl(bm, .20, .16, .05, .025); _ring(bm, .085, .042, Matrix.Translation((0, 0, .15)), 24, 10); _cube(bm, (.085, .06, .30), (0, 0, .37))
        for h, z in ((.16, .08), (.03, .195), (.03, .245), (.07, .315)):
            cyl(bm, .20, .20, h, z, tilt)

    def dark(bm):
        _cube(bm, (.035, .075, .24), (0, 0, .37))
        for z in (.17, .22, .27):
            cyl(bm, .188, .188, .02, z, tilt)
        bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.045, radius2=.045, depth=.41, matrix=tilt @ Matrix.Translation((0, 0, .08)) @ Matrix.Rotation(math.pi / 2, 4, "X"))

    def orbit(bm):
        _ring(bm, .34, .017, Matrix.Translation((0, 0, .45)) @ Matrix.Rotation(.28, 4, "Y") @ Matrix.Rotation(1.25 - math.pi / 2, 4, "X"), 48, 8)
    if what == "gold":
        return _painted(name, [(principled("PKC_PistonGold", "#F0B52E", 0.55, 0.28), gold)], col, "prize")
    return _painted(name, [(principled("PKC_PistonDark", "#2A2A5A", 0.3, 0.4), dark) if what == "dark" else (_glow("PKC_PistonOrbit", "#10F0F0", 0.35), orbit)], col)


def museum(name, col):
    """The hall of the website: columns, neon, a red carpet, a round window, and a show case in the middle whose top is
    at z = 1.25. Seen from local -Y, where it is open; the plaque (1.9 x 0.46 m, centre z = 0.80) faces that way."""
    P = lambda n, h, r=0.7: principled("PKC_Mus" + n, h, 0.0, r)          # noqa: E731

    def slabs(*boxes):
        return lambda bm: [_cube(bm, s, c) for s, c in boxes]
    xs, ys = (-1, 1), (-5.0, -1.5, 2.0, 5.5, 9.0)
    wall = slabs(((9.4, .3, 6.2), (0, 10.2, 3.0)), ((9.4, 19.0, .2), (0, .8, 6.0)), *[((.3, 19.0, 6.2), (sx * 4.6, .8, 3.0)) for sx in xs])
    cols = slabs(*[((.55, .55, 6.0), (sx * 4.2, y, 3.0)) for sx in xs for y in ys], *[((8.4, .4, .4), (0, y, 5.7)) for y in ys])
    trim = slabs(*[((.75, .75, .25), (sx * 4.2, y, z)) for sx in xs for y in ys for z in (.12, 4.9)])
    neon = slabs(*[((.07, 12.6, .07), (sx * 4.40, 3.9, z)) for sx in xs for z in (4.55,)])
    carpet = slabs(((2.6, 19.0, .03), (0, .8, .005)))
    glow = slabs(*[((.05, 1.5, 2.6), (sx * 4.43, y, 2.7)) for sx in xs for y in (.25, 3.75, 7.25)])
    base = slabs(((2.1, 1.5, 1.05), (0, 0, .62))); lips = slabs(((2.3, 1.7, .14), (0, 0, .07)), ((2.3, 1.7, .12), (0, 0, 1.19)))
    case = slabs(*[((.045, .045, 1.95), (sx * 1.0, sy * .70, 2.22)) for sx in xs for sy in xs], ((2.1, 1.5, .10), (0, 0, 3.24)))
    lamp = slabs(((1.7, 1.1, .03), (0, 0, 3.17)))

    def window(bm):
        _cone(bm, 1.55, 1.55, .06, (0, 10.0, 3.1), (math.pi / 2, 0, 0), 36)

    def rim(bm):
        _ring(bm, 1.62, .10, Matrix.Translation((0, 9.95, 3.1)))
    return _painted(name, [(P("Wall", "#505090"), wall), (P("Column", "#7070B0"), cols), (P("Trim", "#951C34"), trim), (_glow("PKC_MusNeon", "#10F0F0", 0.8), neon),
                           (P("Carpet", "#951C34"), carpet), (_glow("PKC_MusLight", "#FFA03A", 0.55), glow), (P("Base", "#2A2A5A"), base), (P("Lip", "#CE2C38"), lips),
                           (P("Case", "#B4B4E4", 0.3), case), (_glow("PKC_MusLamp", "#FFF4DC", 1.6), lamp), (_glow("PKC_MusWindow", "#FFC466", 0.6), window),
                           (_glow("PKC_MusNeon", "#10F0F0", 0.8), rim), (P("Floor", "#3C3C74", 0.25), slabs(((9.4, 19.0, .1), (0, .8, -.06))))], col)


def plaque(name, col):
    """The gold plate of the show case, upright, facing -Y; origin at its centre."""
    bm = bmesh.new(); _cube(bm, (1.9, .04, .46), (0, 0, 0))
    return mesh_object(name, bm, _glow("PKC_Plaque", "#FFD93B", 0.25), CLASS_INDEX["prize"], col)


def pad(name, col, w=1.75, l=2.6, b=0.13, hexstr="#10F0F0"):
    """A luminous frame on the tarmac: a free box of the grid. Long side along local Y."""
    def frame(bm):
        for sx in (-1, 1):
            _cube(bm, (b, l, 0.03), (sx * (w - b) / 2, 0, 0.02)); _cube(bm, (w - 2 * b, b, 0.03), (0, sx * (l - b) / 2, 0.02))
    return _painted(name, [(_glow("PKC_Pad" + hexstr[1:], hexstr, 0.85), frame)], col, "fx")


def underglow(name, col, hexstr="#10F0F0"):
    """Neon tubes under a kart's floor; the light on the tarmac comes from the plan's `beam_light`."""
    def tubes(bm):
        for sx in (-1, 1):
            _cube(bm, (0.09, 1.15, 0.05), (sx * 0.52, 0, 0.045))
        for sy in (-1, 1):
            _cube(bm, (0.80, 0.09, 0.05), (0, sy * 0.74, 0.045))
    return _painted(name, [(_glow("PKC_Neon" + hexstr[1:], hexstr, 0.32), tubes)], col, "fx")


BUILDERS = {"pad": pad, "underglow": underglow, "banana": banana, "wrench": wrench, "tyre": tyre, "wheel": loose_wheel, "part": kart_part, "link": arm_link,
            "claw": arm_claw, "anvil": anvil, "disc": disc, "giant_tyre": giant_tyre, "ramp": ramp, "ufo": ufo,
            "shark": shark, "fin": fin, "friend": friend, "finish": finish, "piston": piston, "museum": museum, "plaque": plaque}


def build(spec, col):
    """spec: {object name: (builder, *args)} -> objects, hidden until a plan shows them."""
    from pkc_render import brain_prop, dev_props, duel_props, fan_props, game_props, jungle_props, plot_props, race_props, robot_props, xmas_props
    builders = {**BUILDERS, **xmas_props.BUILDERS, **fan_props.BUILDERS, **game_props.BUILDERS, **robot_props.BUILDERS, **jungle_props.BUILDERS, **dev_props.BUILDERS, **brain_prop.BUILDERS, **plot_props.BUILDERS, **duel_props.BUILDERS, **race_props.BUILDERS}; out = {}
    for name, (kind, *args) in spec.items():
        o = builders[kind](name, col, *args)
        o.hide_render = True
        out[name] = o
    return out
