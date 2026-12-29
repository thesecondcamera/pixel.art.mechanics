# 5 dashboard lights

40.3 s, 30 fps. An explainer for people who have never seen the page: one car, five roads, one warning light per road. The car turns
to glass and shows the part that is failing.

## What was learned from the reference
A road-rules reel (42 s, 5 rules) that Simone picked. We use its structure, with our own script, car, roads, voice and look.

| In the reference | Here |
| --- | --- |
| No introduction: the first rule starts on frame 1 | "If you see this red oil can, stop the car" |
| The same car in the same place, a new road with each rule (every 4 to 10 s) | Neon city, desert, snow, tunnel, coast |
| Title top left, changing with the rule | The same, plus the light itself |
| Captions in the middle, 2 or 3 words, the spoken one coloured | The same |
| Red means no, green means go, small labels tied to the scene | The same, tied to the parts of the engine |
| Recap of the five with icons, about 4 s | "Red or flashing, stop. Yellow, check it soon." |
| Voice almost alone, -14 LUFS, no music that can be heard | Voice, low engine, small effects, no music |

## Files
| Part | File |
| --- | --- |
| Voice lines | `config/dash_lights.yaml` |
| Voice (Gemini, Orus), edit and clock | `pkc_audio/dash_lights_voice.py`, `pkc_audio/dash_lights_cut.py` |
| Effects and mix | `pkc_audio/dash_lights_audio.py` |
| Car, engine, glass | `pkc_render/glass_car.py` |
| Roads | `pkc_render/night_roads.py` |
| Plans and renderer | `pkc_anim/dash_lights.py` |
| Pixel art, captions, labels, video | `pkc_trailer/dash_lights.py` |

    .venv/bin/python -I pkc_audio/dash_lights_cut.py
    .venv/bin/python -I pkc_audio/dash_lights_audio.py
    .venv/bin/python -I pkc_anim/dash_lights.py --samples 8 --part 0/2 --threads 2     # and 1/2, resumable
    .venv/bin/python -I pkc_trailer/dash_lights.py --video out.mp4 --audio renders/dash_lights/mix.wav --palettes

The voice script also needs `pip install faster-whisper`.
