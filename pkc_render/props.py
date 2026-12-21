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


BUILDERS = {"banana": banana, "wrench": wrench, "tyre": tyre, "wheel": loose_wheel}


def build(spec, col):
    """spec: {object name: (builder, *args)} -> objects, hidden until a plan shows them."""
    out = {}
    for name, (kind, *args) in spec.items():
        o = BUILDERS[kind](name, col, *args)
        o.hide_render = True
        out[name] = o
    return out
