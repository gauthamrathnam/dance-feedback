# Lesson 6: Planted mistakes, a test with a known answer

**In one sentence.** To find out what a grader can and cannot see, take your own reference, spoil it in one known way, and check whether the grader reports exactly that.

## Why it matters for a dance

To judge a grader you need cases where the right answer is known. Real learners need you to judge them, which is slow and limited to the videos you have. A **planted mistake** needs nobody: the computer takes the reference's keypoints, delays three moves by 0.3 s or turns the left arm 60°, and the right answer is known because we made it.

Nothing in this is tied to one dance. Give it any reference and its marks and it builds the same set of cases. So "does the grader generalise?" becomes a number you can compare between dances and between graders. That is what "the measuring stick" means.

## The cases

For dance 1 there are 539, of three kinds.

**Mistakes the grader must flag (189).** Moves late or early by 0.3 s or more. One limb 60° or more off when the pose is reached. One limb taking a path 60° or more off but ending right. A limb that never moves, or goes a quarter of the way. A move done with the other arm or leg, where that changes a pose anyone could see. A move skipped. Two moves done twice.

**Harmless changes the grader must leave alone (97).** A dancer smaller in the picture or standing elsewhere. Longer arms, shorter legs, broad shoulders. Wobbling keypoints. A mirror image. A different frame rate. Every limb held up to 10° differently. Every pose up to 0.05 s early or late. A pose passed through without stopping.

**Open cases (253), reported but not scored.** Everything in between, where the right answer is *your* tolerance: is 30° off wrong? Is 0.15 s late? Is a freeze halfway through a move a mistake in itself? These give a curve ("how big must a change be before it is flagged?") and no pass or fail.

Where the planted mistake goes is chosen from the reference itself: for each move, the limb whose hand or foot travels furthest.

## What the frozen base scored

![The base's scorecard](figures/05_scorecard_base.png)

- Harmless changes left alone: **95 of 97**. It almost never raises a false alarm.
- Planted mistakes caught: **67 of 189**.

(When this lesson was first written the count was 40 of 197. The original has not changed. The ruler was corrected three times, and lessons [9](09-finding-the-moves-again.md) and [10](10-getting-the-work-checked.md) say where and why.)

It is good at what it was tuned for: every late move, almost every skipped move. It misses nearly every mistake made by a single limb at the pose: 4 of 66. Of the 66 limbs that take a wrong path it reports 26, and never as that move being wrong: only as "a move that is not in the dance", when the swing happens to make the whole body pause.

## Why: an average hides one limb

![One limb far off, hidden by the average](figures/04_one_limb_hidden_by_average.png)

Here the left leg is planted 90° off at the end of move 7: sticking straight out sideways. Thigh and shin are each 89° from the reference. But the base compares the *average* over 8 limbs and 8 joints, and thirteen of those sixteen are perfect (only the left thigh, the left shin and the left hip joint are off), so the average is 21.7°. The tolerance is 35°. The move is graded **correct**.

The wrong paths have a different cause: a limb that takes a wrong path but ends in the right place is right at the stop, and the stop is the only moment the base looks at (lesson 3). It notices only when the detour is big enough to look like a stop of its own.

Both are properties of the method, so tuning its numbers will not fix them. They are the reason for the next version, in which **every limb is judged on its own, all the way through the move**. That is your hole-in-the-wall idea, done with joints.

## What this test cannot tell you

The fake learners have your body, your rhythm and your style. Passing these cases shows a grader's logic is sound. It does **not** show that a different person is judged the way you would judge them. Only your blind judgments can show that (lesson 7). A grader has to pass both.

## Where it is in the code

- [dancefb/synth.py](../../dancefb/synth.py): builds the fake learners. One short function per kind of change, and `build_cases()` makes the full list.
- [dancefb/stress.py](../../dancefb/stress.py): grades each case and scores the grader.
- [tests/test_synth.py](../../tests/test_synth.py): checks that each planted change really is what its name says (for example that "60° off" measures 60°).

## Try it

The full scorecard (about 10 seconds):

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader base
```

Plant one mistake yourself:

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson06.py
```

It prints `move 7: correct  position difference 21.7 degrees`. Open [the script](try/lesson06.py), change `LIMB` to `"left arm"` or `DEGREES` to `150`, and run it again.

## Check yourself

1. Why are the "harmless" cases as important as the "mistake" cases?
2. A new grader catches 180 of 189 planted mistakes. Is it ready?
3. The base leaves 95 of 97 harmless changes alone. What are the other two, and are they the base's fault?

<details><summary>Answers</summary>

1. A grader that flags everything catches every mistake. Only the harmless cases show whether it can also stay quiet, and a learner who is told off for nothing stops trusting the tool.
2. Not yet. It must also leave the harmless cases alone, and it must agree with your blind judgments on real learners.
3. Both are "a pose passed through without stopping". The base loses the pose and calls a move missing or wrong. That is the same stop-only limit again.

</details>

## Python in this lesson

- **A function that returns a changed copy.** `synth.limb_off_at_end(K, t, holds, move, limb, degrees)` leaves `K` alone and gives back a new array. Keeping the original untouched is what makes hundreds of cases from one reference safe.
- **A dataclass.** `Case` and `Expect` in `synth.py` are small labelled boxes of values, written with `@dataclass` so Python creates the boilerplate.
- **A set.** `{"wrong", "missing"}` is a collection where only membership matters. `label in {"wrong", "missing"}` asks "is it one of these?".
- **Passing a module as a value.** `run.grade_pair(grader, ...)` takes the grader itself as its first argument, so the same line can test the base or the living code.
