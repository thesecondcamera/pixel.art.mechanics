"""Racing simulation for the Pixel Kart Championship, independent of Blender.

    from pkc_sim import Track, Driver, simulate
    race = simulate(Track.load(), drivers, laps=5, seed=1)

Results come from the simulation (attributes, start, slipstream, overtakes, mistakes), never from a draw:
the same drivers and seed always give the same race.
"""
from pkc_sim.track import Track  # noqa: F401
from pkc_sim.race import Driver, Race, simulate, load_config  # noqa: F401
