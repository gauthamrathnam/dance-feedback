"""Fig. 3 of the report: learner 4 against the reference on the song clock.

Top row: the choreographer verdict. Bottom row: the original grader before the timing fix.
Reads report/figures/validation.json and the reference marks. Run: python tools/timeline_figure.py
"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from dancefb import run
from dancefb.dances import load_dance
dance = load_dance("dance1"); m = run.grader("living").read_marks(dance.marks_path())
v = json.loads((ROOT / "report/figures/validation.json").read_text(encoding="utf-8"))["videos"]["L4"]
arr, mine, old = v["arrival"], v["mine"], v["original"]["before"]
BLUE, GREEN, PINK, AMBER, INK = "#4c6ef5", "#2b8a3e", "#d6246e", "#e09f00", "#111111"
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 7, "figure.dpi": 300, "savefig.bbox": "tight", "savefig.facecolor": "white"})
fig, ax = plt.subplots(figsize=(3.5, 1.72))
H = 0.7; YT, YR, YB = 3.6, 2.0, 0.4
def box(x0, x1, y, colour, text, **kw):
    ax.add_patch(Rectangle((x0, y), x1 - x0, H, fc=colour, ec=INK, lw=0.5, **kw))
    ax.text((x0 + x1) / 2, y + H / 2, text, ha="center", va="center", fontsize=4.8, color="white")
for k in range(1, 17): box(m[k - 1], m[k], YR, BLUE, str(k), alpha=0.45 if k == 5 else 1)
end = {k: m[k] + arr[k - 1] for k in range(1, 17) if arr[k - 1] is not None}
prev = m[0] + arr[0]
for k in range(1, 17):
    if k not in end: continue
    box(prev, end[k], YT, PINK if mine[k - 1] == "W" else GREEN, str(k)); box(prev, end[k], YB, PINK if old[k - 1] == "W" else GREEN, str(k))
    ax.plot([m[k], end[k]], [YR + H, YT], color=GREEN if mine[k - 1] == "C" else AMBER, lw=1.0)
    ax.plot([m[k], end[k]], [YR, YB + H], color=GREEN if old[k - 1] == "C" else AMBER, lw=1.0)
    prev = end[k]
ax.set_yticks([YT + H / 2, YR + H / 2, YB + H / 2]); ax.set_yticklabels(["learner 4,\nchoreographer", "reference", "learner 4,\nold timing rule"], fontsize=6.3)
ax.set_xlim(0.1, 8.6); ax.set_ylim(0.2, 4.45); ax.set_xticks(range(1, 9)); ax.tick_params(labelsize=6.5, length=2.5); ax.set_xlabel("time in the song clip (s)", fontsize=7)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(handles=[Patch(fc=GREEN, ec=INK, lw=0.5, label="right move"), Patch(fc=PINK, ec=INK, lw=0.5, label="wrong move"), Line2D([], [], color=GREEN, lw=1.4, label="on time"), Line2D([], [], color=AMBER, lw=1.4, label="late or early")],
          loc="upper center", bbox_to_anchor=(0.45, 1.2), ncol=4, fontsize=6, frameon=False, handlelength=1.2, columnspacing=0.9, handletextpad=0.4)
out = ROOT / "report/figures/fig6_timeline_L4.png"; fig.savefig(out); print(out)
