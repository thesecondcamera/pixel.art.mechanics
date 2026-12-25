# Race 2, part 1 (Christmas night, 50 karts)

Reel of about 75 s, 1080 x 1920, 60 fps. 50 karts start, 25 are left. Every kart wears the look its driver made on the
site (docs/13_GARAGE_KARTS.md); drivers who never customised go out first.

| Seconds | What happens | Out |
| --- | --- | --- |
| 0 - 8.5 | Down the grid, the viewer's own seat, lights out, wheel to wheel | |
| 8.5 - 23.6 | Santa takes the karts for toys (thought bubble), puts five in the sack, leaves among the stars | 5 |
| 23.6 - 41.6 | Two brothers with a friend boost each become a tank: three shots | 4 + 3 + 3 |
| 41.6 - 57 | Into a tree, an urgent stop, into the gravel, pushed out, spun out | 5 |
| 57 - 69.4 | A T-Rex: one foot, then two bites | 3 + 2 |
| 69.4 - 74.6 | The 25, the classification of all 50, "comment KART" | |

## Files
- `config/race2_part1.yaml`: script, clock, events, cards. Kart numbers only; names live in `data/local/` (git-ignored).
- `pkc_anim/race2_part1.py`: 24 plans and their particles. `act()` is the action clock (cards freeze it, impacts slow it).
- `pkc_render/xmas_props.py`: sleigh, reindeer, Santa, tank, T-Rex, toilet, decorations. `data/creatures/*.npz`: vertex tables of
  the T-Rex and the reindeer, baked by `tools/bake_creatures.py` from models by Quaternius (CC0).
- `pkc_trailer/race2_part1.py`: stars, snow, name plates, thought bubble, classification.
- `pkc_audio/race2_part1_voice.py` records, `pkc_audio/race2_part1_audio.py` mixes. Between two parts of the track a music box
  plays Jingle Bells (1857) and Silent Night (1818), both in the public domain, synthesised here.

## Make it
```
.venv/bin/python -I pkc_anim/render.py s_steal --reel race2_part1 --samples 8 --threads 1     # one shot; four processes at once
.venv/bin/python -I pkc_anim/render.py s_steal --reel race2_part1 --samples 8 --step 6 --out renders/race2_part1/anim   # every 6th frame first
.venv/bin/python -I pkc_audio/race2_part1_audio.py
.venv/bin/python -I pkc_trailer/race2_part1.py --preview 6
.venv/bin/python -I pkc_trailer/race2_part1.py --part 0/4                                     # ... 3/4, then join and add the mix
```
Frames of the preview are final frames: the second run only renders the missing ones.
About 3,750 pictures, two hours on four cores without a graphics card.

## Lessons
- Night on a phone: exposure up, a violet horizon, the moon in the picture, and a soft lamp above the camera (`fill_light`).
- `gemini-3.8-flash-tts` can hang for hours; `gemini-3.8-flash-lite-tts` takes the same directions and the same voice.
