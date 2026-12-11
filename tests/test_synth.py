"""Do the planted changes do exactly what their names say?

The stress scorecard is only worth something if "left arm 60 degrees off at the end pose"
really is that. These tests measure each generator on the real reference dance.
"""
import numpy as np
import pytest

from helpers import load_dance, run
from dancefb import stress, synth


@pytest.fixture(scope="module")
def ref():
    dc = run.load_baseline()
    dance = load_dance("dance1")
    track = dance.reference_track()
    holds = stress.reference_holds(dc, track, dc.read_marks(dance.marks_path()))
    return track.keypoints, track.times, holds, track.width


def direction(K, i, a, b):
    """Angle (degrees) of the bone from joint a to joint b in frame i."""
    v = K[i, b, :2] - K[i, a, :2]
    return np.degrees(np.arctan2(v[1], v[0]))


def turned(K_new, K_old, i, a, b):
    """How far the bone a-b has turned between two versions of frame i (0 to 180 degrees)."""
    d = abs(direction(K_new, i, a, b) - direction(K_old, i, a, b)) % 360
    return min(d, 360 - d)


def bone_lengths(K):
    bones = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16)]
    return np.array([np.linalg.norm(K[:, b, :2] - K[:, a, :2], axis=1) for a, b in bones])


def relative_to_hips(K, i):
    return K[i, :, :2] - synth.hips(K[i])


def test_there_are_sixteen_moves(ref):
    K, t, holds, width = ref
    assert len(holds) == 17


def test_limb_off_at_end_is_off_by_what_it_says(ref):
    K, t, holds, width = ref
    move, i = 7, synth.frame_at(t, holds[7])
    out, _ = synth.limb_off_at_end(K, t, holds, move, "left leg", 60)
    assert turned(out, K, i, 11, 13) == pytest.approx(60, abs=1)       # thigh
    assert turned(out, K, i, 13, 15) == pytest.approx(60, abs=1)       # shin
    assert np.allclose(bone_lengths(out), bone_lengths(K))             # the leg keeps its length
    before = synth.frame_at(t, holds[move - 1])
    assert np.allclose(out[:before + 1], K[:before + 1])               # nothing changes before the move
    other = [j for j in range(17) if j not in (13, 15)]
    assert np.allclose(out[:, other], K[:, other])                     # nothing else moves


def test_limb_wrong_path_is_right_at_both_ends(ref):
    K, t, holds, width = ref
    move = 7
    a, b = synth.frame_at(t, holds[move - 1]), synth.frame_at(t, holds[move])
    out, _ = synth.limb_off_mid_move(K, t, holds, move, "left leg", 60)
    assert np.allclose(out[a], K[a]) and np.allclose(out[b], K[b])
    worst = max(turned(out, K, i, 11, 13) for i in range(a, b + 1))
    assert 50 <= worst <= 60.5                                         # a frame may not land exactly on the halfway point


def test_late_moves_arrive_late_by_the_delay(ref):
    K, t, holds, width = ref
    out, _ = synth.late(K, t, holds, 5, 7, 0.2)
    for move in (5, 6, 7):
        there = synth.frame_at(t, holds[move] + 0.2)
        assert np.abs(out[there, :, :2] - K[synth.frame_at(t, holds[move]), :, :2]).max() < 12      # pixels
    start = synth.frame_at(t, holds[4])
    assert np.allclose(out[:start], K[:start])                         # on time before the late moves
    caught_up = synth.frame_at(t, holds[8]) + 1
    assert np.allclose(out[caught_up:], K[caught_up:])                 # and again one move after them


def test_early_moves_arrive_early_by_the_advance(ref):
    K, t, holds, width = ref
    out, _ = synth.early(K, t, holds, 2, 4, 0.2)
    for move in (2, 3):
        there = synth.frame_at(t, holds[move] - 0.2)
        assert np.abs(out[there, :, :2] - K[synth.frame_at(t, holds[move]), :, :2]).max() < 12
    done = synth.frame_at(t, holds[4]) + 1
    assert np.allclose(out[done:], K[done:])


def test_skipped_move_keeps_the_old_pose(ref):
    K, t, holds, width = ref
    move = 7
    a, b = synth.frame_at(t, holds[move - 1]), synth.frame_at(t, holds[move])
    out, _ = synth.skipped(K, t, holds, move)
    assert np.allclose(relative_to_hips(out, b), relative_to_hips(K, a), atol=1e-6)
    after = synth.frame_at(t, holds[move + 1]) + 1
    assert np.allclose(out[after:], K[after:])                         # back with the dance one move later


def test_frozen_limb_stays_where_it_was(ref):
    K, t, holds, width = ref
    move = 7
    a, b = synth.frame_at(t, holds[move - 1]), synth.frame_at(t, holds[move])
    out, _ = synth.limb_short(K, t, holds, move, "left leg", 0.0)
    assert np.allclose(relative_to_hips(out, b)[[13, 15]], relative_to_hips(K, a)[[13, 15]], atol=1e-6)
    assert np.allclose(out[b, [5, 6, 7, 8, 9, 10]], K[b, [5, 6, 7, 8, 9, 10]])   # the arms still do the move


def test_repeat_makes_the_dance_longer(ref):
    K, t, holds, width = ref
    out, t2, extra = synth.repeated(K, t, holds, 3, 4)
    assert extra == pytest.approx(holds[4] - holds[2])
    assert t2[-1] == pytest.approx(t[-1] + extra, abs=2 / synth.FPS)
    assert len(out) == len(t2)


def test_harmless_changes_keep_the_dancing(ref):
    K, t, holds, width = ref
    assert np.allclose(synth.mirror_image(synth.mirror_image(K, width), width), K)       # mirrored twice is the original
    build = synth.reproportioned(K, arm=1.2, leg=0.88, torso=1.1, shoulders=1.25)
    for a, b in ((5, 7), (7, 9), (11, 13), (13, 15), (12, 14), (14, 16)):
        assert max(turned(build, K, i, a, b) for i in range(0, len(K), 10)) < 1e-6        # every bone points the same way
    assert np.allclose(bone_lengths(build)[0], 1.2 * bone_lengths(K)[0])                  # and has the length asked for
    small = synth.resized(K, 0.6, 150, 200)
    i = 100
    assert np.allclose(relative_to_hips(small, i) / synth.torso_length(small), relative_to_hips(K, i) / synth.torso_length(K))


def test_cases_are_the_same_every_time(ref):
    K, t, holds, width = ref
    first, second = synth.build_cases(K, t, holds, width), synth.build_cases(K, t, holds, width)
    assert [c.name for c in first] == [c.name for c in second]
    assert all(np.array_equal(a.keypoints, b.keypoints) for a, b in zip(first, second))
    assert len({c.name for c in first}) == len(first)                  # every case has its own name


def said(labels, added=0, added_in=(), moves=5, twice=()):
    """A grader's verdict on a five-move dance, as stress.verdict would hand it to stress.check."""
    return {"labels": labels, "added": added, "added_in": set(added_in), "moves": moves, "twice": list(twice)}


def test_check_reads_a_verdict_correctly():
    case = synth.Case("x", "k", "mistake", None, None, synth.Expect(must={3: {"wrong"}}, may={4}, never={"missing"}))
    fine = {m: "correct" for m in range(1, 6)}
    assert stress.check(case, said({**fine, 3: "wrong"})) == []
    assert stress.check(case, said({**fine, 3: "wrong", 4: "late"})) == []               # spill into move 4 is allowed
    assert len(stress.check(case, said(fine))) == 1                                       # missed it
    assert len(stress.check(case, said({**fine, 3: "wrong", 4: "missing"}))) == 1         # but not as "missing"
    assert len(stress.check(case, said({**fine, 3: "wrong", 5: "late"}))) == 1            # false alarm elsewhere
    assert len(stress.check(case, said({**fine, 3: "wrong"}, added=1))) == 1              # invented a move


def test_a_move_the_grader_does_not_list_fails_the_case():
    """Found by an independent review: the scoring only looked at the moves a grader listed, so
    a grader that listed nothing passed nearly every case."""
    mistake = synth.Case("x", "k", "mistake", None, None, synth.Expect(must={3: {"wrong"}}))
    harmless = synth.Case("y", "k", "harmless", None, None, synth.Expect())
    without_3 = {m: "correct" for m in (1, 2, 4, 5)}
    assert len(stress.check(mistake, said(without_3))) == 1
    assert len(stress.check(harmless, said(without_3))) == 1
    assert len(stress.check(harmless, said({}))) == 5
    assert len(stress.check(harmless, said({m: "correct" for m in range(1, 6)}, twice=[4]))) == 1     # and none twice


def test_a_grader_that_says_nothing_passes_no_case(ref):
    K, t, holds, width = ref
    nothing = said({}, moves=len(holds) - 1)
    scored = [c for c in synth.build_cases(K, t, holds, width) if c.group != "open"]
    assert scored and all(stress.check(c, nothing) for c in scored)


def test_an_added_move_counts_for_a_wrong_path_only_inside_that_move():
    fine = {m: "correct" for m in range(1, 6)}
    lenient = synth.Case("x", "k", "mistake", None, None, synth.Expect(must={3: {"wrong"}}, or_added={3}, added=(0, 1)))
    strict = synth.Case("x", "k", "mistake", None, None, synth.Expect(must={3: {"wrong"}}, added=(0, 1)))
    assert stress.check(lenient, said(fine, added=1, added_in={3})) == []
    assert stress.check(lenient, said(fine, added=1, added_in={4})) != []                 # an added move somewhere else is not a catch
    assert stress.check(lenient, said(fine)) != []
    assert stress.check(strict, said(fine, added=1, added_in={3})) != []
    assert stress.noticed(synth.Case("x", "k", "mistake", None, None, lenient.expect, target={3: {"wrong"}}), said(fine, added=1, added_in={3})) == (1, 1)
    assert stress.noticed(synth.Case("x", "k", "mistake", None, None, lenient.expect, target={3: {"wrong"}}), said(fine, added=1, added_in={4})) == (0, 1)


def test_verdict_puts_an_added_move_in_the_move_danced_next():
    def result(*moves):
        """One row per entry: a move number, None for an added move, or (number, label)."""
        rows = []
        for move in moves:
            number, label = move if isinstance(move, tuple) else (move, "correct")
            rows.append({"ref": number, "label": "wrong" if number is None else label})
        return {"rows": rows, "ref_holds": [0.0] * 6}

    assert stress.verdict(result(1, None, 2, 3, 4, 5))["added_in"] == {2}
    assert stress.verdict(result(1, None, None, 2, 3, 4, 5))["added_in"] == {2}          # two in a row belong to one move
    assert stress.verdict(result(1, None, (2, "missing"), 3, 4, 5))["added_in"] == {3}   # a move she did not dance cannot hold it
    assert stress.verdict(result(1, 2, 3, 4, 5, None))["added_in"] == set()              # after the last move: in none
    v = stress.verdict(result(1, 2, 4, 4, 5))
    assert v["moves"] == 5 and v["twice"] == [4] and 3 not in v["labels"]


def test_other_side_is_only_called_a_mistake_where_it_can_be_seen(ref):
    """Swapping two legs that are doing the same thing changes nothing. A flag is demanded only on a pose the swap changes by 60 degrees or more."""
    K, t, holds, width = ref
    cases = [c for c in synth.build_cases(K, t, holds, width) if c.kind == "other side"]
    assert cases and {c.group for c in cases} <= {"mistake", "open"}
    bones = {"arm": ((5, 7), (7, 9), (6, 8), (8, 10)), "leg": ((11, 13), (13, 15), (12, 14), (14, 16))}
    pairs = {"arm": ((5, 6), (7, 8), (9, 10)), "leg": ((11, 12), (13, 14), (15, 16))}
    for case in cases:
        part = case.name.rsplit(" ", 1)[1]
        # measured here with this file's own ruler (turned, above), not with the one build_cases uses
        changed = {m: max(turned(case.keypoints, K, synth.frame_at(t, holds[m]), a, b) for a, b in bones[part]) for m in (case.move, case.move + 1)}
        if case.group == "mistake":
            assert set(case.expect.must) == {m for m, size in changed.items() if size >= synth.SURELY_WRONG_DEGREES}
        else:
            assert max(changed.values()) < synth.SURELY_WRONG_DEGREES
        for m in (case.move, case.move + 1):                   # at both poses the swap is complete, not on its way in or out
            i = synth.frame_at(t, holds[m])
            centre = (K[i, pairs[part][0][0], 0] + K[i, pairs[part][0][1], 0]) / 2
            for left, right in pairs[part]:
                assert case.keypoints[i, left, 0] == pytest.approx(2 * centre - K[i, right, 0], abs=1e-6)
                assert case.keypoints[i, left, 1] == pytest.approx(K[i, right, 1], abs=1e-6)


def test_a_pause_halfway_stands_still_and_is_back_on_time(ref):
    K, t, holds, width = ref
    move, seconds = 8, 0.30
    paused, _ = synth.paused(K, t, holds, move, seconds)
    mid = (holds[move - 1] + holds[move]) / 2
    during = np.where((t >= mid) & (t < mid + seconds - 0.04))[0]
    assert np.abs(paused[during, :, :2] - paused[during[0], :, :2]).max() < 1e-6          # nothing moves during the pause
    before, after = synth.frame_at(t, holds[move - 1]), synth.frame_at(t, holds[move + 1])
    assert np.allclose(paused[:before + 1], K[:before + 1]) and np.allclose(paused[after:], K[after:])


def test_degrees_changed_measures_a_planted_turn(ref):
    K, t, holds, width = ref
    i = synth.frame_at(t, holds[3])
    turned_by = np.zeros(len(t))
    turned_by[i] = np.radians(50)
    assert synth.degrees_changed(K, synth.rotate_limb(K, "left leg", turned_by), i, "leg") == pytest.approx(50, abs=0.5)
    assert synth.degrees_changed(K, K, i, "leg") == pytest.approx(0, abs=1e-3)
