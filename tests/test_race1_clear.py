"""The slower second cut of "Race 1, part 1". The timeline needs the voice take, which is private, so those tests skip without it."""
import json
import os

import numpy as np
import pytest

from pkc_anim import race1 as F

if not os.path.exists(os.path.join(F.ROOT, "cache/vo_gemini/Orus/fl_race1_clear")):
    pytest.skip("no local voice take", allow_module_level=True)

from pkc_anim import race1_clear as C  # noqa: E402

CFG, TIMING = C.build_cfg()


def test_every_output_frame_has_a_picture():
    assert len(C.EDIT) == round(CFG["duration"] * 60)
    assert {n for n, _ in C.EDIT} == set(F.PLANS)


def test_positions_never_run_backwards_inside_a_shot():
    for (a, x), (b, y) in zip(C.EDIT, C.EDIT[1:]):
        assert a != b or y >= x, (a, x, y)


def test_one_voice_at_a_time():
    lines = sorted(TIMING, key=lambda x: x["t0"])
    for a, b in zip(lines, lines[1:]):
        assert a["t1"] <= b["t0"] + 0.02, (a["id"], b["id"])


def test_every_eliminated_driver_is_named_on_a_card_or_stamp():
    named = [p for c in CFG["cards"].values() for p in c["karts"]] + [s["kart"] for s in CFG["stamps"]]
    assert sorted(named) == sorted(F.OUT_AT)


def test_names_stay_long_enough_to_be_read():
    for k, c in CFG["cards"].items():
        for on in c["rows"]:
            assert c["to"] - on >= 0.9, k


@pytest.mark.parametrize("name", list(F.PLANS))
def test_resampled_plans_are_finite(name):
    p = C.plan(name)
    assert all(np.isfinite(np.asarray(v)).all() for v in p.karts.values()) and np.isfinite(p.cam).all()


def test_no_participant_name_in_public_files():
    path = os.path.join(F.ROOT, F.CFG["roster"])
    if not os.path.exists(path):
        pytest.skip("no local roster")
    with open(path) as f:
        names = [k["username"].lower() for k in json.load(f)["karts"]]
    for rel in ("config/race1_clear.yaml", "pkc_anim/race1_clear.py", "tests/test_race1_clear.py"):
        with open(os.path.join(F.ROOT, rel)) as f:
            text = f.read().lower()
        assert not [n for n in names if n in text], rel
