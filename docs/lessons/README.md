# Lessons

> **In the public copy.** The practice scripts of lessons 2 and 4 read a learner's track, which is not published, so they stop with a "file not found" message here. The other nine run as written.

One short lesson per idea in the project. Each takes 10 to 15 minutes and has the same parts:

1. **In one sentence**: the idea.
2. **Why it matters for a dance**: the reason in your terms, not a programmer's.
3. **Your own example**: real numbers from your reference and your learners, usually with a picture.
4. **Where it is in the code**: the file and the names to look for.
5. **Try it**: one command to run. The scripts in [try/](try/) are short and written to be read and changed.
6. **Check yourself**: three questions, answers hidden underneath.
7. **Python in this lesson**: the handful of Python ideas the script used.

Read them in order. Each builds on the one before.

| # | Lesson | After it you can explain |
|---|---|---|
| 1 | [A video as numbers](01-a-video-as-numbers.md) | what the tool actually "sees" |
| 2 | [Making two dancers comparable](02-making-two-dancers-comparable.md) | why height, distance and arm length do not matter, and what 2D cannot do |
| 3 | [Stops, marks and moves](03-stops-marks-and-moves.md) | how a dance is cut into moves, and who decides |
| 4 | [How the original grader decides](04-how-the-original-grader-decides.md) | where each label comes from, and which numbers were chosen by hand |
| 5 | [A base you can go back to](05-a-base-you-can-go-back-to.md) | how a change is checked and undone |
| 6 | [Planted mistakes](06-planted-mistakes.md) | what the original grader cannot see, and why |
| 7 | [Blind judgments and agreement](07-blind-judgments-and-agreement.md) | how "the tool is right" is proved |
| 8 | [Judging every limb](08-judging-every-limb.md) | what the every-limb grader checked, what it gained, and why it was dropped (its code was later removed) |
| 9 | [Finding the moves again, and correcting the ruler](09-finding-the-moves-again.md) | poses that are passed through, three ideas that were measured and thrown away, and what to do when the measuring stick itself is wrong |
| 10 | [Getting the work checked](10-getting-the-work-checked.md) | what a second reviewer found, why a number that went up had really gone down, and how to tell a pause from a limb in the wrong place |
| 11 | [One limb hiding in an average](11-one-limb-hiding-in-an-average.md) | why a hand off the hip passed, the `onelimb` grader option, and a bug that hid limbs when the dancer walks to the phone |
| 12 | [Grading your own videos](12-grading-your-own-videos.md) | what the two folder tools do inside, how the marks page and Python talk on your own computer, how the side-by-side video is lined up, and what is cached |

A new lesson is added whenever a new idea enters the code. If a lesson is unclear, say which sentence lost you: the lesson gets fixed, and that is part of the work, not a detour.

The pictures are drawn from your data by `tools/lesson_figures.py`. Run it again after any change and they show the new truth.
