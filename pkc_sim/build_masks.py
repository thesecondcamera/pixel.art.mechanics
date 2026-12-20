"""Step 1 of track extraction: drivable height map + solid-object mask from the circuit GLB.

Output: <out>/masks.npz with road_h (height of asphalt+kerbs, NaN elsewhere), solid (bool),
drivable (bool) and the grid definition; plus a preview PNG with a world-coordinate grid.
"""
import sys, os, time
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pkc_assets.glb import GLB
from pkc_assets.monza_classes import classify, SOLID_CLASSES, DRIVABLE_CLASSES
from pkc_sim.raster import Grid, raster_height, raster_outline

RES = 0.5                     # metres per pixel
CLEARANCE = 1.6               # a solid blocks only if its lowest point is below road + this (bridges/banners pass)
PROTRUDE = 0.3                # ...and its highest point is above road + this (tunnel walls / culverts under the road pass)
SAFETY = 0.5                  # extra metres of keep-out around solids

def main(glb_path, out_dir):
    os.makedirs(out_dir, exist_ok=True); t0 = time.time()
    glb = GLB(glb_path)
    drive, solid = [], []
    for p in glb.primitives():
        c = classify(p.material)
        if c in DRIVABLE_CLASSES: drive.append(p.triangles)
        elif c in SOLID_CLASSES: solid.append(p.triangles)
    drive = np.concatenate(drive); solid = np.concatenate(solid)
    allx = drive[:, :, 0]; allz = drive[:, :, 2]
    grid = Grid.covering(allx.min() - 20, allx.max() + 20, allz.min() - 20, allz.max() + 20, RES)
    print(f"grid {grid.w}x{grid.h} @ {RES} m  drivable tris={len(drive)} solid tris={len(solid)}")
    road_h = raster_height(grid, drive, "max")
    road = ~np.isnan(road_h)
    # close rasterisation cracks between adjacent triangles: fill enclosed non-road specks < 12 m2
    lab, n = ndi.label(~road)
    sizes = np.bincount(lab.ravel())
    small = (sizes < 12 / RES**2); small[0] = False
    specks = small[lab]
    road = road | specks
    print(f"filled {int(specks.sum())} crack pixels")
    # fill road height outward so solids just off the asphalt can be compared to the local road level
    idx = ndi.distance_transform_edt(np.isnan(road_h), return_distances=False, return_indices=True)
    road_h_filled = road_h[idx[0], idx[1]]
    road_h = np.where(road & np.isnan(road_h), road_h_filled, road_h)
    # keep only solid triangles that reach down to road level at their location
    cx, cz = grid.to_px(solid[:, :, 0].mean(1), solid[:, :, 2].mean(1))
    cxi = np.clip(cx.astype(int), 0, grid.w - 1); czi = np.clip(cz.astype(int), 0, grid.h - 1)
    local_road = road_h_filled[czi, cxi]
    low = (solid[:, :, 1].min(1) < local_road + CLEARANCE) & (solid[:, :, 1].max(1) > local_road + PROTRUDE)
    print(f"solid tris at road level: {low.sum()} / {len(solid)}")
    solid_mask = raster_outline(grid, solid[low], width_px=2)
    keepout = ndi.binary_dilation(solid_mask, iterations=int(np.ceil(SAFETY / RES)))
    drivable = road & ~keepout
    np.savez_compressed(f"{out_dir}/masks.npz", road_h=road_h, solid=solid_mask, drivable=drivable,
                        grid=np.array([grid.x0, grid.z0, grid.res, grid.w, grid.h]))
    # preview with a 100 m world grid
    S = 4  # downsample for preview
    rgb = np.zeros((grid.h, grid.w, 3), np.uint8); rgb[:] = (14, 16, 22)
    rgb[road] = (90, 90, 96); rgb[drivable] = (150, 150, 160); rgb[solid_mask] = (255, 60, 60)
    im = Image.fromarray(rgb[::S, ::S]); d = ImageDraw.Draw(im)
    for x in range(int(np.ceil(grid.x0 / 100)) * 100, int(grid.x0 + grid.w * RES), 100):
        px = (x - grid.x0) / RES / S; d.line([(px, 0), (px, im.height)], fill=(40, 60, 90) if x % 500 else (80, 120, 180))
        if x % 500 == 0: d.text((px + 2, 2), f"x{x}", fill=(120, 170, 255))
    for z in range(int(np.ceil(grid.z0 / 100)) * 100, int(grid.z0 + grid.h * RES), 100):
        pz = (z - grid.z0) / RES / S; d.line([(0, pz), (im.width, pz)], fill=(40, 60, 90) if z % 500 else (80, 120, 180))
        if z % 500 == 0: d.text((2, pz + 2), f"z{z}", fill=(120, 170, 255))
    im.save(f"{out_dir}/masks_preview.png")
    print(f"done in {time.time() - t0:.1f}s  road px={road.sum()} drivable px={drivable.sum()}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
