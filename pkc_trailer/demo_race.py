"""The trailer's demo race: the 29 EXAMPLE drivers of config/trailer.yaml on the simulator.

your-rival starts on pole, your-name second; the rest of the grid in list order. Attributes are small and
fixed per driver (a hash of the handle), your-name a little better at overtaking. The race is simulated,
never scripted: among a few seeds we keep the first where your-name passes your-rival for the lead on
lap 1, wherever it happens: the overtake shot's camera is placed where the simulation puts the pass.

    .venv/bin/python -I pkc_trailer/demo_race.py      # writes data/trailer/race_demo.npz + .json
"""
from __future__ import annotations
import hashlib
import json
import os
import sys

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_sim import Driver, Track, simulate  # noqa: E402

OUT = os.path.join(ROOT, "data/trailer/race_demo.npz")
KEYS = ("top_speed", "acceleration", "handling", "stability", "overtaking")
YOU, RIVAL = 1, 3                    # pids (1-based positions in demo_drivers): your-name, your-rival


def drivers(cfg):
    out = []
    for i, (u, c) in enumerate(cfg["demo_drivers"]):
        h = hashlib.sha1(u.encode()).digest()
        attr = {k: (h[n] / 255.0 * 2 - 1) * 0.35 for n, k in enumerate(KEYS)}
        if i + 1 == YOU:
            attr.update(overtaking=0.8, top_speed=0.35)
        if i + 1 == RIVAL:
            attr.update(acceleration=0.6, stability=0.5)
        out.append(Driver(pid=i + 1, name=u, color=c, **attr))
    # grid: rival on pole, you second, then the list order
    order = [RIVAL, YOU] + [d.pid for d in out if d.pid not in (YOU, RIVAL)]
    return [next(d for d in out if d.pid == p) for p in order]


def lead_pass(race, s_range=(0.0, 1e9)):
    """First overtake on lap 1 where YOU takes P1 from RIVAL inside s_range; None if it does not happen."""
    for e in race.events:
        if e["type"] == "overtake" and e["attacker"] == YOU and e["defender"] == RIVAL:
            o = race.order(e["t"] + 0.05)
            lap1 = race.at(e["t"])["s"][race.index(YOU)] < race.track.length
            if lap1 and race.drivers[o[0]].pid == YOU and s_range[0] <= e["s"] <= s_range[1]:
                return e
    return None


def main():
    with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
        cfg = yaml.safe_load(f)
    tr = Track.load()
    grid = drivers(cfg)
    for seed in range(1, 21):
        race = simulate(tr, grid, laps=1, seed=seed)            # lap 1 is identical whatever the race length
        e = lead_pass(race)
        if e:
            race = simulate(tr, grid, laps=5, seed=seed)
        print(f"[demo race] seed {seed}: lead pass {e}", flush=True)
        if e:
            os.makedirs(os.path.dirname(OUT), exist_ok=True)
            race.save(OUT)
            with open(os.path.splitext(OUT)[0] + ".json") as f:
                summary = json.load(f)
            summary["trailer"] = {"lead_pass": e, "you": YOU, "rival": RIVAL}
            with open(os.path.splitext(OUT)[0] + ".json", "w") as f:
                json.dump(summary, f, indent=1)
            print(f"[demo race] kept seed {seed}: {race.standings()[0]['name']} wins, "
                  f"{sum(x['type'] == 'overtake' for x in race.events)} overtakes -> {OUT}")
            return
    raise SystemExit("no seed gave the lead pass on lap 1; adjust the demo attributes")


if __name__ == "__main__":
    main()
