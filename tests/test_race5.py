"""Race 5, both parts: who goes out follows the classification, 48 -> 22 -> 12, and every plan is sound."""
import numpy as np
import pytest

F1 = pytest.importorskip("pkc_anim.race5_part1", reason="needs data/local", exc_type=(ImportError, FileNotFoundError))
from pkc_anim import race5_part2 as F2  # noqa: E402


def test_who_goes_out():
    O = F1.CFG["order"]; assert len(O) == 48 and F1.LEFT == O[:22] and F2.LEFT == O[:12] and F2.CFG["order"] == O
    assert set(F1.OUT_AT) == set(O[22:]) and set(F2.OUT_AT) == set(O[12:22])
    assert F1.OUT_AT[29] > F1.OUT_AT[18] > max(t for k, t in F1.OUT_AT.items() if k not in (18, 29))      # 24th, then 23rd


@pytest.mark.parametrize("F", (F1, F2))
def test_clock(F):
    s = F.CFG["shots"]; assert s[0]["t0"] == 0 and all(a["t1"] == b["t0"] and a["t1"] > a["t0"] for a, b in zip(s, s[1:])) and s[-1]["t1"] == F.CFG["duration"]
    for k, t in F.OUT_AT.items():
        name = next(x["name"] for x in s if x["t0"] <= t < x["t1"]); assert k in F.plan(name).karts, (k, name)


def test_winners_wear_their_star():
    from pkc_look import garage
    looks = {k: garage.ENTRIES[c] for k, (_, c) in F1.DRIVERS.items()}; assert {k for k, e in looks.items() if e.get("gold")} == {26, 33, 35}


@pytest.mark.parametrize("F,name", [(F, n) for F in (F1, F2) for n in F.PLANS])
def test_plan(F, name):
    p = F.plan(name); assert np.isfinite(p.cam).all() and all(np.isfinite(v).all() for v in p.karts.values()) and set(p.props["objects"]) <= set(F.PROPS)
    assert not [k for k in p.karts if F.OUT_AT.get(k, 1e9) < F.SHOT[name]["t0"] - .01 and name != "z_quiet"]
