# Pixel Kart Championship

Reusable pipeline for a cinematic 3D pixel-art kart championship on Instagram:
trailer production (Blender), race simulator, participant registration (official Meta API),
championship scoring, referrals and episode continuity.

Status: **M1 complete** (circuit build, track data, personalised kart template, username decals, floating tags).
Next: M2 look-dev (pixel-art pipeline).

- [docs/01_AUDIT_AND_PLAN.md](docs/01_AUDIT_AND_PLAN.md): asset audit, architecture, plan
- [docs/02_DECISIONS.md](docs/02_DECISIONS.md): owner decisions
- [docs/03_M1_REPORT.md](docs/03_M1_REPORT.md): M1 results and username readability

## Setup
```
python3 -m venv .venv && .venv/bin/pip install bpy==5.3.1 numpy scipy scikit-image pillow pyyaml pygltflib pytest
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
| Tests | `.venv/bin/python -m pytest -q tests` | 21 tests |

## Code map
| Package | Role |
|---|---|
| `pkc_assets/` | GLB reader, circuit material classes (no Blender) |
| `pkc_sim/` | track extraction; later the race simulator (no Blender) |
| `pkc_render/` | Blender: circuit, lighting, kart template/factory, decals, tags, test renders |
| `config/` | colour palette, track waypoints |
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
Circuit: Monza 1988 layout model supplied by the owner (open source; source URL to be added). All
real-brand textures replaced with original artwork.
