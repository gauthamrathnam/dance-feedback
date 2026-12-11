"""Does the agreement scoring add up? Checked on made-up answers small enough to count by hand."""
import pytest

from dancefb import score


def test_two_answers_become_one_label():
    assert score.human_label({"position": "missing", "timing": None}) == "missing"
    assert score.human_label({"position": "wrong", "timing": "late"}) == "wrong"         # position wins, as in the grader
    assert score.human_label({"position": "right", "timing": "late"}) == "late"
    assert score.human_label({"position": "right", "timing": "on_time"}) == "correct"
    assert score.human_label({"position": "right", "timing": None}) is None             # not finished: not counted
    assert score.human_label({}) is None


def test_unsure_moves_can_be_left_out():
    answers = {"moves": {"1": {"position": "right", "timing": "on_time"},
                         "2": {"position": "wrong", "timing": "late", "unsure": True}}}
    assert score.human_labels(answers) == {1: "correct", 2: "wrong"}
    assert score.human_labels(answers, include_unsure=False) == {1: "correct"}


def test_agreement_by_hand():
    #        grader      choreographer
    pairs = [("correct", "correct"), ("correct", "correct"), ("late", "late"), ("late", "correct"),
             ("correct", "wrong"), ("wrong", "wrong"), ("early", "late"), ("missing", "missing")]
    s = score.agreement(pairs)
    assert s["n"] == 8
    assert s["label_agreement"] == pytest.approx(5 / 8)
    assert s["flag_agreement"] == pytest.approx(6 / 8)                 # "early" against "late" still agrees something is off
    assert s["mistakes_found"] == pytest.approx(4 / 5)                 # he flagged 5, the grader flagged 4 of those
    assert s["flags_that_were_real"] == pytest.approx(4 / 5)           # the grader flagged 5, he agreed with 4
    # luck: grader says correct 3/8, late 2/8, early 1/8, wrong 1/8, missing 1/8; he says correct 3/8, late 2/8, wrong 2/8, missing 1/8
    by_luck = (3 * 3 + 2 * 2 + 1 * 0 + 1 * 2 + 1 * 1) / 64
    assert s["kappa"] == pytest.approx((5 / 8 - by_luck) / (1 - by_luck))
    assert s["table"]["late|correct"] == 1 and s["table"]["correct|correct"] == 2


def test_compare_uses_only_judged_moves():
    tool = {"L1": {1: "correct", 2: "late", 3: "wrong"}}
    human = {"L1": {1: "correct", 2: "correct"}}                       # move 3 not judged yet
    overall, per_learner, disagreements = score.compare_labels(tool, human)
    assert overall["n"] == 2 and per_learner["L1"]["n"] == 2
    assert disagreements == [{"learner": "L1", "move": 2, "grader": "late", "choreographer": "correct"}]


def test_added_moves_are_placed_after_the_last_danced_move():
    result = {"rows": [{"ref": 1, "label": "correct"}, {"ref": None, "label": "wrong"}, {"ref": 2, "label": "missing"},
                       {"ref": 3, "label": "late"}, {"ref": None, "label": "wrong"}]}
    assert score.tool_added_after(result) == {1, 3}
