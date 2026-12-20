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
1:53.11 so that the drop (2:01.51) lands at **8.40 s** on the circuit reveal. The intro is three bars shorter than
the first animatic (owner: hook and prize were too long); the three bars went to the "how it works" scene. Every
cut is on a bar line or a beat. During "this track is empty" the music is muffled (low-pass) for two bars under a
wind bed. The music ducks under the voice (sidechain); the final mix is −14 LUFS with true peak −1 dB.

## Shot list
| # | Time (s) | Shot | Picture | Voice | Graphics |
|---|---|---|---|---|---|
| S01 | 0.00–2.75 | HOOK | Black, the engine starts and revs; a kart in darkness, cyan rim light. M4: animated (revs, wheelspin, launches past the camera) | "Are you a racist?" "Because this is YOUR race." | — |
| S02 | 2.75–8.40 | SECRET PRIZE | Impact cut to a dark void; a golden backlit trophy silhouette, turning light rays. Never revealed | "And there's something else…" "The winner of the first race gets a secret prize." "You don't know what it is." "But trust us…" | SECRET PRIZE slams in on the words (5.60); "???" on "You don't know" (6.47) |
| S03 | 8.40–12.64 | CIRCUIT REVEAL | **Drop**: flash, impact kick, aerial sweep over the empty Monza at golden hour | "…you'll want it." "Welcome to the ultimate follower championship!" | Title PIXEL KART / CHAMPIONSHIP, EPISODE 0 – MONZA |
| S04 | 12.64–15.46 | EMPTY TRACK | Low wide shot of the empty pit straight. Music muffled, wind | "But this track…" (pause) "is empty." (on the bar) | DRIVERS 000, blinking red |
| S05 | 15.46–21.10 | HOW IT WORKS | Pixel phone over the dimmed track. Cursor: taps the comment field (16.16), types **red** (16.52/16.69/16.87), POST (17.58), FOLLOW (18.63), heart (19.69, on the bar). The phone drops away (20.22); a light beam opens in the sky | "Here's how it works." Then each button is spoken on its tap: "Comment!" (POST), "Follow!", "Like!" (heart); the stressed syllable lands on the tap (±0.04 s) | Steps across the top: 1 COMMENT · 2 FOLLOW · 3 LIKE, the active one glows, done ones get a gold tick. Posted comment "your-name red" highlighted |
| S06 | 21.10–25.34 | KART DROP | The red kart falls in the beam (21.10), lands a beat later (21.46): impact; cut close to the rear wing: **YOUR-NAME** | "Every follower gets their own kart." "Your username." "Your color." "Your machine." | DRIVERS 001; KART #001 ASSIGNED |
| S07 | 25.34–28.16 | THE GRID FILLS | Karts rain onto the grid | (music, landings on the beat) | Flood of example comments (accelerating); DRIVERS counter to 029 |
| S08 | 28.16–36.63 | RACE | One bar per shot: low tracking · side tracking · rear-wheel close-up · onboard · overtake · sweeping corner (Parabolica) | "Hundreds of drivers." "One track." (on the cut) "One champion." (on the cut) | Live timing tower; at 34.5 YOUR-NAME passes YOUR-RIVAL for the lead. Floating name tags only in the two wide shots, never overlapping |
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
passes. Checked: the audio in the MP4 is offset 0 ms against the mix.

## Next: animation (M4)
- Hook: the kart comes alive (engine start, revs, rear wheel spinning, smoke) instead of a still frame.
- Kart drop: a real fall with squash on landing, dust ring, sparks, and the decal readable on the push-in.
- Grid fill: 28 karts falling in sequence on the comment arrivals.
- Race: simulated racing lines for 25–40 karts (`track.npz` racing line, speed profile, per-driver offsets),
  overtakes, wheel spin, steering, camera rigs with inertia; the leaderboard driven by the simulated order.
- Race sound from the simulation: per-kart engines, passes with Doppler, tyres, crowd.
- Final render at 60 fps (about 2,700 frames, 4–5.5 h on this machine), started by the owner overnight.
