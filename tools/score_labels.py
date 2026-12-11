"""score_labels.py: how often does a grader agree with the choreographer's blind judgments?

Usage (from the project folder), once moves have been judged on the blind-labelling page
    .venv\\Scripts\\python.exe tools\\score_labels.py dance1
    .venv\\Scripts\\python.exe tools\\score_labels.py dance1 --grader base
    .venv\\Scripts\\python.exe tools\\score_labels.py dance1 --sure-only      (leave out moves marked "Not sure")

Reads data/labels/<dance>_blind.json, grades every learner with the same move boundaries the
judgments were made with, prints the agreement, and writes it to out/score/<dance>/<grader>.txt and .json.
See dancefb/score.py for what the numbers mean.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import compare, run, score  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT  # noqa: E402


def percent(x):
    return "  n/a" if x is None else f"{100 * x:4.0f}%"


def main():
    ap = argparse.ArgumentParser(description="Compare a grader with the choreographer's blind judgments.")
    ap.add_argument("dance")
    ap.add_argument("--grader", choices=run.GRADERS, default="living")
    ap.add_argument("--labels", help="labels file (default: data/labels/<dance>_blind.json)")
    ap.add_argument("--sure-only", action="store_true", help='leave out moves marked "Not sure"')
    args = ap.parse_args()

    path = Path(args.labels) if args.labels else ROOT / "data" / "labels" / f"{args.dance}_blind.json"
    if not path.exists():
        raise SystemExit(f"No judgments yet: {path} does not exist. Judge some moves on the blind-labelling page first.")
    saved = json.loads(path.read_text(encoding="utf-8"))
    dance = load_dance(args.dance)
    marks_file = Path(saved.get("marks_file") or dance.marks_file).name
    dc = run.grader(args.grader)

    human, tool, orientation = {}, {}, []
    for learner, answers in saved.get("learners", {}).items():
        labels = score.human_labels(answers, include_unsure=not args.sure_only)
        if not labels and not answers.get("orientation"):
            continue
        result, _, _ = run.grade_learner(dc, dance, learner, marks_file)
        if labels:
            human[learner], tool[learner] = labels, score.tool_labels(result)
        if answers.get("orientation"):
            guess = "mirror" if result["reference_mirrored"] else "same"
            orientation.append(f"    {learner}: choreographer says {answers['orientation']}, the grader took it as {guess}"
                               + ("" if dance.learner(learner).camera is None else " (cameras known, so not guessed)"))

    overall, per_learner, disagreements = score.compare_labels(tool, human)
    title = f"{dance.name}, {marks_file}, grader: {args.grader}, {overall.get('n', 0)} judged moves"
    out = [title, "=" * len(title), ""]
    if overall.get("n"):
        out += [f"Same label (one of five):          {percent(overall['label_agreement'])}",
                f"Same on fine / not fine:           {percent(overall['flag_agreement'])}",
                f"Of his flagged moves, grader flags {percent(overall['mistakes_found'])}",
                f"Of grader's flags, he agrees       {percent(overall['flags_that_were_real'])}",
                "Kappa (agreement beyond luck):      " + ("n/a" if overall["kappa"] is None else f"{overall['kappa']:.2f}"), "",
                score.table_text(overall), "", "PER LEARNER"]
        for learner, s in per_learner.items():
            out.append(f"    {learner}: {s['n']:2d} moves, same label {percent(s['label_agreement'])}, same on fine / not fine {percent(s['flag_agreement'])}")
        out += ["", f"DISAGREEMENTS: {len(disagreements)}"]
        out += [f"    {d['learner']} move {d['move']:2d}: grader {d['grader']}, choreographer {d['choreographer']}" for d in disagreements]
    else:
        out.append("No judged moves yet.")
    if orientation:
        out += ["", "MIRROR IMAGE OR SAME SIDE"] + orientation
    text = "\n".join(out)
    print(text)
    folder = ROOT / "out" / "score" / dance.name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{args.grader}.txt").write_text(text + "\n", encoding="utf-8")
    (folder / f"{args.grader}.json").write_text(json.dumps(
        {"overall": overall, "per_learner": per_learner, "disagreements": disagreements}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
