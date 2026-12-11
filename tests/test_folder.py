"""Tests for the parts of the folder tools that need no video: marks.txt, checking marks, and the feedback page's cards."""
from types import SimpleNamespace

import numpy as np
import pytest

from dancefb import compare, feedback_page, folder

DANCE1_MARKS = [0.26, 0.71, 1.14, 1.62, 2.11, 2.47, 2.87, 3.31, 3.78, 4.18, 4.67, 5.11, 5.77, 6.12, 6.62, 7.45, 8.12]


def test_marks_text_is_read_back_by_read_marks(tmp_path):
    moves = list(zip(DANCE1_MARKS, DANCE1_MARKS[1:]))
    path = tmp_path / "marks.txt"
    path.write_text(folder.marks_text(moves), encoding="utf-8")
    assert path.read_text(encoding="utf-8").splitlines()[0] == "1. 0.26-0.71 s"
    assert compare.read_marks(path) == DANCE1_MARKS
    assert folder.read_moves(path) == moves


def test_check_marks_rounds_and_keeps_good_marks():
    assert folder.check_marks([[0.261, 0.7149], [0.7149, 1.2]], 8.0) == [(0.26, 0.71), (0.71, 1.2)]


@pytest.mark.parametrize("bad", [
    [],                                   # no moves
    "0.2-0.5",                            # not a list of pairs
    [[0.5]],                              # one number
    [["a", "b"]],                         # not numbers
    [[True, 1.0]],                        # a yes/no is not a time
    [[1.0, 0.5]],                         # ends before it starts
    [[0.5, 0.5]],                         # no length
    [[-0.1, 0.5]],                        # before the video
    [[0.3, 9.0]],                         # after the video
    [[0.3, 1.0], [0.9, 2.0]],             # overlap
    [[0.3, 1.0], [1.2, 2.0]],             # gap (marks.txt cannot hold a gap)
])
def test_check_marks_rejects_bad_marks(bad):
    with pytest.raises(ValueError):
        folder.check_marks(bad, 8.0)


# ---------------------------------------------------------------- the feedback page's cards (dancefb/feedback_page.py)
ROWS = [
    {"ref": 1, "label": "correct", "ref_span": [0.26, 0.71], "learner_span": [3.30, 3.70], "parts": []},
    {"ref": None, "label": "wrong", "learner_span": [3.70, 3.95], "parts": ["left arm"]},
    {"ref": 2, "label": "late", "ref_span": [0.71, 1.14], "learner_span": [3.95, 4.40], "parts": ["right arm"], "timing": "late", "timing_s": 0.2},
    {"ref": 3, "label": "missing", "ref_span": [1.14, 1.62], "parts": ["left leg"]},
]
FAKE = SimpleNamespace(detail=lambda row: "why " + str(row["ref"]))


def test_cards_put_trainee_spans_in_reference_time():
    cards = feedback_page.cards(FAKE, {"rows": ROWS}, 3.0)
    assert [c["n"] for c in cards] == [1, None, 2, 3]
    assert cards[0] == dict(n=1, a=[0.26, 0.71], b=[0.3, 0.7], label="correct", why="why 1")
    assert cards[1]["label"] == "extra" and cards[1]["a"] == cards[1]["b"] == [0.7, 0.95]
    assert cards[3]["b"] is None and cards[3]["label"] == "missing"
    assert feedback_page.counts(cards) == dict(correct=1, late=1, early=0, wrong=0, missing=1, extra=1)


def test_txt_summary_and_page_count_an_extra_stop_the_same_way():
    result = {"rows": ROWS}
    cards = feedback_page.cards(FAKE, result, 3.0)
    assert feedback_page.result_counts(result) == feedback_page.counts(cards)
    block = feedback_page.moves_block(result)
    assert "MOVES: 3 in the reference" in block
    assert "  Wrong    0" in block and "  Extra    1" in block


def test_clip_range_adds_a_second_each_side_but_stays_inside_the_videos():
    cards = feedback_page.cards(FAKE, {"rows": ROWS}, 3.0)
    assert feedback_page.clip_range(np.arange(0, 8, 0.1), np.arange(0, 12, 0.1), cards, 3.0) == (-0.74, 2.62)
    assert feedback_page.clip_range(np.arange(0.5, 8, 0.1), np.arange(3.2, 12, 0.1), cards, 3.0)[0] == 0.2


def test_mirror_flag_and_offset():
    assert feedback_page.mirrored({"reference_mirrored": True, "learner_flipped": False})
    assert not feedback_page.mirrored({"reference_mirrored": True, "learner_flipped": True})
    assert feedback_page.music_offset({"music_offset": None, "offset": 1.5}) == 1.5
