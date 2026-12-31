# Race 7: entries open

29.9 s, 30 fps. One idea: "Can 1,000 karts make this jump?" 1, 10, 100, then 1,000 karts jump between two airships of the
Clockwork Skies track. The counter stops at 999: the last kart has no driver, and it is the viewer's seat.

| Part | File |
| --- | --- |
| Voice lines | `config/race7_open.yaml`, recorded by `pkc_audio/race7_open_voice.py` |
| Cut of the take, clock | `pkc_trailer/film_race7/cut.py` (times belong to one take) |
| The jump, simulated | `sim.mjs`: `node sim.mjs karts seed seconds out speed` writes positions and turns, 30 a second, and the counts |
| Shots and cameras | `timeline.js` |
| Scene: horde in two levels of detail, dust, empty kart | `main.js`, bundled by `build.mjs`, filmed by `cap.cjs` (stills: `still.sh`, film: `all.sh`) |
| Sound, titles, cover | `audio.py`, `over.py`, `cover.py` |

Runs used: `1 5 6`, `10 7 7`, `100 11 9` and `1000 3 26` with speed 28 for the last. The scripts expect the website's source in
`/home/user/sito` and its `assets` linked in the work folder. Nothing goes to the live site. The film takes about 12 minutes on 4 cores.
