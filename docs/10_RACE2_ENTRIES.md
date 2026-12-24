# Reel "Race 2: entries open"

50.6 s, 1080 x 1920, 60 fps. It presents the rules valid from race 2 (comment KART, PIN by direct message, one account for
every race, friend code, old drivers comment again), the website's garage and museum, and opens the entries.

The opening: karts charging the camera, a drift duel and a leap over the camera ("the weirdest race in the world, but
you will love it"), then five short moments of race 1 (sharks, aliens, giant wheels, mechanical arms, explosions), read
from the frames in `renders/race1/anim`, which must be rendered first. The new karts carry invented names. The first
version opened with a solid mouse pointer acting on the karts; it was removed on request, everywhere. The pointer that
taps the filmed pages stays.

```
.venv/bin/python -I pkc_anim/render.py --reel race2_open --samples 8 --threads 1 o_charge ...      # four processes on four cores
PLAYWRIGHT=... node pkc_trailer/film_race2.cjs <site preview.html> data/local/web/race2 <events.json> 60 stills|garage|museum
.venv/bin/python -I pkc_audio/race2_open_audio.py
.venv/bin/python -I pkc_trailer/race2_open.py --part 0/4 ...
```

`events.json` is the `events` block of `config/race2_open.yaml`. The filmed copy of the website needs a white driver
"your-name" (`no: 4`) in `src/data.js`; the live site is not touched.

## Virality review (2026-12-24)

Same method as `docs/07_FORMATION_LAP.md` (a prompt: no score exists), measured as mean change between moments 0.1 s apart.

| Found | Changed |
|---|---|
| First frame without words | "YOUR BOSS." is there from frame 0; the last line, "Who are you bringing?", leads back into it |
| Comment scene almost still for two seconds | Slow push towards the field, stamp "KART #004 IS YOURS!" |
| Direct message still | Push towards the PIN, four corners round it |
| Empty museum case still, and unclear | A gold plate with YOUR-NAME lands in it |
| Captions over the text of the pages | Moved below, shortened, some removed |
| Neon under the kart looked like a raft | Thin tubes and a light on the tarmac |
| The free box of the grid was at the edge, far away | It is the first box, near the camera, with "YOUR SPOT" |

## Second review, new opening (2026-12-24)

| Found | Changed |
|---|---|
| Three explosions under one word, too fast to read | Two, then the anvil has its own words, "AND MORE!" |
| Smoke hid the karts in the leap | About a third of the puffs |
| The call to action covered the comment field | Caption moved below the field |
| "Race in a few days" was only spoken | It is also written, over the kart that drops |
| 1.7 s of empty track before "Race 2, entries open" | The grid lights up a second earlier, with the voice |
