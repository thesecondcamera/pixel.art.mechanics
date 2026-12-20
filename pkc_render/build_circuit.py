"""Build the circuit scene in Blender from the supplied GLB.

- import GLB, split the single mesh by material, group objects into collections by class
- delete game-editor helper cubes
- enable alpha cut-outs on whitelisted / transparent materials
- swap every real-brand texture for the generated original artwork
- save data/blend/circuit.blend
Run: .venv/bin/python pkc_render/build_circuit.py
"""
import os, sys, json, time
import bpy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_assets.monza_classes import classify, ALPHA_CUTOUT_PREFIXES, DELETE_CLASSES

GLB_PATH = os.path.join(ROOT, "assets_raw/monza/source/monza.glb")
SIGNAGE = os.path.join(ROOT, "assets/generated/signage")
OUT = os.path.join(ROOT, "data/blend/circuit.blend")


def log(*a):
    print("[build_circuit]", *a, flush=True)


def base_image_node(mat):
    if not mat or not mat.use_nodes:
        return None, None
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return None, None
    link = next((l for l in mat.node_tree.links if l.to_node == bsdf and l.to_socket.name == "Base Color"), None)
    node = link.from_node if link else None
    while node is not None and node.type != "TEX_IMAGE":      # walk back through mix/multiply nodes
        nxt = next((l.from_node for l in mat.node_tree.links if l.to_node == node), None)
        node = nxt
    return node, bsdf


def enable_cutout(mat, img_node, bsdf):
    nt = mat.node_tree
    for l in list(nt.links):
        if l.to_node == bsdf and l.to_socket.name == "Alpha":
            nt.links.remove(l)
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    gt.location = (img_node.location.x + 250, img_node.location.y - 250)
    nt.links.new(img_node.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs[0], bsdf.inputs["Alpha"])
    mat.surface_render_method = "DITHERED"
    mat.use_backface_culling = False


GRASS_RAMP = [(0.0, (0.035, 0.085, 0.025)), (0.45, (0.10, 0.20, 0.045)), (0.8, (0.22, 0.34, 0.08)), (1.0, (0.40, 0.48, 0.14))]


def fix_grass(mat):
    """Source grass uses a grey detail map as base colour (the game multiplied it with a green layer that the
    glTF export lost). Drive a controlled green ramp from the detail map's luminance instead."""
    nt = mat.node_tree
    img_node, bsdf = base_image_node(mat)
    if img_node is None:
        return False
    bw = nt.nodes.new("ShaderNodeRGBToBW"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    els[0].position, els[0].color = GRASS_RAMP[0][0], (*GRASS_RAMP[0][1], 1)
    for pos, col in GRASS_RAMP[1:]:
        e = els.new(pos); e.color = (*col, 1)
    nt.links.new(img_node.outputs["Color"], bw.inputs["Color"])
    nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    return True


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    src = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert len(src) == 1, f"expected 1 mesh, got {len(src)}"
    obj = src[0]
    log(f"imported in {time.time() - t0:.1f}s: {obj.name}, {len(obj.data.polygons)} faces, {len(obj.material_slots)} materials")

    # --- split by material
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    log(f"split into {len(parts)} objects in {time.time() - t0:.1f}s")

    # --- collections by class
    root = bpy.data.collections.new("CIRCUIT"); bpy.context.scene.collection.children.link(root)
    cols, stats, deleted = {}, {}, 0
    for o in parts:
        mat = o.material_slots[0].material if o.material_slots else None
        mname = mat.name if mat else "none"
        cls = classify(mname)
        if cls in DELETE_CLASSES:
            bpy.data.objects.remove(o, do_unlink=True); deleted += 1; continue
        o.name = f"{cls}.{mname}"
        if cls not in cols:
            cols[cls] = bpy.data.collections.new(f"circuit_{cls}"); root.children.link(cols[cls])
        for c in list(o.users_collection):
            c.objects.unlink(o)
        cols[cls].objects.link(o)
        o["pkc_class"] = cls
        stats[cls] = stats.get(cls, 0) + 1
    for o in [o for o in bpy.context.scene.objects if o.type == "EMPTY" and not o.children]:
        bpy.data.objects.remove(o, do_unlink=True)
    log("classes:", json.dumps(dict(sorted(stats.items()))), f"deleted helpers: {deleted}")

    # --- texture swap
    manifest = json.load(open(os.path.join(SIGNAGE, "manifest.json")))
    swapped = 0
    new_imgs = {}
    for mat in bpy.data.materials:
        img_node, bsdf = base_image_node(mat)
        if img_node is None or img_node.image is None:
            continue
        key = os.path.splitext(img_node.image.name)[0]
        if key in manifest:
            if key not in new_imgs:
                im = bpy.data.images.load(os.path.join(SIGNAGE, f"{key}.png"), check_existing=True)
                im.name = f"pkc_sign.{key}"; new_imgs[key] = im
            img_node.image = new_imgs[key]; swapped += 1
            mat["pkc_replaced"] = True
    log(f"swapped {swapped} material textures ({len(new_imgs)} images)")

    # --- alpha cut-outs (whitelist + any replaced image that carries transparency)
    cut = 0
    for mat in bpy.data.materials:
        img_node, bsdf = base_image_node(mat)
        if img_node is None or img_node.image is None:
            continue
        key = os.path.splitext(img_node.image.name)[0].replace("pkc_sign.", "")
        replaced_with_alpha = mat.get("pkc_replaced") and img_node.image.channels == 4 and key in manifest
        if mat.name.startswith(ALPHA_CUTOUT_PREFIXES) or key.startswith(ALPHA_CUTOUT_PREFIXES) or replaced_with_alpha:
            enable_cutout(mat, img_node, bsdf); cut += 1
    log(f"alpha cut-out enabled on {cut} materials")
    fixed = sum(fix_grass(o.material_slots[0].material) for o in cols["grass"].objects)
    log(f"grass materials re-coloured: {fixed}")

    # orphan cleanup: drop the original brand images from the file entirely
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)
    remaining = [im.name for im in bpy.data.images if os.path.splitext(im.name)[0] in manifest]
    assert not remaining, f"brand images still referenced: {remaining[:5]}"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0      # no .blend1 backups
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    log(f"saved {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
