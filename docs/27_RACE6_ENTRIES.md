# Race 6: entries open

31.8 s, 60 fps. One idea: "Name any place. I'll turn it into a race track." Real footage of the driving game on its two new
tracks, the piston seen from above, the points over three tracks, KART, then the empty track 4. "Come on..." runs into the first line.

| Part | File |
| --- | --- |
| Voice lines | `config/race6_open.yaml` |
| Voice, edit and clock | `pkc_audio/race6_open_voice.py`, `pkc_audio/race6_open_cut.py` (cut points belong to one take) |
| Effects and mix | `pkc_audio/race6_open_audio.py` |
| Films of the game, frame by frame | `pkc_trailer/film_race6/`: `jobs.cjs` writes the shots, `cap.cjs` films one, `phone.cjs` the phone, `blue.js` the empty track |
| Titles, points, captions, cover | `pkc_trailer/race6_open.py` |

The films need a copy of the website's source, built with small changes: `window.BOT`, `CIRC`, `THREE3` set in `src/game/play.js` (the test
driver of `tools/bot.mjs` drives), `NOSPEED` switches the speed blur off, `GROUND` and `PU` come from `src/game/piston/world.js`, and
the limit of 800 rows in `piston/real.js` is removed. Paths in the scripts are those of the work folder. Nothing goes to the live site.
