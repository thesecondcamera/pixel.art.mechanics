"""Race 4, part 1: the clock follows the voice, 21 go out, nobody unreadable is seen from behind."""
import numpy as np
import pytest

from pkc_anim import race4_part1 as F


def test_who_goes_out():
    assert len(F.DRIVERS) == 46 and len(F.LEFT) == 25 and len(F.OUT_AT) == 21
    assert not set(F.LEFT) & set(F.OUT_AT) and {F.GUN, F.DRV, F.SAW, F.HORSE, F.FLY, F.LAST} <= set(F.LEFT)
    t = [F.OUT_AT[k] for g in ("saws", "horses", "minigun", "clouds", "tank") for k in F.G[g]]
    assert t == sorted(t)


def test_shots_follow_each_other():
    s = F.CFG["shots"]
    assert s[0]["t0"] == 0 and all(a["t1"] == b["t0"] and a["t1"] > a["t0"] for a, b in zip(s, s[1:])) and s[-1]["t1"] == F.CFG["duration"]
    for k, t in F.OUT_AT.items():
        name = next(x["name"] for x in s if x["t0"] <= t < x["t1"])
        assert k in F.plan(name).karts, (k, name)


@pytest.mark.parametrize("name", list(F.PLANS))
def test_plan(name):
    p = F.plan(name); near = F.CFG["untagged"]
    assert np.isfinite(p.cam).all() and all(np.isfinite(v).all() for v in p.karts.values()) and set(p.props["objects"]) <= set(F.PROPS)
    for k in near:                                     # the wing with its name on it: only from the front, or far away
        if k in p.karts:
            r = p.karts[k]; d = p.cam[:, :2] - r[:, :2]; ahead = d[:, 0] * -np.sin(r[:, 3]) + d[:, 1] * np.cos(r[:, 3]); t = p.cam[:, 3:5] - p.cam[:, :2]; seen = (t * -d).sum(1) > .5 * np.linalg.norm(t, axis=1) * np.linalg.norm(d, axis=1); bad = seen & (ahead < 0) & (np.linalg.norm(d, axis=1) < 45)
            assert not bad.any(), (name, k, p.t[bad][:3])
