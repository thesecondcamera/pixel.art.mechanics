# Race 4, part 2: one brother has to stay

Story by the page's owner. 25 karts start, 18 are classified; who goes out is decided by the points of part 1.

| Voice lines | What happens | Out |
| --- | --- | --- |
| (first 1.48 s) | A glimpse: a driver in the mouth of a gun, in tears, "ONE BROTHER HAS TO STAY" | |
| a1 | They all jump, the tank is no longer there | |
| a2, a3 | 19 plants its two saws in the road and rides on them | 3 |
| a4, a5 | 42 shoots at the tank, which dances; whoever is behind it is hit | 4 |
| a6 - a8 | 21 and its burning horses come alongside; a look; three blows | |
| a9 | The others pass each other to see better | |
| a10, a11 | The saws go into the sides of the tank | |
| m1 - m4 | The song begins: there is one way left, and it is for one | |
| k1, k2 | Two children, two toy cars | |
| m5, m6 | In the gun without a kart; the button; the shot; the explosion; a smile in the fire | |
| z1 - z3 | Over the line in the air; classification, "comment KART" | |

## Files
- `config/race4_part2.yaml`: script, events, shots. Up to `M@0` the voices lead, as in part 1; then the song does: `M@x` is x bars after it begins (2.963 s a bar) and a line with `bar:` has its place in the song. The shot falls on bar 8, where the whole choir comes in.
- The song ("Love Me", JMSN) is copyrighted and **not in the repository**: `data/local/love_me.wav`. Without it the mix has voices and effects only (also written every time as `mix_nosong.wav`).
- `pkc_anim/race4_part2.py`: 28 plans on the machines of part 1. `pkc_render/duel_props.py`: half karts, the button, tears, toy cars, a cardboard gun, the children's room. `pkc_anim/pilot.py`: `kneel` and `flying`.
- `pkc_trailer/race4_part2.py`: no race graphics during the song, two black bands; old film for the memories; the face over the explosion.
- `pkc_audio/race4_part2_voice.py`, `pkc_audio/race4_part2_audio.py`, `tests/test_race4_part2.py`. `PKC_CHECK=model` chooses who transcribes the takes.

## Make it
    .venv/bin/python -I pkc_anim/render.py SHOT... --reel race4_part2 --samples 5 --threads 1 --prefilter FAST --out renders/race4_part2/anim
    .venv/bin/python -I pkc_audio/race4_part2_audio.py
    .venv/bin/python -I pkc_trailer/race4_part2.py --part 0/4      # to 3/4, then ffmpeg -f concat with audio/mix.wav

## Virality review
Method: `viral-video-prediction-agent.md` (see `docs/07_FORMATION_LAP.md`): a checklist and a measure of the movement, not a score.

- Opening: the tears in the gun with "ONE BROTHER HAS TO STAY" raise a question that is only answered after 47 s; the words sit under the face, not over the tears. Seven go out within the first 14 s.
- The stretch with little movement (28-52 s) is the talk of the two: slow on purpose, faces fill the picture, each voice has its captions.
- Ending: 2.4 s of pauses taken out between the line and "NEW CHAMPION"; "COMMENT KART" is on for about 3 s.
- Something to send: the children with the toy cars.
- Known limits: 75 s; the song may be muted on a business account, so there is a version without it.
