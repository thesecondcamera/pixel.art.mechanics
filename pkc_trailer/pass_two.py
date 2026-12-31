"""Lines, lettering and video of "How do you pass both?" over renders/pass_two (pkc_anim/pass_two.py). Tools: pkc_trailer/rain_line.py.

    .venv/bin/python -I pkc_trailer/pass_two.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import rain_line as R  # noqa: E402

R.FR = R.arg("--frames", os.path.join(ROOT, "renders/pass_two")); R.N = 318; R.DUR = R.N / 30; R.RISE, R.TOP, R.CTA = 1.5, 2.1, 8.05; R.LAST = round(R.TOP * 30)
R.GROW = {"A": (3.3, 4.3), "B": (4.64, 5.7), "C": (6.1, 7.7)}; R.SAY = {"A": "DIVE INSIDE", "B": "SPLIT THEM", "C": "AROUND BOTH"}
R.TITLE, R.ANIM, R.MIX, R.HOW, R.ORDER, R.WET = ("HOW DO YOU", 5, "PASS BOTH?", 6), "pass_two", "pass_two_mix.wav", 1.87, "", False
R.YOUDY = 12; R.FOEDY = None; R.SPOT = {"A": (3.7, -1), "B": (-6.3, -3.5), "C": (9.9, 1.0)}

if __name__ == "__main__":
    R.main()
