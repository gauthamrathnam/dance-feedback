# Dance feedback

Compares a learner's phone video of a dance with the choreographer's reference video and says, move by move, what was correct, late, early, wrong or missing, which body part, and when.

Final project for DATASCI 507. The report is in [`report/`](report/).

## Hello! Try it while you read and grade

The repository includes the videos, so the whole pipeline can be run end to end: pose extraction, the local page where the choreographer marks the moves, and the local page that plays each learner beside the reference with per-move feedback. Allow about 20 minutes, most of it installs, model downloads and CPU inference.

Developed and tested on Windows 11 with Python 3.12 and 3.13; commands are written for PowerShell. The code is plain Python with no Windows-only dependency, but other platforms are untested. Needs about 3 GB of disk (PyTorch, plus about 520 MB of model weights from the Hugging Face Hub on first run).

```powershell
git clone https://github.com/gauthamrathnam/dance-feedback.git
cd dance-feedback
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt torch transformers pillow

# a dance folder: one reference, any number of trainees (here L2 and L5)
mkdir my_dance\reference, my_dance\trainee
copy data\videos\IMG_1457.mov my_dance\reference\
copy data\videos\IMG_1496.mov my_dance\trainee\
copy data\videos\IMG_8180.mov my_dance\trainee\

# 1. extract the reference's keypoints, propose move boundaries, serve the marks page on 127.0.0.1:8800
.venv\Scripts\python.exe tools\make_reference.py my_dance

# 2. extract each trainee's keypoints, grade, write the feedback page and open it
.venv\Scripts\python.exe tools\grade_folder.py my_dance
```

**Step 1, the marks page.** The automatic segmentation usually proposes 15 moves for this routine; the choreographer's own marks have 16 (it merges moves 4 and 5, where the reference does not come to a clean stop). Drag a mark on the speed plot, or press **S** / **E** to add one at the paused frame, then **Save** (writes `my_dance\marks.txt`) and stop the server with Ctrl+C.

**Step 2, the feedback page.** Pick a trainee, then click a move to play it in both videos and freeze on its end pose, with the label and the reason. The same feedback is written as text to `my_dance\feedback\<video>.txt`. The page is static HTML in `my_dance\feedback\page\`.

Keypoints are cached in `my_dance\work\`, so each video goes through the pose models once. `--grader living` runs the original grader instead of the final one; `--pose-python PATH` points both tools at a different interpreter for the pose step if you keep PyTorch in a separate environment. Details: [`docs/HOW_TO_USE.md`](docs/HOW_TO_USE.md).

## How it works

1. **Pose extraction** with two pretrained Hugging Face models, used as is: RT-DETR (`PekingU/rtdetr_r50vd_coco_o365`) for the person box, ViTPose (`usyd-community/vitpose-base-simple`) for 17 COCO keypoints per frame. Nothing is trained or fine-tuned.
2. **Normalisation**: keypoints under 0.5 confidence are treated as unseen (interpolated for continuity, zero weight in comparisons); tracks are smoothed over 7 frames, centred on the hips and scaled by torso length.
3. **Segmentation**: a move ends at a stop, a local minimum of mean joint speed. The choreographer corrects the reference's boundaries once, by hand.
4. **Music sync**: cross-correlation of the two soundtracks' onset envelopes gives the time offset between the videos.
5. **Alignment**: dynamic programming (Needleman-Wunsch style) pairs the learner's stops with the reference's end poses, in order, at the lowest total cost. An unpaired pose is a missing move; an unpaired stop is an added one.
6. **Grading**: each paired move is checked for position at the end pose and for timing against the music.

Two graders share steps 1 to 5 and differ in step 6. The one-limb grader is the final one; the original is where it started, kept for comparison:

| Name | Flag | Position is wrong when |
|---|---|---|
| Original | `--grader living` | the weighted mean difference over limbs and joints exceeds 35°. Weights come from how far each limb turns in the reference's own move: `0.25 + min(turn / 45°, 1)` |
| One-limb | `--grader onelimb` | as the original, or any one clearly seen limb is more than 50° off at the end pose, or a joint is bent 24° or more where the reference's is straight. A held error is reported once, where it starts |

Both call a move late or early when it arrives more than 0.15 s off the music, and missing when the learner never stops at the pose and a limb is more than 45° off in passing. All thresholds are constants at the top of [`dancefb/compare.py`](dancefb/compare.py) and [`dancefb/onelimb.py`](dancefb/onelimb.py), set by hand from the choreographer's review of real videos; the report says where each came from.

## Results in brief

Agreement with the choreographer's own move-by-move verdicts:

| Videos | Verdicts | Original | One-limb |
|---|---|---|---|
| 4 training videos (rules were shaped on these) | 65 | 47 | 64 |
| 3 held-out videos, judged blind, code frozen | 48 | 16 | 22 |
| The same 3 after one timing fix (not blind) | 48 | 34 | 36 |

A synthetic check: 539 cases with a known answer, built by editing the reference's own keypoints (`dancefb/synth.py`).

| Grader | Planted mistakes caught | Harmless changes left alone |
|---|---|---|
| Original | 67 of 189 | 95 of 97 |
| One-limb | 128 of 189 | 95 of 97 |

A third grader that judged every limb through the whole move caught 185 of the 189 planted mistakes but called 8 to 14 of 16 moves wrong for every real learner, so it was dropped; its code is not included. Figures, the breakdown of the remaining disagreements and the limitations are in the report.

## Reproduce the report's numbers

These need only `requirements.txt` (NumPy, SciPy, PyAV, OpenCV, Matplotlib, pytest); they run from the stored keypoint tracks, without PyTorch.

```powershell
.venv\Scripts\python.exe -m pytest -q                                    # 56 pass, 24 skip (see "Not included")
.venv\Scripts\python.exe tools\demo.py                                   # both graders on the choreographer's takes C1 and C2
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader onelimb    # the 539 planted cases; also --grader living
.venv\Scripts\python.exe tools\report_figures.py                         # the planted-case figures and numbers.json (after stress_test for both graders)
.venv\Scripts\python.exe tools\validation_figures.py                     # the two validation figures, from report\figures\validation.json
```

To extract keypoints from a single video outside a dance folder (needs `torch`, `transformers`, `pillow`): `python baseline\code\pose_test.py my_video.mov`.

## What is in this repository

| Path | Holds |
|---|---|
| `dancefb/compare.py` | the original grader, and the shared steps: normalisation, stops, music sync, alignment, timing |
| `dancefb/onelimb.py` | the final grader: wraps `compare.py` and adds the per-limb checks |
| `dancefb/run.py` | `grader(name)` and `grade_pair(...)`: the entry points the tools and tests use |
| `dancefb/folder.py`, `marks_server.py`, `feedback_page.py` | the dance-folder workflow and the two local pages |
| `dancefb/synth.py`, `stress.py` | the planted cases and their scoring |
| `tools/` | command-line scripts (`make_reference.py`, `grade_folder.py`, and the ones above) |
| `tests/` | pytest suite; `tests/golden/` pins stored results so a rule change cannot shift labels unnoticed |
| `baseline/code/` | the first version of the tool, frozen, including the pose-extraction script |
| `data/` | the dance's description and hand marks, the choreographer's own keypoint tracks, and the videos |
| `docs/` | `HOW_TO_USE.md`, the design decisions (`DECISIONS.md`), the work journal, and lessons written for the author while learning Python |
| `report/` | the report, its figures and the scripts that make them |

**The videos** are in `data/videos/`, shared with the permission of everyone in them. Reference: `IMG_1457`. The choreographer's later takes: `IMG_1540` (C1), `IMG_1541` (C2), `IMG_1549` (V1). Learners: `IMG_1462` (L1), `IMG_1496` (L2), `IMG_3625` (L3), `IMG_3041` (L4), `IMG_8180` (L5). `data/videos/side_by_side/` plays each learner beside the reference.

**Not included:** the learners' keypoint tracks and stored results; they can be recomputed from the videos. The choreographer's own tracks are included without their sound; the music offsets measured with the sound are saved in `data/tracks/music_offsets.json`. Tests that need the missing data skip with a reason.

## Use of AI

This project was built with Fable 5.2 and Opus 5.5
