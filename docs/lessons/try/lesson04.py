"""Lesson 4: what the original grader measured for every move of learner 1.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson04.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare, run
from dancefb.dances import load_dance

dance = load_dance("dance1")
result, reference, learner = run.grade_learner(compare, dance, "L1")

print(f"music is {result['music_offset']:.2f} s later in the learner's video")
print(f"the learner usually runs {result['lag']:+.2f} s against the music\n")
print("move  position off  started  arrived   label     (tolerances: position", compare.T_POSE, "deg, arrival", compare.T_ARRIVE, "s)")
for row in result["rows"]:
    if row["ref"] is None:
        print("  +   a move that is not in the reference                  wrong")
    elif row["label"] == "missing":
        print(f"{row['ref']:4d}   not found                                           missing")
    else:
        print(f"{row['ref']:4d}   {row['pose_diff']:6.1f} deg   {row['d_start']:+.2f} s  {row['d_end']:+.2f} s   {row['label']}")
