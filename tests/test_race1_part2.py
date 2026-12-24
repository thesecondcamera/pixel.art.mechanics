"""The "Race 1, part 2" reel: timeline, eliminations, plans, script. No Blender and no roster needed."""
import json
import os
import re

import numpy as np
import pytest

from pkc_anim import race1 as P1
from pkc_anim import race1_part2 as F

CFG, EV = F.CFG, F.EV


def test_part_2_starts_with_who_part_1_left():
    assert F.LEFT == P1.LEFT and set(F.DRIVERS) == set(P1.LEFT)


def test_shots_are_in_order_and_only_the_photo_finish_and_the_phone_have_none():
    s = CFG["shots"]
    assert s[0]["t0"] == 0 and set(F.PLANS) == {x["name"] for x in s}
    gaps = [(a["t1"], b["t0"]) for a, b in zip(s, s[1:]) if a["t1"] != b["t0"]]
    assert len(gaps) == 1 and EV["photo"][0] - 0.05 <= gaps[0][0] and abs(gaps[0][1] - EV["soon"]) < 0.05 and EV["tour"] == EV["photo"][1]


def test_twelve_go_out_and_three_finish():
    assert len(F.OUT_AT) == 12 and set(F.LEFT) - set(F.OUT_AT) == {F.WINNER, F.RIVAL, F.NORMAL}
    order = [p for p, _ in F.standing()]
    assert order[:3] == [F.WINNER, F.RIVAL, F.NORMAL] and sorted(order) == list(range(1, 33))


def test_every_elimination_has_a_card_after_it_happens():
    rows = [(EV[k][0], p) for k, c in CFG["cards"].items() for p, _ in c["rows"]]
    assert sorted(p for _, p in rows) == sorted(F.OUT_AT) and all(F.OUT_AT[p] <= t for t, p in rows)


def test_nobody_races_after_going_out():
    for name, s in F.SHOT.items():
        for pid in F.plan(name).karts:
            assert pid not in F.OUT_AT or F.OUT_AT[pid] >= s["t0"] or name == "p2_ghost", (name, pid)      # there kart 31 runs without its driver


def test_the_backside_is_first_although_the_other_kart_is_ahead():
    p = F.plan("p2_line"); i = int(np.argmin(np.abs(p.t - float(F.act(EV["cross"]))))); ahead = F.heading_at(F.LAP)
    line = F.tp(F.LAP, 0.0)
    along = lambda q: float((np.asarray(q)[:3] - line) @ ahead)          # noqa: E731
    seat, nose = along(p.karts[F.WINNER][i]) + F.REACH, along(p.karts[F.RIVAL][i]) + F.NOSE
    assert abs(seat) < 0.1 and nose < seat - 0.15 and along(p.karts[F.RIVAL][i]) > along(p.karts[F.WINNER][i]) + 0.1


@pytest.mark.parametrize("name", list(F.SHOT))
def test_plans_and_particles_are_finite(name):
    p = F.plan(name)
    assert all(np.isfinite(v).all() for v in p.karts.values()) and np.isfinite(p.cam).all() and (np.diff(p.t) > 0).all()
    assert all(np.isfinite(o).all() for o in p.props.get("objects", {}).values()) and len(F.particles(p).t0) > 0


def test_voice_lines_do_not_overlap():
    ls = CFG["voice"]["lines"]
    for a, b in zip(ls, ls[1:]):
        assert b["t"] >= a["t1"] - 0.03, (a["id"], b["id"])


def test_no_username_in_the_public_files():
    path = os.path.join(F.ROOT, CFG["roster"])
    if not os.path.exists(path):
        pytest.skip("no roster on this machine")
    with open(path) as f:
        names = [k["username"] for k in json.load(f)["karts"]] + [CFG["friend"]["username"]]
    for p in ("config/race1_part2.yaml", "pkc_anim/race1_part2.py", "pkc_trailer/race1_part2.py", "pkc_audio/race1_part2_audio.py", "docs/09_RACE1_PART2.md"):
        with open(os.path.join(F.ROOT, p)) as f:
            text = f.read().lower()
        assert not [n for n in names if re.search(re.escape(n.lower()), text)], p
