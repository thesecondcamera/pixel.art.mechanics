"""Colour maths for the pixel-art look: sRGB <-> OKLab / OKLCh, hue-shifted ramps.

OKLab (Björn Ottosson, 2020) is perceptually uniform enough that "nearest palette colour" and
"one ramp step darker" mean what an artist expects. Everything here is plain numpy (no Blender).
"""
from __future__ import annotations
import numpy as np

_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])
_M2_INV = np.array([[1.0, 0.3963377774, 0.2158037573],
                    [1.0, -0.1055613458, -0.0638541728],
                    [1.0, -0.0894841775, -1.2914855480]])
_M1_INV = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
                    [-1.2684380046, 2.6097574011, -0.3413193965],
                    [-0.0041960863, -0.7034186147, 1.7076147010]])


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((np.clip(c, 0, None) + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, dtype=np.float32), 0.0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def linear_to_oklab(rgb):
    lms = np.cbrt(np.asarray(rgb, dtype=np.float32) @ _M1.T)
    return lms @ _M2.T


def oklab_to_linear(lab):
    lms = (np.asarray(lab, dtype=np.float32) @ _M2_INV.T) ** 3
    return lms @ _M1_INV.T


def srgb_to_oklab(rgb):
    return linear_to_oklab(srgb_to_linear(rgb))


def oklab_to_srgb(lab):
    return linear_to_srgb(oklab_to_linear(lab))


def hex_to_srgb(h: str):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def srgb_to_hex(rgb) -> str:
    r, g, b = (int(round(float(np.clip(v, 0, 1)) * 255)) for v in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def to_lch(lab):
    lab = np.asarray(lab, dtype=np.float32)
    return np.stack([lab[..., 0], np.hypot(lab[..., 1], lab[..., 2]),
                     np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360.0], axis=-1)


def from_lch(lch):
    lch = np.asarray(lch, dtype=np.float32)
    h = np.radians(lch[..., 2])
    return np.stack([lch[..., 0], lch[..., 1] * np.cos(h), lch[..., 1] * np.sin(h)], axis=-1)


def in_gamut(lab, eps=1e-4):
    rgb = oklab_to_linear(lab)
    return bool(np.all(rgb >= -eps) and np.all(rgb <= 1 + eps))


def gamut_clip(lch):
    """Reduce chroma (keep L and hue) until the colour fits sRGB."""
    L, C, h = (float(v) for v in lch)
    lo, hi = 0.0, C
    if in_gamut(from_lch([L, C, h])):
        return np.array([L, C, h], dtype=np.float32)
    for _ in range(24):
        mid = (lo + hi) / 2
        if in_gamut(from_lch([L, mid, h])):
            lo = mid
        else:
            hi = mid
    return np.array([L, lo, h], dtype=np.float32)


def _toward(h, target, frac):
    d = ((target - h + 180.0) % 360.0) - 180.0
    return (h + d * frac) % 360.0


def hue_shifted_ramp(hexstr: str, steps=(-0.30, -0.19, -0.09, 0.0, 0.10, 0.19),
                     shadow_hue=300.0, light_hue=85.0, shadow_shift=22.0, light_shift=14.0,
                     L_min=0.13, L_max=0.97, light_taper=0.35):
    """Pixel-art ramp around a key colour: darker shades drift toward violet, lighter ones toward
    warm yellow (golden-hour light), chroma tapers at both ends. Returns sRGB hex list, dark -> light.
    A colour whose identity the warm drift would blur (red lights drifting to coral, read as orange) sets
    a smaller light_shift / light_taper in config/palette.yaml (`ramp:`)."""
    L0, C0, h0 = to_lch(srgb_to_oklab(hex_to_srgb(hexstr)))
    Ls = L0 + np.array(steps)
    if Ls.min() < L_min:          # very dark key (black kart): slide the ramp up
        Ls += L_min - Ls.min()
    if Ls.max() > L_max:          # very light key (white kart): slide down, then compress
        Ls -= Ls.max() - L_max
        if Ls.min() < L_min:
            Ls = L_min + (Ls - Ls.min()) * (L_max - L_min) / (Ls.max() - Ls.min())
    out = []
    for L, s in zip(Ls, steps):
        if s < 0:
            frac = min(1.0, -s / 0.30)
            h = _toward(h0, shadow_hue, frac * shadow_shift / 60.0) if C0 > 0.02 else shadow_hue
            C = C0 * (1.0 - 0.15 * frac) if C0 > 0.02 else 0.02 + 0.03 * frac
        elif s > 0:
            frac = min(1.0, s / 0.19)
            h = _toward(h0, light_hue, frac * light_shift / 60.0) if C0 > 0.02 else light_hue
            C = C0 * (1.0 - light_taper * frac) if C0 > 0.02 else 0.015
        else:
            h, C = h0, C0
        lch = gamut_clip([L, C, h])
        out.append(srgb_to_hex(oklab_to_srgb(from_lch(lch))))
    # drop accidental duplicates, keep order
    seen, ramp = set(), []
    for c in out:
        if c not in seen:
            seen.add(c); ramp.append(c)
    return ramp


def bayer(n=4):
    """Normalised ordered-dither threshold matrix in (0, 1)."""
    m = np.array([[0]])
    while m.shape[0] < n:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return (m + 0.5) / m.size
