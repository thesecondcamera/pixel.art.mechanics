"""Checks what a voice take actually says: Gemini (audio understanding) transcribes each piece word for word, and
every piece whose words differ from the script is reported. TTS models sometimes "fix" a line (for example
"racist" read as "racer"), and nobody on this side can listen, so takes are checked before they are used.

    .venv/bin/python -I pkc_audio/vo_check.py Orus            # every piece the trailer uses for this voice
    .venv/bin/python -I pkc_audio/vo_check.py Orus L01 L07a   # only these pieces

Requests go through the session proxy, which adds the key (see pkc_audio/vo_gemini.py).
"""
from __future__ import annotations
import io
import json
import os
import re
import sys

import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pkc_audio import vo_gemini  # noqa: E402

MODEL = os.environ.get("PKC_CHECK", "gemini-3.8-flash")
ASK = ("You are checking voice-over recordings. For each numbered clip, write down exactly the words that are "
       "spoken, as heard: do not correct, complete or guess words, and keep any word that seems odd. If the start "
       "of the first word sounds cut off, say so. Answer with JSON only: "
       '[{"clip": 1, "heard": "...", "start_cut": false}, ...]')


def words(s):
    return re.sub(r"[^a-z' ]", " ", s.lower().replace("’", "'")).split()


def transcribe(clips):
    """clips: [(label, mono float32, sr)] -> [{"clip", "heard", "start_cut"}] (one request)."""
    from google.genai import types
    parts = [types.Part.from_text(text=ASK)]
    for i, (label, a, sr) in enumerate(clips, 1):
        buf = io.BytesIO()
        sf.write(buf, a, sr, format="WAV", subtype="PCM_16")
        parts += [types.Part.from_text(text=f"Clip {i}:"),
                  types.Part.from_bytes(data=buf.getvalue(), mime_type="audio/wav")]
    r = vo_gemini.client().models.generate_content(
        model=MODEL, contents=[types.Content(role="user", parts=parts)],
        config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"))
    return json.loads(r.text)


def check(cfg, voice, ids=None):
    """Transcribe the pieces the trailer uses; returns [(piece id, expected, heard, start_cut, ok)]."""
    texts = dict(vo_gemini.pieces(cfg))
    got = vo_gemini.script(cfg, voice)
    ids = [p for p in texts if p in got and (not ids or p in ids)]
    res = transcribe([(p, got[p], vo_gemini.SR) for p in ids])
    out = []
    for p, r in zip(ids, sorted(res, key=lambda x: x["clip"])):
        ok = words(r["heard"]) == words(texts[p]) and not r.get("start_cut")
        out.append((p, texts[p], r["heard"], bool(r.get("start_cut")), ok))
    return out


def main(argv):
    with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
        cfg = yaml.safe_load(f)
    rows = check(cfg, argv[0], argv[1:])
    for p, want, heard, cut, ok in rows:
        print(f"{'ok ' if ok else 'BAD'} {p:5s} script: {want!r:52s} heard: {heard!r}{'  (start cut)' if cut else ''}")
    bad = [r for r in rows if not r[4]]
    print(f"[check] {len(rows) - len(bad)}/{len(rows)} pieces match the script")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
