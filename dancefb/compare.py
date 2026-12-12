"""dance_compare.py: compare a learner's dance video with a reference video.

Usage
    python dance_compare.py REFERENCE_VIDEO LEARNER_VIDEO [--marks marks.txt] [--out results_folder]

Before running, each video needs its keypoints file (<video name>_keypoints.npy) in
the same folder. pose_test.py creates it.

What it does, in order
    1. Reads each frame's true timestamp and the audio track.
    2. Lines the two videos up by their music.
    3. Finds each dancer's stops: the moments the body settles into a pose.
       The reference's poses are the choreographer's marks if --marks is given,
       otherwise its own stops.
    4. Matches the learner's stops to the reference's poses, in order, by pose.
    5. Labels every move: correct, late, early, wrong, or missing.
    6. Writes feedback.txt, results.json, timeline.png and side_by_side.mp4.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
from scipy.signal import correlate, find_peaks, savgol_filter, stft

# ----------------------------------------------------------------------------
# Tolerances: what counts as a mistake
# ----------------------------------------------------------------------------
T_ARRIVE = 0.15     # s. A move that reaches its pose within this of the reference is on time.
T_START = 0.30      # s. Starts are fuzzier than arrivals, so a start-only flag needs a bigger gap.
T_POSE = 35.0       # deg. Average difference, on the limbs the move is about, above which the position is wrong.
P_MIN = 1 / 3       # A limb the move is about must get at least this far from the old pose towards the new one.
T_LIMB = 45.0       # deg. A single limb further off than this is named in the feedback.

# ----------------------------------------------------------------------------
# Settings: how the measuring is done
# ----------------------------------------------------------------------------
MIN_CONF = 0.5      # keypoints below this confidence are treated as not seen
SMOOTH = 7          # frames of smoothing for keypoints and speed
PAUSE_PROMINENCE = 0.15   # how deep a dip in body speed must be to count as a stop (torso lengths / s)
PAUSE_MIN_GAP = 0.25      # s. Two stops cannot be closer than this.
SNAP = 0.15         # s. A choreographer's mark is moved to a detected stop this close to it.
GAP = T_POSE / 1.5  # Cost of a pose or a stop with no partner. Under T_POSE, so one wrong attempt beats "missing" plus "added".
TIE = 2.0           # deg per second, up to 1 s. Between stops that fit a pose equally well, the one nearer its expected time wins.
ANCHOR = 10.0       # deg taken off a pairing that is right in pose and within T_START of its expected time, so such pairings are kept.
VISIT = 10.0        # deg. To count as passing through a pose, she must come this much nearer to it than she is either side.

LIMBS = {"left upper arm": (5, 7), "left forearm": (7, 9), "right upper arm": (6, 8), "right forearm": (8, 10),
         "left thigh": (11, 13), "left shin": (13, 15), "right thigh": (12, 14), "right shin": (14, 16)}
JOINTS = {"left elbow": (5, 7, 9), "right elbow": (6, 8, 10), "left shoulder": (11, 5, 7), "right shoulder": (12, 6, 8),
          "left hip": (5, 11, 13), "right hip": (6, 12, 14), "left knee": (11, 13, 15), "right knee": (12, 14, 16)}
LIMB_NAMES = list(LIMBS)
GROUPS = {"left arm": [0, 1], "right arm": [2, 3], "left leg": [4, 5], "right leg": [6, 7]}        # limbs in each group
GROUP_KEYPOINTS = {"left arm": [5, 7, 9], "right arm": [6, 8, 10], "left leg": [11, 13, 15], "right leg": [12, 14, 16]}
OTHER_SIDE = [2, 3, 0, 1, 6, 7, 4, 5]          # limb index of the same limb on the other side
OTHER_SIDE_JOINT = [1, 0, 3, 2, 5, 4, 7, 6]
SWAP_KEYPOINTS = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]


# ----------------------------------------------------------------------------
# 1. Reading videos
# ----------------------------------------------------------------------------
def read_times_and_audio(path, sr=22050):
    """True timestamp of every frame, and the audio as a mono array (or None)."""
    try:
        import av
    except ImportError:
        import cv2
        print("  (PyAV not installed: no audio, so the videos are lined up by movement only. pip install av)")
        cap, times = cv2.VideoCapture(str(path)), []
        while cap.grab():
            times.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
        return np.array(times), None, sr
    with av.open(str(path)) as c:
        times = np.array([f.time for f in c.decode(c.streams.video[0])])
    audio = None
    with av.open(str(path)) as c:
        if c.streams.audio:
            rs, chunks = av.AudioResampler(format="flt", layout="mono", rate=sr), []
            for f in c.decode(c.streams.audio[0]):
                chunks += [o.to_ndarray().reshape(-1) for o in rs.resample(f)]
            chunks += [o.to_ndarray().reshape(-1) for o in rs.resample(None)]
            if chunks:
                audio = np.concatenate(chunks)
    return times, audio, sr


# ----------------------------------------------------------------------------
# 2. Lining the two videos up by their music
# ----------------------------------------------------------------------------
def _spectrogram(y, sr, hop=256, nfft=1024):
    _, _, S = stft(y, sr, nperseg=nfft, noverlap=nfft - hop, boundary=None)
    M = np.log1p(100 * np.abs(S))
    onset = np.maximum(0, np.diff(M, axis=1)).sum(0)          # how much new sound starts in each frame
    return M[:, 1:], onset, sr / hop


def audio_offset(ya, yb, sr):
    """How many seconds later the music is in video B than in video A. None if unreliable.

    The beat repeats, so matching note onsets gives several candidate offsets one beat
    apart. The candidate whose sound (spectrum) matches best is the real one.
    """
    Ma, ea, fr = _spectrogram(ya, sr)
    Mb, eb, _ = _spectrogram(yb, sr)
    za, zb = (ea - ea.mean()) / ea.std(), (eb - eb.mean()) / eb.std()
    c = correlate(zb, za, mode="full")
    lags = np.arange(len(c)) - (len(za) - 1)
    overlap = np.minimum(len(za), len(zb) - lags) - np.maximum(0, -lags)
    ok = overlap >= min(len(za), len(zb)) * 0.5
    c = np.where(ok, c / np.maximum(overlap, 1), -np.inf)
    peaks, _ = find_peaks(c, distance=int(0.2 * fr))
    peaks = peaks[np.argsort(c[peaks])[::-1][:8]]
    Na = (Ma - Ma.mean(1, keepdims=True)) / (Ma.std(1, keepdims=True) + 1e-9)
    Nb = (Mb - Mb.mean(1, keepdims=True)) / (Mb.std(1, keepdims=True) + 1e-9)

    def similarity(lag):
        a0, b0 = max(0, -lag), max(0, lag)
        n = min(Na.shape[1] - a0, Nb.shape[1] - b0)
        a, b = Na[:, a0:a0 + n], Nb[:, b0:b0 + n]
        return float(((a * b).sum(0) / (np.linalg.norm(a, axis=0) * np.linalg.norm(b, axis=0) + 1e-9)).mean())

    scored = sorted(((similarity(int(lags[p])), int(p)) for p in peaks), reverse=True)
    if not scored:
        return None, 0.0
    best, p = scored[0]
    runner_up = scored[1][0] if len(scored) > 1 else 0.0
    if best < 0.2 or best < 1.3 * max(runner_up, 1e-6):
        return None, best
    y0, y1, y2 = c[p - 1], c[p], c[p + 1]                      # refine between frames
    frac = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if np.isfinite([y0, y2]).all() else 0.0
    return float((lags[p] + frac) / fr), best


# ----------------------------------------------------------------------------
# 3. One dancer's keypoints, cleaned up
# ----------------------------------------------------------------------------
class Dancer:
    def __init__(self, keypoints, times, mirrored=False):
        K = np.asarray(keypoints, float).copy()
        if mirrored:                                           # flip left-right, as in a mirror
            K[:, :, 0] = -K[:, :, 0]
            K = K[:, SWAP_KEYPOINTS]
        self.t = np.asarray(times, float)
        self.seen = K[:, :, 2] >= MIN_CONF
        xy = K[:, :, :2].copy()
        for j in range(17):                                    # bridge over frames where a joint was not seen
            g = self.seen[:, j]
            if 2 <= g.sum() < len(g):
                for d in (0, 1):
                    xy[~g, j, d] = np.interp(self.t[~g], self.t[g], xy[g, j, d])
        xy = savgol_filter(xy, SMOOTH, 2, axis=0)
        hips, shoulders = (xy[:, 11] + xy[:, 12]) / 2, (xy[:, 5] + xy[:, 6]) / 2
        self.torso = float(np.median(np.linalg.norm(shoulders - hips, axis=1)))
        self.P = (xy - hips[:, None]) / self.torso             # hip-centred, in torso lengths
        # how fast the body is moving, using only joints that were seen
        V = np.linalg.norm(np.gradient(self.P[:, 5:], axis=0) / np.gradient(self.t)[:, None, None], axis=2)
        s = self.seen[:, 5:]
        speed = np.array([V[i][s[i]].mean() if s[i].sum() >= 4 else V[i].mean() for i in range(len(V))])
        self.speed = savgol_filter(speed, SMOOTH, 2)
        # where each limb points, in every frame
        d, ln, ok = [], [], []
        for a, b in LIMBS.values():
            v = self.P[:, b] - self.P[:, a]
            n = np.linalg.norm(v, axis=1)
            d.append(v / np.maximum(n, 1e-6)[:, None]); ln.append(n); ok.append(self.seen[:, a] & self.seen[:, b])
        self.limb_dir, limb_len, limb_ok = np.stack(d, 1), np.stack(ln, 1), np.stack(ok, 1)
        # a limb pointing at the camera looks short and its direction is unreliable: trust it less
        usual_length = np.percentile(limb_len, 90, axis=0)
        self.trust = np.clip(limb_len / (0.5 * usual_length), 0, 1) * limb_ok
        # how bent each joint is, in every frame
        ang, aok = [], []
        for a, b, c in JOINTS.values():
            v1, v2 = self.P[:, a] - self.P[:, b], self.P[:, c] - self.P[:, b]
            cosv = (v1 * v2).sum(1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
            ang.append(np.degrees(np.arccos(np.clip(cosv, -1, 1)))); aok.append(self.seen[:, [a, b, c]].all(1))
        self.angle, self.angle_ok = np.stack(ang, 1), np.stack(aok, 1)

    def index(self, T):
        return int(np.argmin(np.abs(self.t - T)))

    def stops(self):
        """Times where the body's speed dips: the dancer has settled into a pose."""
        fps = 1 / np.median(np.diff(self.t))
        speed = np.r_[self.speed, self.speed.max()]            # lets a pose held at the very end count too
        idx, _ = find_peaks(-speed, prominence=PAUSE_PROMINENCE, distance=max(1, int(PAUSE_MIN_GAP * fps)))
        return self.t[np.clip(idx, 0, len(self.t) - 1)]

    def first_movement(self, level=0.35):
        for i in range(len(self.speed) - 5):
            if (self.speed[i:i + 5] > level).all():
                return float(self.t[i])
        return float(self.t[0])

    def pose(self, T):
        """The pose held at time T (averaged over three frames)."""
        i = self.index(T)
        sl = slice(max(0, i - 1), i + 2)
        d = self.limb_dir[sl].mean(0)
        d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        return {"dir": d, "trust": self.trust[sl].min(0), "angle": self.angle[sl].mean(0), "angle_ok": self.angle_ok[sl].all(0),
                "xy": self.P[sl].mean(0)}


# ----------------------------------------------------------------------------
# 4. Comparing two poses
# ----------------------------------------------------------------------------
def limb_change(p0, p1):
    """How far each limb turns, and each joint bends, between two poses (degrees)."""
    turn = np.degrees(np.arccos(np.clip((p0["dir"] * p1["dir"]).sum(1), -1, 1)))
    return turn, np.abs(p1["angle"] - p0["angle"])


def focus_of(before, target):
    """Which limbs and joints a move is about: the ones that change between its two poses.

    Returns (weight per limb, weight per joint, how far each limb turns). A limb that turns
    45 degrees or more gets full weight; one that does not move still counts a little.
    """
    turn, bend = limb_change(before, target)
    return 0.25 + np.clip(turn / 45, 0, 1), 0.25 + np.clip(bend / 45, 0, 1), turn


def pose_difference(ref, lrn, w_limb, w_joint):
    """Average difference between two poses, weighted towards the limbs a move is about.

    Two views are averaged: where each limb points, and how bent each joint is.
    Returns (difference in degrees, per-limb differences).
    """
    turn, bend = limb_change(ref, lrn)
    wl = np.minimum(ref["trust"], lrn["trust"]) * w_limb
    wj = (ref["angle_ok"] & lrn["angle_ok"]) * w_joint
    return 0.5 * ((turn * wl).sum() / max(wl.sum(), 1e-6) + (bend * wj).sum() / max(wj.sum(), 1e-6)), turn


def difference_to_every_frame(pose, d, w_limb, w_joint):
    """pose_difference between one pose and every frame of a dancer, at once."""
    turn = np.degrees(np.arccos(np.clip((d.limb_dir * pose["dir"]).sum(2), -1, 1)))
    wl = np.minimum(pose["trust"], d.trust) * w_limb
    bend = np.abs(d.angle - pose["angle"])
    wj = (d.angle_ok & pose["angle_ok"]) * w_joint
    return 0.5 * ((turn * wl).sum(1) / np.maximum(wl.sum(1), 1e-6) + (bend * wj).sum(1) / np.maximum(wj.sum(1), 1e-6))


def progress(before, target, direction, trust, limbs):
    """How far some limbs have got from the old reference pose (0) towards the new one (1).

    Only the part of her position that lies along the reference's own movement counts, so a
    difference in style (an elbow held wider, say) does not lower it. Works on one pose or on
    every frame at once. Returns (progress, how well those limbs were seen).
    """
    asked = (target["dir"] - before["dir"])[limbs]
    done = direction[..., limbs, :] - before["dir"][limbs]
    w = np.minimum(np.minimum(before["trust"], target["trust"])[limbs], trust[..., limbs])
    return (w * (done * asked).sum(-1)).sum(-1) / np.maximum((w * (asked * asked).sum(-1)).sum(-1), 1e-9), w.mean(-1)


def groups_by_movement(turn, least=25.0):
    """The limb groups a move is about, busiest first: those that turn at least half as far as the busiest."""
    size = {g: float(turn[idx].max()) for g, idx in GROUPS.items()}
    floor = max(least, 0.5 * max(size.values()))
    return [g for g in sorted(size, key=size.get, reverse=True) if size[g] >= floor]


def other_side(pose):
    """The same pose done with left and right swapped."""
    return {"dir": pose["dir"][OTHER_SIDE] * np.array([-1, 1]), "trust": pose["trust"][OTHER_SIDE],
            "angle": pose["angle"][OTHER_SIDE_JOINT], "angle_ok": pose["angle_ok"][OTHER_SIDE_JOINT], "xy": pose["xy"]}


def group_difference(ref, lrn, limbs):
    """Unweighted pose difference over a few limbs (and the joints with the same numbers)."""
    turn, bend = limb_change(ref, lrn)
    wl = np.minimum(ref["trust"], lrn["trust"])[limbs]
    wj = (ref["angle_ok"] & lrn["angle_ok"])[limbs].astype(float)
    return 0.5 * ((turn[limbs] * wl).sum() / max(wl.sum(), 1e-6) + (bend[limbs] * wj).sum() / max(wj.sum(), 1e-6))


# ----------------------------------------------------------------------------
# 5. Finding the learner's version of every reference pose
# ----------------------------------------------------------------------------
def read_marks(path):
    """Boundaries from lines such as '3. 1.14-1.62 s' (the move marker's copied list)."""
    spans = [tuple(map(float, m)) for m in re.findall(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*s", Path(path).read_text())]
    if not spans:
        raise SystemExit(f"No lines like '1. 0.26-0.71 s' found in {path}")
    return [spans[0][0]] + [e for _, e in spans]


def reference_poses(d, marks=None):
    """The reference's poses, in order, as (time, move number, held).

    Pose 0 is the starting pose and pose k is where move k ends. With marks, the poses are the
    choreographer's boundaries, each moved to a detected stop if one is within SNAP. A mark where
    the dancer never actually stops has held=False. A stop the choreographer did not mark has
    move number None: it is not graded, but the learner may stop there too.
    """
    stops = d.stops()
    if marks is None:
        start = d.first_movement()
        return [(T, k, True) for k, T in enumerate([start] + [float(x) for x in stops if x > start + 0.1])]
    out = []
    for k, mark in enumerate(marks):
        near = stops[np.abs(stops - mark) <= SNAP]
        out.append((float(near[np.argmin(np.abs(near - mark))]) if len(near) else float(mark), k, k == 0 or len(near) > 0))
    marked = [T for T, _, _ in out]
    out += [(float(x), None, True) for x in stops if marked[0] < x < marked[-1] and min(abs(x - T) for T in marked) > SNAP]
    return sorted(out, key=lambda item: item[0])


def learner_stops(d):
    """Where the learner's dance starts, then every time she settles into a pose."""
    start = d.first_movement()
    return [start] + [float(x) for x in d.stops() if x > start + 0.1]


def match_poses(pair_cost, graded):
    """Pair the reference's poses (rows) with the learner's stops (columns), keeping the order.

    Every pose and every stop is either paired or left out. Leaving out a stop, or a graded
    pose, costs GAP. The cheapest way of doing all of it is found by dynamic programming.
    Row 0 and column 0 are the starting poses and are not used. Returns (total cost, {pose: stop}).
    """
    n, m = pair_cost.shape[0] - 1, pair_cost.shape[1] - 1
    D = np.zeros((n + 1, m + 1))                                # D[i, j]: cheapest way to deal with poses 1..i and stops 1..j
    step = np.zeros((n + 1, m + 1), int)                        # 1 = paired, 2 = pose left out, 3 = stop left out
    D[0, 1:], step[0, 1:] = GAP * np.arange(1, m + 1), 3
    for i in range(1, n + 1):
        leave_out = GAP if graded[i] else 0.0
        D[i, 0], step[i, 0] = D[i - 1, 0] + leave_out, 2
        for j in range(1, m + 1):
            options = (D[i - 1, j - 1] + pair_cost[i, j], D[i - 1, j] + leave_out, D[i, j - 1] + GAP)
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
    """When the learner is in each marked reference pose.

    Returns ({move number: her time}, {move number: pose difference}, her stops that match an
    unmarked stop of the reference, the focus of every reference pose, the total matching cost).
    """
    R, L = [ref.pose(T) for T, _, _ in items], [lrn.pose(T) for T in stops]
    n, m = len(items) - 1, len(stops) - 1
    focus, before, last = [None], [None], 0                    # each pose is judged on what changed since the last marked pose
    for i in range(1, n + 1):
        focus.append(focus_of(R[last], R[i]))
        before.append(last)
        if items[i][1] is not None:
            last = i

    # Pair her stops with the poses
    raw = np.zeros((n + 1, m + 1))
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            raw[i, j] = pose_difference(R[i], L[j], *focus[i][:2])[0]
    cost = np.where(raw <= T_POSE, raw, T_POSE + 0.1 * (raw - T_POSE))      # past T_POSE a pose is simply wrong
    rough = music_offset if music_offset is not None else stops[0] - items[0][0]
    apart = np.abs(np.array(stops)[None, :] - np.array([T for T, _, _ in items])[:, None] - rough)    # how far off the expected time
    on_time_and_right = (raw <= T_POSE) & (apart <= T_START)   # the strongest evidence that a stop is that pose
    total, paired = match_poses(cost + TIE * np.minimum(apart, 1.0) - ANCHOR * on_time_and_right, [number is not None for _, number, _ in items])
    when, diff, explained = {}, {}, set()
    for i, j in paired.items():
        if items[i][1] is None:
            explained.add(j)                                   # she stopped where the reference also stops, unmarked
        else:
            when[items[i][1]], diff[items[i][1]] = stops[j], float(raw[i, j])

    # A pose left without a stop may still have been danced: she can go through it without stopping.
    # That counts only if she really came to the pose and left again: nearer to it than at either end
    # of the stretch between her neighbouring poses, with the limbs the move is about having made the move.
    index = {number: i for i, (_, number, _) in enumerate(items) if number is not None}
    for k in range(1, max(index) + 1):
        if k in when:
            continue
        i = index[k]
        after = max([T for q, T in when.items() if q < k], default=stops[0])
        until = min([T for q, T in when.items() if q > k], default=lrn.t[-1] + 0.1)
        inside = np.where((lrn.t >= after + 0.1) & (lrn.t <= until - 0.1))[0]
        if len(inside) < 3:
            continue
        plain = close = difference_to_every_frame(R[i], lrn, *focus[i][:2])
        for g in groups_by_movement(focus[i][2]):
            value, seen = progress(R[before[i]], R[i], lrn.limb_dir, lrn.trust, GROUPS[g])
            close = np.where((seen >= 0.5) & (value < P_MIN), np.inf, close)
        f = inside[np.argmin(close[inside])]
        if close[f] <= T_POSE and close[f] + VISIT <= min(plain[inside[0]], plain[inside[-1]]):
            when[k], diff[k] = float(lrn.t[f]), float(close[f])
    return when, diff, explained, [(f, b) for f, b in zip(focus, before)], total


# ----------------------------------------------------------------------------
# 6. Timing of a move
# ----------------------------------------------------------------------------
def move_times(d, T0, T1):
    """When a move starts, is half done, and arrives, between the poses held at T0 and T1.

    Progress runs from 0 (still in the first pose) to 1 (in the second pose).
    Start = 20% of the way, arrival = 80% of the way.
    """
    m = np.where((d.t >= T0 - 1e-6) & (d.t <= T1 + 1e-6))[0]
    if len(m) < 3:
        return T0, (T0 + T1) / 2, T1
    X0, X1, body = d.pose(T0)["xy"], d.pose(T1)["xy"], slice(5, 17)
    a = np.linalg.norm(d.P[m][:, body] - X0[body], axis=2).mean(1)
    b = np.linalg.norm(d.P[m][:, body] - X1[body], axis=2).mean(1)
    p, tt = a / np.maximum(a + b, 1e-6), d.t[m]

    def crossings(level):
        up = np.where((p[1:] >= level) & (p[:-1] < level))[0]
        return [(tt[k] + (level - p[k]) / max(p[k + 1] - p[k], 1e-9) * (tt[k + 1] - tt[k])) for k in up]

    half = crossings(0.5)
    half = half[0] if half else (T0 + T1) / 2
    starts = [x for x in crossings(0.2) if x <= half]
    start = starts[-1] if starts else tt[0]
    ends = [x for x in crossings(0.8) if x >= start]
    return float(start), float(half), float(ends[0] if ends else tt[-1])


# ----------------------------------------------------------------------------
# 7. The comparison
# ----------------------------------------------------------------------------
WINDOW = 1.0    # with the music lined up, only look this far (s) outside the reference's span of the song


def compare(ref, lrn, marks, music_offset, find=None):
    """Grade a learner. `find` may replace find_poses (an experiment that has since been removed). Left out, this is the original grader unchanged."""
    own_pairing = find is None                                 # True unless another way of pairing is passed in
    find = find or find_poses
    items, stops = reference_poses(ref, marks), learner_stops(lrn)
    if music_offset is not None:                               # ignore what happens before or after the song section
        lo, hi = ref.t[0] + music_offset - WINDOW, ref.t[-1] + music_offset + WINDOW
        inside = [T for T in stops[1:] if lo <= T <= hi]
        start = max(stops[0], lo) if stops[0] < hi else lo
        stops = [start] + [T for T in inside if T > start + 0.1]
    if len(stops) < 2:
        raise SystemExit("No movement found in the learner's video.")
    when, diff, explained, focus, total = find(ref, lrn, items, stops, music_offset)
    if not when:
        raise SystemExit("The learner never matches a reference pose. Are these the same dance?")
    # No stop, no move (11 December 2026). find_poses also pairs a pose she only went past, without stopping there.
    # Going from pose 4 straight to pose 6 takes her past something like pose 5, so that is not proof she danced it.
    # Such a pose is now "missing". The moment she was nearest to it is kept, as the line her next move is timed from:
    # without it her next move would be measured from the stop before, and would look early. See lesson 12.
    # It applies only where the reference itself stops at the pose. A pose the reference flows through too (move 4 of
    # dance 1) has no stop to ask of her, and the old rule still decides it.
    index = {number: i for i, (_, number, _) in enumerate(items) if number is not None}
    passed = {}
    if own_pairing:
        for k, T in when.items():
            if T in stops or not items[index[k]][2]:
                continue
            target, here = ref.pose(items[index[k]][0]), lrn.pose(T)
            turn = pose_difference(target, here, *focus[index[k]][0][:2])[1]          # how far off each limb is as she goes past
            if np.any((np.minimum(target["trust"], here["trust"]) >= 0.5) & (turn > T_LIMB)):
                passed[k] = T
        for k in passed:
            del when[k], diff[k]
    N, time_of = max(index), lambda k: items[index[k]][0]
    R = {k: ref.pose(time_of(k)) for k in index}
    paired_stops = set(when.values())
    first, last = min(when.values()), max(when.values())
    # her stops with no partner are added moves (before her first and after her last matched pose they are not graded)
    added = [T for j, T in enumerate(stops) if j > 0 and j not in explained and T not in paired_stops and first < T < last]
    bounds = sorted({T for j, T in enumerate(stops) if j not in explained} | paired_stops | set(passed.values()))

    # Start, middle and arrival of every move, for both dancers
    rt = {k: move_times(ref, time_of(k - 1), time_of(k)) for k in range(1, N + 1)}
    lt, span = {}, {}
    for T in list(when.values()) + added:
        span[T] = [max(b for b in bounds if b < T - 1e-6), T]
        lt[T] = move_times(lrn, *span[T])

    # Is the position right? Close enough overall, and every limb the move is about made the move
    watch, behind = {}, {}
    for k in range(1, N + 1):
        (wl, wj, turn), b = focus[index[k]]
        watch[k] = groups_by_movement(turn) or ["whole body"]
        if k in when:
            here = lrn.pose(when[k])
            behind[k] = [g for g in watch[k] if g in GROUPS and (lambda value, seen: seen >= 0.5 and value < P_MIN)(
                *progress(ref.pose(items[b][0]), R[k], here["dir"], here["trust"], GROUPS[g]))]
    wrong = {k: diff[k] > T_POSE or bool(behind[k]) for k in when}

    # How far behind she runs as a rule: the middle gap of the moves she got right
    good = [k for k in when if not wrong[k]] or list(when)
    usual = float(np.median([lt[when[k]][q] - rt[k][q] for k in good for q in (1, 2)]))
    lag = None if music_offset is None else usual - music_offset       # behind the music
    # Moves are timed against the music. A steady gap is forgiven only up to the tolerance: a dancer who skips a move and
    # then runs a beat ahead has a "usual" gap of a beat, and taking that off would call the early stretch on time and
    # the moves that really were on the music late (learners 4 and 5, 11 Dec 2026). Without music, the usual gap is all there is.
    offset = usual if lag is None or abs(lag) <= T_ARRIVE else music_offset

    rows = []
    for T in sorted(list(when.values()) + added):
        k = next((k for k in when if when[k] == T), None)
        row = {"ref": k, "learner_span": span[T], "learner_start": lt[T][0], "learner_end": lt[T][2]}
        if k is None:                                          # a stop that is not in the reference: an added move
            moved = groups_by_movement(limb_change(lrn.pose(span[T][0]), lrn.pose(T))[0])
            row.update(label="wrong", parts=moved[:2] or ["whole body"])
            rows.append(row)
            continue
        (wl, wj, _), _ = focus[index[k]]
        here = lrn.pose(T)
        d_start, d_end = lt[T][0] - offset - rt[k][0], lt[T][2] - offset - rt[k][2]
        row.update(ref_start=rt[k][0], ref_end=rt[k][2], ref_span=[time_of(k - 1), time_of(k)], watch=watch[k],
                   pose_diff=round(diff[k], 1), d_start=round(d_start, 2), d_end=round(d_end, 2), stopped=T in stops)
        side = "late" if d_end > T_ARRIVE else "early" if d_end < -T_ARRIVE else None
        if side:                                               # arrived off time
            whole = (d_start > T_ARRIVE) if side == "late" else (d_start < -T_ARRIVE)
            row["timing"] = side if whole else f"ended {side}"
            row["timing_s"] = round(abs((d_start + d_end) / 2 if whole else d_end), 2)
        elif abs(d_start) > T_START:                           # arrived on time but left the last pose off time
            side = "late" if d_start > 0 else "early"
            row["timing"], row["timing_s"] = f"started {side}", round(abs(d_start), 2)
        if wrong[k]:
            turn = pose_difference(R[k], here, wl, wj)[1]
            parts, swapped = [], other_side(here)
            for name, idx in (("arm", [0, 1, 2, 3]), ("leg", [4, 5, 6, 7])):   # done with the other arm or leg?
                direct, flipped = group_difference(R[k], here, idx), group_difference(R[k], swapped, idx)
                if direct > T_POSE and flipped < 0.6 * direct:
                    parts.append(f"other {name}")
            parts += [g for g in behind[k] if f"other {g.split()[1]}" not in parts]
            trust = np.minimum(R[k]["trust"], here["trust"])
            for q in np.argsort(-turn * wl):                   # then any single limb that is far off
                covered = any(q in GROUPS[g] for g in parts if g in GROUPS) or f"other {'arm' if q < 4 else 'leg'}" in parts
                if not covered and trust[q] >= 0.5 and turn[q] > (T_LIMB if wl[q] >= 0.75 else 90):
                    parts.append(LIMB_NAMES[q])
            row.update(label="wrong", parts=parts[:4] or watch[k])
        else:
            row.update(label=side or "correct", parts=watch[k])
        rows.append(row)
    for k in range(1, N + 1):                                  # moves she never did, put where they belong in the order
        if k not in when:
            row = {"ref": k, "label": "missing", "ref_start": rt[k][0], "ref_end": rt[k][2], "ref_span": [time_of(k - 1), time_of(k)],
                   "watch": watch[k], "parts": watch[k]}
            if k in passed:
                row["passed_at"] = passed[k]                   # she went past the pose here without stopping
            rows.insert(next((x for x, r in enumerate(rows) if r["ref"] is not None and r["ref"] > k), len(rows)), row)
    return {"offset": offset, "music_offset": music_offset, "lag": lag, "rows": rows, "ref_holds": [time_of(k) for k in range(N + 1)],
            "learner_holds": [b for b in bounds if span[first][0] - 1e-6 <= b <= last + 1e-6], "match_cost": total,
            "marks_not_at_a_stop": [k for k in range(1, N + 1) if not items[index[k]][2]]}


# ----------------------------------------------------------------------------
# 8. Output
# ----------------------------------------------------------------------------
def clock(s):
    return f"{int(s // 60)}:{s % 60:05.2f}"


def detail(row):
    """What is wrong with a move, in a few words."""
    parts = ", ".join(row["parts"])
    timing = f"{row['timing']} by {row['timing_s']:.2f} s" if row.get("timing") else ""
    if row["label"] == "missing":
        return f"watch: {parts}"
    if row["ref"] is None:
        return parts
    if row["label"] == "wrong":
        return f"position: {parts}" + (f"; also {timing}" if timing else "")
    return f"{timing}; watch: {parts}" if timing else ""


def feedback_text(res):
    rows = res["rows"]
    count = lambda label: sum(r["label"] == label for r in rows)
    extra = sum(r["ref"] is None for r in rows)
    out = [f"MOVES: {sum(r['ref'] is not None for r in rows)} in the reference",
           f"  Correct  {count('correct')}", f"  Late     {count('late')}", f"  Early    {count('early')}",
           f"  Wrong    {count('wrong')}" + (f"   ({extra} of them not in the reference)" if extra else ""), f"  Missing  {count('missing')}", ""]
    if res["lag"] is None:
        out.append("OVERALL TIMING: no usable music, so the videos were lined up by movement.")
    else:
        lag, side = res["lag"], "behind" if res["lag"] > 0 else "ahead of"
        verdict = "inside the tolerance" if abs(lag) <= T_ARRIVE else "OUTSIDE the tolerance: consistently off the music"
        out.append(f"OVERALL TIMING: {abs(lag):.2f} s {side} the reference throughout ({verdict}).")
        out.append("  Each move below is judged after removing that overall gap.")
    flagged = [r for r in rows if r["label"] != "correct"]
    out += ["", "FIX THESE (times and left/right are the learner's)" if flagged else "Nothing to fix."]
    for r in flagged:
        when = f"{clock(r['learner_span'][0])}-{clock(r['learner_span'][1])}" if "learner_span" in r else " " * 15
        what = f"move {r['ref']}" if r["ref"] is not None else "not in the reference"
        out.append(f"  {when}  {r['label'].upper():7s} {what}: {detail(r)}")
    return "\n".join(out)


COLOURS = {"correct": (62, 138, 43), "late": (0, 150, 220), "early": (0, 150, 220), "wrong": (108, 37, 214), "missing": (125, 117, 108),
           "not filmed": (200, 196, 190)}     # BGR. "not filmed" came only from a grader that has since been removed


def draw_timeline(res, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.patches as mp
        import matplotlib.pyplot as plt
    except ImportError:
        print("  (matplotlib not installed: skipping timeline.png)")
        return
    rgb = {k: tuple(c / 255 for c in v[::-1]) for k, v in COLOURS.items()}
    off, rh = res["offset"], res["ref_holds"]
    fig, ax = plt.subplots(figsize=(13, 3.4))
    label_of = {r["ref"]: r["label"] for r in res["rows"] if r["ref"]}
    for i in range(1, len(rh)):
        ax.barh(1, rh[i] - rh[i - 1] - 0.02, left=rh[i - 1] + 0.01, height=0.5, edgecolor="k", lw=0.5,
                color=rgb["missing"] if label_of.get(i) == "missing" else "#4c6ef5")
        ax.text((rh[i] + rh[i - 1]) / 2, 1, str(i), ha="center", va="center", color="w", fontsize=9)
    for r in res["rows"]:
        if r.get("learner_span"):
            s, e = r["learner_span"][0] - off, r["learner_span"][1] - off
            ax.barh(0, e - s - 0.02, left=s + 0.01, height=0.5, color=rgb[r["label"]], edgecolor="k", lw=0.5)
            ax.text((s + e) / 2, 0, str(r["ref"] or "+"), ha="center", va="center", color="w", fontsize=9)
            if r["ref"]:
                ax.plot([rh[r["ref"]], e], [0.75, 0.25], color=rgb[r["label"]], lw=1.2)
    ax.set_yticks([0, 1]); ax.set_yticklabels(["learner", "reference"]); ax.set_ylim(-0.5, 1.5)
    ax.set_xlabel(f"time in the reference video (s). Learner shifted by {off:.2f} s. Numbers are reference moves; + is an added move.")
    ax.legend(handles=[mp.Patch(color=rgb[k], label=k) for k in ("correct", "late", "wrong", "missing")], ncol=4,
              loc="upper center", bbox_to_anchor=(0.5, 1.25), frameon=False)
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)


class FrameReader:
    """Reads a video forwards, one frame at a time, resized to a fixed height."""

    def __init__(self, path, height, flip=False):
        import cv2
        self.cv2, self.cap, self.height, self.at, self.frame = cv2, cv2.VideoCapture(str(path)), height, -1, None
        self.flip = flip
        self.get(0)
        self.scale = height / self.raw_height

    def get(self, index):
        while self.at < index:
            ok, f = self.cap.read()
            if not ok:
                break
            self.at, self.raw_height = self.at + 1, f.shape[0]
            self.frame = self.cv2.resize(f, (int(round(f.shape[1] * self.height / f.shape[0] / 2)) * 2, self.height))
            if self.flip:                                      # show the video left-right flipped
                self.frame = self.cv2.flip(self.frame, 1)
        return self.frame


def side_by_side_frames(ref_path, lrn_path, ref, lrn, raw_ref, raw_lrn, res, height=960, fps=30, flip_learner=False):
    """Frames showing both dancers side by side, lined up, with each move's label and the limbs to watch."""
    import cv2
    FA, FB = FrameReader(ref_path, height), FrameReader(lrn_path, height, flip=flip_learner)
    off, rh, lh = res["offset"], res["ref_holds"], res["learner_holds"]
    by_ref = {r["ref"]: r for r in res["rows"] if r["ref"]}
    spans = [r for r in res["rows"] if r.get("learner_span")]
    t0, t1 = max(0.0, min(rh[0], lh[0] - off) - 0.5), max(rh[-1], lh[-1] - off) + 0.5
    wa, w = FA.frame.shape[1], FA.frame.shape[1] + FB.frame.shape[1]
    font, bar_h = cv2.FONT_HERSHEY_SIMPLEX, 92
    flip = {"left arm": "right arm", "right arm": "left arm", "left leg": "right leg", "right leg": "left leg"}

    def mark(img, kp, scale, groups):
        for g in groups:
            pts = [tuple(int(v * scale) for v in kp[k, :2]) for k in GROUP_KEYPOINTS[g]]
            for a, b in zip(pts, pts[1:]):
                cv2.line(img, a, b, (0, 225, 255), 6, cv2.LINE_AA)
            for p in pts:
                cv2.circle(img, p, 10, (0, 225, 255), -1, cv2.LINE_AA)
                cv2.circle(img, p, 11, (0, 0, 0), 2, cv2.LINE_AA)

    def groups_of(row):
        gs = []
        for p in row.get("parts", []):
            if p in GROUP_KEYPOINTS:
                gs.append(p)
            elif p.startswith("other "):
                gs += [g for g in GROUPS if g.endswith(p.split()[1])]
            else:
                gs += [g for g, idx in GROUPS.items() if p in [LIMB_NAMES[k] for k in idx]]
        return list(dict.fromkeys(gs))

    def write(bar, x, colour, title, small=""):
        room = (wa if x == 0 else w - wa) - 28
        if colour is not None:
            cv2.rectangle(bar, (x, 0), (x + room + 28, bar_h), colour, -1)
        for text, y, size in ((title, 38, 0.95), (small, 74, 0.68)):
            size = min(size, size * room / max(cv2.getTextSize(text, font, size, 2)[0][0], 1))    # shrink long lines to fit
            cv2.putText(bar, text, (x + 14, y), font, size, (255, 255, 255), 2, cv2.LINE_AA)

    def frames():
        for T in np.arange(t0, t1, 1 / fps):
            ia = ref.index(min(max(T, ref.t[0]), ref.t[-1]))
            ib = lrn.index(min(max(T + off, lrn.t[0]), lrn.t[-1]))
            L, R = FA.get(ia).copy(), FB.get(ib).copy()
            i = next((k for k in range(1, len(rh)) if rh[k - 1] <= T < rh[k]), None)
            row = next((r for r in spans if r["learner_span"][0] <= T + off < r["learner_span"][1]), None)
            bar = np.full((bar_h, w, 3), 30, np.uint8)
            write(bar, 0, None, f"REFERENCE: move {i}" if i else "REFERENCE", f"video time {clock(ref.t[ia])}")
            if i and by_ref.get(i, {}).get("label") == "missing":
                write(bar, wa, COLOURS["missing"], f"MISSING: move {i}", detail(by_ref[i]))
            elif row:
                if row["label"] != "correct":
                    gs = groups_of(row)
                    mark(R, raw_lrn[ib], FB.scale, gs)
                    if row["ref"] and row["ref"] == i:
                        mark(L, raw_ref[ia], FA.scale, [flip[g] for g in gs] if res.get("reference_mirrored") else gs)
                title = row["label"].upper() + (f": move {row['ref']}" if row["ref"] else ": not in the reference")
                write(bar, wa, COLOURS[row["label"]], title, detail(row) or f"video time {clock(lrn.t[ib])}")
            else:
                write(bar, wa, None, "LEARNER", f"video time {clock(lrn.t[ib])}")
            yield np.vstack([bar, np.hstack([L, R])])
    return frames(), (w, height + bar_h), t0, t1


def write_video(path, frames, size, fps, audio=None, sr=22050):
    """H.264 video with sound if PyAV can do it, otherwise a silent file through OpenCV."""
    w, h = size
    try:
        import av
    except ImportError:
        av = None
    if av is not None:
        with av.open(str(path), "w") as c:
            vs = c.add_stream("libx264", rate=fps)
            vs.width, vs.height, vs.pix_fmt = w, h, "yuv420p"
            sound = c.add_stream("aac", rate=sr) if audio is not None and len(audio) else None
            for img in frames:
                for pkt in vs.encode(av.VideoFrame.from_ndarray(np.ascontiguousarray(img), format="bgr24")):
                    c.mux(pkt)
            for pkt in vs.encode():
                c.mux(pkt)
            if sound is not None:
                fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(audio, dtype=np.float32).reshape(1, -1), format="fltp", layout="mono")
                fr.sample_rate = sr
                for pkt in sound.encode(fr):
                    c.mux(pkt)
                for pkt in sound.encode():
                    c.mux(pkt)
        return
    import cv2
    print("  (PyAV not installed: side_by_side.mp4 has no sound)")
    wr = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    for img in frames:
        wr.write(img)
    wr.release()


def main():
    ap = argparse.ArgumentParser(description="Compare a learner's dance video with a reference video.")
    ap.add_argument("reference"); ap.add_argument("learner")
    ap.add_argument("--marks", help="text file with the reference's move boundaries, e.g. lines like '1. 0.26-0.71 s'")
    ap.add_argument("--out", default="dance_results")
    ap.add_argument("--no-video", action="store_true", help="skip side_by_side.mp4")
    for who in ("reference", "learner"):
        ap.add_argument(f"--{who}-camera", choices=["selfie", "rear"],
                        help=f"which phone camera filmed the {who}. If the two differ, the learner's video is flipped "
                             "left-right to match the reference. Leave both out to let the script work it out.")
    args = ap.parse_args()
    ref_path, lrn_path, out = Path(args.reference), Path(args.learner), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = []
    for p in (ref_path, lrn_path):
        kp_file = p.with_name(p.stem + "_keypoints.npy")
        if not kp_file.exists():
            raise SystemExit(f"Missing {kp_file.name}. Run: python pose_test.py {p.name}")
        times, audio, sr = read_times_and_audio(p)
        K = np.load(kp_file)
        if len(K) != len(times):
            raise SystemExit(f"{p.name}: {len(K)} keypoint frames but {len(times)} video frames. Re-run pose_test.py without --step.")
        data.append((K, times, audio, sr))
    (Ka, ta, ya, sr), (Kb, tb, yb, _) = data

    print("Lining up the music...")
    music_offset, score = audio_offset(ya, yb, sr) if ya is not None and yb is not None else (None, 0.0)
    print(f"  music in the learner's video starts {music_offset:.3f} s later (match {score:.2f})" if music_offset is not None
          else "  no reliable music match: lining up by movement")

    marks = read_marks(args.marks) if args.marks else None
    cameras = (args.reference_camera, args.learner_camera)
    if (cameras[0] is None) != (cameras[1] is None):
        raise SystemExit("Give both --reference-camera and --learner-camera, or neither.")
    flip_learner = cameras[0] is not None and cameras[0] != cameras[1]
    if flip_learner:                                           # different cameras: flip the learner to match
        import cv2
        width = cv2.VideoCapture(str(lrn_path)).read()[1].shape[1]
        Kb = Kb.copy()
        Kb[:, :, 0] = (width - 1) - Kb[:, :, 0]
        Kb = Kb[:, SWAP_KEYPOINTS]
        print("  different cameras: the learner's video is flipped left-right to match the reference")
    lrn = Dancer(Kb, tb)
    best = None
    for mirrored in ((False,) if cameras[0] is not None else (False, True)):   # cameras not given: try both ways round
        ref = Dancer(Ka, ta, mirrored=mirrored)
        res = compare(ref, lrn, marks, music_offset)
        if best is None or res["match_cost"] < best[0]["match_cost"]:
            best = (res, ref, mirrored)
    res, ref, mirrored = best
    res["reference_mirrored"], res["learner_flipped"], res["cameras"] = mirrored, flip_learner, cameras
    if cameras[0] is None:
        print("  the learner copied the reference " + ("as a mirror image" if mirrored else "the same way round"))
    if res["marks_not_at_a_stop"]:
        print("  note: the reference does not actually stop at the end of move(s) " + ", ".join(map(str, res["marks_not_at_a_stop"])))

    text = feedback_text(res)
    print("\n" + text + "\n")
    (out / "feedback.txt").write_text(text + "\n")
    (out / "results.json").write_text(json.dumps(res, indent=1, default=float))
    draw_timeline(res, out / "timeline.png")
    if not args.no_video:
        print("Rendering side_by_side.mp4...")
        frames, size, t0, t1 = side_by_side_frames(ref_path, lrn_path, ref, lrn, Ka, Kb, res, flip_learner=flip_learner)
        sound = ya[int(t0 * sr):int(t1 * sr)] if ya is not None else None     # the reference's music
        write_video(out / "side_by_side.mp4", frames, size, 30, sound, sr)
    print(f"Done. Results are in {out}")


if __name__ == "__main__":
    main()
