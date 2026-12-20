# M2 — Pixel-art look (look-dev)

Status: **done**. The look is built and tested on stills and on a 48-frame moving shot. Nothing long
was rendered: 18 look-dev stills and 64 motion-test frames, about 10 minutes of render time in total.

![before / after](img/m2_before_after.png)

Full-size frames (1080x1920): [low rear](img/m2_low_rear_1080x1920.png),
[aerial Parabolica](img/m2_aerial_parabolica_1080x1920.png), [pit straight](img/m2_pit_straight_1080x1920.png).

## How the look is made
The 3D scene is rendered small (360x640) with Cycles; a separate pixel-art step then repaints each
frame using what the renderer knows about every pixel (distance, which object, which material, how
shiny), and the result is enlarged x3 with hard pixel edges to 1080x1920. It is not a filter over a
finished video: every surface keeps its own palette and the karts keep their own colours.

| Step | What it does | Where |
|---|---|---|
| Render | Cycles CPU, 360x640, 32 samples + denoiser, box pixel filter (one crisp sample area per pixel) | `pkc_render/lighting.py` |
| Data passes | depth, object index (surface class / kart), material index (decal, shiny parts), glossy direct | `pkc_render/passes.py` |
| Grade | OKLab: exposure, contrast, saturation, violet shadows / warm highlights, navy black level | `pkc_look/pixelart.py` |
| Surface tone | deeper asphalt, punchier kerbs, per class | `config/look.yaml` `tone` |
| Texture flattening | removes photo-texture speckle inside each surface, keeps light and shadow | `texture` |
| Sky | painted golden-hour gradient from the real camera directions: warm on the sun side, pink-lavender opposite, pixel sun disc exactly where the 3D sun is | `sky` |
| Aerial perspective | distance haze taking the colour of the sky behind it | `fog` |
| Palette | 186 colours in hand-made ramps (sky, asphalt, grass, foliage, concrete, accents, logo cyan/lavender/navy) + an automatic ramp for each of the 12 kart colours (shadows drift to violet, highlights to gold). Each surface uses only its own subset (15-73 colours) | `ramps`, `groups` |
| Dithering | ordered 4x4 Bayer, only between neighbouring colours of the same ramp; **never on username decals** | `dither` |
| Kart details | selective outline in the kart's own darkest shade; sun glints on paint, helmet, visor and metal (brightest 1.2%) | `outline`, `glint` |
| Upscale | x3 nearest neighbour | |

The post step takes 0.2-0.4 s per frame and needs no Blender (plain numpy), so the look can be tuned
again on already-rendered frames: `PKC_POST_ONLY=1 .venv/bin/python -I pkc_render/lookdev.py`.

## Engine choice: Cycles
| Engine | Result on this machine (4 vCPU, no GPU) |
|---|---|
| Cycles (CPU) | 3.2-8.8 s per frame, mean 5.5 s (18 look-dev stills); 5.2 s per frame in the moving test incl. post |
| Eevee | runs only through software OpenGL here; the first circuit frame had not finished after about 9 minutes (shader compilation), so it was stopped |

**Trailer render estimate:** 2,700 frames x 5-7 s = about 4-5.5 hours, plus about 15 minutes of
post. Fits one night. Disk: the data passes are deleted as soon as each frame is post-processed.

## Sun
Two presets were compared on all shots:
- **back** (sun ahead of the camera, azimuth 200°): orange sky with the sun disc in frame, long
  shadows toward the lens, warm rim on the karts. **Recommended default.**
- **front** (sun behind the camera, azimuth 15°): fully lit karts, lavender sky. Use for close-ups
  where the kart colour must read flat and bright.
In the trailer the sun direction can be chosen per shot (it is a lighting setting, not geometry).

## Moving test
`pkc_render/motion_test.py`: 0.8 s at 60 fps, chase camera behind the cyan kart with three karts
at 25-26 m/s on the pit straight, weaving, wheels turning, speed shake.
`renders/motion_test/side_by_side.mp4` (raw | pixel art).

| Region | pixel art: pixels that change frame to frame | raw render: pixels changing > 6/255 |
|---|---|---|
| Sky (top 20%) | 4-5% | 0% |
| Kart (follows the camera) | 36% | 34% |
| Road under the kart | 65% | 56% |

The kart, its username and its shadow stay stable from frame to frame; the change rate of the
pixel-art frames tracks real motion (the road moves at 25 m/s), not flicker. The only extra
change is a slow shimmer of the dither bands in the sky under camera shake. A direction-anchored
sky dither was tried and was much worse (36%), so the screen-space dither stays.

## Known limits / next
- Wing decal at a grazing angle (hero 3/4 shot) is not readable; the rear panel is. Already known
  from M1: in M3 the camera framing will check readability per shot and pick the readable decal.
- The pixel-art step has no motion blur by design (crisp pixels); speed comes from camera shake,
  particles and speed lines (M3).
- Particles (dust, smoke, sparks) are not in yet: M3.
