"""The Gemini take splitter: pieces separated by long pauses, short pauses inside a piece kept."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pkc_audio.vo_gemini import split, pieces  # noqa: E402


def tone(d, f=180.0, sr=24000):
    t = np.arange(int(d * sr)) / sr
    return (0.4 * np.sin(2 * np.pi * f * t)).astype(np.float32)


def sil(d, sr=24000):
    return np.zeros(int(d * sr), np.float32)


def test_split_uses_the_longest_pauses():
    # piece 1 has a short internal pause ("But this track... is empty" style), pieces apart by long pauses
    a = np.concatenate([sil(0.2), tone(0.6), sil(0.18), tone(0.4), sil(0.9), tone(0.5), sil(1.1), tone(0.7), sil(0.3)])
    parts, gaps = split(a, 24000, 3)
    lens = [len(p) / 24000 for p in parts]
    assert len(parts) == 3
    assert abs(lens[0] - (0.6 + 0.18 + 0.4 + 0.11)) < 0.05      # internal pause kept, ~0.1 s tail added
    assert abs(lens[1] - 0.61) < 0.05 and abs(lens[2] - 0.81) < 0.05
    assert min(gaps) > 0.8


def test_piece_ids_match_the_timeline():
    import yaml
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = yaml.safe_load(open(os.path.join(root, "config/trailer.yaml")))
    ids = [p for p, _ in pieces(cfg)]
    assert len(ids) == len(set(ids))
    assert {"L01", "L08b", "L08c", "L08d", "L13"} <= set(ids)


def test_transcript_comparison_ignores_case_and_punctuation_only():
    from pkc_audio.vo_check import words
    assert words("Because this is YOUR race.") == words("because this is your race")
    assert words("But this track...") != words("this track")          # a swallowed word is a mismatch
    assert words("Are you a racist?") != words("Are you a racer?")
