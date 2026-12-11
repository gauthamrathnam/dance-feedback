"""report_figures.py: draw the figures of the final report from saved results.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\stress_test.py dance1 --grader living      (and onelimb, corridor) first, if out/stress is empty
    .venv\\Scripts\\python.exe tools\\report_figures.py

Writes PNG files to report/figures/ and the numbers behind them to report/figures/numbers.json.
Where a learner's track is missing (the public copy), that learner's counts are kept as stored in numbers.json.
Sized for one column of an IEEE conference page (3.5 inches wide).
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare, onelimb, run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT, load_track  # noqa: E402

OUT = ROOT / "report" / "figures"
INK, SOFT, GRID = "#191919", "#555555", "#e3e3e3"
GRADERS = [("living", "Original", "#257de0"), ("onelimb", "One-limb", "#f47230"), ("corridor", "Every-limb", "#00b894")]
plt.rcParams.update({"font.family": ["Times New Roman", "DejaVu Serif"], "font.size": 8, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": SOFT, "figure.dpi": 300, "savefig.bbox": "tight",
                     "savefig.facecolor": "white", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
W = 3.5


def card(name):
    return json.loads((ROOT / "out" / "stress" / "dance1" / f"{name}.json").read_text(encoding="utf-8"))["scorecard"]


def pipeline():
    steps = ["Phone videos\n(reference, learner)", "RT-DETR\nperson box", "ViTPose\n17 keypoints", "Clean, centre,\nscale by torso",
             "Stops in\nbody speed", "Music sync\n(audio)", "Pair poses\nwith stops (DP)", "Position and\ntiming checks", "Label per move\n+ limb + time"]
    fig, ax = plt.subplots(figsize=(W, 2.3)); ax.axis("off"); ax.set_xlim(0, 3); ax.set_ylim(0, 3)
    for i, text in enumerate(steps):
        r, c = divmod(i, 3)
        back = r == 1                                          # the middle row runs right to left, so the flow snakes down the page
        x, y = (2 - c if back else c) + 0.5, 2.5 - r
        hf = i in (1, 2)
        ax.add_patch(plt.Rectangle((x - 0.43, y - 0.33), 0.86, 0.66, fc="#e8f1fc" if hf else "white", ec=SOFT, lw=0.8))
        ax.text(x, y, text, ha="center", va="center", fontsize=7)
        if c < 2:
            s = -1 if back else 1
            ax.annotate("", (x + s * 0.57, y), (x + s * 0.43, y), arrowprops=dict(arrowstyle="->", color=SOFT, lw=0.8))
        elif r < 2:
            ax.annotate("", (x, y - 0.67), (x, y - 0.33), arrowprops=dict(arrowstyle="->", color=SOFT, lw=0.8))
    fig.savefig(OUT / "fig1_pipeline.png"); plt.close(fig)


def families(numbers):
    cards = {g: card(g) for g, _, _ in GRADERS}
    kinds = [k for k in cards["living"]["by_kind"] if k.startswith("mistake: ")]
    kinds.sort(key=lambda k: cards["living"]["by_kind"][k][1])
    fig, ax = plt.subplots(figsize=(W, 2.9))
    h = 0.26
    for j, (g, label, colour) in enumerate(GRADERS):
        share = [100 * cards[g]["by_kind"][k][0] / cards[g]["by_kind"][k][1] for k in kinds]
        ax.barh(np.arange(len(kinds)) + (1 - j) * h, share, h * 0.9, color=colour, label=f"{label} ({cards[g]['total']['mistake'][0]}/{cards[g]['total']['mistake'][1]})")
    ax.set_yticks(range(len(kinds))); ax.set_yticklabels([f"{k[9:]} (n={cards['living']['by_kind'][k][1]})" for k in kinds])
    ax.set_xlabel("Planted mistakes caught (%)"); ax.set_xlim(0, 100); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.3, -0.16), ncol=3, fontsize=7, handlelength=1, columnspacing=1)
    fig.savefig(OUT / "fig2_families.png"); plt.close(fig)
    numbers["planted"] = {g: cards[g]["total"] for g, _, _ in GRADERS}
    numbers["planted_by_kind"] = {g: cards[g]["by_kind"] for g, _, _ in GRADERS}


def curve(numbers):
    fig, ax = plt.subplots(figsize=(W, 2.0))
    for (g, label, colour), marker in zip(GRADERS, "osD"):
        c = card(g)["curves"]["limb off at the end pose"]
        x = sorted(c, key=float)
        ax.plot([float(v) for v in x], [100 * c[v][0] / c[v][1] for v in x], marker=marker, ms=3.5, lw=1.4, color=colour, label=label)
        numbers.setdefault("curve_end_pose", {})[g] = c
    ax.axvline(onelimb.ONE_LIMB, color=SOFT, lw=0.7, ls=":"); ax.text(onelimb.ONE_LIMB - 1, 55, "one-limb limit", fontsize=6.5, color=SOFT, rotation=90, ha="right", va="center")
    ax.set_xlabel("Planted error of one limb at the end pose (degrees)"); ax.set_ylabel("Flagged (%)"); ax.set_ylim(-3, 103)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.legend(fontsize=7, loc="center right")
    fig.savefig(OUT / "fig3_curve.png"); plt.close(fig)


def real(numbers):
    dance = load_dance("dance1"); ref = dance.reference_track()
    videos = [("C1", "IMG_1540", None), ("C2", "IMG_1541", None)] + [(w.id, w.track, w.camera) for w in dance.learners]
    table, limb, absent = {}, None, []
    for short, name, camera in videos:
        try:
            track = load_track(name)
        except FileNotFoundError:                      # the public copy holds only the choreographer's own tracks
            absent.append(short)
            continue
        table[short] = {}
        for g, _, _ in GRADERS:
            dc = run.grader(g)
            result, _, _ = run.grade_pair(dc, ref, track, dc.read_marks(dance.marks_path()), dance.reference_camera, camera)
            table[short][g] = run.counts(result)
            if short == "C2" and g == "onelimb":
                row = next(r for r in result["rows"] if r["ref"] == 5)
                limb = dict(off=row["one_limb"]["off"], average=float(row["pose_diff"]))
    if absent:                                         # their counts stay as they were stored
        stored = json.loads((OUT / "numbers.json").read_text(encoding="utf-8"))["real"]
        table.update({short: stored[short] for short in absent})
        print("tracks not in this copy, stored counts kept for:", ", ".join(absent))
    fig, ax = plt.subplots(figsize=(W, 1.9))
    for j, (g, label, colour) in enumerate(GRADERS):
        wrong = [table[v][g]["wrong"] - table[v][g]["added"] for v in table]
        ax.bar(np.arange(len(table)) + (j - 1) * 0.27, wrong, 0.25, color=colour, label=label)
        for x, v in zip(np.arange(len(table)) + (j - 1) * 0.27, wrong):
            ax.text(x, v + 0.3, str(v), ha="center", fontsize=6)
    ax.set_xticks(range(len(table))); ax.set_xticklabels(list(table)); ax.set_ylabel("Moves called wrong (of 16)"); ax.set_ylim(0, 18)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.legend(fontsize=7, ncol=3, loc="upper left")
    fig.savefig(OUT / "fig4_real.png"); plt.close(fig)
    fig, ax = plt.subplots(figsize=(W, 1.8))
    names = [n.replace("upper arm", "up. arm") for n in compare.LIMB_NAMES]
    ax.bar(range(8), limb["off"], 0.6, color=["#f47230" if v > onelimb.ONE_LIMB else "#9db8d6" for v in limb["off"]])
    ax.axhline(compare.T_POSE, color=INK, lw=0.8, ls="--"); ax.text(7.45, compare.T_POSE + 1.5, f"limit on the average ({compare.T_POSE:.0f}°)", ha="right", fontsize=6.5)
    ax.axhline(limb["average"], color="#257de0", lw=1.0); ax.text(7.45, limb["average"] + 1.5, f"weighted average ({limb['average']:.0f}°)", ha="right", fontsize=6.5, color="#257de0")
    ax.set_xticks(range(8)); ax.set_xticklabels(names, rotation=35, ha="right"); ax.set_ylabel("Degrees from reference")
    fig.savefig(OUT / "fig5_move5.png"); plt.close(fig)
    numbers["real"] = table; numbers["move5_C2"] = limb


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    numbers = {}
    pipeline(); families(numbers); curve(numbers); real(numbers)
    (OUT / "numbers.json").write_text(json.dumps(numbers, indent=1, default=float), encoding="utf-8")
    print("wrote", sorted(p.name for p in OUT.iterdir()))
