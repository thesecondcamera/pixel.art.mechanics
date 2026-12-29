# Race 5, part 1 and part 2

A bare race: no tank, only three special powers, and only for the drivers a friend boosted (a double, a harpoon, a jet).
Everything else is racing and small tricks: a coin, a turned sign, a puddle, a fence, a die, a mirror, dust, a loose wheel.

| | Part 1 | Part 2 |
|---|---|---|
| Karts | 48 -> 22 | 22 -> 12 |
| Length | about 81 s | about 63 s |
| Config | `config/race5_part1.yaml` | `config/race5_part2.yaml` |
| Plans | `pkc_anim/race5_part1.py` | `pkc_anim/race5_part2.py` |

Shared: `pkc_anim/race5.py` (clock and config), `pkc_render/race_props.py` (props), `pkc_audio/race5_voice.py`,
`pkc_audio/race5_audio.py`, `pkc_trailer/race5.py` (graphics, photo finish, standings, covers).

Names, laps, boosts and looks are in `data/local/` (not in the repository). The song is not in the repository either.
The voice folders `fl_race5_part*` say drivers' names: do not add them.

```
.venv/bin/python -I pkc_audio/race5_voice.py 1 --all
.venv/bin/python -I pkc_anim/render.py SHOT... --reel race5_part1 --samples 5 --threads 1 --prefilter FAST --out renders/race5_part1/anim
.venv/bin/python -I pkc_audio/race5_audio.py 1
.venv/bin/python -I pkc_trailer/race5.py 1 --part 0/4        # and 1/4, 2/4, 3/4; then concat with renders/race5_part1/audio/mix.wav
```

Past winners wear the gold star with the number of the race they won (`look.star` and `gold` in the grid).
