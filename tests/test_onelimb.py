"""The onelimb grader: the original, plus "is any one limb far off at the pose?" (lesson 11).

Four promises:
1. It only ever turns a move into "wrong". Pairing, timing, missing and added moves are the original's.
2. On the planted cases it is no worse than the frozen base in any family, and it catches a limb
   that is 60 degrees or more off at the end pose nearly every time.
3. On the choreographer's two takes of 10 December 2026 it reports the hand that was off the hip
   once, on move 5, in both, and nothing else new.
4. Limbs are judged against their length during the dance, so walking up to the phone does not hide them.
"""
import json

import numpy as np
import pytest

from helpers import ROOT, load_dance, run
from dancefb import compare, onelimb, stress
from dancefb.tracks import load_track

GOLDEN = ROOT / "tests" / "golden" / "stress_dance1_base.json"
NEW_TAKES = ["IMG_1540", "IMG_1541"]


def grade(dc, name, camera=None):
    dance = load_dance("dance1")
    result, _, learner = run.grade_pair(dc, dance.reference_track(), load_track(name), dc.read_marks(dance.marks_path()), dance.reference_camera, camera)
    return result, learner


def test_it_only_ever_turns_a_move_into_wrong():
    dance = load_dance("dance1")
    for who in dance.learners:
        old, _ = grade(compare, who.track, who.camera)
        new, _ = grade(onelimb, who.track, who.camera)
        assert len(old["rows"]) == len(new["rows"])
        for a, b in zip(old["rows"], new["rows"]):
            assert (a["ref"], a.get("learner_span"), a.get("timing")) == (b["ref"], b.get("learner_span"), b.get("timing"))
            assert b["label"] in (a["label"], "wrong")


@pytest.fixture(scope="module")
def card():
    dance = load_dance("dance1")
    rows = stress.run_cases(onelimb, dance.reference_track(), onelimb.read_marks(dance.marks_path()), dance.reference_camera)
    return json.loads(json.dumps(stress.scorecard(rows)))


def test_no_worse_than_the_base_in_any_family(card):
    worse = stress.no_worse(card, json.loads(GOLDEN.read_text(encoding="utf-8")))
    assert not worse, f"families where the onelimb grader gets fewer cases right than the base (now, base): {worse}"


def test_a_limb_far_off_at_the_end_pose_is_caught(card):
    text = json.dumps(card)
    assert "limb off at the end pose" in text
    dance = load_dance("dance1")
    rows = stress.run_cases(onelimb, dance.reference_track(), onelimb.read_marks(dance.marks_path()), dance.reference_camera)
    family = [r for r in rows if r["kind"] == "limb off at the end pose" and r["group"] == "mistake"]
    assert sum(r["ok"] for r in family) >= 64, "caught 64 of 66 when this grader was built"


@pytest.mark.parametrize("name", NEW_TAKES)
def test_the_hand_off_the_hip_is_reported_once(name):
    old, _ = grade(compare, name)
    new, _ = grade(onelimb, name)
    changed = [b["ref"] for a, b in zip(old["rows"], new["rows"]) if a["label"] != b["label"]]
    assert changed == [5]
    rows = {r["ref"]: r for r in new["rows"]}
    assert rows[5]["label"] == "wrong" and "right forearm" in rows[5]["parts"][0]
    assert rows[6]["one_limb"]["carried"] == ["right forearm"] and rows[6]["label"] == "correct"


def test_walking_up_to_the_phone_does_not_hide_a_limb():
    _, learner = grade(onelimb, "IMG_1540")
    forearm = compare.LIMB_NAMES.index("right forearm")
    dancing = (learner.t >= 5.5) & (learner.t <= 12.5)
    assert np.median(learner.trust[dancing, forearm]) < 0.5, "the original's measure: mostly not trusted"
    assert np.median(onelimb.seen_clearly(learner, 5.5, 12.5)[dancing, forearm]) == 1.0, "measured on the dance: fully trusted"


def test_a_bent_joint_where_the_reference_is_straight_is_wrong():
    """Learner 2 lifts and bends the left leg at move 7, where the reference stands on a straight leg (11 December 2026)."""
    from dancefb.dances import load_dance
    from dancefb.tracks import load_track
    dance = load_dance("dance1")
    learner = next(w for w in dance.learners if w.id == "L2")
    result, _, _ = run.grade_pair(onelimb, dance.reference_track(), load_track(learner.track),
                                  onelimb.read_marks(dance.marks_path()), dance.reference_camera, learner.camera)
    row = next(r for r in result["rows"] if r["ref"] == 7)
    assert row["label"] == "wrong" and "left knee bent" in row["parts"][0]
    assert 45 < row["one_limb"]["bent"]["left knee"] < 60
