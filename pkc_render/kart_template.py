"""Build the master kart template from the supplied modular_go-kart.glb (CC BY 4.0, Jungle Jim).

Output: data/blend/kart_template.blend (collection KART_MASTER) + data/blend/kart_template.json (dimensions).

What it does to the supplied model (geometry is kept as is, only re-organised):
  * bakes the glTF node transforms, turns the kart so forward = +Y, puts the origin on the ground
    midway between the axles;
  * joins the 18 non-moving parts into one body mesh with role materials:
    paint (colour from the object property pkc_color), dark metal, silver, black;
  * keeps the 4 wheels and the steering wheel as separate objects with pivots at their centres
    (wheels spin about X, front wheels steer about Z, steering wheel turns about its column);
  * assigns two decal regions with their own planar UV map "DecalUV":
      - wing top (primary: name readable from behind / above),
      - rear panel (secondary: name readable from directly behind, low angles);
    their materials are per-kart (object-linked slots) and get the username image;
  * adds an optional low-poly driver (suit + helmet in the kart colour) — the kart ships without one;
  * adds mount points: tag_anchor (floating name tag), cam_onboard, cam_nose, cam_wheel_RL.

Run:  .venv/bin/python -I pkc_render/kart_template.py
"""
from __future__ import annotations
import json
import math
import os
import sys

import bpy  # noqa: E402  (must precede bmesh in the PyPI bpy build)
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

KART_GLB = os.path.join(ROOT, "assets_raw/kart/modular_go-kart.glb")
OUT_BLEND = os.path.join(ROOT, "data/blend/kart_template.blend")
OUT_JSON = os.path.join(ROOT, "data/blend/kart_template.json")

# node-name prefix -> role (first match wins; order matters: "root.0.1_" before "root.0.10_" is fine
# because the trailing underscore disambiguates)
ROLE_PREFIX = [
    ("root.0.0_", "paint"), ("root.0.1_", "paint"), ("root.0.2_", "wing"), ("root.0.3_", "rear_panel"),
    ("root.6_", "paint"), ("root.7_", "paint"),
    ("Steering_Wheel", "steer"),
    ("root.0.4_", "dark"), ("root.0.5_", "dark"), ("root.0.7_", "dark"), ("root.0.8_", "dark"),
    ("root.0.9_", "dark"), ("root.0.10_", "dark"), ("root.0.11_", "dark"),
    ("root.0.6_", "silver"), ("Cylinder.001", "silver"), ("Cylinder.002", "silver"), ("root.9_", "silver"),
    ("root.1_", "seat"),
    # after the 180 deg turn: +X is the kart's right
    ("root.2_", "wheel_RL"), ("root.3_", "wheel_RR"), ("root.4_", "wheel_FL"), ("root.5_", "wheel_FR"),
]
BODY_ROLES = {"paint", "wing", "rear_panel", "dark", "silver", "seat"}
WHEELS = ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR")


def role_of(name: str) -> str:
    for p, r in ROLE_PREFIX:
        if name.startswith(p):
            return r
    raise KeyError(f"unmapped kart part {name}")


# ----------------------------------------------------------------------------------------- materials
def _nodes(mat):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf


def _attr(nt, name, loc):
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = name
    a.location = loc
    return a


def _mix_rgb(nt, fac, a, b, loc=(0, 0)):
    """Colour mix that works across Blender versions (ShaderNodeMix, RGBA)."""
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.location = loc
    sock = {s.identifier: s for s in m.inputs}
    outs = {s.identifier: s for s in m.outputs}
    for src, dst in ((fac, sock["Factor_Float"]), (a, sock["A_Color"]), (b, sock["B_Color"])):
        if isinstance(src, bpy.types.NodeSocket):
            nt.links.new(src, dst)
        else:
            dst.default_value = src
    return outs["Result_Color"]


def _math(nt, op, a, b=None, c=None, loc=(0, 0)):
    m = nt.nodes.new("ShaderNodeMath"); m.operation = op; m.location = loc
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, m.inputs[i])
        else:
            m.inputs[i].default_value = v
    return m.outputs[0]


def _set(bsdf, **kw):
    names = {"base": "Base Color", "metallic": "Metallic", "rough": "Roughness", "coat": "Coat Weight",
             "coat_rough": "Coat Roughness", "spec": "Specular IOR Level"}
    for k, v in kw.items():
        bsdf.inputs[names[k]].default_value = (*v, 1.0) if k == "base" else v


def mat_paint():
    m = bpy.data.materials.new("PKC_KartPaint")
    nt, b = _nodes(m)
    col = _attr(nt, "pkc_color", (-400, 100)); met = _attr(nt, "pkc_metallic", (-400, -150))
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(met.outputs["Fac"], b.inputs["Metallic"])
    # metallic paints a bit rougher so they read as brushed gold/silver rather than mirrors
    nt.links.new(_math(nt, "MULTIPLY_ADD", met.outputs["Fac"], 0.06, 0.24, loc=(-100, -150)), b.inputs["Roughness"])
    _set(b, coat=0.55, coat_rough=0.04)
    return m


def mat_flat(name, base, metallic=0.0, rough=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    nt, b = _nodes(m)
    _set(b, base=base, metallic=metallic, rough=rough, coat=coat)
    return m


def mat_rim():
    """Wheel hub: 5 spokes from object-space angle so rotation reads on screen. Object property
    pkc_spin_blur (0..1) fades the spokes into a flat grey for high speeds (avoids wagon-wheel strobing)."""
    m = bpy.data.materials.new("PKC_KartRim")
    nt, b = _nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1000, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-820, 0)
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ang = _math(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"], loc=(-640, 0))
    c5 = _math(nt, "COSINE", _math(nt, "MULTIPLY", ang, 5.0, loc=(-480, 0)), loc=(-320, 0))
    spoke = _math(nt, "GREATER_THAN", c5, -0.15, loc=(-160, 0))
    blur = _attr(nt, "pkc_spin_blur", (-480, -250))
    keep = _math(nt, "SUBTRACT", 1.0, blur.outputs["Fac"], loc=(-320, -250))
    fac = _math(nt, "MULTIPLY_ADD", blur.outputs["Fac"], 0.62, _math(nt, "MULTIPLY", spoke, keep, loc=(0, -100)), loc=(120, -150))
    col = _mix_rgb(nt, fac, (0.025, 0.025, 0.03, 1), (0.62, 0.64, 0.68, 1), loc=(150, 150))
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(fac, b.inputs["Metallic"])
    _set(b, rough=0.3)
    return m


def mat_suit():
    """Dark race suit; kart colour on a centre stripe (back/chest) and the shoulder caps."""
    m = bpy.data.materials.new("PKC_DriverSuit")
    nt, b = _nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1100, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-920, 0)
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ax = _math(nt, "ABSOLUTE", sep.outputs["X"], loc=(-760, 100))
    stripe = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", ax, 0.03, loc=(-600, 150)),
                   _math(nt, "GREATER_THAN", sep.outputs["Z"], 0.36, loc=(-600, 50)), loc=(-440, 100))
    shoulder = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", sep.outputs["Z"], 0.65, loc=(-600, -100)),
                     _math(nt, "GREATER_THAN", ax, 0.13, loc=(-600, -200)), loc=(-440, -150))
    fac = _math(nt, "MAXIMUM", stripe, shoulder, loc=(-280, 0))
    col = _attr(nt, "pkc_color", (-280, 250))
    nt.links.new(_mix_rgb(nt, fac, (0.022, 0.024, 0.04, 1), col.outputs["Color"], loc=(-60, 100)), b.inputs["Base Color"])
    _set(b, rough=0.72)
    return m


def mat_helmet():
    """Helmet shell in the kart colour, white centre stripe over the top, dark lower rim."""
    m = bpy.data.materials.new("PKC_DriverHelmet")
    nt, b = _nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-1100, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-920, 0)
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    stripe = _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", sep.outputs["X"], loc=(-760, 150)), 0.022, loc=(-600, 150)),
                   _math(nt, "GREATER_THAN", sep.outputs["Z"], 0.09, loc=(-600, 50)), loc=(-440, 100))
    rim = _math(nt, "LESS_THAN", sep.outputs["Z"], 0.035, loc=(-600, -150))
    col = _attr(nt, "pkc_color", (-440, 300))
    c1 = _mix_rgb(nt, stripe, col.outputs["Color"], (0.9, 0.9, 0.88, 1), loc=(-250, 200))
    nt.links.new(_mix_rgb(nt, rim, c1, (0.02, 0.02, 0.025, 1), loc=(-60, 100)), b.inputs["Base Color"])
    _set(b, rough=0.22, coat=0.8, coat_rough=0.03)
    return m


def mat_decal_template(region):
    """Per-kart decal material. The factory copies this and swaps the image. Letters are mixed over the
    kart paint (same object property), so no transparency / z-fighting is involved."""
    m = bpy.data.materials.new(f"PKC_Decal_TEMPLATE_{region}")
    nt, b = _nodes(m)
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "DecalUV"; uv.location = (-900, 300)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.name = "PKC_DECAL_IMAGE"; tex.location = (-650, 300)
    tex.interpolation = "Closest"; tex.extension = "CLIP"
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    col = _attr(nt, "pkc_color", (-650, 0)); met = _attr(nt, "pkc_metallic", (-650, -250))
    nt.links.new(_mix_rgb(nt, tex.outputs["Alpha"], col.outputs["Color"], tex.outputs["Color"], loc=(-200, 200)),
                 b.inputs["Base Color"])
    inv = _math(nt, "SUBTRACT", 1.0, tex.outputs["Alpha"], loc=(-350, -200))
    nt.links.new(_math(nt, "MULTIPLY", met.outputs["Fac"], inv, loc=(-150, -200)), b.inputs["Metallic"])
    _set(b, rough=0.3, coat=0.55, coat_rough=0.04)
    return m


# ---------------------------------------------------------------------------------------- geometry
def import_parts():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=KART_GLB)
    turn = Matrix.Rotation(math.pi, 4, "Z")
    parts = {}
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(turn @ o.matrix_world)
        o.parent = None
        o.matrix_basis = Matrix.Identity(4)
        r = role_of(o.name)
        o.name = f"kpart.{r}.{o.name.split('_gameasset')[0]}"
        parts.setdefault(r, []).append(o)
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o)
    # origin on the ground midway between the axles
    yf = _centre(parts["wheel_FL"][0]).y; yr = _centre(parts["wheel_RL"][0]).y
    shift = Matrix.Translation((0.0, -(yf + yr) / 2, 0.0))
    for objs in parts.values():
        for o in objs:
            o.data.transform(shift)
    return parts, -(yf + yr) / 2


def _bounds(o):
    xs = [v.co for v in o.data.vertices]
    return Vector([min(v[i] for v in xs) for i in range(3)]), Vector([max(v[i] for v in xs) for i in range(3)])


def _centre(o):
    a, b = _bounds(o)
    return (a + b) / 2


def set_origin(o, point: Vector, rot: Matrix | None = None):
    """Move the object origin to `point` (and optionally orient its local axes by rot, a 3x3)."""
    m = Matrix.Translation(point) @ (rot.to_4x4() if rot else Matrix.Identity(4))
    o.data.transform(m.inverted())
    o.matrix_basis = m


def decal_region(o, region):
    """Assign the decal slot + planar DecalUV on the qualifying faces. Returns surface size (w, h) in m."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.normal_update()
    uvl = bm.loops.layers.uv.get("DecalUV") or bm.loops.layers.uv.new("DecalUV")
    if region == "wing":
        sel = [f for f in bm.faces if f.normal.z > 0.7 and abs(f.calc_center_median().x) < 0.40]
        ax_u, ax_v = 0, 1          # u along +X (kart right), v along +Y (forward = "up" seen from behind)
    else:
        sel = [f for f in bm.faces if f.normal.y < -0.9]
        ax_u, ax_v = 0, 2          # u along +X, v along +Z
    # keep only the dominant plane (largest connected height band) so brackets/lips are excluded
    key = 2 if region == "wing" else 1
    lv = sorted(f.calc_center_median()[key] for f in sel)
    med = lv[len(lv) // 2]
    tol = 0.03 if region == "wing" else 0.02
    sel = [f for f in sel if abs(f.calc_center_median()[key] - med) < tol]
    vs = {v for f in sel for v in f.verts}
    u0 = min(v.co[ax_u] for v in vs); u1 = max(v.co[ax_u] for v in vs)
    v0 = min(v.co[ax_v] for v in vs); v1 = max(v.co[ax_v] for v in vs)
    slot = len(o.data.materials)
    o.data.materials.append(bpy.data.materials[f"PKC_Decal_TEMPLATE_{region}"])
    area = 0.0
    for f in sel:
        f.material_index = slot
        area += f.calc_area()
        for lp in f.loops:
            lp[uvl].uv = ((lp.vert.co[ax_u] - u0) / (u1 - u0), (lp.vert.co[ax_v] - v0) / (v1 - v0))
    bm.to_mesh(o.data); bm.free()
    w, h = u1 - u0, v1 - v0
    print(f"  decal {region}: {len(sel)} faces, {w:.3f} x {h:.3f} m, fill {area / (w * h):.2f}, "
          f"plane at {'z' if key == 2 else 'y'}={med:.3f}")
    return w, h


def join(objs, name):
    keep = objs[0]
    with bpy.context.temp_override(active_object=keep, selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    keep.name = name; keep.data.name = name
    return keep


# ------------------------------------------------------------------------------------------- driver
def _limb(bm, p0, p1, r, segs=10):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r * 0.92, depth=d.length,
                          matrix=Matrix.Translation((p0 + p1) / 2) @ rot)
    for p in (p0, p1):
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=6, radius=r, matrix=Matrix.Translation(p))


def _blob(bm, c, radii, tilt_x=0.0, segs=14, rings=9):
    m = Matrix.Translation(c) @ Matrix.Rotation(tilt_x, 4, "X") @ Matrix.Diagonal((*radii, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=m)


def _mesh_from(name, builders):
    """builders: list of (material, fn(bm)) -> one mesh with a slot per material."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for i, (mat, fn) in enumerate(builders):
        before = set(bm.faces)
        fn(bm)
        for f in bm.faces:
            if f not in before:
                f.material_index = i
                f.smooth = True
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def build_driver(y0, mats):
    """Seated driver in kart coordinates (y0 = shift so numbers below are relative to the old origin)."""
    def P(x, y, z):
        return (x, y + y0, z)

    def suit(bm):
        _blob(bm, P(0, -0.43, 0.47), (0.205, 0.145, 0.25), tilt_x=math.radians(14))         # torso
        _blob(bm, P(0, -0.48, 0.715), (0.105, 0.095, 0.055))                                 # collar
        _limb(bm, P(0, -0.47, 0.70), P(0, -0.48, 0.80), 0.06)                                # neck
        for s in (-1, 1):
            _blob(bm, P(0.16 * s, -0.47, 0.645), (0.062, 0.066, 0.058))                      # shoulders
        for s in (-1, 1):
            _limb(bm, P(0.20 * s, -0.47, 0.64), P(0.25 * s, -0.16, 0.50), 0.047)             # upper arm
            _limb(bm, P(0.25 * s, -0.16, 0.50), P(0.15 * s, 0.17, 0.57), 0.041)              # forearm
            _limb(bm, P(0.10 * s, -0.33, 0.27), P(0.14 * s, 0.12, 0.38), 0.065)              # thigh
            _limb(bm, P(0.14 * s, 0.12, 0.38), P(0.11 * s, 0.58, 0.24), 0.052)               # shin
        _blob(bm, P(0, -0.33, 0.26), (0.17, 0.14, 0.09))                                      # hips

    def gloves(bm):
        for s in (-1, 1):
            _blob(bm, P(0.15 * s, 0.18, 0.575), (0.045, 0.05, 0.045), segs=8, rings=6)
            _blob(bm, P(0.11 * s, 0.64, 0.24), (0.05, 0.1, 0.055), segs=8, rings=6)           # shoes

    body = _mesh_from("kart_driver", [(mats["suit"], suit), (mats["black"], gloves)])

    def shell(bm):
        _blob(bm, (0, 0, 0.10), (0.13, 0.145, 0.13), segs=16, rings=10)

    def visor(bm):
        _blob(bm, (0, 0.105, 0.105), (0.108, 0.05, 0.052), segs=14, rings=8)

    helmet = _mesh_from("kart_helmet", [(mats["helmet"], shell), (mats["visor"], visor)])
    helmet.location = P(0, -0.48, 0.78)     # pivot at the neck: lean in corners = rotate about Y
    return body, helmet


# ------------------------------------------------------------------------------------------- main
def main():
    parts, y_shift = import_parts()
    mats = {
        "paint": mat_paint(),
        "dark": mat_flat("PKC_KartDarkMetal", (0.03, 0.03, 0.034), metallic=0.7, rough=0.42),
        "silver": mat_flat("PKC_KartSilver", (0.62, 0.64, 0.67), metallic=1.0, rough=0.28),
        "black": mat_flat("PKC_KartBlack", (0.018, 0.018, 0.02), rough=0.62),
        "tyre": mat_flat("PKC_KartTyre", (0.016, 0.016, 0.018), rough=0.78),
        "rim": mat_rim(),
        "visor": mat_flat("PKC_KartVisor", (0.01, 0.012, 0.03), metallic=0.6, rough=0.06, coat=1.0),
        "suit": mat_suit(),
        "helmet": mat_helmet(),
    }
    mat_decal_template("wing"); mat_decal_template("rear")
    role_mat = {"paint": "paint", "wing": "paint", "rear_panel": "paint", "dark": "dark", "silver": "silver",
                "seat": "black", "steer": "black"}
    for r, objs in parts.items():
        for o in objs:
            o.data.materials.clear()
            o.data.materials.append(mats["tyre" if r.startswith("wheel") else role_mat[r]])
            if "DecalUV" not in o.data.uv_layers:
                o.data.uv_layers.new(name="DecalUV")

    print("decal regions:")
    wing_wh = decal_region(parts["wing"][0], "wing")
    rear_wh = decal_region(parts["rear_panel"][0], "rear")

    body = join([o for r in BODY_ROLES for o in parts[r]], "kart_body")
    for p in body.data.polygons:
        p.use_smooth = True

    # wheels: pivot at the hub centre, axle = X; hub faces get the rim material
    info = {"wheels": {}}
    for w in WHEELS:
        o = parts[w][0]; o.name = o.data.name = f"kart_{w}"
        c = _centre(o)
        set_origin(o, c)
        R = max((v.co.y ** 2 + v.co.z ** 2) ** 0.5 for v in o.data.vertices)
        o.data.materials.append(mats["rim"])
        for p in o.data.polygons:
            ce = p.center
            if (ce.y ** 2 + ce.z ** 2) ** 0.5 < 0.62 * R and abs(p.normal.x) > 0.5:
                p.material_index = 1
            p.use_smooth = True
        o["pkc_radius"] = R
        info["wheels"][w] = {"centre": [round(x, 4) for x in c], "radius": round(R, 4)}

    # steering wheel: pivot at its centre, local Z = column axis (smallest-variance direction)
    st = parts["steer"][0]; st.name = st.data.name = "kart_steer"
    import numpy as np
    pts = np.array([v.co[:] for v in st.data.vertices])
    c = pts.mean(0); evals, evecs = np.linalg.eigh(np.cov((pts - c).T))
    n = Vector(evecs[:, 0]);
    if n.y < 0:
        n = -n                                   # column axis points forward/up, toward the nose
    rot = n.to_track_quat("Z", "Y").to_matrix()
    set_origin(st, Vector(c), rot)
    # keep the column tilt in the delta rotation so rotation_euler.z alone turns the wheel
    st.delta_rotation_euler = st.rotation_euler.copy(); st.rotation_euler = (0.0, 0.0, 0.0)
    info["steer_axis"] = [round(x, 3) for x in n]

    # driver (optional component; the factory can omit it)
    # driver coordinates are authored in the turned-but-not-centred frame, so apply the same shift
    driver, helmet = build_driver(y_shift, mats)

    # mount points
    def empty(name, loc, size=0.15):
        e = bpy.data.objects.new(name, None); e.empty_display_size = size; e.location = loc
        bpy.context.scene.collection.objects.link(e)
        return e
    empty("kart_tag_anchor", (0, -0.2, 1.08))                         # just above the helmet
    empty("kart_cam_onboard", (0, -0.48 + y_shift - 0.40, 1.22))      # behind + above the helmet
    empty("kart_cam_nose", (0, 1.05, 0.38))                           # on the nose, looking back
    empty("kart_cam_wheel_RL", (-0.95, -0.35, 0.24))                  # outside the rear-left wheel

    # collection
    col = bpy.data.collections.new("KART_MASTER")
    bpy.context.scene.collection.children.link(col)
    for o in list(bpy.context.scene.collection.objects):
        bpy.context.scene.collection.objects.unlink(o); col.objects.link(o)
        o["pkc_kart_part"] = o.name.replace("kart_", "")
    # template preview colour
    for o in col.objects:
        if o.type == "MESH":
            o["pkc_color"] = (0.80, 0.08, 0.09); o["pkc_metallic"] = 0.0
        if o.name.startswith("kart_wheel"):
            o["pkc_spin_blur"] = 0.0
    # drop the imported materials and their 46 x 2048^2 textures
    for m in list(bpy.data.materials):
        if not m.name.startswith("PKC_"):
            bpy.data.materials.remove(m)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im)

    a, b = _bounds(body)
    tris = {}
    for o in col.objects:
        if o.type == "MESH":
            o.data.calc_loop_triangles(); tris[o.name] = len(o.data.loop_triangles)
    info.update({
        "length": round(b.y - a.y, 3), "width": round(max(b.x, 0.615) * 2, 3), "body_height": round(b.z, 3),
        "wheelbase": round(info["wheels"]["wheel_FL"]["centre"][1] - info["wheels"]["wheel_RL"]["centre"][1], 4),
        "decal_wing_m": [round(x, 4) for x in wing_wh], "decal_wing_aspect": round(wing_wh[0] / wing_wh[1], 3),
        "decal_rear_m": [round(x, 4) for x in rear_wh], "decal_rear_aspect": round(rear_wh[0] / rear_wh[1], 3),
        "triangles": tris, "triangles_total": sum(tris.values()), "y_shift": round(y_shift, 4),
        # positive rotation about the steering column (local Z, pointing to the nose) looks clockwise to
        # the driver, so a left turn (front wheels +Z) turns the steering wheel by a negative angle
        "steer_sign": -1,
        "parts": sorted(o.name for o in col.objects),
        "source": "modular_go-kart.glb, 'Modular Go-kart' by Jungle Jim, CC BY 4.0",
    })
    body.data["pkc_decal_wing_aspect"] = info["decal_wing_aspect"]
    body.data["pkc_decal_rear_aspect"] = info["decal_rear_aspect"]
    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0      # no .blend1 backups
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    with open(OUT_JSON, "w") as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
