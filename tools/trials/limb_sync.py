"""TRIAL, not part of any grader: do a dancer's arms and legs finish a move together, the way the reference's do?

For every move, and every arm or leg that turns at least MOVES degrees in the reference:
  - find when that limb has got 80% of the way from the old pose to the new one, in each video;
  - measure it against the end of the move in the same video (so it is "this limb, compared with the rest of her");
  - take the learner's figure minus the reference's. Plus = this limb finishes later than it does in the reference.
A move is "out of sync" when the limbs' figures are spread more than SPREAD seconds apart.

Usage:  .venv\\Scripts\\python.exe tools\\trials\\limb_sync.py [SPREAD]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from dancefb import compare, onelimb, run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import load_track  # noqa: E402

MOVES, PAD = 25.0, 0.30          # degrees a limb must turn in the reference to be timed; seconds looked past the end of the move
SPREAD = float(sys.argv[1]) if len(sys.argv) > 1 else 0.15


def arrival(d, before, target, limbs, T0, T1):
    """When these limbs are 80% of the way from the old reference pose to the new one, between T0 and T1 + PAD. None if never."""
    m = np.where((d.t >= T0) & (d.t <= T1 + PAD))[0]
    value, seen = compare.progress(before, target, d.limb_dir[m], d.trust[m], limbs)
    there = np.where((value >= 0.8) & (seen >= 0.5))[0]
    return None if len(there) == 0 else float(d.t[m[there[0]]])


def sync(result, R, L):
    out = []
    for row in result["rows"]:
        if row["ref"] is None or row["label"] == "missing":
            continue
        (t0, t1), (T0, T1) = row["ref_span"], row["learner_span"]
        before, target = R.pose(t0), R.pose(t1)
        turn = onelimb.degrees_apart(before["dir"], target["dir"])
        gaps = {}
        for g, limbs in compare.GROUPS.items():
            if turn[limbs].max() < MOVES:
                continue
            a, b = arrival(R, before, target, limbs, t0, t1), arrival(L, before, target, limbs, T0, T1)
            if a is not None and b is not None:
                gaps[g] = round((b - T1) - (a - t1), 2)
        spread = round(max(gaps.values()) - min(gaps.values()), 2) if len(gaps) >= 2 else 0.0
        out.append((row["ref"], row["label"], spread, gaps))
    return out


if __name__ == "__main__":
    dance = load_dance("dance1"); ref = dance.reference_track(); marks = onelimb.read_marks(dance.marks_path())
    people = [(w.id, w.track, w.camera) for w in dance.learners[:2]] + [("IMG_1540", "IMG_1540", None), ("IMG_1541", "IMG_1541", None)]
    for who, name, camera in people:
        result, R, L = run.grade_pair(onelimb, ref, load_track(name), marks, dance.reference_camera, camera)
        rows = sync(result, R, L)
        print(f"\n{who}: spread per move", [s for _, _, s, _ in rows])
        for move, label, spread, gaps in rows:
            if spread > SPREAD:
                print(f"   move {move} ({label}): spread {spread:.2f} s  {gaps}")
