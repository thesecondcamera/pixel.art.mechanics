# Race 4: entries open

38.2 s, 60 fps. The maker of the game is near the bottom of the board of their own game, bolts a rocket and two turbojets onto
their kart and does a "lap" of two seconds through the infield. Then the entries, the gold name and the gold star of who wins.

| Part | File |
| --- | --- |
| Voice lines, events, shots | `config/race4_open.yaml` |
| Voice (Gemini, Orus) | `pkc_audio/race4_open_voice.py` |
| Effects, beep, mix | `pkc_audio/race4_open_audio.py` |
| Plans and particles | `pkc_anim/race4_open.py` |
| Rocket, turbojets, flames, scorch, star | `pkc_render/dev_props.py` |
| Graphics, stills, cover | `pkc_trailer/race4_open.py` |

    .venv/bin/python -I pkc_audio/race4_open_audio.py
    .venv/bin/python -I pkc_anim/render.py e_enough --reel race4_open --samples 5 --threads 1 --prefilter FAST --out renders/race4_open/anim
    .venv/bin/python -I pkc_trailer/race4_open.py --part 0/4
    .venv/bin/python -I pkc_trailer/race4_open.py --cover 23.4 cover.png

## Gold name and star, for the next reels
An entry of the grid json may carry `"gold": true` (letters in gold on the kart) and `"star": N` (the star with the number of the
race won, on the nose; only if the driver chose it in the garage). `wear_star` in `pkc_render/dev_props.py` follows the shape and
the place of the star on the site.

## Data
The board and the grid hold real usernames: they stay in `data/local/` (git-ignored), like the voice takes in `cache/`.
