"""Lesson 7: agreement between a grader and a judge, counted by hand and by the code.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson07.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import score

# Eight made-up moves: (what the grader said, what the choreographer said)
pairs = [("correct", "correct"), ("correct", "correct"), ("late", "late"), ("late", "correct"),
         ("correct", "wrong"), ("wrong", "wrong"), ("early", "late"), ("missing", "missing")]

same = 0
for grader, choreographer in pairs:
    if grader == choreographer:
        same += 1
print(f"same label: {same} of {len(pairs)} = {100 * same / len(pairs):.0f}%")

summary = score.agreement(pairs)
print(f"the code agrees: {100 * summary['label_agreement']:.0f}%")
print(f"same on fine / not fine: {100 * summary['flag_agreement']:.0f}%")
print(f"kappa (agreement beyond luck): {summary['kappa']:.2f}\n")
print(score.table_text(summary))
