# 29. "This kart engine can toast a marshmallow"

Second version of "Why does a kart spit fire?" (docs/25), as a trial reel. The first one lost two viewers in three within 8 seconds:
the engine opened after 4 s and then the normal cycle was explained. Here the engine is already cut open on frame 1, the flame is toasting
a marshmallow, the normal cycle is gone, the request to send sits inside the gag, and "And that's how" runs into the first line.

Script `config/fire_toast.yaml`, plan `pkc_anim/bench_fire_toast.py`, engine `pkc_render/bench_engine.py` (needs `shapely`). Commands as in docs/28 with `PKC_REEL=fire_toast` and `PKC_BENCH=fire_toast`.
The flame is painted on the finished frame (`flame()`), so it can be changed without rendering again; the light it throws is in the render.
