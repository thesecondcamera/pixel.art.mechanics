# Trailer "Episode 0": storyboard and animatic

45.1 s, 9:16, 1080×1920, English. All timings live in `config/trailer.yaml`: the shots, the voice lines and
their pieces, the `events` (kart drop, ticks, lights…) and the music `bars`. The animatic, the animation and
the sound effects all read that file, so changing a time in one place moves picture, graphics and sound together.

![Animatic frames](img/m3_animatic_sheet.png)

## Concept (owner's brief, round 4)
The track is **empty**: a kart exists only when someone claims it. The trailer shows how it works with
**example** comments: each comment (with like and follow) **drops a kart onto the track**, with the
commenter's name and chosen colour. The example handles all contain a hyphen (`your-name`, `your-rival`…).
Instagram does not allow hyphens in usernames, so none of them can be a real person's account. Every comment
card carries an EXAMPLE label and is drawn in the project's own pixel style, not as a copy of Instagram's interface.

## Music
The owner's track `Final_Lap_Triumphs.mp3` (172 BPM), cut from 1:48.9 so that the drop (2:01.5) lands at
**12.61 s** on the circuit reveal. Every cut is on a bar line or a beat. During "this track is empty" the music
is muffled (low-pass) for two bars under a wind bed. The music ducks under the voice (sidechain), and the
final mix is −14 LUFS with true peak −1 dB.

## Shot list
| # | Time (s) | Shot | Picture | Voice | Graphics |
|---|---|---|---|---|---|
| S01 | 0.00–4.16 | HOOK | Black, engine start; the kart fades up in darkness, cyan rim light | "Are you a racist?" … "Because this is YOUR race." | — |
| S02 | 4.16–12.61 | SECRET PRIZE | Impact cut to a dark void; a golden backlit trophy silhouette, turning light rays. Never revealed | "And there's something else…" "The winner of the first race gets a secret prize." "You don't know what it is." "But trust us…" "you'll want it." | SECRET PRIZE slams in on the words (8.0 s); "???" on "You don't know" |
| S03 | 12.61–16.86 | CIRCUIT REVEAL | **Drop**: white flash, shake, aerial sweep over the empty Monza at golden hour | "Welcome to the ultimate follower championship!" | Title PIXEL KART / CHAMPIONSHIP, EPISODE 0 – MONZA |
| S04 | 16.86–19.69 | EMPTY TRACK | Low wide shot of the empty pit straight. Music muffled, wind | "But this track…" (pause) "is empty." (on the bar) | DRIVERS 000, blinking red |
| S05 | 19.69–25.34 | FIRST KART DROP | Example comment over the empty track → light beam → a red kart falls (21.09) → lands a beat later (21.43): impact, shake, cut close to the rear wing: **YOUR-NAME** | "Every follower gets their own kart." "Your username." "Your color." "Your machine." | Comment card @your-name: RED, with LIKE ✓, FOLLOW ✓, COMMENT ✓ ticking on three beats; DRIVERS 001; KART #001 ASSIGNED |
| S06 | 25.34–28.14 | THE GRID FILLS | Karts rain onto the grid; a small shake on every beat | (music) | Flood of example comments (accelerating); DRIVERS counter to 029 |
| S07 | 28.14–36.62 | RACE | One bar per shot: low tracking · side tracking · rear-wheel close-up · onboard · overtake · sweeping corner (Parabolica). Speed rumble | "Hundreds of drivers." "One track." (on the cut) "One champion." (on the cut) | Live timing tower (positions, colour stripe, name, gap, LAP 1/5); at 34.5 YOUR-NAME passes YOUR-RIVAL for the lead. Floating name tags only in the two wide shots, never overlapping |
| S08 | 36.62–45.10 | CALL TO ACTION | Starting grid from behind, one **empty glowing slot** | "Like." "Follow." "Pick your color." "Comment below and claim your kart!" … "Your kart is waiting." | Rules card: 1. LIKE · 2. FOLLOW · 3. COMMENT, each ticked on its spoken word; the 12 colours; ANY LANGUAGE WORKS · 1 ACCOUNT = 1 KART · YOUR FIRST COLOR IS FINAL · RACE 1 WINNER: SECRET PRIZE. Five red lights on the last bar's beats (39.45–40.87). Card leaves, lights hold red over YOUR SLOT. End card at 42.29: logo, YOUR KART IS WAITING, COMMENT YOUR COLOR, @PIXEL.ART.MECHANICS |

The rules card says "like, follow, comment" as the owner asked. Technically a kart is assigned for a valid
colour comment only: likes and follows are never checked or claimed as verified.

## Screen layout
Everything sits inside the Reels safe area: at the 360×640 internal resolution, the Instagram interface covers
roughly the top 73, the bottom 140 and the right 40 pixels. Graphics use pixel fonts (Press Start 2P,
Silkscreen) at integer sizes with no anti-aliasing. Fades use ordered dither instead of blending, so the overlays
keep the same pixel grid as the 3D image. Camera shake moves only the 3D picture, never the broadcast graphics,
and is a set of physical kicks that ring down (drop, landing, kart landings on the beat, start lights), plus a
low two-sine rumble in the race shots.

## Animatic
`pkc_trailer/animatic.py` composes the 14 storyboard stills (`pkc_render/storyboard.py`, 1–8 s each to render)
with every overlay, shake and flash, and muxes `renders/trailer/audio/trailer_mix.wav`:

    .venv/bin/python -I pkc_render/storyboard.py   # stills (about 1.5 min)
    .venv/bin/python -I pkc_audio/trailer_audio.py # voice, music edit, mix
    .venv/bin/python -I pkc_trailer/animatic.py    # renders/trailer/animatic.mp4 (30 fps, about 40 s)

It contains no animation yet: its job is to approve timing, shot order, graphics and sync before the animation
passes. Checked: the audio in the MP4 is offset 0 ms against the mix, and the drop flash falls on the first
frame after 12.61 s.

## Next: animation (M4)
- Kart drop: a real fall with squash on landing, dust ring, sparks, and the decal readable on the push-in.
- Grid fill: 28 karts falling in sequence on the comment arrivals.
- Race: simulated racing lines for 25–40 karts (`track.npz` racing line, speed profile, per-driver offsets),
  overtakes, wheel spin, steering, camera rigs with inertia; the leaderboard driven by the simulated order.
- Sound effects on the shared `events`: engine start, prize impact, drop hit, beam whoosh, landing thumps,
  tyres, passes, crowd, five light beeps.
- Final render at 60 fps (about 2,700 frames, 4–5.5 h on this machine), started by the owner overnight.
