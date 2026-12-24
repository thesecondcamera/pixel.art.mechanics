# Reel "Pick a kart!" (looking for race 2 drivers)

30.0 s, 1080 x 1920, 60 fps. A stranger picks red, blue, yellow or green. All four are wiped out; the white kart that nobody
was offered, empty and in the picture from the first frame, rolls over the line. It needs a driver: comment KART.

One idea, no driver names, no rules, no website: those are in the caption. Timeline, words and times: `config/race2_pick.yaml`.

```
.venv/bin/python -I pkc_anim/render.py --reel race2_pick --samples 8 --threads 1 k_pick ...      # four processes on four cores
.venv/bin/python -I pkc_audio/race2_pick_audio.py                                                # mix.wav
.venv/bin/python -I pkc_trailer/race2_pick.py --part 0/4 ...                                     # four parts, then concat + mix
```

## Why this shape (public pages read on 2026-12-24)

| Reel | Views | The account's other recent reels |
|---|---|---|
| marbleracingmayhem, "Choose your color! Comment your choice!" | 42.2M | 27K to 282K |
| marbleracingmadness, "Can you pick the winner?" | 4.4M | 5K to 48K |
| marbleracingmadness, "Pick your marble and tell us how it did" | 3.7M | same |
| marbleracingmadness, "Pick your marble!" | 1.8M | same |

In all four the viewer takes a side before the start, so there is a reason to stay to the end and to write how it went.
It is not a guarantee: a small account with the same format (chooseamarble) stays between 1.8K and 3.2K.

## Virality review (2026-12-24)

Same method as `docs/07_FORMATION_LAP.md` (a prompt: no score exists), plus the mean change between moments 0.1 s apart.

| Found | Changed |
|---|---|
| The shark passed through red, and its mouth looked empty | Red is thrown onto the teeth and goes down with its wheels out |
| The caption covered blue while it was going up | It ends as the beam takes the kart |
| The plate hid yellow stuck to the wheel, the joke itself | The plate comes after the kart has gone round |
| Crossed names in the strip were hard to read | Only the cross is left |
| "Nobody picked white!" too small on a phone | Three words, full size |

Kept on purpose: one second almost still after the anvil (the silence before "who is that?"). The call to action lasts 3.8 s
after the last line of the story, just above the 3 s we set ourselves, because the word to comment must be read and heard.

## Second version: the steering wheel (2026-12-24)

Simone saw that the white kart's steering wheel was broken. `pose_wheels` replaced the tilt of the column with the turn, so
on every kart the wheel lay flat and swung across; hands hid it until now. The tilt is kept, and the kart without a driver
gets a round wheel (`round_steering_wheel`): the model's own, two loose grips, reads as horns with nobody holding it.
