"""Race simulator: physical consistency, determinism, and attributes that matter without deciding everything."""
import numpy as np
import pytest

from pkc_sim import Driver, Track, simulate
from pkc_sim.race import grid_slots


@pytest.fixture(scope="module")
def track():
    return Track.load()


def field(n, spread=0.5, seed=3):
    rng = np.random.default_rng(seed)
    keys = ("top_speed", "acceleration", "handling", "stability", "overtaking")
    return [Driver(pid=i + 1, name=f"driver-{i + 1:02d}", **{k: float(x) for k, x in zip(keys, rng.uniform(-spread, spread, 5))})
            for i in range(n)]


@pytest.fixture(scope="module")
def race(track):
    return simulate(track, field(29), laps=1, seed=1)


def test_karts_never_touch(race, track):
    L = track.length
    for f in range(0, len(race.t), 2):
        s, la = race.s[f], race.lat[f]
        ds = np.abs((s[None, :] - s[:, None] + L / 2) % L - L / 2)
        dl = np.abs(la[None, :] - la[:, None])
        contact = (ds < 1.8) & (dl < 1.25)
        np.fill_diagonal(contact, False)
        assert not contact.any(), f"contact at t={race.t[f]:.2f}"
    assert race.corrections == 0                     # nobody is ever teleported backwards
    assert race.backoff < 0.05 and race.lateral_fix < 0.05   # the solver's nudges stay invisible (< 5 cm)


def test_karts_stay_on_the_track(race, track):
    """Kart centres stay at least half a kart width inside the asphalt edges (and inside the 7 m cap)."""
    for f in range(0, len(race.t), 5):
        s = race.s[f].astype(float)
        hi = np.minimum(track.sample(track.width_left, s), 7.0) - 0.62
        lo = -np.minimum(track.sample(track.width_right, s), 7.0) + 0.62
        assert np.all(race.lat[f] <= hi) and np.all(race.lat[f] >= lo), f"off track at t={race.t[f]:.2f}"


def test_everyone_finishes_and_lap_times_add_up(race):
    assert not np.isnan(race.finish_time).any()
    for i, lt in enumerate(race.lap_times):
        assert len(lt) == 1 and sum(lt) == pytest.approx(race.finish_time[i], abs=0.02)
    st = race.standings()
    assert [r["position"] for r in st] == list(range(1, 30))
    assert all(st[k]["time"] <= st[k + 1]["time"] for k in range(28))


def test_same_seed_same_race(track):
    a = simulate(track, field(8), laps=1, seed=5)
    b = simulate(track, field(8), laps=1, seed=5)
    assert [r["pid"] for r in a.standings()] == [r["pid"] for r in b.standings()]
    assert np.array_equal(a.s, b.s)


def solo_time(track, **attr):
    return simulate(track, [Driver(pid=1, name="solo", stability=1.0, **attr)], laps=1, seed=1).finish_time[0]


def test_attributes_change_pace_within_a_few_percent(track):
    base = solo_time(track)
    for k in ("top_speed", "acceleration", "handling"):
        fast, slow = solo_time(track, **{k: 1.0}), solo_time(track, **{k: -1.0})
        assert fast < base < slow, k
        assert (slow - fast) / base < 0.05, k            # one attribute never swings a lap by 5 %


def test_equal_drivers_do_not_always_finish_in_grid_order(track):
    winners = set()
    for seed in range(6):
        r = simulate(track, [Driver(pid=i + 1, name=f"d{i}") for i in range(6)], laps=1, seed=seed)
        winners.add(r.standings()[0]["pid"])
    assert len(winners) >= 2


def test_overtakes_and_events_are_consistent(race):
    ov = [e for e in race.events if e["type"] == "overtake"]
    assert ov, "a 29-kart race with mixed pace has overtakes"
    pids = set(race.pids)
    assert all(e["attacker"] in pids and e["defender"] in pids and e["attacker"] != e["defender"] for e in ov)


def test_grid_matches_the_storyboard_slots():
    s, lat = grid_slots(4)
    assert list(s) == [-12.0, -16.0, -20.0, -24.0] and list(lat) == [2.8, -2.8, 2.8, -2.8]


def test_hundreds_of_karts(track):
    r = simulate(track, field(200, seed=9), laps=1, seed=2, t_max=20.0)
    assert r.s.shape[1] == 200 and np.isfinite(r.s).all()
