"""The "Pick a kart" reel (race 2): timeline, plans, texts. No Blender needed."""
import pytest

from pkc_anim import race2_pick as F

CFG, EV = F.CFG, F.EV


def test_shots_cover_the_whole_reel():
    s = CFG["shots"]
    assert s[0]["t0"] == 0 and s[-1]["t1"] == CFG["duration"]
    assert all(a["t1"] == b["t0"] for a, b in zip(s, s[1:]))


def test_only_the_white_kart_is_never_crossed_off():
    assert set(CFG["drivers"]) - set(CFG["out"]) == {5} and CFG["drivers"][5][1] == "white"
    assert EV["cross"] > max(o[0] for o in CFG["out"].values())


def test_words_do_not_overlap_and_the_call_to_action_is_the_agreed_one():
    v = CFG["voice"]["lines"]
    ends = [x["t"] + sum(b - a for a, b in x["cut"]) / x.get("tempo", 1.0) for x in v]
    assert all(e <= n["t"] + 0.02 for e, n in zip(ends, v[1:])) and ends[-1] <= CFG["duration"]
    assert v[-1]["text"] == "Comment the word kart down below, and race in a few days!"


@pytest.mark.parametrize("name", [s["name"] for s in CFG["shots"]])
def test_every_shot_has_a_plan(name):
    assert F.plan(name) is not None
