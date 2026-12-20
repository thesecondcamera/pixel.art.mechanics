"""Continuous track pose (used by every animated shot)."""
import os

import numpy as np

from pkc_render.coords import track_heading_blender, track_point_blender, track_pose_blender

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
track = np.load(os.path.join(ROOT, "data/track/track.npz"))


def test_pose_matches_stations():
    step = float(track["step"])
    for st in (0, 17, 1000, len(track["centre"]) - 1):
        p, h = track_pose_blender(track, st * step, 1.5)
        assert np.allclose(p, track_point_blender(track, st, 1.5), atol=1e-6)
        assert np.allclose(h, track_heading_blender(track, st), atol=1e-6)


def test_pose_is_continuous_and_wraps():
    L = float(track["step"]) * len(track["centre"])
    ps = np.array([track_pose_blender(track, s)[0] for s in np.arange(0, 400, 0.25)])
    jumps = np.linalg.norm(np.diff(ps, axis=0), axis=1)
    assert jumps.max() < 0.3          # 0.25 m steps -> no teleporting
    a, _ = track_pose_blender(track, 5.0); b, _ = track_pose_blender(track, 5.0 + L)
    assert np.allclose(a, b)
