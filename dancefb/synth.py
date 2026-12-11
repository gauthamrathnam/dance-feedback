"""synth.py: fake learners with one known change, built from any reference dance.

Why this exists
    To know whether a grader works we need cases where the right answer is known. Real
    learners need a human to judge them. Planted cases do not: take the reference's own
    keypoints, change one thing on purpose (delay three moves, freeze an arm, turn a limb
    60 degrees), and the right answer is known by construction.

    Nothing here is specific to one dance. Give it any reference and its move boundaries
    and it builds the same catalogue of cases, so "does the grader generalise?" becomes a
    number that can be compared between dances and between graders.

Three kinds of case
    mistake   a change a choreographer would call a mistake. The grader must flag it.
    harmless  a change that is not a mistake (a smaller dancer, shaky keypoints, longer
              arms, a mirror image). The grader must stay quiet.
    open      a change where the right answer is the choreographer's decision and has not
              been made yet. Reported, never scored.

What it cannot tell us
    The fake learners have the reference dancer's body, rhythm and style. Passing these
    cases shows the grader's logic is sound. It does not show a different person is judged
    the way the choreographer would judge them. Only human labels can show that.

Keypoint numbering (COCO, as ViTPose reports it)
    5/6 shoulders, 7/8 elbows, 9/10 wrists, 11/12 hips, 13/14 knees, 15/16 ankles (left/right)
"""
from dataclasses import dataclass, field

import numpy as np

FPS = 30.0
SWAP_KEYPOINTS = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]

# For each limb: the joint it hangs from, the joints that move with it, and its end point (hand or foot).
LIMBS = {"left arm": dict(pivot=5, moved=[7, 9], end=9), "right arm": dict(pivot=6, moved=[8, 10], end=10),
         "left leg": dict(pivot=11, moved=[13, 15], end=15), "right leg": dict(pivot=12, moved=[14, 16], end=16)}
ANY_FLAG = frozenset({"late", "early", "wrong", "missing"})


# ----------------------------------------------------------------------------
# What a case is, and what answer it should get
# ----------------------------------------------------------------------------
@dataclass
class Expect:
    """The right answer for a case.

    must   {move number: labels that count as right}. These moves must be flagged.
    or_added  moves from `must` for which a move "not in the reference", reported while that
           move is being danced, counts as well. The choreographer's rule is that an added move
           is wrong, so "she did something extra here" is a correct way of flagging a limb that
           swings out of line and back.
    may    moves whose label is not checked, because the planted change unavoidably spills
           into them (a dancer who was late has to hurry through the next move).
    never  labels that even a `may` move must not get.
    added  (fewest, most) moves the grader may report that are not in the reference.
    Every move in neither `must` nor `may` has to come out "correct".
    """
    must: dict = field(default_factory=dict)
    or_added: set = field(default_factory=set)
    may: set = field(default_factory=set)
    never: set = field(default_factory=set)
    added: tuple = (0, 0)


@dataclass
class Case:
    name: str                 # one readable line, e.g. "move 7: left arm 60 deg off at the end pose"
    kind: str                 # the family it belongs to, e.g. "limb off at the end pose"
    group: str                # "mistake", "harmless" or "open"
    keypoints: np.ndarray     # the fake learner, (frames, 17, 3)
    times: np.ndarray
    expect: Expect
    size: float = None        # how big the planted change is (degrees or seconds), for the threshold tables
    move: int = None          # the move it was planted in, if one
    target: dict = None       # {move: labels} that would show the grader noticed the change, whatever its size
    cameras_known: bool = True    # False for the mirror-image case: the grader has to work the mirroring out
    music_offset: float = 0.0     # the fake learner shares the reference's clock


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def frame_at(t, T):
    return int(np.argmin(np.abs(t - T)))


def hips(K):
    return (K[..., 11, :2] + K[..., 12, :2]) / 2


def torso_length(K):
    """Shoulder midpoint to hip midpoint, the tool's unit of length (median over the video, in pixels)."""
    shoulders = (K[:, 5, :2] + K[:, 6, :2]) / 2
    return float(np.median(np.linalg.norm(shoulders - hips(K), axis=1)))


def warp(K, t, source_time):
    """A learner whose frame at time t[i] shows what the reference did at source_time[i]."""
    out = np.empty((len(source_time),) + K.shape[1:])
    for j in range(K.shape[1]):
        for c in range(K.shape[2]):
            out[:, j, c] = np.interp(source_time, t, K[:, j, c])
    return out


def smooth(w):
    """Ease in and out (0 to 1) so a planted change never jerks. A jerk would look like an extra move."""
    w = np.clip(w, 0.0, 1.0)
    return w * w * (3 - 2 * w)


def rise_and_fall(t, a, b, c):
    """0 until a, rises to 1 at b, back to 0 at c."""
    up = (t - a) / max(b - a, 1e-6)
    down = (c - t) / max(c - b, 1e-6)
    return smooth(np.where(t <= b, up, down))


def rotate_limb(K, limb, radians):
    """Turn a whole limb about the joint it hangs from, by a different angle in every frame."""
    out, pivot = K.copy(), LIMBS[limb]["pivot"]
    cos, sin = np.cos(radians), np.sin(radians)
    for j in LIMBS[limb]["moved"]:
        v = K[:, j, :2] - K[:, pivot, :2]
        out[:, j, 0] = K[:, pivot, 0] + cos * v[:, 0] - sin * v[:, 1]
        out[:, j, 1] = K[:, pivot, 1] + sin * v[:, 0] + cos * v[:, 1]
    return out


SEGMENTS = {"arm": ((5, 7), (7, 9), (6, 8), (8, 10)), "leg": ((11, 13), (13, 15), (12, 14), (14, 16))}


def degrees_changed(K, changed, frame, part):
    """In one frame, the furthest any part of the arms (or legs) points away from where it pointed before a change."""
    worst = 0.0
    for a, b in SEGMENTS[part]:
        u, v = K[frame, b, :2] - K[frame, a, :2], changed[frame, b, :2] - changed[frame, a, :2]
        cos = float(u @ v) / max(float(np.linalg.norm(u) * np.linalg.norm(v)), 1e-9)
        worst = max(worst, float(np.degrees(np.arccos(np.clip(cos, -1, 1)))))
    return worst


def busiest_limb(K, t, a, b, min_conf=0.5, least=0.3):
    """The limb whose hand or foot travels furthest between times a and b, or None.

    Travel is measured relative to the hips, in torso lengths. Returns None if nothing travels
    at least `least`, or if the busiest limb was not clearly seen at both ends. This only
    decides where the harness plants a change. It is not part of any grader.
    """
    ia, ib, unit = frame_at(t, a), frame_at(t, b), torso_length(K)
    travel = {}
    for name, limb in LIMBS.items():
        e = limb["end"]
        travel[name] = float(np.linalg.norm((K[ib, e, :2] - hips(K[ib])) - (K[ia, e, :2] - hips(K[ia]))) / unit)
    name = max(travel, key=travel.get)
    joints = [LIMBS[name]["pivot"]] + LIMBS[name]["moved"]
    if travel[name] < least or min(K[ia, joints, 2].min(), K[ib, joints, 2].min()) < min_conf:
        return None
    return name


def quietest_limb(K, t, a, b, min_conf=0.5, most=0.15):
    """A clearly seen limb that barely moves between times a and b, or None."""
    ia, ib, unit = frame_at(t, a), frame_at(t, b), torso_length(K)
    best, best_travel = None, most
    for name, limb in LIMBS.items():
        e, joints = limb["end"], [limb["pivot"]] + limb["moved"]
        travel = float(np.linalg.norm((K[ib, e, :2] - hips(K[ib])) - (K[ia, e, :2] - hips(K[ia]))) / unit)
        if travel < best_travel and K[ia:ib + 1][:, joints, 2].min() >= min_conf:
            best, best_travel = name, travel
    return best


def out_and_back(K, t, holds, k):
    """True if move k+1 undoes move k: the pose after both is the pose before both."""
    if k + 1 >= len(holds):
        return False
    p0, p1, p2 = (K[frame_at(t, holds[i]), 5:, :2] - hips(K[frame_at(t, holds[i])]) for i in (k - 1, k, k + 1))
    there, back = np.linalg.norm(p1 - p0, axis=1).mean(), np.linalg.norm(p2 - p0, axis=1).mean()
    return back < 0.35 * there


# ----------------------------------------------------------------------------
# Mistakes in timing
# ----------------------------------------------------------------------------
def late(K, t, holds, first, last, delay):
    """Moves first..last all happen `delay` seconds late. The dancer catches up during the next move."""
    a, b = holds[first - 1], holds[last]                       # waits in the pose before, is back on time a move after
    c = holds[last + 1] if last + 1 < len(holds) else t[-1]
    src = t.copy()
    src[(t >= a) & (t < a + delay)] = a                        # waits in the pose
    m = (t >= a + delay) & (t < b + delay)
    src[m] = t[m] - delay                                      # does the moves late
    m = (t >= b + delay) & (t < c)
    src[m] = b + (t[m] - b - delay) * (c - b) / max(c - b - delay, 1e-6)   # hurries through the next move
    return warp(K, t, src), t


def early(K, t, holds, first, last, advance):
    """Moves first..last all arrive `advance` seconds early. The dancer then waits in the last pose."""
    a, a1, b = holds[first - 1], holds[first], holds[last]
    src = t.copy()
    m = (t >= a) & (t < a1 - advance)
    src[m] = a + (t[m] - a) * (a1 - a) / (a1 - a - advance)    # hurries through the first of them
    m = (t >= a1 - advance) & (t < b - advance)
    src[m] = t[m] + advance                                    # runs early
    src[(t >= b - advance) & (t < b)] = b                      # waits for the dance to catch up
    return warp(K, t, src), t


def passed_through(K, t, holds, pose, width=0.3, speed=3.0):
    """The dancer does not settle in one pose: the stretch around it runs `speed` times faster, made up in the next pose."""
    a, nxt = holds[pose], holds[pose + 1]
    saved = width - width / speed
    src = t.copy()
    m = (t >= a - width / 2) & (t < a - width / 2 + width / speed)
    src[m] = a - width / 2 + (t[m] - (a - width / 2)) * speed  # rushes through the pose
    m = (t >= a - width / 2 + width / speed) & (t < nxt - saved)
    src[m] = t[m] + saved                                      # then runs early
    src[(t >= nxt - saved) & (t < nxt)] = nxt                  # and waits in the next pose
    return warp(K, t, src), t


def paused(K, t, holds, move, seconds):
    """The dancer freezes for `seconds` halfway through one move, finishes it, and is back on time by the next pose."""
    a, b, c = holds[move - 1], holds[move], holds[move + 1]
    mid = (a + b) / 2
    src = t.copy()
    src[(t >= mid) & (t < mid + seconds)] = mid                # stands still, halfway there
    m = (t >= mid + seconds) & (t < c)
    src[m] = mid + (t[m] - mid - seconds) * (c - mid) / (c - mid - seconds)       # finishes, and hurries through the next move
    return warp(K, t, src), t


# ----------------------------------------------------------------------------
# Mistakes in position
# ----------------------------------------------------------------------------
def limb_off_at_end(K, t, holds, move, limb, degrees):
    """One limb is `degrees` off when the move's pose is reached. It drifts off during the move and back during the next."""
    a, b = holds[move - 1], holds[move]
    c = holds[move + 1] if move + 1 < len(holds) else t[-1] + 1.0
    return rotate_limb(K, limb, np.radians(degrees) * rise_and_fall(t, a, b, c)), t


def limb_off_mid_move(K, t, holds, move, limb, degrees):
    """One limb takes a wrong path: `degrees` off halfway through the move, but right at both ends."""
    a, b = holds[move - 1], holds[move]
    w = np.where((t > a) & (t < b), np.sin(np.pi * np.clip((t - a) / max(b - a, 1e-6), 0, 1)) ** 2, 0.0)
    return rotate_limb(K, limb, np.radians(degrees) * w), t


def limb_short(K, t, holds, move, limb, fraction):
    """One limb goes only `fraction` of the way during one move (0 = it never moves), then rejoins during the next."""
    out, joints = K.copy(), LIMBS[limb]["moved"]
    a, b = holds[move - 1], holds[move]
    c = holds[move + 1] if move + 1 < len(holds) else t[-1]
    ia = frame_at(t, a)
    for i in np.where((t > a) & (t < c))[0]:
        stay = K[ia, joints, :2] - hips(K[ia]) + hips(K[i])    # where it was, relative to the hips
        partly = stay + fraction * (K[i, joints, :2] - stay)
        back = 0.0 if t[i] <= b else float(smooth((t[i] - b) / max(c - b, 1e-6)))    # 0 = still short, 1 = back with the dance
        out[i, joints, :2] = (1 - back) * partly + back * K[i, joints, :2]
    return out, t


def other_side(K, t, a, b, part):
    """Between two times the arms (or legs) are swapped: the left does what the right should, and the reverse."""
    pairs = ((5, 6), (7, 8), (9, 10)) if part == "arm" else ((11, 12), (13, 14), (15, 16))
    out = K.copy()
    for i in np.where((t > a) & (t < b))[0]:
        centre = (K[i, pairs[0][0], 0] + K[i, pairs[0][1], 0]) / 2
        mix = float(smooth(min(1.0, (t[i] - a) / 0.15, (b - t[i]) / 0.15)))     # eases in and out
        for left, right in pairs:
            new_left, new_right = K[i, right, :2].copy(), K[i, left, :2].copy()
            new_left[0], new_right[0] = 2 * centre - new_left[0], 2 * centre - new_right[0]
            out[i, left, :2] = (1 - mix) * K[i, left, :2] + mix * new_left
            out[i, right, :2] = (1 - mix) * K[i, right, :2] + mix * new_right
            out[i, left, 2], out[i, right, 2] = K[i, right, 2], K[i, left, 2]
    return out, t


# ----------------------------------------------------------------------------
# Mistakes in which moves are danced
# ----------------------------------------------------------------------------
def skipped(K, t, holds, move):
    """One move is not danced: the dancer waits in the pose before it, then goes straight on to the next move."""
    a, b = holds[move - 1], holds[move]
    c = holds[move + 1] if move + 1 < len(holds) else t[-1]
    ia, ib = frame_at(t, a), frame_at(t, b)
    out = K.copy()
    for i in np.where((t > a) & (t < c))[0]:
        if t[i] <= b:
            out[i, :, :2] = K[ia, :, :2] - hips(K[ia]) + hips(K[i])              # still in the old pose
        else:                                                                      # does the next move from the old pose
            behind = (K[ia, :, :2] - hips(K[ia])) - (K[ib, :, :2] - hips(K[ib]))
            out[i, :, :2] = K[i, :, :2] + (1 - float(smooth((t[i] - b) / max(c - b, 1e-6)))) * behind
    return out, t


def repeated(K, t, holds, first, last):
    """Moves first..last are danced twice in a row, so everything after them is late by their length."""
    a, b = holds[first - 1], holds[last]
    extra = b - a
    t2 = np.arange(0, t[-1] + extra, 1 / FPS)
    out = warp(K, t, np.where(t2 < b, t2, t2 - extra))
    # the pose at the end of the first pass is not quite the pose the second pass starts from: carry
    # the small difference over and let it fade during the first repeated move, so nothing jumps
    ia, ib = frame_at(t, a), frame_at(t, b)
    step = K[ib, :, :2] - K[ia, :, :2]
    fade = holds[first] - a
    for i in np.where((t2 >= b) & (t2 < b + fade))[0]:
        out[i, :, :2] += step * (1 - (t2[i] - b) / fade)
    return out, t2, extra


# ----------------------------------------------------------------------------
# Changes that are not mistakes
# ----------------------------------------------------------------------------
def resized(K, scale, dx, dy):
    """A dancer who is smaller or larger in the picture and stands somewhere else in the frame."""
    out = K.copy()
    out[:, :, :2] = out[:, :, :2] * scale + np.array([dx, dy])
    return out


def jittered(K, pixels, rng):
    """Every keypoint wobbles by a few pixels, as pose models do."""
    out = K.copy()
    out[:, :, :2] += rng.normal(0, pixels, out[:, :, :2].shape)
    return out


def reproportioned(K, arm=1.0, leg=1.0, torso=1.0, shoulders=1.0):
    """A different build: longer or shorter arms, legs and torso, wider or narrower shoulders.

    Every bone keeps its direction and only changes its length, so the dancing is identical.
    """
    out = K.copy()
    hip_c, sh_c = hips(K), (K[:, 5, :2] + K[:, 6, :2]) / 2
    new_sh_c = hip_c + torso * (sh_c - hip_c)
    for j in range(5):                                         # the face rides on the shoulders
        out[:, j, :2] = K[:, j, :2] + (new_sh_c - sh_c)
    for shoulder, elbow, wrist in ((5, 7, 9), (6, 8, 10)):
        out[:, shoulder, :2] = new_sh_c + shoulders * (K[:, shoulder, :2] - sh_c)
        out[:, elbow, :2] = out[:, shoulder, :2] + arm * (K[:, elbow, :2] - K[:, shoulder, :2])
        out[:, wrist, :2] = out[:, elbow, :2] + arm * (K[:, wrist, :2] - K[:, elbow, :2])
    for hip, knee, ankle in ((11, 13, 15), (12, 14, 16)):
        out[:, knee, :2] = K[:, hip, :2] + leg * (K[:, knee, :2] - K[:, hip, :2])
        out[:, ankle, :2] = out[:, knee, :2] + leg * (K[:, ankle, :2] - K[:, knee, :2])
    return out


def mirror_image(K, width):
    """The same dance filmed as a mirror image (the other phone camera, or a learner who mirrors the teacher)."""
    out = K.copy()
    out[:, :, 0] = (width - 1) - out[:, :, 0]
    return out[:, SWAP_KEYPOINTS]


def resampled(K, t, fps):
    """The same dance filmed at another frame rate."""
    t2 = np.arange(t[0], t[-1], 1 / fps)
    return warp(K, t, t2), t2


def own_style(K, degrees, rng):
    """A dancer who holds every limb a few degrees differently, the same way all through the dance."""
    out = K.copy()
    for limb in LIMBS:
        out = rotate_limb(out, limb, np.full(len(K), np.radians(rng.uniform(-degrees, degrees))))
    for elbow, wrist in ((7, 9), (8, 10), (13, 15), (14, 16)):                  # forearms and shins too
        angle = np.radians(rng.uniform(-degrees, degrees))
        v = out[:, wrist, :2] - out[:, elbow, :2]
        out[:, wrist, 0] = out[:, elbow, 0] + np.cos(angle) * v[:, 0] - np.sin(angle) * v[:, 1]
        out[:, wrist, 1] = out[:, elbow, 1] + np.sin(angle) * v[:, 0] + np.cos(angle) * v[:, 1]
    return out


def loose_timing(K, t, holds, seconds, rng):
    """Every pose is reached a little early or late (within `seconds`), as any human dancer does."""
    shifted = np.array(holds) + rng.uniform(-seconds, seconds, len(holds))
    shifted[0] = holds[0]
    shifted = np.maximum.accumulate(shifted)                   # poses stay in order
    xs = np.r_[t[0] - 1, shifted, t[-1] + 1]
    ys = np.r_[t[0] - 1, holds, t[-1] + 1]
    return warp(K, t, np.interp(t, xs, ys)), t


def hidden_joint(K, t, joint, a, b, rng, pixels=60):
    """The pose model loses one joint for a while: its confidence drops and its position jumps about."""
    out = K.copy()
    m = (t >= a) & (t <= b)
    out[m, joint, :2] += rng.normal(0, pixels, (int(m.sum()), 2))
    out[m, joint, 2] = 0.25
    return out


# ----------------------------------------------------------------------------
# The catalogue: every case for one reference
# ----------------------------------------------------------------------------
LIMB_DEGREES = [10, 20, 30, 40, 50, 60, 75, 90]
DELAYS = [0.05, 0.10, 0.15, 0.20, 0.30, 0.40]
# Where the right answer is taken as settled, for scoring. Between these the answer is the
# choreographer's tolerance, which the threshold tables report instead of scoring.
SURELY_FINE_DEGREES, SURELY_WRONG_DEGREES = 10, 60
SURELY_FINE_SECONDS, SURELY_LATE_SECONDS = 0.05, 0.30


def build_cases(K, t, holds, width, seed=0):
    """Every planted case for a reference with keypoints K, frame times t and pose times `holds`.

    holds[0] is the starting pose and holds[k] is where move k ends, so there are len(holds) - 1 moves.
    """
    rng = np.random.default_rng(seed)
    n = len(holds) - 1
    cases = []

    def add(name, kind, group, Kt, expect, **more):
        keypoints, times = Kt if isinstance(Kt, tuple) else (Kt, t)
        cases.append(Case(name, kind, group, keypoints, times, expect, **more))

    def group_for(size, fine, wrong):
        return "harmless" if size <= fine else "mistake" if size >= wrong else "open"

    # ---- not mistakes -------------------------------------------------------
    quiet = Expect()
    add("the reference itself", "same video", "harmless", K, quiet)
    add("smaller in the picture and standing elsewhere", "different size and place", "harmless", resized(K, 0.6, 150, 200), quiet)
    add("larger in the picture", "different size and place", "harmless", resized(K, 1.3, -160, -280), quiet)
    add("keypoints wobble by 4 pixels", "shaky keypoints", "harmless", jittered(K, 4, rng), quiet)
    add("longer arms, shorter legs", "different build", "harmless", reproportioned(K, arm=1.2, leg=0.88), quiet)
    add("shorter arms, longer legs, longer torso", "different build", "harmless", reproportioned(K, arm=0.85, leg=1.12, torso=1.1), quiet)
    add("broad shoulders, short torso", "different build", "harmless", reproportioned(K, torso=0.9, shoulders=1.25), quiet)
    add("mirror image", "mirror image", "harmless", mirror_image(K, width), quiet, cameras_known=False)
    add("filmed at 24 frames per second", "different frame rate", "harmless", resampled(K, t, 24), quiet)
    add("filmed at 60 frames per second", "different frame rate", "harmless", resampled(K, t, 60), quiet)
    for trial in range(3):
        add(f"every limb held up to 10 deg differently (dancer {trial + 1})", "own style", "harmless", own_style(K, 10, rng), quiet)
        add(f"every pose up to 0.05 s early or late (dancer {trial + 1})", "loose timing", "harmless", loose_timing(K, t, holds, 0.05, rng), quiet)
    for joint, label in ((9, "left wrist"), (10, "right wrist")):
        k = max(2, n // 2)
        add(f"pose model loses the {label} during move {k}", "hidden joint", "harmless",
            hidden_joint(K, t, joint, holds[k - 1], holds[k], rng), quiet, move=k)
    for pose in range(2, n):
        if holds[pose + 1] - holds[pose] > 0.35:
            add(f"pose {pose} passed through without stopping", "pose not held", "harmless", passed_through(K, t, holds, pose),
                Expect(may={pose, pose + 1}, never={"missing", "wrong"}), move=pose)

    def planted(name, kind, group, Kt, target, spill=(), added=(0, 0), or_added=False, **more):
        """A change planted in particular moves. `target` says which label would show the grader noticed it.

        A harmless-sized change must be left completely alone. A mistake-sized one must be flagged as
        `target` says, and the moves in `spill` are not checked. `added` is how many moves that are
        not in the reference the grader may report for a mistake-sized change.
        """
        expect = Expect() if group == "harmless" else Expect(must=target, may=set(spill), added=added, or_added=set(target) if or_added else set())
        add(name, kind, group, Kt, expect, target=target, **more)

    # ---- timing -------------------------------------------------------------
    for delay in DELAYS:
        group = group_for(delay, SURELY_FINE_SECONDS, SURELY_LATE_SECONDS)
        for first in range(2, n - 1, 3):
            last = min(first + 2, n - 1)
            planted(f"moves {first}-{last} late by {delay:.2f} s", "moves late", group, late(K, t, holds, first, last, delay),
                    {m: {"late"} for m in range(first, last + 1)}, spill={last + 1}, size=delay, move=first)
            if holds[first] - holds[first - 1] > delay + 0.12:
                planted(f"moves {first}-{last} early by {delay:.2f} s", "moves early", group, early(K, t, holds, first, last, delay),
                        {m: {"early"} for m in range(first, last + 1)}, spill={last + 1}, size=delay, move=first)

    # ---- position -----------------------------------------------------------
    for move in range(1, n):
        a, b = holds[move - 1], holds[move]
        limb = busiest_limb(K, t, a, b)
        if limb is None:
            continue
        for degrees in LIMB_DEGREES:
            for sign in (1, -1):
                group = group_for(degrees, SURELY_FINE_DEGREES, SURELY_WRONG_DEGREES)
                turn = "one way" if sign > 0 else "the other way"
                planted(f"move {move}: {limb} {degrees} deg off ({turn}) at the end pose", "limb off at the end pose", group,
                        limb_off_at_end(K, t, holds, move, limb, sign * degrees), {move: {"wrong"}}, spill={move + 1}, size=degrees, move=move)
                # a limb that swings out and back has made a movement that is not in the dance. A grader
                # may call the move wrong, or report an added move while it is danced, or both.
                planted(f"move {move}: {limb} {degrees} deg off ({turn}) halfway, right at the end", "limb takes a wrong path", group,
                        limb_off_mid_move(K, t, holds, move, limb, sign * degrees), {move: {"wrong"}}, added=(0, 1), or_added=True,
                        size=degrees, move=move)
        gone = {move: {"wrong", "missing"}}
        planted(f"move {move}: {limb} never moves", "limb never moves", "mistake", limb_short(K, t, holds, move, limb, 0.0),
                gone, spill={move + 1}, move=move)
        planted(f"move {move}: {limb} goes a quarter of the way", "limb goes a quarter of the way", "mistake",
                limb_short(K, t, holds, move, limb, 0.25), gone, spill={move + 1}, move=move)
        planted(f"move {move}: {limb} goes 90% of the way", "limb goes 90% of the way", "harmless",
                limb_short(K, t, holds, move, limb, 0.9), gone, move=move)
        # Swapping left and right for two moves. Where both arms (or legs) are doing the same thing,
        # the swap changes nothing that can be seen, so a flag is demanded only on the moves whose
        # end pose it changes by a surely-wrong amount. If it changes neither, the case is "open".
        # The swap itself is eased in and out, and that crossing-over is a movement that is not in
        # the dance, so up to two added moves may be reported. It is held until 0.25 s after the
        # second pose, so that at that pose the limbs are fully swapped and not already on their way back.
        part = limb.split()[1]
        swapped = other_side(K, t, a - 0.05, holds[move + 1] + 0.25, part)
        seen = {m: {"wrong"} for m in (move, move + 1) if degrees_changed(K, swapped[0], frame_at(t, holds[m]), part) >= SURELY_WRONG_DEGREES}
        planted(f"move {move}: danced with the other {part}", "other side", "mistake" if seen else "open", swapped,
                seen or {move: {"wrong"}}, spill={move, move + 1, move + 2} - set(seen), added=(0, 2), move=move)
        still = quietest_limb(K, t, a, b)
        if still is not None:
            for degrees in (45, 60):
                planted(f"move {move}: {still}, which the move is not about, {degrees} deg off", "still limb off", "open",
                        limb_off_at_end(K, t, holds, move, still, degrees), {move: {"wrong"}}, spill={move + 1}, size=degrees, move=move)

    # ---- which moves --------------------------------------------------------
    for move in range(2, n):
        planted(f"move {move} skipped", "move skipped", "mistake", skipped(K, t, holds, move), {move: {"missing"}}, spill={move + 1}, move=move)
    for first in range(2, n - 2):
        if out_and_back(K, t, holds, first):
            Kr, tr, extra = repeated(K, t, holds, first, first + 1)
            add(f"moves {first} and {first + 1} danced twice", "moves repeated", "mistake", (Kr, tr),
                Expect(may=set(range(first, n + 1)), never={"missing", "wrong"}, added=(2, 2)), size=extra, move=first)

    # ---- the choreographer's call ------------------------------------------
    # A freeze halfway through a move. She is on the move's path the whole time, and late. Is
    # the move wrong, or only late with an extra stop? Reported for every grader, never scored.
    for move in range(2, n):
        if holds[move] - holds[move - 1] > 0.35 and holds[move + 1] - holds[move] > 0.35:
            add(f"move {move}: a 0.30 s pause halfway through", "pause in the middle of a move", "open",
                paused(K, t, holds, move, 0.30), Expect(), size=0.30, move=move, target={move: {"late"}})
    for delay in (0.15, 0.30, 0.45):
        shift = int(round(delay * FPS))
        add(f"the whole dance {delay:.2f} s behind the music", "whole dance late", "open",
            np.concatenate([np.repeat(K[:1], shift, 0), K])[:len(K)], Expect(), size=delay,
            target={m: {"late"} for m in range(1, n + 1)})
    return cases
