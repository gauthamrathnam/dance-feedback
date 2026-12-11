"""stress.py: run a grader on every planted case and score it.

    cases  = synth.build_cases(...)        fake learners whose right answer is known
    rows   = run_cases(dc, ...)            what the grader said about each, and whether that was right
    report = scorecard(rows)               three tables: mistakes caught, harmless changes left alone,
                                           and how big a change has to be before the grader flags it

`dc` is the comparison module being tested: the frozen base or the living code. Any grader
that returns the same kind of result (one row per move with a "label") can be scored.
"""
from collections import defaultdict

from . import run, synth
from .tracks import Track


def reference_holds(dc, ref, marks):
    """The time of every marked pose in the reference: pose 0 is the start, pose k ends move k."""
    dancer = dc.Dancer(ref.keypoints, ref.times)
    return [T for T, number, _ in dc.reference_poses(dancer, marks) if number is not None]


NOTHING = {"labels": {}, "timing": {}, "added": 0, "added_in": set(), "lag": None, "moves": 0, "twice": []}    # a grader that gave up


def verdict(result):
    """A grader's result, reduced to what the scoring needs."""
    labels, timing, added_in, waiting = {}, {}, set(), 0
    listed = [row["ref"] for row in result["rows"] if row["ref"] is not None]
    for row in result["rows"]:                                 # rows are in the order the learner danced them
        if row["ref"] is None:
            waiting += 1                                       # an added move: it happened during the next move she dances
        else:
            labels[row["ref"]] = row["label"]
            timing[row["ref"]] = row.get("timing")
            if waiting and row["label"] != "missing":
                added_in.add(row["ref"])
                waiting = 0
    return {"labels": labels, "timing": timing, "added": sum(r["ref"] is None for r in result["rows"]), "added_in": added_in,
            "lag": result.get("lag"), "moves": len(result["ref_holds"]) - 1,
            "twice": sorted({move for move in listed if listed.count(move) > 1})}


def check(case, v):
    """Is the grader's verdict right for this case? Returns the list of things wrong with it (empty = right).

    Every move of the dance has to be listed, once. A move a grader says nothing about is not a
    move it got right.
    """
    e, problems = case.expect, [f"move {move} is listed twice" for move in v["twice"]]
    for move in range(1, v["moves"] + 1):
        label = v["labels"].get(move)
        if label is None:
            problems.append(f"move {move} is not listed at all")
        elif move in e.must:
            if label not in e.must[move] and not (move in e.or_added and move in v.get("added_in", ())):
                problems.append(f"move {move} is {label}, should be {' or '.join(sorted(e.must[move]))}")
        elif move in e.may:
            if label in e.never:
                problems.append(f"move {move} is {label}, which this change cannot cause")
        elif label != "correct":
            problems.append(f"move {move} is {label}, should be correct")
    if not e.added[0] <= v["added"] <= e.added[1]:
        problems.append(f"{v['added']} added move(s), should be {e.added[0]}" + ("" if e.added[0] == e.added[1] else f" to {e.added[1]}"))
    return problems


def noticed(case, v):
    """Of the moves the change was planted in, how many the grader flagged in the right way: (flagged, planted)."""
    if not case.target:
        return 0, 0
    also = case.expect.or_added & v.get("added_in", set())
    return sum(v["labels"].get(move) in labels or move in also for move, labels in case.target.items()), len(case.target)


def run_cases(dc, ref, marks, reference_camera="selfie", seed=0, strict=False):
    """Grade every planted case for one reference. Returns one dictionary per case.

    strict=True scores a wrong path only if the move itself is called wrong. Reporting an
    added move while it is danced then no longer counts (see Expect.or_added in synth.py).
    """
    holds = reference_holds(dc, ref, marks)
    rows = []
    for case in synth.build_cases(ref.keypoints, ref.times, holds, ref.width, seed):
        if strict:
            case.expect.or_added = set()
        fake = Track(case.name, case.keypoints, case.times, None, ref.sr, ref.width, ref.height)
        camera = reference_camera if case.cameras_known else None      # None: the grader has to work the mirroring out
        try:
            result, _, _ = run.grade_pair(dc, ref, fake, marks, camera, camera, offset=case.music_offset)
            v, crashed = verdict(result), None
        except SystemExit as stop:                             # the grader gave up ("the learner never matches a reference pose")
            v, crashed = NOTHING, str(stop)
        except Exception as error:                             # the grader broke. That is a failed case, and the run goes on
            v, crashed = NOTHING, f"{type(error).__name__}: {error}"
        problems = [f"the grader stopped: {crashed}"] if crashed else check(case, v)
        flagged, planted = noticed(case, v)
        rows.append({"name": case.name, "kind": case.kind, "group": case.group, "size": case.size, "move": case.move,
                     "ok": not problems, "problems": problems, "flagged": flagged, "planted": planted,
                     "labels": {str(k): label for k, label in v["labels"].items() if label != "correct"}, "added": v["added"], "lag": v["lag"]})
    return rows


def scorecard(rows):
    """The numbers that sum a stress run up."""
    by_kind = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["group"] != "open":
            by_kind[(r["group"], r["kind"])][0] += r["ok"]
            by_kind[(r["group"], r["kind"])][1] += 1
    curves = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # kind -> size -> [moves flagged, moves planted]
    for r in rows:
        if r["size"] is not None and r["planted"]:
            curves[r["kind"]][r["size"]][0] += r["flagged"]
            curves[r["kind"]][r["size"]][1] += r["planted"]
    total = {g: [sum(r["ok"] for r in rows if r["group"] == g), sum(r["group"] == g for r in rows)] for g in ("mistake", "harmless")}
    return {"total": total, "by_kind": {f"{g}: {k}": v for (g, k), v in sorted(by_kind.items())},
            "curves": {kind: {str(size): v for size, v in sorted(sizes.items())} for kind, sizes in curves.items()}}


def as_text(rows, title, failures=12):
    card = scorecard(rows)
    out = [title, "=" * len(title), ""]
    for group, heading in (("mistake", "PLANTED MISTAKES CAUGHT"), ("harmless", "HARMLESS CHANGES LEFT ALONE")):
        done, of = card["total"][group]
        out.append(f"{heading}: {done} of {of}")
        for key, (ok, n) in card["by_kind"].items():
            if key.startswith(group):
                out.append(f"    {key.split(': ', 1)[1]:36s} {ok:3d} of {n:3d}")
        out.append("")
    out.append("HOW BIG A CHANGE HAS TO BE BEFORE IT IS FLAGGED (share of planted moves flagged the right way)")
    for kind, sizes in card["curves"].items():
        unit = "s" if kind in ("moves late", "moves early", "whole dance late", "moves repeated", "pause in the middle of a move") else "deg"
        cells = "   ".join(f"{float(size):g} {unit}: {100 * a / b:3.0f}%" for size, (a, b) in sizes.items() if kind != "moves repeated")
        if cells:
            out.append(f"    {kind:30s} {cells}")
    wrong = [r for r in rows if not r["ok"] and r["group"] != "open"]
    out += ["", f"FAILED CASES: {len(wrong)}" + (f" (first {failures} shown)" if len(wrong) > failures else "")]
    for r in wrong[:failures]:
        out.append(f"    [{r['group']}] {r['name']}: " + "; ".join(r["problems"]))
    return "\n".join(out)


def no_worse(new, old):
    """Compare two scorecards family by family. Returns the families where `new` gets fewer cases right than `old`."""
    return {key: (new["by_kind"].get(key, [0, 0])[0], right) for key, (right, _) in old["by_kind"].items()
            if new["by_kind"].get(key, [0, 0])[0] < right}
