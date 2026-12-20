# PIXEL KART CHAMPIONSHIP: Phase 1–2 Report
**Asset audit · capability audit · architecture · production plan**
Status: **awaiting approval**. Nothing expensive has been rendered or built yet.

Legend used throughout:
**[CONFIRMED]** I measured or ran it in this environment · **[DOCUMENTED]** stated in vendor docs, not yet tested on your account · **[ASSUMPTION]** my estimate or inference · **[PROPOSAL]** design for your approval

---

## 0. Executive summary: what matters most

1. **The kart model is fit for purpose and properly licensed.** "Modular Go-kart" by Jungle Jim, **CC BY 4.0**, so commercial use is allowed with credit [CONFIRMED, from embedded metadata]. It is real-world scale, its parts are separate meshes, and its bodywork is flat colour, so recolouring is clean.
2. **The Monza model is usable technically but has serious rights problems.**
   - It has **no licence metadata.** The zip layout matches a Sketchfab download, and the content looks like a ripped 1988 game mod (the node is named `monza1988`, and the pit boxes carry 1988 F1 team names).
   - It carries **≈80 real trademarks**, including **tobacco (Marlboro) and alcohol (Campari, Cinzano, Peroni, Ricard…)** advertising, which is a legal problem in an Italian promotional Reel.
   - Every branded texture must be replaced, and **you must confirm the model's licence** before it appears in anything public.
3. **Username placement needs a design adjustment.** The wing is a thin plate whose rear edge is only ~4–5 cm tall. A name printed on the rear edge would be unreadable, so the name goes on the **wing's top surface** (0.87 × 0.19 m), which reads well from chase cameras 25–60° above the kart. A second copy goes on the **flat rear panel** (0.54 × 0.21 m) for low-angle shots.
4. **No GPU here** (4 vCPU, 15 GB RAM). Blender **is installable** (PyPI `bpy` 5.3.1 matches this Python 3.13, ~375 MB) [CONFIRMED available, not yet installed]. Cycles-on-CPU at pixel-art resolution is feasible but slow (≈4–11 h for 2,700 frames, an estimate). A GPU machine would cut that to minutes.
5. **Instagram:** reading comments on your own Reel through the official API is supported [DOCUMENTED]. Likes and follows **cannot be attributed to individuals** and will never be marked verified. Comment webhooks for Reels are **ambiguous in Meta's docs** and need App Review, so the design is **polling-first**.
6. **Legal:** if the account promotes a business or brand, a real prize probably makes this a **"concorso a premio" under DPR 430/2001**: ministry notice via Prema ≥15 days ahead, a 100% bond, and a notary or official at winner selection. This needs review by an Italian lawyer or agency **before** the prize is announced.

---

## 1. Asset audit

### 1.1 Files received
| File | Content |
|---|---|
| `monza-circuit-1998-layout.zip` (117 MB) | `source/monza.glb` (82.5 MB) + 99 PNG textures (duplicates of the embedded ones) |
| `modular_go-kart.glb` (8.2 MB) | Sketchfab export |
| 2 × MP4 reference Reels (720×1280, 30 fps) | **Ref A** (40 s): stylised 3D pixel-art racing explainer. **Ref B** (26 s): 3D car showcase camera work |

All files were copied into `assets_raw/` (git-ignored). The audit scripts are in `tools/`.

### 1.2 Kart: `modular_go-kart.glb`
**Structure [CONFIRMED]**
- 49 nodes, 23 meshes, 23 materials, 46 images (2048² base colour + 2048² normal per material).
- 98,426 triangles. No animations, no skin or rig.
- Hierarchy: `Sketchfab_model → *.fbx → RootNode → 23 part nodes`, one mesh each.
- Vertex attributes: POSITION, NORMAL, TANGENT, 3 UV sets.

**Scale and orientation [CONFIRMED]**
- 1 unit = 1 m. Bounds: 1.28 m wide × 0.67 m tall × 1.81 m long, which is a real kart's proportions.
- **Y-up, nose toward +Z**, wheels resting on y = 0.

**Part map** (identified from geometry bounds; to be confirmed in Blender)
| Node | Probable part | Base colour | Recolour? |
|---|---|---|---|
| `root.0.0` | main body / floor tray (23.5k tris) | red | **yes** |
| `root.0.1` | front nose / bumper | red | **yes** |
| `root.0.2` | **rear wing** (6.8k tris) | red | **yes: name decal** |
| `root.0.3` | rear engine cover / rear panel | red | **yes: secondary decal** |
| `root.6`, `root.7` | side pods | red | **yes** |
| `Steering_Wheel…` | steering wheel | red/white | optional |
| `root.0.9`, `root.0.11` | wing struts | black | no |
| `root.0.4`, `root.0.5` | side frame rails | dark metal | no |
| `root.0.6`, `Cylinder.00x`, `root.9` | axle / tubes / pedals | silver metal | no |
| `root.0.7`, `root.0.8`, `root.0.10` | front bar / hubs | black | no |
| `root.1` | seat | black | no |
| `root.2`, `root.3` | **rear wheels** (Ø 0.43 m, centre z ≈ −0.64) | black | spin |
| `root.4`, `root.5` | **front wheels** (Ø 0.375 m, centre z ≈ +0.36; wheelbase 1.0 m) | black | spin + steer |

**Materials [CONFIRMED]**
- Every texture is a **flat colour fill**, not a painted livery. That's ideal: the 7 red materials can be replaced by **one parameterised paint shader** (colour per kart).
- The 2048² normal maps on flat parts are wasted memory and will be dropped for instances. Material roughness and metalness values are sensible.

**Decal surfaces [CONFIRMED by measurement]**
| Surface | Usable size | Visible from | Verdict |
|---|---|---|---|
| Wing rear edge | 0.87 × **0.04–0.05 m** | directly behind | ✗ too thin |
| **Wing top** | **0.87 × 0.19 m** | chase cam 25–60° above | ✓ **primary name decal** |
| **Rear panel** (`root.0.3`) | 0.54 × 0.21 m, perfectly flat | low rear angles | ✓ secondary name / number |
| Side pods (outer) | 0.44 × 0.17 m | side tracking | ✓ kart number |
| Nose top | 0.99 × 0.30 m | front, aerial | ✓ kart number |

Visible wing height as the camera rises behind the kart: 5 cm at 0°, 8 cm at 15°, 11 cm at 25°, 14 cm at 40°. Hence the shot rule: **name-reveal shots use chase cameras at 25–45° elevation.**

**Problems and adjustments**
- Wheel pivots must be set to the wheel centres for rotation and steering. Node origins look like FBX import leftovers.
- 98k tris per kart is fine for 40 karts (3.9M tris), but hundreds of karts need **LODs** (~15k and ~3k tris) for distant karts.
- `doubleSided=True` on everything is harmless.
- CC BY 4.0 obliges a **credit line**: "Modular Go-kart" by Jungle Jim (sketchfab.com/jungle_jim), CC BY 4.0, modified. It goes in the Reel caption or a pinned comment.

![kart preview](img/kart_preview_decal_faces.png)
*Software preview: yellow = wing rear edge (too thin), cyan = wing top (primary decal).*

### 1.3 Circuit: `monza.glb`
**Structure [CONFIRMED]**
- **One node, one mesh** (`monza1988`) split into **210 material primitives**. Every object (road, trees, stands, signs) is merged into it, so separating them must happen **by material**.
- 151,552 triangles, 443,710 vertices. 210 materials, 203 images, mostly 128–2048 px.
- Exported with Blender glTF I/O 4.4. Uses `KHR_materials_specular`.

**Scale and orientation [CONFIRMED]**
- 1 unit = 1 m. Checks: the banked oval measures ≈4.3 km around (the real one is 4.25 km), and the kart sits at the same scale.
- Raw vertices are **Z-down**; the node rotation converts them to glTF Y-up, so Blender imports upright.
- The whole scene is 4.6 × 4.5 km, including distant backdrop panoramas (`bka`, `bkb`). The road course spans ≈2.3 × 1.4 km.

**It's actually the 1988 layout, not 1998:** the node is named `monza1988`, and the pit boxes are labelled with 1988 teams (EuroBrun, Zakspeed, Coloni, AGS, Larrousse…). That doesn't matter visually.

**Content by material class**
- **Drivable asphalt:** `road1`, `rdax1`, `road2_y1/y2`, `road3`, `roadgrd1`. Pit lane: `psroad`, `roadgar`.
  - Kerbs: `rmbl1/2`. Gravel traps: `grvl`. The old banked oval: `road_oval`, `oval_conc`.
  - A **"junior" infield loop, the paddock tarmac and access roads use the same road material**, so the racing line must be built along the selected loop, not "all asphalt".
- **Barriers:** tyre walls (`twall01-04`), guardrails (`gurdrc`, `grdr*`), concrete walls (`cmwl*`), catch fences (`fence01`).
- **Buildings and stands:** grandstands (`stang*`, `aa3-*`, `standtop`), pit garages, tents, marshal posts, light poles, a bridge (`col_brdg2`).
- **Vegetation:** ~13k tris of **photo billboard trees** (`tree02-09`, `treewalla`), plus grass and grass berms.
- **Crowd:** cut-out **photographs of real people** (`people01-03`, `people_stand02`).

![annotated map](img/monza_map_annotated.png)
*True top view, clockwise. Corners were identified from geometry and match the real layout.*

**Problems found and required fixes**
| # | Problem | Severity | Fix [PROPOSAL] |
|---|---|---|---|
| C1 | **Licence unknown**, likely a game rip | **Blocker for publishing** | You confirm the source and licence. If it's non-commercial or unclear, we need a licensed substitute |
| C2 | **≈80 real brands**: Marlboro (tobacco), Campari, Cinzano, Peroni, Ricard, Pinot, Tocai (alcohol), Agip, Shell, Esso, Q8, Pirelli, Fiat, Alfa, Lancia, Ferrari, Renault, Citroën, Goodyear, Coca-Cola, Longines, Bosch…, plus 17 F1 team names on pit boxes. Even a **kerb texture** (`rmbl1`) carries the Marlboro chevron | **Blocker** | Automated texture swap: every `logo*`, `*_box`, `grdr_*`, `rmbl1` and `bbrdback` texture is replaced by **original pixel-art boards** (PIXEL KART, PIXEL.ART.MECHANICS, "MOST WANTED DRIVER", "THE PADDOCK IS GROWING"…). That turns a liability into branding |
| C3 | **All 210 materials are OPAQUE, but 54 textures rely on alpha cut-outs**: trees, fences, crowds, marshals, windows | High | Per-material whitelist set to alpha clip / alpha hashed. *Not* a blanket fix: `garagewall01` and `RATL_MAINGRASS` use alpha for other data and would vanish |
| C4 | Trees are 2D billboards, so they look flat in low or close shots | Medium (brief: "must not look flat") | Keep the billboards for the distance. Scatter **3D low-poly stylised trees** (Blender geometry nodes) at billboard positions near camera paths. This augments the model; it doesn't recreate it |
| C5 | Low-res 1990s textures (128–1024 px) | Low (pixel art hides it) | Palette mapping makes texture resolution almost irrelevant; hero areas get new pixel textures |
| C6 | Crowd = photos of real people | Low | Replace with generic pixel-art crowd sprites (no likeness issues, on-style) |
| C7 | One merged mesh | Medium | Blender script splits it by material class into collections (road, kerb, barrier, building, vegetation, crowd, signs, backdrop) for lighting, render layers and collision |
| C8 | No start lights gantry or grid boxes suitable for karts | Low | New props: light gantry, kart grid slots painted on the pit straight |
| C9 | Karts on an F1-sized track: a 5.8 km lap takes ~3 min at kart speeds | Design | The trailer uses short sections. Episode races run sim laps with a highlights edit (see §3) |

### 1.4 Racing trajectories: how karts stay on the track [PROPOSAL]
1. Rasterise only the race-loop asphalt and kerbs at 0.5 m/px. Then skeletonise, chain into a loop guided by ~12 waypoints (one per corner), and fit a periodic spline. Exclude the junior loop, paddock and oval.
2. Every 1 m, cast rays left and right to the asphalt edge to get **track width**, and down onto the mesh to get **height, banking and pitch**.
3. Compute a **minimum-curvature racing line** inside the boundaries, then a speed profile (lateral and longitudinal grip limits per kart).
4. Karts live in track coordinates (distance *s*, lateral offset *d*), with *d* hard-clamped inside the asphalt minus half a kart width. That makes it **geometrically impossible to cross a barrier**: barriers sit outside the asphalt edge. A QA script re-checks every frame of every kart.

### 1.5 Reference videos
- **Ref A is the visual target.**
  - Measured: an internal resolution of ≈240 px wide upscaled, **ordered Bayer dithering**, and a posterised palette dominated by navy/indigo shadows (#040918, #265b93, #3b2760), purple, orange and cyan accents.
  - Hatched shading, bloom, and a **crisp pixel-font HUD** with dark translucent panels and an orange accent bar.
- **Ref B is the camera grammar:** low wide tracking, side-on telephoto, rear-wheel close-ups, rear three-quarter hero shots.
- **Art-direction conflict to resolve:** Ref A is a *night* look, but the brief asks for *direct sunlight, dust lit by the sun*.
  - My proposal: **golden hour**. A low warm sun gives long shadows, glowing dust and hot rim light on bodywork.
  - The palette maps shadows into Ref A's indigo/purple and highlights into orange/gold. That keeps Ref A's colour identity and satisfies the sunlight requirement.
  - The secret-prize scene stays dark and void-like.

*(Reference frames kept out of this public repository: third-party content.)*

---

## 2. Installed skills and tools audit

### 2.1 Environment [CONFIRMED]
| Item | Status |
|---|---|
| Machine | 4 vCPU, 15 GB RAM, **no GPU**, ~60 GB free disk. **Ephemeral cloud container**: work must be pushed to git to persist |
| OS / Python / Node | Ubuntu 24.04 · Python 3.13.18 (numpy, Pillow, requests) · Node 22 + npm |
| **Blender** | **Not installed.** `bpy` **5.3.1** on PyPI matches Python 3.13 (I downloaded and deleted a test wheel, 374 MB). Cycles CPU will work headless |
| Eevee headless | **Unverified:** Mesa GL drivers are present but libEGL is missing. It would need extra apt packages plus a benchmark; expect slow software rendering |
| Headless browser | Playwright + Chromium: **WebGL2 works** (SwiftShader, software). Usable for fast animatics and HTML/CSS broadcast graphics |
| FFmpeg 6.1.1 | libx264, libx265, AAC, Opus, ProRes; filters `loudnorm`, `ebur128`, `sidechaincompress` ✓ |
| ImageMagick | ✓ |
| Databases | psql client and redis-server present. **No Postgres server**: use SQLite for development; production needs a hosted Postgres |
| Installed by me, for the audit | `pygltflib`, `trimesh` (pure-Python glTF readers; needed because Blender isn't available) |
| Missing | scipy and scikit-image (track skeleton), any TTS engine, audio libraries; all pip-installable when needed |
| Network allowlist | GitHub, PyPI, npm, Google Fonts, `*.googleapis.com` ✓ · **Blocked:** graph.instagram.com, graph.facebook.com, ElevenLabs, Freesound, blender.org, Hugging Face |

### 2.2 Claude Code skills (documentation read)
| Skill | Verified capability | Intended use here |
|---|---|---|
| **pixelfx** (MIT) | Library of 244 pixel-art effects as code: fire, explosions, impacts, sparks, dust, weather, UI, pickups, transitions. Renders colour and additive-light buffers at any pixel resolution; Node only (cloned from GitHub) | 2D FX layer at internal resolution: kerb sparks, dust puffs, impact flashes, the **gold shimmer on the secret prize**, speed lines, wipe transitions, light-gantry glow |
| **codixel** (MIT) | Pixel-art core: quantize to palette, dither, resize, outline, sprite sheets, GIFs; reference-image-to-pixel workflow | Palette design and testing, UI sprites (flags, light icons, trophy silhouette), the crowd sprites that replace the real-people photos |
| **instagram-agent** (13 sub-skills) | `ig-reel` hook scoring + **beat timer (ran it on your script ✓)**; `ig-caption` (caption, hashtags, lint); `ig-human` (de-AI copy); `ig-reply` / `ig-dm` (reply and DM templates); `ig-story`; `ig-plan`; `ig-audit` | Caption + CC BY credit line, kart-assignment reply templates, referral DM wording, Story sequences ("RECRUITMENT KING"), episode calendar, post-episode analytics |
| **instagram** plugin + Instagram MCP connector | Connector configured but **failed to connect** (proxy blocked the host) | Not usable this session. The production backend talks to Meta directly anyway |
| **meshy-3d-generation** | AI 3D model generation via Meshy CLI; needs a Meshy account and its API host (probably blocked) | *Optional*: secret-prize silhouette prop, stylised 3D trees. Can be modelled procedurally in Blender instead |
| data:* / dataviz | Dashboards and charts | Championship analytics, engagement-vs-results fairness monitoring |
| xlsx / docs / pdf | Spreadsheet and document output | Roster exports; draft official rules (regolamento) **for lawyer review** |
| claude-artifacts | Private web pages | Optional private page for this report, later the organiser dashboard |
| code-review / security-review | Review passes | Required before the Meta integration (tokens, webhooks) goes live |
| Not relevant | unity, mesh (AEC), prompt-master, morning, widgets | Not loaded |

### 2.3 Missing capabilities and the best alternative
| Need | Gap | Alternative |
|---|---|---|
| GPU rendering | No GPU | (a) your GPU PC via Remote Control, (b) a cloud GPU, (c) Cycles CPU here at pixel resolution (slow but viable) |
| AI voice acting | No TTS, voice hosts blocked | **ElevenLabs** (v3 audio tags such as [excited] or [whispers] give real acting) with your account: I'd need the API host allowed + a key via the secure credential form. Fallback: open-source TTS (noticeably weaker acting) or a human VO artist |
| Music | No licensed library reachable | (a) your Epidemic or Artlist track, (b) **an original track composed in code** (synthwave/chiptune fits the pixel look; no licence risk) |
| SFX | Freesound blocked | **Procedural audio driven by the simulation**: 2-stroke engine synthesis from each kart's RPM, Doppler on passes, tyre squeal from slip, starter, gearshift. Synced by construction. Crowd beds: synthesised, or CC0 files you supply |
| Instagram API | Blocked here; container is ephemeral | The backend must run on a persistent host anyway (§5) |

### 2.4 Recommended workflow
Python is the backbone: simulation, database, scoring, pixel post-processing and audio. **Blender (`bpy`)** handles 3D. **Headless Chromium** renders the broadcast graphics (HTML/CSS → PNG sequences) and quick WebGL animatics. **FFmpeg** handles assembly and QA. Each stage reads and writes plain files (JSON/CSV/Parquet/EXR/PNG/WAV), so every stage can be re-run independently and reused for every episode.

---

## 3. Technical architecture [PROPOSAL]

```
pkc/
  config/          YAML: palette, scoring, referral, prize, render, instagram (versioned)
  pkc_core/        domain logic: registration, colour parser, scoring, referral, episodes (pure Python, unit-tested)
  pkc_db/          SQLAlchemy models + Alembic migrations (SQLite dev / Postgres prod)
  pkc_instagram/   Meta Graph client, OAuth, encrypted token store, comment poller, optional webhook receiver
  pkc_api/         FastAPI admin backend: review queue, manual verification, exports (CSV/XLSX/JSON)
  pkc_admin/       organiser dashboard (web)
  pkc_sim/         track model, kart dynamics, race sim, "director mode", telemetry export
  pkc_render/      bpy scripts: scene build, asset cleanup, kart template, decals, cameras, FX, render jobs
  pkc_pixel/       pixel-art post-processor: palette, dither, outlines, temporal stabiliser, upscale
  pkc_graphics/    broadcast graphics templates (HTML/CSS) → headless Chromium → PNG sequences
  pkc_audio/       engine synth from telemetry, SFX, VO alignment, mix, loudness
  pkc_post/        FFmpeg assembly + automated QA (A/V sync, loudness, codec, safe zones)
  tools/           audit scripts (done)
  tests/  docs/
```

**Single source of truth per episode:** `episode_N/`
- `roster.json`: participants, karts, performance snapshot
- `telemetry.parquet`: 60 Hz per kart: s, d, x/y/z, yaw/pitch/roll, speed, rpm, gear, steer, wheel angle
- `events.json`: overtakes, lead changes, contacts, fastest lap
- `results.json`

Blender, graphics, audio and editing **all read the same telemetry**. Leaderboard positions, engine notes and on-screen overtakes therefore always agree, and the next episode is a re-run, not a re-build.

**Kart template in Blender**
- One master kart. Per-kart *linked duplicates*: shared mesh data, per-object properties `pkc_color`, `pkc_decal_index`, `pkc_number`, `pkc_id`.
- A single paint material reads the object's colour attribute.
- A single decal material samples a **username atlas** (one tile per participant).
- Wheels are child objects driven by telemetry (spin = distance / radius; steer from sim). Body pitch and roll come from a spring-damper in the sim.
- Decal meshes are shrink-wrapped 1.5 mm above the wing top and the rear panel and parented to the kart. They can't float or clip.
- Long and short names: auto-fit rules (1 line ≤ 14 chars; condensed ≤ 20; two lines ≤ 30, Instagram's maximum). A pixel font with a 1-texel black outline, white fill. Test set: `ab`, `pixel.art.mechanics`, and a 30-character worst case.

**Race simulator**
- Deterministic given *(roster, config, seed)*.
- Per kart: speed profile from track curvature and grip, plus attributes: acceleration, top speed, handling, stability (error rate), overtaking.
- Car-following model (no overlaps), slipstream, overtake decision model (gap, closing speed, track section, aggression), small seeded mistakes, controlled contact events (sparks, wobble, no crashes through scenery).
- **Director mode** (trailer only): constraint search over seeds and small parameter nudges so the needed moments (an overtake at second 24, a pass in front of the camera) happen *physically*, not by hand animation.

**Pixel-art pipeline** (detailed in §4)

**Security**
- Tokens encrypted at rest, never logged.
- Webhook signature verification (`X-Hub-Signature-256`), admin authentication, an audit log on every manual change.
- A GDPR data-deletion endpoint (Meta requires one).

---

## 4. Blender rendering pipeline [PROPOSAL]

**Engine choice**
| | Eevee | Cycles |
|---|---|---|
| Look | Rasterised, **zero noise, temporally stable**: ideal for palette and dither (noise flickers once quantised) | Path-traced, better GI and reflections, but residual noise turns into **dither shimmer** unless sampled heavily |
| Here (no GPU) | Needs EGL + software GL: unverified, likely slow | **Works**, CPU only |
| On a GPU | Fastest by far | Good |
| **Verdict** | **Preferred for production if a GPU is available** | Fallback in this container. Benchmark both in Phase 5 |

**Pixel art done properly (not a filter)**
1. **Internal resolution 360×640 (pixel scale 3)**, upscaled exactly ×3 nearest-neighbour to 1080×1920. This is close to Ref A's chunkiness, survives Instagram's re-encode, and costs about 1/9 of a native render. The 3 px grid is shared by everything: 3D, FX and UI.
2. Render at 720×1280 and **area-downsample** to 360×640. This gives stable edge coverage, so pixels don't crawl when the camera moves.
3. Render passes: beauty, diffuse/specular light, AO, normal, depth, object/material ID, emission.
4. **Palette mapping**: a curated 40–48 colour palette (indigo/purple shadow ramps, orange/gold sun ramps, cyan accents, plus a 4–5 step ramp per kart colour). Lighting is quantised into **2–3 bands per ramp**, with **4×4 Bayer dither only in band transitions**.
5. **1 px outlines** from depth and normal discontinuities (silhouettes and creases), coloured per material: the classic pixel-game edge.
6. **Specular as pixel glints**: highlights clamped to 1–3 px bright "sparkles" on bodywork, so the sun visibly hits the paint. **Contact shadows and AO** are kept as their own darker band under each kart.
7. **Temporal stabiliser**: hysteresis on palette choice (a pixel keeps last frame's colour unless the change exceeds a threshold), which kills flicker on slow pans.
8. Particles (dust, gravel, smoke, sparks) are simulated **in Blender**, so they're lit by the sun, occluded and shadowed correctly. They're then pixelated with everything else. pixelfx adds stylised hits and glints on top.
9. **UI layer** at native 1080×1920 but snapped to the 3 px grid, with a pixel font. Leaderboard and text stay razor sharp and consistent with the world pixels.
10. **Name-readability QA**: for every frame, project each kart's wing decal into screen space. If a "hero" kart's name is under ~8 px tall at internal resolution, the shot fails QA and the camera is adjusted.

**Workflow:** low-cost previews (WebGL animatic) → per-shot checks → particle, lighting and animation tests → temporal-consistency check on 2-second clips → final frames in **chunked, resumable jobs** (the container can be recycled) → FFmpeg → independent audio/video stream inspection.

---

## 5. Instagram integration feasibility

| Capability | Status | Notes |
|---|---|---|
| Read comments on **your own Reel** (id, text, timestamp, username) | **[DOCUMENTED] supported** | Business or Creator account. Permissions: `instagram_business_basic` + `instagram_business_manage_comments` (Instagram Login) or the Facebook Login equivalents |
| Stable commenter ID (`from.id`) | [DOCUMENTED], test on your account | Usernames can change, so **the app-scoped user ID is the primary key** |
| Comment replies | [DOCUMENTED] supported | Used for "reply engagement" |
| **Webhooks for Reel comments** | **Unclear**: one Meta page says "Reels are not supported", newer payloads include `media_product_type`. Also needs **Advanced Access (App Review)** | **Polling-first design**; webhook as an optional accelerator after a live test |
| Aggregate like count, comment count | [DOCUMENTED] supported | Feeds **collective** engagement only |
| Reel insights | [DOCUMENTED] `views`, `reach`, `likes`, `comments`, `shares`, `saved` | `plays` was deprecated in April 2025 (replaced by `views`). `total_interactions` is unverified |
| **Who liked** | **Not available** | Never attributed to individuals |
| **Who follows** / follower list | **Not available** (only `followers_count`) | Never auto-verified |
| Public reply to a comment | [DOCUMENTED] supported | Kart-assigned confirmation + referral code (rate-limited, to avoid looking like spam) |
| Private reply (DM) to a commenter | [DOCUMENTED, verify] needs `instagram_business_manage_messages`, time-limited | Optional: send the driver card and referral code privately |
| Rate limits | Polling every 2–5 min per active Reel is far inside the limits | Exponential back-off on errors; cursor pagination; idempotent upserts by comment ID |

**Registration pipeline:**
1. Poll comments, store each raw comment once.
2. Parse: colour + optional referral code.
3. Run validity and spam checks.
4. Upsert the participant (by IG user ID).
5. Assign or update the kart (**the most recent valid colour wins**; one kart per person).
6. Attribute any referral, then queue the confirmation reply.

**Statuses kept separate in the database and UI:**
- `participant: registered` and `kart: assigned`: automatic, from the comment.
- `like: not_verified` and `follow: not_verified`: the defaults, **never set automatically**.
- An organiser can set `manually_checked` with a note, for example if the prize rules end up requiring a follow.

**Colour parser:**
- English names + synonyms + emoji (🔴🔵🟣🟠🟡🟢⚪⚫🩷), case and accent insensitive, word-bounded. Optionally Italian (rosso, blu, viola, …): your call.
- More than one palette colour in one comment = ambiguous → no change + polite reply.

**Hosting:** this container is ephemeral and can't reach Meta, so the backend needs a **persistent host**: a small VPS, or a managed service such as Cloud Run, Fly or Railway with hosted Postgres. It also needs a public HTTPS URL for OAuth and webhooks, plus a privacy-policy URL.

---

## 6. Cinematic storyboard: 45 s, 9:16, 60 fps (2,700 frames)

Your 75-word script runs ≈27 s at a natural 165 wpm (checked with the ig-reel beat timer), leaving ≈18 s for silences, the lights sequence and music hits. **Timing note:** with the dramatic pauses you asked for, the hook + prize section lands at ~12.6 s rather than 10 s. I recommend keeping the pauses and shifting the later sections by ~2.5 s, as below.

| # | Time | Shot (brief no.) | Camera | Action / FX | VO | Sound | Graphics |
|---|---|---|---|---|---|---|---|
| 1 | 0:00.0–2.3 | Kart close-up **(1)** | 85 mm macro push-in, very shallow DoF, darkness | Engine fires, exhaust shimmer, single golden rim light | "ARE YOU A RACER?" | Starter cough → 2-stroke idle, low drone | none |
| 2 | 2.3–4.3 | Wing reveal | 120° orbit rising to 35° above the wing | Rev blip; wing reads **YOUR.NAME.HERE** | "Because this is YOUR race." | Rev, bass hit on "YOUR" | – |
| 3 | 4.3–5.0 | Smash to black | – | – | *(silence)* | Sub drop | – |
| 4 | 5.0–8.6 | **Secret prize** | Slow dolly through haze, god rays | Covered **golden silhouette** of a trophy-shaped object, floating dust, gold pixel shimmer | "AND THERE'S SOMETHING ELSE…" · *pause* · "THE WINNER OF THE FIRST RACE GETS A SECRET PRIZE." | Heartbeat, shimmer, boom on "SECRET PRIZE" | Pixel stamp **SECRET PRIZE ???** |
| 5 | 8.6–12.6 | Prize macro | Rack focus on a gold edge glint; never revealed | Silhouette turns, flares to white | "YOU DON'T KNOW WHAT IT IS. BUT TRUST US… YOU'LL WANT IT." | Glint "ting", riser | "RACE 1" |
| 6 | 12.6–15.0 | **Aerial reveal (4)** | Drone descends over Parabolica toward the pit straight, 24 mm | 30+ karts stream out | "Welcome to the ultimate follower championship!" | Music drop, engine chorus, crowd | Title: **PIXEL KART CHAMPIONSHIP** |
| 7 | 15.0–16.6 | **Low-angle tracking (2)** | 15 cm above asphalt, 18 mm | Karts blast over camera, dust kicks | – | Doppler passes | – |
| 8 | 16.6–19.0 | Name reveal | Elevated chase (30–40°) gliding past 3–4 karts | Names readable on wings | "Every follower gets their own kart." | | – |
| 9 | 19.0–20.4 | **Rear-wheel close-up (5)** | 50 mm locked to the wheel | Gravel spray, kerb sparks | "Your username." | Gravel | – |
| 10 | 20.4–21.8 | Colour montage | 3 cuts on the beat: red, cyan, gold chase close-ups | | "Your color." | 3 whooshes | Colour chips |
| 11 | 21.8–24.0 | **Side tracking (3)** | 135 mm telephoto, background streaks | | "Your machine." | Gear change, scream | – |
| 12 | 24.0–26.6 | **Overtake (7)** | Chase with lateral offset | Slipstream pass under braking for the chicane | "Hundreds of drivers." | Pass whoosh, tyre squeal | Leaderboard slides in, ▲ position change |
| 13 | 26.6–28.8 | **Onboard (6)** | Over the steering wheel, physical vibration and shake | | "One track." | Loud onboard, wind | Lap / timer |
| 14 | 28.8–31.8 | **Sweeping corner (8)** | Crane sweep at Curva Grande as the pack fans out | Kerb sparks | "One champion." | Crowd swell | Leaderboard update, FASTEST LAP tag |
| 15 | 31.8–34.0 | **Grid wide (9)** | High wide crane over the forming grid | | *(breath)* | Crowd ambience | "THE PADDOCK IS OPEN" |
| 16 | 34.0–39.5 | **Starting-grid reveal (10)** | Low head-on of the front row, slow push | **Red lights 1–4** come on, one per phrase | "LIKE." "FOLLOW." "PICK YOUR COLOR." "COMMENT BELOW AND CLAIM YOUR KART!" | Light beep + bass per light, revving | Colour palette strip + example comment "🔵 blue" |
| 17 | 39.5–40.5 | Dramatic pause | Hold, micro shake | **Light 5** on. Silence | – | Engines only, heartbeat | – |
| 18 | 40.5–45.0 | Lights out → end card | Pack launches past camera | Dust storm, sparks | "YOUR KART IS WAITING." | Launch roar, final hit, tail | **YOUR KART IS WAITING ↓ COMMENT A COLOR** |

**Rules for the whole cut:**
- Instagram **safe zones**: nothing important in the bottom ~22% or the right-edge button column.
- The leaderboard tower sits on the **left**.
- No "F1", "Formula 1", "Monza" or real brand names on screen.

**Trailer usernames:** nobody is registered yet. Showing invented handles risks showing *real* strangers' accounts. Recommendation: the hero kart reads **YOUR.NAME.HERE**; other karts use your account and friends' handles **with their consent**, or clearly generic names that we check aren't real accounts.

---

## 7. Hardware requirements
| Role | Minimum | Recommended |
|---|---|---|
| Dev, sim, DB, audio, post (this container) | 4 vCPU / 15 GB ✓ | – |
| Final 3D render | This container (Cycles CPU, slow) | Any PC with an **NVIDIA RTX GPU (≥8 GB VRAM)** + Blender 5.x, reachable via Remote Control; or a rented cloud GPU |
| RAM in Blender | ~6–8 GB (Monza + 40 karts with shared meshes) | 16 GB |
| Disk | ~20 GB per full render: 360×640 multilayer EXRs + 1080×1920 PNGs | 60 GB available ✓ |
| Backend hosting | 1 vCPU / 1 GB + managed Postgres | Same; a few €/month |

## 8. Estimated rendering cost and time **[ASSUMPTION: not benchmarked yet]**
2,700 frames at 360×640 internal resolution. Karts move as rigid bodies (no mesh deformation) and static-scene data is cached, so per-frame scene updates are cheap.

| Configuration | Per frame | Full 45 s Reel |
|---|---|---|
| WebGL animatic (headless Chromium, here) | ~0.3–1 s | **15–45 min** |
| Cycles CPU here, 64 samples + denoise | ~6–15 s | **≈4.5–11 h** |
| Cycles CPU here at 540×960 (finer pixels) | ~12–30 s | ≈9–22 h |
| Eevee here (software GL) | unknown | benchmark first |
| **Eevee on an RTX 3060-class GPU** | ~0.2–0.6 s | **≈10–30 min** |
| Cycles on an RTX 3060-class GPU | ~1–2 s | ≈45–90 min |
| Pixel post + UI compositing + encode | ~0.2 s | ≈10–15 min |

Cost-saving options:
- Render select action shots on twos (30 fps doubled to 60), a common pixel-art look. Saves up to 50%.
- Never render a shot twice: iterate on animatics.

**Phase 5 starts with a 3-frame benchmark per engine** before any full render is committed.

## 9. Missing assets and information (needed from you)
1. **Monza model source URL and licence.** Blocker for publishing.
2. **Organiser identity** (business or private individual), the **actual prize**, its value, eligibility (age, country), dates. This decides the legal path (§13).
3. **Instagram account type** (Business or Creator), whether it's linked to a Facebook Page, and whether you have (or will create) a **Meta developer app**.
4. **Backend hosting** choice + a domain for the OAuth redirect, privacy policy and webhooks.
5. **Render hardware**: do you have an RTX PC (with Blender), or should we accept CPU render times or rent a GPU?
6. **Voice**: ElevenLabs account (or similar) for the AI VO. This needs the API host allowed in this environment and the key entered via the secure form.
7. **Music**: your licensed track, or approval to compose an original in-house track.
8. **Brand kit**: PIXEL.ART.MECHANICS logo, colours, any fonts.
9. **Trailer usernames** (who appears, with consent).
10. **Palette**: approve the 12 colours below, plus optional extras; accept Italian colour words in comments?
11. **Championship format**: episode cadence, laps per race, video length per episode.
12. **A Git remote** (e.g. a private GitHub repo), so work survives this ephemeral container.
13. **Art direction sign-off**: golden-hour sun with Ref A's palette (§1.5)?

## 10. Development milestones (approval gates ◆)
| Milestone | Brief phases | Deliverables | Gate |
|---|---|---|---|
| M0 Audit + plan | 1–2 | This report ✓ | ◆ A: approve plan |
| M1 Foundation | 3–4 | Repo, configs, Blender install, Monza cleanup script (alpha whitelist, **brand replacement**, split by class), track extraction (centreline, boundaries, racing line), **kart template + decal system**, single-kart turntables with short and long names | ◆ B: kart + decals |
| M2 Look development | 5 | Pixel pipeline, palette, golden-hour lighting, **3 hero stills** (close-up, chase, aerial), **engine benchmark** | ◆ C: style, renderer, budget |
| M3 Simulation + animatic | 6 | Race sim, director mode, telemetry → Blender, cameras with physical inertia and shake; **full 45 s animatic** with temp VO and timing | ◆ D: edit lock |
| M4 Graphics + audio | 7 | Leaderboard, lights, titles; engine synth, SFX, music, VO; mix at −14 LUFS | ◆ E: A/V lock |
| M5 Instagram app | 8 | Registration pipeline + tests on recorded and synthetic comments; Meta app setup; deploy; **dry run on a test Reel** | ◆ F: go-live |
| M6 Championship engine | 9 | Scoring, referrals, episodes, Monte Carlo fairness calibration, organiser dashboard | ◆ G: rules lock |
| M7 Final trailer | 10–11 | Final render, QA report (readability, collisions, temporal stability, sync, encoding) | Delivery |
| M8 Episode-1 dry run | – | Roster → sim → video, end to end | – |

## 11. Engagement scoring formula [PROPOSAL, all values in `config/scoring.yaml`]

**A. Individual engagement** (attributable, per episode *e*, driver *i*)
- `C` = valid comments by *i* on episode *e*'s Reel within the window.
  - Valid means: ≥ 3 words or a recognised emoji/keyword; not a near-duplicate of *i*'s other comments (similarity < 0.8); ≥ 60 s apart; not hidden or deleted; author not flagged.
- `U` = **unique other users** who replied to *i*'s comments (conversation starters are rewarded; self-replies don't count).
- `S` = participation streak (consecutive episodes with C ≥ 1).

```
EP(i,e) = 2·min(C,3) + 1·min(U,5) + min(S,5)            # max 16 per episode
```

**Performance effect** (diminishing returns, slow decay, hard cap):
```
EI(i,e) = Σ_k EP(i,k)·0.6^(e−k)      RI(i,e) = Σ_k REF(i,k)·0.6^(e−k)
Boost(i) = B_max · (1 − exp(−(EI + 0.5·RI)/20)),    B_max = 3 %
attribute_k = base_k · (1 + Boost · w_k),   w = setup weights (accel/top/handling/stability/overtake) averaging 1, unique per kart
```
- **3% is deliberately similar in size to the hidden driver-skill spread (±2%) plus race-day form and incidents.** Engagement helps but can't buy a win.
- **Calibration targets** (verified by 10,000-race Monte Carlo before each season):
  - The most engaged driver wins ≤ 3× as often as an equal-skill baseline driver.
  - Rank correlation between engagement and finishing position ≤ 0.35.
  - Every driver has a non-trivial chance of a top-10 finish.
- **Success ballast:** the previous race winner gets a −0.5% handicap next race. Configurable; it keeps rivalries alive.
- **Temporary boosts** (shown on screen as **BOOST**): e.g. a one-lap +1% push token, earned from a referral return or a community tier.

**B. Collective engagement** (aggregate Reel metrics at T + 48 h)
```
CEI = likes + 2·comments + 3·shares + 3·saves (+ views/100)
```
Tiers (thresholds set after measuring your baseline reach):
- T1: +1 participation point for everyone on the grid
- T2: special event unlocked (night race, rain)
- T3: gold-trim liveries for the top 10
- T4: double-points round

Collective bonuses apply **equally**, so they never change the relative fairness between drivers.

## 12. Referral implementation [PROPOSAL]
- **Code:** `PKC-` + 5 Crockford base-32 characters + 1 check character (e.g. `PKC-7XQ2MK`). That's 33M combinations, typos are detected, and ambiguous O/0 and I/1 are normalised.
- **Delivery:**
  - The code goes in the reply to the driver's registration comment (or by private reply, if enabled).
  - It's also printed on an auto-generated **"Driver License" card** (1080×1920 pixel-art image with kart, username, colour, code) for them to share in Stories. The driver posts it themselves; the API can't post for them.
- **Attribution rules:**
  1. Only via a valid **registration** comment (colour + code), or a second comment within 24 h of first registration.
  2. One referrer per participant, ever.
  3. No self-referral (same IG user ID).
  4. The referee must be a **new** IG user ID never seen before.
  5. The referrer must have been registered *before* the referee.
  6. Tags and @mentions earn nothing.
- **Points:** +10 when the referral is validated (status `pending` → `validated` → `rewarded`). +5 when the referee returns in the next episode with a valid comment.
  - **Per-episode cap: 30 referral points** (configurable). Without a cap, 10 referrals = 100 points = two race wins.
- **Abuse flags → manual review queue** (points stay pending until cleared):
  - more than 5 referrals in 15 minutes
  - clusters of near-identical referee usernames or comment texts
  - referees who never return
  - referral chains of brand-new accounts
  - per-referrer cap exceeded
- **Leaderboard:** username, successful referrals, referral points, rank. Titles: **MOST WANTED DRIVER** (#1), **RECRUITMENT KING** (season), plus "THE PADDOCK IS GROWING" / "YOUR TEAM IS GETTING BIGGER" milestone graphics.

**Championship points per episode** (one append-only ledger, every point traceable to its source):

| Source | Default |
|---|---|
| Race result | P1 50 · P2 42 · P3 36 · P4 32 · P5 29 · … P20 7; finishers below P20: 1–5 by percentile; DNF 0 |
| Participation (on the grid) | +2 |
| Engagement | `min(EP, 10)` |
| Referrals | +10 / +5, cap 30 |
| Community tier | +0–3 for everyone |
| Penalties and adjustments | manual, with a written reason |

A **"popularity share" monitor** on the dashboard tracks the share of points not earned by racing. Target ≤ 40%; the config caps enforce it.

**Provably fair races:**
- Before registration closes, publish the **SHA-256 hash of the race seed** (pinned comment). After the race, reveal the seed.
- Anyone with the public roster snapshot can re-run the simulator and get identical results.
- This also gives a notary something concrete to witness for prize-winner determination.

## 13. Championship database structure [PROPOSAL]
Postgres in production, SQLite in development; **independent of Blender**.

| Table | Key columns |
|---|---|
| `participants` | id (uuid), **ig_user_id (unique)**, username, username_history, status (registered/suspended/withdrawn), referral_code (unique), referred_by → participants, consent_version, like_status / follow_status (`not_verified` \| `manually_checked`), created_at |
| `karts` | id, participant_id (unique), kart_number (unique), color_key → palette, setup_weights, decal_text, status (`assigned`), updated_at |
| `palette_colors` | key, display_name, aliases[], emoji[], hex, ramp[], enabled |
| `color_selections` | participant_id, comment_id, color_key, selected_at (full history; latest wins) |
| `media_posts` | ig_media_id (unique), episode_id, role (registration/episode), permalink, posted_at |
| `comments` | **ig_comment_id (unique)**, media_post_id, ig_user_id, username_at_time, text, parent_id, timestamp, hidden, parse_result (json), validity (registration/engagement/duplicate/spam/invalid), processed_at |
| `episodes` | number (unique), status (planned → open → simulated → rendered → published → closed), windows, **seed_commit_hash**, seed (revealed), config_snapshot (json) |
| `episode_entries` | episode_id + participant_id, grid_position, kart_snapshot, performance_snapshot |
| `race_results` | episode_id, participant_id, position, status, total_time_ms, best_lap_ms, overtakes, positions_gained |
| `race_events` | episode_id, t_ms, type (overtake/lead_change/contact/fastest_lap), participants, payload |
| `race_artifacts` | episode_id, kind (telemetry/roster/video), path, sha256 |
| `engagement_snapshots` | media_post_id, fetched_at, likes, comments, views, reach, shares, saved, raw (json) |
| `engagement_events` | participant_id, episode_id, kind, source_comment_id, counted, reason |
| `referrals` | referrer_id, **referee_id (unique)**, code_used, comment_id, status (pending/validated/rewarded/rejected/flagged), flags |
| `points_ledger` | participant_id, episode_id, category (race/participation/engagement/referral/referral_return/community/penalty/adjustment), points, source_type, source_id, **rule_version**, created_by, note. **Append-only** |
| `performance_attributes` | participant_id, episode_id, accel, top_speed, handling, stability, overtaking, boosts, computed_from (json) |
| `community_unlocks` | episode_id, tier, metric, threshold, value, unlocked, effect |
| `prizes` | episode_id, public_title ("SECRET PRIZE"), private_description, value, eligibility, determination_method, announce_at, status (draft → legal_review → approved → announced → awarded → delivered), winner_id, delivery_status |
| `review_queue` | entity_type, entity_id, reason, status, resolved_by, notes |
| `config_versions` | scoring/referral config (json), active_from_episode |
| `audit_log` | actor, action, entity, before, after, at |

Standings (current episode, overall, referral, engagement, history) are **SQL views over the ledger**. Nothing is overwritten, so history can't be lost and every point is explainable.

---

## 14. Legal, policy and rights flags (for professional review; this isn't legal advice)
1. **DPR 430/2001 (concorsi a premio).** It applies to contests on social networks when the promoter is a business or promotes a brand. Typical obligations:
   - Notice to MIMIT via **Prema online** ≥ 15 days before the start, plus the official rules.
   - **Bond for 100% of the prize value.**
   - A **notary or Chamber of Commerce official** at winner determination.
   - Territoriality / Italian data-server requirements.
   - Prize withholding tax.

   Possible exclusions exist (art. 6). **A lawyer or agency must confirm before the prize is announced.** If it applies, the "secret" prize still has to be fully defined in the filed rules; it can stay secret only in the marketing.
2. **Instagram promotion rules:** each entrant releases Instagram, a statement that the promotion isn't associated with Instagram, and no encouraging inaccurate tagging.
3. **GDPR:** privacy notice, lawful basis, **minors** (Italy's age of digital consent is 14), retention, erasure, and Meta's data-deletion callback. Participants must agree their username appears in videos.
4. **Trademarks:**
   - Replace all circuit brands (tobacco and alcohol especially).
   - Don't say "Monza", "F1" or "Formula 1" on screen, and don't use real team names.
   - "Fast & Furious" stays a style influence only.
5. **Asset licences:** the kart needs its CC BY credit line; the Monza licence is unknown; music, SFX and voice must carry commercial-use licences; no cloning of a real person's voice.
6. **Reach risk:** Instagram may limit recommendations for explicit like/follow/comment calls. That's a marketing trade-off, not a blocker. The CTA stays honest: kart assignment depends only on a valid colour comment, and nothing claims likes or follows are verified.

### Proposed base palette (12, distinguishable after pixel quantisation; tested at ΔE₀₀ ≥ 20 in M2)
Red #E8333A · Blue #2F6BFF · Purple #8B3CFF · Orange #FF8A1F · Yellow #FFD93B · Green #2FCB5A · Cyan #2FE0F0 · Pink #FF5FB2 · White #F4F4F0 · Black #1A1A22 (with blue rim highlights) · Silver #AEB6C2 (metallic ramp) · Gold #E0A82E (metallic ramp)
Each kart also gets a unique **kart number** (nose and side pods) and deterministic stripe accents, so two drivers who both picked "blue" still look different.

---
*Audit scripts:*
- `tools/gltf_audit.py`: hierarchy, meshes, bounds
- `tools/monza_materials.py`: per-material breakdown
- `tools/monza_topdown.py`: annotated map
- `tools/tex_alpha.py`: alpha audit
- `tools/dump_textures.py`: kart textures
- `tools/wing_probe.py`: decal surfaces
- `tools/kart_preview.py`: software preview

*Sources for the Meta and legal statements:*
- [IG comment moderation](https://developers.facebook.com/docs/instagram-platform/comment-moderation) · [IG webhooks](https://developers.facebook.com/docs/graph-api/webhooks/getting-started/webhooks-for-instagram) · [Webhook fields reference](https://developers.facebook.com/docs/graph-api/webhooks/reference/instagram/)
- [IG media insights](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights/) · [IG Platform changelog](https://developers.facebook.com/docs/instagram-platform/changelog) · [Graph API v22 changelog](https://developers.facebook.com/docs/graph-api/changelog/version22.0)
- [MIMIT: concorsi a premio](https://www.mimit.gov.it/it/mercato-e-consumatori/concorrenza-e-commercio/manifestazioni-a-premio/concorsi-a-premio) · [MIMIT FAQ (Jan 2024)](https://www.mise.gov.it/images/stories/FAQ_a_gennaio_2024-2.pdf) · [DPR 430/2001 text](https://www.bo.camcom.gov.it/sites/default/files/Tutela-del-mercato-e-del-consumatore/concorsi-a-premio/DPR%2026%20ottobre%202001%20nr%20430.pdf)
