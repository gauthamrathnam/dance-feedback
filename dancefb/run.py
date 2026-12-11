"""run.py: grade one learner against one reference, working from tracks.

This does what the bottom of the original dance_compare.py (its main function) did, minus
reading videos and writing files:

    1. line the two videos up by their music
    2. if the two cameras differ (selfie against rear), flip the learner left-right
    3. if the cameras are unknown, try the reference both ways round and keep the better fit
    4. run the comparison

`dc` is the comparison module to use. Passing it in lets the same steps drive the frozen
original (baseline/code/dance_compare.py) and the living code (dancefb/compare.py), which is
how the regression tests compare the two.
"""
import importlib.util
import json
import types

from .tracks import ROOT


def load_baseline():
    """The frozen original comparison module, exactly as it was on 2026-12-10."""
    spec = importlib.util.spec_from_file_location("baseline_dance_compare", ROOT / "baseline" / "code" / "dance_compare.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GRADERS = ["living", "base", "corridor", "onelimb", "paired", "corridor1"]


def grader(name):
    """The comparison module for a grader's name.

    living     dancefb/compare.py, the original grader as it stands in the living code
    base       baseline/code/dance_compare.py, the frozen original
    corridor   dancefb/corridor.py: position judged limb by limb, with the version 2 pairing (pairing.py)
    onelimb    dancefb/onelimb.py: the original, plus "is any one limb far off at the pose?"

    Two more exist only to measure one change at a time:
    paired     the original's checks with the version 2 pairing
    corridor1  the limb-by-limb checks, as they are today, with the original's pairing
               (NOT the corridor grader as first built: its checks have changed since)
    """
    if name == "base":
        return load_baseline()
    from . import compare, corridor, onelimb, pairing
    if name == "onelimb":
        return onelimb
    if name == "living":
        return compare
    if name == "corridor":
        return corridor
    source, grade = (compare, lambda *a: compare.compare(*a, find=pairing.find_poses)) if name == "paired" else \
                    (corridor, lambda *a: corridor.compare(*a, find=None))
    return types.SimpleNamespace(**{**vars(source), "compare": grade})


def music_offset(dc, ref, lrn):
    """Seconds by which the music is later in the learner's video, and how good the match is."""
    if ref.audio is None or lrn.audio is None:
        # a track shared without its sound: use the offset that was measured when the sound was there, if one was saved
        saved = ROOT / "data" / "tracks" / "music_offsets.json"
        known = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}
        return tuple(known.get(f"{ref.name}|{lrn.name}", (None, 0.0)))
    return dc.audio_offset(ref.audio, lrn.audio, ref.sr)


def grade_pair(dc, ref, lrn, marks, reference_camera=None, learner_camera=None, offset=None):
    """Compare a learner's track with a reference's track.

    Returns (result, reference Dancer, learner Dancer). The result is the dictionary that
    dc.compare returns, plus which way round the videos were taken to be.

    `offset` is how many seconds later the music is in the learner's video. Leave it out to
    have it worked out from the two soundtracks. The planted test cases have no sound and
    pass it in.
    """
    offset, match = music_offset(dc, ref, lrn) if offset is None else (offset, 1.0)
    cameras_known = reference_camera is not None and learner_camera is not None
    keypoints = lrn.keypoints
    flipped = cameras_known and reference_camera != learner_camera
    if flipped:                                                # different cameras: flip the learner to match the reference
        keypoints = keypoints.copy()
        keypoints[:, :, 0] = (lrn.width - 1) - keypoints[:, :, 0]
        keypoints = keypoints[:, dc.SWAP_KEYPOINTS]
    learner = dc.Dancer(keypoints, lrn.times)
    best = None
    for mirrored in ((False,) if cameras_known else (False, True)):     # cameras unknown: try both ways round
        reference = dc.Dancer(ref.keypoints, ref.times, mirrored=mirrored)
        result = dc.compare(reference, learner, marks, offset)
        if best is None or result["match_cost"] < best[0]["match_cost"]:
            best = (result, reference, mirrored)
    result, reference, mirrored = best
    result.update(reference_mirrored=mirrored, learner_flipped=flipped, music_match=match)
    return result, reference, learner


def grade_learner(dc, dance, learner_id, marks_file=None):
    """Grade one learner of a dance (see dances.py). Returns the same as grade_pair."""
    who = dance.learner(learner_id)
    marks = dc.read_marks(dance.marks_path(marks_file))
    return grade_pair(dc, dance.reference_track(), dance.learner_track(learner_id), marks, dance.reference_camera, who.camera)


def counts(result):
    """How many moves got each label. 'added' counts the learner's moves that are not in the reference."""
    rows = result["rows"]
    out = {label: sum(r["label"] == label for r in rows) for label in ("correct", "late", "early", "wrong", "missing")}
    out["added"] = sum(r["ref"] is None for r in rows)
    not_filmed = sum(r["label"] == "not filmed" for r in rows)
    if not_filmed:                                             # a label only corridor.py gives; left out when there is none
        out["not filmed"] = not_filmed
    return out
