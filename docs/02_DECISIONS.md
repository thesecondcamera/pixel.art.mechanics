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
