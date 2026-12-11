# Design: corridor grading

10 December 2026. Status: built beside the original grader and **not accepted**. It passes the planted tests (185 of 189 mistakes under either way of counting, 96 of 97 harmless) and over-flags real learners (8 to 14 of 16 moves wrong each). See the three results sections at the end. The numbers in "Second round" were superseded the same day by "Third round". Tolerances are provisional until your extra takes and blind judgments exist.

## The problem it solves

The original grader decides "is the position right?" from one number: the average difference over all limbs and joints, measured once, at the stop. Planted mistakes show what that costs ([lesson 6](../lessons/06-planted-mistakes.md)): a limb 60° to 90° off at the pose is caught 4 times in 66, and a limb that takes a wrong path is caught 0 times in 66.

Your hole-in-the-wall rule (D12) says what the check should be: **every body part must fit, all the time, with a margin.** This design is that rule done with joints.

## What stays the same

Everything that works. Steps 1 to 7 of [HOW_IT_WORKS.md](../HOW_IT_WORKS.md) are untouched: tracks, making dancers comparable, stops, marks, music line-up, and the pairing of your poses with the learner's stops. So are missing and added moves, and how start and arrival are timed. The planted cases show these parts are sound (late 10 of 10, skipped 12 of 14, repeated 3 of 3).

**Only the position check is replaced.** A move's label is still: missing, else wrong, else late or early, else correct.

## The new position check

For every move the learner did, each limb is checked three ways. A move's position is **wrong** if any limb fails any check, and the feedback names the limb and the check.

### Check A. Did the limb make the move?

For each arm and leg that the move is about: of the movement your limb makes from the old pose to the new, how much did the learner's limb make, from *their own* old pose to *their own* new pose? Under one third: **"did not make the move"**.

Measured against the learner's own starting pose, so a personal style (an elbow always held a little wider) does not count against them.

*Which limbs is a move about?* Until you tick them (D9), the tool guesses: a limb counts if any part of it turns 45° or more, **or** its hand or foot travels 0.4 torso lengths or more. The "or travels" half is new. It is what catches steps, where the leg turns only 20° to 40° but the foot clearly moves.

### Check B. Does the limb end in the right place?

At the pose, each of the 8 limb segments is compared with yours on its own. Further off than the margin: **"X° off at the pose"**. No averaging. One limb is enough.

### Check C. Does the limb stay in its corridor on the way?

Through the whole move, frame by frame, each segment is compared with where yours is at the same point of the move. The **corridor** is your limb's path with the margin either side. A segment that is outside it for 0.1 s or more: **"off the path by X°"**.

"The same point of the move" needs care, because timing is judged separately and must not be punished twice. Before comparing shapes the tool lines the two versions of the move up by five moments: the old pose, the start (20% of the way), halfway, the arrival (80%), and the new pose. A learner who waits and then does the move correctly is therefore *late*, not *wrong*.

### Not judged

A limb pointing at the camera, or lost by the pose model, cannot be judged from a flat video. Such a limb is skipped for those frames, and if it is unreadable for most of a move it is reported as "not judged" and never counted as right or wrong.

## Tolerances

There are three, and the aim is that none of them is tuned by hand.

| Tolerance | Version 1 (provisional) | Where it will come from |
|---|---|---|
| Timing: arrival, start | 0.15 s and 0.30 s, unchanged | **The song.** One third and two thirds of a beat. The original numbers already equal this for dance 1's tempo, which is why they were probably right. A new dance takes its own tempo. |
| Position margin (checks B and C) | one number for all limbs, chosen so that every "surely fine" planted case passes and every "surely wrong" one fails | **Your own takes.** With two or three takes of you dancing the same dance, the spread between them, limb by limb and move by move, shows how exact *you* are. The margin is a multiple of that spread, with a floor for what the pose model can resolve. A limb you place the same way every time gets a tight corridor. One you vary gets a loose one. |
| "Made the move" (check A) | one third, unchanged | Kept. It is a fraction of the move itself, so it already scales with the dance. |

The multiple in the second row is the one number left to settle, and your blind judgments settle it: it is whatever makes the grader flag what you flag.

## How it will be judged

Using the rules in [START_HERE.md](../START_HERE.md):

1. **Planted cases.** More mistakes caught than the base in every family, and no more false alarms on harmless changes. A test already enforces "never worse than the base".
2. **Your blind judgments** on the five learners of dance 1. Agreement must go up, and "flags that were real" must not go down.
3. **A dance it was not developed on.** Same code, no retuning, its own tempo and its own marks.

Until 2 and 3 exist, version 1 is a candidate, and the original stays the default.

## What it will not fix

- Depth. A limb moving towards the camera still cannot be judged.
- Chest and shoulder rotation, head and hands (D11, left out for now).
- A wrong pairing of poses. If step 7 pairs the wrong stop with a pose, the corridor is checked against the wrong moment.

## Open questions for you

These are O1 to O3 in [DECISIONS.md](../DECISIONS.md). Version 1 takes the stricter reading of your hole-in-the-wall rule for O2: every limb is checked in every move, including limbs the move is not about.

## Version 1 results (10 December 2026)

Settings: one margin of 35° for every limb, at the pose and on the way.

| | original | corridor v1 |
|---|---|---|
| planted mistakes caught | 40 of 197 | 161 of 197 |
| harmless changes left alone | 95 of 97 | 95 of 97 |
| moves called wrong, real learners L1 to L5 | 1, 3, 5, 0, 1 | 12, 11, 13, 7, 10 |

Three things were learned.

1. **One margin for all limbs does not work on real people.** Across the five learners, legs sit within 23° of the reference nine times in ten. Forearms are over 35° three times in ten and over 97° one time in ten. A margin has to be per limb and per move, which is what deriving it from your own takes gives.
2. **Per-limb checks depend on the pairing being right.** Of the 23 wrong-path cases still missed, 15 are in moves 4 to 6, around the one pose that has no stop. A limb out of line shifts the stops, the poses get paired with the wrong moments, and the neighbouring moves are flagged too. The average used to hide this. Finding and pairing moves more robustly (direction 4) has moved up in priority because of it.
3. **Two rules were added while building.** If the learner's previous pose was not found, only check B runs, because there is no known moment at which the move began. And a limb that swings out and back may be reported as an added move as well as a wrong one.

## Second round (10 December 2026, later)

What changed, each measured on its own ([lesson 9](../lessons/09-finding-the-moves-again.md)):

| change | effect on planted cases |
|---|---|
| Pairing may use pass-throughs (`pairing.py`) | wrong paths 51 to 65 of 66 together with the next row; harmless 95 to 96 of 97 |
| Check C goes through every frame of the learner's move, not of the reference's | a 60° detour had been measured as 18°, because the learner's frames in between were skipped |
| Every about-limb stayed still: "missing", not "wrong" | skipped moves 12 to 13 of 14 |
| A move outside the video: "not filmed" | no planted case; learner 2's move 16 |

The ruler itself changed in two places (decisions B10 and B11), so the numbers in the table above this section are not comparable with these. The numbers this section first gave (183 of 189, or 143 by the strict count) were superseded the same day: see "Third round" below, which has every version on one ruler.

Known limits after this round, as they were then (the first two were dealt with in the third round):

- 40 of the 65 wrong paths caught were reported only as an added move. The limb was named in 25.
- "Danced with the other arm" was flagged but not named, and no case passed.
- Check C still lines the two versions up at five moments that are themselves found from whole-body movement, so a large detour can shift them. Going through the learner's frames removed the worst effect. It did not remove the cause.
- One wrong path beside the pose nobody stops in still drags the move before it into "wrong".

## Third round: after an independent review (10 December 2026, evening)

A second agent was given the code and asked how it breaks ([lesson 10](../lessons/10-getting-the-work-checked.md), decisions B15 to B17). What changed in this design:

**A move with an extra stop in it.** The second round had switched checks A and C off for any move with an added stop between its two poses. A limb that swings out of line usually causes such a stop, so the path of exactly those moves went unchecked. Now, at the extra stop, the reference's move is searched for the moment at which the reference looks most like the learner:

- every limb within `M_PATH` there: she paused on the path. Checks A, B and C run on the rest of the move, from that moment of the reference's move to its pose.
- otherwise: the limb furthest off is reported as off its path, and check B still runs.

**"Not filmed"** needs the pose to be due more than `T_ARRIVE` after the last frame. Moves cut off at the start say so. The feedback lists such moves apart.

**Pairing.** One frame is offered once (two look-alike poses could both be paired with it). Nothing before the learner's first stop is offered (it crashed the grader on a video starting mid-dance). The original's patch-up step is gone: it never fired.

On the ruler as it now stands (two changes to it since the second round: the planted arm swap is held past the pose, and a case fails if any move is not listed exactly once):

| | original | every limb, as first built | every limb, second round | every limb now, original pairing | every limb now, new pairing |
|---|---|---|---|---|---|
| planted mistakes caught, strict count | 41 | 158 | 145 | 167 | **185** |
| the same, if an added move counts for a wrong path | 67 | 158 | 185 | 167 | **185** |
| harmless changes left alone, of 97 | 95 | 95 | 96 | 95 | **96** |
| 14 planted pauses called wrong or missing (not scored) | 0 | 6 with today's other code | 0 | 0 | **0** |
| moves called wrong, real learners L1 to L5 | 1, 3, 5, 0, 1 | | | 12, 10, 13, 8, 10 | 12, 10, 14, 8, 11 |

Known limits after this round:

- The single 35° margin is still the reason real learners are over-flagged. Nothing in this round touches it.
- A limb that swings along the move's own path (too far, or back past the start) looks like a point on the path and is treated as a pause.
- Move 1 is always judged as a whole move, from whatever stop comes before pose 1.
- "Danced with the other arm" is called wrong, with limbs named, in 2 of 3 cases. It is not named as that.
- A badly danced pose can still be "found" up to a second from the music. Halving that distance changed no result, so it was left.
- The review did not look at the timeline picture, the side-by-side video or the lesson text.

## Where it lives

`dancefb/corridor.py`. It calls the original grader for everything that stays the same and replaces the position verdict. Run it with `--grader corridor` in any tool. The original remains available as `--grader living` and frozen as `--grader base`.
