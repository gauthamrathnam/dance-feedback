"""sanity_tests.py: check dance_compare.py against mistakes whose answer is known.

Usage
    python sanity_tests.py REFERENCE_VIDEO [--marks marks.txt]

Each test builds a fake learner from the reference's own keypoints, with one known
change (a delay, an arm that never moves, a move cut out, a move repeated...). The
comparison should report that change and nothing else. Where a change cannot help
spilling into the next move, the comment beside the test says so.

These tests check the logic. The fake learners have the reference dancer's own body
and style, so they say nothing about how well a different person is judged.
"""
import argparse
from pathlib import Path

import numpy as np

import dance_compare as dc

FPS = 30.0


def warp(K, t, source_time):
    """A learner whose frame at time t[i] shows what the reference did at source_time[i]."""
    out = np.empty((len(source_time),) + K.shape[1:])
    for j in range(K.shape[1]):
        for c in range(K.shape[2]):
            out[:, j, c] = np.interp(source_time, t, K[:, j, c])
    return out


def delayed(K, t, holds, first, last, delay):
    """Moves first..last all happen `delay` seconds late; the dancer catches up during the next move."""
    a, b = holds[first - 1], holds[last]                       # the delay starts in pose first-1 and ends after pose last
    c = holds[last + 1] if last + 1 < len(holds) else t[-1]
    src = t.copy()
    src[(t >= a) & (t < a + delay)] = a                        # waits in the pose
    m = (t >= a + delay) & (t < b + delay)
    src[m] = t[m] - delay                                      # does the moves late
    m = (t >= b + delay) & (t < c)
    src[m] = b + (t[m] - b - delay) * (c - b) / (c - b - delay)    # hurries through the next move
    return warp(K, t, src), t


def frozen(K, t, holds, move, joints):
    """The given joints stay where they were during one move, then rejoin the dance during the next."""
    out = K.copy()
    a, b = holds[move - 1], holds[move]
    c = holds[move + 1] if move + 1 < len(holds) else t[-1]
    ia = int(np.argmin(np.abs(t - a)))
    hip = lambda i: (K[i, 11, :2] + K[i, 12, :2]) / 2
    for i in np.where((t > a) & (t < c))[0]:
        stay = K[ia, joints, :2] - hip(ia) + hip(i)            # same place relative to the hips
        mix = 0.0 if t[i] <= b else (t[i] - b) / (c - b)       # 0 = frozen, 1 = back with the dance
        out[i, joints, :2] = (1 - mix) * stay + mix * K[i, joints, :2]
    return out, t


def cut_out(K, t, holds, first, last):
    """Moves first..last are not danced: the dancer waits in the pose before them, then carries on in time."""
    a, b = holds[first - 1], holds[last]
    src = t.copy()
    fade = 0.25                                                # slides into the next pose at the end of the wait
    m = (t >= a) & (t < b)
    src[m] = a
    out = warp(K, t, src)
    for i in np.where((t >= b - fade) & (t < b))[0]:
        mix = (t[i] - (b - fade)) / fade
        ib = int(np.argmin(np.abs(t - b)))
        out[i, :, :2] = (1 - mix) * out[i, :, :2] + mix * K[ib, :, :2]
    return out, t


def repeated(K, t, holds, first, last):
    """Moves first..last are danced twice in a row. Everything after is late by their length."""
    a, b = holds[first - 1], holds[last]
    extra = b - a
    t2 = np.arange(0, t[-1] + extra, 1 / FPS)
    out = warp(K, t, np.where(t2 < b, t2, t2 - extra))
    # the pose at the end of the first pass is not quite the pose the second pass starts from: carry the
    # small difference over and let it fade out during the first repeated move, so nothing jumps
    ia, ib = int(np.argmin(np.abs(t - a))), int(np.argmin(np.abs(t - b)))
    step = K[ib, :, :2] - K[ia, :, :2]
    fade = holds[first] - a
    for i in np.where((t2 >= b) & (t2 < b + fade))[0]:
        out[i, :, :2] += step * (1 - (t2[i] - b) / fade)
    return out, t2, extra


def other_leg(K, t, a, b):
    """Between two times the legs are swapped (left leg does what the right should, and the reverse)."""
    out = K.copy()
    for i in np.where((t > a) & (t < b))[0]:
        centre = (K[i, 11, 0] + K[i, 12, 0]) / 2
        mix = min(1.0, (t[i] - a) / 0.15, (b - t[i]) / 0.15)   # eases in and out so nothing jumps
        for left, right in ((11, 12), (13, 14), (15, 16)):
            swapped_left, swapped_right = K[i, right, :2].copy(), K[i, left, :2].copy()
            swapped_left[0], swapped_right[0] = 2 * centre - swapped_left[0], 2 * centre - swapped_right[0]
            out[i, left, :2] = (1 - mix) * K[i, left, :2] + mix * swapped_left
            out[i, right, :2] = (1 - mix) * K[i, right, :2] + mix * swapped_right
            out[i, left, 2], out[i, right, 2] = K[i, right, 2], K[i, left, 2]
    return out, t


def no_stop(K, t, holds, pose, width=0.3, speed=3.0):
    """The dancer does not settle in one pose: the stretch around it runs `speed` times faster, made up in the next pose."""
    a, nxt = holds[pose], holds[pose + 1]
    saved = width - width / speed
    src = t.copy()
    m = (t >= a - width / 2) & (t < a - width / 2 + width / speed)
    src[m] = a - width / 2 + (t[m] - (a - width / 2)) * speed  # rushes through the pose
    m = (t >= a - width / 2 + width / speed) & (t < nxt - saved)
    src[m] = t[m] + saved                                      # then runs early
    m = (t >= nxt - saved) & (t < nxt)
    src[m] = nxt                                               # and waits in the next pose
    return warp(K, t, src), t


def run(ref, marks, K, t, offset=0.0):
    return dc.compare(ref, dc.Dancer(K, t), marks, offset)


def summary(res):
    rows = res["rows"]
    out = []
    for r in rows:
        if r["label"] == "correct":
            continue
        who = f"move {r['ref']}" if r["ref"] is not None else "added move"
        detail = r["label"] if r["label"] in ("wrong", "missing") else f"{r['timing']} {r['timing_s']:.2f}"
        if r["label"] == "wrong" and r["ref"] is not None:
            detail += " (" + ", ".join(r["parts"]) + ")"
        out.append(f"{who}: {detail}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reference")
    ap.add_argument("--marks")
    args = ap.parse_args()
    p = Path(args.reference)
    K = np.load(p.with_name(p.stem + "_keypoints.npy")).astype(float)
    t, _, _ = dc.read_times_and_audio(p)
    marks = dc.read_marks(args.marks) if args.marks else None
    ref = dc.Dancer(K, t)
    items = dc.reference_poses(ref, marks)
    holds = [T for T, number, _ in items if number is not None]
    n = len(holds) - 1
    print(f"{n} moves in the reference. Poses at {np.round(holds, 2).tolist()}")
    passed = total = 0

    def check(name, res, expect, lag=None):
        nonlocal passed, total
        got = summary(res)
        flagged = {int(g.split()[1].rstrip(":")) for g in got if g.startswith("move")}
        added = sum(g.startswith("added") for g in got)
        ok = expect(flagged, added, res)
        if lag is not None:
            ok = ok and res["lag"] is not None and abs(res["lag"] - lag) <= 0.03
        total += 1
        passed += ok
        print(f"\n[{'PASS' if ok else 'FAIL'}] {name}\n       overall lag {res['lag']:+.2f} s; flags: {'; '.join(got) if got else 'none'}")

    rng = np.random.default_rng(0)
    check("same video: nothing should be flagged", run(ref, marks, K, t), lambda f, a, r: not f and not a, 0.0)
    check("whole dance 0.20 s late: overall lag 0.20, no single move flagged",
          run(ref, marks, np.concatenate([np.repeat(K[:1], 6, 0), K])[:len(K)], t), lambda f, a, r: not f and not a, 0.20)
    scale = K.copy(); scale[:, :, :2] = scale[:, :, :2] * 0.6 + 150
    check("dancer smaller and elsewhere in the frame: nothing flagged", run(ref, marks, scale, t), lambda f, a, r: not f and not a, 0.0)
    noisy = K.copy(); noisy[:, :, :2] += rng.normal(0, 4, noisy[:, :, :2].shape)
    check("keypoints jittered by 4 px: nothing flagged", run(ref, marks, noisy, t), lambda f, a, r: not f and not a, 0.0)
    for delay in (0.10, 0.20, 0.30):
        for first in (2, 6, 10):
            last = first + 2
            Kd, td = delayed(K, t, holds, first, last, delay)
            want = set(range(first, last + 1)) if delay > dc.T_ARRIVE else set()
            check(f"moves {first}-{last} late by {delay:.2f} s: " + ("those moves flagged" if want else "inside the tolerance, nothing flagged"),
                  run(ref, marks, Kd, td), lambda f, a, r, want=want, nxt=last + 1: (f - {nxt}) == want and not a)
    arms = {"left arm": [7, 9], "right arm": [8, 10]}
    for move in range(1, n):
        i = [x for x, (_, number, _) in enumerate(items) if number == move][0]
        i0 = [x for x, (_, number, _) in enumerate(items) if number == move - 1][0]
        turn, _ = dc.limb_change(ref.pose(items[i0][0]), ref.pose(items[i][0]))
        watch = [g for g in dc.groups_by_movement(turn) if g in arms]
        if len(watch) != 1 or ref.seen[ref.index(items[i][0])][arms[watch[0]]].min() == 0:
            continue                                           # only moves that are about one clearly seen arm
        Kf, tf = frozen(K, t, holds, move, arms[watch[0]])
        # the arm rejoins the dance during the next move, so that one may pick up a timing flag
        check(f"{watch[0]} never moves in move {move}: move {move} must not be called correct", run(ref, marks, Kf, tf),
              lambda f, a, r, move=move: move in f and f <= {move, move + 1} and not a)
    legs = [k for k in range(1, n) if any(g.endswith("leg") for g in next(r for r in run(ref, marks, K, t)["rows"] if r["ref"] == k)["watch"])]
    for move in legs[:1]:
        base = {r["ref"]: r for r in run(ref, marks, K, t)["rows"]}    # swap from when the move starts until the next one has landed
        Ko, to = other_leg(K, t, base[move]["ref_start"] - 0.1, base[move + 1]["ref_end"] + 0.1 if move + 1 in base else t[-1])
        check(f"move {move} danced on the other leg: move {move} wrong, other leg", run(ref, marks, Ko, to),
              lambda f, a, r, move=move: f == {move} and not a and "other leg" in next(x for x in r["rows"] if x["ref"] == move)["parts"])
    for first in (6, 9, 11):
        Kc, tc = cut_out(K, t, holds, first, first + 1)
        # the second move returns to the pose she is already standing in, so it may or may not be counted
        check(f"moves {first} and {first + 1} not danced: move {first} missing", run(ref, marks, Kc, tc),
              lambda f, a, r, first=first: first in f and f <= {first, first + 1} and not a and
              next(x for x in r["rows"] if x["ref"] == first)["label"] == "missing")
    for first in (9, 11):
        Kr, tr, extra = repeated(K, t, holds, first, first + 1)
        # if the two moves after them are the same poses again, the copy danced on time counts and the late one is the added one
        check(f"moves {first} and {first + 1} danced twice: two added moves, and the moves after them late by {extra:.2f} s", run(ref, marks, Kr, tr),
              lambda f, a, r, first=first, extra=extra: a == 2 and set(range(13, n + 1)) <= f <= set(range(first + 2, n + 1)) and
              all(x["label"] == "late" and abs(x["timing_s"] - extra) < 0.05 for x in r["rows"] if x["ref"] in f))
    for pose in (6, 9, 12):
        Kn, tn = no_stop(K, t, holds, pose)
        check(f"pose {pose} rushed through, not held: move {pose} not reported missing or wrong", run(ref, marks, Kn, tn),
              lambda f, a, r, pose=pose: not a and all(x["label"] not in ("missing", "wrong") for x in r["rows"]))
    print(f"\n{passed} of {total} tests passed")


if __name__ == "__main__":
    main()
