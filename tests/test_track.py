"""Track QA: the racing line keeps a whole kart on drivable asphalt, away from every solid object."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pkc_sim.track_extract import load, sample

KART_HALF_W, KART_HALF_L = 0.64, 0.91   # from the kart audit (1.28 x 1.81 m)

def _track():
    return np.load("data/track/track.npz")

def test_lap_length_matches_real_circuit():
    L = float(_track()["length"])
    assert 5700 < L < 5900, L          # 1988 Monza: 5,800 m

def test_kart_footprint_on_drivable_everywhere():
    grid, drivable, _ = load("data/track"); t = _track()
    line, n, tan = t["race_line"], t["normal"], t["tangent"]
    bad = 0
    for a in (-KART_HALF_W, 0, KART_HALF_W):
        for b in (-KART_HALF_L, 0, KART_HALF_L):
            pts = line + a * n + b * tan
            bad += int((~sample(grid, drivable, pts)).sum())
    assert bad == 0, f"{bad} footprint samples off the drivable surface"

def test_offsets_within_limits():
    t = _track(); d = t["race_offset"]
    assert (d <= t["width_left"] - 1.15 + 1e-6).all() and (d >= -(t["width_right"] - 1.15) - 1e-6).all()

def test_summary_written():
    s = json.load(open("data/track/track.json"))
    assert s["racing_line_inside_bounds"] and s["min_width_m"] >= 6.0
