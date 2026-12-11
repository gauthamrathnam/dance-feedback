"""The living code's original grader must keep giving the base's answers.

dancefb/compare.py started as an exact copy of the frozen base and will be changed. Whatever
is added, the original way of grading (stop-based, end-pose) stays available, and this test
pins it: for every learner and both marks files its result must equal the saved "golden"
result in tests/golden/.

If this fails after an edit, the edit changed the original grader's behaviour. Either that was
a mistake (fix it), or it was intended (then regenerate the golden files with
tools/make_golden.py and say why in docs/JOURNAL.md).
"""
import json

import pytest

from helpers import LEARNERS, ROOT, differences, load_dance, plain, run

from dancefb import compare
from dancefb.tracks import load_track

GOLDEN = ROOT / "tests" / "golden"


@pytest.fixture(scope="module")
def dance():
    return load_dance("dance1")


@pytest.mark.parametrize("marks", ["marks_15.txt", "marks_16.txt"])
@pytest.mark.parametrize("learner", LEARNERS)
def test_original_grader_matches_golden(dance, learner, marks):
    result, _, _ = run.grade_learner(compare, dance, learner, marks)
    golden = json.loads((GOLDEN / f"dance1_{learner}_{marks.replace('.txt', '')}.json").read_text())
    assert differences(plain(result), plain(golden)) == []


def test_a_pose_passed_without_stopping_and_out_of_shape_is_missing(dance):
    """Learner 1 goes from move 4 straight into move 6 (11 December 2026): move 5 is missing, and move 6 is not called early."""
    learner = next(w for w in dance.learners if w.id == "L1")
    result, _, _ = run.grade_pair(compare, dance.reference_track(), load_track(learner.track),
                                  compare.read_marks(dance.marks_path()), dance.reference_camera, learner.camera)
    rows = {row["ref"]: row for row in result["rows"] if row["ref"] is not None}
    assert rows[5]["label"] == "missing" and 3.9 < rows[5]["passed_at"] < 4.2
    assert rows[6]["label"] == "correct"
    assert abs(rows[6]["learner_span"][0] - rows[5]["passed_at"]) < 1e-6      # move 6 is timed from where she went past pose 5
