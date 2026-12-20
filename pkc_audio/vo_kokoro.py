"""Open-source voiceover with Kokoro-82M (Apache 2.0) via kokoro-onnx, CPU only.

Model files (GitHub release thewh1teagle/kokoro-onnx model-files-v1.0) live in cache/tts/.
Each line is synthesised separately (own voice / speed / pause), then a trailer chain is applied:
high-pass, presence EQ, compression, soft saturation, short room tail, loudness normalisation.
"""
from __future__ import annotations
import os
import subprocess
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_k = None
SR = 24000


def engine():
    global _k
    if _k is None:
        _k = Kokoro(os.path.join(ROOT, "cache/tts/kokoro-v1.0.onnx"), os.path.join(ROOT, "cache/tts/voices-v1.0.bin"))
    return _k


def say(text: str, voice: str, speed: float = 1.0) -> np.ndarray:
    audio, sr = engine().create(text, voice=voice, speed=speed, lang="en-us")
    assert sr == SR
    # trim leading/trailing silence
    a = np.abs(audio); thr = a.max() * 0.02
    idx = np.where(a > thr)[0]
    return audio[max(0, idx[0] - 240): idx[-1] + 2400] if len(idx) else audio


def sequence(lines, voice, gap=0.35):
    """lines: list of (text, speed, pause_after_s)."""
    out = []
    for text, speed, pause in lines:
        out.append(say(text, voice, speed)); out.append(np.zeros(int(SR * (pause if pause is not None else gap))))
    return np.concatenate(out)


TRAILER_CHAIN = ("highpass=f=90,equalizer=f=180:t=q:w=1.0:g=3,equalizer=f=3200:t=q:w=1.2:g=4,"
                 "acompressor=threshold=-20dB:ratio=4:attack=5:release=80:makeup=4,"
                 "asoftclip=type=tanh:threshold=0.9,aecho=0.8:0.5:38:0.12,loudnorm=I=-16:TP=-1.5:LRA=7")


def process(in_wav: str, out_wav: str, chain: str = TRAILER_CHAIN):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", in_wav, "-af", chain, "-ar", "48000", out_wav], check=True)
