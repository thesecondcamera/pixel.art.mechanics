# Race 2, part 2 (the tank, and the driver in last place)

Reel of 70.6 s, 1080 x 1920, 60 fps. 25 karts start, 18 finish. Kart 37 comes from last to first with a friend boost.

| Seconds | What happens | Out |
| --- | --- | --- |
| 0 - 9.3 | The tank turns its gun on the pack: two shots | 3 + 2 |
| 9.3 - 20.4 | The driver in last place; a bear gets up in the stands and yells; the boost | |
| 20.4 - 38 | Four passes, two duels among the others, on two wheels, on the snow bank, sideways | |
| 38 - 47.1 | Face to face with the tank: three near misses | |
| 47.1 - 58.1 | The fourth shot: two flip, one flies over the tank in slow motion, across the moon | 2 |
| 58.1 - 70.6 | The line, the tank second and third, the friend, the result, "comment KART" | |

## Files
- `config/race2_part2.yaml`: script, clock, events, cards, the hero's place over time. Kart numbers only; names and the fan live in `data/local/` (git-ignored).
- `pkc_anim/race2_part2.py`: 19 plans and their particles. The tank, the pack and the throws come from `race2_part1.py`.
- `pkc_render/fan_props.py`: the bear (body, head, jaw, limbs with real joints), the stand, the crowd, the snow bank.
- `pkc_trailer/race2_part2.py`: place badge, speech bubble, shells, podium, result.
- `pkc_audio/race2_part2_voice.py` records (the fan has another voice), `pkc_audio/race2_part2_audio.py` mixes.

## Make it
As in docs/14_RACE2_PART1.md, with `--reel race2_part2 --prefilter FAST` and the `race2_part2` modules.

## Lessons
- The denoiser takes most of the time of a frame. `--prefilter FAST` saves about a third; after the pixel-art filter the picture looks the same.
- Transcribe the mixed voice track too, not only the pieces: a recorded group can be cut one word late, and every piece still sounds right on its own.
