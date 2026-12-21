# Decisions log

## 2026-12-20: Plan approval (answers to the Phase 1–2 report)

| # | Topic | Decision | Consequence in the build |
|---|---|---|---|
| 1 | Kart model | Approved as-is | CC BY 4.0 credit line goes in every Reel caption / pinned comment |
| 2 | Circuit licence | Owner confirms the circuit model is **open source** | Used as the primary environment. **All real-brand textures are replaced** with original artwork chosen by the production (fictional sponsors, championship branding, scenic pixel art). The source URL is kept in `docs/CREDITS.md` once supplied, in case the licence requires attribution |
| 3 | Circuit fixes | Approved | Alpha whitelist, split by material class, 3D trees near camera paths, crowd sprites |
| 4 | Username display | Wing-top decal **plus** a floating "up-tag" above the kart, **only in shots where it doesn't clutter the frame**. This overrides the original brief's "no floating labels" | Tags are drawn in the 2D graphics layer from projected 3D anchors (crisp, on the 3 px grid, occlusion-aware). Per-shot setting: `tags: off \| hero \| all` with declutter rules (max count, min kart size, no overlaps) |
| 5 | Art direction | Golden hour approved | Low warm sun + Ref A palette mapping (indigo/purple shadows, orange/gold highlights, cyan accents) |
| 6 | Render hardware | CPU rendering in the cloud container is acceptable | Optimise everything else. **Ask the owner before starting any long render**; they will start it overnight. Renders are chunked and resumable |
| 7 | CTA | Karts are assigned from comments only, but the VO still says "LIKE. FOLLOW." | No claim of verification anywhere; registration logic unchanged |
| 8 | VO timing | Approved: hook + prize may run to ~12.6 s, later sections shift | Storyboard §6 timings stand |
| 9 | Prize | Defined by the owner; **kept secret, not in this public repository** (local `config/prize.local.yaml`) | The VO and visuals present it as a "SECRET PRIZE" and never reveal it. Legal notes kept with the private prize file |

### Still open (not blocking M1)
- Instagram account type (Business/Creator), Meta developer app
- Voice service for the AI VO; music source
- Usernames that appear in the trailer (consent)
- Accept Italian colour words in comments?
- Remote Git repository for persistence (this container is ephemeral)

## 2026-12-20: Made during M1 (owner may overrule)
| Topic | Choice | Why |
|---|---|---|
| Driver | Added a simple low-poly driver (optional template part). **Owner: keep it (2026-12-20)** | The supplied kart has an empty seat; driverless karts look like toys at racing speed. Switch off with `driver=False` |
| Second name decal | Username also on the rear panel, not only the wing | The wing top is unreadable from low camera angles (< 30°); the rear panel covers those |
| Tag style | Nearest karts: full username; others: `P#` chip; never cover a kart | Keeps wide shots clean (decision 4) |

## 2026-12-20: Owner answers, second round
| # | Topic | Decision | Consequence in the build |
|---|---|---|---|
| 1 | Repository | Owner creates a private GitHub repo (form offered) | Push all work there; the container is temporary |
| 2 | Voice | **Free / open-source only** ("maybe Gemini") | Kokoro-82M (Apache 2.0, runs locally on CPU, `pkc_audio/vo_kokoro.py`). Test voices: am_fenrir, am_michael, am_onyx, bm_george. Fallback for more acting: Gemini TTS with a free API key (host allowed via *.googleapis.com) |
| 3 | Music | Owner's track "Final Lap Triumphs" (2:54, 172 BPM) | Trailer starts at **1:48.9** of the track: the build plays under hook + prize, the **drop at 2:01.5 lands on the circuit reveal (12.6 s)**; cuts on bars (1.395 s). Analysis: `data/audio/music_analysis.json`. Source/licence of the track: to confirm |
| 4 | Names on karts | "On the kart only the name of the one that owns it" | A kart shows only its owner's username, never anyone else's or placeholder names. Trailer treatment of unowned karts: to confirm (see open items) |
| 5 | Brand | Handle **@pixel.art.mechanics**, logo supplied (`assets/brand/`) | Logo colours (neon cyan, silver/lavender, deep navy) drive the UI and end card; teal UI vs golden-hour orange scene |
| 6 | Account | Professional account | Instagram API with Instagram Login (works for Business and Creator) |
| 7 | Meta app | Owner will create it | Step-by-step guide in M5 |
| 8 | Where the app runs | **Owner's computer** | Local app started with one command; polling; tokens stored only on that computer |
| 9 | Colour words | **Every language** | Multilingual colour lexicon (dozens of languages + emoji + hex codes), not just EN/IT |
| 10 | Circuit source | https://sketchfab.com/3d-models/monza-circuit-1998-layout-01ee75b53e6d4e2895b6f69ea9cb4f5c | Credits; author + licence label still to note (Sketchfab is not reachable from the build machine) |
| 11 | Prize delivery | Owner delivers the prize manually | No integration; the system only reports the winner |
| 12 | Rules | **State the rules in the Reel** | On-screen rule card in the call-to-action section + the same text in the caption |
| 13 | Launch | **In a few days** | Trailer-first schedule: look-dev → trailer animation + animatic → graphics/audio → overnight render → QA. The registration app follows in parallel; comments are read retroactively, so nobody who comments early is lost |

## 2026-12-20: Owner answers, third round
| Topic | Decision | Consequence in the build |
|---|---|---|
| Voice | **Kokoro `am_fenrir`** (the mixed demo) | Used for all VO lines |
| First line | Owner wants **"Are you a racist?"** (pun on race) instead of "Are you a racer?" | Both versions produced (`renders/audio/vo_tests/hook_mix_fenrir_racist.mp3` / `_racer.mp3`). Flagged: out of context the line can read as an accusation and attract reports on Instagram; owner's call |
| Rights | Music, reference Reels and logo are the owner's own creations | Music track and reference frames are kept in the (public) repository. The prize stays private (`config/prize.local.yaml`) so it remains a secret |
| Karts | **A kart exists on track only if someone claims it**: one comment = one kart | No unclaimed or placeholder karts in races. One kart per account (a later comment changes the colour, it does not add a kart) unless the owner says otherwise. Trailer scenes with many karts: treatment to confirm |
| Registration app | Runs on the owner's **Windows** computer | Windows packaging (one-click start), local database |

## 2026-12-20: M2 look-dev choices (technical, reversible)
| Topic | Decision | Why |
|---|---|---|
| Engine | Cycles on CPU, 360x640 internal, x3 nearest upscale | 3-9 s per frame here; Eevee needs a GPU (software OpenGL did not finish one frame in ~9 min) |
| Look | Per-surface palettes + Bayer dither between ramp neighbours, painted sky, aerial haze, kart outlines and glints (`config/look.yaml`) | A sophisticated pixel look rather than a blanket filter; decals never dithered so names stay crisp |
| Sun | Default "back" (sun ahead, orange sky and sun disc in frame); "front" for lit kart close-ups; chosen per shot | Most cinematic in tests; per-shot choice costs nothing |
| Sky dither | Screen-space | Direction-anchored variant tested: ~7x more shimmer under camera shake |

## 2026-12-20: Owner answers, fourth round
| Topic | Decision | Consequence in the build |
|---|---|---|
| Licences and credits | The owner writes all licences and credits in the Reel caption | The build keeps the credit list in `README.md` (kart CC BY 4.0, fonts OFL, circuit source) for the owner to copy |
| Trailer concept | VO says **"This track is empty."**; then a graphic demo with **example comments and example user tags**: each comment (+ like + follow) **drops a kart onto the track** with the commenter's name and chosen colour | New storyboard (`config/trailer.yaml`, `docs/05_TRAILER_STORYBOARD.md`). Example handles use hyphens (`your-name`, `your-rival`...): Instagram usernames cannot contain hyphens, so an example can never be a real person's account. Comment cards are labelled EXAMPLE and drawn in the project's own pixel style (no copy of Instagram's interface) |
| Karts per account | **One kart per account. Once generated, nothing can be changed** | Registration: the **first** valid colour comment creates the kart; later comments from the same account never change colour or name (they are kept only as engagement). Supersedes the brief's "most recent colour wins" |
| Opening line | No answer yet on racist/racer | Trailer audio built with **"Are you a racist?"** (the owner's explicit request); "racer" is a one-line switch in `config/trailer.yaml` |

## 2026-12-20: M3 animatic choices (technical, reversible)
| Topic | Decision | Why |
|---|---|---|
| Voice pacing | Some lines are synthesised in pieces and placed on beats and cuts ("But this track…" / "is empty."; "Like." "Follow." "Pick your color."…) | Real dramatic pauses, and words land exactly on the graphics they trigger |
| One timeline | Shots, voice, events and bars all in `config/trailer.yaml` | Picture, graphics and sound effects move together when a time changes |
| Unclaimed karts in the trailer | The trailer only shows the 29 EXAMPLE karts that "dropped" from example comments; the grid has one empty glowing slot, "YOUR SLOT" | Consistent with "a kart exists only if someone claims it" |
| Rules card | 1. LIKE · 2. FOLLOW · 3. COMMENT + the 12 colours + ANY LANGUAGE WORKS · 1 ACCOUNT = 1 KART · YOUR FIRST COLOR IS FINAL · RACE 1 WINNER: SECRET PRIZE | Owner: "state the rules in the reel"; same text for the caption |

## 2026-12-20: Owner answers, fifth round (animatic review)
| Topic | Decision | Consequence in the build |
|---|---|---|
| Timing | Good, except **hook and prize scene too long** | Music starts 3 bars later: the drop moves from 12.61 s to 8.40 s (intro 12.6 s → 8.4 s); voice lines tightened. The 3 bars go to the new "how it works" scene, total still 45.1 s |
| Hook | A parked kart "without sense" is not liked (fine for a demo) | M4: the hook kart comes alive: engine start, revs, wheelspin, smoke, launch past the camera |
| Karts standing still | Expected at animatic stage | M4 animation |
| Camera shake | **The constant shake looked unnatural and confusing** | No constant shake. Only 3 impacts (prize, drop, landing), 2–4 px, settling in ~0.3 s |
| How to get a kart | **More intuitive**: a cursor on a mock social post, the colour typed typewriter-style in the comment and posted, then FOLLOW and LIKE, then the kart comes from above | New scene S05 "HOW IT WORKS" (`pkc_trailer/phone.py`): generic pixel social-post layout in the project's colours (no third-party logo or interface art), EXAMPLE label, step pills 1 COMMENT · 2 FOLLOW · 3 LIKE |
| Sound | (added) | First pass of procedural sound effects (`pkc_audio/sfx.py`): engine, impacts, taps, typing, pops, beam, landings, beeps |

## 2026-12-20: Owner answers, sixth round
| Topic | Decision | Consequence in the build |
|---|---|---|
| Animatic v2 | **Approved**, including the phone scene | Next: M4 animation |
| Button voice | The voice says **"Comment!" on POST, "Follow!" on FOLLOW, "Like!" on the heart** | Three voice pieces in L08, placed so the stressed syllable lands on each tap (measured on the mix: within ±0.04 s); a test keeps each word just before its tap |

## 2026-12-20: Owner answers, seventh round
| Topic | Decision | Consequence in the build |
|---|---|---|
| Voice | Kokoro sounds **mechanical, not conversational** | Switch to **Gemini 3.8 Flash TTS** (`gemini-3.8-flash-tts`), free tier with an AI Studio key: a directed performance (audio profile, scene, director's notes per line, inline pauses). `pkc_audio/vo_gemini.py` sends the whole script in one request per voice (free-tier daily limits), splits the take at the longest pauses and caches the pieces; `voice.engine: gemini` in `config/trailer.yaml` switches the build. Casting takes first (four male voices), then the full script. The script text goes to Google; free-tier data may be used by Google to improve its products |
| Key storage | Personal cloud environment **pixel.art.mechanics** for this repository | The key is a network secret for `generativelanguage.googleapis.com` (header `x-goog-api-key`), added by the owner in the environment settings; never in the repository or the chat. The environment's setup script reinstalls the Python tools and the Kokoro model in new sessions (not yet proven on a fresh session). Source assets (`assets_raw/`) are not in the repository and must be uploaded again in a new machine |

## 2026-12-20: Owner answers, eighth round
| Topic | Decision | Consequence in the build |
|---|---|---|
| Voice | **Gemini `Orus`**, chosen from the casting takes (Fenrir, Algenib, Puck, Orus) | `voice.engine: gemini`, `gemini_voice: Orus`. Whole script in one request; the opening (L01–L05c) re-recorded once with a brisker pace (`RETAKES` in `pkc_audio/vo_gemini.py`), which overrides those pieces. The cached takes are in `cache/vo_gemini/Orus/` (not in git: they are rebuilt with the key) |
| Timing for a natural read | Orus takes ~2 s longer than Kokoro over the opening | Kept 45.1 s: one bar moves from the race to the opening (half to the hook, half to the prize scene). Prize impact 2.754 → 3.460 (a beat after "YOUR race"), drop 8.400 → 9.812, music cut from 1:51.70. Everything from the reveal to the grid fill moves by one bar; the race is 7.06 s instead of 8.47 (wheel and onboard shots on half bars); the call to action is unchanged. The song has no structural accent after the drop (each bar −13 to −15 dB), so the end card one bar earlier in the song changes nothing |
| Button words | Kept | The stressed (first) syllable of "Comment!", "Follow!", "Like!" starts 0.05–0.06 s before each tap |
| Time stretch | Available, not used | A line may carry `tempo` (rubberband, pitch kept) for small trims; no line needs it now |

## 2026-12-20: Owner answers, ninth round
| Topic | Owner's note | Fix |
|---|---|---|
| Opening word | The voice said **"racer"**, not "racist" | The text sent was "racist": the brisk retake of L01 had changed the word on its own. L01 re-recorded with the direction "say exactly that word" (retake `fix_words`); L02 starts 0.1 s later at 5 % faster (pitch kept) so the pause after the question stays and "race" still ends before the impact |
| "But this track…" | The start sounded **cut off** | Not the editing: Orus swallowed "But" in the deadpan read (the dry piece transcribes as "this track"). Re-recorded in the same request with "a distinct, audible 'But'" |
| Checking takes | Nobody on this side can listen | New `pkc_audio/vo_check.py`: Gemini (audio understanding, `gemini-3.8-flash`) transcribes every piece word for word and flags any piece that differs from the script. All 26 pieces now match |

## 2026-12-21: Registration app (M5)
| Topic | Owner's answer or rule | Consequence in the build |
|---|---|---|
| Where it runs | The owner's **Windows** PC | `pkc_paddock/`: Python standard library only (nothing to install besides Python), SQLite, local dashboard on 127.0.0.1 in Italian, `Avvia Paddock.bat`. Data in `Documents\PixelKart Paddock`, so a new download of the code keeps it. Replaces the plan's FastAPI/SQLAlchemy/Postgres stack: one user on one PC does not need a server |
| Kart rule | **1 comment = 1 kart, 1 kart per account, nothing changes once generated** | The **first** valid colour is final (the plan's "most recent colour wins" is dropped). Later comments only count as engagement. The printed name is fixed at registration |
| Colours | **Every language** | 73 languages, 1925 words, emoji, hex codes. Hearts alone (❤️) go to review by default instead of giving a kart: a heart is often just a compliment |
| Likes and follows | Said in the video, not required for the kart | Never verified automatically (the API does not say who liked or follows). The organiser can record "manually checked", never "verified" |
| Replies | (added) | A public reply in English with the kart number and the referral code. **Manual by default**: the owner sends them from the dashboard (max 60/hour); `mode = "auto"` once trusted |
| Access | Official API only | Instagram API with Instagram Login, token generated in the owner's Meta app (60 days, refreshed by the app), Standard Access for the owner's own account. Encrypted with Windows DPAPI, never logged |
| Meta setup | The owner's new app shows only **"API setup with Unified login"** and "with Facebook login" | The Paddock accepts Unified-login tokens (system user, `graph.facebook.com`, account from `/me/assigned_instagram_accounts`, expiry from `/debug_token`) as well as Instagram-login tokens. Guide section 3 rewritten for Unified login |

## 2026-12-21: Next reel, the formation lap
| Topic | Owner's direction | Consequence in the build |
|---|---|---|
| Content | A **pre-race formation lap** with the karts that already exist, names on screen, slapstick rivalry (sabotage, bananas, crashes), commentated by the Gemini voice | `docs/07_FORMATION_LAP.md`, `config/formation.yaml` |
| Priority | **Reach** | Motion and text from frame 1, a crash on the music's first hit, a gag every 3-4 s, one ask only (comment a colour), a last line that loops into the first |
| Entries | Still open, **same cursor system as the trailer** | `CodePhone` reuses the trailer's `PhoneDemo`, comment step only |
| Friend code | Whoever has a kart gets a code for a friend; commented under a race video it gives an advantage | Read as: the **kart's owner** gets the advantage. Shown as `PKC-??????`, never a readable code. The code is posted in a public reply, so the script says "their own code", not "secret code" |
