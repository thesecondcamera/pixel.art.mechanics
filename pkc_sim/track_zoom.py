"""Zoomed QA view of the extracted track: drivable mask, solids, limits, centreline and racing line."""
import sys, os, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pkc_sim.track_extract import load

def main(out_png, x0, x1, z0, z1, scale=2):
    grid, drivable, road_h = load("data/track"); solid = np.load("data/track/masks.npz")["solid"]
    t = np.load("data/track/track.npz")
    px0, pz0 = [int(v) for v in grid.to_px(x0, z0)]; px1, pz1 = [int(v) for v in grid.to_px(x1, z1)]
    rgb = np.zeros((pz1 - pz0, px1 - px0, 3), np.uint8); rgb[:] = (20, 40, 22)
    rgb[~np.isnan(road_h[pz0:pz1, px0:px1])] = (60, 60, 66)
    rgb[drivable[pz0:pz1, px0:px1]] = (110, 110, 120); rgb[solid[pz0:pz1, px0:px1]] = (230, 50, 50)
    im = Image.fromarray(rgb).resize(((px1 - px0) * scale, (pz1 - pz0) * scale), Image.NEAREST); d = ImageDraw.Draw(im)
    def P(a): x, z = grid.to_px(a[:, 0], a[:, 1]); return list(zip(((x - px0) * scale).tolist(), ((z - pz0) * scale).tolist()))
    c, n = t["centre"], t["normal"]
    d.line(P(c + t["width_left"][:, None] * n), fill=(255, 255, 255), width=1)
    d.line(P(c - t["width_right"][:, None] * n), fill=(255, 255, 255), width=1)
    d.line(P(c), fill=(255, 220, 0), width=1)
    d.line(P(t["race_line"]), fill=(0, 230, 255), width=2)
    d.text((6, 6), "grey=drivable  dark=asphalt in keep-out  red=solid  white=limits  yellow=centre  cyan=racing line", fill=(255, 255, 255))
    im.save(out_png)

if __name__ == "__main__":
    a = sys.argv; main(a[1], *map(float, a[2:6]))
