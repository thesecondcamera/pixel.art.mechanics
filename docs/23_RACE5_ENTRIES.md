# Race 5: entries open

32.7 s, 60 fps. A glossy science film ("what happens if you use 100% of your brain?") is interrupted by a kart, then the rules
for somebody who sees the series for the first time, in four numbered steps: comment, paint, drive, score.

| Part | File |
| --- | --- |
| Voice lines, events, shots | `config/race5_open.yaml` |
| Voice (Gemini, Orus), shorter pauses | `pkc_audio/race5_open_voice.py`, `pkc_audio/race5_open_cut.py` |
| Effects, beep, mix | `pkc_audio/race5_open_audio.py` |
| The detailed brain | `pkc_render/brain.py` |
| The brain of the pixel world | `pkc_render/brain_prop.py` |
| Plans and particles | `pkc_anim/race5_open.py` |
| Film of the site, from a private build with invented drivers | `pkc_trailer/film_race5.cjs` |
| Graphics, stills, cover | `pkc_trailer/race5_open.py` |

    .venv/bin/python -I pkc_audio/race5_open_audio.py
    .venv/bin/python -I pkc_render/brain.py --samples 10 --out renders/race5_open/brain
    .venv/bin/python -I pkc_anim/render.py o_drop --reel race5_open --samples 5 --threads 1 --prefilter FAST --out renders/race5_open/anim
    .venv/bin/python -I pkc_trailer/race5_open.py --cut
    .venv/bin/python -I pkc_trailer/race5_open.py --part 0/4
    .venv/bin/python -I pkc_trailer/race5_open.py --cover 9.2 cover.png

## Data
The brain is the fsaverage pial surface (FreeSurfer, from TemplateFlow), in `data/local/brain/`. The footage of past races, the
film of the site and the voice takes stay in `data/local/` and `cache/`, git-ignored.
