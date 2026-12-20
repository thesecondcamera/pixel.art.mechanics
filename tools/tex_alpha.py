"""Report alpha-channel usage of embedded GLB textures and save chosen ones."""
import sys, io, os
import numpy as np
from pygltflib import GLTF2
from PIL import Image
path, out = sys.argv[1], sys.argv[2]; want = sys.argv[3].split(",")
os.makedirs(out, exist_ok=True)
g = GLTF2().load(path); blob = g.binary_blob()
cut = []
for i, im in enumerate(g.images):
    bv = g.bufferViews[im.bufferView]
    pil = Image.open(io.BytesIO(blob[(bv.byteOffset or 0):(bv.byteOffset or 0)+bv.byteLength]))
    if pil.mode in ("RGBA", "LA", "P"):
        a = np.array(pil.convert("RGBA"))[:,:,3]
        frac = (a < 128).mean()
        if frac > 0.01: cut.append((im.name, pil.size, round(float(frac),2)))
    if im.name in want:
        pil.convert("RGBA").save(f"{out}/{im.name}.png")
print(f"{len(cut)} textures with >1% transparent pixels (material alphaMode is OPAQUE for all):")
for c in cut: print("  ", c)
