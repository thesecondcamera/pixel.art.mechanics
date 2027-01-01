# Pause game "Stop it in the box!" and two more hairpin quizzes

**Stop it in the box!** (10.8 s): the viewer holds the screen when the kart is inside the outline. Four levels, 1, 2, 5 and 10 positions per frame.
- `pkc_anim/pit_box.py --part 0/2 --threads 2` and `1/2`: 61 still positions, the empty box and the mask of the kart (about 20 minutes in all).
- `pkc_trailer/pit_box.py --video`: `PASS` holds the passes. Every pass must land exactly on position 30: there the outline is green and says PERFECT!, so whoever stops well sees it.
- `pkc_audio/pit_box_audio.py`: places the voice by hand. `Mix` reads the voice at 48 kHz: a 24 kHz file plays twice as fast.

**Where do you go?** (8.6 s, `crash_ahead`) and **How do you pass both?** (10.6 s, `pass_two`): method of [31](31_RAIN_AND_DEFEND.md), files with those names in `pkc_anim`, `pkc_trailer`, `pkc_audio`, `config`. No official answer for either.
- `SPOT` is where each letter rests at the end: put it on its own colour, away from where the lines cross.
- `pass_two`: Gemini laughed before "B", the audio script leaves out the first 1.16 s of that line.

**Beat the lights!** (10.7 s, `start_lights` in the same four folders): the viewer taps when the lamps go out and the frozen clock is the reaction time. Frame 0 is the wait, 1 to 40 the launch (8 minutes of render); lamps and clock are drawn in 2D. `ROUNDS` (first frame, frames between lamps, lights out) must match in trailer and audio.

Since March 2026 one tap pauses a reel: say "tap", never "hold the screen".

**How late do you brake?** (9 s, `brake_late` in the same folders): one picture every 0.45 m, from 10 to 111 (about 20 minutes of render); the three runs play them 1, 2 and 3 at a time. The counter is the distance from the nose to the last line. Render with `--frames 10,12,...` and `11,13,...` in two processes.

**How do you win this?** (9.7 s, `win_this`): the chase never stops, all 290 frames are rendered (50 minutes), the lines travel with the kart and the rival covers each move. Made to test whether the frozen world of the fast method is what holds the other quizzes back. The trailer reads four-digit names: link `f_0NNN` to `f_NNN` first.

**How do you pass all three?** (9.7 s, `pass_three`): sequel of `pass_two`, the first frozen quiz that broke out. Three rivals in a staggered row, so B weaves. 20 minutes of render. The voice script also cuts a long pause in the last line.
