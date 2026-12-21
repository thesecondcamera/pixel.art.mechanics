"""Shot animation plans (pkc_anim): camera springs, impact shake, plan geometry. No Blender needed."""
import numpy as np
import pytest

from pkc_anim import motion, shots
from pkc_render.coords import track_pose_blender


def test_smooth_damp_settles_without_overshoot():
    d = np.ones((240, 1)); d[:30] = 0.0
    x = motion.smooth_damp(d, 1 / 60, 0.25)[:, 0]
    assert x.max() <= 1.0 + 1e-9 and abs(x[-1] - 1.0) < 1e-3
    assert np.all(np.diff(x) >= -1e-12)


def test_smooth_damp_is_frame_rate_independent():
    t60 = np.arange(0, 2, 1 / 60); t30 = np.arange(0, 2, 1 / 30)
    a = motion.smooth_damp((t60 > 0.5).astype(float)[:, None], 1 / 60, 0.2)[::2, 0]
    b = motion.smooth_damp((t30 > 0.5).astype(float)[:, None], 1 / 30, 0.2)[:, 0]
    assert np.abs(a - b).max() < 0.08


def test_impact_shake_is_only_around_impacts():
    t = np.arange(0, 3, 1 / 60)
    sh = motion.impact_shake(t, [(1.0, 0.01, 0.08)])
    mag = np.abs(sh).max(1)
    assert mag[t < 1.0].max() == 0.0
    assert mag[(t >= 1.0) & (t < 1.1)].max() > 0.002
    assert mag[t > 1.4].max() < 0.01 * 0.02


def test_track_frame_matches_reference():
    for s, lat, up in ((0.0, 0.0, 0.0), (1234.5, 2.5, 1.0), (5827.0, -3.0, 0.3)):
        P, H, L = shots.track_frame(s, lat, up)
        p, h = track_pose_blender(shots.TRACK, s, lat, up)
        assert np.allclose(P[0], p, atol=1e-6) and np.allclose(H[0], h, atol=1e-6)
        assert abs(float(np.dot(L[0], H[0]))) < 1e-9


@pytest.mark.parametrize("name", shots.all_plans())
def test_plans_fit_their_shot_and_keep_cameras_clear(name):
    p = shots.plan(name)
    assert np.all(np.diff(p.frames) == 1)
    assert p.cam.shape == (len(p.frames), 7) and np.isfinite(p.cam).all()
    for pid, rows in p.karts.items():
        vis = p.visible[pid]
        if not vis.any() or (p.mount is not None and p.mount[0] == pid):     # on-board: rides that kart
            continue
        d = np.linalg.norm(rows[vis, :3] - p.cam[vis, :3], axis=1)
        assert d.min() > 1.3, f"{name}: camera {d.min():.2f} m from kart {pid}"
        assert np.all(np.abs(rows[:, 8]) < 0.5), "steering stays within a front-wheel lock"


def test_overtake_lands_on_the_cue():
    p = shots.plan("race_overtake")
    R = shots.race()
    k = int(np.argmin(np.abs(p.t - shots.EV["overtake"])))
    before, after = R.order(p.sim_t[max(k - 6, 0)]), R.order(p.sim_t[min(k + 6, len(p.t) - 1)])
    assert before[0] == 3 and after[0] == 1          # your-rival leads, then your-name
