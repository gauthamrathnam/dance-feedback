"""demo.py: grade the choreographer's two later takes with all three graders and print the feedback.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\demo.py
    .venv\\Scripts\\python.exe tools\\demo.py IMG_1541 --grader onelimb --details

Works in the public copy of the project, which holds only the choreographer's own tracks.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import load_track  # noqa: E402

NAMES = {"living": "original", "onelimb": "one-limb", "corridor": "every-limb"}


def main():
    ap = argparse.ArgumentParser(description="Grade a take of dance 1 against the reference.")
    ap.add_argument("takes", nargs="*", default=["IMG_1540", "IMG_1541"], help="track names in data/tracks")
    ap.add_argument("--grader", choices=list(NAMES), help="one grader only (default: all three)")
    ap.add_argument("--details", action="store_true", help="print the full feedback text, not only the table")
    args = ap.parse_args()
    dance = load_dance("dance1"); ref = dance.reference_track()
    for take in args.takes:
        results = {}
        for g in ([args.grader] if args.grader else list(NAMES)):
            dc = run.grader(g)
            results[g], _, _ = run.grade_pair(dc, ref, load_track(take), dc.read_marks(dance.marks_path()), dance.reference_camera, None)
        print(f"\n{take} against the reference {ref.name}")
        print("move  " + "".join(f"{NAMES[g]:12}" for g in results) + "what is wrong")
        for n in range(1, 17):
            rows = [next((r for r in results[g]["rows"] if r["ref"] == n), None) for g in results]
            said = "; ".join(f"{NAMES[g]}: {run.grader(g).detail(r)}" for g, r in zip(results, rows) if r and r["label"] != "correct")
            print(f"{n:>4}  " + "".join(f"{(r['label'] if r else '-'):12}" for r in rows) + said)
        if args.details:
            for g in results:
                print(f"\n--- {NAMES[g]} grader ---\n{run.grader(g).feedback_text(results[g])}")


if __name__ == "__main__":
    main()
