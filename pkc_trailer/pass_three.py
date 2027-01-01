"""Lines, lettering and video of "How do you pass all three?" over renders/pass_three (pkc_anim/pass_three.py). Tools: pkc_trailer/rain_line.py.

    .venv/bin/python -I pkc_trailer/pass_three.py --stills 0,5 DIR | --video OUT.mp4 | --cover OUT.jpg   [--frames DIR]"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from pkc_trailer import rain_line as R  # noqa: E402

R.FR = R.arg("--frames", os.path.join(ROOT, "renders/pass_three")); R.N = 291; R.DUR = R.N / 30; R.RISE, R.TOP, R.CTA = 1.5, 2.1, 7.45; R.LAST = round(R.TOP * 30)
R.GROW = {"A": (2.8, 3.95), "B": (4.25, 5.6), "C": (5.8, 7.2)}; R.SAY = {"A": "UP THE INSIDE", "B": "WEAVE THROUGH", "C": "AROUND ALL 3"}
R.TITLE, R.ANIM, R.MIX, R.HOW, R.ORDER, R.WET = ("HOW DO YOU", 4, "PASS ALL 3?", 5), "pass_three", "pass_three_mix.wav", 1.47, "", False
R.YOUDY = 12; R.FOEDY = None; R.SPOT = {"A": (-9.3, 1.2), "B": (-6.3, -3.5), "C": (9.9, 1.0)}

if __name__ == "__main__":
    R.main()
