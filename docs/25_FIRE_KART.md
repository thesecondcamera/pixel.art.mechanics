# Why does a kart spit fire?

29.9 s, 30 fps. An explainer for people who have never seen the page: a flame on frame 1, time stops, the engine opens in half, and the
fuel is followed from the intake to the end of the pipe. The last line ("And that is why") runs into the first one ("this kart spits
fire when you take your foot off the gas"), with the same camera, flame, road and engine note: the video loops.

## The mechanics
A four-stroke single with a carburettor, two cycles shown stroke by stroke (`TH` in the plans is the crank angle):

| | Foot down | Foot lifted |
| --- | --- | --- |
| Intake | throttle open, air and fuel | throttle shut, very little air, the engine still draws some fuel |
| Compression, spark | the mixture lights | the spark fires, the mixture is too poor in air to light (a misfire) |
| Power | the piston is pushed | nothing |
| Exhaust | burnt gas | the fuel leaves unburned, heats up in the pipe, burns when it meets air |

Simplified on purpose: in a real engine some air also comes from the misfired charge itself, and not every lift makes a flame. The
caption says that it is typical of race engines with a rich mixture and an open exhaust.

## Files
| Part | File |
| --- | --- |
| Voice lines | `config/fire_kart.yaml` |
| Voice (Gemini, Orus), edit and clock | `pkc_audio/fire_kart_voice.py`, `pkc_audio/fire_kart_cut.py` |
| Effects and mix | `pkc_audio/fire_kart_audio.py` |
| The engine that opens (reusable) | `pkc_render/cut_engine.py` |
| The track at night | `pkc_render/night_roads.py`, road `circuit` |
| Plans and renderer | `pkc_anim/fire_kart.py` |
| Pixel art, captions, labels, video | `pkc_trailer/fire_kart.py` |

    .venv/bin/python -I pkc_audio/fire_kart_cut.py
    .venv/bin/python -I pkc_audio/fire_kart_audio.py
    .venv/bin/python -I pkc_anim/fire_kart.py --part 0/2 --threads 2     # and 1/2, resumable, about 20 minutes on 4 cores
    .venv/bin/python -I pkc_trailer/fire_kart.py --video out.mp4 --audio renders/fire_kart/mix.wav --palettes

The boolean cuts of the engine are baked when it is built: left live, they were worked out again at every frame (8 s instead of 2).
