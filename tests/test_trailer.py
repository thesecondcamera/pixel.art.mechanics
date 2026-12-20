"""Trailer timeline sanity: edit coverage, events, voice placement, example handles, overlays draw."""
import os
import sys

import numpy as np
import pytest
import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_trailer import overlays as ov  # noqa: E402


@pytest.fixture(scope="module")
def cfg():
    from pkc_trailer.animatic import load_cfg
    return load_cfg()


def test_shots_cover_the_timeline(cfg):
    shots = cfg["shots"]
    assert shots[0]["t0"] == 0
    for a, b in zip(shots, shots[1:]):
        assert a["t1"] == pytest.approx(b["t0"])
    assert shots[-1]["t1"] == pytest.approx(cfg["duration"])


def test_animatic_edit_is_contiguous(cfg):
    from pkc_trailer.animatic import edit
    segs = edit(cfg)
    assert segs[0][0] == 0 and segs[-1][1] == pytest.approx(cfg["duration"])
    for a, b in zip(segs, segs[1:]):
        assert a[1] == pytest.approx(b[0]) and a[1] > a[0]
    race = [s for s in segs if s[3]["id"] == "S07"]
    assert len(race) == 6
    bars = cfg["music"]["bars"]
    assert all(min(abs(s[0] - b) for b in bars) < 1e-6 for s in race)     # race cuts on bar lines


def test_events_are_ordered_and_inside_their_shots(cfg):
    ev = cfg["events"]
    assert list(ev["lights"]) == sorted(ev["lights"])
    assert ev["first_comment"] < ev["kart_drop"] < ev["kart_land"]
    assert ev["rules_in"] < ev["rules_ticks"][0] and ev["rules_out"] <= ev["end_card"] < cfg["duration"]
    assert len(ev["rules_ticks"]) == len(cfg["rules_card"]["steps"])


def test_voice_pieces_are_in_order(cfg):
    starts = []
    for ln in cfg["voice"]["lines"]:
        starts += [p["t"] for p in ln["parts"]] if "parts" in ln else [ln["t"]]
    assert starts == sorted(starts)
    assert starts[-1] < cfg["duration"] - 1.5


def test_example_handles_can_never_be_real_accounts(cfg):
    pal = cfg["palette_hex"]
    names = [u for u, _ in cfg["demo_drivers"]]
    assert len(names) == len(set(names))
    for u, c in cfg["demo_drivers"]:
        assert "-" in u, u                 # hyphens are not allowed in Instagram usernames
        assert c in pal
    for c in cfg["rules_card"]["colors"]:
        assert c.lower() in pal


def test_overlays_draw_inside_the_frame(cfg):
    im = Image.new("RGBA", (360, 640), (0, 0, 0, 255))
    pal = cfg["palette_hex"]
    ov.comment_card(im, 2.0, "your-best-friend", "cyan", pal["cyan"])
    ov.comment_card(im, 1.0, "your-rival", "gold", pal["gold"], y=452, compact=True)
    ov.drivers_counter(im, 29)
    ov.kart_assigned(im, 1.0, "your-name", pal["red"], 1, y=446)
    ov.leaderboard(im, 2.0, [("your-name", pal["red"], "LEADER"), ("your-rival", pal["gold"], "+0.412")])
    ov.lights(im, [0, 1, 2, 3, 4], 2.5)
    ov.rules_card(im, 3.0, cfg["rules_card"], pal, [0.1, 0.5, 1.0])
    ov.slot_label(im, 0.0, (350.0, 420.0, 9.0))
    ov.tag_chip(im, (355.0, 300.0, 10.0), "your-group-chat", pal["yellow"])
    a = np.asarray(im)
    assert a[..., :3].max() > 0
    # the Reels interface covers the bottom ~140 internal px: nothing is drawn there
    assert a[ov.SAFE["bottom"] + 2:, :, :3].max() == 0
