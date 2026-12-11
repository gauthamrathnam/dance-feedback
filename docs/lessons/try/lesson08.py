"""Lesson 8: the same planted mistake, judged by the original grader and by the corridor grader.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson08.py

Then change MOVE, LIMB, DEGREES and WHERE below and run it again.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import run, stress, synth
from dancefb.dances import load_dance
from dancefb.tracks import Track

MOVE = 7                  # which move to spoil (1 to 15)
LIMB = "left leg"         # "left arm", "right arm", "left leg" or "right leg"
DEGREES = 90              # how far off the limb gets
WHERE = "at the pose"     # "at the pose", or "on the way" (off halfway through the move, right again at the pose)

dance = load_dance("dance1")
ref = dance.reference_track()

for name in ("base", "corridor"):
    grader = run.grader(name)                           # the grader is chosen by name
    marks = grader.read_marks(dance.marks_path())
    holds = stress.reference_holds(grader, ref, marks)
    plant = synth.limb_off_at_end if WHERE == "at the pose" else synth.limb_off_mid_move
    keypoints, times = plant(ref.keypoints, ref.times, holds, MOVE, LIMB, DEGREES)
    fake = Track("fake learner", keypoints, times, None, ref.sr, ref.width, ref.height)
    result, _, _ = run.grade_pair(grader, ref, fake, marks, "selfie", "selfie", offset=0.0)

    print(f"{name} grader, {LIMB} {DEGREES} degrees off {WHERE} in move {MOVE}:")
    for row in result["rows"]:
        if row["ref"] == MOVE:
            reason = ", ".join(row["parts"]) if row["label"] == "wrong" else ""
            print(f"    move {MOVE}: {row['label']}  {reason}")
            if "checks" in row:                         # only the corridor grader records these
                checks = row["checks"]
                print("    limbs this move is about:", checks["about"])
                print("    share of the move each of them made:", checks["made"])
                for limb, at_pose, on_way in zip(grader.LIMB_NAMES, checks["end_off"], checks["path_off"]):
                    print(f"        {limb:16s} {at_pose:5.1f} deg off at the pose, {on_way:5.1f} deg off on the way")
    print()
