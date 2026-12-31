"""Lines, lettering and video of "Where do you go?" over renders/crash_ahead (pkc_anim/crash_ahead.py). Tools: pkc_trailer/rain_line.py.

    .venv/bin/python -I pkc_trailer/crash_ahead.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import rain_line as R  # noqa: E402

R.FR = R.arg("--frames", os.path.join(ROOT, "renders/crash_ahead")); R.N = 258; R.DUR = R.N / 30; R.RISE, R.TOP, R.CTA = 1.3, 1.9, 6.57; R.LAST = round(R.TOP * 30)
R.GROW = {"A": (1.9, 2.9), "B": (3.16, 4.1), "C": (4.35, 6.2)}; R.SAY = {"A": "INSIDE", "B": "OUTSIDE", "C": "AIM AT IT"}
R.TITLE, R.ANIM, R.MIX, R.HOW, R.ORDER, R.WET = ("WHERE DO", 5, "YOU GO?", 8), "crash_ahead", "crash_ahead_mix.wav", .9, "", False
R.YOUDY = 12; R.SPOT = {"A": (3.6, -1), "B": (9.7, 1.0), "C": (-6.3, -3.5)}

if __name__ == "__main__":
    R.main()
