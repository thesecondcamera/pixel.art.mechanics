# Memory game "Follow your kart"

30 s, 30 fps. Sixteen identical karts on turntables, five levels, the answer at the end. Modelled on a viral reel Simone sent (follow one light among twenty cups); own scene, words and steps.

- `pkc_trailer/spin_plan.py`: grid, turntables, steps (`LEVELS`), path of the viewer's kart. Run it to see where the kart ends. Karts keep facing forward, so every rest position looks the same.
- `pkc_anim/spin_cups.py --part 0/2 --threads 2` and `1/2`: about 100 pictures, 30 minutes. They serve ANY shuffle: for a new game with the same first step and `END` change only `LEVELS`; otherwise render `lit1`, `lit9` (and the `lit_` set) again with `--only`.
- `pkc_trailer/spin_cups.py --video`: three minutes; pictures in between come from optical flow (`pip install opencv-python-headless`).
- `pkc_audio/spin_cups_audio.py`: voice placed by hand, motor and click on every move.
