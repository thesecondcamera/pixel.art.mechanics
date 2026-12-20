"""Step 2 of track extraction: centreline, boundaries, heights, racing line and speed profile.

Writes data/track/track.npz (+ track.json summary, track_map.png). All lengths in metres,
coordinates in glTF/Blender world space: X, Z horizontal (top view: X right, Z down), Y up.
"""
import sys, os, json
import numpy as np, yaml
from scipy import ndimage as ndi
from scipy.interpolate import splprep, splev
from scipy.optimize import minimize
from skimage.graph import route_through_array
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pkc_sim.raster import Grid

STEP = 2.0            # station spacing (m)
KART_HALF = 1.15      # kart corner radius (sqrt(0.64^2+0.91^2)=1.11 m) + margin: shrinks usable width (m)

def load(out_dir):
    m = np.load(f"{out_dir}/masks.npz")
    x0, z0, res, w, h = m["grid"]; grid = Grid(x0, z0, res, int(w), int(h))
    return grid, m["drivable"], m["road_h"]

def snap(grid, edt, x, z, radius_m=25):
    px, pz = [int(v) for v in grid.to_px(x, z)]
    r = int(radius_m / grid.res)
    win = edt[max(pz - r, 0):pz + r, max(px - r, 0):px + r]
    j, i = np.unravel_index(np.argmax(win), win.shape)
    return max(pz - r, 0) + j, max(px - r, 0) + i

def centreline(grid, drivable, wps):
    edt = ndi.distance_transform_edt(drivable) * grid.res
    cost = np.where(drivable, 1.0 + 40.0 / (edt + 0.5) ** 2, -1.0)   # negative = impassable
    nodes = [snap(grid, edt, x, z) for x, z in wps]
    path = []
    for a, b in zip(nodes, nodes[1:] + nodes[:1]):
        seg, _ = route_through_array(cost, a, b, fully_connected=True, geometric=True)
        path.extend(seg[:-1])
    p = np.array(path, float)
    x, z = grid.to_world(p[:, 1] + 0.5, p[:, 0] + 0.5)
    return np.c_[x, z], edt

def resample_closed(xz, step, smooth):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xz, axis=0), axis=1))]
    keep = np.r_[True, np.diff(d) > 1e-6]; xz = xz[keep]
    tck, _ = splprep([xz[:, 0], xz[:, 1]], s=smooth * len(xz), per=1)
    u = np.linspace(0, 1, 20000, endpoint=False)
    x, z = splev(u, tck); pts = np.c_[x, z]
    seg = np.linalg.norm(np.diff(np.r_[pts, pts[:1]], axis=0), axis=1); L = seg.sum()
    s = np.r_[0, np.cumsum(seg)[:-1]]
    n = int(L // step); si = np.linspace(0, L, n, endpoint=False)
    return np.c_[np.interp(si, s, pts[:, 0]), np.interp(si, s, pts[:, 1])], L

def tangents_normals(xz):
    t = np.roll(xz, -1, 0) - np.roll(xz, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.c_[-t[:, 1], t[:, 0]]          # left normal in top view (X right, Z down)
    return t, n

def widths(grid, drivable, xz, nrm, max_w=25.0):
    out = np.zeros((len(xz), 2))
    steps = np.arange(0, max_w, grid.res / 2)
    for k, sgn in enumerate((+1, -1)):
        for i, (p, nv) in enumerate(zip(xz, nrm)):
            q = p[None, :] + sgn * steps[:, None] * nv[None, :]
            px, pz = grid.to_px(q[:, 0], q[:, 1])
            ok = drivable[np.clip(pz.astype(int), 0, grid.h - 1), np.clip(px.astype(int), 0, grid.w - 1)]
            bad = np.nonzero(~ok)[0]
            out[i, k] = steps[bad[0]] if len(bad) else max_w
    return out   # [:,0] left, [:,1] right

def curvature(xz):
    a = np.roll(xz, 1, 0); b = xz; c = np.roll(xz, -1, 0)
    ab = np.linalg.norm(b - a, axis=1); bc = np.linalg.norm(c - b, axis=1); ca = np.linalg.norm(a - c, axis=1)
    cross = (b - a)[:, 0] * (c - b)[:, 1] - (b - a)[:, 1] * (c - b)[:, 0]
    return 2 * cross / (ab * bc * ca + 1e-9)

def racing_line(xz, nrm, lo, hi):
    """Minimum-curvature line: offset d along the normal within [lo, hi] (QP-like, solved with L-BFGS-B)."""
    def f(d):
        p = xz + d[:, None] * nrm
        sec = np.roll(p, -1, 0) - 2 * p + np.roll(p, 1, 0)        # discrete 2nd derivative
        val = (sec ** 2).sum()
        g_p = 2 * (np.roll(sec, 1, 0) - 2 * sec + np.roll(sec, -1, 0))
        return val, (g_p * nrm).sum(1)
    r = minimize(f, np.zeros(len(xz)), jac=True, method="L-BFGS-B", bounds=list(zip(lo, hi)),
                 options={"maxiter": 4000})
    return r.x

def speed_profile(kappa, step, v_max=36.0, a_lat=24.0, a_acc=4.0, a_brk=12.0):
    """Forward/backward pass. Defaults ~ fast shifter kart: 130 km/h, ~2.4 g lateral, 0.4 g accel, 1.2 g braking."""
    v = np.minimum(v_max, np.sqrt(a_lat / np.maximum(np.abs(kappa), 1e-6)))
    n = len(v)
    for _ in range(2):
        for i in range(2 * n):
            j = i % n; k = (i + 1) % n
            v[k] = min(v[k], np.sqrt(v[j] ** 2 + 2 * a_acc * step))
        for i in range(2 * n, 0, -1):
            j = i % n; k = (i - 1) % n
            v[k] = min(v[k], np.sqrt(v[j] ** 2 + 2 * a_brk * step))
    return v

def sample(grid, arr, xz):
    px, pz = grid.to_px(xz[:, 0], xz[:, 1])
    return arr[np.clip(pz.astype(int), 0, grid.h - 1), np.clip(px.astype(int), 0, grid.w - 1)]

def main(out_dir, wp_file):
    cfg = yaml.safe_load(open(wp_file))
    grid, drivable, road_h = load(out_dir)
    raw, edt = centreline(grid, drivable, cfg["waypoints"])
    xz, L = resample_closed(raw, STEP, smooth=0.25)
    # rotate so station 0 is the start/finish line
    sf = np.array(cfg["start_finish"]); i0 = int(np.argmin(np.linalg.norm(xz - sf, axis=1))); xz = np.roll(xz, -i0, 0)
    tan, nrm = tangents_normals(xz)
    w = widths(grid, drivable, xz, nrm)
    w = ndi.minimum_filter1d(w, size=5, axis=0, mode="wrap")         # conservative: no spikes
    lo = -(w[:, 1] - KART_HALF); hi = (w[:, 0] - KART_HALF)
    d = racing_line(xz, nrm, lo, hi)
    line = xz + d[:, None] * nrm
    kap = ndi.uniform_filter1d(curvature(line), 5, mode="wrap")
    seg = np.linalg.norm(np.roll(line, -1, 0) - line, axis=1)
    v = speed_profile(kap, seg.mean())
    lap = (seg / v).sum()
    idx = ndi.distance_transform_edt(np.isnan(road_h), return_distances=False, return_indices=True)
    hfill = road_h[idx[0], idx[1]]
    y_c = ndi.uniform_filter1d(sample(grid, hfill, xz), 3, mode="wrap")
    y_l = sample(grid, hfill, xz + (w[:, :1] * 0.8) * nrm); y_r = sample(grid, hfill, xz - (w[:, 1:] * 0.8) * nrm)
    bank = np.arctan2(y_l - y_r, w[:, 0] * 0.8 + w[:, 1] * 0.8)
    np.savez_compressed(f"{out_dir}/track.npz", centre=xz, normal=nrm, tangent=tan, width_left=w[:, 0], width_right=w[:, 1],
                        height=y_c, bank=bank, race_offset=d, race_line=line, curvature=kap, speed=v, step=STEP, length=L)
    summary = dict(length_m=round(float(L), 1), stations=len(xz), lap_time_s=round(float(lap), 1),
                   min_width_m=round(float((w.sum(1)).min()), 1), median_width_m=round(float(np.median(w.sum(1))), 1),
                   height_range_m=[round(float(y_c.min()), 1), round(float(y_c.max()), 1)],
                   top_speed_kmh=round(float(v.max() * 3.6), 1), min_speed_kmh=round(float(v.min() * 3.6), 1),
                   racing_line_inside_bounds=bool(((d >= lo - 1e-6) & (d <= hi + 1e-6)).all()))
    json.dump(summary, open(f"{out_dir}/track.json", "w"), indent=1); print(json.dumps(summary, indent=1))
    # map: drivable grey, bounds white, racing line coloured by speed
    S = 4
    rgb = np.zeros((grid.h, grid.w, 3), np.uint8); rgb[:] = (14, 16, 22); rgb[drivable] = (70, 72, 80)
    im = Image.fromarray(rgb[::S, ::S]); dr = ImageDraw.Draw(im)
    def P(p): x, z = grid.to_px(p[:, 0], p[:, 1]); return list(zip((x / S).tolist(), (z / S).tolist()))
    dr.line(P(np.r_[xz + w[:, :1] * nrm, xz[:1] + w[:1, :1] * nrm[:1]]), fill=(230, 230, 230), width=1)
    dr.line(P(np.r_[xz - w[:, 1:] * nrm, xz[:1] - w[:1, 1:] * nrm[:1]]), fill=(230, 230, 230), width=1)
    pts = P(line); vn = (v - v.min()) / (v.max() - v.min() + 1e-9)
    for i in range(len(pts)):
        c = (int(255 * (1 - vn[i])), int(80 + 175 * vn[i]), int(255 * vn[i]))
        dr.line([pts[i], pts[(i + 1) % len(pts)]], fill=c, width=3)
    for k in range(0, len(xz), int(500 / STEP)):
        dr.text(P(xz[k:k + 1])[0], f"{int(k * STEP)}m", fill=(255, 230, 80))
    dr.text((10, 10), f"lap {L:.0f} m | sim lap {lap:.1f}s | line colour: red=slow cyan=fast | white=track limits",
            fill=(255, 255, 255))
    im.save(f"{out_dir}/track_map.png")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
