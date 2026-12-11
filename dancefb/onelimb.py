"""onelimb.py: the original grader, plus one question: is any single limb far off at the pose?

Why it exists
    The original grader (compare.py) decides "position right or wrong" from ONE number: the
    average difference over the limbs a move is about. One limb that is badly off can hide in
    that average. On 10 December 2026 the choreographer danced the routine with his right hand
    off his hip for five moves in a row; the forearm was 57 degrees off, the average was 20, the
    limit is 35, and every one of those moves was called correct.
    (data/labels/dance1_new_clips_review_2026-12-10.md, and lesson 11.)

What this file changes
    Nothing about how the original lines up the music, pairs poses with stops, finds missing and
    added moves, or judges timing. After the original has graded, each paired move gets one more
    look: at the pose, is any one limb more than ONE_LIMB degrees from the reference's? If so the
    move is "wrong" and the limb is named.

    Three details:

    0. A move just before one that was not found is left as the original graded it: the stop it
       was paired with may really belong to the move that went missing.

    1. A mistake is reported where it starts. If a limb is off, stays off, and the dance does not
       ask that limb to go anywhere in the next move, the next move is not called wrong again:
       it is the same mistake, and it is noted on the row as "carried".

    2. "Can this limb be seen well enough to judge?" is measured during the dance only. The
       original asks how long the limb looks compared with its usual length over the WHOLE video.
       A dancer who walks up to the phone before or after dancing looks huge in those frames, the
       "usual" length is inflated, and during the dance the limb then looks short, as if it were
       pointing at the camera, and is not judged. Here the usual length comes from the frames
       between the first and the last pose.

How it plugs in
    It offers the same functions as compare.py, so every tool can run it: --grader onelimb.
"""
import numpy as np

from . import compare as original
from .compare import *  # noqa: F401,F403   everything the tools use: Dancer, read_marks, audio_offset, feedback_text, ...
from .compare import GROUPS, LIMBS, LIMB_NAMES

STRAIGHT = 165.0      # deg. An elbow or knee opened at least this far counts as straight (180 is a perfectly straight arm or leg).
BENT = 24.0           # deg. Where the reference's joint is straight, hers bent this much more makes the move wrong. Where 24 comes from: docs/JOURNAL.md, 11 December 2026 (15 was tried and taken back).
SETTLES = 0.30        # s. A bent joint that is straight again within this long was still arriving when the move ended: said as timing, not as a bent limb.
JOINTS = {"left elbow": (5, 7, 9, 0, 1), "right elbow": (6, 8, 10, 2, 3),      # name: the three keypoints, then the two limbs that meet there
          "left knee": (11, 13, 15, 4, 5), "right knee": (12, 14, 16, 6, 7)}
ONE_LIMB = 50.0       # deg. One limb further than this from the reference's at the pose makes the move wrong. Where 50 comes from: lesson 11.
SAME_PLACE = 25.0     # deg. If the reference's limb turns less than this in a move, the dance is not asking it to go anywhere new.
MIN_TRUST = 0.8       # a limb is judged only if it looks at least 0.4 of its usual length (trust 0.8) in both videos. Stricter than
                      # the original's 0.5: one limb decides the verdict here, so a limb pointing at the camera must not be believed.


def degrees_apart(a, b):
    """The angle between two sets of limb directions, limb by limb, in degrees."""
    return np.degrees(np.arccos(np.clip((a * b).sum(1), -1, 1)))


def seen_clearly(d, start, end):
    """How far each limb can be trusted in every frame (0 to 1), judged against its length DURING the dance.

    The same idea as Dancer.trust: a limb that looks shorter than half its usual length is
    pointing towards the camera, and its direction on screen means little. The one difference
    is which frames "usual" is taken from: only those between `start` and `end`.
    """
    length = np.stack([np.linalg.norm(d.P[:, b] - d.P[:, a], axis=1) for a, b in LIMBS.values()], 1)
    seen = np.stack([d.seen[:, a] & d.seen[:, b] for a, b in LIMBS.values()], 1)
    dancing = (d.t >= start) & (d.t <= end)
    usual = np.percentile(length[dancing] if dancing.sum() >= 10 else length, 90, axis=0)
    return np.clip(length / (0.5 * usual), 0, 1) * seen


def opening(xy, a, b, c):
    """The angle at keypoint b between the limbs to a and to c, in degrees: 180 is straight, 90 is a right angle."""
    u, v = xy[a] - xy[b], xy[c] - xy[b]
    return float(np.degrees(np.arccos(np.clip((u * v).sum() / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1))))


def trust_at(d, trust, T):
    """The trust in each limb at time T: the lowest of the three frames the pose is averaged over."""
    i = d.index(T)
    return trust[max(0, i - 1):i + 2].min(0)


def compare(ref, lrn, marks, music_offset, find=None):
    """Grade a learner: the original's result, with a move made "wrong" where one limb is far off at the pose."""
    result = original.compare(ref, lrn, marks, music_offset, find=find)
    paired = sorted((row for row in result["rows"] if row["ref"] is not None and row["label"] != "missing"), key=lambda row: row["ref"])
    if not paired:
        result["grader"] = "onelimb"
        return result
    holds = result["ref_holds"]
    ref_trust = seen_clearly(ref, holds[0], holds[-1])
    lrn_trust = seen_clearly(lrn, min(row["learner_span"][0] for row in paired), max(row["learner_span"][1] for row in paired))
    not_found = {row["ref"] for row in result["rows"] if row["label"] == "missing"}
    bent_before = {}                                           # move number -> joints that were bent at that move's pose where the reference's are straight
    off_before = {}                                            # move number -> limbs that were far off at that move's pose
    for row in paired:
        before, target = ref.pose(row["ref_span"][0]), ref.pose(row["ref_span"][1])
        hers = lrn.pose(row["learner_span"][1])
        off = degrees_apart(target["dir"], hers["dir"])
        judged = np.minimum(trust_at(ref, ref_trust, row["ref_span"][1]), trust_at(lrn, lrn_trust, row["learner_span"][1])) >= MIN_TRUST
        far = [q for q in range(8) if judged[q] and off[q] > ONE_LIMB]
        asked_to_move = degrees_apart(before["dir"], target["dir"]) >= SAME_PLACE
        # A held mistake (the hand that should stay on the hip) is flagged once, where it starts, and then stays noted for as
        # long as the hold lasts: while the reference keeps that limb still and hers has not come back to within SAME_PLACE of it.
        carried = [q for q in range(8) if judged[q] and off[q] > SAME_PLACE and q in off_before.get(row["ref"] - 1, []) and not asked_to_move[q]]
        new = [q for q in far if q not in carried]
        off_before[row["ref"]] = sorted(set(far) | set(carried))
        # A straight arm or leg has one right answer, so it is held to a tighter limit than a limb's direction:
        # where the reference's elbow or knee is straight, hers may not be bent much more.
        bent = {}
        for joint, (a, b, c, q1, q2) in JOINTS.items():
            straight = opening(target["xy"], a, b, c)
            if straight >= STRAIGHT and judged[q1] and judged[q2] and straight - opening(hers["xy"], a, b, c) >= BENT:
                bent[joint] = straight - opening(hers["xy"], a, b, c)
        settles = {}                                           # joint -> seconds after the move's end at which it is straight again
        for joint in bent:
            a, b, c = JOINTS[joint][:3]
            for T in lrn.t[(lrn.t > row["learner_span"][1]) & (lrn.t <= row["learner_span"][1] + SETTLES)]:
                if opening(target["xy"], a, b, c) - opening(lrn.pose(float(T))["xy"], a, b, c) < BENT / 2:
                    settles[joint] = float(T) - row["learner_span"][1]
                    break
        bent_new = [j for j in bent if not (j in bent_before.get(row["ref"] - 1, []) and not asked_to_move[JOINTS[j][3]] and not asked_to_move[JOINTS[j][4]])]
        bent_before[row["ref"]] = list(bent)
        row["one_limb"] = {"off": [round(float(x), 1) for x in off],
                           "not_judged": [LIMB_NAMES[q] for q in range(8) if not judged[q]],
                           "new": [LIMB_NAMES[q] for q in new], "carried": [LIMB_NAMES[q] for q in carried],
                           "bent": {j: round(v, 1) for j, v in bent.items()}, "bent_new": bent_new,
                           "settles": {j: round(v, 2) for j, v in settles.items()}}
        if row["ref"] + 1 in not_found:
            # the next move was not found, so the stop this move was paired with may really be that move's: not safe to judge one limb on
            row["one_limb"]["skipped"] = "next move not found"
            off_before[row["ref"]], bent_before[row["ref"]] = [], []
            continue
        if (new or bent_new) and row["label"] != "wrong":
            new.sort(key=lambda q: -off[q])
            touched = set(new) | {q for j in bent_new for q in JOINTS[j][3:]}
            row.update(label="wrong", limbs=sorted({g for g, limbs in GROUPS.items() for q in touched if q in limbs}),
                       parts=[f"{LIMB_NAMES[q]} {off[q]:.0f} deg off at the pose" for q in new] +
                             [f"{j} still settling when the move ends (bent {bent[j]:.0f} deg, straight {settles[j]:.1f} s later)" if j in settles
                              else f"{j} bent {bent[j]:.0f} deg where the reference's is straight" for j in bent_new])
    result["grader"] = "onelimb"
    return result
