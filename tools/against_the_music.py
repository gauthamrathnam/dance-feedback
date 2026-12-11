"""For every move of one learner: when the pose was due by the music, when it came, and the gap.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\against_the_music.py dance1 L4

PLEASE RUN THIS ONLY AFTER THE BLIND JUDGING. It prints the tool's answer for every move.

The original grader takes each learner's usual gap off before it judges a move. This table
shows the gap BEFORE that: how far each pose is from where the music puts it. A stretch of
moves that are all about one beat early or late shows up here, and not in the labels.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import run, tempo  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dance")
    parser.add_argument("learner")
    parser.add_argument("--grader", default="living", choices=run.GRADERS)
    args = parser.parse_args()
    dance = load_dance(args.dance)
    result, _, _ = run.grade_learner(run.grader(args.grader), dance, args.learner)
    music = result["music_offset"]
    if music is None:
        raise SystemExit("No usable music in this pair of videos, so there is nothing to measure against.")
    beat, _ = tempo.beat_seconds(dance.reference_track().audio, dance.reference_track().sr)
    usual = result["offset"] - music
    if beat is None:
        raise SystemExit("No beat could be measured from the reference's sound.")
    print(f"{dance.name} {args.learner}, grader {args.grader}. One beat is {beat:.2f} s. Usual gap the grader takes off: {usual:+.2f} s.")
    print("  move   due by the music   came at    gap     in beats   label")
    for row in result["rows"]:
        if row["ref"] is None:
            print(f"     +   {'':>16s}   {row['learner_span'][1]:7.2f}   {'':>6s}   {'':>8s}   a move that is not in the dance")
            continue
        due = row["ref_span"][1] + music
        if "learner_span" not in row:
            print(f"  {row['ref']:4d}   {due:16.2f}   {'':>7s}   {'':>6s}   {'':>8s}   {row['label']}")
            continue
        gap = row["learner_span"][1] - due
        print(f"  {row['ref']:4d}   {due:16.2f}   {row['learner_span'][1]:7.2f}   {gap:+6.2f}   {gap / beat:+8.1f}   {row['label']}")


if __name__ == "__main__":
    main()
