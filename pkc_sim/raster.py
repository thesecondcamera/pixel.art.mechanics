"""Top-down rasterisation of world-space triangles onto a metric grid (X right, Z down; Y = height)."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from PIL import Image, ImageDraw


@dataclass
class Grid:
    x0: float; z0: float; res: float; w: int; h: int   # res = metres per pixel

    @classmethod
    def covering(cls, x0, x1, z0, z1, res):
        return cls(x0, z0, res, int(np.ceil((x1 - x0) / res)), int(np.ceil((z1 - z0) / res)))

    def to_px(self, x, z):
        return (np.asarray(x) - self.x0) / self.res, (np.asarray(z) - self.z0) / self.res

    def to_world(self, px, pz):
        return np.asarray(px) * self.res + self.x0, np.asarray(pz) * self.res + self.z0


def raster_height(grid: Grid, tris: np.ndarray, mode: str = "max") -> np.ndarray:
    """Rasterise triangles (T,3,3 world xyz) into a height grid (NaN where empty).
    Uses barycentric interpolation of Y per covered pixel centre."""
    H = np.full((grid.h, grid.w), np.nan, dtype=np.float32)
    px, pz = grid.to_px(tris[:, :, 0], tris[:, :, 2])
    ys = tris[:, :, 1]
    for t in range(len(tris)):
        ax, bx, cx = px[t]; az, bz, cz = pz[t]
        xmin = max(int(np.floor(min(ax, bx, cx))), 0); xmax = min(int(np.ceil(max(ax, bx, cx))), grid.w - 1)
        zmin = max(int(np.floor(min(az, bz, cz))), 0); zmax = min(int(np.ceil(max(az, bz, cz))), grid.h - 1)
        if xmax < xmin or zmax < zmin:
            continue
        gx, gz = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(zmin, zmax + 1) + 0.5)
        den = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(den) < 1e-12:
            continue
        l1 = ((bz - cz) * (gx - cx) + (cx - bx) * (gz - cz)) / den
        l2 = ((cz - az) * (gx - cx) + (ax - cx) * (gz - cz)) / den
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not inside.any():
            continue
        y = (l1 * ys[t, 0] + l2 * ys[t, 1] + l3 * ys[t, 2]).astype(np.float32)
        sub = H[zmin:zmax + 1, xmin:xmax + 1]
        cur = sub[inside]
        new = y[inside]
        if mode == "max":
            sub[inside] = np.where(np.isnan(cur) | (new > cur), new, cur)
        else:
            sub[inside] = np.where(np.isnan(cur) | (new < cur), new, cur)
    return H


def raster_outline(grid: Grid, tris: np.ndarray, width_px: int = 1) -> np.ndarray:
    """Binary mask of triangle footprints incl. edges (so vertical walls with no top-down area still register)."""
    im = Image.new("1", (grid.w, grid.h), 0); d = ImageDraw.Draw(im)
    px, pz = grid.to_px(tris[:, :, 0], tris[:, :, 2])
    for t in range(len(tris)):
        pts = list(zip(px[t].tolist(), pz[t].tolist()))
        d.polygon(pts, fill=1)
        d.line(pts + [pts[0]], fill=1, width=width_px)
    return np.array(im, dtype=bool)
