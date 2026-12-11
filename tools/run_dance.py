"""run_dance.py: grade every learner of a dance and print one line per learner.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\run_dance.py dance1
    .venv\\Scripts\\python.exe tools\\run_dance.py dance1 --marks marks_15.txt
    .venv\\Scripts\\python.exe tools\\run_dance.py dance1 --grader base      # the frozen original
    .venv\\Scripts\\python.exe tools\\run_dance.py dance1 --learner L2 --details

Results are also written to out/<dance>/<grader>/<learner>/ as results.json and feedback.txt.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare, run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Grade every learner of a dance.")
    ap.add_argument("dance")
    ap.add_argument("--marks", help="marks file in the dance's folder (default: the one named in dance.json)")
    ap.add_argument("--grader", choices=run.GRADERS, default="living",
                    help="living = dancefb/compare.py (the code being developed); base = the frozen original")
    ap.add_argument("--learner", help="only this learner, e.g. L2")
    ap.add_argument("--details", action="store_true", help="print the full feedback text for each learner")
    args = ap.parse_args()

    dc = run.grader(args.grader)
    dance = load_dance(args.dance)
    marks = args.marks or dance.marks_file
    print(f"{dance.name}: reference {dance.reference}, marks {marks}, grader {args.grader}")
    for who in dance.learners:
        if args.learner and who.id != args.learner:
            continue
        result, _, _ = run.grade_learner(dc, dance, who.id, marks)
        c = run.counts(result)
        lag = "no music" if result["lag"] is None else f"{result['lag']:+.2f} s to the music"
        print(f"  {who.id} {who.track}: correct {c['correct']}, late {c['late']}, early {c['early']}, "
              f"wrong {c['wrong'] - c['added']}, missing {c['missing']}, added {c['added']}"
              + (f", not filmed {c['not filmed']}" if c.get("not filmed") else "") + f"; {lag}"
              + ("; reference taken as mirrored" if result["reference_mirrored"] else ""))
        out = ROOT / "out" / dance.name / args.grader / who.id
        out.mkdir(parents=True, exist_ok=True)
        text = dc.feedback_text(result)
        (out / "results.json").write_text(json.dumps(result, indent=1, default=float))
        (out / "feedback.txt").write_text(text + "\n")
        if args.details:
            print("\n" + "\n".join("      " + line for line in text.splitlines()) + "\n")


if __name__ == "__main__":
    main()
