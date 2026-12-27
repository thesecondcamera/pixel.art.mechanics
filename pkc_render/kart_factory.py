"""Personalised karts from the master template: participant id + username + colour -> a rigged kart.

Rig (all parts share mesh data with the master, so 40+ karts cost little memory):
    KART.<id>                 root empty: position on track + heading (yaw), custom props = identity
      KART.<id>.chassis       empty: roll / pitch / bounce (karts have no suspension: small values)
        .body                 paint (pkc_color), wing-top + rear-panel username decals
        .wheel_FL/FR          spin about local X, steer about local Z   (rotation_euler = (spin, 0, steer))
        .wheel_RL/RR          spin about local X
        .steer                steering wheel, turns about local Z (sign: template json steer_sign)
        .driver / .helmet     optional low-poly driver; helmet leans about local Y
        .cam_onboard/.cam_nose/.cam_wheel_RL   camera mount points
      KART.<id>.tag_anchor    floating name-tag anchor (projected in the 2D graphics layer)
"""
from __future__ import annotations
import hashlib
import json
import math
import os

import bpy
from mathutils import Matrix, Quaternion
import yaml

from pkc_look import garage
from pkc_render.decal_text import render_decal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "data/blend/kart_template.blend")
TEMPLATE_JSON = os.path.join(ROOT, "data/blend/kart_template.json")
PALETTE = os.path.join(ROOT, "config/palette.yaml")
DECAL_DIR = os.path.join(ROOT, "cache/decals")

_palette = None
_template_info = None
DECAL_VERSION = 3          # bump when decal_text layout/look changes (cache key)


def palette():
    global _palette
    if _palette is None:
        with open(PALETTE) as f:
            _palette = yaml.safe_load(f)["kart_colors"]
    return {**_palette, **garage.ENTRIES}


def template_info():
    global _template_info
    if _template_info is None:
        with open(TEMPLATE_JSON) as f:
            _template_info = json.load(f)
    return _template_info


def srgb_to_linear(hexstr: str):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def load_master(scene) -> bpy.types.Collection:
    col = bpy.data.collections.get("KART_MASTER")
    if col is None:
        with bpy.data.libraries.load(TEMPLATE, link=False) as (src, dst):
            dst.collections = ["KART_MASTER"]
        col = dst.collections[0]
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    col.hide_render = True                             # masters never render, in any scene
    for vl in scene.view_layers:                       # ... and stay out of the depsgraph where possible
        root_lc = vl.layer_collection
        lc = root_lc.children.get(col.name) if root_lc is not None else None
        if lc is not None:
            lc.exclude = True
    return col


def _collection(scene, name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    return col


def decal_material(pid: str, username: str, region: str, aspect: float, outline_px: int = 1, gold: bool = False) -> bpy.types.Material:
    """One material + image per kart and region. Images are cached on disk by content hash."""
    os.makedirs(DECAL_DIR, exist_ok=True)
    key = hashlib.sha1(f"{username}|{region}|{aspect:.3f}|v{DECAL_VERSION}{'' if outline_px == 1 else f'|o{outline_px}'}{'|gold' if gold else ''}".encode()).hexdigest()[:10]
    path = os.path.join(DECAL_DIR, f"{pid}_{region}_{key}.png")
    if not os.path.exists(path):
        render_decal(username, aspect, outline_px=outline_px, ink=(255, 200, 40) if gold else (255, 255, 255)).save(path)
    img = bpy.data.images.load(path, check_existing=True)
    img.alpha_mode = "STRAIGHT"
    img.colorspace_settings.name = "sRGB"
    mat = bpy.data.materials[f"PKC_Decal_TEMPLATE_{region}"].copy()
    mat.name = f"PKC_Decal.{pid}.{region}"
    mat.node_tree.nodes["PKC_DECAL_IMAGE"].image = img
    return mat


def make_kart(scene, participant_id, username: str, color_key: str, number: int | None = None,
              collection: str = "KARTS", driver: bool = True) -> bpy.types.Object:
    pid = str(participant_id)
    master = load_master(scene)
    col = _collection(scene, collection)
    pal = palette()[color_key]
    lin = srgb_to_linear(pal["hex"]); met = float(pal.get("metallic", 0.0))
    info = template_info()

    root = bpy.data.objects.new(f"KART.{pid}", None)
    root.empty_display_type = "ARROWS"; root.empty_display_size = 0.6
    root["pkc_participant_id"] = pid; root["pkc_username"] = username
    root["pkc_color_key"] = color_key; root["pkc_number"] = number or 0
    col.objects.link(root)
    chassis = bpy.data.objects.new(f"KART.{pid}.chassis", None)
    chassis.empty_display_size = 0.3; chassis.parent = root
    col.objects.link(chassis)

    parts = {}
    for m in master.objects:
        part = m["pkc_kart_part"]
        if not driver and part in ("driver", "helmet"):
            continue
        o = m.copy()                                   # linked duplicate: mesh data shared
        o.name = f"KART.{pid}.{part}"
        col.objects.link(o)
        o.parent = root if part == "tag_anchor" else chassis
        o.matrix_parent_inverse = Matrix.Identity(4)
        if o.type == "MESH":
            o["pkc_color"] = lin; o["pkc_metallic"] = met
        parts[part] = o

    body = parts["body"]; look = pal.get("look"); busy = look and (look["line"], look["shape"]) != ("none", "none")
    for region, aspect in (("wing", info["decal_wing_aspect"]), ("rear", info["decal_rear_aspect"])):
        idx = next(i for i, m in enumerate(body.data.materials) if m and m.name.startswith(f"PKC_Decal_TEMPLATE_{region}"))
        slot = body.material_slots[idx]
        slot.link = "OBJECT"
        slot.material = decal_material(pid, username, region, aspect, 2 if busy else 1, bool(pal.get("gold")))
    for w in ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"):
        parts[w].rotation_mode = "XYZ"               # R = Rz(steer) . Rx(spin)
    if look:                                  # painted in the website's garage
        from pkc_render.garage_paint import paint
        paint(root, pal["look"])
        if look.get("star"):
            from pkc_render.dev_props import wear_star
            wear_star(root, look["star"])
    return root


def chevron_livery(root, line_hex: str, helmet_hex: str | None = None):
    """The website's "chevron" lines on one kart: the same mask as `lineMask` in the site's src/kart.js, whose axes are
    (x, up, back) = Blender's (x, z, shift - y)."""
    pid = root.name; body = bpy.data.objects[f"{pid}.body"]
    slot = next(s for s in body.material_slots if s.material and s.material.name.startswith("PKC_KartPaint"))
    m = slot.material.copy(); m.name = f"PKC_KartPaint.{pid}"; slot.link = "OBJECT"; slot.material = m
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); src = b.inputs["Base Color"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord"); p = nt.nodes.new("ShaderNodeSeparateXYZ"); n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], p.inputs[0]); nt.links.new(tc.outputs["Normal"], n.inputs[0])

    def f(op, a, b_=0.0, c=0.0):
        k = nt.nodes.new("ShaderNodeMath"); k.operation = op
        for i, v in enumerate((a, b_, c)):
            if isinstance(v, (int, float)):
                k.inputs[i].default_value = v
            else:
                nt.links.new(v, k.inputs[i])
        return k.outputs[0]
    x, y, z = p.outputs; back = f("SUBTRACT", 0.0, y)
    side = f("GREATER_THAN", f("ABSOLUTE", n.outputs[0]), 0.62); face = f("GREATER_THAN", f("ABSOLUTE", n.outputs[1]), 0.75)
    pick = lambda w, a, b_: f("ADD", f("MULTIPLY", w, a), f("MULTIPLY", f("SUBTRACT", 1.0, w), b_))          # noqa: E731
    u = f("ABSOLUTE", pick(side, z, x)); v = pick(side, back, pick(face, z, back))
    k = f("FRACT", f("ADD", f("MULTIPLY", f("SUBTRACT", v, f("MULTIPLY", u, 1.1)), 3.6), 40.0))
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(f("LESS_THAN", k, 0.40), mix.inputs["Factor"]); cols = [i for i in mix.inputs if i.type == "RGBA"]
    nt.links.new(src, cols[0]); cols[1].default_value = (*srgb_to_linear(line_hex), 1.0)
    nt.links.new(next(o for o in mix.outputs if o.type == "RGBA"), b.inputs["Base Color"])
    if helmet_hex:
        bpy.data.objects[f"{pid}.helmet"]["pkc_color"] = srgb_to_linear(helmet_hex)


def round_steering_wheel(root, radius: float = 0.150, tube: float = 0.017):
    """A round wheel in place of the model's, whose two loose grips read as horns when no hands are on them. For a kart
    without a driver. Same pivot, column and turning (local Z = column, towards the nose)."""
    pid = root.name; st = bpy.data.objects[f"{pid}.steer"]
    paint = next(s.material for s in bpy.data.objects[f"{pid}.body"].material_slots if s.material and s.material.name.startswith("PKC_KartPaint"))
    me = bpy.data.meshes.new(f"{pid}.round_wheel"); V, F, mat = [], [], []; n, k = 32, 8

    def ring(r, t, m):
        o = len(V)
        for i in range(n):
            a = 2 * math.pi * i / n
            V.extend(((r + t * math.cos(2 * math.pi * j / k)) * math.cos(a), (r + t * math.cos(2 * math.pi * j / k)) * math.sin(a), t * math.sin(2 * math.pi * j / k)) for j in range(k))
        for i in range(n):
            for j in range(k):
                F.append((o + i * k + j, o + (i + 1) % n * k + j, o + (i + 1) % n * k + (j + 1) % k, o + i * k + (j + 1) % k)); mat.append(m)

    def box(x0, x1, y0, y1, z0, z1, a, m):
        o = len(V); c, s = math.cos(a), math.sin(a)
        V.extend((x * c - y * s, x * s + y * c, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
        F.extend(tuple(o + q for q in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))); mat.extend([m] * 6)
    ring(radius, tube, 0)
    for a in (0.0, math.pi, -math.pi / 2):                       # left, right, down
        box(0.0, radius, -0.014, 0.014, -0.007, 0.007, a, 0)
    box(-0.036, 0.036, -0.036, 0.036, -0.014, 0.012, math.pi / 4, 1); box(-0.018, 0.018, -0.018, 0.018, 0.0, 0.07, 0.0, 0)      # hub, column
    me.from_pydata(V, [], F); me.materials.append(st.data.materials[0]); me.materials.append(paint); me.polygons.foreach_set("material_index", mat); me.update()
    st.data = me


def place(root, location, yaw: float, pitch: float = 0.0, roll: float = 0.0):
    """yaw: radians about Z, 0 = kart facing +Y. pitch/roll go on the chassis."""
    root.location = location
    root.rotation_euler = (0.0, 0.0, yaw)
    ch = bpy.data.objects[f"{root.name}.chassis"]
    ch.rotation_euler = (pitch, roll, 0.0)


def yaw_from_heading(hx: float, hy: float) -> float:
    """Kart forward is +Y; Rz(yaw) maps +Y to (-sin yaw, cos yaw)."""
    return math.atan2(-hx, hy)


def pose_wheels(root, distance: float, steer: float = 0.0):
    """distance: metres rolled (forward > 0) -> each wheel turns by -distance / its radius about X
    (a forward-rolling wheel turns negatively about +X when the kart faces +Y).
    steer: front-wheel angle in radians, > 0 = left. The steering wheel turns ~6x the road-wheel angle
    about the steering column (template json steer_axis), starting from the tilt it has in the template: setting
    the turn alone loses that tilt, and the wheel lies flat and swings across the column."""
    pid = root.name
    for w in ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"):
        o = bpy.data.objects.get(f"{pid}.{w}")
        if o is None:
            continue
        o.rotation_euler = (-distance / o["pkc_radius"], 0.0, steer if w.startswith("wheel_F") else 0.0)
    st = bpy.data.objects.get(f"{pid}.steer")
    if st is not None:                                 # turns about its (tilted) steering column
        info = template_info()
        if "pkc_rest" not in st:
            st["pkc_rest"] = list(st.rotation_quaternion)
        st.rotation_mode = "QUATERNION"
        st.rotation_quaternion = Quaternion(info["steer_axis"], info["steer_sign"] * steer * 6.0) @ Quaternion(st["pkc_rest"])
