"""Voice-over with Gemini 3.8 Flash TTS (directed performance), used when config/trailer.yaml has
`voice.engine: gemini`.

The whole script goes out in ONE request per voice (the free tier allows only a few requests a day): every
piece is a text item with its own director's note, separated by a long pause; the returned audio is split
back into pieces at the longest silences, checked against the expected piece lengths, and cached in
cache/vo_gemini/<voice>/ (keyed by the script text), so the timeline can be re-timed without new requests.

    .venv/bin/python -I pkc_audio/vo_gemini.py audition Fenrir Algenib Puck Orus   # short casting takes
    .venv/bin/python -I pkc_audio/vo_gemini.py script Orus                          # all pieces + retakes

Retakes (RETAKES below) re-record a group of pieces with their own direction, e.g. a brisker opening; they
are cached on their own and override the same pieces of the full take.

The API key is never read here: requests go through the session proxy, which adds the key saved as a
network secret for generativelanguage.googleapis.com (header x-goog-api-key).
"""
from __future__ import annotations
import base64
import hashlib
import io
import json
import os
import sys
import time

import numpy as np
import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache/vo_gemini")
MODEL = os.environ.get("PKC_TTS", "gemini-3.8-flash-tts")          # free tier: 10 requests a day PER MODEL; gemini-3.8-flash-lite-tts has its own
SR = 24000

PROFILE = """AUDIO PROFILE: The announcer of a retro arcade racing game trailer. A charismatic man with a warm,
slightly gravelly voice and a playful swagger. He talks to ONE viewer, like a friend daring them to join.
THE SCENE: A pixel-art kart championship at Monza at golden hour; engines idling, a crowd waiting.
DIRECTOR'S NOTES:
- Natural and conversational, never robotic or read-aloud: real breaths, real smiles, varied pitch.
- Confident, cheeky, exciting. Punchy consonants. Intensity builds toward the end of the trailer.
- Accent: General American."""

# per-piece direction (by piece id, see config/trailer.yaml); the default covers the rest
NOTES = {
    "L01": "A teasing, half-smiling question, close to the mic, like a dare.",
    "L02": "Leaning in, grinning: the stress on YOUR.",
    "L03": "Dropping to a hush, conspiratorial, slowing down.",
    "L04": "Still hushed, savouring every word; a small proud lift on 'secret prize'.",
    "L05a": "Playful, a knowing smirk.",
    "L05b": "Low, a beat of suspense.",
    "L05c": "Explosive, a big grin: the music drops right after.",
    "L06": "Big, booming arena-announcer welcome.",
    "L07a": "Suddenly quiet and deadpan, slowing down.",
    "L07b": "Deadpan, almost disappointed, a tiny smile.",
    "L08a": "Bright and friendly, like the start of a game tutorial.",
    "L08b": "Quick and snappy, like pressing a button.",
    "L08c": "Quick and snappy, like pressing a button.",
    "L08d": "Quick and snappy, like pressing a button, a little laugh in the voice.",
    "L09": "Warm and proud, building.",
    "L10a": "Personal, pointing at the viewer.",
    "L10b": "Personal, pointing at the viewer.",
    "L10c": "Personal, with a satisfied punch.",
    "L11a": "Hype rising.",
    "L11b": "Hype, punchy.",
    "L11c": "Hype peak, triumphant.",
    "L12a": "Rallying the crowd, short and loud.",
    "L12b": "Rallying the crowd, short and loud.",
    "L12c": "Rallying, playful.",
    "L12d": "Maximum energy, a call to arms.",
    "L13": "Low, slow and confident, a smile you can hear: the last word of the trailer.",
}

AUDITION = ["L01", "L02", "L04", "L07a", "L07b", "L12d", "L13"]

INTRO = ["L01", "L02", "L03", "L04", "L05a", "L05b", "L05c"]
# (tag, piece ids, extra direction for the whole group, per-piece notes): later groups win
RETAKES = [
    ("intro_brisk", INTRO,
     "PACE: a fast trailer read. The whole opening has only eight seconds before the music drops: tight and "
     "energetic, never lingering, no pauses inside a line; the drama comes from the voice, not from slowness.",
     {"L01": "A quick, teasing dare, half-smiling, close to the mic.",
      "L02": "Quick and punchy, grinning, the stress on YOUR; no pause before it.",
      "L03": "A sudden hush, conspiratorial, but quick.",
      "L04": "Hushed and fast, savouring 'secret prize' without slowing down.",
      "L05a": "A playful smirk, quick.",
      "L05b": "Low and quick, a beat of suspense.",
      "L05c": "Explosive and short, a big grin: the music drops right after."}),
    # owner, round 9: the brisk L01 said "racer" instead of "racist"; "But" of L07a was swallowed
    ("fix_words", ["L01", "L07a"],
     "Read every word exactly as written: never change, drop or swallow a word.",
     {"L01": "A quick, teasing dare, half-smiling, close to the mic. The last word is deliberately the provocative "
             "word 'racist' (RAY-sist), a cheeky joke: say exactly that word.",
      "L07a": "Suddenly quiet and deadpan, slowing down, but every word clear: a distinct, audible 'But' at the "
              "start."}),
]


def pieces(cfg):
    """[(piece id, text)] in timeline order, ids as trailer_audio.build_vo names them."""
    v = cfg["voice"]
    out = []
    for ln in v["lines"]:
        parts = ln.get("parts") or [{"t": ln["t"], "text": ln["text"]}]
        for k, p in enumerate(parts):
            pid = ln["id"] if len(parts) == 1 else f"{ln['id']}{'abcdefgh'[k]}"
            out.append((pid, p["text"].format(opening_word=v.get("opening_word", "racer"))))
    return out


_client = None


def client():
    """One client for the whole run (a temporary one is closed before its request is sent)."""
    global _client
    if _client is None:
        from google import genai
        # the proxy replaces this placeholder with the key saved for generativelanguage.googleapis.com
        _client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", "set-by-the-session-proxy"))
    return _client


def synth(items, voice, retries=3):
    """items: [(text, note)] -> mono float32 at 24 kHz (one request)."""
    inp = []
    for i, (text, note) in enumerate(items):
        tail = " <long pause>" if i < len(items) - 1 else ""
        inp.append({"type": "text", "text": text + tail,
                    "annotations": [{"type": "speech_metadata", "style": f"{PROFILE}\nTHIS LINE: {note}"}]})
    for attempt in range(retries):
        try:
            r = client().interactions.create(model=MODEL, api_version="v1beta", input=inp, response_format={"type": "audio"},
                                             generation_config={"speech_config": [{"voice": voice}]})
            raw = base64.b64decode(r.output_audio.data)
            if raw[:4] == b"RIFF":
                a, sr = sf.read(io.BytesIO(raw), dtype="float32")
            else:
                a, sr = np.frombuffer(raw, "<i2").astype(np.float32) / 32768.0, SR
            return (a.mean(1) if a.ndim > 1 else a), sr
        except Exception as e:                       # rate limit or transient error: back off, then retry
            msg = str(e)
            if attempt == retries - 1 or ("429" not in msg and "503" not in msg and "500" not in msg):
                raise
            time.sleep(25 * (attempt + 1))


def split(a, sr, n, lead=0.01):
    """Cut a take into n pieces at the n-1 longest silences; returns pieces (trimmed) and the gap lengths.
    lead: seconds kept before each piece (a soft F or H starts below the threshold)."""
    hop = int(sr * 0.01)
    env = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
    thr = max(env.max() * 0.03, 1e-4)
    loud = env > thr
    runs, i = [], 0
    while i < len(loud):                               # silent runs between speech
        if not loud[i]:
            j = i
            while j < len(loud) and not loud[j]:
                j += 1
            if i > 0 and j < len(loud):
                runs.append((j - i, i, j))
            i = j
        else:
            i += 1
    cuts = sorted(sorted(runs, reverse=True)[:n - 1], key=lambda r: r[1])
    if len(cuts) != n - 1:
        raise ValueError(f"found {len(cuts) + 1} pieces, expected {n}")
    bounds = [0] + [(c[1] + c[2]) // 2 for c in cuts] + [len(loud)]
    out = []
    for b0, b1 in zip(bounds, bounds[1:]):
        idx = np.where(loud[b0:b1])[0]
        s0 = (b0 + idx[0]) * hop - int(lead * sr); s1 = (b0 + idx[-1] + 1) * hop + int(0.10 * sr)
        out.append(a[max(s0, 0):s1])
    return out, [c[0] * 0.01 for c in cuts]


def take(cfg, voice, ids=None, tag="script", notes=None, extra=""):
    """Synthesise (or load from cache) the pieces `ids` for `voice`; returns {piece id: audio}.
    `notes` override NOTES per piece; `extra` is added to every piece's direction."""
    allp = pieces(cfg)
    sel = [(pid, txt) for pid, txt in allp if ids is None or pid in ids]
    note = lambda pid: ((notes or {}).get(pid) or NOTES.get(pid, "Natural, conversational, confident.")) + (
        f"\n{extra}" if extra else "")
    key = hashlib.sha1(json.dumps([sel, PROFILE, [note(p) for p, _ in sel], MODEL]).encode()).hexdigest()[:12]
    d = os.path.join(CACHE, voice, f"{tag}_{key}")
    man = os.path.join(d, "manifest.json")
    if os.path.exists(man):
        with open(man) as f:
            m = json.load(f)
        return {pid: sf.read(os.path.join(d, f"{pid}.wav"), dtype="float32")[0] for pid in m["pieces"]}
    os.makedirs(d, exist_ok=True)
    a, sr = synth([(txt, note(pid)) for pid, txt in sel], voice)
    sf.write(os.path.join(d, "take.wav"), a, sr)
    parts, gaps = split(a, sr, len(sel))
    for (pid, _), p in zip(sel, parts):
        sf.write(os.path.join(d, f"{pid}.wav"), p, sr)
    with open(man, "w") as f:
        json.dump({"voice": voice, "model": MODEL, "sr": sr, "pieces": [p for p, _ in sel],
                   "texts": dict(sel), "durations": {p: round(len(x) / sr, 3) for (p, _), x in zip(sel, parts)},
                   "gaps_s": gaps}, f, indent=1)
    return {pid: p for (pid, _), p in zip(sel, parts)}


def script(cfg, voice):
    """Every piece for `voice`: the full take, then the retakes on top."""
    out = take(cfg, voice)
    for tag, ids, extra, notes in RETAKES:
        out.update(take(cfg, voice, ids, tag=tag, notes=notes, extra=extra))
    return out


def main(argv):
    with open(os.path.join(ROOT, "config/trailer.yaml")) as f:
        cfg = yaml.safe_load(f)
    mode, voices = argv[0], argv[1:]
    out = os.path.join(ROOT, "renders/audio/vo_tests")
    os.makedirs(out, exist_ok=True)
    for v in voices:
        res = take(cfg, v, AUDITION, tag=mode) if mode == "audition" else script(cfg, v)
        gap = np.zeros(int(0.45 * SR), np.float32)
        seq = np.concatenate([np.concatenate([res[p], gap]) for p in res])
        path = os.path.join(out, f"gemini_{mode}_{v}.wav")
        sf.write(path, seq, SR)
        print(f"[gemini] {v}: {len(res)} pieces, {len(seq) / SR:.1f} s -> {path}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
