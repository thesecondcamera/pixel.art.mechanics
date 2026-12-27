"""3D -> pixel-art post-process (pure numpy; no Blender).

Input is one rendered frame at the internal resolution:
    beauty  HxWx3  display sRGB 0..1 (Cycles, AgX view transform)
    depth   HxW    metres along the camera ray (sky = 1e10)
    obj     HxW    object pass index (karts 1000 + participant id, circuit classes 10..27, sky 0)
    mat     HxW    material pass index (1 = username decal)
    glossy  HxWx3  glossy-direct pass, linear
    meta    dict   written by pkc_render.passes.frame_meta (camera frame directions, sun, index maps)

`stylise()` returns the palette-mapped frame (uint8 sRGB) plus the palette-index map, which the next
frame can pass back as `prev` for temporal hysteresis (less flicker on slowly changing surfaces).
"""
from __future__ import annotations
import functools
import os

import numpy as np
import yaml
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from pkc_look import garage
from pkc_look.color import (bayer, hex_to_srgb, hue_shifted_ramp, linear_to_oklab, oklab_to_linear, oklab_to_srgb,
                            srgb_to_linear, srgb_to_oklab)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KART_BASE = 1000
SKY_DEPTH = 1e6


# ------------------------------------------------------------------------------------------- config
@functools.lru_cache(maxsize=4)
def load_look(path=os.path.join(ROOT, "config/look.yaml"), kart_palette=os.path.join(ROOT, "config/palette.yaml")):
    with open(path) as f:
        look = yaml.safe_load(f)
    with open(kart_palette) as f:
        look["kart_colors"] = {**yaml.safe_load(f)["kart_colors"], **garage.ENTRIES}
    return look


def forget_palettes():
    """After pkc_look.garage.use(): the next load_look() sees the karts of the garage."""
    load_look.cache_clear(); palette_for.cache_clear(); _PAL_CACHE.clear()


class Palette:
    """Global palette (union of all ramps) + one KD-tree per group (a subset of the global palette)."""

    def __init__(self, look):
        self.look = look
        ramps = dict(look["ramps"])
        kr = look["kart_ramp"]
        for key, c in look["kart_colors"].items():
            opt = dict(steps=kr["steps"], shadow_hue=kr["shadow_hue"], light_hue=kr["light_hue"])
            ramps[f"kart_{key}"] = hue_shifted_ramp(c["hex"], **opt, **c.get("ramp", {}))
            for i, h in enumerate(c.get("extra", ())):         # the other colours of a kart painted in the garage
                ramps[f"kart_{key}+{i}"] = hue_shifted_ramp(h, **opt)
            glow = c.get("look", {}).get("glow", "none")
            if glow != "none":
                ramps[f"glow_{key}"] = hue_shifted_ramp(glow, **opt)
        self.ramps = ramps
        hexes, self.index = [], {}
        for name, ramp in ramps.items():
            for h in ramp:
                if h not in self.index:
                    self.index[h] = len(hexes); hexes.append(h)
        self.hex = hexes
        self.srgb = np.array([hex_to_srgb(h) for h in hexes], dtype=np.float32)
        self.lab = srgb_to_oklab(self.srgb)
        self.u8 = np.round(self.srgb * 255).astype(np.uint8)
        self._groups = {}

    def ramp_idx(self, name):
        return np.array([self.index[h] for h in self.ramps[name]])

    def kart_ramps(self, key):
        return [f"kart_{key}"] + [f"kart_{key}+{i}" for i in range(len(self.look["kart_colors"][key].get("extra", ())))]

    def group(self, name):
        """name: a group from look.yaml, or 'kart:<colour>' / 'decal:<colour>' / 'glow:<colour>' (road lit by a kart)."""
        if name not in self._groups:
            g = self.look["groups"]
            if name.startswith("kart:"):
                ramps = self.kart_ramps(name[5:]) + g["kart_parts"]
            elif name.startswith("decal:"):
                ramps = self.kart_ramps(name[6:]) + g["decal"] + (["yellow"] if self.look["kart_colors"][name[6:]].get("gold") else [])
            elif name.startswith("glow:"):
                ramps = [f"glow_{name[5:]}"] + g["road"]
            else:
                ramps = g[name]
            idx = np.unique(np.concatenate([self.ramp_idx(r) for r in ramps]))
            self._groups[name] = (idx, cKDTree(self.lab[idx]))
        return self._groups[name]


@functools.lru_cache(maxsize=4)
def palette_for(look_path=os.path.join(ROOT, "config/look.yaml")):
    return Palette(load_look(look_path))


def merge(base, over):
    """Deep-merge `over` into a copy of `base` (dicts only)."""
    out = dict(base)
    for k, v in over.items():
        out[k] = merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


_PAL_CACHE = {}


def _palette_cached(look):
    key = repr(sorted((k, repr(v)) for k, v in look.items() if k in ("ramps", "groups", "kart_ramp")))
    if key not in _PAL_CACHE:
        _PAL_CACHE[key] = Palette(look)
    return _PAL_CACHE[key]


# -------------------------------------------------------------------------------------------- utils
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def pixel_dirs(meta, H, W):
    """World-space unit ray direction through every pixel centre (bilinear over the camera frame)."""
    tl, tr, bl, br = (np.array(meta["camera"]["frame_dirs"][k], dtype=np.float32) for k in ("tl", "tr", "bl", "br"))
    u = ((np.arange(W) + 0.5) / W).astype(np.float32)[None, :, None]
    v = ((np.arange(H) + 0.5) / H).astype(np.float32)[:, None, None]
    top = tl * (1 - u) + tr * u
    bot = bl * (1 - u) + br * u
    d = top * (1 - v) + bot * v
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def sky_lab(dirs, look, sun_dir):
    """Stylised golden-hour sky in OKLab for the given world directions (..., 3)."""
    sk = look["sky"]
    elev = np.degrees(np.arcsin(np.clip(dirs[..., 2], -1, 1)))

    def grad(stops):
        xs = np.array([s[0] for s in stops], dtype=np.float32)
        labs = srgb_to_oklab(np.array([hex_to_srgb(s[1]) for s in stops]))
        return np.stack([np.interp(elev, xs, labs[:, i]) for i in range(3)], axis=-1).astype(np.float32)
    sd = np.asarray(sun_dir, dtype=np.float32); sd = sd / np.linalg.norm(sd)
    lab = grad(sk["stops"])
    if "stops_away" in sk:
        h = dirs[..., :2] / np.maximum(np.linalg.norm(dirs[..., :2], axis=-1, keepdims=True), 1e-6)
        hs = sd[:2] / max(float(np.linalg.norm(sd[:2])), 1e-6)
        w_sun = np.clip((1 + h @ hs) / 2, 0.0, 1.0) ** sk.get("sun_side_power", 1.5)
        lab = lab * w_sun[..., None] + grad(sk["stops_away"]) * (1 - w_sun[..., None])
    ang = np.degrees(np.arccos(np.clip(dirs @ sd, -1, 1)))
    g = sk["sun_glow"]
    w = g["strength"] * np.exp(-0.5 * (ang / g["sigma_deg"]) ** 2)
    lab = lab * (1 - w[..., None]) + srgb_to_oklab(hex_to_srgb(g["color"])) * w[..., None]
    disc = sk["sun_disc"]
    halo = (ang < disc["halo_deg"]) & (ang >= disc["radius_deg"])
    lab[halo] = srgb_to_oklab(hex_to_srgb(disc["halo"]))
    lab[ang < disc["radius_deg"]] = srgb_to_oklab(hex_to_srgb(disc["color"]))
    return lab, ang


def neighbours(a, fill):
    """4-neighbour shifted copies of a 2D array (up, down, left, right), edges padded with `fill`."""
    p = np.pad(a, 1, mode="constant", constant_values=fill)
    return p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]


def glow_weight(pose, dirs, depth, meta, g):
    """0..1 per pixel: the soft rectangle of light of the website's karts, on whatever lies at the level of the wheels.
    pose: world -> kart matrix (4x4)."""
    M = np.asarray(pose, dtype=np.float32); fwd = np.sum(list(meta["camera"]["frame_dirs"].values()), axis=0); fwd = fwd / np.linalg.norm(fwd)
    ray = depth / np.maximum(dirs @ fwd, 1e-3)                  # Cycles' depth is the distance from the camera plane
    p = np.asarray(meta["camera"]["location"], dtype=np.float32) + dirs * np.minimum(ray, 1e4)[..., None]
    q = p @ M[:3, :3].T + M[:3, 3]
    hx, hy = g["half_size_m"]; ix, iy = g["inner"]
    d = np.hypot(np.maximum(np.abs(q[..., 0] / hx) - ix, 0) / (1 - ix), np.maximum(np.abs(q[..., 1] / hy) - iy, 0) / (1 - iy))
    return np.clip(1 - d, 0, 1) ** 2 * (np.abs(q[..., 2]) < g["height_m"])


# --------------------------------------------------------------------------------------------- main
def stylise(beauty, depth, obj, mat, glossy, meta, look=None, prev=None, return_debug=False):
    look = look or load_look()
    if meta.get("look_overrides"):                       # per-shot tweaks (e.g. no sky in the dark void)
        look = merge(look, meta["look_overrides"])
    pal = palette_for() if look is load_look() else _palette_cached(look)
    H, W = depth.shape
    obj = np.rint(obj).astype(np.int32); mat = np.rint(mat).astype(np.int32)
    sky = depth > SKY_DEPTH
    kart = obj >= KART_BASE

    # 0. surface groups (sky / circuit class groups / per-kart paint / per-kart decal)
    gid_names = ["sky", "fallback"]
    gid = np.full((H, W), 1, dtype=np.int32)
    gid[sky] = 0
    cls_of = {int(k): v for k, v in meta.get("class_index", {}).items()}
    for idx, cls in cls_of.items():
        grp = look["classes"].get(cls, "fallback")
        if grp not in gid_names:
            gid_names.append(grp)
        gid[obj == idx] = gid_names.index(grp)
    kart_colour = {int(k): v for k, v in meta.get("karts", {}).items()}
    for idx, colr in kart_colour.items():
        for prefix, sel in (("kart", (obj == idx) & (mat != 1)), ("decal", (obj == idx) & (mat == 1))):
            name = f"{prefix}:{colr}"
            if name not in gid_names:
                gid_names.append(name)
            gid[sel] = gid_names.index(name)


    # 1. grade (OKLab)
    gr = look["grade"]
    lin = srgb_to_linear(beauty[..., :3]) * (2.0 ** gr["exposure_ev"])
    lab = linear_to_oklab(lin).astype(np.float32)
    L = lab[..., 0]
    L = np.clip(gr["pivot"] + (L - gr["pivot"]) * gr["contrast"], 0.0, 1.0)
    L = gr["black_lift"] + (1 - gr["black_lift"]) * L
    ws = 1.0 - smoothstep(*gr["shadow_range"], L)
    wh = smoothstep(*gr["highlight_range"], L)
    a = lab[..., 1] * gr["saturation"] + ws * gr["shadow_tint"][0] + wh * gr["highlight_tint"][0]
    b = lab[..., 2] * gr["saturation"] + ws * gr["shadow_tint"][1] + wh * gr["highlight_tint"][1]
    lab = np.stack([L, a, b], axis=-1)

    # 1a. per-surface tone (deeper asphalt, punchier kerbs ...)
    for g, name in enumerate(gid_names):
        tn = look.get("tone", {}).get(name.split(":")[0])
        if not tn:
            continue
        sel = gid == g
        Lg = lab[..., 0][sel]
        m = float(Lg.mean()) if Lg.size else 0.0
        lab[..., 0][sel] = m + (Lg - m) * tn.get("contrast", 1.0) + tn.get("dL", 0.0)
        lab[..., 1][sel] *= tn.get("sat", 1.0); lab[..., 2][sel] *= tn.get("sat", 1.0)

    # 1b. flatten photo-texture noise inside each surface group (lighting survives, speckle doesn't)
    tx = look.get("texture")
    if tx:
        for g, name in enumerate(gid_names):
            keep = tx["keep"].get(name.split(":")[0], 1.0)
            sel = gid == g
            if keep >= 1.0 or not sel.any():
                continue
            m = sel.astype(np.float32)
            den = np.maximum(gaussian_filter(m, tx["sigma_px"]), 1e-4)
            for c in range(3):
                low = gaussian_filter(lab[..., c] * m, tx["sigma_px"]) / den
                lab[..., c][sel] = low[sel] + (lab[..., c][sel] - low[sel]) * keep

    # 2. stylised sky + aerial perspective
    dirs = pixel_dirs(meta, H, W)
    sun = meta["sun"]["to_sun"]
    if look["sky"]["enabled"]:
        slab, _ = sky_lab(dirs, look, sun)
        lab[sky] = slab[sky]
    else:
        lab[sky] = srgb_to_oklab(hex_to_srgb(look["sky"].get("background", "#05060F")))
    fg = look["fog"]
    if fg["enabled"]:
        hz = np.radians(fg["horizon_elevation_deg"])
        flat = dirs.copy(); flat[..., 2] = 0
        flat /= np.maximum(np.linalg.norm(flat, axis=-1, keepdims=True), 1e-6)
        flat = flat * np.cos(hz); flat[..., 2] = np.sin(hz)
        fog_lab, _ = sky_lab(flat, look, sun)
        f = fg["max"] * (1 - np.exp(-np.maximum(depth - fg["start_m"], 0) / fg["scale_m"]))
        f = np.where(sky, 0.0, f)[..., None]
        lab = lab * (1 - f) + fog_lab * f

    # 3. environment silhouettes (darken the near side of big depth jumps)
    ol = look["outline"]
    if ol["environment"]:
        env = ~sky & ~kart & (depth < ol["env_max_depth_m"])
        far = np.zeros_like(env)
        for n in neighbours(depth, 1e10):
            far |= n > depth * (1 + ol["env_relative_jump"])
        lab[..., 0] -= np.where(env & far, ol["env_darken"], 0.0)

    # 3b. the light a garage kart throws on the road around it
    for idx, colr in kart_colour.items():
        glow = look["kart_colors"][colr].get("look", {}).get("glow", "none")
        pose = meta.get("kart_ground", {}).get(str(idx))
        if glow == "none" or pose is None:
            continue
        gw = look["glow"]
        w = glow_weight(pose, dirs, depth, meta, gw) * ~(kart | sky)
        sel = w > gw["floor"]
        if not sel.any():
            continue
        # light adds up: the grain and the shadows of the road stay visible through it
        lab[sel] = linear_to_oklab(np.clip(oklab_to_linear(lab[sel]), 0, 1) + srgb_to_linear(hex_to_srgb(glow)) * (w[sel] * gw["strength"])[:, None])
        gid_names.append(f"glow:{colr}"); gid[sel] = len(gid_names) - 1

    # 4. palette mapping per surface group, ordered dither between neighbouring palette colours
    dz = look["dither"]
    bm = bayer(dz["matrix"])
    thr_full = np.tile(bm, (H // bm.shape[0] + 1, W // bm.shape[1] + 1))[:H, :W]
    out_idx = np.zeros((H, W), dtype=np.int32)
    for g, name in enumerate(gid_names):
        sel = gid == g
        if not sel.any():
            continue
        idx, tree = pal.group(name)
        kind = name.split(":")[0]
        strength = dz["strength"].get(kind, dz["strength"]["default"])
        p = lab[sel]
        _, nn = tree.query(p, k=2)
        c1 = pal.lab[idx[nn[:, 0]]]; c2 = pal.lab[idx[nn[:, 1]]]
        seg = c2 - c1
        seg2 = np.maximum((seg ** 2).sum(-1), 1e-9)
        t = np.clip(((p - c1) * seg).sum(-1) / seg2, 0, 1)
        thr = 0.5 + (thr_full[sel] - 0.5) * strength
        pick2 = (np.sqrt(seg2) < dz["max_pair_distance"]) & (t > thr) & (strength > 0)
        chosen = np.where(pick2, idx[nn[:, 1]], idx[nn[:, 0]])
        if prev is not None and look["temporal"]["hysteresis"] > 0 and strength == 0:
            pv = prev[sel]
            ok = np.isin(pv, idx)
            d_new = np.linalg.norm(p - pal.lab[chosen], axis=-1)
            d_old = np.linalg.norm(p - pal.lab[pv], axis=-1)
            chosen = np.where(ok & (d_old <= d_new + look["temporal"]["hysteresis"]), pv, chosen)
        out_idx[sel] = chosen

    # 5. kart glints (glossy pass) and selective outlines (darkest shade of the kart's own ramp)
    gl = look["glint"]
    if gl["enabled"] and glossy is not None:
        lum = glossy[..., :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        shiny = np.isin(mat, gl["materials"])
        for idx, colr in kart_colour.items():
            m = (obj == idx) & shiny
            if m.sum() < 20:
                continue
            v = lum[m]
            t1 = max(float(np.quantile(v, 1 - gl["top_fraction"])), gl["min_glossy"])
            t2 = max(float(np.quantile(v, 1 - gl["hot_fraction"])), gl["min_glossy"])
            out_idx[m & (lum > t1)] = pal.ramp_idx(f"kart_{colr}")[-1]
            out_idx[m & (lum > t2)] = pal.index[look["ramps"]["light"][-1]]
    if ol["karts"]:
        sil = np.zeros((H, W), dtype=bool)
        for no, nd in zip(neighbours(obj, 0), neighbours(depth, 1e10)):
            sil |= (no != obj) & (nd > depth + ol["depth_jump_m"])
        for idx, colr in kart_colour.items():
            out_idx[sil & (obj == idx) & (mat != 1)] = pal.ramp_idx(f"kart_{colr}")[0]

    rgb = pal.u8[out_idx]
    if return_debug:
        return rgb, out_idx, dict(groups=gid_names, gid=gid, palette_size=len(pal.hex))
    return rgb, out_idx


def upscale(rgb, k):
    return np.repeat(np.repeat(rgb, k, axis=0), k, axis=1)


def graded_only(beauty, look=None):
    """Grade without palette mapping (for before/after comparisons)."""
    look = look or load_look()
    gr = look["grade"]
    lab = linear_to_oklab(srgb_to_linear(beauty[..., :3]) * (2.0 ** gr["exposure_ev"]))
    lab[..., 0] = gr["black_lift"] + (1 - gr["black_lift"]) * np.clip(gr["pivot"] + (lab[..., 0] - gr["pivot"]) * gr["contrast"], 0, 1)
    lab[..., 1:] *= gr["saturation"]
    return np.round(np.clip(oklab_to_srgb(lab), 0, 1) * 255).astype(np.uint8)
