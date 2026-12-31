# Two more hairpin quizzes: "Which line in rain?" and "How do you defend?"

Same bend and formula as [How do you pass?](29_PASS_CHOICE.md), about 15 minutes of render instead of an hour: only the chase is rendered frame by frame. When the camera is up the world stands still, so one plate and one mask of the karts are enough; the lines, the rain and the rings on the water are drawn afterwards.

| Step | Rain (10.9 s) | Defend (10.1 s) |
|---|---|---|
| Voice | `PKC_REEL=rain_line` with `car_habits_voice.py ALL`, `car_habits_cut.py` | `PKC_REEL=defend` |
| Frames | `pkc_anim/rain_line.py --part 0/2 --threads 2` and `1/2` | `pkc_anim/defend.py`, same options |
| Mix | `pkc_audio/rain_line_audio.py` | `pkc_audio/defend_audio.py` |
| Video, cover | `pkc_trailer/rain_line.py --video`, `--cover` | `pkc_trailer/defend.py` |

- New quiz: copy `defend.py` (anim, trailer), change `PTS`, `GROW`, `SAY`, `SPOT`, `TITLE`. Times are in the anim, trailer and audio files: keep them equal.
- Rain: A racing line, B wide outside, C tight inside. Usually B: the rubber on the dry line is slippery when wet.
- Defend: A block the inside, B racing line, C let them dive and cut back. Usually A in a last corner: the way out is short, so position counts more than exit speed.
- Rain take: Gemini left a breath before the last line and the automatic split went wrong; the parts were cut by hand.
