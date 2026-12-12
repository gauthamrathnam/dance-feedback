# Lesson 9: Finding the moves again, and correcting the ruler

> **Note, 11 December 2026.** The every-limb grader and the second way of pairing in this lesson were dropped (report, Section V-A) and their code was removed from the project. The lesson stays as a record of what was tried; its try-it script is gone.

*This lesson was corrected the day it was written, after an independent review. The numbers below are today's. [Lesson 10](10-getting-the-work-checked.md) says what was wrong and how it was found.*

**In one sentence.** The tool now looks for each of your poses both where the learner stops and where they pass through it, and of the six things tried in this round, three were measured, found worse, and thrown away.

## Why it matters for a dance

Before the tool can say anything about a move, it has to decide *when* the learner is in each of your poses. Everything after that is built on it. If pose 4 is paired with the wrong moment, the learner's move 4 is compared with the wrong shapes, however good the comparison is.

Lesson 8 ended on exactly this. Judging every limb on its own made the tool depend on pairing the right moments, and around move 4 it was not pairing them.

## What the original does, and where it breaks

The original finds the learner's **stops**: the moments the whole body's speed dips (lesson 3). Then it pairs your poses with those stops, in order. A pose left with no stop is "missing", unless a patch-up step afterwards finds the learner passing through it.

Two things break that.

1. **Stops come from the speed of the whole body.** One limb swinging out of line changes that speed, so the stops move.
2. **A pose nobody stops in has no stop to be paired with.** Dance 1 has one: your pose 4, at 2.11 s, which you pass through on the way to the hand at the head.

Here is a fake learner who is you, except that she does not hold pose 5. Her stops shift from 2.47 and 2.87 s to 2.27 and 2.77 s. The original has only stops to choose from. It uses 2.27 for pose 5, has nothing left for pose 4, and calls move 4 **missing**. She danced it perfectly.

![A stop and a pass-through](figures/07_stop_and_pass_through.png)

The top curve is what the original looks at. There is no dip at 2.10 s, so for the original nothing happens there. The bottom curve asks a different question: *how far is she from your pose 4, in every frame?* It drops to 1° at 2.10 s and climbs again. She came to the pose and left. That dip is a **pass-through**.

## The change

For every pose, the tool first finds the learner's pass-throughs: the moments where they come within 35° of the pose, at least 10° nearer than just before and just after, within a second of where the music puts it, and with the limbs the move is about having actually made the move. (35° and 10° are the original's own numbers for the same idea, and one second is the window it already allows around the music. No new tolerances.)

Then the pairing chooses, for every pose at once, between the stops and that pose's own pass-throughs. Two rules:

- A stop that ends up unused is still an **added move**, as before. An unused pass-through costs nothing: passing near a shape is not a mistake.
- A pass-through right beside a stop, where at the stop the learner is just as much in the pose, is not a moment of its own. The stop is the moment. Without this rule one stop could be used for two poses: on one of your real learners, two poses in a row were paired 0.14 s apart, one with a stop and the next with the "pass-through" beside it.

The same fake learner, both ways:

```
the original pairing: stops only
    move  4: missing
    move  5: early    at 2.27 s  she stops there
the new pairing: stops and pass-throughs
    move  4: correct  at 2.10 s  she passes through
    move  5: early    at 2.27 s  she stops there
```

## What was measured

Four graders, so that each change can be seen on its own. All on dance 1's planted cases.

| position check | pairing | planted mistakes caught | ...if "you added a move" does not count | harmless changes left alone |
|---|---|---|---|---|
| original (averaged) | original | 67 of 189 | 41 | 95 of 97 |
| original (averaged) | **new** | 82 of 189 | 42 | 96 of 97 |
| every limb (lesson 8) | original | 167 of 189 | 167 | 95 of 97 |
| every limb | **new** | **185 of 189** | **185** | **96 of 97** |

There are two "caught" columns because one rule of the ruler is in question. The section on the ruler, below, explains it. Read the table both ways:

- **The every-limb checks are the big step under either rule**: 67 to 167, or 41 to 167.
- **The new pairing adds 15 to 18 cases under either rule**, and removes one false alarm.

With both changes the tool flags every one of the 66 limbs off at the pose, and 65 of 66 wrong paths, naming the limb each time.

The four still missed: one early move the original also misses, one skipped move (called wrong, not missing), one wrong path beside the pose nobody stops in (the move before it is called wrong too), and one "danced with the other arm" in which a pose is found in the wrong place.

If you remember 40 of 197 from lesson 6, the next-but-one section explains why the original's own number moved.

## Three things tried and thrown away

Each of these sounded right. Each was measured. This is the part of the work that is easiest to skip and matters most.

1. **Take the pose at its best moment near the stop.** Idea: if a stop has shifted by a few frames, use the nearby frame that fits the pose best. On planted cases it changed nothing at all: the same 80 and 177 caught, with or without it (under the ruler in use at the time). On your real learners it moved pose times by up to 0.15 s, which is the whole timing tolerance. Twelve of learner 1's sixteen pose times moved, and timing labels changed for every learner, with nothing to say the new ones were better. No gain and a real cost. Dropped.
2. **Never pair two poses with moments closer than 0.25 s.** Idea: two poses cannot be the same instant. It lost planted cases (177 caught down to 172, and 96 left alone down to 94) in which a late learner really does squeeze two poses close together while catching up. Dropped, and replaced by the narrower "a pass-through beside a stop is that stop" rule above, which lost nothing.
3. **Judge a move from the learner's previous pose even if they made an extra stop in between.** Idea: the detour is part of how they got there. It made the move after a repeated section "wrong" in all three repeated-moves cases. Dropped. What I put in its place that afternoon was worse than I knew: it stopped looking at the path of any move with an extra stop in it. Lesson 10 is about how that was found and what replaced it.

What was kept, besides the pairing: the path check now goes through every frame of the *learner's* move. Before, it went through your frames and looked up hers, which skipped some of her frames whenever her version took longer, and a detour hiding in the skipped frames was never seen. A planted 60° detour was being measured as 18°. That one fix took wrong paths from 57 to 65 of 66 (counting added moves).

## The ruler was wrong in two places

While reading the failures one by one, two of them turned out to be the measuring stick's fault and not the grader's.

1. **A limb that swings out and back.** The tool sometimes reported it as "a move that is not in the dance" instead of calling the move itself wrong. The ruler counted that as a miss. But your own rule is that an added move is wrong, and "you did something extra here" is a fair way to flag a limb that swings out of line. The ruler now accepts either.
2. **Danced with the other leg.** When both legs are doing the same thing, swapping them changes nothing anyone could see. The ruler demanded a flag anyway. It now demands one only where the swap changes a pose by 60° or more, the same "surely wrong" line as everywhere else. Eight of those eleven cases turned out not to be visible mistakes and are no longer scored.

Changing the ruler changes every number measured with it. So everything was measured again:

| | old ruler | new ruler |
|---|---|---|
| planted mistakes that are scored | 197 | 189 |
| the original catches | 40 | 65 |

The original did not get better. 26 wrong-path cases it had always reported as an added move now count, and one other-side case no longer does.

**The first of these two changes is not a detail, and it is not settled.** It is worth 26 cases to the original. I made it while building the very thing it measures, which is exactly when a ruler gets bent. So every table keeps both columns until you decide (open question O6 in DECISIONS.md): is "you did something extra here" good enough feedback for a limb that swings out and back, or must the move itself be called wrong, with the limb named?

When this lesson was first written, that same rule was also worth 40 cases to the *new* grader: 183 with it, 143 without. I showed you both numbers and left it there. That gap was a bug, not a matter of taste, and it took someone else to see it (lesson 10). The new grader now scores 185 either way.

(Since then the stick has been corrected once more: the planted arm swap is held until after the pose. Every grader gained two cases, which is why the original reads 67 above and 65 in this section's table.)

The rule to take away: when the ruler changes, say so, re-measure everything, never set a number from the old ruler beside one from the new, and when the change helps your own work, show the number without it too.

## Three smaller things

- **"Did not move" is not "moved somewhere else".** If every limb a move is about stayed where it was, the move is now **missing**: they were standing there and did not do it. If a limb went somewhere, just not where the move goes, it is **wrong**.
- **"Not filmed".** A move that falls after the end of the learner's video, going by the music, gets that label and is not judged. Learner 2's move 16 is the one case: its pose is due 0.55 s after the video stops. (A pose due less than 0.15 s after the last frame still counts as filmed, because someone on time is seen arriving.)
- **The beat is now measured.** One beat of your song is 0.451 s, 133 beats a minute, measured separately from all six recordings, which agree within 0.011 s. Where no beat can be found (silence, a hum, a song slower than 80 or faster than 180 beats a minute) the tool says so. The original's timing tolerances are 0.33 and 0.66 of a beat. Nothing uses this yet. It is what will let a timing tolerance travel to a song at another speed.

```powershell
.venv\Scripts\python.exe tools\tempo.py dance1
```

## What this does not fix

Your five real learners are still called wrong on 8 to 14 of 16 moves by the every-limb grader. That was never a pairing problem. It is the one margin for all limbs (lesson 8), and it waits on your extra takes and your blind judgments.

And one thing cannot be judged yet. With the new pairing under the *original's* checks, three learners come out exactly as before and two change, because poses that had been "missing" are now found. Whether the new answers are better is something only your blind judgments can say.

## Where it is in the code

- dancefb/pairing.py (not in the public copy): `pass_throughs()` finds the dips, `match()` does the pairing, `find_poses()` puts them together. The top of the file lists what was tried and dropped.
- [dancefb/compare.py](../../dancefb/compare.py): `compare(..., find=None)`. Left out, it is the original, unchanged. A test checks that.
- dancefb/corridor.py (not in the public copy): `line_up()` (the every-frame fix), `moves_not_on_video()`, and `check_move()` for a move with an extra stop in it (lesson 10).
- [dancefb/tempo.py](../../dancefb/tempo.py): `beat_seconds()`.
- tests/test_pairing.py (not in the public copy): one test per idea in this lesson.

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson09.py
```

Change `NOT_HELD` in the script (not in the public copy) to another pose. Not every choice makes the original lose a pose. Which ones do, and what do they have in common?

The four graders in the table are `base`, `paired`, `corridor1` and `corridor`:

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader paired
```

Add `--strict` to any of them for the stricter count:

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor --strict
```

## Check yourself

1. Why does an unused stop cost something in the pairing, and an unused pass-through nothing?
2. Idea 1 above made no difference on 525 planted cases and a large one on five real learners. What does that say about what planted cases can and cannot tell you?
3. The original's score went from 40 to 65 without a line of it changing (and to 67 after lesson 10). Is any of them the "real" number? What would you want to know before trusting one?

<details><summary>Answers</summary>

1. A stop is something the learner did: they settled into a shape. If it matches none of your poses, they added a move, and that is a mistake by your rule. A pass-through is only the tool noticing that a body came near a shape for a moment, which happens all the time by chance.
2. Planted learners have your body and your timing, to the frame. A change that only matters when timing is loose and stops are fuzzy cannot show up on them. They test the logic. Real people test whether it survives real people, and for that the tool needs your blind judgments.
3. Neither is "real". Each is the score under one definition of what counts as catching a mistake. What matters is whether that definition matches what you would count, which is why both changes are written down as decisions you can overrule (B10 and B11 in DECISIONS.md).

</details>

## Python in this lesson

- **Passing a function as an argument.** `compare(ref, lrn, marks, offset, find=pairing.find_poses)` hands over a whole function. Inside, `find(...)` calls whichever one was given. That is how one grader can run with two different pairings without being written twice.
- **`find = find or find_poses`.** If nothing was passed (`None`), use the original. A common way to give an argument a default that is itself a function.
- **Finding dips with `find_peaks`.** `scipy.signal.find_peaks(-curve, prominence=10)` finds peaks of the upside-down curve, which are the dips of the curve. `prominence` is how far a dip must stand below its surroundings to count.
- **A table filled in step by step.** `match()` fills a grid `D[i, j]`, "the cheapest way to deal with the first i poses and the first j moments", each cell from its three neighbours. This is called dynamic programming. The original's `match_poses()` works the same way, and reading the two side by side shows the one line that differs.
