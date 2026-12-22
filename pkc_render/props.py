"""Props of the formation-lap reel: banana, wrench, loose wheel, tyre. Built once per Stage, posed per frame
from plan.props["objects"][name] = (m, 8) x, y, z, rx, ry, rz (rad, XYZ Euler), scale, visible.

Each prop carries the pass index of a palette group that has its colours (pkc_render.passes.CLASS_INDEX):
the pixel-art step maps every surface to a palette, so a yellow prop needs a palette with yellows.
"""
from __future__ import annotations
import math

import bmesh
import bpy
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


BUILDERS = {"banana": banana, "wrench": wrench, "tyre": tyre, "wheel": loose_wheel, "part": kart_part, "link": arm_link,
            "claw": arm_claw, "anvil": anvil, "disc": disc, "giant_tyre": giant_tyre, "ramp": ramp, "ufo": ufo,
            "shark": shark, "fin": fin}


def build(spec, col):
    """spec: {object name: (builder, *args)} -> objects, hidden until a plan shows them."""
    out = {}
    for name, (kind, *args) in spec.items():
        o = BUILDERS[kind](name, col, *args)
        o.hide_render = True
        out[name] = o
    return out
