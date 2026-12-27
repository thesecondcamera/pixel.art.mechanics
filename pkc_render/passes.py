"""Render passes + per-frame metadata for the pixel-art post-process (pkc_look.pixelart).

Per frame we write three files next to each other:
    <base>.png    beauty, display sRGB (AgX)               -> colour source
    <base>.exr    multilayer: Depth, Object Index, Material Index, Glossy Direct (32-bit float)
    <base>.json   camera frame directions, sun direction, pass-index maps (classes, kart colours)

Index conventions (object pass_index):
    0            sky / unassigned
    10..27       circuit surface classes (CLASS_INDEX)
    1000 + pid   every part of the kart of participant `pid`
Material pass_index 1 marks the username decal slots (never dithered); 2..6 shiny kart parts (glints).
"""
from __future__ import annotations
import json
import os

import bpy
from mathutils import Matrix, Vector

KART_BASE = 1000
CLASS_INDEX = {
    "road": 10, "markings": 11, "kerb": 12, "pitlane": 13, "oval": 14, "gravel": 15, "grass": 16,
    "vegetation": 17, "barrier": 18, "stands": 19, "crowd": 20, "buildings": 21, "pitboxes": 22,
    "vehicles": 23, "signs": 24, "lights": 25, "backdrop": 26, "misc": 27,
    # storyboard / trailer props (not circuit collections)
    "prize": 900, "fx": 901, "void": 902,
}
DECAL_MATERIAL_INDEX = 1
# material pass_index for kart parts that may carry specular glints (shiny); everything else stays 0
KART_MATERIAL_INDEX = {"PKC_Decal": 1, "PKC_KartPaint": 2, "PKC_DriverHelmet": 3, "PKC_KartVisor": 4,
                       "PKC_KartSilver": 5, "PKC_KartRim": 6}


def setup_passes(scene):
    vl = scene.view_layers[0]
    vl.use_pass_z = True
    vl.use_pass_object_index = True
    vl.use_pass_material_index = True
    vl.use_pass_glossy_direct = True
    for cls, idx in CLASS_INDEX.items():
        col = bpy.data.collections.get(f"circuit_{cls}") if idx < 900 else None
        if col:
            for o in col.all_objects:
                o.pass_index = idx


def tag_kart(root):
    """Give every part of a kart the kart's pass index; mark its decal materials."""
    idx = KART_BASE + int(root["pkc_participant_id"])
    root.pass_index = idx
    for o in root.children_recursive:
        if o.name.endswith(".star"):              # gold on any kart: it keeps the colours of the prizes
            o.pass_index = CLASS_INDEX["prize"]; continue
        o.pass_index = idx
        for slot in getattr(o, "material_slots", []):
            m = slot.material
            if m is None:
                continue
            for prefix, mi in KART_MATERIAL_INDEX.items():
                if m.name.startswith(prefix):
                    m.pass_index = mi
                    break
    return idx


def _ground(root):
    loc, rot, _ = bpy.data.objects[f"{root.name}.chassis"].matrix_world.decompose()
    return Matrix.LocRotScale(loc, rot, None).inverted()


def frame_meta(scene, cam, sun, kart_roots=(), look_overrides=None):
    """Camera frame corner directions (world), sun direction, index maps."""
    scene.view_layers[0].update()
    R = cam.matrix_world.to_3x3()
    corners = [Vector(v) for v in cam.data.view_frame(scene=scene)]
    dirs = {}
    for v in corners:   # classify by sign in camera space (x right, y up)
        key = ("t" if v.y > 0 else "b") + ("r" if v.x > 0 else "l")
        dirs[key] = list((R @ v).normalized())
    to_sun = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    return {
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "camera": {"location": list(cam.matrix_world.translation), "lens": cam.data.lens, "frame_dirs": dirs},
        "sun": {"to_sun": list(to_sun), "energy": sun.data.energy},
        "class_index": {str(v): k for k, v in CLASS_INDEX.items()},
        "karts": {str(KART_BASE + int(r["pkc_participant_id"])): r["pkc_color_key"] for r in kart_roots},
        # world -> kart, for the light under the karts of the garage
        "kart_ground": {str(KART_BASE + int(r["pkc_participant_id"])): [list(v) for v in _ground(r)] for r in kart_roots},
        "usernames": {str(KART_BASE + int(r["pkc_participant_id"])): r["pkc_username"] for r in kart_roots},
        "frame": scene.frame_current,
        **({"look_overrides": look_overrides} if look_overrides else {}),
    }


def render_with_passes(scene, base, meta):
    """Render the current frame and write <base>.png / .exr / .json."""
    os.makedirs(os.path.dirname(base), exist_ok=True)
    bpy.ops.render.render(scene=scene.name)
    img = bpy.data.images["Render Result"]
    st = scene.render.image_settings
    st.media_type = "IMAGE"; st.file_format = "PNG"; st.color_mode = "RGB"; st.color_depth = "8"
    img.save_render(base + ".png", scene=scene)
    st.media_type = "MULTI_LAYER_IMAGE"; st.color_depth = "32"
    try:
        st.exr_codec = "ZIP"
    except Exception:
        pass
    img.save_render(base + ".exr", scene=scene)
    st.media_type = "IMAGE"; st.file_format = "PNG"; st.color_depth = "8"
    with open(base + ".json", "w") as f:
        json.dump(meta, f, indent=1)
