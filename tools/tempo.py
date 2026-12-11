"""How long is one beat of a dance's music, and what are the timing tolerances in beats?

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\tempo.py dance1

The beat is measured separately from every recording of the dance (the reference's and each
learner's). They were recorded on different phones in different rooms, so if they agree, the
figure can be trusted.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare, tempo  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dance")
    args = parser.parse_args()
    dance = load_dance(args.dance)
    tracks = [("reference", dance.reference_track())] + [(who.id, dance.learner_track(who.id)) for who in dance.learners]
    beats = []
    print(f"{dance.name}: one beat of the music, measured from each recording")
    for name, track in tracks:
        beat, clear = tempo.beat_seconds(track.audio, track.sr)
        if beat is None:
            print(f"  {name:10s} no sound")
            continue
        beats.append(beat)
        print(f"  {name:10s} {beat:.3f} s  = {60 / beat:5.1f} beats a minute   (clearness {clear:.2f})")
    if not beats:
        return
    beat = float(np.median(beats))
    print(f"\nMiddle value: {beat:.3f} s a beat, {60 / beat:.0f} beats a minute. Largest disagreement: {max(beats) - min(beats):.3f} s.")
    ref = compare.Dancer(tracks[0][1].keypoints, tracks[0][1].times)
    holds = [T for T, number, _ in compare.reference_poses(ref, compare.read_marks(dance.marks_path())) if number is not None]
    gaps = np.diff(holds)
    print(f"\nThe dance: {len(gaps)} moves, {np.median(gaps):.2f} s each in the middle (shortest {gaps.min():.2f}, longest {gaps.max():.2f}).")
    print(f"  That is {np.median(gaps) / beat:.2f} beats a move.")
    print("\nThe original grader's timing tolerances, in beats:")
    for name, seconds in (("arrives late or early (T_ARRIVE)", compare.T_ARRIVE), ("starts late or early (T_START)", compare.T_START)):
        print(f"  {name:34s} {seconds:.2f} s = {tempo.in_beats(seconds, beat):.2f} of a beat")


if __name__ == "__main__":
    main()
