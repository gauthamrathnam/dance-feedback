"""The planted-mistake scorecard as a ratchet.

Three promises:
1. The frozen base still gets the scorecard it got when the harness was last changed. If this
   fails, the harness changed (regenerate on purpose with tools/make_golden.py --stress) or the
   base did (it must not).
2. No grader is worse than the base in any family of cases.
3. The corridor grader is never worse than its own last saved scorecard. It may only get better.
"""
import json

import pytest

from helpers import ROOT, load_dance, run
from dancefb import compare, corridor, stress

GOLDEN = ROOT / "tests" / "golden" / "stress_dance1_base.json"
GOLDEN_CORRIDOR = ROOT / "tests" / "golden" / "stress_dance1_corridor.json"


def card(dc):
    dance = load_dance("dance1")
    rows = stress.run_cases(dc, dance.reference_track(), dc.read_marks(dance.marks_path()), dance.reference_camera)
    return json.loads(json.dumps(stress.scorecard(rows)))


@pytest.fixture(scope="module")
def golden():
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_base_scorecard_has_not_changed(golden):
    assert card(run.load_baseline()) == golden


def test_living_grader_is_no_worse_than_the_base(golden):
    worse = stress.no_worse(card(compare), golden)
    assert not worse, f"families where the living grader gets fewer cases right than the base (now, base): {worse}"


@pytest.fixture(scope="module")
def corridor_card():
    return card(corridor)


def test_corridor_grader_is_no_worse_than_the_base(golden, corridor_card):
    worse = stress.no_worse(corridor_card, golden)
    assert not worse, f"families where the corridor grader gets fewer cases right than the base (now, base): {worse}"


def test_corridor_grader_has_not_got_worse(corridor_card):
    saved = json.loads(GOLDEN_CORRIDOR.read_text(encoding="utf-8"))
    worse = stress.no_worse(corridor_card, saved)
    assert not worse, f"families where the corridor grader gets fewer cases right than it used to (now, before): {worse}"


def test_a_grader_that_crashes_fails_every_case_and_the_run_goes_on():
    import types

    def crash(*args, **kwargs):
        raise ValueError("max() iterable argument is empty")

    dance = load_dance("dance1")
    broken = types.SimpleNamespace(**{**vars(compare), "compare": crash})
    rows = stress.run_cases(broken, dance.reference_track(), compare.read_marks(dance.marks_path()), dance.reference_camera)
    assert len(rows) > 500 and not any(row["ok"] for row in rows)
    assert stress.scorecard(rows)["total"] == {"mistake": [0, 189], "harmless": [0, 97]}


def test_both_ways_of_counting_a_wrong_path():
    """The scorecards above count "an added move was reported" as catching a limb that swings out and back.

    Whether it should is the choreographer's call (DECISIONS.md, O6), so the stricter count is
    pinned too: the base's exactly, the corridor grader's as a floor it may only rise above.

    The floor matters. An independent review found that the corridor grader had dropped from 158
    to 143 on this count while its other number rose, and no test could see it, because the saved
    scorecard had been regenerated in the same change. 158 is what the corridor grader scored when
    it was first built (commit 488bbcc), on the ruler as it stands now.
    """
    dance = load_dance("dance1")

    def caught(dc):
        rows = stress.run_cases(dc, dance.reference_track(), dc.read_marks(dance.marks_path()), dance.reference_camera, strict=True)
        return stress.scorecard(rows)["total"]["mistake"][0]

    assert caught(run.load_baseline()) == 41
    assert caught(corridor) >= 185 > 158


def test_corridor_grader_catches_far_more_than_the_base(golden, corridor_card):
    caught, planted = corridor_card["total"]["mistake"]
    assert caught >= 2.5 * golden["total"]["mistake"][0]
    assert caught >= 0.95 * planted
    assert corridor_card["total"]["harmless"][0] >= golden["total"]["harmless"][0]
