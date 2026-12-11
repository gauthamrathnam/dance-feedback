"""Lesson 9: when a learner does not hold a pose, her stops shift. The old pairing then loses a pose. The new one finds it.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson09.py

Then change NOT_HELD below (any of 2 to 15) and run it again. Not every choice makes the original lose a pose.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare, pairing, run, stress, synth
from dancefb.dances import load_dance
from dancefb.tracks import Track

NOT_HELD = 5              # the fake learner does not stop in this pose: she goes straight through it
LOOK_FOR = 4              # the pose whose pass-throughs are printed (with NOT_HELD = 5, the one the original loses)

dance = load_dance("dance1")
ref = dance.reference_track()
marks = compare.read_marks(dance.marks_path())
holds = stress.reference_holds(compare, ref, marks)             # when you are in each pose, 0 to 16

# A fake learner: your own dance, except that one pose is not held
keypoints, times = synth.passed_through(ref.keypoints, ref.times, holds, NOT_HELD)
fake = Track("fake learner", keypoints, times, None, ref.sr, ref.width, ref.height)

for name, what in (("living", "the original pairing: stops only"), ("paired", "the new pairing: stops and pass-throughs")):
    result, you, learner = run.grade_pair(run.grader(name), ref, fake, marks, "selfie", "selfie", offset=0.0)
    if name == "living":
        print("Your poses are at:      ", np.round(holds[1:], 2).tolist())
        print("The fake learner stops: ", np.round(compare.learner_stops(learner)[1:], 2).tolist())
        # How far is she from the pose, in every frame? A dip in this curve is a pass-through.
        target, before = you.pose(holds[LOOK_FOR]), you.pose(holds[LOOK_FOR - 1])
        weights = compare.focus_of(before, target)[:2]          # which limbs and joints this move is about
        curve = compare.difference_to_every_frame(target, learner, *weights)
        for T, degrees in pairing.pass_throughs(curve, learner, expected=holds[LOOK_FOR]):
            print(f"She comes to pose {LOOK_FOR} and leaves again at {T:.2f} s, {degrees:.0f} degrees from it at the closest.")
        print()
    print(f"{what}")
    for row in result["rows"]:
        if row["ref"] is None:
            print(f"    a move that is not in the dance, ending at {row['learner_span'][1]:.2f} s")
        elif LOOK_FOR - 1 <= row["ref"] <= NOT_HELD + 1:
            when = "         " if row["label"] == "missing" else f"at {row['learner_span'][1]:.2f} s"
            how = "" if row["label"] == "missing" else ("she stops there" if row["stopped"] else "she passes through")
            print(f"    move {row['ref']:2d}: {row['label']:8s} {when}  {how}")
    print()
