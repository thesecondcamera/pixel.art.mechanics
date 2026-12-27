"""The karts drivers painted in the website's garage, for the videos (no Blender here).

    .venv/bin/python -I pkc_look/garage.py data/local/race2_garage.json      # snapshot of the grid and its looks

The snapshot holds usernames: it stays in data/local/ (git-ignored). Take it once per race, before rendering: a driver
who repaints later must not change colour halfway through the reel.

`use(snapshot)` registers every kart as a colour of its own, "kart<number>", next to the 12 of config/palette.yaml, so
the rest of the pipeline (kart factory, pixel-art palettes, name tags, standings) treats it like any colour key. Call it
in every process that renders, stylises or composes, before anything else: a reel's plan module is the natural place.
"""
from __future__ import annotations
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://pixelartmechanics.pages.dev"

# Same names and same order as src/options.js of the website
LINES = ("none", "center", "twin", "edges", "diagonal", "chevron", "split", "pinstripe")
SHAPES = ("none", "checker", "triangles", "dots", "hexagons", "diamonds", "zigzag", "pixels")
_HEX = re.compile(r"#[0-9a-fA-F]{6}").fullmatch
_CHOICE = {"finish": ("gloss", "matte", "metal"), "line": LINES, "shape": SHAPES, "cover": ("full", "front", "rear"),
           "size": (1, 2, 3), "helmetDesign": ("stripe", "plain", "halves", "rings", "checker")}
_COLOUR = ("base", "lineColor", "shapeColor", "helmet", "helmetColor", "rim")
_COLOUR_OR_NONE = ("tyre", "glow")

ENTRIES: dict[str, dict] = {}          # colour key -> palette entry; filled by use()


def check(look: dict) -> dict:
    """A copy with the known fields only. An option this code cannot draw is an error, never a silent plain kart."""
    out = {}
    for k in (*_CHOICE, *_COLOUR, *_COLOUR_OR_NONE):
        v = look.get(k)
        ok = v in _CHOICE[k] if k in _CHOICE else (isinstance(v, str) and (bool(_HEX(v)) or (v == "none" and k in _COLOUR_OR_NONE)))
        if not ok:
            raise ValueError(f"garage look: {k} = {v!r} is not known here (did the website get a new option?)")
        out[k] = v
    if look.get("star"):                                      # the race this driver won (the server drops stars that were not)
        out["star"] = int(look["star"])
    return out


def default_look(color: str, colors: dict) -> dict:
    """What the website shows for a driver who never saved (`defaults` in src/options.js)."""
    h = colors[color]["hex"]; dark, light = "#1A1A22", "#F4F4F0"; second = dark if color == "white" else light
    return dict(base=h, finish="metal" if color in ("silver", "gold") else "gloss", line="none", lineColor=second, shape="none",
                shapeColor="#8B3CFF" if color == "black" else dark, cover="full", size=2, helmet=h, helmetDesign="stripe",
                helmetColor=second, rim="#AEB6C2", tyre="none", glow="none")


def second_colours(look: dict) -> list[str]:
    """Every colour that can be seen on the kart besides the base, without repeats (the glow is on the road, not here)."""
    seen = [look["lineColor"] if look["line"] != "none" else None, look["shapeColor"] if look["shape"] != "none" else None,
            look["helmet"], look["helmetColor"] if look["helmetDesign"] != "plain" else None, look["rim"],
            look["tyre"] if look["tyre"] != "none" else None]
    out = []
    for c in seen:
        if c and c.upper() != look["base"].upper() and c.upper() not in out:
            out.append(c.upper())
    return out


def key_of(kart: int) -> str:
    return f"kart{int(kart)}"


def _palette():
    import yaml
    with open(os.path.join(ROOT, "config/palette.yaml")) as f:
        return yaml.safe_load(f)["kart_colors"]


def entry(look: dict, colors: dict) -> dict:
    look = check(look)
    out = {"hex": look["base"].upper(), "metallic": 0.9 if look["finish"] == "metal" else 0.0, "look": look, "extra": second_colours(look)}
    for c in colors.values():                                  # the hand-tuned ramps of the 12 colours still apply
        if c["hex"].upper() == out["hex"] and "ramp" in c:
            out["ramp"] = c["ramp"]
    return out


def use(snapshot) -> dict[int, tuple[str, str]]:
    """Register the karts of a snapshot (path or dict) and return {kart number: (username, colour key)}, the `drivers`
    a Stage takes."""
    if not isinstance(snapshot, dict):
        with open(os.path.join(ROOT, snapshot)) as f:
            snapshot = json.load(f)
    colors = _palette(); ENTRIES.clear(); drivers = {}
    for d in sorted(snapshot["drivers"], key=lambda d: d["kart"]):
        k = key_of(d["kart"])
        if k in ENTRIES:
            raise ValueError(f"two drivers with kart number {d['kart']}")
        ENTRIES[k] = entry(d.get("look") or default_look(d["color"], colors), colors)
        ENTRIES[k]["gold"] = bool(d.get("gold"))               # race winners: the name in gold instead of white
        drivers[int(d["kart"])] = (d["name"], k)
    from pkc_look import pixelart
    pixelart.forget_palettes()
    return drivers


def snapshot(site: str = SITE) -> dict:
    def get(path):
        with urllib.request.urlopen(urllib.request.Request(site + path, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
            return json.load(r)
    who, karts = get("/api/drivers"), get("/api/karts")
    if not who.get("race"):
        raise SystemExit("the website has no race open or closed: no grid to read")
    # looks are saved under the account id, which is not the kart number of this race
    grid = [dict(kart=d["kart"], name=d["name"], color=d["color"], look=karts.get(str(d["id"]))) for d in who["drivers"] if d["in"]]
    return {"race": who["race"], "drivers": sorted(grid, key=lambda d: d["kart"])}


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    snap = snapshot(); drivers = use(snap)
    path = os.path.join(ROOT, sys.argv[1]); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(snap, f, indent=1)
    print(f"{snap['race']['title']}: {len(drivers)} karts, {sum(bool(d['look']) for d in snap['drivers'])} painted by their driver -> {path}")


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    main()
