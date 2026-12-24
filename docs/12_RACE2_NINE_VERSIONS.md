# Nine test versions of "Pick a kart" (race 2)

Asked for after the first insights of the published version (2026-12-24, about three hours in): skip rate 26.4%, half of the
viewers gone by second 8, then almost nobody until second 22, sends 0.0%. Every version changes one thing on purpose.

| Version | Seconds | What it tests |
|---|---|---|
| v1_squalo_subito | 26 | The first gag at 1.5 s instead of 5 s; the request to send it at 3 s instead of 28 s |
| v2_un_metro | 15 | One story only, already at its peak in the first frame: a win that is lost one metre from the line |
| v3_cosa_puo_andare_storto | 11 | The shortest: one gag, about 11 s, seen from behind; it can be watched to the end without noticing |
| v4_quel_amico | 11 | Made to be sent: it is about a friend of yours, and asks for it out loud |
| v5_venerdi | 11 | A meme everybody has lived, with labels on the pictures; karts are only the stage |
| v6_cercasi_pilota | 19 | The invitation is the joke: a serious job advert, and what happened to the last four |
| v7_vince_senza_pilota | 18 | Starts from the end: an empty kart has just won, and you stay to find out how |
| v8_quattro_modi | 12 | Another shape: four accidents at once in four boxes, and everybody gets a number to send |
| v9_quanti_kart | 19 | A challenge to the eye: the fifth kart was always there, so you play it again to check |

```
.venv/bin/python -I pkc_anim/render.py --reel race2_more --samples 8 --threads 1 m_bite m_shark m_ufo m_friday   # needs renders/race2_pick/anim too
.venv/bin/python -I pkc_audio/race2_pick_audio.py          # its effects are cut into the new versions
.venv/bin/python -I pkc_audio/race2_more_audio.py
.venv/bin/python -I pkc_trailer/race2_more.py v4_quel_amico
```

Edits, words and sounds: `config/race2_more.yaml`. New shots: `pkc_anim/race2_more.py` (`m_wheel` is only the base of `m_friday`).
Compare after the same number of hours: skip rate and sends first, then views and KART comments.
