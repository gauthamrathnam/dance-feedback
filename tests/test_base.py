"""The safety net: the frozen base still gives the results that were on record on 2026-12-10.

Two things are checked.

1. The frozen original (baseline/code/dance_compare.py), run today on this machine, gives the
   same numbers as the results files saved from the earlier work (baseline/results/).
2. With the 16-move marks, it gives the label counts that were reported in the earlier chat.

If either fails, something outside the grading logic has changed (a library version, a track
file, the marks), and no later comparison between old and new graders can be trusted.
"""
import json

import pytest

from helpers import LEARNERS, ROOT, differences, load_dance, plain, run

STORED = {"L1": "learner1_IMG_1462", "L2": "learner2_IMG_1496", "L3": "learner3_IMG_3625",
          "L4": "learner4_IMG_3041", "L5": "learner5_IMG_8180"}

# Label counts with 16 marks, as reported in the earlier chat. "wrong" there did not include
# the learner's added moves; here they are listed separately as (wrong on a reference move, added).
REPORTED_16 = {"L1": dict(correct=12, late=3, early=0, wrong=1, missing=0, added=1),
               "L2": dict(correct=8, late=1, early=3, wrong=3, missing=1, added=0),
               "L3": dict(correct=0, late=4, early=4, wrong=5, missing=3, added=2),
               "L4": dict(correct=7, late=6, early=2, wrong=0, missing=1, added=0),
               "L5": dict(correct=9, late=4, early=0, wrong=1, missing=2, added=2)}


@pytest.fixture(scope="module")
def base():
    return run.load_baseline()


@pytest.fixture(scope="module")
def dance():
    return load_dance("dance1")


@pytest.mark.parametrize("learner", LEARNERS)
def test_frozen_base_reproduces_stored_results(base, dance, learner):
    result, _, _ = run.grade_learner(base, dance, learner, "marks_15.txt")
    stored = json.loads((ROOT / "baseline" / "results" / STORED[learner] / "results.json").read_text())
    assert differences(plain(result), plain(stored)) == []


@pytest.mark.parametrize("learner", LEARNERS)
def test_frozen_base_gives_reported_16_move_counts(base, dance, learner):
    result, _, _ = run.grade_learner(base, dance, learner, "marks_16.txt")
    got = run.counts(result)
    got["wrong"] -= got["added"]                 # run.counts includes added moves in "wrong", as the tool's printout does
    assert got == REPORTED_16[learner]
