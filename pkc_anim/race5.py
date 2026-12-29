"""What the two reels of race 5 share: the clock that follows the voice, the grid, the camera and light of every shot.

`Reel(1)` reads config/race5_part1.yaml. Times of the config are "line+seconds", "line@seconds of its take", "line$" its end
(see race4_part1.timeline). The helpers of race 4 (Kitbag, flip, field ...) work here as they are.
"""
from __future__ import annotations
import json
import os

import numpy as np

from pkc_anim import race3_robot as R
from pkc_anim import race4_part1 as A4
from pkc_anim.formation import everywhere, obj
from pkc_anim.motion import impact_shake
from pkc_anim.race1_part2 import _yaml
from pkc_anim.race3_part1 import laps, points
from pkc_anim.shots import ROOT, Plan, frames_of
from pkc_look import garage

N = 48


class Reel:
    def __init__(self, part):
        cfg = _yaml(f"config/race5_part{part}.yaml", {}); when = A4.timeline(cfg); gp = os.path.join(ROOT, cfg["grid"]); order = cfg["order"]
        if os.path.exists(gp):
            cfg["drivers"] = garage.use(cfg["grid"])
            with open(os.path.join(ROOT, cfg["times"])) as f:
                times = json.load(f)["times"]
        else:                                             # a fresh clone, tests: example names, plain karts, made-up laps
            cols = ("red", "blue", "yellow", "green", "orange", "purple", "cyan", "pink"); cfg["drivers"] = garage.use({"drivers": [dict(kart=i, name=f"example-{i}", color=cols[i % 8]) for i in range(1, N + 1)]}); times = [dict(name=f"example-{k}", ms=80000 + i) for i, k in enumerate(order[:26])]
        cfg["everybody"] = dict(cfg["drivers"]); cfg["friends"] = _yaml(cfg["boosts"], {k: ["friend"] for k in cfg["boosted"]}); cfg["points"] = points(cfg["drivers"], times, cfg["friends"]); cfg["laps"] = laps(cfg["drivers"], times); nick = _yaml(cfg["nicknames"], {}); spelled = _yaml(cfg["spelled"], {}); names = {f"n{i}": nick.get(i, f"Kart {i}") for i in range(1, N + 1)}
        for ln in cfg["voice"]["lines"]:
            ln["text"] = ln["text"].format(**names)
            if ln.get("caption"):
                ln["caption"] = ln["caption"].format(**{k: spelled.get(int(k[1:]), n).upper() for k, n in names.items()})
        for k in ("events", "slow", "open"):
            cfg[k] = {a: when(b) for a, b in cfg[k].items()} if isinstance(cfg[k], dict) else [when(q) for q in cfg[k]]
        cfg["music"]["clips"] = [when(q) for q in cfg["music"]["clips"]]; cfg["duration"] = round(cfg["events"]["end"], 2); S = cfg["shots"]; t0 = [when(s["t0"]) for s in S] + [cfg["duration"]]
        for i, s in enumerate(S):
            s["t0"], s["t1"] = t0[i], t0[i + 1]
        for h in cfg["heroes"]:
            h["t0"], h["t1"] = when(h["t0"]), when(h["t1"])
        out = {}
        for ks, e in cfg["outs"]:
            e = when(e); out |= dict(zip(ks, e if isinstance(e, list) else [e]))
        if part == 2:                                     # only who is still in it
            cfg["drivers"] = {k: v for k, v in cfg["drivers"].items() if k in cfg["order"][:22]}
        cfg["out_at"] = out; cfg["palette_hex"] = {k: v["hex"] for k, v in garage.ENTRIES.items()}
        self.CFG, self.EV, self.OUT, self.DRIVERS, self.when = cfg, cfg["events"], out, cfg["drivers"], when
        self.LEFT = [k for k in order if k in self.DRIVERS and k not in out]; self.SHOT = {s["name"]: s for s in S}; self.CLOCK = [tuple(x) for x in cfg["slow"]]
        self.LOOK = {k: garage.ENTRIES[c].get("look") or {} for k, (_, c) in cfg["everybody"].items()}

    def standing(self):
        """The classification: who is in, by the order of the race; then who is out, the last one first."""
        return [(p, self.CFG["points"][p]) for p in self.LEFT] + [(p, None) for p in sorted(self.OUT, key=lambda p: -self.OUT[p])]

    # ------------------------------------------------------------------------------------------ clock
    def act(self, t):
        """Output time -> action time."""
        t = np.asarray(t, float); out = t.copy()
        for a, b, v in self.CLOCK:
            out = out + (v - 1.0) * np.clip(t - a, 0.0, b - a)
        return out

    def frames(self, name):
        s = self.SHOT[name]; f, t = frames_of(s["t0"], s["t1"])
        if "standing" in self.EV:
            k = t < self.EV["standing"] + .10; f, t = f[k], t[k]                                    # the classification covers the rest
        ta = self.act(t); return f, ta, ta - self.act(s["t0"])

    def au(self, name, ev, k=None):
        """An event in the seconds of a shot."""
        e = self.EV[ev]; return float(self.act(e if k is None else e[k]) - self.act(self.SHOT[name]["t0"]))

    def alive(self, name, but=()):
        """Who is still racing when the shot begins, best first."""
        t = self.SHOT[name]["t0"]; return [k for k in self.LEFT + sorted(self.OUT, key=lambda k: -self.OUT[k]) if self.OUT.get(k, 1e9) > t and k not in but]

    # ------------------------------------------------------------------------------------------- shots
    def make(self, name, f, ta, karts, cam, shakes=(), vis=None, preset=None, bank=None, objects=None, warm=.1, sky=None, dress=True, **props):
        r = impact_shake(ta - ta[0], shakes, seed=sum(map(ord, name))); m = len(f)
        if bank is not None:
            r[:, 2] += bank
        O = {dress if isinstance(dress, str) else "dress": obj(m, np.zeros((m, 3)))} if dress else {}; O.update(objects or {}); sky = sky or {k: [[e, R._mix(a, b, warm)] for (e, a), (_, b) in zip(R.GOLDEN[k], R.EMBER[k])] for k in R.GOLDEN}
        return Plan(name, f, ta, karts, everywhere(karts, vis), cam, r, preset=preset, props=dict(objects=O, **props), look_overrides={"sky": sky})

    def heads(self, ks):
        """Open helmets, with eyes, for these karts."""
        return {f"head{k}": ("head", self.LOOK[k].get("helmet", "#F4F4F0"), self.LOOK[k].get("helmetColor", "#1A1A22")) for k in ks}

    def pilots(self, ks):
        L = self.LOOK; return {f"body{k}": ("pilot", L[k].get("base", "#8888AA"), L[k].get("lineColor", "#F4F4F0") if L[k].get("line", "none") != "none" else L[k].get("helmetColor", "#F4F4F0")) for k in ks}
