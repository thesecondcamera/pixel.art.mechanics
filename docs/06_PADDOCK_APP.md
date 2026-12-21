# M5: the Paddock (participant registration)

Owner guide, in Italian: [GUIDA_APP_REGISTRAZIONE.md](GUIDA_APP_REGISTRAZIONE.md).

The Paddock runs on the organiser's Windows PC, reads the comments of the championship Reels through the
official Instagram API with Instagram Login, gives a kart to every account that comments a colour, and exports
the roster that the simulator and the renderer use. Python 3.11+ standard library only (nothing to install),
SQLite, a local web dashboard. It is independent of Blender.

## Modules (`pkc_paddock/`)

| Module | Role |
|---|---|
| `colors.py` + `config/color_lexicon.toml` | comment → colour: 73 languages (1925 words), emoji, hex codes, elongations, accents; ambiguity and false-friend handling |
| `referral.py` | `PKC-XXXXXX` codes: Crockford base 32, check character (catches any single wrong character and most swaps), lenient reading (`pkc 7xq2mk`, O/0, I/L/1) |
| `db.py` | SQLite schema (WAL, foreign keys), queries, stats |
| `rules.py` | registration rules, referrals and abuse flags, review queue, organiser actions, replies queue |
| `graph.py` | Instagram API client: pagination, replies, error classes, rate-limit back-off, token redaction |
| `tokens.py` | token store (Windows DPAPI encryption; 0600 file elsewhere), expiry and refresh |
| `poller.py` | polling rounds, metrics snapshots, sending replies with an hourly cap |
| `service.py` | background polling thread, login, posts to watch, daily backups, logging with redaction |
| `dashboard.py` | Italian dashboard on 127.0.0.1 (server-rendered, HTML-escaped, per-start form secret, host check) |
| `export.py` | `roster.json`, CSV files for Excel |
| `cli.py` | Italian command line (`python -m pkc_paddock …`) |

## Registration rules

| Situation | Outcome |
|---|---|
| Account without a kart writes exactly one colour | `registered`: participant + kart (next number) + referral code + reply queued |
| Several colours | `ambiguous`: review item + one "which colour?" reply per account; the next single-colour comment registers and closes the item |
| Only hearts or similar emoji | `soft`: review item (`soft_emoji = "review"`, default); `"register"` or `"off"` configurable |
| Account with a kart comments again | `engagement` (counted later by the championship); never changes the kart |
| An older comment with another colour arrives late | review `earlier_color` |
| Own account, hidden comment | `own`, `hidden` (un-hiding re-processes it) |
| Registration comment hidden later | review `registration_hidden` |
| After `closes_at`, or on an episode post with registration closed | `closed`, `not_registering` |
| Comment without a colour | `no_color` |

Comments are stored once (`ig_comment_id` unique) and processed once, oldest first, so re-reading pages,
restarts and overlapping polls change nothing. Likes and follows are never verified: every participant starts
`not_verified`; the organiser can record `manually_checked` with a note, never "verified".

The kart's printed name (`karts.decal_text`) is fixed at registration; username changes are tracked in
`participants.username_history`. A kart's colour only changes through the `earlier_color` review action, with an
audit-log entry.

## Referrals

A code counts in the registration comment, or in another comment by the same account within
`late_code_hours` (24) before or after registering. One referrer per participant; own code ignored.

Flags (the referral is stored as `flagged`, a review item is opened, the referee keeps the kart):
`burst` (≥ `burst_max` referrals in `burst_minutes`), `similar_usernames` (third referee sharing the first
`similar_prefix` characters), `circular`, `cap` (`max_per_driver`), `referrer_suspended`,
`code_used_before_it_existed`. Typos (bad check character) and unknown codes become review items the organiser can
fix with the right code. Points are computed by the championship engine (M6) from `validated` referrals only.

## Instagram API use

| Call | Endpoint | When |
|---|---|---|
| Account | `GET /me?fields=id,user_id,username,account_type,name` | login |
| Posts | `GET /me/media` | dashboard "your latest posts", link → id |
| Comments | `GET /{media}/comments?fields=…,replies{…}` (50 per page, newest first, `paging.next` followed) | every 2 min (stop after 50 known top-level comments in a row); full re-read every 60 min |
| Replies fallback | `GET /{comment}/replies` | only if this API version refuses the `replies` expansion |
| Reply | `POST /{top-level comment}/replies` | queued replies, max 60/hour |
| Totals | `GET /{media}?fields=like_count,comments_count,…` and `GET /{media}/insights?metric=…` (one metric per call: views, reach, likes, comments, shares, saved, total_interactions) | every 60 min, stored in `engagement_snapshots` |
| Token | `GET /refresh_access_token?grant_type=ig_refresh_token` (Instagram-login tokens only) | when ≥ 24 h old and ≤ 45 days left |

Two kinds of token are accepted, detected by prefix (and by trying both when the prefix is unknown):

| Dashboard setup | Token | Host | Account id | Expiry |
|---|---|---|---|---|
| **API setup with Unified login** (what new apps get, December 2026) | Business Integration System User token, `EAA…` | `graph.facebook.com` | `GET /me/assigned_instagram_accounts?fields=id,username` (`/me` is the system user) | per configuration; read from `GET /debug_token` (`expires_at` 0 = never); not refreshable by the app |
| API setup with Instagram login (older apps) | `IGAA…` | `graph.instagram.com` | `GET /me` | 60 days, refreshed |

Same endpoints after that (`/{ig-user-id}/media`, `/{media}/comments`, `/{comment}/replies`, `/{media}/insights`).
Permissions: Unified login `instagram_basic`, `instagram_manage_comments`, `instagram_manage_insights` (login fails
with a clear message if the first two are missing); Instagram login the `instagram_business_*` equivalents.
Standard Access is enough for the owner's own account (added as a tester in the App Dashboard). An OAuth code flow
for Instagram-login apps (`paddock login --oauth`) exists as a fallback.

Errors: 190 → `TokenError` (stop, ask to log in again); 4, 17, 32, 613, 80002 → `RateLimited` (wait
`estimated_time_to_regain_access` from `X-Business-Use-Case-Usage`, default 15 min); 10, 200–299 →
`PermissionDenied` (stop); 1, 2, 5xx → retried with back-off; network errors → retried, then the loop backs off up
to 30 min. Above 75 % / 90 % of the usage budget the interval grows to ×4 / 30 min. Webhooks are not used:
comment webhooks for Reels are not guaranteed, polling is.

## Data

`Documents\PixelKart Paddock` on Windows (`paddock_data/` elsewhere, git-ignored; `PKC_PADDOCK_DATA` overrides):
`paddock.sqlite3`, `token.dpapi`, `logs/paddock.log` (rotating, tokens redacted), `exports/`, `backups/` (one per
day, last 14).

Tables: `media_posts`, `participants`, `karts`, `comments`, `referrals`, `review_queue`, `replies`,
`engagement_snapshots`, `poll_runs`, `audit_log`, `meta`.

`roster.json` (`{"karts": [{"kart", "username", "color", "hex", "registered_at"}]}`) holds only what a video
needs: no Instagram ids, no codes.

## Tests

`tests/test_paddock_colors.py` (parser in many languages, false friends, codes), `test_paddock_rules.py`
(rules, idempotency, ordering, referrals, abuse flags, review actions, exports), `test_paddock_graph.py`
(client, pagination, fallbacks, errors, poller, reply cap, token store against a fake API on localhost),
`test_paddock_dashboard.py` (dashboard end to end: host and form-secret checks, HTML escaping, login, posts,
review, replies, exports; command line).

Not tested here: Windows DPAPI (`tokens._dpapi`) and the live Instagram API. Both are first exercised on the
organiser's PC; the guide lists what to report if a step differs.
