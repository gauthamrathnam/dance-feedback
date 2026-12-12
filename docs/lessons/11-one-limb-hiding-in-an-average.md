# Lesson 11: One limb hiding in an average

> **Note, 11 December 2026.** The every-limb grader's code was removed from the project after this lesson was written. Its column in the tables below is the record from that day; `lesson11.py` now prints the original and the one-limb grader only.

**In one sentence.** The original grader judges a pose by the *average* over several limbs, so your hand could be off your hip for five moves and still pass; a new grader option, `onelimb`, keeps everything the original does and adds one question per move: is any single limb far off at the pose?

## Why it matters for a dance

On 10 December you filmed two more takes of dance 1 (IMG_1540 and IMG_1541). In both, your right hand was not on your hip from move 5 to move 9. You confirmed that is a real mistake. The original grader called all of those moves correct in both videos.

A teacher would never average. "Your legs, your left arm and your head are perfect, so the hand does not matter" is not how anyone corrects a dancer.

## What went wrong, in numbers

Move 5 in IMG_1541, limb by limb, at the pose:

| Limb | Degrees from your reference |
|---|---|
| right forearm | 57 |
| every other limb | 0 to 10 |

The original turns these into one number, weighting the limbs the move is "about" more heavily. That number was **20**. Its limit (`T_POSE`) is **35**. So: correct.

Moves 6 to 9 are worse for the original, because those moves are about the *left* arm only. The right forearm barely counts in their average at all.

## What the new option does

`dancefb/onelimb.py` runs the original grader first and changes nothing about the pairing of poses and stops, the timing, or missing and added moves. Then, for each move:

1. Take the direction of each of the eight limbs (upper arms, forearms, thighs, shins) at the pose, in your reference and in the learner.
2. If any one limb is more than **50°** apart, the move is "wrong" and that limb is named.

Three rules keep it from over-flagging:

- **A mistake is reported where it starts.** Your hand was off at moves 5, 6 and 7 by more than 50°. The dance does not ask the right forearm to go anywhere in moves 6 and 7 (your reference's forearm turns less than 25°). So those are the same mistake, carried. Move 5 is flagged; moves 6 and 7 keep their label and carry a note.
- **A limb pointing at the camera is not judged.** At move 14 your reference's left upper arm looks 0.27 of its usual length, because it points towards the phone. Its direction on screen is then close to meaningless: the two new takes read 102° and 69° "off" there, on a move you said was fine. This grader only judges a limb that looks at least 0.4 of its usual length in both videos.
- **A move just before a skipped move is left alone.** If the next move was not found, the stop this move was paired with may really belong to the missing one.

## The second bug: why IMG_1540's hand was invisible

The every-limb grader caught the hand in IMG_1541 and missed it in IMG_1540, though the forearm measured the same (58°, 57°, 51°). The reason was not the grader's limit.

To decide whether a limb points at the camera, the code compares the limb's length in a frame with its *usual* length. "Usual" was taken over the **whole video**. In IMG_1540 you walk up to the phone after dancing. In those frames you are huge, and so is your forearm:

| Right forearm, IMG_1540 | Usual length (torso lengths) |
|---|---|
| over the whole video | 4.16 |
| during the dance only | 0.49 |

Against 4.16, your forearm during the dance looked tiny, as if it were pointing straight at the lens, and it was not judged. `onelimb` measures "usual" between the first and last pose only. Every limb in both takes is then fully trusted.

The same whole-video measure is still inside the original grader and the every-limb grader. It was not changed there today, because that would change their results for everyone and needs its own before-and-after check.

## Where 50° comes from

Three sources, and they agree:

- **Your own takes.** Leaving the hand out, 95 of every 100 limb readings in your two new takes are within 31° to 35° of your reference. The largest reading on a move you said was fine was 40° (left upper arm, move 12, the take with the phone on the floor).
- **Your mistake.** The hand read 51° to 58° on the moves where it was clearly off.
- **The planted cases.** The measuring stick says a limb 60° off must be caught and treats 20° to 50° as your call.

50° sits above everything you called fine and below everything known to be wrong.

**Be suspicious of this number.** It was chosen with those two videos in view, and they are both you. It is a first value, not a derived one.

## What the two measuring sticks say

Planted mistakes (539 cases):

| | Original | onelimb | Every-limb |
|---|---|---|---|
| Mistakes caught, of 189 | 67 | **128** | 185 |
| of which: limb off at the end pose, of 66 | 4 | **64** | 66 |
| Harmless changes left alone, of 97 | 95 | 95 | 96 |

No family of cases got worse than the original.

Real dancers (moves of the dance called "wrong"; extra stops the dancer added are not counted here):

| Video | Original | onelimb | Every-limb |
|---|---|---|---|
| IMG_1540 (you) | 0 | 1 | 4 |
| IMG_1541 (you) | 0 | 1 | 5 |
| L1 | 1 | 5 | 12 |
| L2 | 3 | 5 | 10 |
| L3 | 5 | 9 | 14 |
| L4 | 0 | 2 | 8 |
| L5 | 1 | 2 | 11 |

On your two takes it does exactly what you asked: the hand, once, and nothing else new.

## What this does not show

- **13 more moves are called wrong across the five learners, and nobody knows yet whether those are right.** Only your judgments of those moves can say.
- It still misses a limb that takes a wrong *path* but ends in the right place (27 of 66). That is the every-limb grader's check C.
- It does not catch the hand if the hand is off by less than 50°.
- The low camera in IMG_1540 has not been studied. The 40° reading at move 12 may be the camera.

## Try it yourself

```
.venv\Scripts\python.exe docs\lessons\try\lesson11.py
.venv\Scripts\python.exe tools\run_dance.py dance1 --grader onelimb
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader onelimb
```

The first prints the table for move 5 above, then the three graders side by side. Change `VIDEO`, `MOVE` or `LIMIT` at the top and run it again.

## Check yourself

1. A move is about the left arm only. The learner's left arm is perfect and the right leg is 80° off at the pose. What does the original say, and what does `onelimb` say?
2. Why does `onelimb` not flag moves 6 and 7 in your takes, when the forearm is 56° and 52° off there?
3. You film a learner who walks to the phone to stop the recording. Which number in the original's code does that distort, and in which direction?
4. Why is "it gave the right answer on IMG_1540 and IMG_1541" weak evidence for the 50° limit?

<details><summary>Answers</summary>

1. The original: correct, because the right leg has almost no weight in a move about the left arm. `onelimb`: wrong, right thigh or shin named, as long as the leg can be seen clearly.
2. Your reference's right forearm turns less than 25° in those moves, so the dance asks nothing new of it, and it was already flagged at move 5. It is one mistake, reported once.
3. The limb's "usual length". It becomes far too big, so during the dance the limb looks short, is taken to be pointing at the camera, and is not judged.
4. The limit was chosen while looking at those two videos. Any number between 41 and 50 would give the same answer on them. Evidence has to come from videos that played no part in choosing it: the planted cases partly, and your judgments of the five learners properly.

</details>

## Python in this lesson

- **`np.percentile(length, 90, axis=0)`.** "The value that 90% of the numbers are below", worked out separately for each column (each limb). It is a sturdier "usual" than the maximum, which one freak frame can set. It was still fooled here, because more than 10% of the frames were of you close to the phone.
- **A mask.** `dancing = (d.t >= start) & (d.t <= end)` makes a list of True and False, one per frame. `length[dancing]` keeps only the True rows. This one line is the fix for the second bug.
- **`from .compare import *`.** "Bring in every name that module offers." It is why `onelimb` can stand in for the original anywhere: it has all the same functions, and replaces just one, `compare`.
- **A set comprehension.** `{row["ref"] for row in rows if row["label"] == "missing"}` builds the set of move numbers that were not found, in one line.
