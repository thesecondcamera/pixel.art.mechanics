"""Minimal, dependency-light GLB geometry reader (pygltflib + numpy).

Returns triangles in glTF *world* space (Y up, metres) for each primitive of each mesh node,
so non-Blender tools (track extraction, simulator, QA) share Blender's coordinate frame.
"""
from __future__ import annotations
import io
from dataclasses import dataclass
import numpy as np
from pygltflib import GLTF2

_DT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
_NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


@dataclass
class Primitive:
    material: str
    positions: np.ndarray   # (V,3) world space
    indices: np.ndarray     # (T,3)
    uvs: np.ndarray | None

    @property
    def triangles(self) -> np.ndarray:
        return self.positions[self.indices]


def _node_local(n) -> np.ndarray:
    if n.matrix:
        return np.array(n.matrix, dtype=float).reshape(4, 4).T
    T = np.eye(4); R = np.eye(4); S = np.eye(4)
    if n.translation: T[:3, 3] = n.translation
    if n.rotation:
        x, y, z, w = n.rotation
        R[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
    if n.scale: S[0, 0], S[1, 1], S[2, 2] = n.scale
    return T @ R @ S


class GLB:
    def __init__(self, path: str):
        self.g = GLTF2().load(path)
        self.blob = self.g.binary_blob()

    def accessor(self, i: int) -> np.ndarray:
        a = self.g.accessors[i]; bv = self.g.bufferViews[a.bufferView]
        dt = _DT[a.componentType]; n = _NC[a.type]; size = np.dtype(dt).itemsize * n
        off = (bv.byteOffset or 0) + (a.byteOffset or 0)
        stride = bv.byteStride or size
        if stride == size:
            arr = np.frombuffer(self.blob, dtype=dt, count=a.count * n, offset=off)
        else:
            raw = np.frombuffer(self.blob, dtype=np.uint8, count=a.count * stride, offset=off).reshape(a.count, stride)
            arr = raw[:, :size].copy().view(dt)
        return arr.reshape(a.count, n) if n > 1 else arr.reshape(a.count)

    def image_bytes(self, image_index: int) -> bytes:
        bv = self.g.bufferViews[self.g.images[image_index].bufferView]
        return self.blob[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength]

    def primitives(self, want=None):
        """Yield Primitive objects in world space. `want(material_name)` filters by material."""
        g = self.g
        def walk(ni, M):
            n = g.nodes[ni]; W = M @ _node_local(n)
            if n.mesh is not None:
                for p in g.meshes[n.mesh].primitives:
                    name = g.materials[p.material].name if p.material is not None else ""
                    if want and not want(name):
                        continue
                    pos = self.accessor(p.attributes.POSITION).astype(np.float64)
                    pos = (np.c_[pos, np.ones(len(pos))] @ W.T)[:, :3]
                    idx = self.accessor(p.indices).reshape(-1, 3) if p.indices is not None else np.arange(len(pos)).reshape(-1, 3)
                    uv = self.accessor(p.attributes.TEXCOORD_0) if p.attributes.TEXCOORD_0 is not None else None
                    yield Primitive(name, pos, idx.astype(np.int64), uv)
            for c in (n.children or []):
                yield from walk(c, W)
        for s in g.scenes:
            for r in s.nodes:
                yield from walk(r, np.eye(4))
