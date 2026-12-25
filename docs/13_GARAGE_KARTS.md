# Karts from the website's garage in the videos

Every kart in a reel can wear what its driver chose in the garage: base colour and finish, 7 line patterns, 7 shapes (three
sizes, whole kart / front / rear), helmet, rims, tyre band and the light under the kart.

```
.venv/bin/python -I pkc_look/garage.py data/local/race2_garage.json     # once per race, just before rendering
```

The file holds usernames, so it stays in `data/local/` (git-ignored). It is a snapshot on purpose: a driver who repaints
later must not change colour halfway through a reel.

## Using it in a reel

In the reel's plan module (`pkc_anim/<reel>.py`), which every rendering and composing process imports:

```python
from pkc_look import garage
DRIVERS = garage.use("data/local/race2_garage.json")                     # {kart number: (username, "kart<number>")}
palette_hex = {k: v["hex"] for k, v in garage.ENTRIES.items()}           # base colours for name tags and standings
```

Each kart becomes a colour key of its own beside the 12 of `config/palette.yaml`; `Stage`, `make_kart` and `stylise` need
nothing else. Drivers who never saved a kart get the website's default for their colour. Reels that do not call `use` are
unchanged.

## How it works

| Part | Where |
|---|---|
| Snapshot, check, colour keys | `pkc_look/garage.py`. An option it does not know stops the render: when the website gets a new one, add it there and in `garage_paint.py` |
| Patterns | `pkc_render/garage_paint.py`: the shaders of the website's `src/kart.js`, as Blender nodes |
| Pixel-art colours | `pkc_look/pixelart.py`: one ramp for each colour of the kart, instead of one for the whole kart |
| Light on the road | `pkc_look/pixelart.py` + `glow` in `config/look.yaml`: added to the road after the render, so it costs no render time; a kart in the air lights nothing |
| Name on a patterned kart | black outline twice as thick (`outline_px` in `decal_text.py`) |
