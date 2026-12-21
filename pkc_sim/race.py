"""Kart race simulation on the extracted Monza track.

Each kart is a point on the track (arc length s, lateral offset lat, speed v) with a kart-sized footprint.
Per step (60 Hz):
  speed   the kart's own speed envelope (track profile x attributes, planned braking before corners), slow
          form noise and rare mistakes (both reduced by stability), slipstream behind another kart, and car
          following: a kart that is not alongside can never get closer than `min_gap` to the one ahead.
  lateral each driver's own line around the racing line; a faster or blocked kart within attack range
          commits to a pass on the side with more room (the inside of the next corner when both fit), then
          returns to its line; lateral moves that would touch a kart alongside are refused, and karts stay
          `edge_margin` inside the track edges.
Positions, lap times, overtakes and the final standings all come out of this; nothing is drawn by lot.
Randomness (start reactions, form, mistakes) comes from `seed`: the same drivers and seed give the same race.
"""
from __future__ import annotations
import json
import math
import os
from dataclasses import asdict, dataclass, field

import numpy as np
import yaml

from pkc_sim.track import Track

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config(path=os.path.join(ROOT, "config/sim.yaml")):
    with open(path) as f:
        return yaml.safe_load(f)


@dataclass
class Driver:
    pid: int
    name: str
    color: str = "red"
    top_speed: float = 0.0       # all attributes in [-1, 1]; 0 = average
    acceleration: float = 0.0
    handling: float = 0.0
    stability: float = 0.0
    overtaking: float = 0.0
    boost: float = 0.0           # [0, 1]: temporary bonus (community events)

    def clamped(self):
        d = Driver(**asdict(self))
        for k in ("top_speed", "acceleration", "handling", "stability", "overtaking"):
            setattr(d, k, float(np.clip(getattr(d, k), -1.0, 1.0)))
        d.boost = float(np.clip(d.boost, 0.0, 1.0))
        return d


def grid_slots(n, first=12.0, row=8.0, stagger=4.0, lat=2.8):
    """Cumulative s (negative: behind the start line) and lateral offset of grid slots 0..n-1 (pole first)."""
    k = np.arange(n)
    r, c = np.divmod(k, 2)
    return -(first + r * row + c * stagger), np.where(c == 0, lat, -lat)


def wrap(d, L):
    return (d + L / 2) % L - L / 2


@dataclass
class Race:
    track: Track
    drivers: list
    laps: int
    seed: int
    t: np.ndarray                # (m,) recorded times, s (0 = lights out)
    s: np.ndarray                # (m, n) cumulative distance from the start line
    lat: np.ndarray              # (m, n)
    v: np.ndarray                # (m, n)
    yaw: np.ndarray              # (m, n) heading relative to the track direction (rad, + = toward the left)
    finish_time: np.ndarray      # (n,) NaN if not finished
    lap_times: list              # per kart: list of lap times
    events: list = field(default_factory=list)
    corrections: int = 0         # times a kart had to be moved back more than 5 cm (should stay 0)
    lateral_fix: float = 0.0     # largest sideways nudge (m) used to separate karts rubbing alongside
    backoff: float = 0.0         # largest move back (m) used to keep a kart off the one ahead

    # ---------------------------------------------------------------------------------------- queries
    @property
    def pids(self):
        return [d.pid for d in self.drivers]

    def index(self, pid):
        return self.pids.index(pid)

    def frame(self, t):
        return int(np.clip(round(np.interp(t, self.t, np.arange(len(self.t)))), 0, len(self.t) - 1))

    def at(self, t):
        """Interpolated state of every kart at time t: dict of (n,) arrays s, lat, v, yaw."""
        f = np.interp(t, self.t, np.arange(len(self.t)))
        i = int(np.clip(np.floor(f), 0, len(self.t) - 2)); a = f - i
        return {k: getattr(self, k)[i] * (1 - a) + getattr(self, k)[i + 1] * a for k in ("s", "lat", "v", "yaw")}

    def order(self, t):
        """Indices of karts in race order at time t (finished karts by finish time, then by distance)."""
        st = self.at(t)["s"]
        done = ~np.isnan(self.finish_time) & (self.finish_time <= t)
        key = np.where(done, 1e9 - np.nan_to_num(self.finish_time), st)
        return list(np.argsort(-key))

    def gaps(self, t):
        """[(index, gap to leader in s)] in race order at time t: the leader's time at each kart's position."""
        o = self.order(t)
        st = self.at(t)["s"]
        lead = self.s[:, o[0]]
        out = []
        for i in o:
            out.append((i, 0.0 if i == o[0] else float(t - np.interp(st[i], lead, self.t))))
        return out

    def standings(self):
        o = self.order(self.t[-1])
        rows = []
        for p, i in enumerate(o, 1):
            d = self.drivers[i]
            lt = self.lap_times[i]
            rows.append({"position": p, "pid": d.pid, "name": d.name, "color": d.color,
                         "time": None if np.isnan(self.finish_time[i]) else round(float(self.finish_time[i]), 3),
                         "laps": len(lt), "best_lap": round(min(lt), 3) if lt else None,
                         "overtakes": sum(1 for e in self.events if e["type"] == "overtake" and e["attacker"] == d.pid)})
        return rows

    def to_json(self, path):
        with open(path, "w") as f:
            json.dump({"laps": self.laps, "seed": self.seed, "length_m": self.track.length,
                       "drivers": [asdict(d) for d in self.drivers], "standings": self.standings(),
                       "events": self.events, "corrections": self.corrections,
                       "solver_max_nudge_m": round(max(self.lateral_fix, self.backoff), 4)}, f, indent=1)

    def save(self, path):
        """Trajectories for renderers (npz) + the summary next to it (json)."""
        np.savez_compressed(path, t=self.t, s=self.s, lat=self.lat, v=self.v, yaw=self.yaw,
                            finish_time=self.finish_time, pids=np.array(self.pids))
        self.to_json(os.path.splitext(path)[0] + ".json")


# ------------------------------------------------------------------------------------------- simulate
def envelopes(track, drivers, cfg):
    """(n, stations) speed each kart may carry at each station: attribute-scaled profile, braking planned."""
    A, P = cfg["attributes"], cfg["physics"]
    w = np.clip(np.abs(track.curvature) / 0.02, 0, 1)                     # 0 straight .. 1 tight corner
    top = np.array([1 + A["top_speed"] * d.top_speed + A["boost"] * d.boost for d in drivers])
    hand = np.array([1 + A["handling"] * d.handling for d in drivers])
    env = track.speed[None, :] * (top[:, None] * (1 - w) + hand[:, None] * w)
    brake = np.array([P["brake"] * (1 + A["braking"] * d.handling) for d in drivers])
    N = track.n
    for _ in range(2):                                                    # backward pass, twice round the lap
        for i in range(N - 1, -1, -1):
            j = (i + 1) % N
            env[:, i] = np.minimum(env[:, i], np.sqrt(env[:, j] ** 2 + 2 * brake * track.step))
    return env, brake, w


def simulate(track: Track, drivers, laps=5, seed=1, cfg=None, t_max=None, grid=None, neighbours=4,
             stop_when_finished=True, progress=False, debug=False):
    """Run a race. drivers: list of Driver in grid order (pole first) unless `grid` gives (s, lat) per kart."""
    cfg = cfg or load_config()
    P, A, R = cfg["physics"], cfg["attributes"], cfg["racing"]
    drivers = [d.clamped() for d in drivers]
    n = len(drivers)
    L = track.length
    dt = float(P["dt"])
    rng = np.random.default_rng(seed)

    attr = lambda k: np.array([getattr(d, k) for d in drivers], float)
    stab01, ovt01, hand01 = (attr("stability") + 1) / 2, (attr("overtaking") + 1) / 2, (attr("handling") + 1) / 2
    env, brake, wcorner = envelopes(track, drivers, cfg)
    acc = P["accel_max"] * (1 + A["acceleration"] * attr("acceleration"))
    vmax = P["v_max"] * (1 + A["top_speed"] * attr("top_speed") + A["boost"] * attr("boost"))
    sigma = R["form_sigma"] * (1 - A["stability"] * stab01)
    mistake_rate = R["mistake_rate"] * (1 - A["stability"] * (stab01 - 0.5) * 2)
    attack = R["attack_range"] + 5.0 * ovt01
    lat_rate = R["lateral_rate"] + 0.8 * hand01
    r0, r1 = R["reaction"]
    reaction = r0 + (r1 - r0) * (0.5 * rng.random(n) + 0.5 * rng.random(n) * (1 - stab01))
    bias = R["line_bias"] * (2 * rng.random(n) - 1)
    gap0, clear, margin = P["min_gap"], P["lateral_clear"], P["edge_margin"]
    contact_l, contact_w = P["kart_length"] + 0.15, P["kart_width"] + 0.05
    lo_st, hi_st = track.bounds(margin)

    if grid is None:
        s, lat = grid_slots(n)
    else:
        s, lat = (np.array(x, float) for x in grid)
    v = np.zeros(n); latv = np.zeros(n); form = np.zeros(n)
    mistake_until = np.full(n, -1.0)
    passing = np.full(n, -1); side = np.zeros(n); pass_t = np.zeros(n); blocked = np.zeros(n)
    finish = np.full(n, np.nan); lap_times = [[] for _ in range(n)]; last_cross = np.zeros(n)
    K = max(1, min(neighbours, n - 1))
    t_max = t_max or laps * L / 22.0 + 60.0
    T, S, LA, V, Y, events = [], [], [], [], [], []
    corrections = 0
    lateral_fix = 0.0                                        # largest sideways nudge the solver needed (m)
    backoff = 0.0                                            # largest move back the solver needed (m)
    t = 0.0
    while t < t_max:
        # ------------------------------------------------------------------ neighbours (sorted window)
        order = np.argsort(s); rank = np.empty(n, int); rank[order] = np.arange(n)
        offs = np.r_[np.arange(1, K + 1), -np.arange(1, K + 1)]
        J = order[(rank[:, None] + offs[None, :]) % n]                       # (n, 2K)
        notme = J != np.arange(n)[:, None]                                   # small fields: the window wraps
        DS = wrap(s[J] - s[:, None], L); DL = lat[J] - lat[:, None]
        active = t >= reaction

        # ------------------------------------------------------------------ longitudinal
        env_v = track.sample(env, s)
        wc = track.sample(wcorner, s)
        line = track.sample(track.race_offset, s) + bias
        lo = track.sample(lo_st, s); hi = track.sample(hi_st, s)
        behind_in_line = (DS > 0) & (DS < R["tow_range"]) & (np.abs(DL) < 0.9) & notme
        tow = R["tow_gain"] * np.max(np.where(behind_in_line, 1 - DS / R["tow_range"], 0), axis=1) * (1 - wc)
        form += -form / R["form_tau"] * dt + sigma * math.sqrt(2 * dt / R["form_tau"]) * rng.standard_normal(n)
        hit = rng.random(n) < mistake_rate * dt
        mistake_until = np.where(hit & active, t + R["mistake_time"], mistake_until)
        in_mistake = t < mistake_until
        for i in np.where(hit & active)[0]:
            events.append({"t": round(t, 3), "type": "mistake", "pid": drivers[i].pid,
                           "s": round(float(s[i] % L), 1)})
        v_des = env_v * (1 + form) * (1 + tow) * np.where(in_mistake, 1 - R["mistake_loss"], 1.0)
        alongside = (np.abs(DS) < gap0 + 0.5) & (DS < 0.05) & notme         # a kart level with or ahead of me
        squeeze = alongside & ((hi - lo)[:, None] < clear + 0.35)
        v_des = np.where(squeeze.any(axis=1), v_des * 0.95, v_des)          # no room for two: tuck in behind
        ahead = (DS > 0) & (np.abs(DL) < clear) & (DS < 30) & notme
        v_follow = np.where(ahead, v[J] + 2.0 * (DS - gap0), np.inf).min(axis=1)
        v_tgt = np.minimum(v_des, v_follow)
        blocked = np.where(v_follow < v_des - 0.3, blocked + dt, 0.0)
        a_cap = acc * np.clip(1 - (v / (vmax * (1 + tow))) ** 2, 0.05, 1)
        hard = np.where(v_follow < v_des, 3.0, 1.4)                         # closing on a kart: brake harder
        dv = np.clip(v_tgt - v, -brake * hard * dt, a_cap * dt)
        v = np.where(active, np.maximum(v + dv, 0.0), 0.0)

        # ------------------------------------------------------------------ lateral: passes
        rows = np.arange(n)
        cand_ds = np.where(ahead & (DS < attack[:, None]), DS, np.inf)
        k = np.argmin(cand_ds, axis=1); has = np.isfinite(cand_ds[rows, k])
        tgt = J[rows, k]
        want = has & active & (passing < 0) & ((v_des > v[tgt] + 0.25) | (blocked > 0.5))
        upcoming = sum(track.sample(track.curvature, s + d) for d in (20, 45, 70, 95))
        for i in np.where(want)[0]:
            j = tgt[i]
            room_l = hi[i] - (lat[j] + clear); room_r = (lat[j] - clear) - lo[i]
            if max(room_l, room_r) < 0:
                continue
            inside = 1 if upcoming[i] > 0 else -1
            if room_l >= 0 and room_r >= 0 and abs(upcoming[i]) > 0.01:
                sd = inside
            else:
                sd = 1 if room_l >= room_r else -1
            passing[i], side[i], pass_t[i] = j, sd, 0.0
            events.append({"t": round(t, 3), "type": "attack", "attacker": drivers[i].pid,
                           "defender": drivers[j].pid, "side": "left" if sd > 0 else "right",
                           "s": round(float(s[i] % L), 1)})
        lat_tgt = line.copy()
        p = np.where(passing >= 0)[0]
        if len(p):
            j = passing[p]
            pass_t[p] += dt
            lat_tgt[p] = lat[j] + side[p] * clear * 1.08
            done = wrap(s[p] - s[j], L) > gap0 + 1.0
            room = np.where(side[p] > 0, hi[p] - lat_tgt[p], lat_tgt[p] - lo[p])
            quit_ = done | (pass_t[p] > 6.0) | ((room < -0.2) & (pass_t[p] > 0.6)) | (wrap(s[j] - s[p], L) > 25)
            passing[p[quit_]] = -1
        near = (np.abs(DS) < gap0 + 0.6) & (np.abs(DL) < clear + 0.3) & notme
        push = np.where(near, -np.sign(DL + 1e-6) * (clear + 0.3 - np.abs(DL)), 0.0).sum(axis=1)
        lat_tgt = np.clip(lat_tgt + push, lo, hi)
        want_v = np.clip((lat_tgt - lat) * 2.0, -lat_rate, lat_rate)
        latv += (want_v - latv) * min(1.0, dt / 0.25)
        new_lat = np.clip(lat + latv * dt, lo, hi)
        # refuse lateral moves that would touch a kart alongside (both karts' new positions, until settled)
        side_by_side = (np.abs(DS) < gap0 + 0.4) & notme
        for _ in range(3):
            DLn = new_lat[J] - new_lat[:, None]
            touch = side_by_side & (np.abs(DLn) < clear) & (np.abs(DLn) < np.abs(DL))
            stuck = touch.any(axis=1) & (new_lat != lat)
            if not stuck.any():
                break
            new_lat = np.where(stuck, np.clip(lat, lo, hi), new_lat); latv = np.where(stuck, 0.0, latv)
        yaw = np.arctan2(latv, np.maximum(v, 0.5))
        s_prev = s
        s = s + v * dt
        lat = new_lat

        # ------------------------------------------------------------------ hard constraint: no overlap
        # resolved along the shortest way out: sideways when two karts alongside rub by millimetres, backwards
        # (the rear kart backs off, counted in `corrections`) when one would run into the other's tail
        for _ in range(3):
            DS2 = wrap(s[J] - s[:, None], L); DL2 = lat[J] - lat[:, None]
            ov = (DS2 >= 0) & (DS2 < contact_l - 1e-4) & (np.abs(DL2) < contact_w - 1e-4) & notme
            if not ov.any():
                break
            for i, c in zip(*np.where(ov)):
                j = J[i, c]
                ds_i, dl_i = wrap(s[j] - s[i], L), lat[j] - lat[i]
                if not (0 <= ds_i < contact_l - 1e-4 and abs(dl_i) < contact_w - 1e-4):
                    continue                                 # already resolved through another pair
                d_lat, d_s = contact_w - abs(dl_i) + 1e-3, contact_l - ds_i
                sg = 1.0 if dl_i >= 0 else -1.0
                done = False
                if d_lat < min(d_s, 0.25):                   # split the nudge, or give it all to the free kart
                    for fi, fj in ((0.5, 0.5), (1.0, 0.0), (0.0, 1.0)):
                        li, lj = lat[i] - sg * d_lat * fi, lat[j] + sg * d_lat * fj
                        if lo[i] - 1e-6 <= li <= hi[i] + 1e-6 and lo[j] - 1e-6 <= lj <= hi[j] + 1e-6:
                            lat[i], lat[j] = li, lj; lateral_fix = max(lateral_fix, d_lat); done = True
                            break
                if not done:
                    s[i] -= d_s                              # back off to touching distance (works across the seam)
                    v[i] = min(v[i], v[j]); backoff = max(backoff, d_s)
                    corrections += d_s > 0.05                # millimetre settles are not counted
                    if debug:
                        events.append({"t": round(t, 3), "type": "correction", "pid": drivers[i].pid,
                                       "ahead": drivers[j].pid, "ds": round(float(ds_i), 3),
                                       "dl": round(float(dl_i), 3), "lat": [round(float(lat[i]), 2), round(float(lat[j]), 2)],
                                       "lo_hi": [round(float(lo[i]), 2), round(float(hi[i]), 2)],
                                       "passing": [int(passing[i]), int(passing[j])],
                                       "latv": [round(float(latv[i]), 2), round(float(latv[j]), 2)],
                                       "v": [round(float(v[i]), 2), round(float(v[j]), 2)]})

        # ------------------------------------------------------------------ overtakes, laps, finish
        before = wrap(s_prev[J] - s_prev[:, None], L); after = wrap(s[J] - s[:, None], L)
        for i, c in zip(*np.where((before > 0) & (after <= 0) & (np.abs(after) < 10) & active[:, None])):
            j = J[i, c]
            events.append({"t": round(t + dt, 3), "type": "overtake", "attacker": drivers[i].pid,
                           "defender": drivers[j].pid, "s": round(float(s[i] % L), 1)})
        crossed = np.floor(s / L) > np.floor(s_prev / L)
        for i in np.where(crossed)[0]:                  # lap 1 is timed from lights out (standing start)
            k_lap = int(np.floor(s[i] / L))
            if k_lap < 1 or not np.isnan(finish[i]):
                continue
            tc = t + dt * (k_lap * L - s_prev[i]) / max(s[i] - s_prev[i], 1e-9)
            lap_times[i].append(round(tc - last_cross[i], 3)); last_cross[i] = tc
            events.append({"t": round(tc, 3), "type": "lap", "pid": drivers[i].pid, "lap": k_lap})
            if k_lap >= laps:
                finish[i] = tc
                events.append({"t": round(tc, 3), "type": "finish", "pid": drivers[i].pid})
        t += dt
        T.append(t); S.append(s.copy()); LA.append(lat.copy()); V.append(v.copy()); Y.append(yaw.copy())
        if progress and len(T) % 6000 == 0:
            print(f"[sim] t={t:.0f}s leader lap {np.max(s) / L:.2f}", flush=True)
        if stop_when_finished and not np.isnan(finish).any():
            break
    f32 = lambda x: np.array(x, np.float32)
    T = np.r_[0.0, np.array(T)]
    S = np.vstack([grid_slots(n)[0] if grid is None else np.array(grid[0], float), np.array(S)])
    LA = np.vstack([LA[0], np.array(LA)]); V = np.vstack([np.zeros(n), np.array(V)]); Y = np.vstack([Y[0], np.array(Y)])
    return Race(track=track, drivers=drivers, laps=laps, seed=seed, t=T, s=S, lat=f32(LA), v=f32(V), yaw=f32(Y),
                finish_time=finish, lap_times=lap_times, events=events, corrections=int(corrections),
                lateral_fix=lateral_fix, backoff=backoff)
