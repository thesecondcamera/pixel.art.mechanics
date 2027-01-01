# Three seven-second reels that look for drivers (trial reels)

"COMMENT KART" is on a red sign and in the voice from the first frame. 1080 x 1920, 30 fps, about 15 minutes of render for all three.

| Reel | Folder | Idea |
| --- | --- | --- |
| a, 7.2 s | `neon/` | The kart marked YOU has no driver: it weaves, bangs a rival, spins |
| b, 6.6 s | `steam_drop/` | Comment KART and a kart falls out of the sky; then the pack arrives |
| c, 7.0 s | `steam_throw/` (same `main.js` as b) | "I'll throw you off this airship": a thousand karts pour over the edge, then the empty seat |

- Work folders: `/home/user/quiz`, `run_b`, `run_c`. Website source in `/home/user/sito`; for Neon a copy `/home/user/sito_neon` with `site_switches.patch`
  (see `32_SIX_PROMPTS.md`; fix the `---` paths, then `patch -p0` from `src/game`). Crowds: `sim.mjs`, runs listed in `33_RACE7_ENTRIES.md`.
- Voice: `config/driver_wanted.yaml`, `pkc_audio/driver_wanted_voice.py`. Cuts, words and times: `reels.py`. Then `audio.py a|b|c`, `over.py a|b|c`.
- A new version: change the words in `reels.py`, or the shots in a `timeline.js`.
