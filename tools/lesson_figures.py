"""lesson_figures.py: draw the pictures used in docs/lessons, from the dance's own data.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\lesson_figures.py

Writes PNG files to docs/lessons/figures/. Every picture is drawn from the track files, the
golden results and the planted-case scorecard, so re-running it after a change shows the new truth.
Only stick figures are drawn. No video frame of any person is used.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare as dc, stress, synth  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT  # noqa: E402

OUT = ROOT / "docs" / "lessons" / "figures"
INK, SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BONES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
JOINT_NAMES = {5: "5 left shoulder", 6: "6 right shoulder", 7: "7 left elbow", 8: "8 right elbow", 9: "9 left wrist", 10: "10 right wrist",
               11: "11 left hip", 12: "12 right hip", 13: "13 left knee", 14: "14 right knee", 15: "15 left ankle", 16: "16 right ankle"}

plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT,
                     "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": AXIS, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "figure.dpi": 150, "savefig.bbox": "tight", "savefig.facecolor": "white"})


def stick(ax, xy, colour, label=None, width=2.0):
    """Draw one stick figure from 17 keypoints (x, y). y grows downwards, as in a picture."""
    for a, b in BONES:
        ax.plot([xy[a, 0], xy[b, 0]], [xy[a, 1], xy[b, 1]], color=colour, linewidth=width, solid_capstyle="round")
    ax.scatter(xy[5:, 0], xy[5:, 1], s=14, color=colour, zorder=3)
    head = np.linalg.norm(xy[5] - xy[6]) * 0.38
    ax.add_patch(plt.Circle(xy[0], head, fill=False, color=colour, linewidth=width))
    if label:
        ax.plot([], [], color=colour, linewidth=width, label=label)


def bare(ax):
    ax.set_aspect("equal")
    ax.invert_yaxis()
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", (OUT / name).relative_to(ROOT))


def main():
    dance = load_dance("dance1")
    ref, l1 = dance.reference_track(), dance.learner_track("L1")
    marks = dc.read_marks(dance.marks_path())
    holds = stress.reference_holds(dc, ref, marks)
    R, L = dc.Dancer(ref.keypoints, ref.times), dc.Dancer(l1.keypoints, l1.times)
    golden = json.loads((ROOT / "tests" / "golden" / "dance1_L1_marks_16.json").read_text())

    # 1. The 17 keypoints of one frame
    i = 100
    fig, ax = plt.subplots(figsize=(4.6, 6.2))
    stick(ax, ref.keypoints[i, :, :2], BLUE)
    for j, name in JOINT_NAMES.items():
        x, y = ref.keypoints[i, j, :2]
        left = j % 2 == 1                                   # odd numbers are the dancer's left, which is on the right of a selfie
        ax.annotate(name, (x, y), xytext=(14 if left else -14, 0), textcoords="offset points", ha="left" if left else "right",
                    va="center", fontsize=8, color=SOFT)
    ax.set_title(f"Reference, frame {i} ({ref.times[i]:.2f} s): the joints the pose model reports")
    ax.set_xlabel("x (pixels from the left edge)"); ax.set_ylabel("y (pixels from the top edge)")
    ax.margins(0.35, 0.08); bare(ax)
    save(fig, "01_keypoints.png")

    # 2. The same moment for two dancers, before and after making them comparable
    T = holds[7]
    ri, li = R.index(T), L.index(T + golden["offset"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(8.6, 4.6))
    stick(a, ref.keypoints[ri, :, :2], BLUE, "reference"); stick(a, l1.keypoints[li, :, :2], ORANGE, "learner 1")
    a.set_title("As filmed: positions in pixels"); a.set_xlabel("x (pixels)"); a.set_ylabel("y (pixels)")
    stick(b, R.P[ri], BLUE, "reference"); stick(b, L.P[li], ORANGE, "learner 1")
    b.set_title("Hips at (0, 0), torso length = 1"); b.set_xlabel("x (torso lengths)"); b.set_ylabel("y (torso lengths)")
    for ax in (a, b):
        bare(ax); ax.legend(frameon=False, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.32)); ax.margins(0.15)
    fig.suptitle(f"End of move 7 (reference {T:.2f} s, learner 1 {T + golden['offset']:.2f} s)", x=0.02, ha="left", fontsize=10, color=SOFT)
    save(fig, "02_same_pose_two_dancers.png")

    # 3. Speed of the body, and where it dips
    stops = R.stops()
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    for m in marks:
        ax.axvline(m, color=GRID, linewidth=1, zorder=0)
    ax.plot(R.t, R.speed, color=BLUE, linewidth=2)
    ax.scatter(stops, R.speed[[R.index(s) for s in stops]], s=36, color=ORANGE, zorder=3, edgecolor="white", linewidth=1.5)
    k = R.index(2.11)
    ax.annotate("no dip at the 2.11 s mark: move 4\nflows straight into move 5", (2.11, R.speed[k]), xytext=(2.35, R.speed.max() * 0.93),
                fontsize=8, color=SOFT, arrowprops=dict(arrowstyle="-", color=AXIS))
    ax.annotate("a stop: the speed dips", (stops[0], R.speed[R.index(stops[0])]), xytext=(0.8, 0.04), fontsize=8, color=SOFT,
                arrowprops=dict(arrowstyle="-", color=AXIS))
    ax.set_title("Reference: how fast the body is moving. Orange dots are the stops the tool finds.")
    ax.set_xlabel("time in the reference video (s). Grey lines are the choreographer's 17 marks."); ax.set_ylabel("speed (torso lengths per second)")
    ax.set_ylim(0, None); ax.set_xlim(0, R.t[-1])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    save(fig, "03_speed_and_stops.png")

    # 4. One limb far off, hidden by the average
    move = 7
    Kf, _ = synth.limb_off_at_end(ref.keypoints, ref.times, holds, move, "left leg", 90)
    F = dc.Dancer(Kf, ref.times)
    before, target, here = R.pose(holds[move - 1]), R.pose(holds[move]), F.pose(holds[move])
    wl, wj, _ = dc.focus_of(before, target)
    average, per_limb = dc.pose_difference(target, here, wl, wj)
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 4.2), gridspec_kw={"width_ratios": [1, 1.5], "wspace": 0.45})
    stick(a, R.P[R.index(holds[move])], BLUE, "reference"); stick(a, F.P[F.index(holds[move])], ORANGE, "left leg 90° off")
    a.set_title("The two poses"); bare(a); a.axis("off"); a.legend(frameon=False, loc="lower center", ncol=1, bbox_to_anchor=(0.5, -0.2))
    y = np.arange(8)[::-1]
    b.barh(y, per_limb, height=0.55, color=BLUE)
    for yy, v in zip(y, per_limb):
        b.text(v + 1.5, yy, f"{v:.0f}°", va="center", fontsize=8, color=INK)
    b.axvline(dc.T_POSE, color=INK, linewidth=1, linestyle=(0, (4, 3)))
    b.text(dc.T_POSE + 1, 7.7, f"tolerance {dc.T_POSE:.0f}°", fontsize=8, color=INK, va="bottom")
    b.axvline(average, color=ORANGE, linewidth=2)
    b.text(average + 1, 8.25, f"the average the base compares with it: {average:.1f}°", fontsize=8, color=INK, va="bottom")
    b.set_yticks(y); b.set_yticklabels(dc.LIMB_NAMES); b.set_xlim(0, 100); b.set_ylim(-0.6, 8.9)
    b.set_xlabel("difference from the reference at the end of move 7 (degrees)")
    b.set_title("Per limb: two are 89° off. Averaged: under the tolerance.")
    b.xaxis.grid(True, color=GRID); b.set_axisbelow(True)
    for side in ("top", "right", "left"):
        b.spines[side].set_visible(False)
    b.tick_params(axis="y", length=0)
    save(fig, "04_one_limb_hidden_by_average.png")

    # 5. The base's scorecard on planted mistakes
    card = json.loads((ROOT / "tests" / "golden" / "stress_dance1_base.json").read_text())
    rows = [(k.split(": ", 1)[1], right, n) for k, (right, n) in card["by_kind"].items() if k.startswith("mistake")]
    rows.sort(key=lambda r: r[1] / r[2])
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    y = np.arange(len(rows))
    ax.barh(y, [100] * len(rows), height=0.55, color=GRID)
    ax.barh(y, [100 * right / n for _, right, n in rows], height=0.55, color=BLUE)
    for yy, (_, right, n) in zip(y, rows):
        ax.text(102, yy, f"{right} of {n}", va="center", fontsize=8, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([name for name, _, _ in rows]); ax.set_xlim(0, 118); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("planted mistakes the frozen base flags correctly (%)")
    total = card["total"]["mistake"]
    ax.set_title(f"Frozen base on planted mistakes, dance 1: {total[0]} of {total[1]} caught")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, "05_scorecard_base.png")


if __name__ == "__main__":
    main()
