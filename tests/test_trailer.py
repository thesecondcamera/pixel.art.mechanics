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
    race = [s for s in segs if s[3]["kind"] == "race"]
    assert len(race) == 6
    bars = cfg["music"]["bars"]
    half = 60 / cfg["music"]["bpm"] * 2                                     # half a bar
    on_bar = [min(abs(s[0] - b) for b in bars) < 1e-3 for s in race]
    on_half = [min(abs(s[0] - b - half) for b in bars) < 2e-3 for s in race]
    assert all(a or h for a, h in zip(on_bar, on_half))                     # race cuts on the music grid
    assert sum(on_bar) >= len(race) - 2                                     # mostly on bar lines


def test_events_are_ordered_and_inside_their_shots(cfg):
    ev = cfg["events"]
    shot = {s["kind"]: s for s in cfg["shots"]}
    assert list(ev["lights"]) == sorted(ev["lights"])
    demo = [ev["phone_in"], ev["click_field"], *ev["type_keys"], ev["click_post"], ev["click_follow"],
            ev["click_like"], ev["phone_out"]]
    assert demo == sorted(demo)                              # comment -> post -> follow -> like -> phone away
    assert shot["tutorial"]["t0"] <= ev["phone_in"] and ev["phone_out"] < shot["tutorial"]["t1"]
    assert ev["kart_drop"] == pytest.approx(shot["drop"]["t0"]) and ev["kart_drop"] < ev["kart_land"]
    assert shot["reveal"]["t0"] == pytest.approx(ev["drop"])
    bars = cfg["music"]["bars"]
    assert min(abs(ev["drop"] - b) for b in bars) < 1e-6     # the music drop is on a bar line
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


def test_demo_buttons_are_spoken_on_the_tap(cfg):
    ev = cfg["events"]
    parts = next(ln for ln in cfg["voice"]["lines"] if ln["id"] == "L08")["parts"]
    word = {p["text"].strip("!.").lower(): p["t"] for p in parts}
    for w, k in (("comment", "click_post"), ("follow", "click_follow"), ("like", "click_like")):
        assert 0.0 < ev[k] - word[w] < 0.35, w          # the word starts just before its tap


def test_music_window_fits_the_track(cfg):
    m = cfg["music"]
    assert m["start"] + cfg["duration"] < 174.4              # Final_Lap_Triumphs.mp3 is 174.4 s long
    bar = 4 * 60.0 / m["bpm"]
    assert all(abs((b - a) - bar) < 0.002 for a, b in zip(m["bars"], m["bars"][1:]))


def test_phone_demo_draws_every_step(cfg):
    from pkc_trailer.phone import PhoneDemo, PX, PY, PW, PH
    ev, pal = cfg["events"], cfg["palette_hex"]
    demo = PhoneDemo(ev, Image.new("RGBA", (360, 640), (40, 60, 40, 255)), "your-name", "red", pal["red"],
                     [("your-rival", "gold", pal["gold"])])
    assert PX >= ov.SAFE["left"] and PX + PW <= ov.SAFE["right"] and PY + PH <= ov.SAFE["bottom"]
    frames = []
    for t in (ev["phone_in"] + 0.5, ev["type_keys"][-1] + 0.05, ev["click_post"] + 0.3, ev["click_like"] + 0.2):
        im = Image.new("RGBA", (360, 640), (0, 0, 0, 255))
        demo.draw(im, t)
        frames.append(np.asarray(im)[PY:PY + PH, PX:PX + PW, :3].astype(int))
    for a, b in zip(frames, frames[1:]):
        assert np.abs(a - b).sum() > 0                       # each step changes the phone
    # the cursor reaches every button before its click
    for tc, (x, y) in demo.targets():
        cx, cy = demo.cursor_pos(tc)
        assert abs(cx - x) < 1.5 and abs(cy - y) < 1.5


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
