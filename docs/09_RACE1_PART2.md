# Reel "Race 1, part 2"

68.9 s, 15 shots and a phone scene, `config/race1_part2.yaml`. 15 karts start, 12 go out, kart 23 wins on a friend boost.
The owner decided the winner and the ending; second and third place are a story choice, no simulation behind them.

| Piece | File |
|---|---|
| Timeline, voice script and cuts, action clock, cards, name plates, who goes out when | `config/race1_part2.yaml` |
| Motion of karts, props and cameras, particles | `pkc_anim/race1_part2.py`, props in `pkc_render/props.py` |
| Graphics: strip of 15, comment, photo finish, final standings | `pkc_trailer/race1_part2.py` |
| Phone scene: Instagram page, link in bio, the website's museum, cursor and steps | `pkc_trailer/instagram_page.html`, `pkc_trailer/film_site.cjs`, `pkc_trailer/phone_tour.py` |
| Voice take, mix | `pkc_audio/race1_part2_voice.py`, `pkc_audio/race1_part2_audio.py` |

```
.venv/bin/python -I pkc_anim/render.py --reel race1_part2 --step 10 --samples 4 --threads 1 <shots>  # preview
.venv/bin/python -I pkc_anim/render.py --reel race1_part2 --samples 8 --threads 1 <shots>            # final; 4 at once
PLAYWRIGHT=<module> node pkc_trailer/film_site.cjs <site>/dist/preview.html <name.txt> data/local/web/film 60    # phone scene
.venv/bin/python -I pkc_audio/race1_part2_audio.py                                                   # mix.wav
.venv/bin/python -I pkc_trailer/race1_part2.py --part k/4   # silent quarter, k = 0..3
.venv/bin/python -m pytest -q tests/test_race1_part2.py
```

**Names stay out of the repository** (it is public): kart numbers only. Roster, spoken names, the friend's name and the
voice take are git-ignored; copies are in the project files, `gara-1-parte-1/` and `gara-1-parte-2/`. The friend code is
masked in the picture. The voice pieces are cut by hand (`cut` in the timeline): do not split the take again.

**Who fills which elimination** was drawn at random, apart from the karts with a story from part 1:
`random.Random("gara-1-parte-2-2026-12-23").sample([1,2,4,7,12,13,14,15,27,31], 10)`.

**Pace.** `slow` is the action clock: normal speed, slow only at the instant of an impact and on the finish line.

## Virality review (2026-12-23)

Same method as `docs/07_FORMATION_LAP.md` (a prompt: no score exists), measured on the preview.

| Found on the first cut | Changed |
|---|---|
| The giant tyre, which is the hook, was small in the first second | Bigger and nearer |
| The friend came into view late and the plate covered them | Falls straight down the line of sight, plate below |
| Empty wait before the finish line | Shortened |
| Museum washed out, the site address covered the engraved name | Darker room, wider plaque higher in the picture |
| Many plates at once around the tyre and the shark | Small tags, gone before the shark |
| Effects covered two spoken names in the banana scene | Quieter there |

The least moving seconds are meant to be: the wait before the saucer throws back, the finish line, the trophy, the
standings.

## Second cut (2026-12-24)

The owner found four movements or bodies unconvincing and wanted the way to the museum shown on real pages.

| Remark | Changed |
|---|---|
| The tyre moves in no physical way after the bite | One parabola, the roll it had, one steady topple away from the shark; the air goes out on landing |
| The slide on the bananas is unclear | No more waltz: each kart spins along its own line and brakes as a slide does; the last to slip is the fastest, so they meet |
| The friend looks like a spider, knees backwards, huge backside | `props.friend_joints()`: limb lengths of an adult, joints found by two-bone reach, feet on the bumper, hands on the fairing; eight flailing poses in the air |
| Show follow, link in bio and the site with the cursor | Phone scene, 8.2 s, in place of the 3D engraving |

Also fixed: `render.py` put a kart on the roof of a gantry for the frames in which it passed under it.
The name on the trophy in the filmed site is typed into the preview's engraving tool: the public site must show it when
the reel goes out.
