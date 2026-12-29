# 4 things your car hates

28.7 s, 30 fps, published only as a trial reel. One car, four roads, one bad habit per road; the glass car shows the damage. The last
words ("So tell them:") run into the first ones ("Riding the brakes downhill?"): the video loops. Order: brakes, fuel, engine, park; the brakes open
because the red-hot disc is the clearest first frame.

| Habit | Road | What the glass shows |
| --- | --- | --- |
| Revving a cold engine | snow | pistons and crank heat up, oil still cold in the pan |
| Always driving on empty | desert | the pump in the tank, no fuel left around it |
| Riding the brakes downhill | coast | the disc turns red |
| Only Park on a hill | neon city | the parking pawl in the teeth of its gear |

Sibling of docs/24 (dashboard lights), to compare: a subject about people instead of symbols, shorter, a headline on frame 1.

| Part | File |
| --- | --- |
| Voice lines | `config/car_habits.yaml` |
| Voice, edit and clock | `pkc_audio/car_habits_voice.py`, `pkc_audio/car_habits_cut.py` |
| Effects and mix | `pkc_audio/car_habits_audio.py` |
| Plans, renderer, tank, discs, pawl | `pkc_anim/car_habits.py` |
| Pixel art, captions, video | `pkc_trailer/car_habits.py` |

    PKC_TTS=gemini-3.8-flash-lite-tts .venv/bin/python -I pkc_audio/car_habits_voice.py ALL
    .venv/bin/python -I pkc_audio/car_habits_cut.py
    .venv/bin/python -I pkc_audio/car_habits_audio.py
    .venv/bin/python -I pkc_anim/car_habits.py --part 0/4 --threads 1     # and 1/4, 2/4, 3/4, resumable, about 40 minutes on 4 cores
    .venv/bin/python -I pkc_trailer/car_habits.py --video out.mp4 --audio renders/car_habits/mix.wav --palettes

It reuses the modules of the dashboard lights, which need `cache/vo_gemini/Orus/fl_dash_lights/clock.json` to be imported.
