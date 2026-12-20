"""Per-material breakdown of a single-mesh GLB: tris, bounds, texture, and size."""
import sys, io, json
import numpy as np
from pygltflib import GLTF2
from PIL import Image

path = sys.argv[1]
g = GLTF2().load(path)
blob = g.binary_blob()
def acc(i):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a.componentType]
    n = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    stride = bv.byteStride or 0
    if stride and stride != n*np.dtype(dt).itemsize:
        raw = np.frombuffer(blob, dtype=np.uint8, count=a.count*stride, offset=off).reshape(a.count, stride)
        return raw[:, :n*np.dtype(dt).itemsize].copy().view(dt).reshape(a.count, n)
    return np.frombuffer(blob, dtype=dt, count=a.count*n, offset=off).reshape(a.count, n) if n>1 else np.frombuffer(blob, dtype=dt, count=a.count, offset=off)

img_sizes = {}
for i, im in enumerate(g.images):
    if im.bufferView is not None:
        bv = g.bufferViews[im.bufferView]
        data = blob[(bv.byteOffset or 0):(bv.byteOffset or 0)+bv.byteLength]
        try:
            img_sizes[i] = (im.name, Image.open(io.BytesIO(data)).size)
        except Exception as e:
            img_sizes[i] = (im.name, str(e))
    else:
        img_sizes[i] = (im.uri, None)

rows = []
m = g.meshes[0]
for p in m.primitives:
    pos = acc(p.attributes.POSITION)
    idx = acc(p.indices) if p.indices is not None else None
    tris = len(idx)//3 if idx is not None else len(pos)//3
    mat = g.materials[p.material]
    pbr = mat.pbrMetallicRoughness
    tex = None; tsize=None
    if pbr and pbr.baseColorTexture:
        src = g.textures[pbr.baseColorTexture.index].source
        tex, tsize = img_sizes[src]
    lo, hi = pos.min(0), pos.max(0)
    rows.append(dict(mat=mat.name, tris=tris, tex=tex, tsize=tsize, alpha=mat.alphaMode,
                     lo=np.round(lo,1).tolist(), hi=np.round(hi,1).tolist(),
                     base=pbr.baseColorFactor if pbr else None))
rows.sort(key=lambda r: -r["tris"])
for r in rows:
    print(f"{r['tris']:7d}  {r['mat'][:34]:34s} tex={str(r['tex'])[:30]:30s} {str(r['tsize']):12s} {r['alpha']:6s} lo={r['lo']} hi={r['hi']}")
json.dump(rows, open(sys.argv[2], "w"), indent=1)
