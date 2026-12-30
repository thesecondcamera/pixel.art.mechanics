# Reel "How do you pass?" (A, B or C)

10.5 s, 1080 x 1920, 30 fps. Shape taken from a karting quiz reel that Simone sent on 2026-12-30 (one question fixed on screen from frame 1, three coloured lines on one hairpin, "comment A, B or C"). Our own question (an overtake, not the racing line), words, voice, track and karts.

    PKC_REEL=pass_choice .venv/bin/python -I pkc_audio/car_habits_voice.py ALL && PKC_REEL=pass_choice .venv/bin/python -I pkc_audio/car_habits_cut.py
    .venv/bin/python -I pkc_anim/pass_choice.py --part 0/2 --threads 2 --scale .6667 --samples 8      # and 1/2; about 70 minutes on 4 cores
    .venv/bin/python -I pkc_audio/pass_choice_audio.py
    .venv/bin/python -I pkc_trailer/pass_choice.py --video out.mp4

`pkc_anim/pass_choice.py` builds everything from code except the karts. New quiz on the same bend: change `PTS` (the lines), `GROW` (when each is drawn) and the words. Times are in three files: keep `GROW`, `RISE`, `TOP` and `CTA` equal.
