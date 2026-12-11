# Lesson 3: Stops, marks and moves

**In one sentence.** The tool cuts a dance into moves by finding the moments the body nearly stops, and you, the choreographer, have the final say on where each move ends.

## Why it matters for a dance

You said the unit of feedback is the **move**: go to a position, stop, go to the next. Feedback per video frame is noise and feedback per beat cuts moves in half. So the tool needs to know where each move of the reference ends. Get this wrong and every later step compares the wrong things.

## Your own example

![Speed of the body and where it dips](figures/03_speed_and_stops.png)

The blue line is how fast your body is moving through the reference video: the average speed of the body joints, in torso lengths per second. Every time you hit a pose the line dips. The orange dots are the dips the tool finds. A dip counts as a **stop** if it is at least 0.15 deep, and two stops must be at least 0.25 s apart.

The grey lines are your 17 **marks**: the start, and the end of each of the 16 moves. A mark is where *you* say a move ends.

The two mostly agree, and where they are within 0.15 s of each other the tool uses its own stop, because your click on a paused video is less exact than the speed curve. Fifteen of your 17 marks are moved this way, by 0.00 to 0.12 s.

Two marks have no stop nearby:

- **0.26 s**, the start. Nothing to find: you have not moved yet.
- **2.11 s**, the end of move 4. You pass through that position and go straight into move 5 (hand to head, which ends at 2.47 s). There is no pause, so there is no dip. The tool keeps your mark, but it has no stop there.

That second one is the first sign of a deeper limit: **a grader that only looks at stops cannot see a move that flows through its position.** Lesson 6 measures how much that costs.

**15 moves or 16?** The first list of marks had no boundary at 2.47 s, so the hand-to-head move was merged with the move after it and the dance came out as 15 moves. You count 16. Both lists are kept (`marks_15.txt` and `marks_16.txt`), and 16 is the default.

## Where it is in the code

In [dancefb/compare.py](../../dancefb/compare.py):

- `Dancer.speed`: the blue line
- `Dancer.stops()`: the orange dots
- `read_marks()`: reads your marks file ([data/dances/dance1/marks_16.txt](../../data/dances/dance1/marks_16.txt))
- `reference_poses()`: moves each mark to a stop within `SNAP` (0.15 s)

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson03.py
```

[The script](try/lesson03.py) prints the 15 stops, your 17 marks, how far each mark is from its nearest stop, and the length of every move. Your moves last between 0.35 s and 0.83 s. The song is about 133 beats per minute, so one beat is 0.45 s: most of your moves are one beat long.

## Check yourself

1. Why does the tool prefer its own stop to your mark when they are close?
2. A dance has a slow arm wave with no pauses for four beats. How many stops will the tool find in it? What does that mean for grading it?
3. What decides how many moves a dance has: the stops or the marks?

<details><summary>Answers</summary>

1. The speed curve places the stop to within a frame or two. A mark placed by eye on a paused video is off by a few frames.
2. None. A grader that works only at stops has nothing to grade there. This is the main reason the next version grades *through* the move.
3. The marks. The stops are a suggestion. You confirm or correct them. This was your decision ("auto-detect, then the choreographer confirms").

</details>

## Python in this lesson

- **A loop with a counter.** `for number, mark in enumerate(marks):` walks through the marks and also gives each one's position in the list.
- **Nearest value.** `np.abs(stops - mark)` is the distance from one mark to *every* stop. `np.argmin(...)` gives the position of the smallest one.
- **A value chosen by a condition.** `a if condition else b` picks `a` when the condition is true, otherwise `b`.
- **Named settings.** `compare.SNAP` is a number defined once at the top of `compare.py` and used by name everywhere else, so it can be changed in one place.
