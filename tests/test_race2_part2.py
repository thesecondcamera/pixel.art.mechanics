"""The "Race 2, part 2" reel: timeline, eliminations, plans, script. No Blender and no roster needed."""
import re

import numpy as np
import pytest

from pkc_anim import race2_part2 as F

CFG, EV = F.CFG, F.EV


def test_shots_follow_each_other_without_gaps():
    s = CFG["shots"]
    assert s[0]["t0"] == 0 and s[-1]["t1"] == CFG["duration"] and set(F.PLANS) == {x["name"] for x in s}
    assert all(a["t1"] == b["t0"] for a, b in zip(s, s[1:]))


def test_seven_go_out_the_way_the_story_says():
    groups = [F.HIT1, F.HIT2, F.FLIPPED]; everyone = [p for g in groups for p in g]
    assert [len(g) for g in groups] == [3, 2, 2] and len(set(everyone)) == 7 and set(everyone) == set(F.OUT_AT) and len(F.LEFT) == 18
    assert not {F.HERO, F.DRIVER, F.GUNNER} & set(F.OUT_AT)


def test_the_hero_wins_and_the_tank_is_second_and_third():
    rows = F.standing(); assert [p for p, _ in rows[:3]] == [F.HERO, F.DRIVER, F.GUNNER]
    assert sorted(p for p, _ in rows) == sorted(F.DRIVERS) and [k for _, k in rows if k] == list(range(1, 19))


def test_the_place_only_gets_better_and_starts_last():
    t, p = zip(*CFG["position"]); assert list(t) == sorted(t) and list(p) == sorted(p, reverse=True) and p[-1] == 1
    assert p[0] == 25 - len(F.HIT1) - len(F.HIT2)


def test_every_elimination_shows_the_name():
    assert set(F.OUT_AT) <= {r[0] for c in CFG["cards"].values() for r in c["rows"]}


def test_nobody_races_after_going_out():
    for name, s in F.SHOT.items():
        for pid in F.plan(name).karts:
            assert pid not in F.OUT_AT or F.OUT_AT[pid] >= s["t0"], (name, pid)


@pytest.mark.parametrize("name", list(F.SHOT))
def test_plans_and_particles_are_finite(name):
    p = F.plan(name); q = F.particles(p)
    assert all(np.isfinite(v).all() for v in p.karts.values()) and np.isfinite(p.cam).all() and (np.diff(p.t) > 0).all()
    assert all(np.isfinite(o).all() for o in p.props.get("objects", {}).values()) and (q is None or np.isfinite(q.p0).all())


def test_no_participant_is_named_in_the_repository():
    with open("config/race2_part2.yaml") as f:
        text = f.read()
    names = [n for n, _ in F.CFG["everybody"].values() if not re.match(r"example-", n)]
    assert not [n for n in names if n.lower() in text.lower()]
