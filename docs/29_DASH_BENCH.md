# 29. "5 dashboard lights", second version

Why: the first one (docs/24) lost 35% of its viewers in 5 seconds and another 10% in one second when the recap began; only about 22% were left when the voice asked to send it. Same voice takes, 31.2 s instead of 40.3: no recap, shorter pauses, the request to send inside the last light. No glass car: the failing part itself, in metal on the bench (docs/28).

| Light | Set in `pkc_render/bench_dash.py` | What happens |
| --- | --- | --- |
| Oil | `Crank` | sparks from the big end from frame 1 |
| Temperature | `Radiator` | the core glows, the cap flies off with the steam |
| Battery | `Charge` | the battery is innocent, the alternator stops |
| Check engine | `Cat` | misfires push fuel into the honeycomb, which glows |
| Tyre | `Soft` | the tyre flattens and bulges (shape key) |

`pkc_audio/dash_bench_cut.py` makes the voice and the clock (it needs the takes of docs/24), then the commands of docs/28 with `PKC_BENCH=dash_bench`. The icons are shared: `pkc_trailer/dash_icons.py`. Steam is drawn on the finished frames.
