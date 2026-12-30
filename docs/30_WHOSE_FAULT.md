# Whose fault? (quiz, 11 s)

Second A, B or C quiz on the hairpin of [How do you pass?](29_PASS_CHOICE.md). Two karts touch: A blue, B red, C nobody. There is no right answer on purpose.

| Step | Command |
|---|---|
| Kart model (once) | put the glb in `assets_raw/kart/`, then `.venv/bin/python -I pkc_render/kart_template.py` |
| Test frames | `.venv/bin/python -I pkc_anim/whose_fault.py --times 0,2.9,5.9 --out DIR` |
| Frames | two processes, `--part 0/2 --threads 2` and `--part 1/2 --threads 2`, about an hour |
| Mix | `.venv/bin/python -I pkc_audio/whose_fault_audio.py` |
| Video, cover | `.venv/bin/python -I pkc_trailer/whose_fault.py --video OUT.mp4`, `--cover OUT.jpg` |

- `AT` is where the karts are when they touch, `left()` the speed before it (race speed, then slow motion), `karts()` the spin after it.
- The replay (3.95 to 4.75 s) is not rendered: the lettering step plays the crash frames backwards with torn tape lines.
- Voice takes: `cache/vo_gemini/Orus/fl_whose_fault`, script in `config/whose_fault.yaml`.
