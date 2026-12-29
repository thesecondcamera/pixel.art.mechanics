# 28. Bench reels: one real mechanism on a workshop bench

The look since 29 December 2026. `pkc_render/bench.py` holds the materials, the part tools (plate, lathe, tube, box), the workshop, the lights and the sets: `Pawl` + `Load`, `Brake`, `Pedal`, `Corner`, `Exhaust`.

A reel is `config/<name>.yaml` (script and voice) plus `pkc_anim/bench_<name>.py` (plan, build, pose, overlay, sound):

    PKC_REEL=<name> .venv/bin/python -I pkc_audio/car_habits_voice.py ALL     # voice, one request
    PKC_REEL=<name> .venv/bin/python -I pkc_audio/car_habits_cut.py           # clock
    export PKC_BENCH=<name>
    .venv/bin/python -I pkc_anim/bench_run.py --times 0,5 --samples 8 --out /tmp/x      # stills
    PKC_FRAMES=/tmp/x .venv/bin/python -I pkc_trailer/bench_reel.py --stills 0,5 /tmp/x/s
    .venv/bin/python -I pkc_anim/bench_run.py                                 # all frames, resumable
    .venv/bin/python -I pkc_audio/bench_audio.py
    .venv/bin/python -I pkc_trailer/bench_reel.py --video out.mp4 --audio renders/bench_<name>/mix.wav

The first one, the clunk, is older: plan in `pkc_anim/bench_reel.py`, run directly, `PKC_BENCH` unset, and it uses the voice of `config/park_clunk.yaml`.

Render settings: 10 samples with the denoiser. Against a 64 sample reference one frame scored 36.8 dB at 10 samples and 37.9 at 16, no visible difference, at little more than half the time. Two processes with `--threads 2 --part 0/2` and `1/2` are slightly faster than one with 4 threads.
