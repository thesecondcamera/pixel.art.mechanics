"""Pixel Kart Championship: the paddock app (registration from Instagram comments).

Runs on the organiser's own computer (Windows, macOS or Linux) with Python 3.11+ and nothing else:
the standard library only, so there is nothing to install.

Modules
- colors      multilingual colour words, emoji and hex codes -> one of the 12 kart colours
- referral    PKC-XXXXXX referral codes (Crockford base 32 + Luhn check character)
- db          SQLite database (participants, karts, comments, referrals, review queue, audit log)
- rules       registration rules: a valid colour comment gives a kart; the first colour is final
- graph       Instagram API with Instagram Login (graph.instagram.com), stdlib HTTP, back-off
- tokens      access token storage (Windows DPAPI encryption) and 60-day refresh
- poller      incremental comment polling, full sweeps, reply queue, aggregate metrics
- export      roster files for the race simulator and the renderer, CSV for the organiser
- dashboard   local web dashboard on 127.0.0.1 (Italian UI)
- cli         `python -m pkc_paddock ...`
"""

__version__ = "1.1.0"
