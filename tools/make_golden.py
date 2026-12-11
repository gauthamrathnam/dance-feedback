"""make_golden.py: save current results as the "golden" files that the tests compare against.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\make_golden.py            the original grader's results for the five learners
    .venv\\Scripts\\python.exe tools\\make_golden.py --stress   the frozen base's scorecard on the planted cases

tests/test_golden.py and tests/test_stress.py compare every later run with these files. Only
re-run this when a change is intended, and write the reason in docs/JOURNAL.md.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare, run, stress  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT  # noqa: E402

GOLDEN = ROOT / "tests" / "golden"


def main():
    GOLDEN.mkdir(parents=True, exist_ok=True)
    dance = load_dance("dance1")
    if "--stress" in sys.argv:
        for name in ("base", "corridor"):
            dc = run.grader(name)
            rows = stress.run_cases(dc, dance.reference_track(), dc.read_marks(dance.marks_path()), dance.reference_camera)
            card = stress.scorecard(rows)
            (GOLDEN / f"stress_dance1_{name}.json").write_text(json.dumps(card, indent=1))
            print(f"stress_dance1_{name}.json: {card['total']}")
        return
    for marks in ("marks_15.txt", "marks_16.txt"):
        for learner in dance.learners:
            result, _, _ = run.grade_learner(compare, dance, learner.id, marks)
            path = GOLDEN / f"{dance.name}_{learner.id}_{marks.replace('.txt', '')}.json"
            path.write_text(json.dumps(result, indent=1, default=float))
            print(f"{path.name}: {run.counts(result)}")


if __name__ == "__main__":
    main()
