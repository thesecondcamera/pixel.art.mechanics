# Race 3, part 1 (other games break into the race, 59 karts)

Reel of 83 s, 1080 x 1920, 60 fps. 59 karts start, 25 are left. Lap times of the site's driving game and friend codes
give points (no lap 0, slowest 1 ... fastest most, 2 for each friend); whoever has points is safe here, the 34 out are
drawn among the karts at zero.

| Seconds | What happens | Out |
| --- | --- | --- |
| 0 - 4.6 | Ten karts in a triangle, one bowling ball | 10 |
| 4.6 - 11.9 | The fastest lap of all, then back through the pack to the very last: the hero | |
| 11.9 - 20 | A mouse cursor drags karts into a trash can; "Are you sure?" YES / YES | 3 |
| 20 - 31.8 | A snake of cubes: every kart it eats becomes a cube; one kart jumps it; it bites itself | 7 |
| 31.8 - 42.3 | Falling blocks; the last gap closes; eight karts complete a row: LINE CLEAR | 8 |
| 42.3 - 47.5 | The leader loses its connection ("send this to the friend who blames the lag") | 1 |
| 47.5 - 61.8 | The hero, last, has four friends, each with a power: giant, portal, rockets; the fastest still pulls away; the fourth friend presses PAUSE | |
| 61.8 - 76.3 | Who is playing all this? A cat as big as a house, with a gamepad. Then with its paws | 4 + 1 |
| 76.3 - 83 | The 25, the classification of all 59 with the points, "comment KART" | |

## Files
- `config/race3_part1.yaml`: script, clock, events, cards. Kart numbers only; names, times and friends live in `data/local/` (git-ignored).
- `pkc_anim/race3_part1.py`: 23 plans and their particles, the points, `snake()` and `cat()` (every part posed per frame, arms by two-bone IK).
- `pkc_render/game_props.py`: ball, trash can, snake, blocks, portal, rocket, cat, gamepad. All modelled in code.
- `pkc_trailer/race3_part1.py`: cursor, dialog, score, GAME OVER, LINE CLEAR, lag, the four powers, the paused world, the classification.
- `pkc_audio/race3_part1_voice.py` records, `pkc_audio/race3_part1_audio.py` mixes. The music stops while the world is paused.

Made like race 2 (docs/14_RACE2_PART1.md) with `--reel race3_part1`; 4,632 pictures.
YAML reads `yes:` as true: do not name an event like that.
