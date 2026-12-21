# Trailer "Episode 0": storyboard and animatic

45.1 s, 9:16, 1080×1920, English. All timings live in `config/trailer.yaml`: the shots, the voice lines and
their pieces, the `events` (kart drop, ticks, lights…) and the music `bars`. The animatic, the animation and
the sound effects all read that file, so changing a time in one place moves picture, graphics and sound together.

![Animatic frames](img/m3_animatic_sheet.png)

## Concept (owner's brief, rounds 4 and 5)
The track is **empty**: a kart exists only when someone claims it. A short **"how it works"** scene shows it step by
step: a pixel phone with an **EXAMPLE** post, a cursor that taps the comment field, **types the colour** letter by
letter, posts it, taps **FOLLOW** and the **heart**. Then the phone drops away and **the kart falls from the sky**
with the commenter's name and colour. The phone is a generic social-post layout drawn in the project's own pixel
style (no third-party logo or interface art). Example handles all contain a hyphen (`your-name`, `your-rival`…):
Instagram does not allow hyphens in usernames, so none of them can be a real person's account.

## Music
The owner's track `Final_Lap_Triumphs.mp3`, **170.03 BPM** (beat grid fitted on the track: bar 1.4115 s), cut from
1:51.70 so that the drop (2:01.51) lands at **9.81 s** on the circuit reveal. The intro is two bars shorter than
the first animatic (owner: hook and prize were too long). With the Gemini voice (Orus), whose natural read is longer,
one bar moved from the race to the opening: half to the hook, half to the prize scene. Every cut is on a bar line
or a beat. During "this track is empty" the music is muffled (low-pass) for two bars under a
wind bed. The music ducks under the voice (sidechain); the final mix is −14 LUFS with true peak −1 dB.

## Shot list
| # | Time (s) | Shot | Picture | Voice | Graphics |
|---|---|---|---|---|---|
| S01 | 0.00–3.46 | HOOK | Black, the engine starts and revs; a kart in darkness, cyan rim light. M4: animated (revs, wheelspin, launches past the camera) | "Are you a racist?" "Because this is YOUR race." | — |
| S02 | 3.46–9.81 | SECRET PRIZE | Impact cut to a dark void; a golden backlit trophy silhouette, turning light rays. Never revealed | "And there's something else…" "The winner of the first race gets a secret prize." "You don't know what it is." "But trust us…" | SECRET PRIZE slams in on the words (6.86); "???" on "You don't know" (7.57) |
| S03 | 9.81–14.05 | CIRCUIT REVEAL | **Drop**: flash, impact kick, aerial sweep over the empty Monza at golden hour | "…you'll want it." "Welcome to the ultimate follower championship!" | Title PIXEL KART / CHAMPIONSHIP, EPISODE 0 – MONZA |
| S04 | 14.05–16.87 | EMPTY TRACK | Low wide shot of the empty pit straight. Music muffled, wind | "But this track…" (pause) "is empty." (on the bar) | DRIVERS 000, blinking red |
| S05 | 16.87–22.52 | HOW IT WORKS | Pixel phone over the dimmed track. Cursor: taps the comment field (17.58), types **red** (17.93/18.11/18.28), POST (18.99), FOLLOW (20.05), heart (21.10, on the bar). The phone drops away (21.63); a light beam opens in the sky | "Here's how it works." Then each button is spoken on its tap: "Comment!" (POST), "Follow!", "Like!" (heart); the stressed syllable starts on the tap | Steps across the top: 1 COMMENT · 2 FOLLOW · 3 LIKE, the active one glows, done ones get a gold tick. Posted comment "your-name red" highlighted |
| S06 | 22.52–26.75 | KART DROP | The red kart falls in the beam (22.52), lands a beat later (22.87): impact; cut close to the rear wing: **YOUR-NAME** | "Every follower gets their own kart." "Your username." "Your color." "Your machine." | DRIVERS 001; KART #001 ASSIGNED |
| S07 | 26.75–29.57 | THE GRID FILLS | Karts rain onto the grid | (music, landings on the beat) | Flood of example comments (accelerating); DRIVERS counter to 029 |
| S08 | 29.57–36.63 | RACE | Cuts on bars, wheel and onboard on half bars: low tracking · side tracking · rear-wheel close-up · onboard · overtake · sweeping corner (Parabolica) | "Hundreds of drivers." "One track." (on the cut) "One champion." (on the cut to the overtake) | Live timing tower; at 34.5 YOUR-NAME passes YOUR-RIVAL for the lead. Floating name tags only in the two wide shots, never overlapping |
| S09 | 36.63–45.10 | CALL TO ACTION | Starting grid from behind, one **empty glowing slot** | "Like." "Follow." "Pick your color." "Comment below and claim your kart!" … "Your kart is waiting." | Rules card (each step ticks on its spoken word), 12 colours, ANY LANGUAGE WORKS · 1 ACCOUNT = 1 KART · YOUR FIRST COLOR IS FINAL · RACE 1 WINNER: SECRET PRIZE. Five red lights on the beats (39.45–40.87); card leaves, lights hold red over YOUR SLOT. End card at 42.28 |

The video says "like, follow, comment" as the owner asked. Technically a kart is assigned for a valid colour comment
only: likes and follows are never checked or claimed as verified.

## Sound effects (first pass, `pkc_audio/sfx.py`)
All synthesised in code from the shared `events` (no sample libraries): starter and 2-stroke engine revs in the
hook, cut dead on the prize impact; shimmer on SECRET PRIZE; riser and impact on the drop; phone whooshes, taps,
typewriter keys, post swoosh, follow pop, like pop; the beam hum building to the kart's fall; landing thump; small
landings on the beat while the grid fills; a three-kart engine bed and passes in the race; light beeps; end-card hit.
M4 replaces the race bed with per-kart engines with Doppler, tyres and crowd from the simulation.

## Screen layout
Everything sits inside the Reels safe area: at the 360×640 internal resolution, the Instagram interface covers
roughly the top 73, the bottom 140 and the right 40 pixels. Graphics use pixel fonts (Press Start 2P,
Silkscreen) at integer sizes with no anti-aliasing. Fades use ordered dither instead of blending, so the overlays
keep the same pixel grid as the 3D image. Camera shake: only three impacts kick the camera (prize impact, drop,
kart landing), by 2–4 pixels, settling in about 0.3 s; never on the broadcast graphics. No constant shake (owner,
round 5: it looked unnatural and confusing; on a pixel grid any rumble reads as the whole picture jittering).

## Animatic
`pkc_trailer/animatic.py` composes the 14 storyboard stills (`pkc_render/storyboard.py`, 1–8 s each to render)
with every overlay, shake and flash, and muxes `renders/trailer/audio/trailer_mix.wav`:

    .venv/bin/python -I pkc_render/storyboard.py   # stills (about 1.5 min)
    .venv/bin/python -I pkc_audio/trailer_audio.py # voice, music edit, sound effects, mix
    .venv/bin/python -I pkc_trailer/animatic.py    # renders/trailer/animatic.mp4 (30 fps, about 40 s)

It contains no animation yet: its job is to approve timing, shot order, graphics and sync before the animation
passes. Checked: the audio in the MP4 is offset 0 ms against the mix; at the drop the music (9.80 s), the impact
(9.81 s) and the cut (first frame after 9.812) line up.

## Voice
Gemini 3.8 Flash TTS, voice **Orus** (`pkc_audio/vo_gemini.py`): a directed read (audio profile, scene, a note per
line), one request for the whole script plus one retake of the opening at a brisker pace. Pieces are cut at the
pauses and cached; the timeline places each piece on its time. A TTS model can change or swallow a word, so
every take is transcribed back (`pkc_audio/vo_check.py`) and compared with the script before it is used. Kokoro
stays available offline (`voice.engine: kokoro`).

## Animation (M4)
Every shot is a per-frame plan (`pkc_anim/shots.py` race shots, `pkc_anim/story.py` the rest): kart poses,
camera position/target/lens, lights and props. Cameras use critically damped springs; shake only on impacts.

| Shot | Time | What moves |
|---|---|---|
| Hook (void) | 0.00–3.46 | Rim light flickers on, the driver turns to camera, revs, burnout smoke, launch past the camera |
| Prize (void) | 3.46–9.81 | Orbit around the trophy silhouette, back light pops on the hit, a light sweep crosses it, gold motes |
| Reveal | 9.81–14.05 | Drone dive from above the Parabolica toward the main straight, title card |
| Empty track + how it works | 14.05–22.52 | Slow push down the empty straight; phone demo over it; the light beam opens on the pole slot |
| Kart drop | 22.52–26.75 | The red kart falls 14 m, squashes, hops; dust ring, sparks, gravel; camera cranes to the wing decal |
| Grid fills | 26.75–29.57 | 28 karts fall into their slots on the comment arrivals, front row first; crane in front of the grid rises 35 m |
| Race | 29.57–36.63 | Six shots from the simulated demo race (`pkc_trailer/demo_race.py`): low chase, side tracking, rear-wheel mount, onboard, the overtake for the lead (lands at 34.50), Parabolica crane; the timing tower reads the simulation |
| Call to action | 36.63–45.10 | 29 idling karts, the empty slot glows on the beat, rules card, five lights, crane up for the end card |

Particles (`pkc_anim/fx.py`) are analytic, projected from 3D and depth-tested against the render: tyre dust
on kerbs, burnout smoke, landing dust/sparks/gravel, exhaust, gold motes. The compositor
(`pkc_trailer/compose.py`) adds them and the live graphics to every frame.

### Render cost (measured on this 4-core machine, 32 samples, 360×640)
| Shot type | Frames | s/frame | Time |
|---|---|---|---|
| Race shots | 423 | 8.7 | 61 min |
| Call to action | 508 | 4.9 | 41 min |
| Empty track | 508 | 4.0 | 34 min |
| Reveal, drop, grid fill | 678 | ~5.5 | 62 min |
| Hook | 208 | 3.3 | 11 min |
| Prize | 381 | 0.9 | 6 min |
| **Total** | **2706** | | **about 3.6 h**, plus 2 min to compose |

Measured on the real run (2026-12-21): 3 h 23 min for all frames, 2 min to compose, 2 min for the
phone copy (`trailer_phone.mp4`, crf 17). Final file: 1080×1920, 60 fps, 2706 frames, 45.1 s, H.264 High
33 Mbit/s + AAC 256 kbit/s 48 kHz, integrated loudness -14 LUFS, true peak -3.2 dBFS; the prize hit,
the drop and the kart landing flash within one frame of their sound.

The cloud machine stops a few minutes after the session goes idle (processes die, files survive), so a
long render must run while the session is active; `render.py` resumes from the frames already on disk.

The 12 fps preview (every 5th frame, 8 samples) takes about 25 minutes; 8 and 32 samples look almost the same
after the denoiser and the palette, so 32 is kept only for frame-to-frame stability.
