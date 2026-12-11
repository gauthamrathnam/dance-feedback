"""corridor.py: is the position right? Judged limb by limb, through the whole move.

The design and the reasons are in docs/specs/2026-12-10-corridor-grading.md.

What this file changes
    The original grader (compare.py) decides "position right or wrong" from ONE number, the
    average difference over all limbs, measured ONCE, at the stop. This grader keeps everything
    else the original does (lining up the music, pairing poses with stops, missing and added
    moves, timing) and replaces only that verdict with three checks on every limb:

    A. made the move      did the limb make at least a third of the movement the reference makes?
    B. ends right         at the pose, is this limb within the margin of the reference's?
    C. stays in corridor  on the way there, is it ever outside the margin for 0.1 s or more?

    One limb failing one check makes the move's position wrong, and the feedback says which
    limb and which check. If every limb a move is about stayed where it was, the move is
    "missing": she was there, and did not do it.

    A move with an extra stop in it (a stop that is no pose of the dance) is judged from that
    stop on. Where she stops, some point of the move's path may look like her: then she paused
    on the way, and the rest of the move is judged from that point. If no point of the path
    looks like her, a limb is off its path, and it is named.

    It also adds one label the original does not have, "not filmed", for a move that falls
    after the end (or before the start) of the learner's video.

How it plugs in
    It offers the same functions as compare.py, so every tool can run it: --grader corridor.
"""
import numpy as np

from . import compare as original
from . import pairing
from .compare import *  # noqa: F401,F403   everything the tools use: Dancer, read_marks, audio_offset, feedback_text, ...
from .compare import GROUPS, LIMB_NAMES, P_MIN, T_ARRIVE

# ----------------------------------------------------------------------------
# Tolerances. PROVISIONAL: see "Tolerances" in the spec for where each will come from.
# ----------------------------------------------------------------------------
M_END = 35.0          # deg. A limb further than this from the reference's at the pose is off.
M_PATH = 35.0         # deg. The same, on the way to the pose.
SUSTAIN = 0.1         # s. A limb must be outside its corridor for this long to count (one bad frame does not).
SLACK = 2             # frames either side that the reference's limb may be compared at, to forgive a small mismatch in lining the move up
ABOUT_TURN = 45.0     # deg. A move is "about" a limb if part of it turns this far...
ABOUT_TRAVEL = 0.4    # torso lengths. ...or its hand or foot travels this far.
MIN_TRUST = 0.5       # a limb seen less clearly than this (lost, or pointing at the camera) is not judged
END_POINT = {"left arm": 9, "right arm": 10, "left leg": 15, "right leg": 16}      # wrist or ankle keypoint of each limb
NOT_FILMED = "not filmed"   # the label of a move that falls outside the learner's video


def degrees_apart(a, b):
    """Angle between two arrays of directions, in degrees."""
    return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))


def limbs_the_move_is_about(before, target):
    """The arms and legs a reference move is about: part of it turns far enough, or its hand or foot travels far enough."""
    turn = degrees_apart(before["dir"], target["dir"])
    out = []
    for group, segments in GROUPS.items():
        travel = float(np.linalg.norm(target["xy"][END_POINT[group]] - before["xy"][END_POINT[group]]))
        if turn[segments].max() >= ABOUT_TURN or travel >= ABOUT_TRAVEL:
            out.append(group)
    return out


def share_of_move_made(ref_before, ref_target, lrn_before, lrn_target, segments):
    """Check A. How much of the reference's movement of some limb segments the learner made (0 = none, 1 = all).

    The learner's movement is measured from the learner's OWN starting pose, so a personal
    style that is the same before and after does not count. Returns (share, how well it was seen).
    """
    asked = (ref_target["dir"] - ref_before["dir"])[segments]
    done = (lrn_target["dir"] - lrn_before["dir"])[segments]
    seen = np.min([p["trust"][segments] for p in (ref_before, ref_target, lrn_before, lrn_target)], axis=0)
    share = (seen * (done * asked).sum(-1)).sum() / max((seen * (asked * asked).sum(-1)).sum(), 1e-9)
    return float(share), float(seen.mean())


def line_up(ref, lrn, ref_span, lrn_span):
    """For every frame of the learner's move, the reference frame at the same point of the move.

    The two versions are lined up at five moments: old pose, start (20% of the way), halfway,
    arrival (80%), new pose. So a learner who waits and then does the move properly is compared
    shape for shape, and the waiting is left to the timing check.
    It is the LEARNER's frames that are gone through, every one of them, because it is her path
    that is being judged. (Going through the reference's frames can skip some of hers, when
    her version of the move takes longer.)
    Returns (learner frame numbers, reference frame numbers).
    """
    (T0, T1), (S0, S1) = ref_span, lrn_span
    ref_moments = np.maximum.accumulate([T0, *original.move_times(ref, T0, T1), T1])
    lrn_moments = np.maximum.accumulate([S0, *original.move_times(lrn, S0, S1), S1])
    frames = np.where((lrn.t >= S0 - 1e-6) & (lrn.t <= S1 + 1e-6))[0]
    same_point = np.interp(lrn.t[frames], lrn_moments, ref_moments)
    return frames, np.abs(ref.t[None, :] - same_point[:, None]).argmin(1)


def worst_time_outside(ref, lrn, ref_span, lrn_span):
    """Check C. For each limb segment, how far outside the reference's path it gets on the way, in degrees.

    Returns (largest difference that lasts SUSTAIN seconds, share of the move in which the limb could be judged).
    """
    frames, partner = line_up(ref, lrn, ref_span, lrn_span)
    if len(frames) == 0:
        return np.zeros(8), np.zeros(8)
    off = np.full((len(frames), 8), np.inf)
    for shift in range(-SLACK, SLACK + 1):                     # the reference a frame or two either side also counts
        near = np.clip(partner + shift, 0, len(ref.t) - 1)
        off = np.minimum(off, degrees_apart(lrn.limb_dir[frames], ref.limb_dir[near]))
    judged = np.minimum(ref.trust[partner], lrn.trust[frames]) >= MIN_TRUST
    off = np.where(judged, off, 0.0)                           # a limb that cannot be judged cannot be called off
    n = min(len(frames), max(1, int(round(SUSTAIN / np.median(np.diff(lrn.t))))))
    lasting = np.min([off[i:len(off) - n + 1 + i] for i in range(n)], axis=0)     # smallest value in every run of n frames
    return lasting.max(0), judged.mean(0)


def check_position(ref, lrn, ref_span, lrn_span, whole_move=True):
    """All three checks for one move. Returns (list of (limb group, what is wrong), the numbers behind it).

    With whole_move=False only the end pose is checked (B). That is used when the learner's
    previous pose was not found, so there is no known moment at which this move began.
    """
    rb, rt, lb, lt = ref.pose(ref_span[0]), ref.pose(ref_span[1]), lrn.pose(lrn_span[0]), lrn.pose(lrn_span[1])
    about = limbs_the_move_is_about(rb, rt)
    faults, made = [], {}
    for group in about if whole_move else []:                  # A. made the move
        share, seen = share_of_move_made(rb, rt, lb, lt, GROUPS[group])
        made[group] = round(share, 2)
        if seen >= MIN_TRUST and share < P_MIN:
            # did it stay where it was, or go somewhere else? Still = it turned less than a third as far as the reference's
            asked = degrees_apart(rb["dir"], rt["dir"])[GROUPS[group]].max()
            turned = degrees_apart(lb["dir"], lt["dir"])[GROUPS[group]].max()
            faults.append((group, f"{group} did not move" if turned < P_MIN * asked else f"{group} did not make the move"))
    end_off = degrees_apart(rt["dir"], lt["dir"])              # B. ends in the right place
    end_judged = np.minimum(rt["trust"], lt["trust"]) >= MIN_TRUST
    path_off, path_judged = worst_time_outside(ref, lrn, ref_span, lrn_span) if whole_move else (np.zeros(8), np.zeros(8))   # C. stays in the corridor
    for group, segments in GROUPS.items():
        if any(g == group for g, _ in faults):
            continue                                           # already reported as not having made the move
        at_pose = [q for q in segments if end_judged[q] and end_off[q] > M_END]
        on_way = [q for q in segments if path_judged[q] >= 0.5 and path_off[q] > M_PATH]
        if at_pose:
            q = max(at_pose, key=lambda q: end_off[q])
            faults.append((group, f"{LIMB_NAMES[q]} {end_off[q]:.0f} deg off at the pose"))
        elif on_way:
            q = max(on_way, key=lambda q: path_off[q])
            faults.append((group, f"{LIMB_NAMES[q]} {path_off[q]:.0f} deg off its path on the way"))
    numbers = {"about": about, "made": made, "end_off": [round(float(x), 1) for x in end_off],
               "path_off": [round(float(x), 1) for x in path_off],
               "whole_move": whole_move,
               "not_judged": [LIMB_NAMES[q] for q in range(8) if not end_judged[q] or (whole_move and path_judged[q] < 0.5)]}
    return faults, numbers


def where_on_the_way(ref, lrn, ref_span, S):
    """She stopped at time S, part of the way through a move. Where on the reference's path is that?

    Returns (the time in the reference's move at which the reference looks most like her,
    how far each limb segment is from the reference's at that time, in degrees).
    """
    frames = np.where((ref.t >= ref_span[0] - 1e-6) & (ref.t <= ref_span[1] + 1e-6))[0]
    f = lrn.index(S)
    off = degrees_apart(ref.limb_dir[frames], lrn.limb_dir[f][None])
    off = np.where(np.minimum(ref.trust[frames], lrn.trust[f][None]) >= MIN_TRUST, off, 0.0)     # a limb that cannot be judged cannot be called off
    best = int(off.max(1).argmin())                            # the frame at which her worst limb is least far off
    return float(ref.t[frames[best]]), off[best]


def check_move(ref, lrn, row, pose_time):
    """The checks for one move the learner danced. Returns the same as check_position."""
    k, began = row["ref"], row["learner_span"][0]
    if k > 1 and k - 1 not in pose_time:
        # her previous pose was not found, so there is no known moment at which this move began
        return check_position(ref, lrn, row["ref_span"], row["learner_span"], whole_move=False)
    if k == 1 or abs(pose_time[k - 1] - began) < 1e-6:
        return check_position(ref, lrn, row["ref_span"], row["learner_span"])        # straight from her previous pose
    # She made an extra stop on the way (it is reported on its own line). Is she on the move's path there?
    T, off = where_on_the_way(ref, lrn, row["ref_span"], began)
    if off.max() <= M_PATH:
        return check_position(ref, lrn, [T, row["ref_span"][1]], row["learner_span"])     # a pause: judge the rest of the move
    q = int(off.argmax())
    group = next(g for g, segments in GROUPS.items() if q in segments)
    faults, numbers = check_position(ref, lrn, row["ref_span"], row["learner_span"], whole_move=False)
    return [f for f in faults if f[0] != group] + [(group, f"{LIMB_NAMES[q]} {off[q]:.0f} deg off its path on the way")], numbers


def moves_not_on_video(ref_holds, lrn, music_offset):
    """The reference moves that the learner's video does not show, going by the music.

    Move k runs from pose k-1 to pose k. If the music says pose k falls after the video's last
    frame, or the move begins before its first, the move was not filmed, and whatever the last
    few frames happen to look like is not a judgment of it. Without music, nothing can be said.

    A pose due less than T_ARRIVE after the last frame still counts as filmed: someone on time
    is seen arriving there. (It also keeps a small error in lining the music up from deciding.)
    Returns {move number: why}.
    """
    out = {}
    if music_offset is None:
        return out
    for k in range(1, len(ref_holds)):
        if ref_holds[k - 1] + music_offset < lrn.t[0]:
            out[k] = "the video starts after this move begins"
        elif ref_holds[k] + music_offset > lrn.t[-1] + T_ARRIVE:
            out[k] = "the video ends before this move"
    return out


def feedback_text(result):
    """The original's feedback text, with the moves the video does not show listed apart.

    They are not under FIX THESE: there is nothing to fix in a move nobody filmed.
    """
    unseen = [row for row in result["rows"] if row["label"] == NOT_FILMED]
    if not unseen:
        return original.feedback_text(result)
    judged = [row for row in result["rows"] if row["label"] != NOT_FILMED]
    moves = sum(row["ref"] is not None for row in result["rows"])
    text = original.feedback_text({**result, "rows": judged})
    text = text.replace(f"MOVES: {moves - len(unseen)} in the reference", f"MOVES: {moves} in the reference, {len(unseen)} of them not on this video", 1)
    return text + "\n\nNOT ON THE VIDEO (not judged)\n" + "\n".join(f"  move {row['ref']}: {row['parts'][0]}" for row in unseen)


def compare(ref, lrn, marks, music_offset, find=pairing.find_poses):
    """Grade a learner. The same result as the original grader's, with the position verdict replaced.

    `find` is the step that pairs the reference's poses with moments in the learner's video:
    pairing.find_poses (version 2) unless told otherwise. None means the original's.
    """
    result = original.compare(ref, lrn, marks, music_offset, find=find)
    pose_time = {row["ref"]: row["learner_span"][1] for row in result["rows"] if row["ref"] is not None and row["label"] != "missing"}
    for row in result["rows"]:
        if row["ref"] is None or row["label"] == "missing":
            continue                                           # added and missing moves are decided by the pairing, as before
        faults, numbers = check_move(ref, lrn, row, pose_time)
        row["checks"] = numbers
        still = {g for g, what in faults if what.endswith("did not move")}
        if numbers["about"] and still == set(numbers["about"]):
            # every limb the move is about stayed where it was: she was standing there, she did not do the move
            row.update(label="missing", limbs=sorted(still), parts=row["watch"])
        elif faults:
            row.update(label="wrong", limbs=[g for g, _ in faults], parts=[what for _, what in faults])
        else:
            timing = row.get("timing", "")
            row.update(label="late" if "late" in timing else "early" if "early" in timing else "correct", parts=row["watch"])
    unseen = moves_not_on_video(result["ref_holds"], lrn, music_offset)
    for row in result["rows"]:                                 # a move the video does not show is not judged at all
        if row["ref"] in unseen:
            row.update(label=NOT_FILMED, parts=[unseen[row["ref"]]], said_before=row["label"])
    result["grader"] = "corridor"
    return result
