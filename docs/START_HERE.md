# Start here

> **In the public copy.** This file is part of the working record of the private project and is kept as it was written, for the choreographer. It names files that are not published (the videos, the learners' tracks and results, notes about learners) and says that the project stays on one laptop. All of that is about the private project. This copy holds none of it.

This folder is how the project explains itself to you. Everything that is done gets written down here, in plain language, with a way for you to check it yourself.

## If you have 5 minutes

Read the latest entry in [JOURNAL.md](JOURNAL.md). It says what was done last, what was found, and what is needed from you.

## If you want to understand how the tool works

Do the [lessons](lessons/README.md) in order. Twelve so far, 10 to 15 minutes each. Each one explains a single idea using your own dance, points at the code, and gives you one command to run.

## The documents

| File | What it is for | When to read it |
|---|---|---|
| [JOURNAL.md](JOURNAL.md) | Dated log: what was done, why, what the evidence was, what comes next | Whenever you come back to the project |
| [lessons/](lessons/README.md) | Teaching notes, one idea each, with runnable examples | To learn how it works |
| [HOW_IT_WORKS.md](HOW_IT_WORKS.md) | The whole pipeline on one page, with links into the lessons and the code | For the big picture, or to find where something happens |
| [DECISIONS.md](DECISIONS.md) | Every design decision: who made it, what the alternatives were, what the evidence was. Also the decisions that are still open and are yours to make | Before changing your mind about something, and to see what is waiting on you |
| [GLOSSARY.md](GLOSSARY.md) | Every term used in the project, in one or two sentences | When a word is unfamiliar |
| [LABELLING.md](LABELLING.md) | How to do the blind judging | When you sit down to judge |
| [specs/](specs/) | Designs for things about to be built, written before the code | To check a plan before it is built |

## The rules the work follows

1. **The base is frozen.** `baseline/` is never edited. New work happens in `dancefb/`. Tests fail if the original grader's results move by accident. ([Lesson 5](lessons/05-a-base-you-can-go-back-to.md))
2. **Evidence before claims.** A sentence like "this is better" comes with the command that shows it and the numbers it printed.
3. **Nothing is accepted on the dance it was tuned on.** A change counts when it holds on planted mistakes, on your blind judgments, and on a dance it was not developed on. ([Lesson 7](lessons/07-blind-judgments-and-agreement.md))
4. **You are the ground truth.** What counts as right, wrong, late or early is your decision. Where the tool needs such a decision and does not have it, it is listed as open in [DECISIONS.md](DECISIONS.md) and not guessed silently.
5. **Everything is explained.** If something was built and you cannot follow why, the explanation is unfinished. Say so.

## Where things are

```
dance-feedback/
  baseline/        the original project, frozen (code, stored results, old review pages)
  dancefb/         the living code
    compare.py       the original grader (an exact copy of the frozen one)
    corridor.py      the new grader: the original, with position judged limb by limb
    pairing.py       the new way of finding when the learner is in each pose
    tempo.py         how long one beat of the music is
    tracks.py        a video reduced to numbers
    dances.py        which videos belong to which dance
    run.py           grades one learner with either grader
    synth.py         planted mistakes
    stress.py        scores a grader on planted mistakes
    score.py         scores a grader against your judgments
  data/
    dances/dance1/   which videos, which camera, and your marks
    tracks/          every video as numbers
    labels/          your judgments
    videos/          the videos themselves (not in version history)
  tools/           commands you run
  tests/           the automatic checks
  docs/            this folder
  out/             results of runs (can always be re-made)
```

## Commands you will use

All from the project folder, in PowerShell.

```powershell
.venv\Scripts\python.exe tools\run_dance.py dance1 --details
```
Grade all five learners and print their feedback.

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor
```
Score a grader on planted mistakes. The graders are `base` (frozen original), `living` (the original in the living code) and `corridor` (the new one). Two more, `paired` and `corridor1`, exist to measure one change at a time (lesson 9).

```powershell
.venv\Scripts\python.exe tools\tempo.py dance1
```
Measure the beat of the music from every recording.

```powershell
.venv\Scripts\python.exe -m pytest -q
```
Run every automatic check.

```powershell
.venv\Scripts\python.exe tools\labeling\label_server.py dance1
```
Open the blind judging page.
