# Lesson 4: How the original grader decides

**In one sentence.** The original grader lines the two videos up by the music, finds the learner's version of each of your poses, and then asks two questions per move: is the pose close enough, and did it arrive on time?

This lesson describes the grader as it was handed over. It is kept unchanged in `baseline/` (see lesson 5). Its weak points are measured in lesson 6.

## Step by step, with learner 1

**1. Line up the music.** The same song plays in both videos but starts at different moments. The tool compares the two soundtracks and finds that the music is **1.45 s later** in learner 1's video. From now on "the same moment" means the same moment *in the song*.

**2. Find the learner's stops** (lesson 3), from the first movement onwards.

**3. Pair them with your poses.** Each of your 17 poses has to be paired with one of the learner's stops, keeping the order of the dance. A pairing costs the difference between the two poses in degrees. A pose with no partner, or a stop with no partner, costs a fixed amount instead. The tool picks the pairing with the lowest total cost. A pose left without a partner becomes **missing**. A stop left without a partner becomes an added move, which is labelled **wrong**, as you asked.

**4. Is the position right?** For each pair the tool computes one number, the **pose difference**: how many degrees the learner's limbs and joints are from yours, *averaged* over the 8 limbs and 8 joints, with the limbs that move most in that move counting up to five times more than still ones. Over **35°** is **wrong**. A limb the move is about must also have gone at least a third of the way.

**5. Is the timing right?** For each move the tool finds when it **starts** (20% of the way from the old pose to the new) and when it **arrives** (80% of the way), for you and for the learner. The learner's *usual* gap to you is removed first, so a learner who is steadily 0.17 s behind the music is told so once and not sixteen times. Then:

- arrives more than **0.15 s** after you: **late**. Before you: **early**.
- arrives on time but starts more than 0.30 s off: "started late" or "started early".

**6. One label per move.** Missing, else wrong, else late or early, else **correct**.

## What it measured for learner 1

```
move  position off  started  arrived   label
   1     19.2 deg   +0.00 s  -0.07 s   correct
  ...
  11     11.3 deg   +0.14 s  +0.17 s   late        arrived 0.17 s late: just over the 0.15 s line
  12      5.8 deg   +0.12 s  +0.03 s   correct
  13     13.2 deg   -0.04 s  -0.07 s   correct
  +   a move that is not in the reference          wrong
  14     25.7 deg   +0.46 s  +0.68 s   late        position fine, 0.68 s behind
  15     50.3 deg   +0.35 s  +0.35 s   wrong       over 35 deg
  16     19.9 deg   +0.39 s  +0.37 s   late
```

Result: 12 correct, 3 late, 1 wrong, plus 1 added move. You reviewed an earlier version of this list (made when the dance was split into 15 moves) and agreed with every line, but you could see the tool's answer while you judged, so that agreement is weak evidence (lesson 7).

## What to notice

- **Every tolerance is a number someone chose.** 35°, 0.15 s, 0.30 s, one third. They were tuned on this one dance while looking at this one set of learners. A different dance may need different numbers, and nothing in the tool says how to get them. That is the core of the "does it work on other dances?" problem.
- **Position is judged only at the stop.** What the limbs do on the way there is not looked at.
- **Position is an average.** Lesson 6 shows what an average can hide.
- **Timing is judged against the learner's own usual gap,** not against the music. Learners 4 and 5 run about 0.43 s ahead of the music the whole way, and this grader removes that before judging each move.

## Where it is in the code

In [dancefb/compare.py](../../dancefb/compare.py): `audio_offset()` (step 1), `learner_stops()` (2), `find_poses()` and `match_poses()` (3), `pose_difference()` and `progress()` (4), `move_times()` (5), and `compare()`, which runs them all and decides the labels (6). The tolerances are the named numbers at the top of the file.

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson04.py
```

```powershell
.venv\Scripts\python.exe tools\run_dance.py dance1 --learner L1 --details
```

The first prints the table above. The second prints the feedback text a learner would get.

## Check yourself

1. Learner 1's move 11 has a position difference of 11.3° and arrives +0.17 s. Why is it "late" and not "correct"?
2. Move 15 is both over 35° and 0.35 s late. Which label does it get, and why?
3. A learner does every move perfectly but 0.4 s behind the music all the way through. What does this grader say about each move?

<details><summary>Answers</summary>

1. 0.17 s is over the 0.15 s arrival tolerance. It is a near miss, the kind of case where your blind judgment matters most.
2. Wrong. Position is checked before timing. The lateness is still mentioned in the feedback text.
3. Every move is "correct", with one line at the top saying the learner is 0.4 s behind throughout. Whether that is what you want is your call, and it is still open (see DECISIONS.md).

</details>

## Python in this lesson

- **A dictionary.** `row["label"]` looks a value up by name. Each move's result is a dictionary with keys such as `"ref"`, `"label"`, `"pose_diff"`, `"d_end"`.
- **A list of dictionaries.** `result["rows"]` is a list with one dictionary per move, and `for row in result["rows"]:` visits them in order.
- **Several values back from one call.** `result, reference, learner = run.grade_learner(...)` receives three things at once.
- **Formatting numbers.** In `f"{x:+.2f}"` the `+` always shows the sign and `.2f` means two decimals.
