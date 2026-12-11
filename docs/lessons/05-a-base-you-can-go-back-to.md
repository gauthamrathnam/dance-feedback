# Lesson 5: A base you can go back to

**In one sentence.** The grader you handed over is kept frozen and under automatic checks, so every later change can be compared with it and undone if it makes things worse.

## Why it matters for a dance

The goal changed from "grade this dance" to "grade other dances too". Chasing that means changing code that currently works on this dance. Without a fixed point to compare against, it is easy to improve one learner's result, quietly break another's, and not notice for a week. You said you liked keeping the base "in case we need to regress". This lesson is how that is done.

## The three parts

**1. Two copies of the grader.**

| folder | what it is | rule |
|---|---|---|
| `baseline/code/` | the files exactly as handed over, byte for byte | never edited |
| `dancefb/` | the living code that changes | everything new goes here |

On day one `dancefb/compare.py` was an exact copy of `baseline/code/dance_compare.py`. Any tool can run either one: `--grader base` or `--grader living`.

**2. Version history (git).** The project folder is a git repository. Git stores a snapshot of every file each time work is **committed**, with a message saying what changed and why. Any old snapshot can be brought back. The first snapshot has a permanent name, the **tag** `base-v0`.

The project folder on the laptop must not be made public as it is: the videos and tracks are your friends' movement and sound. What goes on GitHub is a separate copy with none of that in it, made by `tools/make_public_copy.py`. If you are reading this on GitHub, you are reading that copy.

**3. Tests that say "nothing changed".** A **test** is a small program that checks one fact and says pass or fail. There are three kinds here:

- *The frozen base still gives the stored results.* The base is run on all five learners and compared, number by number, with the results that were in the hand-over folder. On this laptop they match to within 0.000002.
- *The living original grader still gives its golden results.* A **golden file** is a saved result that a later run must reproduce. There are ten (five learners, with 15 and with 16 moves). If a change to the living code alters any label or any measured number, a test fails and names exactly what moved.
- *New graders can only be better.* Lesson 6's scorecard is saved for the base, and a test fails if the living grader gets fewer cases right than the base in any family.

Changing a golden file is allowed, but only on purpose: it is re-made with `tools/make_golden.py` and the reason is written in the journal.

## Your own example

When the 16-move list was rebuilt (the old chat's copy was lost), there was a way to check it: the old chat had reported the counts it got for each learner. The rebuilt list gives the same counts for all five, for example learner 2: 8 correct, 1 late, 3 early, 3 wrong, 1 missing. That check is now a test, so it is re-run every time.

## Where it is

- [baseline/README.md](../../baseline/README.md): what is frozen and where it came from
- [tests/test_base.py](../../tests/test_base.py), [tests/test_golden.py](../../tests/test_golden.py), [tests/test_stress.py](../../tests/test_stress.py)
- `tests/golden/`: the saved results

## Try it

Run every test (takes about half a minute; a dot is a pass):

```powershell
.venv\Scripts\python.exe -m pytest -q
```

See the history:

```powershell
git log --oneline
```

See everything that has changed since the frozen base, file by file:

```powershell
git diff base-v0 --stat
```

## Check yourself

1. You change the arrival tolerance in `dancefb/compare.py` from 0.15 to 0.20 s and run the tests. What happens?
2. What happens if you make the same change in `baseline/code/dance_compare.py`?
3. A new grader catches more planted mistakes but changes learner 1's labels. Is that allowed?

<details><summary>Answers</summary>

1. `test_golden.py` fails and lists every move whose label or numbers changed. Nothing is broken: the test is telling you what your change did.
2. `test_base.py` fails. That file must not be edited. Undo it with `git checkout -- baseline`.
3. Yes, if it is a *new* grader living beside the original one. The original stays pinned by its golden files, so the two can always be compared. Whether the new labels are *better* is decided by your blind judgments (lesson 7), not by the tests.

</details>

## Python in this lesson

- **A test is a function whose name starts with `test_`.** The program `pytest` finds them all and runs them.
- **`assert`.** `assert a == b` does nothing if it is true and stops with an error if it is not. A test passes when none of its asserts fail.
- **Modules.** Each `.py` file is a module. `from dancefb import compare` loads `dancefb/compare.py` so its functions can be used as `compare.something()`. The base is loaded the same way from a different file, which is how one runner can drive both graders.
