# Race 4, part 1: everybody against two brothers

Story by the page's owner. 46 karts start, 25 are left. Who goes out is decided by the points (lap of the driving game + 2 for each friend who commented the code): the fewest first; on equal points, who has raced for longer stays ahead.

| Voice lines | What happens | Out |
| --- | --- | --- |
| (first 1.45 s) | A glimpse of the last jump | |
| a1 - a7 | A garage, drivers on foot: they plot against two brothers; the brothers walk past and everybody pretends nothing is going on | |
| b1 | The start | |
| b2, b3 | A friend's boost: two arms with circular saws | 4 |
| b4, b5 | A friend's boost: two burning black horses pull the kart | 4 |
| b6, b7 | A friend's boost: the kart flies and has a minigun | 3 |
| b8 | Nine boosts together: the tank of the brothers | |
| c1, c2 | Two overtakes, one on two wheels | |
| d1, d2 | The road rises into a ramp, above the clouds | |
| e1 - e3 | The road of clouds melts from the back; the 25th escapes by one wheel; a road down | 5 |
| f0 - f11 | A signal, eyes under the visors; five attack the tank, one duel after the other | 5 |
| g1 - g5 | Everybody chases the tank and jumps; classification, "comment KART" | |

## Files
- `config/race4_part1.yaml`: script, events, shots, plates. No line has a time of its own: each starts `gap` seconds after the one before. Every other time is `line+seconds`, `line$+seconds` (from its end) or `line@seconds` (a second of the recorded take, whatever was cut out of it or sped up). Kart numbers only; names are in `data/local/` (git-ignored).
- `pkc_anim/race4_part1.py`: the 38 plans and their particles. `pkc_anim/pilot.py`: how a driver stands, walks and looks; eyes.
- `pkc_render/plot_props.py`: drivers on foot, open helmets, garage, saws, fire horses, jets, minigun, ramp, cloud road; modelled in code (the horses move on the gallop of `data/creatures/reindeer.npz`).
- `pkc_anim/render.py`: new, `props["ride"] = {object: kart}` bolts an object on the chassis of a kart; `--at 0.1,0.5` renders single places of a shot.
- `pkc_trailer/race4_part1.py`, `pkc_audio/race4_part1_voice.py`, `pkc_audio/race4_part1_audio.py`, `tests/test_race4_part1.py`.

## Make it
    .venv/bin/python -I pkc_anim/render.py SHOT... --reel race4_part1 --samples 5 --threads 1 --prefilter FAST --out renders/race4_part1/anim
    .venv/bin/python -I pkc_audio/race4_part1_audio.py
    .venv/bin/python -I pkc_trailer/race4_part1.py --part 0/4      # to 3/4, then ffmpeg -f concat with audio/mix.wav

## Virality review

Method: `viral-video-prediction-agent.md` (see `docs/07_FORMATION_LAP.md`): a checklist and a measure of
the movement (mean difference between frames, per half second), not a score of how many people will watch.

- Opening: the glimpse was the last duel, seen from behind the tank with little happening. It is now the
  last jump (every kart in the air over the tank), 1.45 s, with the stamp "2 BROTHERS / VS 44 KARTS".
- Garage: 2.5 s shorter. The entries reel lost most people in the first five seconds, before the action.
- No stretch without movement lasts longer than two seconds, except the talk between the brothers in the
  second duel, which is there on purpose: the danger is behind them while they speak.
- The end card comes right after the jump and the request ("COMMENT KART") stays two seconds.
- Known limit: about 110 s is long for a reel. The script has five acts and 46 drivers to show.
