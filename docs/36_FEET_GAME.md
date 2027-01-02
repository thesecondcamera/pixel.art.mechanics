# Feet on the floor (rhythm game, 25 s)

The viewer drives with their own feet: left brakes, right is the gas. Driver's view above, pedals below, blocks fall on the beat (140 bpm).

1. `prof.mjs` (node) computes speed and braking points of a lap of the village track -> `prof.json`; `plan.py DIR` puts the brakes on the beat and lists the blocks -> `run.json`, `plan.json`. New level: change `BR`, `GAP`, `PAT`.
2. World: `main.js`, `build.mjs`, `cap.cjs full from to out` (needs the site source in `/home/user/sito` with `npm install`, work folder `/home/user/feet`, `H=900`). Four parts at once: eight minutes.
3. Boots, pedals, wheel and gloves: `pkc_render/kart_feet.py` (Blender, 5 + 17 pictures, used again for every level).
4. Voice `PKC_REEL=feet_game`, sound `pkc_audio/feet_game_audio.py DIR`, lettering and video `over.py DIR --video`.
