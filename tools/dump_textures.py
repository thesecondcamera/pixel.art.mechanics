"""Dump embedded GLB images per material into a folder + contact sheet."""
import sys, io, os
from pygltflib import GLTF2
from PIL import Image, ImageDraw
path, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
g = GLTF2().load(path); blob = g.binary_blob()
def img(i):
    bv = g.bufferViews[g.images[i].bufferView]
    return Image.open(io.BytesIO(blob[(bv.byteOffset or 0):(bv.byteOffset or 0)+bv.byteLength]))
tiles = []
for mi, mat in enumerate(g.materials):
    slots = {}
    p = mat.pbrMetallicRoughness
    if p and p.baseColorTexture: slots["base"] = p.baseColorTexture.index
    if p and p.metallicRoughnessTexture: slots["mr"] = p.metallicRoughnessTexture.index
    if mat.normalTexture: slots["nrm"] = mat.normalTexture.index
    if mat.occlusionTexture: slots["ao"] = mat.occlusionTexture.index
    if mat.emissiveTexture: slots["emi"] = mat.emissiveTexture.index
    line = []
    for k, t in slots.items():
        im = img(g.textures[t].source).convert("RGB")
        line.append(f"{k}:{im.size}")
        if k == "base":
            im.save(f"{out}/{mi:02d}_{k}.png")
            th = im.resize((128,128)); d = ImageDraw.Draw(th); d.rectangle([0,0,127,11], fill=(0,0,0)); d.text((2,0), f"{mi} {mat.name[:18]}", fill=(255,255,0)); tiles.append(th)
            # dominant colour
            small = im.resize((64,64)); px = list(small.getdata()); avg = tuple(sum(c[i] for c in px)//len(px) for i in range(3))
            line.append(f"avg={avg}")
    print(mi, mat.name, " ".join(line))
cols = 6; rows = (len(tiles)+cols-1)//cols
sheet = Image.new("RGB", (cols*128, rows*128))
for i, t in enumerate(tiles): sheet.paste(t, ((i%cols)*128, (i//cols)*128))
sheet.save(f"{out}/_sheet.png")
