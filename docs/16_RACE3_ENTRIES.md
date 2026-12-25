# Race 3: entries open

Reel of 41.3 s, 1080 x 1920, 60 fps. It opens the entries and explains what is new on the website: the driving game, laps that become points for the race, the championship.

| Seconds | What happens |
| --- | --- |
| 0 - 3 | "You drive HERE, and it counts HERE": the game below, the race above, then the race takes the screen |
| 3 - 8.5 | Race 3 is open; comment KART |
| 8.5 - 12.3 | The website: Play, username, Start, turn the phone |
| 12.3 - 19.9 | One lap: lights, drift and boost, the line, the time |
| 19.9 - 30.3 | The board; no lap 0 points, slowest 1, up to the fastest; the start |
| 30.3 - 33.3 | A friend comments your code: two more points |
| 33.3 - 37.8 | The championship: the first 12 of every race, only for glory |
| 37.8 - 41.3 | One box is free: comment KART |

## Files
- `config/race3_open.yaml`: script, clock, events, invented karts.
- `pkc_anim/race3_open.py`: the plans of the hook, the row and the start. The grid and the friend code are those of `race2_open.py`, given this reel's clock by `configure()`.
- `pkc_trailer/film_race3.cjs`: films the real website, one frame at a time, from a local build with sample times. Output in `data/local/web/race3/` (git-ignored: real usernames can be read there).
- `pkc_trailer/race3_open.py`: pages, pointer, the game with its buttons repeated large (they follow the filmed lap), points, mix with the 3D frames.
- `pkc_audio/race3_open_voice.py` records, `pkc_audio/race3_open_audio.py` mixes.

## Make it
As in docs/14_RACE2_PART1.md, with `--reel race3_open --prefilter FAST` and the `race3_open` modules.

## Lessons
- Never drive a test lap on the live site: it stays under a real driver's name. Film a local build.
- A landscape game is a strip in a vertical video. Repeating its buttons below, large, fills the space and explains the controls.
- Words over a filmed page need a plate behind them: the page has words of its own.
