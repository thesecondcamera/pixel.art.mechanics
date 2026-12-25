# Pixel Kart Championship

Reusable pipeline for a cinematic 3D pixel-art kart championship on Instagram:
trailer production (Blender), race simulator, participant registration (official Meta API),
championship scoring, referrals and episode continuity.

Status: **Trailer "Episode 0" rendered** (`renders/trailer/trailer.mp4`: 1080×1920, 60 fps, 45.1 s, H.264 +
AAC, -14 LUFS) and **registration app (Paddock) built** (`pkc_paddock/`, runs on the organiser's Windows PC).
Next: the championship engine (M6: points, engagement, episodes).

- [docs/01_AUDIT_AND_PLAN.md](docs/01_AUDIT_AND_PLAN.md): asset audit, architecture, plan
- [docs/02_DECISIONS.md](docs/02_DECISIONS.md): owner decisions
- [docs/03_M1_REPORT.md](docs/03_M1_REPORT.md): M1 results and username readability
- [docs/04_M2_REPORT.md](docs/04_M2_REPORT.md): pixel-art look, engine choice, render cost
- [docs/05_TRAILER_STORYBOARD.md](docs/05_TRAILER_STORYBOARD.md): trailer shots, voice, graphics, animatic
- [docs/06_PADDOCK_APP.md](docs/06_PADDOCK_APP.md): registration app (rules, referrals, Instagram API, data)
- [docs/07_FORMATION_LAP.md](docs/07_FORMATION_LAP.md): pre-race reel (idea, files, commands, what still has to be built)
- [docs/13_GARAGE_KARTS.md](docs/13_GARAGE_KARTS.md): karts painted on the website, in the videos
- [docs/GUIDA_APP_REGISTRAZIONE.md](docs/GUIDA_APP_REGISTRAZIONE.md): owner guide to the registration app (Italian)

## Registration app (Paddock)
Windows: install Python, double-click `Avvia Paddock.bat` (guide above). Anywhere:
`python3 -m pkc_paddock avvia` (dashboard) or `python3 -m pkc_paddock` for the commands. No dependencies.

## Setup
```
python3 -m venv .venv && .venv/bin/pip install bpy==5.3.1 numpy scipy scikit-image pillow pyyaml pygltflib pytest OpenEXR librosa soundfile kokoro-onnx "google-genai>=2.24.0"
# Eevee/headless GL only: apt-get install libegl1 libegl-mesa0 libgl1-mesa-dri mesa-vulkan-drivers libvulkan1
```
Source assets go in `assets_raw/` (git-ignored): `monza/source/monza.glb` + `monza/textures/`, `kart/modular_go-kart.glb`.

## Build pipeline (in order)
| Step | Command | Output |
|---|---|---|
| Track masks | `.venv/bin/python -I pkc_sim/build_masks.py` | `data/track/masks.npz` |
| Track data | `.venv/bin/python -I pkc_sim/track_extract.py` | `data/track/track.npz`, `track_map.png` |
| Signage art | `.venv/bin/python -I pkc_render/signage.py` | `assets/generated/signage/` |
| Circuit | `.venv/bin/python -I pkc_render/build_circuit.py` | `data/blend/circuit.blend` |
| Kart template | `.venv/bin/python -I pkc_render/kart_template.py` | `data/blend/kart_template.blend` + `.json` |
| Circuit previews | `PKC_SAMPLES=24 .venv/bin/python -I pkc_render/preview_circuit.py` | `renders/previews/circuit/` |
| Kart tests | `PKC_SAMPLES=32 .venv/bin/python -I pkc_render/test_kart.py` | `renders/tests/kart/` + `readability.json` |
| Look-dev | `.venv/bin/python -I pkc_render/lookdev.py` (`PKC_POST_ONLY=1` to re-run only the look) | `renders/lookdev/` + sheets |
| Motion test | `.venv/bin/python -I pkc_render/motion_test.py` | `renders/motion_test/*.mp4` |
| Trailer stills | `.venv/bin/python -I pkc_render/storyboard.py` (`PKC_FRAMES=a,b` for some) | `renders/trailer/storyboard/` |
| Trailer audio | `.venv/bin/python -I pkc_audio/trailer_audio.py` (voice, music, sound effects, mix) | `renders/trailer/audio/trailer_mix.wav` + `timing.json` |
| Animatic | `.venv/bin/python -I pkc_trailer/animatic.py` | `renders/trailer/animatic.mp4` |
| Demo race | `.venv/bin/python -I pkc_trailer/demo_race.py` (simulated race used by the race shots) | `data/trailer/race_demo.npz` + `.json` |
| Shot frames | `.venv/bin/python -I pkc_anim/render.py all --step 5 --samples 8` (preview) or `all` (final: every frame, 32 samples); `--frames a:b`, `--force`; resumable | `renders/anim_preview/<shot>/` or `renders/anim/<shot>/` |
| Trailer video | `.venv/bin/python -I pkc_trailer/compose.py --preview` (30 fps, review strip) or no flag (final 60 fps) | `renders/trailer/preview_m4.mp4` or `trailer.mp4` |
| Voice casting (Gemini) | `.venv/bin/python -I pkc_audio/vo_gemini.py audition Fenrir Algenib Puck Orus` | `renders/audio/vo_tests/gemini_audition_*.wav` |
| Voice script (Gemini) | `.venv/bin/python -I pkc_audio/vo_gemini.py script Orus` (whole script + retakes, cached) | `cache/vo_gemini/Orus/`, `renders/audio/vo_tests/gemini_script_Orus.wav` |
| Voice check | `.venv/bin/python -I pkc_audio/vo_check.py Orus` (transcribes every piece, flags words that differ) | report in the terminal |
| Tests | `.venv/bin/python -m pytest -q tests` | 179 tests (102 for the Paddock: `tests/test_paddock_*.py`) |

## Code map
| Package | Role |
|---|---|
| `pkc_assets/` | GLB reader, circuit material classes (no Blender) |
| `pkc_sim/` | track extraction; later the race simulator (no Blender) |
| `pkc_render/` | Blender: circuit, lighting, kart template/factory, decals, tags, render passes, look-dev and test renders |
| `pkc_look/` | pixel-art post-process: OKLab colour, palettes/ramps, grading, sky, dithering (no Blender) |
| `pkc_audio/` | voice-over (Kokoro offline, or directed Gemini TTS), procedural sound effects, trailer music edit and mix |
| `pkc_anim/` | Blender: per-frame shot plans (karts, cameras, lights; `shots.py` race shots, `story.py` the rest), camera springs and impact shake (`motion.py`), the resumable frame renderer (`render.py`), pixel particles (`fx.py`) |
| `pkc_trailer/` | trailer graphics (pixel broadcast overlays, "how it works" phone demo), the animatic, the demo race and the compositor (`compose.py`) |
| `pkc_paddock/` | registration app: colour parser (73 languages), referral codes, SQLite rules, Instagram API client, poller, dashboard, exports, CLI (standard library only, no Blender) |
| `config/` | registration settings (`paddock.toml`), colour words (`color_lexicon.toml`), kart colour palette, look (`look.yaml`), trailer timeline (`trailer.yaml`), track waypoints |
| `tools/` | audit and contact-sheet scripts |

## Audit tools
Requires `pip install pygltflib trimesh numpy pillow`. Run with `python3 -I`.

| Script | Purpose |
|---|---|
| `tools/gltf_audit.py <glb>` | hierarchy, meshes, materials, world bounds |
| `tools/monza_materials.py <glb> <out.json>` | per-material triangle counts, textures, bounds |
| `tools/monza_topdown.py <glb> <out.png>` | annotated true-top-view circuit map |
| `tools/tex_alpha.py <glb> <outdir> <names>` | textures that rely on alpha cut-outs |
| `tools/dump_textures.py <glb> <outdir>` | per-material texture dump + contact sheet |
| `tools/wing_probe.py <glb> <part>` | candidate decal faces by normal direction |
| `tools/kart_preview.py <glb> <out.png>` | GPU-free 4-view kart preview |

## Credits
Kart: "Modular Go-kart" by Jungle Jim (https://sketchfab.com/jungle_jim), CC BY 4.0, modified
(re-rigged, flat procedural materials, username decals, added driver).
Fonts: Press Start 2P and Silkscreen (SIL Open Font License, `assets/fonts/`).
Circuit: Monza 1988 layout model supplied by the owner (open source;
https://sketchfab.com/3d-models/monza-circuit-1998-layout-01ee75b53e6d4e2895b6f69ea9cb4f5c). All
real-brand textures replaced with original artwork.
