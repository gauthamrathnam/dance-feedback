# Dance feedback

Compares a learner's phone video of a dance with the choreographer's reference video and says, move by move, what was correct, late, early, wrong or missing, which body part, and when.

Final project for DATASCI 507 (University of Michigan, Fall 2026). The report is in [`report/`](report/).

## Hello! Try it while you read and grade

While you read the code and the report, you are welcome to run the tool yourself on the videos in this repository. It takes about 20 minutes, most of it waiting for installs and for the body finder. You will use the two screens the choreographer and the learner would use: the page where the choreographer marks the moves, and the page that plays each learner beside the reference with feedback on every move.

You need Windows, [Python 3.12 or 3.13](https://www.python.org/downloads/) and about 3 GB of free disk space. Run each command in PowerShell.

**1. Download the project.** On this page click **Code**, then **Download ZIP**, unzip it, and open PowerShell in the unzipped folder (or `git clone` it).

**2. Install what it needs** (about 1 GB, done once):

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt torch transformers pillow
```

**3. Make a dance folder** with the choreographer's video as the reference and two learners to grade:

```powershell
mkdir my_dance\reference, my_dance\trainee
```

```powershell
copy data\videos\IMG_1457.mov my_dance\reference\ ; copy data\videos\IMG_1496.mov my_dance\trainee\ ; copy data\videos\IMG_8180.mov my_dance\trainee\
```

**4. Mark the moves of the reference.** This finds the body in the video (the first run also downloads two models, about 520 MB), guesses where each move ends, and opens the marks page in your browser:

```powershell
.venv\Scripts\python.exe tools\make_reference.py my_dance
```

On the page, play the video, look at the speed graph, and fix the marks: drag a blue line to move a mark, or press **S** or **E** to add one where the video is paused. The choreographer's own marks found 16 moves; the first guess usually finds 15. Press **Save**, then press Ctrl+C in PowerShell.

**5. Grade the learners.** This grades every video in `my_dance\trainee\` and opens the feedback page:

```powershell
.venv\Scripts\python.exe tools\grade_folder.py my_dance
```

Pick a learner at the top, then click any move to watch that move side by side, with the label (correct, late, early, wrong or missing) and the reason. The same feedback is written as text in `my_dance\feedback\`.

To try other videos, put any of the files from `data\videos\` in the trainee folder and run step 5 again; the paragraph **The videos** near the end of this page says who is in each. Full directions for your own videos are in [`docs/HOW_TO_USE.md`](docs/HOW_TO_USE.md).

## How it works

1. **Pose extraction** with two pretrained Hugging Face models: RT-DETR (`PekingU/rtdetr_r50vd_coco_o365`) finds the dancer, ViTPose (`usyd-community/vitpose-base-simple`) returns 17 body keypoints per frame. No model is trained.
2. **Clean-up**: keypoints are smoothed, centred on the hips and scaled by torso length.
3. **Moves**: a move ends where body speed dips (a stop). The choreographer marks the reference's moves once.
4. **Music sync**: the two soundtracks are lined up.
5. **Matching**: dynamic programming pairs the learner's stops with the reference's poses.
6. **Grading**: each paired move is checked for position and timing.

Three graders share steps 1 to 5 and differ in step 6:

| Name | Flag | Position is wrong when |
|---|---|---|
| Original | `--grader living` | the weighted average over limbs is more than 35° off |
| One-limb | `--grader onelimb` | as the original, or any one clearly seen limb is more than 50° off at the pose |
| Every-limb | `--grader corridor` | any limb fails to make the move, ends more than 35° off, or leaves a 35° corridor on the way |

`tools\grade_folder.py` takes the one-limb grader (its default) or the original. `tools\demo.py` runs all three unless you name one. `tools\stress_test.py` scores the one you name.

## Results in brief

539 test cases with a known answer are built by editing the reference's own keypoints (`dancefb/synth.py`).

| Grader | Planted mistakes caught | Harmless changes left alone |
|---|---|---|
| Original | 67 of 189 | 95 of 97 |
| One-limb | 128 of 189 | 95 of 97 |
| Every-limb | 185 of 189 | 96 of 97 |

On real dancers the every-limb grader over-flags (8 to 14 of 16 moves per learner), so the report compares the original and the one-limb grader, and the one-limb grader is the final one. On three validation videos judged blind by the choreographer (48 moves), the graders agreed with those verdicts on 16 (original) and 22 (one-limb) moves; after one timing fix, on 34 and 36. Details, figures and limitations are in the report.

## Set up

Python 3.12 or 3.13.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Grade your own videos

Two commands. Full directions are in [`docs/HOW_TO_USE.md`](docs/HOW_TO_USE.md).

Put one reference video in `my_dance\reference\` and any number of learner videos in `my_dance\trainee\`. The same song must be audible in all of them.

**1. Prepare the reference.** Finds the choreographer's moves and opens a page in your browser where you check and correct the move marks, then save:

```powershell
.venv\Scripts\python.exe tools\make_reference.py C:\path\to\my_dance
```

**2. Grade every learner.** Writes `my_dance\feedback\<video>.txt` for each learner and opens a page that plays each learner beside the reference, move by move, with the label and the reason:

```powershell
.venv\Scripts\python.exe tools\grade_folder.py C:\path\to\my_dance
```

Both commands also need `torch`, `transformers` and `pillow` for the pose step (a few minutes per video on a laptop CPU; each video is only processed once).

## Reproduce the report's numbers

Grade the choreographer's two later takes with all three graders:

```powershell
.venv\Scripts\python.exe tools\demo.py
```

Score a grader on the 539 planted cases:

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader onelimb
```

Run the tests:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Redraw the other figures and `report\figures\numbers.json` (run `stress_test.py` for `living`, `onelimb` and `corridor` first; the learners' tracks are not in this copy, so their counts are kept as stored):

```powershell
.venv\Scripts\python.exe tools\report_figures.py
```

Redraw the two validation figures from the saved labels in `report\figures\validation.json`:

```powershell
.venv\Scripts\python.exe tools\validation_figures.py
```

Extract keypoints from a new video (also needs `torch`, `transformers` and `pillow`; a few minutes per video on a laptop CPU):

```powershell
python baseline\code\pose_test.py my_video.mov
```

## What is in this repository, and what is not

| Folder | Holds |
|---|---|
| `dancefb/` | the library: `compare.py` (original grader), `onelimb.py`, `corridor.py`, `pairing.py`, `synth.py` and `stress.py` (planted cases and their scoring) |
| `tools/` | command-line scripts |
| `tests/` | the test suite |
| `baseline/code/` | the first version of the tool, frozen, including the pose-extraction script |
| `data/` | the dance's description and hand marks, the choreographer's own keypoint tracks, and the videos |
| `docs/` | lessons that explain every idea in plain language, the work journal and the design decisions |
| `report/` | the report, its figures and the scripts that make them |

**The videos** are in `data/videos/`, shared with the permission of everyone in them. Reference: `IMG_1457`. The choreographer's later takes: `IMG_1540` (C1), `IMG_1541` (C2), `IMG_1549` (V1). Learners: `IMG_1462` (L1), `IMG_1496` (L2), `IMG_3625` (L3), `IMG_3041` (L4), `IMG_8180` (L5). `data/videos/side_by_side/` plays each learner beside the reference.

**Not included:** the learners' keypoint tracks and stored results; `baseline\code\pose_test.py` recomputes the keypoints from the videos. The choreographer's own tracks are included without their sound; the music offsets measured with the sound are saved in `data/tracks/music_offsets.json`. Tests that need the missing data are skipped and say so (77 run, 25 are skipped).

## Use of AI

This project was built with Claude (Anthropic). See the report for who did what.
