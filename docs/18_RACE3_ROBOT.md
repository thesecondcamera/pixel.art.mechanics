# Race 3, part 1, second script (four boosts build a robot)

Reel of 93.6 s, 1080 x 1920, 60 fps. It takes the place of docs/17_RACE3_PART1.md, which was refused: too many gags without
a link between them. Here one cause leads to the next, and the commentator tells it as one story. Points and draw are the same.

| Seconds | What happens | Out |
| --- | --- | --- |
| 0 - 11.7 | The grid, the lights; the engine of the pole sitter with its pistons, a flame from the exhaust; everybody starts | |
| 11.7 - 20.7 | From above to the last one: four friends, four boosts, the ground shakes | |
| 20.7 - 27.5 | The kart opens, turns and locks (legs, arms, armor, weapons): a war robot in the colors of the kart | |
| 27.5 - 31.5 | It walks over the pack | 5 |
| 31.5 - 40.4 | It throws five karts; the leaders dodge, four others are hit | 9 |
| 40.4 - 59 | It runs; the track breaks into slabs over lava: some sink, a slab tilts, a leap is too short | 10 |
| 59 - 66 | One driver with a rope pulls a rival out of the kart | 1 |
| 66 - 71.9 | Three fight for one place and do not see the rocket | 3 |
| 71.9 - 85.7 | The two brothers turn around, become a tank and clear the road | 6 |
| 85.7 - 93.6 | Robot against tank, classification with the points, "comment KART" | |

## Files
- `config/race3_robot.yaml`: script, clock, events, shots, plates. Kart numbers only; names and times are in `data/local/` (git-ignored).
- `pkc_anim/robot.py`: joints, walk, unfolding of the robot. `pkc_anim/race3_robot.py`: the 33 plans and their particles.
- `pkc_render/robot_props.py`: robot, engine, start lights, lava, slabs, cracks, rope, hat, track dressing. All modelled in code.
- `pkc_trailer/race3_robot.py`: friends and upgrades, counter, plates, captions that pop with the spoken word (`pops`).
- `pkc_audio/race3_robot_voice.py` records, `pkc_audio/race3_robot_audio.py` mixes.

## Make it
    .venv/bin/python -I pkc_anim/render.py SHOT... --reel race3_robot --samples 8 --threads 1 --prefilter FAST --out renders/race3_robot/anim
    .venv/bin/python -I pkc_audio/race3_robot_audio.py
    .venv/bin/python -I pkc_trailer/race3_robot.py --part 0/4     # to 3/4, then ffmpeg -f concat with audio/mix.wav

5,376 pictures, about three and a half hours on four cores.
