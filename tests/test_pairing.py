"""The second version of "when is the learner in each pose?" (dancefb/pairing.py), the moves
the video does not show, and the measurement of the beat.

The scorecards in test_stress.py say how well the whole grader does. These tests pin down the
single ideas, one at a time.
"""
import numpy as np
import pytest

from helpers import load_dance, run
from dancefb import compare, corridor, pairing, stress, synth, tempo
from dancefb.tracks import Track


@pytest.fixture(scope="module")
def dance():
    return load_dance("dance1")


@pytest.fixture(scope="module")
def setup(dance):
    ref = dance.reference_track()
    marks = compare.read_marks(dance.marks_path())
    holds = stress.reference_holds(compare, ref, marks)
    cases = {case.name: case for case in synth.build_cases(ref.keypoints, ref.times, holds, ref.width)}
    return ref, marks, holds, cases


def grade(name, ref, marks, keypoints, times):
    fake = Track("fake", keypoints, times, None, ref.sr, ref.width, ref.height)
    result, _, _ = run.grade_pair(run.grader(name), ref, fake, marks, "selfie", "selfie", offset=0.0)
    return result


# ---- the matcher ---------------------------------------------------------------------------
def test_match_keeps_the_order_and_pairs_the_cheapest():
    cost = np.full((3, 4), 99.0)
    cost[1, 1], cost[2, 3] = 1.0, 2.0                          # pose 1 fits candidate 1, pose 2 fits candidate 3
    gap = np.array([0.0, 5.0, 5.0])
    total, paired = pairing.match(cost, gap, np.array([0.0, 0.0, 0.0, 0.0]))
    assert paired == {1: 1, 2: 3} and total == pytest.approx(3.0)


def test_match_keeps_the_order_even_where_crossing_over_would_fit_better():
    cost = np.full((3, 3), 99.0)
    cost[1, 2], cost[2, 1] = 1.0, 1.0                          # pose 1 fits the later moment and pose 2 the earlier one
    cost[1, 1], cost[2, 2] = 30.0, 30.0
    total, paired = pairing.match(cost, np.array([0.0, 100.0, 100.0]), np.zeros(3))
    assert paired == {1: 1, 2: 2} and total == pytest.approx(60.0)       # she cannot dance pose 2 before pose 1


def test_an_unused_pass_through_is_free_and_an_unused_stop_is_not():
    cost = np.full((2, 3), 99.0)
    cost[1, 1] = 1.0                                           # one pose, which fits the first of two candidates
    pose_gap = np.array([0.0, 50.0])
    as_pass_through, _ = pairing.match(cost, pose_gap, np.array([0.0, 0.0, 0.0]))
    as_stop, _ = pairing.match(cost, pose_gap, np.array([0.0, 0.0, compare.GAP]))
    assert as_pass_through == pytest.approx(1.0)
    assert as_stop == pytest.approx(1.0 + compare.GAP)         # the stop she made and no pose explains: an added move


def test_pass_throughs_finds_a_dip_and_ignores_a_shallow_one(dance):
    lrn = compare.Dancer(dance.reference_track().keypoints, dance.reference_track().times)
    curve = np.full(len(lrn.t), 30.0)                          # near the pose all along (under T_POSE)
    curve[100:107] = [28, 22, 15, 10, 15, 22, 28]              # comes to the pose and leaves again
    curve[112:115] = [27, 25, 27]                              # a wobble of 5 degrees: not a visit
    curve[200:207] = [50, 45, 40, 38, 40, 45, 50]              # a dip, but never within T_POSE of the pose
    found = pairing.pass_throughs(curve, lrn, expected=lrn.t[103])
    assert [round(T, 3) for T, _ in found] == [round(float(lrn.t[103]), 3)]
    assert pairing.pass_throughs(curve, lrn, expected=lrn.t[103] + 2 * pairing.REACH) == []     # too far from where the music puts it


# ---- on the dance --------------------------------------------------------------------------
def test_the_reference_against_itself_is_paired_pose_for_pose(setup):
    ref, marks, holds, _ = setup
    result = grade("paired", ref, marks, ref.keypoints, ref.times)
    rows = [row for row in result["rows"] if row["ref"] is not None]
    assert [row["label"] for row in rows] == ["correct"] * 16
    assert not [row for row in result["rows"] if row["ref"] is None]
    for row in rows:
        assert row["learner_span"][1] == pytest.approx(holds[row["ref"]], abs=0.04)      # within one frame


def test_a_pose_passed_through_without_stopping_is_found(setup):
    """The case the original loses: pose 5 is passed through, and it calls move 4 missing."""
    ref, marks, _, cases = setup
    case = cases["pose 5 passed through without stopping"]
    before = grade("living", ref, marks, case.keypoints, case.times)
    after = grade("paired", ref, marks, case.keypoints, case.times)
    assert "missing" in [row["label"] for row in before["rows"]]
    labels = [row["label"] for row in after["rows"] if row["ref"] is not None]
    assert len(labels) == 16 and "missing" not in labels and "wrong" not in labels
    assert not [row for row in after["rows"] if row["ref"] is None]                    # and nothing is reported as added


def test_the_new_pairing_leaves_learners_2_and_4_exactly_as_they_were(dance):
    """The claim in lesson 9 and the journal, kept true: where the original pairing had no pose
    to find again, the new one changes nothing. (This is also what holds "a stop is one moment"
    in place: without that rule these learners change.)

    Learner 1 was in this test until 11 Dec. Two rules of that day make the two pairings differ there, as they
    should: the original now calls move 5 missing (a pose passed without stopping, with a limb out of place),
    which is a pose for the new pairing to find again; and with that pose found, the learner's usual gap to the
    music comes out just past the 0.15 s tolerance, so the new pairing times the moves against the music."""
    for who in ("L2", "L4"):
        old, _, _ = run.grade_learner(run.grader("living"), dance, who)
        new, _, _ = run.grade_learner(run.grader("paired"), dance, who)
        told = lambda result: [(row["ref"], row["label"], row.get("learner_span")) for row in result["rows"]]
        differing = sum(a != b for a, b in zip(told(old), told(new))) + abs(len(old["rows"]) - len(new["rows"]))
        assert differing == 0, f"{who}: {differing} rows differ"       # (a count, so a failure does not print anyone's labels)


def test_the_original_is_untouched_when_no_other_pairing_is_asked_for(setup):
    ref, marks, _, cases = setup
    case = cases["pose 5 passed through without stopping"]
    base = grade("base", ref, marks, case.keypoints, case.times)
    living = grade("living", ref, marks, case.keypoints, case.times)
    assert [(r["ref"], r["label"]) for r in base["rows"]] == [(r["ref"], r["label"]) for r in living["rows"]]


# ---- videos that start in the middle of the dance (found by an independent review) ----------
def listed(result):
    return [row["ref"] for row in result["rows"] if row["ref"] is not None]


@pytest.mark.parametrize("name", ["paired", "corridor"])
def test_a_video_that_starts_after_most_of_the_dance_is_still_graded(setup, name):
    """Her first frame happens to look like a pose. That is not a moment before her dance starts."""
    ref, marks, _, _ = setup
    keep = ref.times >= 6.0
    result = grade(name, ref, marks, ref.keypoints[keep], ref.times[keep])
    assert sorted(listed(result)) == list(range(1, 17))


@pytest.mark.parametrize("name", ["paired", "corridor"])
def test_two_poses_are_never_paired_with_the_same_moment(setup, name):
    """Poses 2 and 4 look alike. With the start cut off, both used to be paired with 2.10 s:
    move 4 was listed twice and move 2 not at all."""
    ref, marks, holds, _ = setup
    keep = ref.times >= holds[3] - 0.1
    result = grade(name, ref, marks, ref.keypoints[keep], ref.times[keep])
    assert sorted(listed(result)) == list(range(1, 17))
    times = [row["learner_span"][1] for row in result["rows"] if "learner_span" in row]
    assert all(b > a for a, b in zip(times, times[1:]))


# ---- a move with an extra stop in it ---------------------------------------------------------
def test_a_pause_on_the_way_is_late_and_never_wrong(setup):
    """She freezes halfway through a move, on its path, and then finishes it. That is an extra
    stop and a late arrival. It is not a limb in the wrong place."""
    ref, marks, _, cases = setup
    pauses = [case for case in cases.values() if case.kind == "pause in the middle of a move"]
    assert len(pauses) >= 10
    for case in pauses:
        labels = {row["ref"]: row["label"] for row in grade("corridor", ref, marks, case.keypoints, case.times)["rows"] if row["ref"] is not None}
        assert not {"wrong", "missing"} & set(labels.values()), case.name
        assert labels[case.move] in ("late", "correct", "early"), case.name


def test_a_limb_that_stops_off_its_path_is_named(setup):
    """A limb swings 60 degrees out of line and back. Where she stops at the far end of the swing,
    no point of the move's path looks like her, and the limb is named."""
    ref, marks, _, cases = setup
    wrong_paths = [case for case in cases.values() if case.kind == "limb takes a wrong path" and case.size == 60]
    named = with_an_extra_stop = 0
    for case in wrong_paths:
        rows = grade("corridor", ref, marks, case.keypoints, case.times)["rows"]
        row = next(r for r in rows if r["ref"] == case.move)
        before = rows[rows.index(row) - 1] if rows.index(row) else None
        if before is not None and before["ref"] is None:       # she made an extra stop on the way to this pose
            with_an_extra_stop += 1
            limb = case.name.split(": ")[1].split(" 60 deg")[0]
            named += row["label"] == "wrong" and limb in row["limbs"]
    assert with_an_extra_stop >= 5 and named == with_an_extra_stop


# ---- moves the video does not show ----------------------------------------------------------
def test_a_move_after_the_end_of_the_video_is_not_judged(setup):
    ref, marks, holds, _ = setup
    keep = ref.times < holds[16] - 0.2                         # the video stops before the last pose
    cut = grade("corridor", ref, marks, ref.keypoints[keep], ref.times[keep])
    labels = {row["ref"]: row["label"] for row in cut["rows"] if row["ref"] is not None}
    assert labels[16] == corridor.NOT_FILMED
    assert corridor.NOT_FILMED not in [label for move, label in labels.items() if move < 16]
    whole = grade("corridor", ref, marks, ref.keypoints, ref.times)
    assert corridor.NOT_FILMED not in [row["label"] for row in whole["rows"]]


def test_without_music_nothing_is_called_not_filmed(dance):
    lrn = compare.Dancer(dance.reference_track().keypoints, dance.reference_track().times)
    assert corridor.moves_not_on_video([0.0, 1.0, 99.0], lrn, None) == {}
    assert corridor.moves_not_on_video([0.0, 1.0, 99.0], lrn, 0.0) == {2: "the video ends before this move"}


def test_a_pose_due_just_after_the_last_frame_is_still_judged(dance):
    """Someone on time is seen arriving, even if the pose is due a frame or two after the video
    ends. So a small error in lining up the music must not turn a move into "not filmed"."""
    lrn = compare.Dancer(dance.reference_track().keypoints, dance.reference_track().times)
    end = float(lrn.t[-1])
    assert corridor.moves_not_on_video([0.0, 1.0, end + 0.03], lrn, 0.0) == {}
    assert corridor.moves_not_on_video([0.0, 1.0, end + compare.T_ARRIVE + 0.03], lrn, 0.0) == {2: "the video ends before this move"}


def test_a_move_begun_before_the_video_starts_is_not_judged_and_says_so(setup):
    ref, marks, holds, _ = setup
    keep = ref.times >= holds[3] - 0.1                         # the video starts during move 3
    rows = {row["ref"]: row for row in grade("corridor", ref, marks, ref.keypoints[keep], ref.times[keep])["rows"]}
    for move in (1, 2, 3):
        assert rows[move]["label"] == corridor.NOT_FILMED
        assert rows[move]["parts"] == ["the video starts after this move begins"]
    assert rows[4]["label"] == "correct"


def test_feedback_lists_a_move_that_was_not_filmed_apart(setup):
    ref, marks, holds, _ = setup
    keep = ref.times < holds[16] - 0.2
    text = corridor.feedback_text(grade("corridor", ref, marks, ref.keypoints[keep], ref.times[keep]))
    assert "MOVES: 16 in the reference, 1 of them not on this video" in text
    assert "NOT ON THE VIDEO" in text and "move 16: the video ends before this move" in text
    fix_these = text.split("NOT ON THE VIDEO")[0]
    assert "move 16" not in fix_these                          # and not under FIX THESE, with a timing made from no footage


# ---- the beat ------------------------------------------------------------------------------
def clicks(beat, sr=22050, seconds=10):
    """A click track: a short burst of noise on every beat."""
    audio = np.zeros(int(sr * seconds))
    rng = np.random.default_rng(0)
    for start in np.arange(0.1, seconds - 0.1, beat):
        i = int(start * sr)
        audio[i:i + 400] += rng.normal(0, 1, 400)
    return audio


def test_the_beat_of_a_click_track_is_measured():
    seconds, clear = tempo.beat_seconds(clicks(0.5), 22050)    # 120 beats a minute
    assert seconds == pytest.approx(0.5, abs=0.01)
    assert 0.5 < clear <= 1.0


def test_a_beat_that_falls_between_two_points_of_the_curve_is_measured():
    seconds, _ = tempo.beat_seconds(clicks(0.47), 22050)
    assert seconds == pytest.approx(0.47, abs=0.005)


@pytest.mark.parametrize("audio", [np.zeros(5 * 22050), np.ones(5 * 22050), clicks(1.0)], ids=["silence", "a steady hum", "60 beats a minute"])
def test_where_no_beat_can_be_found_none_is_reported(audio):
    """Found by an independent review: these used to come out as a beat of 0.33 s, -1.99 s and -4.49 s."""
    assert tempo.beat_seconds(audio, 22050) == (None, 0.0)


def test_noise_never_gives_a_beat_outside_the_range():
    for seed in range(8):
        rng = np.random.default_rng(seed)
        swell = 1 + np.sin(np.linspace(0, rng.uniform(3, 40), 6 * 22050))
        seconds, clear = tempo.beat_seconds(rng.normal(0, 1, 6 * 22050) * swell, 22050)
        assert 0.0 <= clear <= 1.0
        assert seconds is None or 60 / tempo.FASTEST - 0.01 <= seconds <= 60 / tempo.SLOWEST + 0.01


def test_the_beat_of_dance1_is_the_same_from_every_recording(dance):
    tracks = [dance.reference_track()] + [dance.learner_track(who.id) for who in dance.learners]
    beats = [tempo.beat_seconds(track.audio, track.sr)[0] for track in tracks]
    assert np.median(beats) == pytest.approx(0.451, abs=0.005)           # 133 beats a minute
    assert max(beats) - min(beats) < 0.02


def test_no_sound_gives_no_beat():
    assert tempo.beat_seconds(None, 22050) == (None, 0.0)
