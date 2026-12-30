# The website's tutorial: "How it works"

98.8 s, 1080x1920, 30 fps. For newcomers: get a kart, make it yours, drive, score points, watch the race. It names no race number and no number
of tracks ("and more!", empty tiles with a question mark), so that it stays true when a circuit is added.

| Part | File |
| --- | --- |
| Script | `config/tutorial.yaml` |
| Voice (Gemini, Orus), one request per take | `pkc_audio/tutorial_voice.py` |
| Joins the takes, shortens the silences, clock of every word | `pkc_audio/tutorial_cut.py` (words from Whisper in `w0.json`...) |
| Effects and mix | `pkc_audio/tutorial_audio.py MUSIC.mp3` |
| Films of the game, garage, museum | `pkc_trailer/film_tutorial/`: `jobs2.cjs`, `j4.cjs` write the shots, `cap.cjs` films the game, `site.cjs` garage and museum, `phone*.cjs` the phone |
| Edit, cards, captions, cover | `pkc_trailer/tutorial.py`; `FRAMES=2430-2510` draws again only a stretch |

The films need a copy of the website's source with small changes (test driver, no limit on resolution); paths are those of the work folder.
In take 0 "under the reel" was read "onto the reel": the words are cut out in `tutorial_cut.py`.
