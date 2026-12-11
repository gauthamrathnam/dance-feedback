# Choreographer's review of IMG_1540 and IMG_1541 (10 December 2026)

Not blind: the choreographer saw both graders' labels while watching, on the side-by-side page.
The dancer in both clips is the choreographer himself, so these are extra takes of the reference dancer.
Graders as of commit `02b539b`. Nothing was changed in response yet.

## IMG_1541 (camera raised, like the reference)

| Move | Original grader | Every-limb grader | His call |
|---|---|---|---|
| 5 | correct | wrong, right forearm 57° off at the pose | Real mistake: hand was not on the hip |
| 6 to 9 | correct | wrong, right forearm 56°, 52°, 41°, 41° | Real: the hand stayed off the hip |
| 14 | late by 0.16 s | late by 0.16 s | Did end late, but he would never flag it. Window (0.15 s) to be reconsidered |
| the other 10 | correct | correct | Looked right |

His summary: the every-limb grader was the more accurate one on this clip.

## IMG_1540 (phone on the floor, looking up)

| Move | Original grader | Every-limb grader | His call |
|---|---|---|---|
| 5 to 9 | correct | correct | Both missed it: same hand-off-hip mistake as in IMG_1541 |
| 11, 12, 13 | correct | wrong, left upper arm 38° to 53° | False alarms: he did these fine. He suspects the low camera |
| 15 | early by 0.23 s | wrong (left upper arm), also early | Early is right. "Wrong" is a false alarm |
| 16 | early by 0.21 s | early by 0.21 s | Right |

His summary: the original grader was the more accurate one on this clip, except for the hand.

## What he asked for

- Catch the hand-off-hip mistake in the original grader, if that can be done without making it worse elsewhere.
- Move boundaries looked slightly off to him at times; not a priority.
- He prefers over-flagging to missing a mistake, but has not decided about the 0.15 s arrival window.

## Found while answering his questions (not fixed yet)

- The right forearm in IMG_1540 measured 58°, 57°, 51°, 37°, 31° off on moves 5 to 9, the same as in IMG_1541,
  but was never judged: the grader's "can this limb be seen" figure compares a limb's length with its 90th-percentile
  length over the WHOLE video, and walking up to the phone before and after the dance inflates that
  (`Dancer.__init__` in `dancefb/compare.py`, the `usual_length` line). Measured on the dance only, every limb in both
  clips is fully trusted. The same code is in the frozen base, and the earlier learners have not been checked for it.
- In IMG_1541 one mistake (the hand) was flagged on five consecutive moves because the arm is meant to stay put in moves 6 to 9.
