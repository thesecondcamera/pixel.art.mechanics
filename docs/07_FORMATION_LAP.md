# Reel "Formation lap" (pre-race)

41.0 s, 13 shots, `config/formation.yaml`. Goal: reach first (watch time and shares), then new entries.

**Idea.** "One rule on the formation lap: don't crash." Everything goes wrong at once: barrel roll, loosened wheel
that overtakes the leader, bananas, a kart in the tyre wall, a kart that flies. Then the invitation (comment a
colour, same phone and cursor as the trailer), the friend code, the boost it gives, and a damage report that names
every driver. The last line, "Same rule.", leads back into the first one.

| Piece | File |
|---|---|
| Timeline, voice script and direction, cards, damage report | `config/formation.yaml` |
| Motion of karts, props and cameras, particles | `pkc_anim/formation.py`, props in `pkc_render/props.py` |
| Graphics: captions, freeze-frame cards, phones, ticket, report | `pkc_trailer/formation.py` |
| Music edit, voice takes, effects, mix | `pkc_audio/formation_audio.py` |

```
.venv/bin/python -I pkc_anim/render.py --reel formation --step 5 --samples 4 <shots>   # preview frames
.venv/bin/python -I pkc_audio/formation_audio.py [--no-voice]                          # mix.wav
.venv/bin/python -I pkc_trailer/formation.py --preview                                 # preview.mp4
```

**Names stay out of the repository** (it is public): the roster exported by the Paddock goes in
`data/local/roster.json`, nicknames the voice may use in `data/local/nicknames.yaml`. Both are git-ignored. Without
them the reel builds with `example-N` names.

**What the reel promises and the software does not do yet.** The friend comments a driver's code under a race
video and the driver gets a boost. The Paddock today counts a code only together with a colour (a registration).
Before the first race video it must accept a code alone under a race video, once per friend, and hand the boosts
to the race simulation.

The music (`assets/audio/music/apex_corner_sprint.mp3`) is not in the repository either: a copy of it, of the roster
and of the nicknames is in the project files, `formation-lap/source/`.

## Virality review and second cut (2026-12-21)

The owner asked for a review with `viral-video-prediction-agent.md` (ChrisRoyse/610ClaudeSubagents). That file is a
prompt, not a trained model: it brings no data and no predictor, and its own rules forbid a prediction without
platform data ("Never claim prediction without actual API data"). So there is **no virality score**. Its video
analysis step (frames, audio, text, pattern matching, specific recommendations) was applied by measuring the video.

| Measured on the first cut | Second cut |
|---|---|
| Seconds 0-2 had little motion (5.5 mean frame difference; the action shots have 15-30): the crash came at 2.2 s, when many have already swiped | Cold open: tyre wall and flying kart while the voice says "One rule: don't crash" (37.6 in the first second) |
| Seconds 24-27 almost still (0.6-0.9): phone over a parked grid | The pack races behind the phone and the post plays the opening crash (5.5-11.9) |
| Second 33 almost still (1.2): the friend's phone | Drone footage behind it, the loose wheel in the post (5.0) |
| Freeze-frame jokes: 8 px letters for half a second, unreadable on a phone | Letters twice as big, the card stays 0.4-0.6 s after the freeze |
| Seconds 13-14 slow (2.3): small karts far away | Long lens on the thrower, then on the banana in the air (13.4) |
| Name tags and damage report in the smallest font | Larger font |
| Length 41 s | Kept: 30-59 s reels do slightly better than average in Buffer's 2.7 million reels, 30-60 s in Socialinsider's 9.8 million |

`--cut 1` builds the version from before the review, `--cut 2` (default) the reviewed one.
