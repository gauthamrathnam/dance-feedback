# How it works, on one page

The whole path from two phone videos to "move 14: late by 0.57 s, watch your left arm". Each step links to the lesson that explains it and names the code that does it.

```
 reference video                     learner video
       |                                   |
 [1] find the body in every frame (pose model)        slow, done once per video
       |                                   |
 [2] save as a track: keypoints, frame times, sound
       |                                   |
 [3] make comparable: measure from the hips, in torso lengths, as limb directions
       |                                   |
 [4] find the stops                  [4] find the stops
       |                                   |
 choreographer's marks                     |
       |                                   |
 [5] poses of the reference                |
       \_______________   ________________/
                       \ /
 [6] line up by the music      (same song, different start)
                        |
 [7] pair each reference pose with a learner stop, keeping the order
                        |
 [8] per move: is the position right?   is the timing right?
                        |
 [9] one label per move + which body part + when
```

| Step | What happens | Numbers for dance 1 | Lesson | Code |
|---|---|---|---|---|
| 1 | A person detector finds the dancer, then a pose model reports 17 keypoints per frame | about 0.7 s per frame on this laptop | [1](lessons/01-a-video-as-numbers.md) | `baseline/code/pose_test.py` |
| 2 | Keypoints, true frame times and the soundtrack are saved as one track file | reference: 245 frames, 8.13 s | [1](lessons/01-a-video-as-numbers.md) | `dancefb/tracks.py` |
| 3 | Positions are measured from the hips in torso lengths, smoothed, and turned into 8 limb directions and 8 joint angles | torso: 220 px (you) to 489 px (a learner who stood close to the camera) | [2](lessons/02-making-two-dancers-comparable.md) | `Dancer` in `dancefb/compare.py` |
| 4 | Stops are the dips in the body's speed | 15 stops in the reference | [3](lessons/03-stops-marks-and-moves.md) | `Dancer.stops()` |
| 5 | Each mark is moved to a stop within 0.15 s. These are the poses | 17 poses, 16 moves. The mark at 2.11 s has no stop | [3](lessons/03-stops-marks-and-moves.md) | `reference_poses()` |
| 6 | The two soundtracks are compared to find how much later the song is in the learner's video | 1.17 s (L2) to 5.26 s (L5) | [4](lessons/04-how-the-original-grader-decides.md) | `audio_offset()` |
| 7 | Poses are paired with the learner's stops at the lowest total cost. Unpaired pose: missing. Unpaired stop: added | | [4](lessons/04-how-the-original-grader-decides.md) | `find_poses()`, `match_poses()` |
| 8 | Position: average pose difference over limbs and joints against 35°. Timing: start and arrival against 0.30 s and 0.15 s, after removing the learner's usual gap | | [4](lessons/04-how-the-original-grader-decides.md) | `pose_difference()`, `move_times()` |
| 9 | Missing, else wrong, else late or early, else correct | L1: 12 correct, 3 late, 1 wrong, 1 added | [4](lessons/04-how-the-original-grader-decides.md) | `compare()` |

Steps 1 and 2 are the same for any dance. Steps 3 to 9 are the original grader, kept frozen in `baseline/` ([lesson 5](lessons/05-a-base-you-can-go-back-to.md)).

## What is known to be weak, and how it was found

Measured with planted mistakes ([lesson 6](lessons/06-planted-mistakes.md)). The original grader catches 67 of 189 (41 if reporting "an added move" does not count as catching a wrong path) and leaves 95 of 97 harmless changes alone.

| Weakness | Evidence | Where it comes from |
|---|---|---|
| One limb far off is not seen | A limb 60° to 90° off at the pose: 4 of 66 caught | Step 8 averages over all limbs |
| What happens on the way to a pose is not seen | A limb taking a wrong path: 26 of 66 reported, and only as "a move not in the dance" | Step 8 looks only at the stop |
| Leg mistakes are not seen | A leg that never moves: 0 of 8 caught. An arm: 3 of 3 | Step 8 decides what a move "is about" by how far limbs turn, and legs turn little |
| A move done with the other arm or leg is not always caught | 2 of 3 caught, of the cases where the swap can be seen | Same two causes |
| A pose that is passed through can be lost | 2 of 14 such cases come out as missing or wrong | Steps 4 and 7 work from stops |
| Every tolerance was tuned on this dance | 35°, 0.15 s, 0.30 s, one third, and about ten more settings | Nothing in the tool says how to set them for a new dance |
| No depth | A limb pointing at the camera cannot be judged | One flat video |
| Not yet checked against blind judgments | The only human answers so far were given with the tool's label in view | [Lesson 7](lessons/07-blind-judgments-and-agreement.md) |

## What comes next

The next grader, `corridor`, changes two steps. In step 8 every limb is judged on its own, through the whole move (`dancefb/corridor.py`, [lesson 8](lessons/08-judging-every-limb.md), design in [specs/](specs/)). In step 7 a pose can be paired with the moment the learner passes through it, not only with a stop (`dancefb/pairing.py`, [lesson 9](lessons/09-finding-the-moves-again.md)). A move with an extra stop in it is judged from where on the move's path the learner stopped ([lesson 10](lessons/10-getting-the-work-checked.md)). Together they catch 185 of the 189 planted mistakes, under either way of counting, and leave 96 of 97 harmless changes alone. It is still a candidate and not the default: with one margin for all limbs it calls most moves of every real learner wrong. Its margins have to be derived from your own takes and checked against your blind judgments first.
