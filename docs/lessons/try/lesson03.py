"""Lesson 3: stops, marks and moves.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson03.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare
from dancefb.dances import load_dance

dance = load_dance("dance1")
ref = dance.reference_track()
dancer = compare.Dancer(ref.keypoints, ref.times)

stops = dancer.stops()                              # times where the body's speed dips
marks = compare.read_marks(dance.marks_path())      # the choreographer's 17 boundaries (16 moves)
print(len(stops), "stops found by the tool:", stops.round(2))
print(len(marks), "marks from the choreographer:", marks)

print("\nmark   nearest stop   gap     what the tool does")
for number, mark in enumerate(marks):
    nearest = stops[np.argmin(np.abs(stops - mark))]
    gap = abs(nearest - mark)
    action = f"uses the stop at {nearest:.2f}" if gap <= compare.SNAP else "no stop close enough: keeps the mark as it is"
    print(f"{mark:5.2f}  {nearest:8.2f}     {gap:5.2f}    {action}")

print("\nmoves (each runs from one pose to the next):")
for k in range(1, len(marks)):
    print(f"    move {k:2d}: {marks[k - 1]:.2f} to {marks[k]:.2f} s  ({marks[k] - marks[k - 1]:.2f} s long)")
