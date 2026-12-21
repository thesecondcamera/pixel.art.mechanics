"""The circuit as the simulator sees it: arc length s (metres from the start line, wrapping per lap), the
racing-line offset, the track edges, curvature and the speed profile, all sampled every `step` metres
(data/track/track.npz, extracted from the Monza model)."""
from __future__ import annotations
import os
from dataclasses import dataclass

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Track:
    step: float
    length: float
    speed: np.ndarray          # m/s, reference speed profile (racing line, average kart)
    curvature: np.ndarray      # 1/m, signed
    race_offset: np.ndarray    # m, racing line lateral offset (+ = left of travel)
    width_left: np.ndarray     # m, centreline to left edge
    width_right: np.ndarray    # m, centreline to right edge

    @classmethod
    def load(cls, path=os.path.join(ROOT, "data/track/track.npz")):
        t = np.load(path)
        return cls(step=float(t["step"]), length=float(t["step"]) * len(t["speed"]),
                   speed=t["speed"].astype(float), curvature=t["curvature"].astype(float),
                   race_offset=t["race_offset"].astype(float), width_left=t["width_left"].astype(float),
                   width_right=t["width_right"].astype(float))

    @property
    def n(self):
        return len(self.speed)

    def idx(self, s):
        """Fractional station index for arc length(s) s (any lap)."""
        return (np.asarray(s, float) % self.length) / self.step

    def bounds(self, margin=0.75, ahead=60.0, behind=10.0, cap=7.0):
        """Usable lateral range per station (lo, hi) for a kart's centre: the narrowest edge over the next
        `ahead` metres (nobody commits to a stretch that is about to close), each side capped at `cap` m from
        the centreline (the width data includes escape roads and, on the pit straight, the pit lane)."""
        key = (margin, ahead, behind, cap)
        if getattr(self, "_bounds_key", None) != key:
            wl, wr = np.minimum(self.width_left, cap), np.minimum(self.width_right, cap)
            k0, k1 = int(behind / self.step), int(ahead / self.step)
            hi = np.min([np.roll(wl, -k) for k in range(-k0, k1 + 1)], axis=0) - margin
            lo = -np.min([np.roll(wr, -k) for k in range(-k0, k1 + 1)], axis=0) + margin
            # narrowing is spread backwards (<= slope m per m), so a kart is never pushed sideways faster than
            # it can steer: at 36 m/s, 0.035 m/m is 1.3 m/s
            slope = 0.035 * self.step
            for _ in range(2):
                for i in range(self.n - 1, -1, -1):
                    j = (i + 1) % self.n
                    hi[i] = min(hi[i], hi[j] + slope)
                    lo[i] = max(lo[i], lo[j] - slope)
            self._bounds, self._bounds_key = (lo, hi), key
        return self._bounds

    def sample(self, arr, s):
        """Linear interpolation of a per-station array at arc length(s) s; arr may be (n,) or (k, n) with s (k,)."""
        u = self.idx(s)
        i = np.floor(u).astype(int) % self.n
        f = u - np.floor(u)
        j = (i + 1) % self.n
        if arr.ndim == 1:
            return arr[i] * (1 - f) + arr[j] * f
        rows = np.arange(arr.shape[0])
        return arr[rows, i] * (1 - f) + arr[rows, j] * f
