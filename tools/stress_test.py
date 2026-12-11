"""stress_test.py: score a grader on planted mistakes built from a dance's own reference.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\stress_test.py dance1
    .venv\\Scripts\\python.exe tools\\stress_test.py dance1 --grader base
    .venv\\Scripts\\python.exe tools\\stress_test.py dance1 --marks marks_15.txt --all-failures

Prints the scorecard and writes it, with every case, to out/stress/<dance>/<grader>.txt and .json.
See dancefb/synth.py for what the cases are and dancefb/stress.py for how they are scored.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare, run, stress  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Score a grader on planted mistakes.")
    ap.add_argument("dance")
    ap.add_argument("--grader", choices=run.GRADERS, default="living")
    ap.add_argument("--marks")
    ap.add_argument("--all-failures", action="store_true", help="list every failed case, not only the first few")
    ap.add_argument("--strict", action="store_true",
                    help="a limb taking a wrong path counts as caught only if the move itself is called wrong, not if an added move is reported")
    args = ap.parse_args()

    dc = run.grader(args.grader)
    dance = load_dance(args.dance)
    marks_file = args.marks or dance.marks_file
    rows = stress.run_cases(dc, dance.reference_track(), dc.read_marks(dance.marks_path(marks_file)), dance.reference_camera or "selfie",
                            strict=args.strict)
    how = ", strict counting (an added move does not count as catching a wrong path)" if args.strict else ""
    text = stress.as_text(rows, f"{dance.name}, {marks_file}, grader: {args.grader}, {len(rows)} planted cases{how}",
                          failures=10 ** 6 if args.all_failures else 12)
    print(text)
    out = ROOT / "out" / "stress" / dance.name
    out.mkdir(parents=True, exist_ok=True)
    name = args.grader + ("_strict" if args.strict else "")
    (out / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
    (out / f"{name}.json").write_text(json.dumps({"scorecard": stress.scorecard(rows), "cases": rows}, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
