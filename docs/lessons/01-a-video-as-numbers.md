# Lesson 1: A video as numbers

**In one sentence.** A pose model looks at every frame of a video and writes down where 17 points of the body are, and from then on the tool works only with those numbers, never with the picture.

## Why it matters for a dance

A computer cannot "watch" a dance. It can compare numbers. So the first job is to turn "her left hand is up by her head at 3.3 seconds" into numbers that say the same thing. Everything the tool later says about a move is a statement about these numbers, which means the tool can only be as good as they are. If the pose model loses a wrist, the grader is blind there.

## Your own example

![The joints the pose model reports](figures/01_keypoints.png)

This is frame 100 of your reference video (3.33 s). The pose model reports 17 points. Points 0 to 4 are the face (nose, eyes, ears) and the tool ignores them. Points 5 to 16 are the body, always in this order: shoulders, elbows, wrists, hips, knees, ankles, left before right. Odd numbers are the dancer's left.

For each point it gives three numbers:

| number | meaning | left wrist in frame 100 |
|---|---|---|
| x | pixels from the left edge of the picture | 643 |
| y | pixels from the **top** edge (so a higher hand has a *smaller* y) | 761 |
| confidence | how sure the model is, 0 to 1 | 0.89 |

Your reference video has 245 frames, so the whole dance is a block of 245 × 17 × 3 numbers. In the code that block is called the **keypoints**, and its **shape** is `(245, 17, 3)`.

In the reference, only 1.8% of body-joint readings have confidence under 0.5. For learner 3 it is 17%, which is one reason that learner's grades are the least trustworthy.

## Tracks: the video is read once

Finding the keypoints is slow (about 0.7 s per frame on this laptop). So it is done once per video and saved. The saved file is called a **track** and holds everything grading needs:

- `keypoints`: the block of numbers above
- `times`: the true time of every frame in seconds (phones do not film at exactly 30 frames per second, so this is read from the video file and not assumed)
- `audio`: the soundtrack, used to line up the music
- `width`, `height`: the picture size

Tracks live in `data/tracks/`. Grading a learner from tracks takes a fraction of a second and never opens a video.

## Where it is in the code

- `baseline/code/pose_test.py` makes the keypoints from a video (person detector, then pose model).
- [dancefb/tracks.py](../../dancefb/tracks.py) defines a track and loads and saves it.
- `tools/extract_tracks.py` builds the track files.

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson01.py
```

It prints the shape, the left wrist in frame 100, and the moment your left hand is highest (4.57 s). Open [the script](try/lesson01.py): it is 20 lines. Change `LEFT_WRIST = 9` to `10` and you get the right wrist.

## Check yourself

1. The right ankle is point 16. Which three numbers does `K[100, 16]` hold?
2. Why is the *smallest* y the *highest* hand?
3. What would `K[:, 9, 2]` give you?

<details><summary>Answers</summary>

1. Its x, its y and the model's confidence, in frame 100.
2. y is counted downwards from the top edge of the picture.
3. The confidence of the left wrist in every frame: 245 numbers.

</details>

## Python in this lesson

- **Array.** A NumPy array is a block of numbers. `K.shape` tells you its size along each direction.
- **Indexing.** `K[100, 9]` picks frame 100, joint 9. Counting starts at 0.
- **Slicing.** A colon means "all of them": `K[:, 9, 1]` is every frame, joint 9, number 1 (y). `K[:, 5:, 2]` is every frame, joints 5 onwards, number 2.
- **Doing sums on a whole array.** `(K[:, 5:, 2] < 0.5).mean()` checks every confidence at once and gives the share that are under 0.5. No loop needed.
