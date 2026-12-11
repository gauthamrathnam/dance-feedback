"""Lesson 11: one limb far off at the pose, hidden by an average.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson11.py

Then change VIDEO, MOVE or LIMIT below and run it again.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare, onelimb, run
from dancefb.dances import load_dance
from dancefb.tracks import load_track

VIDEO = "IMG_1541"        # or "IMG_1540"
MOVE = 5                  # the move to look at limb by limb
LIMIT = 50.0              # degrees. One limb further off than this makes the move wrong. Try 40 or 60.

onelimb.ONE_LIMB = LIMIT
dance = load_dance("dance1")
ref, learner = dance.reference_track(), load_track(VIDEO)
marks = compare.read_marks(dance.marks_path())

results = {}
for name in ("living", "onelimb", "corridor"):
    grader = onelimb if name == "onelimb" else run.grader(name)
    results[name], _, _ = run.grade_pair(grader, ref, learner, marks, dance.reference_camera, None)

row = next(r for r in results["onelimb"]["rows"] if r["ref"] == MOVE)
print(f"{VIDEO}, move {MOVE}: each limb at the pose, in degrees from the reference")
for limb, off in zip(compare.LIMB_NAMES, row["one_limb"]["off"]):
    note = "  (not judged: seen too poorly)" if limb in row["one_limb"]["not_judged"] else "  <-- over the limit" if off > LIMIT else ""
    print(f"    {limb:16s}{off:6.0f}{note}")
original = next(r for r in results["living"]["rows"] if r["ref"] == MOVE)
print(f"The original grader's one number for this move: {original['pose_diff']:.0f} (its limit is {compare.T_POSE:.0f})\n")

print(f"{'move':>4}  {'original':10}{'onelimb':10}{'every limb':12}what onelimb adds")
for n in range(1, 17):
    labels = [next((r["label"] for r in results[g]["rows"] if r["ref"] == n), "-") for g in ("living", "onelimb", "corridor")]
    mine = next((r for r in results["onelimb"]["rows"] if r["ref"] == n), None)
    extra = ""
    if mine and mine.get("one_limb"):
        if mine["one_limb"]["new"]:
            extra = ", ".join(mine["parts"])
        elif mine["one_limb"]["carried"]:
            extra = f"{', '.join(mine['one_limb']['carried'])} still off (same mistake, not flagged again)"
    print(f"{n:>4}  {labels[0]:10}{labels[1]:10}{labels[2]:12}{extra}")
