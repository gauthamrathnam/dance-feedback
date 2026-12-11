"""make_report_figures.py: draw the figures of the final report from the saved results.

Usage
    python make_report_figures.py EVALUATION_FOLDER DATA_FOLDER OUT_FOLDER

EVALUATION_FOLDER  evaluation.json and results_L1.json ... results_L4.json, written by evaluate_all.py
DATA_FOLDER        IMG_1457.mov and IMG_1457_keypoints.npy, for the picture of the pose model's output
OUT_FOLDER         receives
    fig1_pipeline.png         the steps of the tool
    fig2_pose_and_stops.png   the pose model's output, and the stops found in the reference's body speed
    fig3_results.png          learner 1 move by move, and every learner's arrival times against the music
    fig4_tolerances.png       how the number of flagged moves changes with the two tolerances
    moves_L1.png ... moves_L4.png   the move chart of each learner

Widths follow the IEEE conference template: 3.5 in for one column, 7.16 in for the full page width.
Colours mean the same thing in every figure: blue = the reference, green = right or on time,
amber = late or early, magenta = wrong. Each colour is doubled by a shape, a hatch or a dash, so the
figures still read in grey or with a colour-vision deficiency.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle

ONE_COLUMN, FULL_WIDTH = 3.5, 7.16
BASE, SMALL, TICK = 9, 8, 7                      # titles and axis labels, legends and notes, tick labels (points)
BLUE, GREEN, AMBER, MAGENTA = "#3b5bdb", "#2a7d3a", "#dd9a00", "#d6246e"
GREY, DARK = "#8a8a8a", "#333333"
LEARNERS = ["L1", "L2", "L3", "L4"]
DASH = (0, (3, 1.6))


def style():
    """The same look for every figure (plain matplotlib settings)."""
    plt.rcParams.update({
        "font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE, "legend.fontsize": SMALL,
        "xtick.labelsize": TICK, "ytick.labelsize": TICK, "axes.titlelocation": "left", "axes.titleweight": "regular",
        "axes.spines.top": False, "axes.spines.right": False, "xtick.direction": "out", "ytick.direction": "out",
        "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight", "savefig.pad_inches": 0.03, "pdf.fonttype": 42, "ps.fonttype": 42,
        "hatch.linewidth": 0.7,
    })


def letter(ax, text, dx=-0.02, dy=1.03):
    """A bold panel letter just outside the top-left corner of a panel."""
    ax.text(dx, dy, text, transform=ax.transAxes, fontsize=BASE + 1, fontweight="bold", ha="right", va="bottom")


# ---------------------------------------------------------------------------------------------
# The move chart: reference on top, learner below, one box per move
# ---------------------------------------------------------------------------------------------
def move_chart(ax, res, t_start=0.30):
    """Boxes show position (right or wrong), lines show timing (on time, or late or early).

    A box runs from one stop to the next. The learner is drawn on the song's clock with the learner's
    usual gap removed. Each line joins the moment the reference arrives at a pose to the moment the
    learner does, so a line that runs straight down means the learner arrived on time. t_start is the
    tool's tolerance for the start of a move, used for the line that joins the two starting points.
    """
    off, gap, missing = res["offset"], 0.012, False
    for row in res["rows"]:
        rs, ls, number = row.get("ref_span"), row.get("learner_span"), row.get("ref")
        wrong, off_time = row["label"] == "wrong", row.get("timing_s") is not None
        if rs:
            a, b = rs
            if number == 1:
                a = row["ref_start"]                              # move 1 starts at the first measured movement
            ax.add_patch(Rectangle((a + gap, 1.75), b - a - 2 * gap, 0.5, fc=BLUE, ec="black", lw=0.5))
            ax.text((a + b) / 2, 2.0, str(number), ha="center", va="center", color="white", fontsize=TICK)
        if ls:
            a, b = ls
            if number == 1:
                a = row["learner_start"]
            a, b = a - off, b - off
            ax.add_patch(Rectangle((a + gap, 0.75), b - a - 2 * gap, 0.5, fc=MAGENTA if wrong else GREEN, ec="none"))
            if wrong:                                              # hatch = wrong, for readers who cannot use the colour
                ax.add_patch(Rectangle((a + gap, 0.75), b - a - 2 * gap, 0.5, fc="none", ec="white", lw=0, hatch="////"))
            ax.add_patch(Rectangle((a + gap, 0.75), b - a - 2 * gap, 0.5, fc="none", ec="black", lw=0.5))
            ax.text((a + b) / 2, 1.0, str(number) if number else "+", ha="center", va="center", color="white", fontsize=TICK,
                    bbox=dict(fc=MAGENTA, ec="none", pad=0.8) if wrong else None)
            if rs:                                                 # the line joins the two arrivals, which is what the timing label judges
                ax.plot([row["ref_end"], row["learner_end"] - off], [1.75, 1.25], color=AMBER if off_time else GREEN, lw=1.3,
                        ls=DASH if off_time else "-", solid_capstyle="round")
        elif rs:                                                   # a reference move the learner never did: a stub that ends in a cross
            missing = True
            ax.plot([rs[1], rs[1]], [1.75, 1.56], color=DARK, lw=0.9)
            ax.plot(rs[1], 1.5, marker="x", ms=4.6, mec=DARK, mew=1.2)
    first = next(row for row in res["rows"] if row.get("ref") == 1)
    if first.get("learner_span"):
        late_start = abs(first.get("d_start") or 0) > t_start
        ax.plot([first["ref_start"], first["learner_start"] - off], [1.75, 1.25], color=AMBER if late_start else GREEN, lw=1.3,
                ls=DASH if late_start else "-", solid_capstyle="round")
    spans = [row["learner_span"] for row in res["rows"] if row.get("learner_span")]
    left = min(first["ref_start"], (first["learner_start"] if first.get("learner_span") else spans[0][0]) - off, spans[0][0] - off)
    ax.set_xlim(min(0.1, left - 0.15), max(8.75, max(b for _, b in spans) - off + 0.2))
    ax.set_ylim(0.6, 2.4)
    ax.set_yticks([1, 2])
    ax.set_yticklabels(["learner", "reference"], fontsize=SMALL)
    ax.set_xticks(range(int(np.ceil(ax.get_xlim()[0])), int(ax.get_xlim()[1]) + 1))
    ax.set_xlabel("time in the song clip (s)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    handles = [Patch(fc=GREEN, ec="black", lw=0.5, label="right move"),
               Patch(fc=MAGENTA, ec="white", lw=0, hatch="////", label="wrong or added (+) move"),
               Line2D([0], [0], color=GREEN, lw=1.6, label="on time"),
               Line2D([0], [0], color=AMBER, lw=1.6, ls=DASH, label="late or early")]
    if missing:
        handles.append(Line2D([0], [0], color=DARK, lw=0.9, marker="x", ms=4.6, mec=DARK, mew=1.2, label="missing move"))
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=len(handles), handlelength=1.6,
              columnspacing=1.2, borderaxespad=0.2)


def figure_moves(res, name):
    """One learner's move chart on its own, at the full page width."""
    fig, ax = plt.subplots(figsize=(FULL_WIDTH, 1.9))
    move_chart(ax, res)
    ax.set_title(name, pad=19)
    return fig


# ---------------------------------------------------------------------------------------------
# Fig. 1: the steps of the tool
# ---------------------------------------------------------------------------------------------
def figure_pipeline():
    fig, ax = plt.subplots(figsize=(ONE_COLUMN, 3.4))
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.99)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    tint, plain = "#e3e9fb", "#efefef"
    line, pad, space = 0.044, 0.018, 0.034                       # one line of text, padding inside a box, room for an arrow

    def box(x, top, w, lines, text, fc=plain, centred=False):
        h = lines * line + 2 * pad
        ax.add_patch(FancyBboxPatch((x, top - h), w, h, boxstyle="round,pad=0,rounding_size=0.012", fc=fc, ec=DARK, lw=0.6))
        ax.text(x + (w / 2 if centred else 0.025), top - h / 2, text, ha="center" if centred else "left", va="center",
                fontsize=SMALL, linespacing=1.3)
        return top - h

    def arrow(x, y0, y1):
        ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle="-|>", mutation_scale=7, lw=0.7, color=DARK, shrinkA=0, shrinkB=0))

    halves = (0.235, 0.765)
    y = box(0.00, 1.0, 0.47, 2, "Reference video\n(choreographer)", fc=tint, centred=True)
    box(0.53, 1.0, 0.47, 2, "Learner video\n(phone, head-on)", centred=True)
    for x in halves:
        arrow(x, y, y - space)
    y = box(0.00, y - space, 1.00, 3, "1  Pose extraction: RT-DETR finds the dancer,\n    ViTPose returns 17 body points per frame\n"
                                       "2  Smooth, centre on the hips, scale by torso")
    for x in halves:
        arrow(x, y, y - space)
    box(0.00, y - space, 0.47, 2, "3  Stops in body\n    speed + hand marks", fc=tint)
    y = box(0.53, y - space, 0.47, 2, "3  Stops in body\n    speed")
    for x in halves:
        arrow(x, y, y - space)
    y = box(0.00, y - space, 1.00, 2, "4  Music sync: line up the two soundtracks\n5  Match learner stops to reference poses")
    arrow(0.5, y, y - space)
    y = box(0.00, y - space, 1.00, 2, "6  Check each move: position within 35°,\n    arrival within 0.15 s")
    arrow(0.5, y, y - space)
    box(0.00, y - space, 1.00, 2, "Per move: correct, late, early, wrong or\nmissing, with the body part and the time", fc="white")
    return fig


# ---------------------------------------------------------------------------------------------
# Fig. 2: what the pose model returns, and the stops found in the reference
# ---------------------------------------------------------------------------------------------
BONES = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16)]     # the 8 limbs that are compared
TORSO = [(5, 6), (5, 11), (6, 12), (11, 12)]


def pose_picture(ax, video, keypoints, times, when):
    """One frame of the reference with the pose model's 17 points drawn on it."""
    import cv2
    index = int(np.argmin(np.abs(np.asarray(times) - when)))
    cap = cv2.VideoCapture(str(video))
    for _ in range(index + 1):
        ok, frame = cap.read()
    cap.release()
    K = np.load(keypoints)[index]
    x, y = K[:, 0], K[:, 1]
    cx, half_h = (x.min() + x.max()) / 2, (y.max() - y.min()) * 0.60
    cy = (y.min() + y.max()) / 2
    half_w = half_h * 0.60
    ax.imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    for group, width in ((TORSO, 0.9), (BONES, 1.6)):
        for a, b in group:
            ax.plot([x[a], x[b]], [y[a], y[b]], color="white", lw=width + 1.2, solid_capstyle="round")
            ax.plot([x[a], x[b]], [y[a], y[b]], color=BLUE, lw=width, solid_capstyle="round")
    ax.plot(x[5:], y[5:], "o", ms=3.2, mfc=BLUE, mec="white", mew=0.6)
    ax.plot(x[:5], y[:5], "o", ms=2.2, mfc="white", mec=BLUE, mew=0.6)
    ax.set_xlim(cx - half_w, cx + half_w)
    ax.set_ylim(cy + half_h, cy - half_h)
    ax.axis("off")
    return index


def figure_pose_and_stops(E, video, keypoints, when=2.87):
    R = E["reference"]
    fig = plt.figure(figsize=(ONE_COLUMN, 2.7))
    left = fig.add_axes([0.035, 0.10, 0.27, 0.77], anchor="N")
    right = fig.add_axes([0.50, 0.33, 0.48, 0.54])
    pose_picture(left, video, keypoints, R["time"], when)
    left.set_title("Pose output")
    letter(left, "a", dx=-0.02)

    t, speed, stops, marks, gaps = (np.asarray(R[k]) for k in ("time", "speed", "stops", "marks", "mark_to_stop"))
    ends = marks[1:]                                               # where each of the 15 moves ends, marked by hand
    top = speed.max() * 1.06
    for m, g in zip(ends, gaps):
        on_stop = g <= 0.15
        right.plot([m, m], [0, top], color=GREY if on_stop else MAGENTA, lw=0.7 if on_stop else 1.1, ls="-" if on_stop else DASH, zorder=1)
    right.plot(t, speed, color=BLUE, lw=1.1, zorder=2)
    right.plot(stops, np.interp(stops, t, speed), "o", ms=3.6, mfc="white", mec=BLUE, mew=1.1, zorder=3, clip_on=False)
    right.set_xlim(0, t[-1] + 0.1)
    right.set_ylim(0, top)
    right.set_xticks(range(0, 9, 2))
    right.set_xlabel("time in the reference clip (s)")
    right.set_ylabel("body speed\n(torso lengths / s)")
    hits = int((gaps <= 0.15).sum())
    right.text(-0.33, 1.035, f"{hits} of {len(gaps)} marks sit on a stop", transform=right.transAxes, fontsize=BASE, ha="left", va="bottom")
    letter(right, "b", dx=-0.36)
    handles = [Line2D([0], [0], marker="o", ls="", ms=3.6, mfc="white", mec=BLUE, mew=1.1, label="stop found by the tool"),
               Line2D([0], [0], color=GREY, lw=0.9, label="hand mark (end of a move)"),
               Line2D([0], [0], color=MAGENTA, lw=1.1, ls=DASH, label="hand mark with no stop within 0.15 s")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.30, 0.165), ncol=1, handlelength=1.5, labelspacing=0.25, borderaxespad=0)
    return fig


# ---------------------------------------------------------------------------------------------
# Fig. 3: learner 1 move by move, then every learner's arrival times against the music
# ---------------------------------------------------------------------------------------------
def arrival_panel(ax, L, tolerance, name, first):
    """Where each move lands against the music; the band is what the tool calls on time."""
    lag = L["lag"]
    ax.axhspan(lag - tolerance, lag + tolerance, color=GREEN, alpha=0.16, lw=0, zorder=0)
    ax.axhline(0, color=DARK, lw=0.6, zorder=1)
    previous, low = 0, -0.86
    for m in L["moves"]:
        k = m["ref"]
        if k is None:                                              # a move the learner added: no reference move to compare with
            ax.plot(previous + 0.5, 1.13, marker="P", ms=4.6, mfc=MAGENTA, mec="white", mew=0.4, zorder=4, clip_on=False)
            continue
        previous = k
        if m["label"] == "missing":
            ax.plot(k, low, marker="s", ms=4.0, mfc="white", mec=GREY, mew=1.0, zorder=4, clip_on=False)
            continue
        y = m["d_end"] + lag                                       # arrival against the music, in seconds
        if m["label"] == "wrong":
            ax.plot(k, y, marker="X", ms=5.0, mfc=MAGENTA, mec="white", mew=0.4, zorder=4)
        elif m["label"] == "correct":
            ax.plot(k, y, marker="o", ms=4.0, mfc=GREEN, mec="white", mew=0.4, zorder=3)
        else:
            ax.plot(k, y, marker="^" if m["label"] == "late" else "v", ms=4.8, mfc=AMBER, mec="black", mew=0.4, zorder=3)
    ax.set_xlim(0.2, 15.8)
    ax.set_ylim(low - 0.09, 1.22)
    ax.set_xticks([1, 5, 10, 15])
    ax.set_yticks([-0.5, 0, 0.5, 1.0])
    ax.set_title(name)
    if first:
        ax.set_ylabel("arrival against the music (s)")
        ax.text(0.6, 1.02, "later", fontsize=SMALL, color=GREY, ha="left", va="center")
        ax.text(0.6, -0.62, "earlier", fontsize=SMALL, color=GREY, ha="left", va="center")
    else:
        ax.tick_params(labelleft=False)


def figure_results(E, res_L1):
    fig = plt.figure(figsize=(FULL_WIDTH, 4.5))
    grid = fig.add_gridspec(2, 4, height_ratios=[1.0, 1.55], hspace=0.74, wspace=0.06, left=0.085, right=0.995, top=0.90, bottom=0.17)
    top = fig.add_subplot(grid[0, :])
    move_chart(top, res_L1)
    top.set_title("Learner 1, move by move", pad=19)
    letter(top, "a", dx=-0.035, dy=1.24)
    names = {"L1": "Learner 1", "L2": "Learner 2", "L3": "Learner 3", "L4": "Learner 4"}
    axes = []
    for i, key in enumerate(LEARNERS):
        ax = fig.add_subplot(grid[1, i], sharey=axes[0] if axes else None)
        arrival_panel(ax, E["learners"][key], E["tolerances"]["T_ARRIVE"], names[key], first=i == 0)
        axes.append(ax)
    letter(axes[0], "b", dx=-0.16, dy=1.06)
    fig.text(0.54, 0.095, "move number", ha="center", va="center", fontsize=BASE)
    handles = [Line2D([0], [0], marker="o", ls="", ms=4.0, mfc=GREEN, mec="white", mew=0.4, label="correct"),
               Line2D([0], [0], marker="^", ls="", ms=4.8, mfc=AMBER, mec="black", mew=0.4, label="called late"),
               Line2D([0], [0], marker="v", ls="", ms=4.8, mfc=AMBER, mec="black", mew=0.4, label="called early"),
               Line2D([0], [0], marker="X", ls="", ms=5.0, mfc=MAGENTA, mec="white", mew=0.4, label="wrong position"),
               Line2D([0], [0], marker="P", ls="", ms=4.6, mfc=MAGENTA, mec="white", mew=0.4, label="added move"),
               Line2D([0], [0], marker="s", ls="", ms=4.0, mfc="white", mec=GREY, mew=1.0, label="missing move"),
               Patch(fc=GREEN, alpha=0.16, lw=0, label="called on time: usual gap ± 0.15 s")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=4, handlelength=1.3, handletextpad=0.4,
               columnspacing=1.6, borderaxespad=0)
    return fig


# ---------------------------------------------------------------------------------------------
# Fig. 4: how much the labels depend on the two tolerances
# ---------------------------------------------------------------------------------------------
def figure_tolerances(E):
    fig, (left, right) = plt.subplots(1, 2, figsize=(ONE_COLUMN, 2.25), sharey=True, gridspec_kw={"wspace": 0.08})
    markers = {"L1": "o", "L2": "s", "L3": "^", "L4": "D"}
    for ax, key, used, label in ((left, "T_ARRIVE", E["tolerances"]["T_ARRIVE"], "timing tolerance (s)"),
                                 (right, "T_POSE", E["tolerances"]["T_POSE"], "position tolerance (°)")):
        ax.axvline(used, color=GREY, lw=0.8, ls=":", zorder=0)
        for name in LEARNERS:
            sweep = E["learners"][name]["sweeps"][key]
            x = [float(v) for v in sweep]
            y = [sweep[v]["flagged_moves"] for v in sweep]
            ax.plot(x, y, color=DARK, lw=0.9, marker=markers[name], ms=3.4, mfc="white", mec=DARK, mew=0.9, clip_on=False, zorder=3)
            if ax is right:
                ax.text(x[-1] + 2.2, y[-1], name, fontsize=SMALL, va="center", ha="left")
        ax.set_xlabel(label)
        ax.set_ylim(0, 15.6)
        ax.set_yticks([0, 5, 10, 15])
        ax.text(used, 15.9, "used", fontsize=SMALL, color=GREY, ha="center", va="bottom")
    left.set_xticks([0.05, 0.15, 0.25])
    left.set_xlim(0.035, 0.315)
    right.set_xticks([20, 35, 50])
    right.set_xlim(18, 52)
    left.set_ylabel("moves flagged (of 15)")
    fig.suptitle("Flag counts hold steady near the values used\nfor 3 of 4 learners", x=0.125, y=1.13, ha="left", fontsize=BASE)
    return fig


def build_all(evaluation, data):
    """Every figure, as {file name without extension: figure}."""
    evaluation, data = Path(evaluation), Path(data)
    E = json.load(open(evaluation / "evaluation.json"))
    results = {name: json.load(open(evaluation / f"results_{name}.json")) for name in LEARNERS}
    figures = {"fig1_pipeline": figure_pipeline(),
               "fig2_pose_and_stops": figure_pose_and_stops(E, data / "IMG_1457.mov", data / "IMG_1457_keypoints.npy"),
               "fig3_results": figure_results(E, results["L1"]),
               "fig4_tolerances": figure_tolerances(E)}
    for name in LEARNERS:
        figures[f"moves_{name}"] = figure_moves(results[name], f"Learner {name[1]} ({E['learners'][name]['file']})")
    return figures


def main():
    evaluation, data, out = (Path(p) for p in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    style()
    for name, fig in build_all(evaluation, data).items():
        fig.savefig(out / f"{name}.png")
        plt.close(fig)
        print("wrote", out / f"{name}.png")


if __name__ == "__main__":
    main()
