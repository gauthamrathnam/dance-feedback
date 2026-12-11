"""Lesson 10: a learner makes an extra stop in the middle of a move. Was it a pause, or was a limb in the wrong place?

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson10.py

Then change MOVE below (try 3, 6 or 8) or DEGREES (try 30) and run it again.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare, corridor, run, stress, synth
from dancefb.dances import load_dance
from dancefb.tracks import Track

MOVE = 9                  # the move the change is planted in
DEGREES = 60              # how far out of line the limb swings, for the second fake learner

dance = load_dance("dance1")
ref = dance.reference_track()
marks = compare.read_marks(dance.marks_path())
holds = stress.reference_holds(compare, ref, marks)             # when you are in each pose, 0 to 16
limb = synth.busiest_limb(ref.keypoints, ref.times, holds[MOVE - 1], holds[MOVE])      # the limb that move is most about
if limb is None:
    raise SystemExit(f"No limb clearly travels in move {MOVE}, so nothing can be planted there. Try another MOVE.")

learners = {
    f"A freezes for 0.30 s halfway through move {MOVE}, then finishes it":
        synth.paused(ref.keypoints, ref.times, holds, MOVE, 0.30),
    f"B swings her {limb} {DEGREES} degrees out of line halfway through move {MOVE}, and back":
        synth.limb_off_mid_move(ref.keypoints, ref.times, holds, MOVE, limb, DEGREES),
}

for name, (keypoints, times) in learners.items():
    print(f"Fake learner {name}")
    fake = Track("fake", keypoints, times, None, ref.sr, ref.width, ref.height)
    result, you, she = run.grade_pair(corridor, ref, fake, marks, "selfie", "selfie", offset=0.0)
    her_pose = {r["ref"]: r["learner_span"][1] for r in result["rows"] if r["ref"] is not None and "learner_span" in r}    # when she is in each pose
    row = next(r for r in result["rows"] if r["ref"] == MOVE)
    if "learner_span" not in row or MOVE - 1 not in her_pose:
        print(f"    The tool did not find her pose {MOVE - 1} or {MOVE}. Try another MOVE.\n")
        continue
    stop = row["learner_span"][0]                               # the judged stretch runs from her last stop to the pose
    if abs(stop - her_pose[MOVE - 1]) < 1e-6:
        print(f"    Her last stop before pose {MOVE} is her pose {MOVE - 1}: no extra stop, so there is nothing to decide. Label: {row['label']}.\n")
        continue
    print(f"    She is in pose {MOVE - 1} at {her_pose[MOVE - 1]:.2f} s, makes an extra stop at {stop:.2f} s, and is in pose {MOVE} at {her_pose[MOVE]:.2f} s.")

    # Three rules for judging a move with an extra stop in it. Each returns a list of faults.
    first_built, _ = corridor.check_position(you, she, row["ref_span"], row["learner_span"])                # her last stretch against your WHOLE move
    committed, _ = corridor.check_position(you, she, row["ref_span"], row["learner_span"], whole_move=False)   # only the end pose
    now, _ = corridor.check_move(you, she, row, her_pose)                                                    # from where she is on your path

    T, off = corridor.where_on_the_way(you, she, row["ref_span"], stop)
    share = (T - holds[MOVE - 1]) / (holds[MOVE] - holds[MOVE - 1])
    worst = int(off.argmax())
    print(f"    The moment of your move {MOVE} that looks most like her at that stop: {T:.2f} s, {100 * share:.0f}% of the way through.")
    print(f"    Her limb furthest from yours at that moment: {compare.LIMB_NAMES[worst]}, {off[worst]:.0f} degrees. The margin is {corridor.M_PATH:.0f}.")
    print("    So: " + ("she is on your path. A pause." if off.max() <= corridor.M_PATH else "no moment of your move looks like her. A limb is off its path."))
    for rule, faults in (("as first built", first_built), ("as I committed it", committed), ("as it is now", now)):
        print(f"        {rule:18s} " + ("; ".join(what for _, what in faults) or "nothing wrong with the position"))
    print(f"    The tool's label for move {MOVE}: {row['label']}\n")
