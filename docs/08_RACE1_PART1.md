# Reel "Race 1, part 1"

58.6 s, 15 shots, `config/race1.yaml`. 32 karts start, 17 go out, 15 are left; part 2 is the next reel.
Goal: reach first, then comments with friend codes.

| Piece | File |
|---|---|
| Timeline, voice script, cards, name plates, who goes out when | `config/race1.yaml` |
| Motion of karts, props and cameras, particles | `pkc_anim/race1.py`, props in `pkc_render/props.py` |
| Graphics: name plates, elimination cards, strip of 32 karts, comment bubble, list of the 15 | `pkc_trailer/race1.py` |
| Voice pieces, two runs of the track, effects, mix | `pkc_audio/race1_audio.py` |

```
.venv/bin/python -I pkc_anim/render.py --reel race1 --step 5 --samples 4 <shots>      # preview frames (12 fps)
.venv/bin/python -I pkc_anim/render.py --reel race1 --samples 8 --threads 1 <shot>    # final; 4 of these at once on 4 cores
.venv/bin/python -I pkc_audio/race1_audio.py                                          # mix.wav
.venv/bin/python -I pkc_trailer/race1.py [--preview]                                  # the mp4
```

**Names stay out of the repository** (it is public). `data/local/roster_race1.json` (exported by the Paddock) and
`data/local/nicknames_race1.yaml` (how the voice says each driver) are git-ignored, and so is the voice take
`cache/vo_gemini/Orus/fl_race1/`. Copies are in the project files, `gara-1-parte-1/`. The pieces were cut by hand: do
not split the take again.

**Who goes out** was drawn at random: `random.Random("gara-1-parte-1-2026-12-22").sample(range(1, 33), 17)`.

**What the reel promises and the software does not do yet.** A friend comments a driver's code and that driver gets a
boost in part 2. The Paddock still counts a code only together with a colour, and `pkc_sim/race.py` has no boosts.

**Samples.** After the pixel-art pass, frames at 16 and at 32 samples look the same and flicker the same (mean
difference between consecutive frames within 0.05 of 255), so the final uses few samples.

## Virality review (2026-12-22)

Same method as `docs/07_FORMATION_LAP.md` (viral-video-prediction-agent.md, a prompt: no score exists). Measured as
mean frame difference per second on the 12 fps preview.

| Found on the first cut | Changed |
|---|---|
| The dive over the grid passed between the columns: small karts at the edges in the first two seconds | It flies over the helmets of one column (14.7 and 18.4, then the explosion at 2.5 s: 32.5) |
| Smoke hid the driver left sitting without a kart, which is the joke | A thin wisp from the helmet |
| Seconds 22-23 slow (4.2, 5.6): the arm unfolds | The camera moves around it (6.6, 6.3) |
| 0.7 s of empty sky after the saucer leaves | Cut 0.35 s earlier |
| Seconds 52-55 nearly still (2.3-3.8): the call to action covered the pack | The list of the 15 leaves first, the call to action moves to the top, the pack swaps places below (4.1-7.8) |
| The boost comment covered the boosted kart | Moved below it |
| Cards of the anvil and the shark lit only the kart | The culprit is lit too |
| Effects covered four spoken names or jokes | Shorter and quieter there |

## Second cut: slower and clearer (2026-12-23)

The owner liked the first cut (58.6 s) but found it too fast: names and scenes were hard to read, hear and follow. The
choreography is the same; `config/race1_clear.yaml` says how fast each piece of it is played, `pkc_anim/race1_clear.py`
turns that into real in-between frames (not repeated ones) at positions counted in twelfths of a planned frame.

- 91 s. Every elimination is in slow motion (a third of the speed), then a still card, then it goes on.
- A calmer voice take with one name at a time. Each name on a card comes in when the voice says it.
- One big name plate at a time where the scene allows it; small plates only on the grid and in the last shot.

```
.venv/bin/python -I pkc_anim/render.py --reel race1_clear --samples 8 --threads 1 <shot>   # reuses renders/race1/anim
.venv/bin/python -I pkc_audio/race1_audio.py --clear
.venv/bin/python -I pkc_trailer/race1.py --clear [--part k/n]                              # parts carry no sound
```

Virality review, same method, on a preview made of the frames of the first cut:

| Found | Changed |
|---|---|
| Seconds 5-9 weak (1.6-4.9), right after the hook, where people leave | "Thirty-one left" dropped (the counter shows it), start lights at full speed: GO comes 0.9 s earlier |
| The second name of the crash card was up for 0.7 s | The card holds 0.55 s longer |
| Length: 91 s against the 30-59 s that does best on average | Kept: clarity was the request. The risk is retention in the second half |

The mix was transcribed with Whisper (small.en): every line is understood, with names spelled its own way.

The friend boost in this cut is a real one: somebody commented the code of kart 23's driver. Who it was is in
`data/local/boost_race1.yaml` (git-ignored, copy in the project files); the code is masked in the picture.

## Third cut: shorter, with the standings (2026-12-23)

The owner found the second cut (93 s) too long and visibly slowed down. This one lasts 70 s, the last 3 of them a timing
screen with all 32. It replaces the second cut in `config/race1_clear.yaml`.

- Action at 10-12 twelfths of the filmed speed; only the instants of an impact go down to 6. Below 9 it looks slowed down.
- The same calm voice take, 12 % faster at the same pitch (`rubberband`), with the pauses shortened and four lines dropped.
- `race1.standing()`: the order of the last shot, then the eliminated from the last one out (16th) to the first (32nd).
  There is no simulation behind it. The boosted kart leads, in the shot as well.
- `render.py --near 2` skips a frame when one within 2 twelfths of a frame (3 ms) is already rendered.

Review: nothing under 3.5 except the joke after the first explosion (2.0) and the standings, which stand still on purpose.
