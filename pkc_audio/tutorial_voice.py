"""Records the voice of the website's tutorial (config/tutorial.yaml), one request per take, and checks every line.
    python -I pkc_audio/tutorial_voice.py [take numbers...]"""
import os
import sys

import soundfile as sf
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import vo_check, vo_gemini  # noqa: E402

V = yaml.safe_load(open(os.path.join(ROOT, "config/tutorial.yaml")))["voice"]; D = os.path.join(ROOT, "cache/vo_gemini/Orus/tutorial"); os.makedirs(D, exist_ok=True)
vo_gemini.PROFILE = V["profile"]; vo_gemini.MODEL = os.environ.get("PKC_TTS", vo_gemini.MODEL)
for n in map(int, sys.argv[1:] or range(len(V["takes"]))):
    L = V["takes"][n]; p = f"{D}/take_{n}.wav"
    if not os.path.exists(p):
        a, sr = vo_gemini.synth([(x["text"], x["note"]) for x in L], V["gemini_voice"], 1); sf.write(p, a, sr)
    a, sr = sf.read(p, dtype="float32"); parts, gaps = vo_gemini.split(a, sr, len(L)); print(n, round(len(a) / sr, 1), "s, pauses", [round(g, 2) for g in gaps])
    for x, q in zip(L, parts):
        sf.write(f"{D}/{x['id']}.wav", q, sr)
    clips = [(x["id"], q, sr) for x, q in zip(L, parts)]
    for x, (_, q, _), r in zip(L, clips, sorted(vo_check.transcribe(clips), key=lambda r: r["clip"])):
        print(f"{x['id']} {len(q) / sr:5.2f} s {'ok ' if vo_check.words(r['heard']) == vo_check.words(x['text']) else 'BAD'} {r['heard']!r}")
