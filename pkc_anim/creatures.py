"""Shapes of the baked animals (tools/bake_creatures.py), without Blender: the plans need to know where the mouth is."""
from __future__ import annotations

import numpy as np


def trex_verts(tab, par):
    """par: walk phase (turns), pitch level (0 roaring .. 5 snout on the tarmac), jaw 0..1."""
    n, m = tab.shape[:2]; a = (par[0] % 1.0) * n; i = int(a) % n; f = a - int(a); p = float(np.clip(par[1], 0, m - 1)); q = min(int(p), m - 2); g = p - q; j = float(np.clip(par[2], 0, 1.2))
    b = tab[i, q:q + 2] * (1 - f) + tab[(i + 1) % n, q:q + 2] * f; b = b[0] * (1 - g) + b[1] * g
    return b[0] * (1 - j) + b[1] * j
