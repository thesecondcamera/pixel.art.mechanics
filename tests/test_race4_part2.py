"""Race 4, part 2: the song leads from its first bar, 7 go out, he crosses the line in the air."""
import numpy as np
import pytest

from pkc_anim import race4_part2 as F


def test_who_goes_out():
    assert len(F.LEFT) == 18 and len(F.OUT_AT) == 7 and not set(F.LEFT) & set(F.OUT_AT) and F.LEFT[0] == F.DRV
    assert [F.OUT_AT[k] for g in ("saws", "minigun") for k in F.G[g]] == sorted(F.OUT_AT.values())
    rows = F.standing(); assert len(rows) == 25 and [p for p, _ in rows[:18]] == F.LEFT


def test_clock():
    s = F.CFG["shots"]; bar, M = F.CFG["song"]["bar"], F.CFG["M"]
    assert s[0]["t0"] == 0 and all(a["t1"] == b["t0"] and a["t1"] > a["t0"] for a, b in zip(s, s[1:])) and s[-1]["t1"] == F.CFG["duration"]
    assert F.SHOT["m_real"]["t0"] == M and abs(F.EV["launch"] - (M + 8 * bar)) < 1e-3                 # the choir and the gun, together
    for k, t in F.OUT_AT.items():
        name = next(x["name"] for x in s if x["t0"] <= t < x["t1"]); assert k in F.plan(name).karts, (k, name)


def test_he_flies_over_the_line():
    t = (F.EV["cross"] - F.EV["launch"]) * F.CLOCK[-1][2]; s, h, _ = F.air(np.array([0, t])); assert abs(s[1] - F.FIN) < .01 and 1.5 < h[1] < 3.5 and np.all(np.diff(F.act(np.linspace(0, F.CFG["duration"], 500))) > 0)


@pytest.mark.parametrize("name", list(F.PLANS))
def test_plan(name):
    p = F.plan(name)
    assert np.isfinite(p.cam).all() and all(np.isfinite(v).all() for v in p.karts.values()) and set(p.props["objects"]) <= set(F.PROPS)
    for k in F.CFG["untagged"]:                        # the wing with its name on it: only from the front, or far away
        if k in p.karts:
            r = p.karts[k]; d = p.cam[:, :2] - r[:, :2]; ahead = d[:, 0] * -np.sin(r[:, 3]) + d[:, 1] * np.cos(r[:, 3]); t = p.cam[:, 3:5] - p.cam[:, :2]; seen = (t * -d).sum(1) > .5 * np.linalg.norm(t, axis=1) * np.linalg.norm(d, axis=1); bad = seen & (ahead < 0) & (np.linalg.norm(d, axis=1) < 45)
            assert not bad.any(), (name, k, p.t[bad][:3])
