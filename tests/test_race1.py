"""The "Race 1, part 1" reel: timeline, eliminations, plans, script. No Blender and no roster needed."""
import json
import os
import re

import numpy as np
import pytest

from pkc_anim import race1 as F

CFG, EV = F.CFG, F.EV


def test_shots_are_contiguous_and_fill_the_reel():
    s = CFG["shots"]
    assert s[0]["t0"] == 0 and s[-1]["t1"] == CFG["duration"] < 60
    assert all(a["t1"] == b["t0"] for a, b in zip(s, s[1:]))
    assert set(F.PLANS) == {x["name"] for x in s}


def test_seventeen_go_out_and_fifteen_are_left():
    assert len(F.DRIVERS) == 32 and len(F.OUT_AT) == 17 and len(F.LEFT) == 15
    assert {p for p, *_ in F.FORMATION} == set(F.LEFT)                     # the last shot shows exactly the survivors


def test_every_elimination_is_a_card_with_the_name_after_it_happens():
    cards = [(EV[k][0], c["karts"]) for k, c in CFG["cards"].items()] + [(s["t0"], [s["kart"]]) for s in CFG["stamps"]]
    named = [p for _, ks in cards for p in ks]
    assert sorted(named) == sorted(F.OUT_AT)
    for t, ks in cards:
        assert all(F.OUT_AT[p] <= t + 1e-6 for p in ks), ks


def test_nobody_races_after_going_out():
    for name, s in F.SHOT.items():
        p = F.plan(name)
        for pid in p.karts:
            if pid in F.OUT_AT:
                assert F.OUT_AT[pid] >= s["t0"] - 1e-6 or name in ("r1_sit",), (name, pid)


def test_every_eliminated_driver_has_a_big_name_plate_or_a_card():
    shown = {p for h in CFG["heroes"] for p in h["karts"]} | {p for c in CFG["cards"].values() for p in c["karts"]}
    assert shown >= set(F.OUT_AT)


@pytest.mark.parametrize("name", list(F.SHOT))
def test_plans_and_particles_are_finite(name):
    p = F.plan(name)
    assert all(np.isfinite(np.asarray(v)).all() for v in p.karts.values()) and np.isfinite(p.cam).all()
    assert all(np.isfinite(o).all() for o in p.props.get("objects", {}).values())
    assert len(F.particles(p).t0) > 0


def test_hits_sit_on_the_beat():
    t0, beat = CFG["music"]["beat"]
    for k in ("strike", "through", "crash", "hit1", "hit2", "clang", "stamp"):
        x = (EV[k] - t0) / (beat / 2)
        assert abs(x - round(x)) * beat / 2 < 0.045, k


def test_voice_lines_are_in_order():
    v = CFG["voice"]["lines"]
    assert all(a["t"] < b["t"] for a, b in zip(v, v[1:])) and v[-1]["t"] < CFG["duration"]


def test_the_example_code_cannot_be_redeemed():
    assert not re.fullmatch(r"PKC-[0-9A-Z]{6}", CFG["code_example"])


def test_no_participant_name_in_public_files():
    path = os.path.join(F.ROOT, CFG["roster"])
    if not os.path.exists(path):
        pytest.skip("no local roster")
    with open(path) as f:
        names = [k["username"].lower() for k in json.load(f)["karts"]]
    for rel in ("config/race1.yaml", "pkc_anim/race1.py", "pkc_trailer/race1.py", "pkc_audio/race1_audio.py", "docs/08_RACE1_PART1.md"):
        with open(os.path.join(F.ROOT, rel)) as f:
            text = f.read().lower()
        assert not [n for n in names if n in text], rel
