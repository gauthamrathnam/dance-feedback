# Lesson 10: Getting the work checked

> **Note, 11 December 2026.** The every-limb grader and the second way of pairing in this lesson were dropped (report, Section V-A) and their code was removed from the project. The lesson stays as a record of what was tried; its try-it script is gone.

**In one sentence.** A second reviewer, given the code and not my conclusions, found two ways to break the new pairing, a hole in the measuring stick, and that the number I was proudest of had gone *down* by the fairest way of counting.

## Why it matters for a dance

You know this from the studio. A dancer cannot see their own mistakes, and neither can the person who taught them the routine the same afternoon. Someone who walks in cold sees them in a minute.

It is the same with code. I wrote the pairing, I wrote the tests for it, and I chose which cases went on the measuring stick. Every one of those was shaped by what I already believed. So after lesson 9 I handed the whole thing to a separate reviewer with one instruction: try to break it. It had the code, and none of my reasoning.

This lesson is what it found, what I had got wrong, and what changed.

## What the reviewer found

Most serious first.

**1. One pose could be listed twice, and another not at all.** Your poses 2 and 4 look alike. Take your own video and cut off the first 1.57 s, so it starts just before pose 3. The new pairing then matched *both* pose 2 and pose 4 to the same instant, 2.10 s. The feedback listed move 4 twice and never mentioned move 2. This happened in 48 of the 843 awkward videos the reviewer made (cut at the start or the end, a dancer standing still first, the music lined up wrongly, and so on). It happened in none of the 525 planted cases and none of your five learners, which is why I had never seen it.

**2. A crash.** A video that starts six seconds into the dance stopped the new grader dead. Its first frame happened to look like pose 12, and the pairing took that frame as a moment "before her dance starts", which the rest of the code cannot handle. The original grader does not crash on the same video.

**3. The headline number had gone down, like for like.** This is the important one, and it gets its own section below.

**4. The measuring stick could not see a move that was not there.** It checked the label of every move a grader *listed*. It never checked that every move *was* listed. A grader that returned an empty list would have scored 186 of 189 mistakes caught and 97 of 97 harmless. Finding 1 is a real way to lose a move, so this mattered.

**5. One planted mistake asked for something no grader could give.** In the "danced with the other arm" cases, the swap was already easing back to normal at the second pose. The pose was right again two frames later, so graders said "late", and the stick demanded "wrong". That was the stick's fault. (It made the stick harsher, not kinder.)

**6. The beat measurement could return nonsense.** A click at 60 beats a minute came out as a beat of −4.49 seconds. Silence came out as 0.33 s. Nothing in the grader uses the beat yet, but a tool that prints an impossible number is a trap for later.

**7. "Not filmed" was too twitchy.** If the music line-up was off by a single frame, a last pose that *was* on the video could be called not filmed. And the feedback printed a made-up timing beside it.

**8. Tests that did not test what their names said.** The reviewer broke rules on purpose and ran my tests. Several rules could be deleted with every test still passing. One test was named "ignores a shallow dip", and its shallow dip was ignored for a different reason entirely.

It also checked things and found them sound: the original grader really is untouched (identical results on all 525 planted cases and all five learners), the planted videos themselves had not changed, and inventing added moves does not help a grader cheat the stick.

## The headline number, like for like

In lesson 9 I told you the new grader caught 183 of 189, or 143 by a stricter way of counting. I showed you both and called the gap a question for you to decide.

It was not a question. It was a symptom, and I should have chased it. (On today's stick those two numbers read 185 and 145. Every grader gained two cases from a correction to the stick, described further down.)

Here are three versions of the every-limb grader on the same stick, counted the strict way (the move itself must be called wrong, with the limb named):

| version of the every-limb grader | caught, strict count | caught, if "you added a move" also counts |
|---|---|---|
| as first built, the morning of the 10th | 158 of 189 | 158 |
| as I committed it that afternoon | 145 | 185 |
| now | **185** | **185** |

By the strict count, my afternoon's work had made it *worse*: 158 down to 145. The lenient count went up at the same time, and that hid it.

The cause was one line. When a learner made an extra stop in the middle of a move, I had told the grader to stop checking the path of that move and look only at the end pose. I did that to fix something else (lesson 9, the third thing thrown away). A limb that swings out of line usually *causes* an extra stop. So in 40 of the 66 wrong-path cases the grader no longer looked at the path at all, and the only thing left to notice the mistake was the "you added a move" line.

Two more things I got wrong, plainly:

- I wrote in the journal that I had "reverted" that rule. I had not gone back to the old rule. I had written a new one.
- A test exists to stop the grader getting worse than its own saved scorecard. I regenerated the saved scorecard in the same change. So the test compared the new grader with itself.

## The fix: where on the path is she?

A learner makes an extra stop on the way to a pose. There are two very different reasons.

- **She paused.** She froze halfway, on the path of the move, and then finished it. That is a late arrival and an extra stop. Her limbs were never in the wrong place.
- **A limb went somewhere else.** It swung out of line, stopped at the far end of the swing, and came back.

The first-built grader could not tell these apart: it compared her last stretch with your *whole* move, so a pause halfway looked like half a move, and got called wrong. The afternoon version could not tell them apart either: it looked at neither.

The grader now asks one question at the extra stop: **is there any moment of your move at which you look like her?**

```
Fake learner A freezes for 0.30 s halfway through move 9, then finishes it
    She is in pose 8 at 3.73 s, makes an extra stop at 4.13 s, and is in pose 9 at 4.40 s.
    The moment of your move 9 that looks most like her at that stop: 3.97 s, 50% of the way through.
    Her limb furthest from yours at that moment: right upper arm, 2 degrees. The margin is 35.
    So: she is on your path. A pause.
        as first built     left leg did not move
        as I committed it  nothing wrong with the position
        as it is now       nothing wrong with the position
    The tool's label for move 9: late

Fake learner B swings her left leg 60 degrees out of line halfway through move 9, and back
    She is in pose 8 at 3.70 s, makes an extra stop at 3.97 s, and is in pose 9 at 4.23 s.
    The moment of your move 9 that looks most like her at that stop: 4.00 s, 57% of the way through.
    Her limb furthest from yours at that moment: left shin, 59 degrees. The margin is 35.
    So: no moment of your move looks like her. A limb is off its path.
        as first built     left leg did not make the move
        as I committed it  nothing wrong with the position
        as it is now       left shin 59 deg off its path on the way
```

Learner A is exactly halfway through your move, 2° from you. She paused. The rest of her move is judged from that halfway point, and she comes out **late**. Learner B is nowhere on your path: the closest you ever come to her still leaves her shin 59° out. She comes out **wrong**, and the feedback names the shin.

Read the three rules down each column. The first-built rule called the pause a leg that "did not move". The afternoon rule missed the swing altogether. Only the last one gets both.

To make sure this stays true, there is a new family of planted cases: a 0.30 s freeze halfway through each move, fourteen in all. They are not scored, because whether a freeze is itself a mistake is your call. But the tool's answer is reported for every grader, and a test fails if the every-limb grader ever calls one wrong or missing. Today: late with an extra stop in eleven. In the other three the freeze does not show up as a stop of its own, and the move comes out early once and correct twice.

## What else changed

- **One moment, one pose.** A frame is offered to the pairing once, for whichever pose fits it best. And nothing before the learner's first stop is offered at all.
- **Every move must be listed, exactly once.** The measuring stick now fails a case for a missing or repeated move. If a grader crashes, that is a failed case, and the run carries on.
- **The planted arm swap is held until after the second pose.** Every grader gained two cases from this, the original included.
- **Where no beat can be found, the tool says so.**
- **A pose due less than 0.15 s after the last frame still counts as filmed.** Moves cut off at the *start* of a video say so. Moves nobody filmed are listed apart in the feedback, not under "fix these".
- **Each rule in the pairing now has a test that fails without it.** I checked by doing what the reviewer did: break the rule, run the tests, see one go red, put the rule back. Five rules, five red tests.
- **Dead code removed.** A patch-up step copied from the original turned out to do nothing: of 1,088 gradings, none changed without it.

One suggestion I measured and did not take. The reviewer thought pass-throughs were being looked for too far from the music (one second either side) and suggested half that. I tried 0.6 s and 0.5 s. Not one result changed, on planted cases or real learners. With no evidence either way, it stays as it was.

## The numbers now

| position check | pairing | planted mistakes caught | ...if "you added a move" does not count | harmless changes left alone |
|---|---|---|---|---|
| original | original | 67 of 189 | 41 | 95 of 97 |
| original | new | 82 of 189 | 42 | 96 of 97 |
| every limb | original | 167 of 189 | 167 | 95 of 97 |
| every limb | new | **185 of 189** | **185** | **96 of 97** |

The two "caught" columns now differ only for the original's own checks. The every-limb grader names the limb in every wrong path it catches, so the question from lesson 9 (does "you added a move" count?) no longer changes its score. It is still worth answering, because it decides how the *original* is scored: 67 or 41.

All four went up by two since lesson 9 because of the arm-swap correction. That is a change to the stick, not to any grader.

The four planted mistakes still missed: one early move the original also misses, one skipped move that is called wrong and not missing, one swing beside the pose nobody stops in (the move before it is called wrong too), and one "other arm" where a pose is found in the wrong place.

## What this does not show

- **Your real learners.** Nothing here touches the main problem. The every-limb grader still calls 8 to 14 of 16 moves wrong for each of them. That is the single 35° margin, and it waits on your extra takes and blind judgments.
- **That the code is now right.** A review finds what that reviewer looked for. It did not look at the timeline pictures, the side-by-side video, or the lesson text. And it had no blind judgments either, so it could not say whether the new pairing's answers for learners 3 and 5 are better.
- **That planted cases are enough.** Findings 1 and 2 were invisible on 525 of them. They showed up on videos that were cut short, which real phone videos often are.

## Where it is in the code

- dancefb/corridor.py (not in the public copy): `where_on_the_way()` finds the moment of your move that looks most like her. `check_move()` decides between "pause" and "off the path". `feedback_text()` lists moves that were not filmed apart.
- dancefb/pairing.py (not in the public copy): rules 3 and 4 at the top of the file, and the `assert` at the end of `find_poses()`.
- [dancefb/stress.py](../../dancefb/stress.py): `check()` now goes through every move of the dance, and `run_cases()` treats a crash as a failed case.
- [dancefb/synth.py](../../dancefb/synth.py): `paused()`, the new family.
- tests/test_pairing.py (not in the public copy) and [tests/test_synth.py](../../tests/test_synth.py): each finding above has a test with the finding in its name or its first line.

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson10.py
```

Open the script (not in the public copy) and change `MOVE` to 6, then to 8. With 8, learner B makes no extra stop at all. Why might a leg swing not make the whole body pause? Then set `DEGREES` to 30 and see which side of the margin she lands on.

Both ways of counting, for any grader:

```powershell
.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor --strict
```

## Check yourself

1. The lenient count went from 158 to 185 while the strict count went from 158 to 145. Which one should have worried me, and why did showing you both numbers not count as dealing with it?
2. The reviewer's crash and its doubled move appeared on none of the 525 planted cases. What did those 525 have in common that hid them?
3. I regenerated the saved scorecard in the same change that altered the grader. What was the test meant to do, and what should I have done first?

<details><summary>Answers</summary>

1. The strict one. Two counts that used to agree had come apart, and the only thing that could make them come apart was the grader noticing mistakes without being able to say what they were. Showing both numbers was honest about the *size* of the gap and said nothing about its *cause*. A gap like that is a lead to follow, not a choice to hand to someone else.
2. Every planted learner is your own video with one thing changed, so every one starts and ends where yours does and holds your starting pose. The faults needed a video that begins in the middle of the dance. Planted cases only test the situations someone thought to plant.
3. It is meant to compare the grader with what it scored *before* the change, family by family, and fail if any family got worse. Regenerating first throws the "before" away. The right order: run the test against the old scorecard, read what went down, decide whether that is acceptable, and only then save a new one. There is now a second guard that does not depend on a saved file: the strict count has a fixed floor written into the test.

</details>

## Python in this lesson

- **`assert`.** `assert all(b > a for a, b in zip(times, times[1:])), "two poses were paired with one moment"` stops the program with that message if the condition is ever false. It is a tripwire for something that should be impossible. If it ever fires, the bug is caught where it happens and not three steps later as a strange label.
- **`zip(times, times[1:])`.** Pairs every item with the next one: (first, second), (second, third), and so on. The usual way to check that a list is in order.
- **`try` / `except Exception as error`.** Runs some code and, if it breaks, carries on with the error in hand. The measuring stick uses it so that one crashing case becomes one failed case and not a lost run.
- **`dict.setdefault(key, set()).add(value)`.** "Get the set stored under this key, making an empty one first if there is none, and add to it." The pairing uses it to collect every pose that passes through the same frame.
- **Breaking code on purpose.** Not a Python feature, a habit. To find out whether a test protects a rule, delete the rule and run the test. If it still passes, the test is not doing what you thought.
