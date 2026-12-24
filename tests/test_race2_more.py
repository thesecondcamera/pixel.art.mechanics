"""The nine test versions of "Pick a kart": the edits fit their shots, the words do not overlap. No Blender needed."""
import os

import numpy as np
import pytest
import yaml

from pkc_anim import race2_more as M
from pkc_anim import race2_pick as P

with open(os.path.join(P.ROOT, "config/race2_more.yaml")) as f:
    ALL = yaml.safe_load(f)


def test_nine_versions_and_each_says_what_it_tests():
    assert len(ALL) == 9 and len({c["tests"] for c in ALL.values()}) == 9


@pytest.mark.parametrize("name", ALL)
def test_edit(name):
    c = ALL[name]; s = c["segs"]; ends = [x[0] for x in s[1:]] + [c["duration"]]
    assert s[0][0] == 0 and all(a[0] < b for a, b in zip(s, ends))
    for (t0, shot, a, v), t1 in zip(s, ends):
        if shot != "grid":
            f = M.plan(shot).frames / 60
            assert f[0] - 0.02 <= a and a + v * (t1 - t0) <= f[-1] + 0.25, shot      # at most a quarter of a second held
    v = [(x[0], x[0] + (x[3] - x[2]) / ((x[6] if len(x) > 6 else None) or 1.0)) for x in c["lines"]]
    assert all(a[1] <= b[0] + 0.02 for a, b in zip(v, v[1:])) and v[-1][1] <= c["duration"]
    assert c["lines"][-1][1:4] == ["B", 17.21, 20.63] and c["cta"] <= v[-1][0]       # the agreed call to action closes every version


def test_the_accident_happens_to_the_other_kart():
    p, q = M.plan("m_shark"), P.plan("k_red")
    assert np.allclose(p.karts[M.SHARK_KART], q.karts[P.RED]) and np.allclose(p.karts[P.RED], q.karts[M.SHARK_KART])
