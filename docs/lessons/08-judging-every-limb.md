# Lesson 8: Judging every limb (the corridor grader, version 1)

> **Note, 11 December 2026.** The every-limb grader and the second way of pairing in this lesson were dropped (report, Section V-A) and their code was removed from the project. The lesson stays as a record of what was tried; its try-it script is gone.

**In one sentence.** The new grader keeps everything the original does well and replaces its one averaged position number with three checks on every limb, and its first result is a warning as much as a success.

## Why it matters for a dance

Lesson 6 showed that the original cannot see one limb going wrong. Your own rule for what "right" means was the hole in the wall: every body part must fit, all the time, with a margin. A single average measured once at the stop is the opposite of that.

## The three checks

For every move the learner did, each limb is asked:

**A. Did it make the move?** Of the movement your limb makes in this move, how much did theirs make, counted from their own starting pose? Under a third: *"did not make the move"*. Only asked of limbs the move is about, and a limb counts as that if part of it turns 45° or its hand or foot travels 0.4 torso lengths. The travel half is new, and it is what makes steps visible.

**B. Does it end in the right place?** At the pose, is this limb within the margin of yours? Each limb on its own. No averaging.

**C. Does it stay in its corridor on the way?** Frame by frame through the move, is it ever outside the margin for 0.1 s or more?

One limb failing one check makes the position wrong, and the feedback says which limb and which check: *"left shin 89 deg off at the pose"*.

Timing is untouched. Before shapes are compared, the two versions of the move are lined up at five moments (old pose, start, halfway, arrival, new pose), so a learner who waits and then does the move properly is *late*, not *wrong*.

## Result on planted mistakes

![Original and corridor grader on planted mistakes](figures/06_base_and_corridor.png)

| | original | every-limb checks | every-limb checks and the new pairing (lesson 9) |
|---|---|---|---|
| planted mistakes caught | 67 of 189 | 167 of 189 | **185 of 189** |
| the same, counted more strictly (lesson 9) | 41 | 167 | 185 |
| harmless changes left alone | 95 of 97 | 95 of 97 | 96 of 97 |

Two and a half times as many mistakes caught by the limb checks alone, and not one more false alarm on the harmless cases. The leg from lesson 6, 89° off, is now reported as exactly that. The picture shows the last column.

(These are today's numbers. When this lesson was first written they were 40, 161 and 197. Since then the ruler was corrected and the path check fixed, and an independent review found and fixed more. Lessons [9](09-finding-the-moves-again.md) and [10](10-getting-the-work-checked.md) have the whole story.)

What the limb checks alone still miss, and why:

- **A wrong path, 51 of 66.** The misses cluster around the one pose with no stop (lesson 3). A limb swinging out of line changes the body's speed, which moves the stops, which makes the tool pair the wrong moments. The average used to hide that. Per-limb checks expose it. This was the reason to improve how moves are found and paired, and with the new pairing it is 65 of 66.
- **The other arm or leg, 2 of 3.** The moves are called wrong and the limbs are named, but the feedback does not say "other arm". The original has a line for that which the new grader does not use yet.

## Result on your five real learners: the warning

With the same settings, the corridor grader calls **8 to 14 of 16 moves wrong for every learner**. Learner 1, whom you reviewed as almost entirely correct, gets 12 wrong.

That cannot be right, and the numbers show where it comes from. How far each limb is from yours at the pose, over all five learners:

| limb | half of readings are under | one in ten is over | share over 35° |
|---|---|---|---|
| thighs and shins | 3° to 8° | 13° to 23° | 0 to 5% |
| upper arms | 12° to 14° | 55° to 66° | 22 to 23% |
| forearms | 14° to 15° | 97° to 133° | 29 to 34% |

Legs on real people sit very close to yours. Arms, forearms above all, are often far off. Some of that is real difference in how people hold their arms. Some is the flat picture: a forearm near the head or pointing at the camera can read 100° differently for almost the same pose (lesson 2).

So **one margin for every limb is wrong**. 35° is loose for a leg and far too tight for a forearm. The planted tests could not show this, because the fake learners have your arms.

## What this teaches

1. **A grader can ace the planted tests and still be unusable.** This is why there are two measuring sticks, and why the original stays the default.
2. **The margin has to come from data, limb by limb and move by move.** That is the plan in the design: film two more takes of yourself, and how much *you* vary sets each limb's corridor. Where your own forearm reads 60° differently between takes, the corridor is wide. Where your shin never varies, it is tight.
3. **Your blind judgments decide the rest.** They will show which of those arm differences you actually count as wrong.

## Where it is in the code

- dancefb/corridor.py (not in the public copy): about 200 lines. `check_position()` runs the three checks. `compare()` calls the original grader and replaces the position verdict.
- docs/specs/2026-12-10-corridor-grading.md (not in the public copy): the design and the reasons.
- [tests/test_stress.py](../../tests/test_stress.py): holds it to "never worse than the base, never worse than itself".

## Try it

The same planted mistake, judged by both graders:

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson08.py
```

Change `WHERE` to `"on the way"` in the script (not in the public copy) to plant a wrong path.

The scorecard:

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor
```

Wait until you have done the blind judging before running `run_dance.py --grader corridor --details`: it prints per-move answers for your learners.

## Check yourself

1. Why is check A measured from the learner's *own* starting pose and not from yours?
2. The corridor grader flags 12 of learner 1's 16 moves. Give two different explanations, and say what would tell them apart.
3. Why not simply raise the margin from 35° to 100° so the forearms pass?

<details><summary>Answers</summary>

1. So that a steady personal style (an elbow always a bit wide) is not read as "did not move". Only the movement counts.
2. Either learner 1 really has that many limb differences and the original was too lenient, or the margin is too tight for arms and the tool is nagging. Your blind judgments of learner 1 tell them apart.
3. Then a leg 90° off passes too, and the grader is blind again. Different limbs need different margins.

</details>

## Python in this lesson

- **Building on existing code.** `corridor.py` starts with `from .compare import *`, which brings in everything the original offers, and then defines its own `compare()`. Whoever asks the corridor module to compare gets the new one. Everything else is shared.
- **A function with a default.** `check_position(..., whole_move=True)` can be called without the last argument. It is passed as `False` only when the previous pose was not found.
- **Looping over two lists at once.** `for limb, at_pose, on_way in zip(names, a, b):` walks through three lists side by side.
