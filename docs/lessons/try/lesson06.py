"""Lesson 6: plant one mistake and see what a grader says.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson06.py

Then change MOVE, LIMB and DEGREES below and run it again.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import run, stress, synth
from dancefb.dances import load_dance
from dancefb.tracks import Track

MOVE = 7                  # which move to spoil (1 to 15)
LIMB = "left leg"         # "left arm", "right arm", "left leg" or "right leg"
DEGREES = 90              # how far off the limb is when the pose is reached

grader = run.load_baseline()                        # the frozen original. Try `from dancefb import compare as grader` too.
dance = load_dance("dance1")
ref = dance.reference_track()
marks = grader.read_marks(dance.marks_path())
holds = stress.reference_holds(grader, ref, marks)  # the time of every pose in the reference

# A fake learner: the reference's own keypoints with one limb turned
keypoints, times = synth.limb_off_at_end(ref.keypoints, ref.times, holds, MOVE, LIMB, DEGREES)
fake = Track("fake learner", keypoints, times, None, ref.sr, ref.width, ref.height)

result, _, _ = run.grade_pair(grader, ref, fake, marks, "selfie", "selfie", offset=0.0)
print(f"planted: {LIMB} {DEGREES} degrees off at the end of move {MOVE}\n")
for row in result["rows"]:
    if row["ref"] in (MOVE - 1, MOVE, MOVE + 1):
        print(f"move {row['ref']:2d}: {row['label']:8s} position difference {row.get('pose_diff', 0):5.1f} degrees")
print(f"\nThe grader calls a position wrong above {grader.T_POSE:.0f} degrees.")
