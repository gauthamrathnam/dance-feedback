# baseline: the frozen original

This folder is the project exactly as it stood on 10 December 2026, when work moved from the
earlier chat to this repository. **Nothing in here is ever edited.** It is the fixed point
that every later change is compared against, and the version to go back to if a change turns
out worse.

| Folder | What it holds |
|---|---|
| `code/` | The original scripts, byte for byte: `dance_compare.py` (the comparison), `evaluate_all.py`, `report_numbers.py`, `sanity_tests.py`, `pose_test.py`, `confidence_overlay.py`, the figure scripts, and the 15-move hand marks. |
| `results/` | The results saved from the earlier work: one folder per learner (`results.json`, `feedback.txt`, `timeline.png`) and `evaluation/`. |
| `pages/` | Two review pages that only existed in the earlier chat's cloud workspace, recovered from the published artifacts: `reference_moves/` (tick the limbs each move is about) and `grading_review/` (agree or disagree with each grade). |

The public copy of this project holds `code/` only. `results/` and `pages/` contain the learners' results, so they stay
private, and there `tests/test_base.py` is skipped. The tag `base-v0` belongs to the private history.

## How the base is protected

- `tests/test_base.py` runs `code/dance_compare.py` on all five learners and checks the output
  against `results/`. It passes today: the base reproduces on this laptop to within 0.00001.
- Git tag `base-v0` marks the commit where the living code (`dancefb/`) was still an exact
  copy of this folder's `dance_compare.py`.

## Going back to it

The base can always be run directly, whatever state the living code is in:

```powershell
.venv\Scripts\python.exe tools\run_dance.py dance1 --grader base --marks marks_15.txt
```

The original source folder, `Downloads\Stats507_Final`, was copied from and not changed.
