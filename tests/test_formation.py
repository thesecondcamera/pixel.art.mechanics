"""The "Formation lap" reel: timeline, freeze clock, plans, script. No Blender and no roster needed."""
import json
import os
import re

import numpy as np
import pytest

from pkc_anim import formation as F

CFG, EV = F.CFG, F.EV


def test_shots_are_contiguous_and_fill_the_reel():
    s = CFG["shots"]
    assert s[0]["t0"] == 0 and s[-1]["t1"] == CFG["duration"]
    assert all(a["t1"] == b["t0"] for a, b in zip(s, s[1:]))


def test_music_segments_fill_the_reel():
    assert sum(b - a for a, b in CFG["music"]["segments"]) == pytest.approx(CFG["duration"], abs=0.02)


def test_freezes_stop_the_action_clock():
    for a, b in F.FREEZES:
        assert F.act(a) == pytest.approx(F.act((a + b) / 2)) == pytest.approx(F.act(b))
    t = np.arange(0, CFG["duration"], 1 / 60)
    assert np.all(np.diff(F.act(t)) >= -1e-9)


@pytest.mark.parametrize("name", list(F.SHOT))
def test_plans_are_finite_and_karts_never_overlap(name):
    p = F.plan(name)
    pos = {k: np.asarray(v)[:, :3] for k, v in p.karts.items()}
    assert all(np.isfinite(v).all() for v in pos.values())
    vis = {k: np.asarray(p.visible.get(k, True)) for k in pos}
    ks = sorted(pos)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            d = np.linalg.norm(pos[a] - pos[b], axis=1)
            both = np.broadcast_to(vis[a], d.shape) & np.broadcast_to(vis[b], d.shape)
            assert not both.any() or d[both].min() > 0.9, (name, a, b)


def test_every_real_kart_is_named_on_screen():
    named = {c["kart"] for c in CFG["cards"].values()} | {p for p, *_ in F.FPV} | {p for p, *_ in F.CHASE}
    assert named >= set(CFG["real_karts"])
    assert set(CFG["damage_report"]) == set(CFG["real_karts"])


def test_voice_lines_do_not_overlap_and_words_land_on_the_taps():
    v = CFG["voice"]["lines"]
    for a, b in zip(v, v[1:]):
        assert a["t"] + a["max"] <= b["t"] + 0.02, (a["id"], b["id"])
    assert v[-1]["t"] + v[-1]["max"] <= CFG["duration"]
    t = {ln["id"]: ln["t"] for ln in v}
    assert abs(t["fl09a"] - EV["type_keys"][0]) < 0.25                    # "Comment one color" as the typing starts


def test_nothing_on_screen_can_be_mistaken_for_a_real_account_or_code():
    """Example accounts carry a hyphen (impossible on Instagram); the example code is unreadable."""
    assert "-" in CFG["new_kart"]["username"]
    assert all("-" in h for h, _ in CFG["demo_comments"])
    assert not re.fullmatch(r"PKC-[0-9A-Z]{6}", CFG["code_example"])


def test_no_participant_name_in_the_public_config():
    path = os.path.join(F.ROOT, CFG["roster"])
    if not os.path.exists(path):
        pytest.skip("no local roster")
    with open(path) as f:
        names = [k["username"].lower() for k in json.load(f)["karts"]]
    for rel in ("config/formation.yaml", "pkc_anim/formation.py", "pkc_trailer/formation.py", "pkc_audio/formation_audio.py"):
        with open(os.path.join(F.ROOT, rel)) as f:
            text = f.read().lower()
        assert not [n for n in names if n in text], rel
