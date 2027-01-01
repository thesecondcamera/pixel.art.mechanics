# Quiz "Where do you pass?" (S bend in Neon City)

10 s, 30 fps, 1080 x 1920. Same filming set as [32_SIX_PROMPTS.md](32_SIX_PROMPTS.md), files in `pkc_trailer/neon_quiz/`. The karts
never stop: five moving shots (approach, A, B, C, approach again) and the last frame meets the first.

- New quiz on any bend of the track: change `WAY` (the three lines, metres from the middle, minus = left), `rivalAt`, the shots `SHOTS` in `timeline.js`, and the
  words in `over.py`. Voice: `config/neon_s_bend.yaml`, `pkc_audio/neon_s_bend_voice.py`, then `cut.py`, `audio.py`.
- Each option is cut before its result is seen, so the film never gives the answer.
- Render: about three minutes on 4 cores, five `cap.cjs full` at once, split at the shot borders (81, 134, 185, 243).
