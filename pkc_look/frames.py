"""Load a rendered frame (<base>.png/.exr/.json written by pkc_render.passes) for pkc_look.pixelart."""
from __future__ import annotations
import json

import numpy as np
from PIL import Image


def load_frame(base):
    import OpenEXR   # imported lazily: only needed when reading renders
    beauty = np.asarray(Image.open(base + ".png").convert("RGB"), dtype=np.float32) / 255.0
    with OpenEXR.File(base + ".exr") as f:
        ch = {}
        for part in f.parts:          # Blender 5 writes one EXR part per pass
            ch.update(part.channels)

        def get(*names):
            for n in names:
                if n in ch:
                    return np.array(ch[n].pixels, dtype=np.float32)
            raise KeyError(f"none of {names} in {list(ch)}")
        depth = get("ViewLayer.Depth.Z", "Depth.Z")
        obj = get("ViewLayer.Object Index.X", "Object Index.X", "ViewLayer.IndexOB.X")
        mat = get("ViewLayer.Material Index.X", "Material Index.X", "ViewLayer.IndexMA.X")
        try:
            glossy = get("ViewLayer.Glossy Direct", "Glossy Direct")
        except KeyError:
            glossy = None
    with open(base + ".json") as f:
        meta = json.load(f)
    return dict(beauty=beauty, depth=depth, obj=obj, mat=mat, glossy=glossy, meta=meta)
