# M1 report: circuit, track and personalised kart

Status: **complete**. Everything here was rendered as cheap previews (seconds per frame). No long render
has been started (decision 6: the owner starts long renders overnight).

![kart test](img/m1_kart_test_sheet.png)

## 1. What was built

| Part | Result | Code / data |
|---|---|---|
| Circuit build | The supplied Monza GLB is split into 210 objects in 18 classes (road, kerb, barrier, stands, trees…). 54 game-editor debug cubes ("node" helpers, some sitting on the asphalt) are removed. 55 alpha cut-outs fixed (trees, fences, crowd). Grass re-shaded green. | `pkc_render/build_circuit.py` → `data/blend/circuit.blend` |
| Brand removal | All **103** real-brand textures replaced with original pixel artwork: fictional sponsors, championship branding, the secret-prize teaser, team garage boards. A build-time assertion fails if a brand image survives. | `pkc_render/signage.py`, `assets/generated/signage/` |
| Track data | Centreline, track limits, widths, minimum-curvature racing line and speed profile, from the actual drivable asphalt (barriers, walls, buildings excluded) | `pkc_sim/build_masks.py`, `pkc_sim/track_extract.py` → `data/track/track.npz` |
| Kart template | The supplied kart is kept as is and reorganised into a rig. Paint colour comes from one object property, so 12 colours or more cost nothing extra. Wheels spin and steer around their real hubs. The steering wheel turns about its column. | `pkc_render/kart_template.py` → `data/blend/kart_template.blend` |
| Username decals | White pixel lettering with a black outline and soft drop shadow, **printed** on the kart (part of the paint shader: no floating plane, no z-fighting, moves and leans with the kart). Two surfaces: **wing top** (primary) and **rear panel** (secondary). | `pkc_render/decal_text.py`, `pkc_render/kart_factory.py` |
| Floating tags | Decision 4. A 2D layer at the same pixel grid as the scene, pointer exactly above the kart. Nearest karts get the full username, others a compact `P#` chip. Tags never cover a kart or each other; if they cannot fit cleanly they are dropped. | `pkc_render/tags.py` |
| Driver (new, optional) | The kart model ships with an empty seat, which looks wrong at racing speed. I added a simple low-poly driver: dark race suit with kart-colour stripe and shoulders, helmet in the kart colour with a white centre stripe. It is a separate part of the template and can be switched off (`driver=False`). | `kart_template.build_driver` |
| Factory | `make_kart(scene, participant_id, username, color)`: one call builds a personalised, rigged kart; all karts share the meshes. | `pkc_render/kart_factory.py` |
| Tests | **21 passing**. They cover the lap length, the kart footprint on the asphalt at all 2,914 stations, the racing line inside the limits, and decals (300 random usernames: no character lost, no clipping, correct aspect). They also cover tag layout (300 random crowded scenes: no overlaps, every pointer over its kart) and the kart rig (wheels roll forward, steering and colours). | `tests/` |

![circuit previews](img/m1_circuit_previews.png)

## 2. Key numbers

| | |
|---|---|
| Lap (centreline) | **5,828.8 m** (the model is the 1988 layout, real length 5.80 km) |
| Track width | min 7.8 m, median 10.5 m; elevation range 11.3 m |
| Simulated lap (speed profile only) | 162 s, 85–130 km/h (to be calibrated in M3) |
| Kart | 1.81 × 1.28 m, wheelbase 1.00 m, 102k triangles with driver (shared between karts) |
| Decal surfaces | wing top 0.81 × 0.19 m; rear panel 0.54 × 0.16 m |
| Render cost (4 vCPU, Cycles 32 spp + denoiser, 360×640) | **5–8 s per frame** with 3 karts; 2–4 s circuit only |

## 3. Username readability

Measured letter height on screen, in internal pixels (the 360×640 image before the ×3 upscale).
✓ ≥ 6 px readable · ~ 4–6 px readable with effort · ✗ < 4 px not readable.

| Shot | Username | Camera (distance, elevation, lens) | Wing letters | Rear letters | Render |
|---|---|---|---|---|---|
| `chase15_k1` | `ab` | 3.2 m, 15°, 35 mm | 4.5 ~ | 14.6 ✓ | 6.3 s |
| `chase30_k1` | `ab` | 3.2 m, 30°, 35 mm | 8.7 ✓ | 12.6 ✓ | 5.5 s |
| `chase45_k1` | `ab` | 3.2 m, 45°, 35 mm | 12.3 ✓ | 9.9 ✓ | 5.6 s |
| `chase15_k2` | `pixel.art.mechanics` | 3.2 m, 15°, 35 mm | 2.7 ✗ | 7.6 ✓ | 5.2 s |
| `chase30_k2` | `pixel.art.mechanics` | 3.2 m, 30°, 35 mm | 5.1 ~ | 6.5 ✓ | 5.9 s |
| `chase45_k2` | `pixel.art.mechanics` | 3.2 m, 45°, 35 mm | 7.2 ✓ | 5.1 ~ | 6.2 s |
| `chase15_k3` | `the.longest_username_ever_2026` | 3.2 m, 15°, 35 mm | 1.8 ✗ | 4.5 ~ | 5.5 s |
| `chase30_k3` | `the.longest_username_ever_2026` | 3.2 m, 30°, 35 mm | 3.5 ✗ | 3.8 ✗ | 5.6 s |
| `chase45_k3` | `the.longest_username_ever_2026` | 3.2 m, 45°, 35 mm | 5.0 ~ | 3.0 ✗ | 5.7 s |
| `hero_rear34_k2` | `pixel.art.mechanics` | 2.3 m, 18°, 40 mm | 9.2 ✓ | 11.5 ✓ | 7.6 s |
| `wing_close_k3` | `the.longest_username_ever_2026` | 1.9 m, 38°, 40 mm | 8.1 ✓ | 6.1 ✓ | 6.9 s |
| `low_rear_k2` | `pixel.art.mechanics` | 1.9 m, 6°, 32 mm | 0.5 ✗ | 12.6 ✓ | 5.5 s |

What this means for the trailer:

1. **The two decals complement each other.** The wing reads from 30° and above (chase and aerial
   cameras). The rear panel reads from below 30° (low tracking shots). At least one is readable in every
   rear camera used for short and medium names.
2. **Physics sets a limit for long names.** A 30-character name on a 0.8 m wing needs the camera within
   about 2 m. Instagram allows 30 characters, so the "your username, your colour" shots (16–24 s) will
   use a framing solver (M3). For each featured kart it moves the camera close enough for ≥ 6 px
   letters, using the same measurement as this table.
3. **Wide shots never show printed names**: below 1 px. That is where floating tags take over
   (decision 4), or no names at all when the frame is busy.

## 4. Not done yet (by design)

- **The pixel-art look is M2.** These frames are raw renders at the low internal resolution, upscaled
  ×3. M2 adds the controlled palette with dithering, 1 px outlines, specular glints, temporal
  stability, per-shot sun placement (here the sun is ahead of the karts, so the rear is backlit) and a
  warmer golden-hour grade. It also benchmarks Eevee against Cycles.
- Motion: wheel spin and steering are rigged and tested, but nothing moves yet (M3: simulation and
  animatic).
- Crowds of karts: the meshes are shared, so 40 karts ≈ 4M triangles, which Cycles handles. A low-detail
  kart variant will be added only if the M3 benchmark needs it.

## 5. Decisions needed from the owner

- ~~Driver~~: owner decided to keep it.
- Still open from the plan: Instagram account type and Meta app, voice service and music, consent of the
  usernames shown in the trailer, Italian colour words, a private Git repository, the circuit's source
  URL for the credits.
