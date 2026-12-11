"""report_numbers.py: print every result number quoted in the report, from evaluation.json.

Usage
    python report_numbers.py EVALUATION_FOLDER

EVALUATION_FOLDER holds evaluation.json, written by evaluate_all.py. Nothing is recomputed from the
videos here: this script only reads the saved results and prints the numbers the report quotes, so
that each one can be traced. The planted-mistake results come from sanity_tests.py and the
pose-extraction times from the logs that pose_test.py prints.
"""
import json
import sys
from pathlib import Path

import numpy as np


def main():
    E = json.load(open(Path(sys.argv[1]) / "evaluation.json"))
    tol, names = E["tolerances"], E["limb_names"]
    T = tol["T_ARRIVE"]

    R = E["reference"]
    gaps = np.array(R["mark_to_stop"])
    print("REFERENCE")
    print(f"  stops found: {len(R['stops'])};  hand marks with a stop within 0.15 s: {(gaps <= 0.15).sum()} of {len(gaps)};"
          f"  within 0.10 s: {(gaps <= 0.10).sum()};  median distance {np.median(gaps):.3f} s;  largest {gaps.max():.2f} s (mark {gaps.argmax() + 1})")
    print(f"  body-joint confidence: mean {R['body_confidence']:.3f}, below 0.5: {R['body_low_confidence'] * 100:.2f}%")

    print("\nLABELS (15 reference moves per learner; added moves are extra)")
    for name, L in E["learners"].items():
        rows = [m for m in L["moves"] if m["ref"] is not None]
        count = {label: sum(m["label"] == label for m in rows) for label in ("correct", "late", "early", "wrong", "missing")}
        added = sum(m["ref"] is None for m in L["moves"])
        diffs = [m["pose_diff"] for m in rows if m["pose_diff"] is not None]
        print(f"  {name} {L['file']}: usual gap to the music {L['lag']:+.2f} s; music match {L['music_match']:.2f}; {count}; added {added};"
              f" pose difference {min(diffs):.1f} to {max(diffs):.1f} deg")
        flags = [f"move {m['ref']}: {m['label']}" + (f" ({m['timing']} {m['timing_s']:.2f} s)" if m.get("timing") else "") + (f" [{', '.join(m['parts'])}]" if m["label"] == "wrong" else "")
                 for m in rows if m["label"] != "correct"]
        print("      " + "; ".join(flags))

    print("\nARRIVAL AGAINST THE MUSIC (learner's arrival minus the reference's, on the song's clock, s)")
    for name, L in E["learners"].items():
        rows = [m for m in L["moves"] if m["ref"] is not None and m["d_end"] is not None]
        y = {m["ref"]: m["d_end"] + L["lag"] for m in rows}
        print(f"  {name}: within {T} s of the music: {sum(abs(v) <= T for v in y.values())} of 15;"
              f" within {T} s after removing the usual gap: {sum(abs(m['d_end']) <= T for m in rows)} of 15")
        print("      " + "  ".join(f"{k}:{v:+.2f}" for k, v in y.items()))

    print("\nONE LIMB FAR OFF INSIDE A MOVE THAT PASSED ON POSITION")
    print("  (a limb the move is about: weight >= 1, i.e. it turns about 34 deg or more in the reference's move; clearly visible: trust >= 0.5)")
    total = {35: 0, 40: 0, 45: 0}
    passed = 0
    for name, L in E["learners"].items():
        ok = [m for m in L["moves"] if m["ref"] is not None and m["label"] in ("correct", "late", "early")]
        passed += len(ok)
        line = []
        for limit in total:
            hits = []
            for m in ok:
                d = L["limbs"][str(m["ref"])]
                far = [(names[i], d["turn"][i]) for i in range(8) if d["trust"][i] >= 0.5 and d["weight"][i] >= 1.0 and d["turn"][i] >= limit]
                if far:
                    hits.append((m["ref"], *max(far, key=lambda item: item[1]), m["pose_diff"]))
            total[limit] += len(hits)
            line.append(f">= {limit} deg: {len(hits)} of {len(ok)}")
            if limit == 40:
                detail = hits
        print(f"  {name}: " + "; ".join(line))
        print("      at 40 deg (move, limb, degrees off, weighted difference):", detail)
    print("  all learners:", {limit: f"{n} of {passed}" for limit, n in total.items()})

    print("\nTOLERANCES (moves flagged out of 15; the value used is marked *)")
    for key, used in (("T_ARRIVE", tol["T_ARRIVE"]), ("T_POSE", tol["T_POSE"])):
        for name, L in E["learners"].items():
            sweep = L["sweeps"][key]
            print(f"  {key} {name}: " + "  ".join(f"{v}{'*' if float(v) == used else ''}:{sweep[v]['flagged_moves']}" for v in sweep)
                  + "   | correct: " + "  ".join(f"{v}:{sweep[v]['correct']}" for v in sweep))


if __name__ == "__main__":
    main()
