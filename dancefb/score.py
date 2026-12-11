"""score.py: how often does a grader agree with the choreographer?

The choreographer judges every move twice on the blind-labelling page (tools/labeling):
    position   right / wrong / missing
    timing     on_time / late / early     (not asked when the move is missing)
The grader gives every move one label: correct, late, early, wrong or missing.

To compare the two, the choreographer's pair is turned into one label the same way the
grader does it: a move that was not done is "missing", a wrong position is "wrong" whatever
its timing, and a move in the right position takes its timing ("late", "early", or "correct").

Three numbers come out, from loosest to strictest:
    flag agreement      did both say "fine" or both say "something is off"?
    label agreement     did both give the same one of the five labels?
    kappa               label agreement with the part that luck alone would produce taken out
                        (0 = no better than guessing, 1 = perfect)
"""
from collections import Counter

LABELS = ["correct", "late", "early", "wrong", "missing"]


def human_label(entry):
    """One of LABELS from the choreographer's answers for a move, or None if he has not judged it yet."""
    position, timing = entry.get("position"), entry.get("timing")
    if position == "missing":
        return "missing"
    if position == "wrong":
        return "wrong"
    if position == "right" and timing in ("on_time", "late", "early"):
        return "correct" if timing == "on_time" else timing
    return None


def human_labels(learner_answers, include_unsure=True):
    """{move number: label} for one learner from the saved answers. Moves not judged yet are left out."""
    out = {}
    for move, entry in learner_answers.get("moves", {}).items():
        label = human_label(entry)
        if label is not None and (include_unsure or not entry.get("unsure")):
            out[int(move)] = label
    return out


def tool_labels(result):
    """{move number: label} from a grader's result. A move the grader says was not filmed is left out: it was not judged."""
    return {row["ref"]: row["label"] for row in result["rows"] if row["ref"] is not None and row["label"] != "not filmed"}


def tool_added_after(result):
    """The reference moves after which the grader reports a move that is not in the reference."""
    out, last = set(), 0
    for row in result["rows"]:
        if row["ref"] is None:
            out.add(last)
        elif row["label"] != "missing":
            last = row["ref"]
    return out


def agreement(pairs):
    """Sum up a list of (grader's label, choreographer's label) pairs."""
    n = len(pairs)
    if n == 0:
        return {"n": 0}
    same = sum(a == b for a, b in pairs)
    flag = sum((a == "correct") == (b == "correct") for a, b in pairs)
    table = Counter(pairs)
    tool, human = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    by_luck = sum(tool[x] * human[x] for x in LABELS) / n ** 2
    kappa = None if by_luck >= 1 else (same / n - by_luck) / (1 - by_luck)
    flagged_by_human = [(a, b) for a, b in pairs if b != "correct"]
    flagged_by_tool = [(a, b) for a, b in pairs if a != "correct"]
    return {"n": n, "label_agreement": same / n, "flag_agreement": flag / n, "kappa": kappa,
            # of the moves the choreographer flagged, the share the grader also flagged (and the reverse)
            "mistakes_found": None if not flagged_by_human else sum(a != "correct" for a, _ in flagged_by_human) / len(flagged_by_human),
            "flags_that_were_real": None if not flagged_by_tool else sum(b != "correct" for _, b in flagged_by_tool) / len(flagged_by_tool),
            "table": {f"{a}|{b}": table[(a, b)] for a in LABELS for b in LABELS if table[(a, b)]}}


def compare_labels(tool_by_learner, human_by_learner):
    """Pair up the grader's and the choreographer's labels.

    Both arguments are {learner id: {move number: label}}. Only moves the choreographer has
    judged are used. Returns (summary over everything, summary per learner, list of disagreements).
    """
    everything, per_learner, disagreements = [], {}, []
    for learner, human in sorted(human_by_learner.items()):
        tool = tool_by_learner.get(learner, {})
        pairs = [(tool[m], human[m]) for m in sorted(human) if m in tool]
        per_learner[learner] = agreement(pairs)
        everything += pairs
        disagreements += [{"learner": learner, "move": m, "grader": tool[m], "choreographer": human[m]}
                          for m in sorted(human) if m in tool and tool[m] != human[m]]
    return agreement(everything), per_learner, disagreements


def table_text(summary):
    """The agreement table as text: rows are the grader's label, columns the choreographer's."""
    if not summary.get("n"):
        return "No judged moves yet."
    cell = lambda a, b: summary["table"].get(f"{a}|{b}", 0)
    out = ["grader \\ choreographer " + "".join(f"{b:>9s}" for b in LABELS)]
    for a in LABELS:
        out.append(f"{a:>22s} " + "".join(f"{cell(a, b):9d}" for b in LABELS))
    return "\n".join(out)
