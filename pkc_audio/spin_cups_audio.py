"""Voice, effects and mix of "Follow your kart" -> renders/spin_cups_mix.wav. Each turntable move has a motor and a click; the pace rises with the levels."""
from __future__ import annotations
import os, sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_audio import sfx  # noqa: E402
from pkc_audio.bench_audio import Mix  # noqa: E402
from pkc_trailer.spin_plan import LEVELS, steps  # noqa: E402

SR, DUR = 48000, 30.0; D = os.path.join(ROOT, "cache/vo_gemini/Orus/fl_spin_cups"); rng = np.random.RandomState(4); v = np.zeros(int(DUR * SR), "f")
# (file, from, to, when): the take is cut by hand where Gemini ran two lines together
for k, a, b, t in (("a1", 0, .62, .05), ("a1", 1.16, 2.04, .95), ("b1", 0, .72, 3.2), ("b1", 1.14, 2.14, 4.25), ("c1", 0, .71, 7.2), ("d1", 0, .76, 7.95), ("e1", 0, 1.75, 10.8), ("e1", 2.3, 3.74, 15.15), ("f1", 0, .74, 19.25), ("g1", 0, .41, 23.08), ("h1", 0, .9, 23.7), ("h1", 1.25, 2.05, 24.75), ("h1", 2.4, 4.24, 27.75)):
    x, sr = sf.read(os.path.join(D, k + ".wav"), dtype="float32"); x = resample_poly(x[int(a * sr):int(b * sr)], SR, sr); n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); i = int(t * SR); x = x[:len(v) - i]; v[i:i + len(x)] += x
sf.write(os.path.join(D, "voice.wav"), v, SR)


def fade(x, a=.02, b=.05):
    x = np.array(x, float); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x


def motor(d, f, db):
    """A turntable: a hum that follows the speed of the turn, with a little air."""
    n = int(d * SR); u = np.arange(n) / n; w = np.sin(np.pi * u) ** .8; ph = 2 * np.pi * np.cumsum(f * (.55 + .75 * w)) / SR; x = (np.sin(ph) + .5 * np.sin(2 * ph) + .28 * np.sign(np.sin(3 * ph))) * w + .5 * sosfilt(butter(2, (500, 2600), "band", fs=SR, output="sos"), rng.randn(n)) * w ** 2; return sfx.norm(fade(x), db)


m = Mix(DUR); m.put(0, sfx.impact(.9, db=-9)); m.put(0, sfx.beam(3.3, -22)); m.put(.2, sfx.whoosh(1.5, False, -14))
for a, d, k, s, f, n in steps():
    m.put(a, motor(d, 92 + 14 * n, -17 + .5 * n)); m.put(a + d - .03, sfx.thump(.22, -13)); m.put(a + d - .03, sfx.tap(-15))
    if f:
        m.put(a + d * .48, fade(sfx.screech(.16, -20)))
m.put(3.25, sfx.fall(.5, -10)); [m.put(a - .35, sfx.pop(-10)) for a, _, _ in LEVELS[2:]]
t = 4.0                                                                                                  # a low pulse that quickens with the levels
while t < 23.0:
    n = sum(t >= a for a, _, _ in LEVELS) - 1; m.put(t, sfx.thump(.24, -19 + n * .7)); t += (1, .55, .48, .46, .40, .30)[n]
m.put(23.08, sfx.impact(.9, db=-8)); [m.put(23.45 + .025 * i, sfx.tap(-20)) for i in range(16)]; [m.put(25.3 + .5 * i, sfx.beep(660, .08, -20)) for i in range(4)]; m.put(26.4, sfx.riser(.9, -12))
m.put(27.3, sfx.impact(1.2, db=-7)); m.put(27.3, sfx.shimmer(1.4, -13)); m.put(DUR - .5, sfx.riser(.5, -17))
m.write(os.path.join(D, "voice.wav"), os.path.join(ROOT, "renders/spin_cups_mix.wav"))
