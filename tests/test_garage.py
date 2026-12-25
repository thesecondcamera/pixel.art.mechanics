"""Karts painted in the website's garage: snapshot -> colour keys -> palettes, livery nodes, light on the road."""
import os

import numpy as np
import pytest

from pkc_look import garage, pixelart
from pkc_look.pixelart import KART_BASE, glow_weight, load_look, palette_for, stylise

LOOK = dict(base="#8B3CFF", finish="gloss", line="twin", lineColor="#2F6BFF", shape="hexagons", shapeColor="#1A1A22", cover="rear", size=2,
            helmet="#F4F4F0", helmetDesign="halves", helmetColor="#E8333A", rim="#E0A82E", tyre="#2FCB5A", glow="#10F0F0")
SNAP = {"race": {"number": 9}, "drivers": [{"kart": 7, "name": "painted", "color": "purple", "look": LOOK},
                                          {"kart": 8, "name": "never.saved", "color": "white", "look": None}]}


@pytest.fixture
def drivers():
    yield garage.use(SNAP)
    garage.ENTRIES.clear(); pixelart.forget_palettes()


def test_each_kart_is_a_colour_of_its_own(drivers):
    assert drivers == {7: ("painted", "kart7"), 8: ("never.saved", "kart8")}
    c = load_look()["kart_colors"]
    assert c["kart7"]["hex"] == "#8B3CFF" and c["kart7"]["extra"] == ["#2F6BFF", "#1A1A22", "#F4F4F0", "#E8333A", "#E0A82E", "#2FCB5A"]
    assert c["kart8"]["look"]["helmetColor"] == "#1A1A22"              # as on the website: a dark stripe on white
    assert "red" in c


def test_nothing_changes_for_the_reels_without_a_garage():
    assert not garage.ENTRIES and not any(k.startswith("kart_kart") for k in palette_for().ramps)


@pytest.mark.parametrize("field,value", [("line", "flames"), ("base", "red"), ("size", 4), ("glow", None)])
def test_unknown_options_stop_the_render(field, value):
    with pytest.raises(ValueError, match=field):
        garage.check({**LOOK, field: value})


def frame(glow_pose):
    """A camera 2 m up looking straight down on the road, a kart in the middle, half of it in its second colour."""
    H = W = 60
    beauty = np.full((H, W, 3), 0.2, np.float32); depth = np.full((H, W), 2.0, np.float32); obj = np.full((H, W), 10.0, np.float32); mat = np.zeros((H, W), np.float32)
    obj[25:35, 25:35] = KART_BASE + 7; mat[25:35, 25:35] = 2
    beauty[25:35, 25:30] = (0.18, 0.42, 1.0); beauty[25:35, 30:35] = (0.55, 0.24, 1.0)
    meta = {"camera": {"location": [0, 0, 2.0], "frame_dirs": {"tl": [-1, 1, -1], "tr": [1, 1, -1], "bl": [-1, -1, -1], "br": [1, -1, -1]}},
            "sun": {"to_sun": [0, -1, 0.2]}, "class_index": {"10": "road"}, "karts": {str(KART_BASE + 7): "kart7"}, "kart_ground": {str(KART_BASE + 7): glow_pose}}
    return beauty, depth, obj, mat, np.zeros((H, W, 3), np.float32), meta


def test_both_colours_and_the_light_on_the_road_survive_the_palette(drivers):
    rgb, _ = stylise(*frame(np.eye(4).tolist()))
    a, b = rgb[30, 27].astype(int), rgb[30, 32].astype(int)
    assert a[1] - a[0] > 20 and b[0] - b[1] > 20                        # blue stripe, purple body
    near, far = rgb[30, 38].astype(int), rgb[2, 2].astype(int)
    assert near[2] - near[0] > 60 and abs(far[2] - far[0]) < 60          # cyan beside the kart, plain asphalt away from it


def test_a_kart_in_the_air_lights_nothing(drivers):
    pose = np.eye(4); pose[2, 3] = -1.0                                 # the road is a metre below the wheels
    _, depth, _, _, _, meta = frame(pose.tolist())
    assert glow_weight(pose, pixelart.pixel_dirs(meta, 60, 60), depth, meta, load_look()["glow"]).max() == 0
    assert glow_weight(np.eye(4), pixelart.pixel_dirs(meta, 60, 60), depth, meta, load_look()["glow"]).max() > 0.9


def test_every_option_builds_and_leaves_the_other_karts_alone(drivers):
    bpy = pytest.importorskip("bpy")
    from pkc_render import kart_factory as kf
    if not os.path.exists(kf.TEMPLATE):
        pytest.skip("run pkc_render/kart_template.py first")
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    kf.make_kart(sc, 1, "plain", "red"); body = bpy.data.objects["KART.1.body"]
    n = 100
    for field, values in garage._CHOICE.items():
        for v in values:
            n += 1; garage.ENTRIES[f"kart{n}"] = garage.entry({**LOOK, field: v}, garage._palette())
            kf.make_kart(sc, n, "x", f"kart{n}")
            assert all(not node.mute for s in bpy.data.objects[f"KART.{n}.body"].material_slots for node in s.material.node_tree.nodes)
    assert next(s.material.name for s in body.material_slots if s.material.name.startswith("PKC_KartPaint")) == "PKC_KartPaint"
    wheels = [bpy.data.objects[f"KART.{n}.wheel_{w}"] for w in ("FL", "FR", "RL", "RR")]
    assert all([s.material for s in w.material_slots] == [s.material for s in wheels[0].material_slots] for w in wheels)
    assert body.data is bpy.data.objects[f"KART.{n}.body"].data
