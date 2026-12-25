"""The "Race 2, part 1" reel: timeline, eliminations, plans, script. No Blender and no roster needed."""
import re

import numpy as np
import pytest

from pkc_anim import race2_part1 as F

CFG, EV = F.CFG, F.EV


def test_shots_follow_each_other_without_gaps():
    s = CFG["shots"]
    assert s[0]["t0"] == 0 and s[-1]["t1"] == CFG["duration"] and set(F.PLANS) == {x["name"] for x in s}
    assert all(a["t1"] == b["t0"] for a, b in zip(s, s[1:]))


def test_twenty_five_go_out_the_way_the_story_says():
    groups = [F.SANTA, *F.SHOTS_FIRED, F.OFF, (F.POOP,), (F.PUSHED,), F.STOMP, F.JAWS]
    everyone = [p for g in groups for p in g]
    assert [len(F.SANTA), sum(map(len, F.SHOTS_FIRED)), len(F.OFF), len(F.STOMP), len(F.JAWS)] == [5, 10, 3, 3, 2]
    assert len(set(everyone)) == len(everyone) == 25 and set(everyone) == set(F.OUT_AT) and len(F.LEFT) == 25
    assert not {F.GUNNER, F.DRIVER, F.PUSHER, F.YOU} & set(F.OUT_AT)


def test_standings_name_everybody_once():
    rows = F.standing(); run = [g for _, g in rows if g is not None]
    assert sorted(p for p, _ in rows) == list(range(1, 51)) and {p for p, g in rows if g is not None} == set(F.LEFT) and run == sorted(run)


def test_every_elimination_shows_the_name():
    seen = {r[0] for c in CFG["cards"].values() for r in c["rows"]} | {p for h in CFG["heroes"] for p in h["karts"]}
    assert set(F.OUT_AT) <= seen


def test_nobody_races_after_going_out():
    for name, s in F.SHOT.items():
        for pid in F.plan(name).karts:
            assert pid not in F.OUT_AT or F.OUT_AT[pid] >= s["t0"], (name, pid)


def test_the_foot_lands_on_the_three_and_the_jaws_close_on_the_two():
    p = F.plan("r_stomp"); i = int(np.argmin(np.abs(p.t - float(F.act(EV["stomp"]))))); foot = p.props["points"]["foot_r"][i]
    assert all(np.linalg.norm((p.karts[k][i, :3] - foot)[:2]) < 2.3 for k in F.STOMP)
    for n, name in enumerate(("r_jaw1", "r_jaw2")):
        p = F.plan(name); i = int(np.argmin(np.abs(p.t - float(F.act(EV["bite"][n]))))); assert np.linalg.norm((p.karts[F.JAWS[n]][i, :3] - p.props["points"]["mouth"][i])[:2]) < 1.2


@pytest.mark.parametrize("name", list(F.SHOT))
def test_plans_and_particles_are_finite(name):
    p = F.plan(name); q = F.particles(p)
    assert all(np.isfinite(v).all() for v in p.karts.values()) and np.isfinite(p.cam).all() and (np.diff(p.t) > 0).all()
    assert all(np.isfinite(o).all() for o in p.props.get("objects", {}).values()) and (q is None or np.isfinite(q.p0).all())


def test_no_participant_is_named_in_the_repository():
    with open("config/race2_part1.yaml") as f:
        text = f.read()
    names = [n for n, _ in F.DRIVERS.values() if not re.match(r"example-", n)]
    assert not [n for n in names if n.lower() in text.lower()]
