"""Kart template + factory smoke tests (Blender, no circuit needed: ~2 s)."""
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

from pkc_render import kart_factory as kf  # noqa: E402

pytestmark = pytest.mark.skipif(not os.path.exists(kf.TEMPLATE), reason="run pkc_render/kart_template.py first")


@pytest.fixture(scope="module")
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    karts = [kf.make_kart(sc, 101, "ab", "red", 1),
             kf.make_kart(sc, 102, "the.longest_username_ever_2026", "gold", 2),
             kf.make_kart(sc, 103, "nodriver", "blue", 3, driver=False)]
    bpy.context.view_layer.update()
    return sc, karts


def test_rig_structure(scene):
    sc, (a, b, c) = scene
    parts = {o.name.split(".", 2)[2] for o in bpy.data.objects if o.name.startswith("KART.101.")}
    assert {"chassis", "body", "wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR", "steer", "driver", "helmet",
            "tag_anchor", "cam_onboard"} <= parts
    assert bpy.data.objects["KART.101.body"].parent.name == "KART.101.chassis"
    assert bpy.data.objects["KART.101.tag_anchor"].parent.name == "KART.101"
    assert "KART.103.driver" not in bpy.data.objects
    assert a["pkc_username"] == "ab" and b["pkc_color_key"] == "gold"


def test_shared_mesh_and_per_kart_decals(scene):
    b1, b2 = bpy.data.objects["KART.101.body"], bpy.data.objects["KART.102.body"]
    assert b1.data == b2.data                                       # linked duplicates
    for region in ("wing", "rear"):
        m1 = [s.material for s in b1.material_slots if s.link == "OBJECT" and s.material and region in s.material.name]
        m2 = [s.material for s in b2.material_slots if s.link == "OBJECT" and s.material and region in s.material.name]
        assert len(m1) == 1 and len(m2) == 1 and m1[0] != m2[0]
        assert m1[0].node_tree.nodes["PKC_DECAL_IMAGE"].image is not None


def test_colours_linear(scene):
    body = bpy.data.objects["KART.101.body"]
    lin = kf.srgb_to_linear(kf.palette()["red"]["hex"])
    assert tuple(round(v, 5) for v in body["pkc_color"]) == tuple(round(v, 5) for v in lin)
    assert bpy.data.objects["KART.102.body"]["pkc_metallic"] == pytest.approx(0.9)


def test_wheels_roll_forward(scene):
    sc, (a, *_) = scene
    kf.place(a, (0, 0, 0), 0.0)
    w = bpy.data.objects["KART.101.wheel_RL"]
    kf.pose_wheels(a, 0.0); bpy.context.view_layer.update()
    top0 = w.matrix_world @ Vector((0, 0, w["pkc_radius"]))
    kf.pose_wheels(a, 0.05); bpy.context.view_layer.update()
    top1 = w.matrix_world @ Vector((0, 0, w["pkc_radius"]))
    assert top1.y > top0.y                                          # top of a forward-rolling wheel moves forward
    assert (top1 - w.matrix_world.translation).length == pytest.approx(w["pkc_radius"], rel=1e-4)


def test_steering_keeps_column_tilt(scene):
    sc, (a, *_) = scene
    st = bpy.data.objects["KART.101.steer"]
    axis = Vector(kf.template_info()["steer_axis"])
    face = lambda: st.rotation_quaternion @ Vector((0, 0, 1))                 # noqa: E731  (the wheel's own axis: mesh Z)
    kf.pose_wheels(a, 0.0); straight = st.rotation_quaternion.copy()
    assert face().dot(axis.normalized()) == pytest.approx(1.0, abs=1e-3)      # square to the tilted column...
    kf.pose_wheels(a, 0.0, steer=math.radians(10))
    assert face().dot(axis.normalized()) == pytest.approx(1.0, abs=1e-3)      # ...and still so when it turns
    assert straight.rotation_difference(st.rotation_quaternion).angle == pytest.approx(math.radians(60), abs=1e-3)
    assert bpy.data.objects["KART.101.wheel_FL"].rotation_euler.z == pytest.approx(math.radians(10))
    assert bpy.data.objects["KART.101.wheel_RL"].rotation_euler.z == 0


def test_yaw_convention():
    # heading +X (east) -> kart +Y must map to +X
    yaw = kf.yaw_from_heading(1.0, 0.0)
    assert (-math.sin(yaw), math.cos(yaw)) == pytest.approx((1.0, 0.0), abs=1e-9)


def test_tag_anchor_above_everything(scene):
    bpy.context.view_layer.update()
    top = max((o.matrix_world @ Vector(c)).z for o in bpy.data.objects
              if o.name.startswith("KART.101.") and o.type == "MESH" for c in o.bound_box)
    assert bpy.data.objects["KART.101.tag_anchor"].matrix_world.translation.z > top


def test_round_wheel_faces_the_seat_and_belongs_to_one_kart(scene):
    sc, (a, b, *_) = scene
    old = bpy.data.objects[f"{b.name}.steer"].data
    kf.round_steering_wheel(a)
    st = bpy.data.objects[f"{a.name}.steer"]
    v = [x.co for x in st.data.vertices]
    assert max(math.hypot(c.x, c.y) for c in v) == pytest.approx(0.167, abs=0.002) and max(c.z for c in v) > -min(c.z for c in v)
    assert st.data is not old and bpy.data.objects[f"{b.name}.steer"].data is old
