# "Same AI, six better prompts"

30.3 s, 30 fps. One corner of the game's Neon city, from boxes to the finished picture in six layers: shape, materials, light,
reflections, weather, life. Each layer rolls out from the kart as a wave over real distances (depth buffer).

| Part | File (`pkc_trailer/film_layers/`) |
| --- | --- |
| World, layers, wave, side by side | `main.js` (`show(name)` draws the world as it is in one layer) |
| Camera, speed, times of the waves | `timeline.js` |
| Frames from a headless browser | `cap.cjs` (`still` for tests, `full from to` for a piece) |
| Words, sound, voice cut | `over.py`, `audio.py`, `cut.py` + `clock.json`; script in `config/ai_kart_game.yaml` |

It needs a copy of the website source with a few switches (`uNeon`, `uRef`, brighter crowd): `site_switches.patch`, kept with the
project files, never applied to the live site. 150 extra spectators stand along the filmed corner. The full film takes about ten
minutes on 4 cores with four `cap.cjs` at once. Paths are those of the work folder.
