# Race 3, part 2: robot against tank, and a jungle in between

Story by the page's owner. 25 karts start, 5 finish; the points of part 1 decide who goes out, the fewest first.

| Voice lines | What happens | Out |
| --- | --- | --- |
| a1 - a4 | The tank fires three shells; the robot knocks them away with its arms, the third with great effort | |
| b1, b2 | The tank turns round: the road goes into a jungle; 25 go in | |
| c1 | Birds, poop | 2 |
| d1, d2 | Something black in the trees: a panther, three in a row | 3 |
| e1, e2 | A bear blocks the road, then sees who is behind the karts | |
| f1, f2 | A monkey throws bananas | 3 |
| g1 | Lianas | 2 |
| g2 | The robot picks up two monkeys | |
| h1 - i2 | Fifteen come out; the robot throws the monkeys | 5 |
| k1 | The tank shoots backwards while it drives | 3 |
| k2, l1 | The robot steps on two karts: roller skates | 2 |
| m1 - m3 | The finish: it dives and wins by one finger, in slow motion | |
| n1 - n3 | Winner, the four friends, classification, "comment KART" | |

## Files
- `config/race3_jungle.yaml`: script, events, shots, plates. Every time is written `line+seconds`, so moving a line of the voice moves picture, graphics and sound with it. Kart numbers only; names are in `data/local/` (git-ignored).
- `pkc_anim/race3_jungle.py`: the 28 plans and their particles. `pkc_anim/beasts.py`: how panther, monkeys, birds and bear move.
- `pkc_render/jungle_props.py`: jungle, animals, finish arch, all modelled in code.
- `pkc_trailer/race3_jungle.py`, `pkc_audio/race3_jungle_voice.py` (records; `recut` puts wrongly cut lines together again), `pkc_audio/race3_jungle_audio.py`.

## Make it
    .venv/bin/python -I pkc_anim/render.py SHOT... --reel race3_jungle --samples 5 --threads 1 --prefilter FAST --out renders/race3_jungle/anim
    .venv/bin/python -I pkc_audio/race3_jungle_audio.py
    .venv/bin/python -I pkc_trailer/race3_jungle.py --part 0/4     # to 3/4, then ffmpeg -f concat with audio/mix.wav

5,805 pictures, about three hours on four cores. Five samples instead of eight: after the pixel-art step the two look the same (compared with 48 samples on a jungle frame).

## Virality review

Same method as docs/07_FORMATION_LAP.md, before delivery: measured as mean frame difference per half second. No score exists.

| Found on the first cut | Now |
|---|---|
| The robot is small in the first second, its head under a title | Opens near on its face while it roars, then a fast pull back to the gun of the tank |
| Nothing asks the viewer to take part early | "Robot or tank? Comment now" from second 2 |
| The podium stands still for 9 s (3 to 6) | Two more angles, the brothers and a turn round the winner (7 to 15) |
| No reason to send it | "Send it to who bet on the tank" right after the result |

Left as it is: 99 s are long for people who do not know the page; the classification stays 2.6 s.
