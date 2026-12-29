# 27. Trial reel "Why does it go clunk?"

19.7 s, one question that starts from a sound. Reuses the glass car, gear and hook of `26_CAR_HABITS.md`; only the plan, graphics and sound are new.

    PKC_REEL=park_clunk .venv/bin/python -I pkc_audio/car_habits_voice.py ALL
    PKC_REEL=park_clunk .venv/bin/python -I pkc_audio/car_habits_cut.py
    .venv/bin/python -I pkc_audio/park_clunk_audio.py
    .venv/bin/python -I pkc_anim/park_clunk.py --part i/4 --threads 1 --out renders/park_clunk/frames
    .venv/bin/python -I pkc_trailer/park_clunk.py --video out.mp4 --audio renders/park_clunk/mix.wav

`pkc_anim/park_clunk.py` must be imported before anything that reads `car_habits`: it puts its own clock and plan there.
The last line, "Now go ask your friends:", runs into the first one, so the video loops and asks to be sent.
