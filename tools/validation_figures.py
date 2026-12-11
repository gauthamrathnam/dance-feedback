"""validation_figures.py: the two figures of the report's validation section.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\validation_figures.py --collect     (private project only: needs the learners' tracks)
    .venv\\Scripts\\python.exe tools\\validation_figures.py               (anywhere: draws from the saved numbers)

--collect grades L4, L5 and V1 with both graders as the code is now, reads the labels the frozen code gave
(out/validation/, saved before the timing fix), and writes report/figures/validation.json: one letter per move
(C correct, E early, L late, W wrong, M missing) and when each move's end pose arrived against the music.
The choreographer's blind verdicts are typed in below from data/labels/dance1_validation_review_2026-12-11.md
(a file of the private project).

Drawing writes report/figures/fig6_timing.png and report/figures/fig7_grid.png, and checks that the counts in
the grid are the counts in the report's Table II.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "report" / "figures"
SAVED = OUT / "validation.json"
MOVES = 16

# The choreographer's verdicts, judged with the graders' labels hidden (11 Dec 2026). One letter per move.
MINE = {"L4": "CCCCMEEEEEEEEELC",      # skips move 5, then a beat ahead; 15 late; 16 fine
        "L5": "ECECMEEEEEEEMEWM",      # skips 5 and 13; 15 arm not straight (and early); 16 never reaches the end pose
        "V1": "CCCCWWWWWCCCCCCC"}      # the choreographer's own take: right hand off the hip from move 5 to move 9
# What the verdict said about the timing alone, where the letter above does not say it: L5's move 15 was also early.
TIMING_TOO = {"L5": {15: "E"}}
TABLE_II = {"L4": (4, 4, 14, 12), "L5": (1, 2, 9, 8), "V1": (11, 16, 11, 16)}   # original/one-limb before, original/one-limb after
LETTER = {"correct": "C", "early": "E", "late": "L", "wrong": "W", "missing": "M"}

INK, SOFT = "#191919", "#666666"
# The three dancers get hues the grid does not use for a label (there blue is early, orange late, red wrong).
SERIES = [("L4", "#5b3fd1", "o"), ("L5", "#0f8a5f", "s"), ("V1", "#3d3d3d", "^")]
FILL = {"C": "#f3f3f3", "E": "#9dc8f7", "L": "#f47230", "W": "#a8201a", "M": "#ffffff", "N": "#f0d264"}
LETTER_INK = {"C": "#a0a0a0", "E": INK, "L": INK, "W": "#ffffff", "M": INK, "N": INK}
WORD = {"C": "correct", "E": "early", "L": "late", "W": "wrong", "M": "missing"}
plt.rcParams.update({"font.family": ["Times New Roman", "DejaVu Serif"], "font.size": 8, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": "#c2c2c2", "figure.dpi": 300, "savefig.bbox": "tight",
                     "savefig.facecolor": "white", "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "hatch.linewidth": 0.5})
W = 3.5


def collect():
    """Grade the three validation videos now, and put their labels beside the frozen code's labels and the verdicts."""
    from dancefb import run
    from dancefb.dances import load_dance
    from dancefb.tracks import load_track
    dance = load_dance("dance1"); ref = dance.reference_track()
    data = {"note": "Made by tools/validation_figures.py --collect. Letters: C correct, E early, L late, W wrong, M missing. "
                    "'held' lists moves where the one-limb grader carries a note about a limb still out of place. "
                    "'arrival' is seconds after the music (negative is early); null where the learner has no stop for the move.",
            "videos": {}}
    for who in MINE:
        video = {"mine": MINE[who]}
        for g, name in (("living", "original"), ("onelimb", "one_limb")):
            dc = run.grader(g)
            if who == "V1":                                    # the choreographer's own new take is not a learner of the dance
                res, _, _ = run.grade_pair(dc, ref, load_track("IMG_1549"), dc.read_marks(dance.marks_path()), dance.reference_camera, None)
            else:
                res, _, _ = run.grade_learner(dc, dance, who)
            rows = {r["ref"]: r for r in res["rows"] if r["ref"] is not None}
            after = "".join(LETTER[rows[k]["label"]] for k in range(1, MOVES + 1))
            held = [k for k in rows if rows[k].get("one_limb", {}).get("carried")]
            if who == "V1":
                before, held_before = after, held              # no label on V1 changed with the fix (checked on 11 Dec)
            else:
                old = json.loads((ROOT / "out" / "validation" / f"{who}_{g}.json").read_text(encoding="utf-8"))
                by = {r["move"]: r for r in old["rows"] if r["move"] is not None}
                before = "".join(LETTER[by[k]["label"]] for k in range(1, MOVES + 1))
                held_before = [k for k in by if by[k].get("note")]
            video[name] = {"before": before, "after": after, "held_before": held_before, "held_after": held}
            if g == "living":                                  # both graders pair the same stops, so the times are the same
                video["arrival"] = [None if rows[k].get("d_end") is None else round(rows[k]["d_end"] + res["offset"] - res["music_offset"], 2)
                                    for k in range(1, MOVES + 1)]
                video["usual_gap"] = round(res["lag"], 2)      # the middle gap to the music: what the frozen code took off first
        data["videos"][who] = video
    SAVED.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("wrote", SAVED)


def agrees(mine, label, held):
    """A label agrees with the verdict when it is the same, or when a held error is carried as a note on a later move."""
    return label == mine or (mine == "W" and label == "C" and held)


def agreement(video, grader, when):
    held = video[grader][f"held_{when}"]
    return [agrees(m, g, k in held) for k, (m, g) in enumerate(zip(video["mine"], video[grader][when]), 1)]


def timing(data):
    fig, ax = plt.subplots(figsize=(W, 2.05))
    ax.axhspan(-0.15, 0.15, color="#eeeeee", zorder=0)
    ax.axhline(0, color="#c2c2c2", lw=0.8, zorder=1)
    gaps = [data["videos"][who]["usual_gap"] for who in ("L4", "L5")]
    assert max(gaps) - min(gaps) < 0.02, gaps                  # the two learners' usual gaps are the same to the eye: one line
    ax.axhline(np.mean(gaps), color=SOFT, lw=0.8, ls=(0, (4, 3)), zorder=1)
    ax.text(0.7, np.mean(gaps) - 0.035, "usual gap of L4, L5", fontsize=6.5, color=SOFT, va="top")
    ax.text(5.6, 0.19, "on time: within 0.15 s of the music", fontsize=6.5, color=SOFT)
    for who, colour, marker in SERIES:
        video = data["videos"][who]
        y = np.array([np.nan if t is None else t for t in video["arrival"]])
        ax.plot(np.arange(1, MOVES + 1), y, color=colour, lw=1.1, zorder=2)
        for k, t in enumerate(video["arrival"], 1):
            if t is None:
                continue
            call = TIMING_TOO.get(who, {}).get(k, video["mine"][k - 1])
            if call == "M":                                    # the verdict: no such move was danced; the grader paired a stop with it
                ax.plot(k, t, marker="x", ms=4.5, mec=colour, mew=1.2, zorder=3)
            else:
                ax.plot(k, t, marker=marker, ms=4.2, mfc=colour if call in "EL" else "white", mec=colour, mew=1.0, zorder=3)
        last = max(k for k, t in enumerate(video["arrival"], 1) if t is not None)
        ax.text(last + 0.45, video["arrival"][last - 1], who if who != "V1" else "V1 (me)", fontsize=7, va="center")
    ax.set_xlim(0.4, 18.3); ax.set_ylim(-0.72, 0.66)
    ax.set_xticks(range(1, MOVES + 1)); ax.set_xticklabels([str(k) for k in range(1, MOVES + 1)], fontsize=6.5)
    ax.set_yticks([-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6])
    ax.set_yticklabels(["0.6 early", "0.4 early", "0.2 early", "0", "0.2 late", "0.4 late", "0.6 late"], fontsize=6.5)
    ax.set_xlabel("move"); ax.set_ylabel("end pose against the music (s)", fontsize=7.5)
    ax.tick_params(length=2)
    fig.savefig(OUT / "fig6_timing.png"); plt.close(fig)


def grid(data):
    """Every move of every validation video as one cell: the verdict on top, the graders under it."""
    panels = [("L4", [("Original, before", "original", "before"), ("One-limb, before", "one_limb", "before"),
                      ("Original, after", "original", "after"), ("One-limb, after", "one_limb", "after")]),
              ("L5", [("Original, before", "original", "before"), ("One-limb, before", "one_limb", "before"),
                      ("Original, after", "original", "after"), ("One-limb, after", "one_limb", "after")]),
              ("V1 (me)", [("Original", "original", "after"), ("One-limb", "one_limb", "after")])]
    lines = sum(len(rows) + 1 for _, rows in panels) + 0.55 * (len(panels) - 1) + 1.0 + 4.3   # rows, gaps, column numbers, key
    cell = 0.138                                                # inches: 16 cells and the row names fill one column
    fig = plt.figure(figsize=(W, lines * cell * 1.12))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    left = 7.3                                                  # cells' worth of room for the row names
    ax.set_xlim(-left, MOVES + 2.1); ax.set_ylim(lines, 0)

    def draw(x, y, letter, boxed=False):
        ax.add_patch(plt.Rectangle((x + 0.04, y + 0.05), 0.92, 0.9, fc=FILL[letter], ec="#b0b0b0" if letter in "CM" else "none", lw=0.4,
                                   hatch="/////" if letter == "M" else None))
        ax.text(x + 0.5, y + 0.53, letter, ha="center", va="center", fontsize=5.6, color=LETTER_INK[letter],
                fontweight="bold" if letter != "C" else "normal")
        if boxed:
            ax.add_patch(plt.Rectangle((x + 0.04, y + 0.05), 0.92, 0.9, fc="none", ec=INK, lw=0.9))

    y = 0.0
    for k in range(MOVES):
        ax.text(k + 0.5, y + 0.55, str(k + 1), ha="center", va="center", fontsize=5.6, color=SOFT)
    ax.text(-0.25, y + 0.55, "move", ha="right", va="center", fontsize=6.5, color=SOFT)
    ax.text(MOVES + 0.3, y + 0.55, "agree", ha="left", va="center", fontsize=6.5, color=SOFT)
    y += 1.0
    for n, (who, rows) in enumerate(panels):
        video = data["videos"][who.split()[0]]
        ax.text(-left + 0.1, y + 0.53, who, ha="left", va="center", fontsize=7.5, fontweight="bold")
        ax.text(-0.25, y + 0.53, "My verdict", ha="right", va="center", fontsize=7)
        for k, letter in enumerate(video["mine"]):
            draw(k, y, letter)
        y += 1.0
        for name, grader, when in rows:
            ok = agreement(video, grader, when)
            held = video[grader][f"held_{when}"]
            ax.text(-0.25, y + 0.53, name, ha="right", va="center", fontsize=7)
            for k, letter in enumerate(video[grader][when]):
                note = letter == "C" and k + 1 in held          # called correct, with a note that a limb is still out of place
                draw(k, y, "N" if note else letter, boxed=not ok[k])
            ax.text(MOVES + 0.3, y + 0.53, f"{sum(ok)} of {MOVES}", ha="left", va="center", fontsize=6.5)
            y += 1.0
        y += 0.55
    y += 0.25                                                   # the key
    x = -left + 0.1
    for letter in "CELWM":
        draw(x, y, letter)
        ax.text(x + 1.25, y + 0.53, WORD[letter], ha="left", va="center", fontsize=6.5)
        x += 1.25 + 0.62 * len(WORD[letter]) + 0.9
    y += 1.25
    draw(-left + 0.1, y, "N")
    ax.text(-left + 1.35, y + 0.53, "note: a limb is still out of place from an earlier move (not graded wrong again)",
            ha="left", va="center", fontsize=6.5)
    y += 1.25
    draw(-left + 0.1, y, "C", boxed=True)
    ax.text(-left + 1.35, y + 0.53, "boxed: the grader's label differs from my verdict", ha="left", va="center", fontsize=6.5)
    fig.savefig(OUT / "fig7_grid.png"); plt.close(fig)


def check(data):
    """The figure and the report's Table II must say the same thing."""
    for who, expected in TABLE_II.items():
        video = data["videos"][who]
        got = tuple(sum(agreement(video, g, when)) for when in ("before", "after") for g in ("original", "one_limb"))
        assert got == expected, (who, got, expected)
    total = [sum(TABLE_II[who][i] for who in TABLE_II) for i in range(4)]
    print("agreement of 48: original before", total[0], "one-limb before", total[1], "original after", total[2], "one-limb after", total[3])


def main():
    if "--collect" in sys.argv:
        collect()
    data = json.loads(SAVED.read_text(encoding="utf-8"))
    check(data)
    timing(data); grid(data)
    print("wrote fig6_timing.png and fig7_grid.png to", OUT)


if __name__ == "__main__":
    main()
