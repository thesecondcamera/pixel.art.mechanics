"""Pixel-art look pipeline (pkc_look): colour maths, ramps, palette groups, stylise() invariants."""
import numpy as np
import pytest

from pkc_look.color import bayer, hex_to_srgb, hue_shifted_ramp, oklab_to_srgb, srgb_to_oklab, to_lch
from pkc_look.pixelart import KART_BASE, load_look, palette_for, stylise


def test_oklab_roundtrip():
    rng = np.random.default_rng(1)
    rgb = rng.random((500, 3)).astype(np.float32)
    back = oklab_to_srgb(srgb_to_oklab(rgb))
    assert np.abs(back - rgb).max() < 2e-3


@pytest.mark.parametrize("key", ["red", "black", "white", "cyan", "gold", "silver", "yellow"])
def test_kart_ramps_are_ordered_and_distinct(key):
    hexstr = load_look()["kart_colors"][key]["hex"]
    ramp = hue_shifted_ramp(hexstr)
    assert len(ramp) >= 5
    L = [to_lch(srgb_to_oklab(hex_to_srgb(h)))[0] for h in ramp]
    assert all(b > a for a, b in zip(L, L[1:])), (key, ramp)


def test_bayer_matrix():
    b = bayer(4)
    assert b.shape == (4, 4) and len(np.unique(b)) == 16 and 0 < b.min() and b.max() < 1


def synthetic_frame(H=64, W=48):
    beauty = np.zeros((H, W, 3), np.float32)
    depth = np.full((H, W), 1e10, np.float32)
    obj = np.zeros((H, W), np.float32)
    mat = np.zeros((H, W), np.float32)
    # road: lower half, gradient
    beauty[H // 2:] = np.linspace(0.2, 0.5, W)[None, :, None]
    depth[H // 2:] = np.linspace(40, 4, H - H // 2)[:, None]
    obj[H // 2:] = 10
    # red kart block with a decal stripe
    beauty[40:56, 14:34] = (0.75, 0.18, 0.2)
    depth[40:56, 14:34] = 3.0
    obj[40:56, 14:34] = KART_BASE + 1
    mat[40:56, 14:34] = 2
    beauty[46:49, 18:30] = (0.95, 0.95, 0.95)
    mat[46:49, 18:30] = 1
    glossy = np.zeros((H, W, 3), np.float32)
    meta = {
        "camera": {"frame_dirs": {"tl": [-0.3, 1, 0.5], "tr": [0.3, 1, 0.5], "bl": [-0.3, 1, -0.5], "br": [0.3, 1, -0.5]}},
        "sun": {"to_sun": [0.0, -1.0, 0.15]},
        "class_index": {"10": "road"},
        "karts": {str(KART_BASE + 1): "red"},
    }
    return beauty, depth, obj, mat, glossy, meta


def test_stylise_respects_surface_palettes():
    beauty, depth, obj, mat, glossy, meta = synthetic_frame()
    rgb, idx, dbg = stylise(beauty, depth, obj, mat, glossy, meta, return_debug=True)
    pal = palette_for()
    assert rgb.dtype == np.uint8 and rgb.shape == beauty.shape
    sky = depth > 1e6
    assert set(np.unique(idx[sky])) <= set(pal.group("sky")[0].tolist())
    road = np.rint(obj) == 10
    assert set(np.unique(idx[road])) <= set(pal.group("road")[0].tolist())
    kart = (np.rint(obj) == KART_BASE + 1) & (np.rint(mat) != 1)
    assert set(np.unique(idx[kart])) <= set(pal.group("kart:red")[0].tolist())
    # decal: uniform input -> uniform output (never dithered)
    decal = np.rint(mat) == 1
    assert len(np.unique(idx[decal])) == 1


def test_stylise_is_deterministic():
    f = synthetic_frame()
    a, _ = stylise(*f)
    b, _ = stylise(*f)
    assert np.array_equal(a, b)
