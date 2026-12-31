"""Lines, lettering and video of "How do you defend?" over renders/defend (pkc_anim/defend.py). Tools: pkc_trailer/rain_line.py.

    .venv/bin/python -I pkc_trailer/defend.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import rain_line as R  # noqa: E402

R.FR = R.arg("--frames", os.path.join(ROOT, "renders/defend")); R.N = 303; R.DUR = R.N / 30; R.RISE, R.TOP, R.CTA = 2.05, 2.75, 8.24; R.LAST = round(R.TOP * 30)
R.GROW = {"A": (2.8, 4.0), "B": (4.3, 5.6), "C": (5.95, 7.6)}; R.SAY = {"A": "BLOCK INSIDE", "B": "RACING LINE", "C": "LET THEM DIVE"}
R.TITLE, R.ANIM, R.MIX, R.HOW, R.ORDER, R.WET = ("HOW DO YOU", 5, "DEFEND?", 8), "defend", "defend_mix.wav", 1.75, "", False
R.YOUDY = 12; R.SPOT = {"A": (3.6, -1), "B": (-6.6, -.6), "C": (8.4, 4.8)}

if __name__ == "__main__":
    R.main()
