"""Particle FX (pkc_anim.fx): analytic motion, projection, determinism. No Blender needed."""
import numpy as np
from PIL import Image

from pkc_anim import fx
from pkc_anim.shots import EV, plan


def one(p0, v0, drag=1.0, grav=9.8, life=2.0):
    return fx.Particles(np.array([p0], float), np.array([v0], float), np.zeros(1), np.full(1, life),
                        np.array([[0.1, 0.1]]), np.array([fx.KINDS["dust"]]), np.full(1, drag), np.full(1, grav),
                        np.ones(1), np.zeros(1))


def test_particles_start_at_spawn_and_fall():
    P = one((1, 2, 3), (2, 0, 0))
    _, pos, age, vel = P.at(0.0)
    assert np.allclose(pos[0], (1, 2, 3)) and np.allclose(vel[0], (2, 0, 0)) and age[0] == 0
    _, pos, _, vel = P.at(1.0)
    assert pos[0, 2] < 3 and vel[0, 2] < 0 and 1 < pos[0, 0] < 3          # drag slows, gravity pulls
    assert len(P.at(2.5)[0]) == 0                                          # dead after its life


def test_drag_converges_to_terminal_velocity():
    _, _, _, vel = one((0, 0, 0), (0, 0, 0), drag=2.0, grav=9.8, life=50).at(20.0)
    assert np.allclose(vel[0], (0, 0, -9.8 / 2.0), atol=1e-6)


def test_projection_hits_the_right_pixel_and_respects_depth():
    # camera at the origin looking down -Z (OpenGL clip space, like Blender's calc_matrix_camera)
    n, f, W, H = 0.1, 100.0, 360, 640
    P = np.zeros((4, 4)); P[0, 0] = 2.0; P[1, 1] = 2.0 * W / H
    P[2, 2] = -(f + n) / (f - n); P[2, 3] = -2 * f * n / (f - n); P[3, 2] = -1
    meta = {"view_proj": P.tolist(), "camera": {"lens": 36.0, "matrix_world": np.eye(4).tolist()},
            "sun": {"to_sun": [0, 0, 1]}}
    parts = fx.Particles(np.array([[0.0, 0.0, -5.0]]), np.zeros((1, 3)), np.zeros(1), np.full(1, 10.0),
                         np.array([[0.2, 0.2]]), np.array([fx.KINDS["dust"]]), np.full(1, 1e-3), np.zeros(1),
                         np.ones(1), np.zeros(1))
    f_ = fx.FX(EV); f_.cache["t"] = parts
    far = np.full((H, W), 1e10, np.float32)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); f_.draw(im, "t", 0.5, meta, far)
    a = np.asarray(im)[..., :3].sum(2)
    ys, xs = np.nonzero(a)
    assert abs(xs.mean() - W / 2) < 1.5 and abs(ys.mean() - H / 2) < 1.5      # centred, as projected
    near = np.full((H, W), 2.0, np.float32)                                   # a wall 2 m away hides it
    im2 = Image.new("RGBA", (W, H), (0, 0, 0, 255)); f_.draw(im2, "t", 0.5, meta, near)
    assert np.asarray(im2)[..., :3].sum() == 0


def test_shot_particles_are_deterministic():
    a = fx.build(plan("drop"), EV); b = fx.build(plan("drop"), EV)
    assert len(a.t0) > 50 and np.array_equal(a.p0, b.p0) and np.array_equal(a.v0, b.v0)
    assert np.all(np.abs(a.t0 - EV["kart_land"]) < 0.02)                    # the burst is on the landing
