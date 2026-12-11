"""pairing.py: when is the learner in each of the reference's poses? Version 2.

What the original does (find_poses in compare.py)
    It finds the learner's STOPS (dips in whole-body speed) and pairs each reference pose with
    one of them, keeping the order. A pose left without a stop is "missing", unless a later
    patch-up step finds the learner passing through it.

Where that breaks
    Stops come from the speed of the whole body, so one limb out of line moves them. And a
    pose the reference itself never stops in (dance 1 has one, at 2.11 s) has no stop to be
    paired with. In both cases a pose can end up paired with the wrong moment, and every
    check that follows is then made at the wrong moment.

What changes here
    1. PASS-THROUGHS ARE CANDIDATES TOO. For every pose, the moments at which the learner comes
       closest to it and moves away again are found first. The pairing then chooses, for each
       pose, between a stop and one of these moments, in one go. A pose no longer has to be
       left out and found again afterwards.
    2. A STOP IS ONE MOMENT. A pass-through found right next to a stop, where at the stop she is
       just as much in the pose, is not offered as a moment of its own. Otherwise one stop
       could be used for two poses: once as the stop and once as the "pass-through" beside it.
    3. ONE MOMENT, ONE POSE. Two poses that look alike can both have a pass-through in the very
       same frame. That frame is offered once, to whichever of them fits best, and never to both.
    4. NOTHING BEFORE HER DANCE STARTS. A pass-through at or before her first stop is not offered.
       (The first frame of a video that starts mid-dance can look like a pose by accident.)

Everything else (the cost of a pairing, the cost of leaving something out, the preference for
on-time pairings) is the original's, so the two can be compared like for like.

Tried and dropped (10 December 2026, numbers in docs/JOURNAL.md):
  - Moving a paired pose from the stop to the nearby frame that fits it best. It changed nothing
    on the planted cases and, on real learners, moved pose times by up to 0.15 s, which is as
    much as the whole timing tolerance. The time of a pose stays the time she stops.
  - Forbidding two poses from being paired with moments less than PAUSE_MIN_GAP apart. It lost
    planted cases in which a late learner really does squeeze two poses close together.
  - The original's patch-up step (look again, afterwards, for a pose left unpaired). With
    pass-throughs offered from the start it never did anything: of 1,088 gradings (every
    planted case and every real learner, two graders), none changed without it.
  - Looking for a pass-through only within 0.5 s or 0.6 s of the music, not 1 s. No result changed.
"""
import numpy as np
from scipy.signal import find_peaks

from . import compare as original
from .compare import ANCHOR, GAP, GROUPS, P_MIN, PAUSE_MIN_GAP, T_POSE, T_START, TIE, VISIT

REACH = 1.0        # s. A pass-through is only looked for this near to where the music says the pose should be.
FAR = 180.0        # deg. Stands in for "not this pose at all".


def pass_throughs(curve, lrn, expected):
    """Moments at which the learner comes to a pose and leaves again: dips in the difference curve.

    `curve` is the pose difference to every frame. A dip counts if it is under T_POSE, at least
    VISIT degrees deeper than its surroundings, and within REACH of the expected time.
    Returns a list of (time, difference).
    """
    padded = np.r_[FAR, np.minimum(curve, FAR), FAR]           # lets a dip at the very start or end count too
    dips, _ = find_peaks(-padded, prominence=VISIT)
    dips = dips - 1
    return [(float(lrn.t[f]), float(curve[f])) for f in dips if curve[f] <= T_POSE and abs(lrn.t[f] - expected) <= REACH]


def match(pair_cost, pose_gap, candidate_gap):
    """Pair poses (rows) with candidate moments (columns), keeping the order, at the lowest total cost.

    Like the original's match_poses, except that each candidate has its own cost of being left
    out: a stop that is not used is an added move and costs GAP, a pass-through that is not
    used costs nothing. Row 0 and column 0 are not used. Returns (total cost, {pose: candidate}).
    """
    n, m = pair_cost.shape[0] - 1, pair_cost.shape[1] - 1
    D = np.zeros((n + 1, m + 1))                               # D[i, j]: cheapest way to deal with poses 1..i and candidates 1..j
    step = np.zeros((n + 1, m + 1), int)                       # 1 = paired, 2 = pose left out, 3 = candidate left out
    D[0, 1:], step[0, 1:] = np.cumsum(candidate_gap[1:]), 3
    for i in range(1, n + 1):
        D[i, 0], step[i, 0] = D[i - 1, 0] + pose_gap[i], 2
        for j in range(1, m + 1):
            options = (D[i - 1, j - 1] + pair_cost[i, j], D[i - 1, j] + pose_gap[i], D[i, j - 1] + candidate_gap[j])
            step[i, j] = int(np.argmin(options)) + 1
            D[i, j] = options[step[i, j] - 1]
    paired, i, j = {}, n, m
    while i > 0:                                               # walk back through the choices that were made
        if step[i, j] == 1:
            paired[i] = j
            i, j = i - 1, j - 1
        elif step[i, j] == 2:
            i -= 1
        else:
            j -= 1
    return float(D[n, m]), paired


def find_poses(ref, lrn, items, stops, music_offset):
    """When the learner is in each marked reference pose. Takes and returns the same things as the original's find_poses."""
    R = [ref.pose(T) for T, _, _ in items]
    n = len(items) - 1
    focus, before, last = [None], [None], 0                    # each pose is judged on what changed since the last marked pose
    for i in range(1, n + 1):
        focus.append(original.focus_of(R[last], R[i]))
        before.append(last)
        if items[i][1] is not None:
            last = i
    rough = music_offset if music_offset is not None else stops[0] - items[0][0]
    expected = [T + rough for T, _, _ in items]

    # The difference between every pose and every frame of the learner. `made` also rules out
    # frames where a limb the move is about has not made the move, as the original does for pass-throughs.
    plain, made = [None], [None]
    for i in range(1, n + 1):
        curve = original.difference_to_every_frame(R[i], lrn, *focus[i][:2])
        strict = curve
        for g in original.groups_by_movement(focus[i][2]):
            value, seen = original.progress(R[before[i]], R[i], lrn.limb_dir, lrn.trust, GROUPS[g])
            strict = np.where((seen >= 0.5) & (value < P_MIN), FAR, strict)
        plain.append(curve)
        made.append(strict)

    # Candidates: every stop of the learner (for any pose), and every pass-through (only for the
    # poses it is a pass-through of).
    visits = {}                                                # time of a pass-through -> the poses she passes through then
    for i in range(1, n + 1):
        for T, d in pass_throughs(made[i], lrn, expected[i]):
            if T < stops[0] + 0.1:
                continue                                       # before her dance starts
            # next to a stop at which she is just as much in the pose, the stop is the moment
            at_a_stop = any(abs(T - S) < PAUSE_MIN_GAP and plain[i][lrn.index(S)] <= d + VISIT for S in stops)
            if not at_a_stop:
                visits.setdefault(T, set()).add(i)
    candidates = [(T, None, j) for j, T in enumerate(stops) if j > 0]              # (time, poses it may be paired with, stop number)
    candidates += [(T, poses, None) for T, poses in visits.items()]                # None = any pose
    candidates.sort(key=lambda c: c[0])
    m = len(candidates)

    raw = np.full((n + 1, m + 1), FAR)
    allowed = np.zeros((n + 1, m + 1), bool)
    for i in range(1, n + 1):
        for j, (T, poses, _) in enumerate(candidates, start=1):
            if poses is None:
                raw[i, j], allowed[i, j] = original.pose_difference(R[i], lrn.pose(T), *focus[i][:2])[0], True
            elif i in poses:
                raw[i, j], allowed[i, j] = plain[i][lrn.index(T)], True
    cost = np.where(raw <= T_POSE, raw, T_POSE + 0.1 * (raw - T_POSE))             # past T_POSE a pose is simply wrong
    apart = np.abs(np.array([0.0] + [T for T, _, _ in candidates])[None, :] - np.array(expected)[:, None])
    on_time_and_right = (raw <= T_POSE) & (apart <= T_START)
    cost = cost + TIE * np.minimum(apart, 1.0) - ANCHOR * on_time_and_right
    cost = np.where(allowed, cost, 1e6)                                            # a pass-through is only for its own poses
    pose_gap = np.array([0.0] + [GAP if number is not None else 0.0 for _, number, _ in items[1:]])
    candidate_gap = np.array([0.0] + [GAP if poses is None else 0.0 for _, poses, _ in candidates])
    total, paired = match(cost, pose_gap, candidate_gap)

    when, diff, explained = {}, {}, set()
    for i, j in paired.items():
        T, _, stop = candidates[j - 1]
        if items[i][1] is None:
            if stop is not None:
                explained.add(stop)                            # she stopped where the reference also stops, unmarked
            continue
        k = items[i][1]
        when[k], diff[k] = T, float(raw[i, j])

    in_order = [when[k] for k in sorted(when)]
    assert all(b > a for a, b in zip(in_order, in_order[1:])), "two poses were paired with one moment, or out of order"
    return when, diff, explained, [(f, b) for f, b in zip(focus, before)], total
