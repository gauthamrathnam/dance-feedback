"""evaluate_all.py: run the comparison for every learner video and collect the numbers used in the report.

Usage
    python evaluate_all.py DATA_FOLDER OUT_FOLDER

DATA_FOLDER holds the reference video, the learner videos, each video's <name>_keypoints.npy
(made by pose_test.py) and marks_IMG_1457.txt. OUT_FOLDER gets one results_<learner>.json per
learner and evaluation.json, which the figure script reads.

What it adds to dance_compare.py
    1. Runs every learner with the same settings and saves the full result.
    2. For every matched move, saves how far off each limb is (not only the weighted average).
    3. Re-runs the comparison with other tolerances, to show how much the labels depend on them.
"""
import json
import sys
from pathlib import Path

import numpy as np

import dance_compare as dc

REFERENCE, REFERENCE_CAMERA = "IMG_1457.mov", "selfie"
LEARNERS = [            # (name in the report, file, camera if known)
    ("L1", "IMG_1462.MOV", "selfie"),
    ("L2", "IMG_1496.mov", "rear"),
    ("L3", "IMG_3625.mov", None),
    ("L4", "IMG_3041.mov", None),
]
DEFAULTS = dict(T_ARRIVE=dc.T_ARRIVE, T_START=dc.T_START, T_POSE=dc.T_POSE)
ARRIVE_VALUES = [0.05, 0.075, 0.10, 0.125, 0.15, 0.175, 0.20, 0.25, 0.30]
POSE_VALUES = [20, 25, 30, 35, 40, 45, 50]
LIMB_VALUES = [30, 35, 40, 45, 50, 60]


def load(path):
    times, audio, sr = dc.read_times_and_audio(path)
    return np.load(path.with_name(path.stem + "_keypoints.npy")), times, audio, sr


def frame_width(path):
    import cv2
    return cv2.VideoCapture(str(path)).read()[1].shape[1]


def prepare(ref_data, lrn_data, lrn_path, camera):
    """Music offset, and the learner's keypoints flipped if the two cameras differ (as dance_compare.main does)."""
    (Ka, ta, ya, sr), (Kb, tb, yb, _) = ref_data, lrn_data
    music_offset, score = dc.audio_offset(ya, yb, sr)
    flipped = camera is not None and camera != REFERENCE_CAMERA
    if flipped:
        Kb = Kb.copy()
        Kb[:, :, 0] = (frame_width(lrn_path) - 1) - Kb[:, :, 0]
        Kb = Kb[:, dc.SWAP_KEYPOINTS]
    return Kb, music_offset, score, flipped


def run(Ka, ta, Kb, tb, marks, music_offset, camera):
    """The comparison as dance_compare.main runs it: with no camera given, try the reference both ways round."""
    lrn, best = dc.Dancer(Kb, tb), None
    for mirrored in ((False,) if camera is not None else (False, True)):
        ref = dc.Dancer(Ka, ta, mirrored=mirrored)
        res = dc.compare(ref, lrn, marks, music_offset)
        if best is None or res["match_cost"] < best[0]["match_cost"]:
            best = (res, ref, mirrored)
    res, ref, mirrored = best
    res["reference_mirrored"] = mirrored
    return res, ref, lrn


def limb_differences(ref, lrn, marks, res):
    """For every matched move: how far each limb is from the reference's, its weight in the move, and how well it was seen."""
    items = dc.reference_poses(ref, marks)
    index = {number: i for i, (_, number, _) in enumerate(items) if number is not None}
    focus, last = {}, 0
    for i in range(1, len(items)):                 # same rule as dance_compare.find_poses: what changed since the last marked pose
        focus[i] = dc.focus_of(ref.pose(items[last][0]), ref.pose(items[i][0]))
        if items[i][1] is not None:
            last = i
    out = {}
    for row in res["rows"]:
        k = row["ref"]
        if k is None or row["label"] == "missing":
            continue
        R, here = ref.pose(items[index[k]][0]), lrn.pose(row["learner_span"][1])
        turn = dc.limb_change(R, here)[0]
        out[k] = {"turn": [round(float(v), 1) for v in turn],
                  "weight": [round(float(v), 2) for v in focus[index[k]][0]],
                  "trust": [round(float(v), 2) for v in np.minimum(R["trust"], here["trust"])]}
    return out


def summary(res):
    rows = res["rows"]
    count = {label: sum(r["label"] == label for r in rows) for label in ("correct", "late", "early", "wrong", "missing")}
    count["added"] = sum(r["ref"] is None for r in rows)
    count["timing_flags"] = sum(bool(r.get("timing")) for r in rows if r["ref"] is not None)
    count["flagged_moves"] = sum(r["label"] != "correct" for r in rows if r["ref"] is not None)
    return count


def set_tolerances(**values):
    for name, value in {**DEFAULTS, **values}.items():
        setattr(dc, name, value)
    dc.GAP = dc.T_POSE / 1.5


def main():
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    marks = dc.read_marks(data / "marks_IMG_1457.txt")
    ref_data = load(data / REFERENCE)
    Ka, ta = ref_data[0], ref_data[1]
    everything = {"tolerances": DEFAULTS, "arrive_values": ARRIVE_VALUES, "pose_values": POSE_VALUES, "limb_values": LIMB_VALUES,
                  "limb_names": dc.LIMB_NAMES, "learners": {}}
    for name, file, camera in LEARNERS:
        lrn_data = load(data / file)
        Kb, music_offset, score, flipped = prepare(ref_data, lrn_data, data / file, camera)
        tb = lrn_data[1]
        set_tolerances()
        res, ref, lrn = run(Ka, ta, Kb, tb, marks, music_offset, camera)
        res.update(learner_flipped=flipped, camera=camera, music_match=score)
        (out / f"results_{name}.json").write_text(json.dumps(res, indent=1, default=float))
        entry = {"file": file, "camera": camera, "frames": len(tb), "duration": float(tb[-1] - tb[0]), "music_offset": music_offset,
                 "music_match": score, "lag": res["lag"], "offset": res["offset"], "reference_mirrored": res["reference_mirrored"],
                 "learner_flipped": flipped, "counts": summary(res), "limbs": limb_differences(ref, lrn, marks, res),
                 "body_confidence": float(lrn_data[0][:, 5:17, 2].mean()), "body_low_confidence": float((lrn_data[0][:, 5:17, 2] < dc.MIN_CONF).mean()),
                 "moves": [{"ref": r["ref"], "label": r["label"], "timing": r.get("timing"), "timing_s": r.get("timing_s"), "d_start": r.get("d_start"),
                            "d_end": r.get("d_end"), "pose_diff": r.get("pose_diff"), "parts": r.get("parts"),
                            "learner_span": r.get("learner_span"), "ref_span": r.get("ref_span")} for r in res["rows"]]}
        sweeps = {"T_ARRIVE": {}, "T_POSE": {}}
        for value in ARRIVE_VALUES:
            set_tolerances(T_ARRIVE=value)
            sweeps["T_ARRIVE"][str(value)] = summary(run(Ka, ta, Kb, tb, marks, music_offset, camera)[0])
        for value in POSE_VALUES:
            set_tolerances(T_POSE=float(value))
            sweeps["T_POSE"][str(value)] = summary(run(Ka, ta, Kb, tb, marks, music_offset, camera)[0])
        set_tolerances()
        entry["sweeps"] = sweeps
        everything["learners"][name] = entry
        c = entry["counts"]
        print(f"{name} {file}: music +{music_offset:.2f} s (match {score:.2f}), usual gap {res['lag']:+.2f} s, "
              f"correct {c['correct']}, late {c['late']}, early {c['early']}, wrong {c['wrong']} ({c['added']} added), missing {c['missing']}")
    # the reference itself: frames, confidence, stops against the hand marks
    ref = dc.Dancer(Ka, ta)
    stops = ref.stops()
    gaps = [float(np.min(np.abs(stops - m))) for m in marks[1:]]
    everything["reference"] = {"file": REFERENCE, "frames": len(ta), "duration": float(ta[-1] - ta[0]), "stops": [float(s) for s in stops],
                               "marks": [float(m) for m in marks], "mark_to_stop": gaps, "time": [float(v) for v in ref.t],
                               "speed": [float(v) for v in ref.speed], "first_movement": ref.first_movement(),
                               "body_confidence": float(Ka[:, 5:17, 2].mean()), "body_low_confidence": float((Ka[:, 5:17, 2] < dc.MIN_CONF).mean())}
    (out / "evaluation.json").write_text(json.dumps(everything, indent=1, default=float))
    print(f"reference: {len(stops)} stops; marks within 0.10 s of a stop: {sum(g <= 0.10 for g in gaps)} of {len(gaps)}; "
          f"within 0.15 s: {sum(g <= 0.15 for g in gaps)} of {len(gaps)}; median gap {np.median(gaps):.3f} s")


if __name__ == "__main__":
    main()
