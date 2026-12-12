# Decisions

> **In the public copy.** This file is part of the working record of the private project and is kept as it was written, for the choreographer. It names files that are not published (the learners' tracks and results, notes about learners) and says that the project stays on one laptop. All of that is about the private project. This copy holds none of it.

Every choice that shapes what the tool says, with who made it and why. Three parts: decisions that are **open and yours to make**, decisions **you** have made, and decisions made **in the build**.

A decision is changed by adding a new entry that replaces the old one, never by silently editing code.

---

## Open: waiting on you

These are questions only the choreographer can answer. Until they are answered the tool keeps its current behaviour and the affected test cases are reported but not scored.

### O1. Is timing judged against the music, or against the learner's own usual gap?

Today each move is judged after removing the learner's usual gap, and the gap is reported once ("0.43 s ahead of the music throughout"). Learners 4 and 5 come out about 0.43 s ahead and are mostly "correct" move by move. (0.43 s is almost exactly one beat of the song, which is 0.45 s. The music line-up itself has been checked and is not in doubt for any of the five learners: the sound matches at the chosen offset and nowhere else within a second.)

- *Own gap (now):* a steady offset is one comment, not sixteen. Risk: a dancer who is off the music all the way looks fine.
- *Music:* strict and simple. In the old chat this added four "late" flags to learner 1, which you accepted.
- *Both:* judge against the music, but say "you are consistently early" once when the offset is steady.

Planted cases waiting on this: "the whole dance 0.15, 0.30, 0.45 s behind the music".

### O2. A limb the move is not about is far off. Wrong, or ignored?

Example: the move is a right-arm reach, and the learner's resting left arm hangs 45° differently from yours. Your hole-in-the-wall rule says every body part must fit. Your earlier decision D9 says the choreographer ticks which limbs a move is about. Which wins for a limb that is not ticked: never flagged, or flagged only when very far off (and how far)?

Planted cases waiting on this: "still limb 45° and 60° off".

### O3. A pose is passed through without stopping. Is that a mistake?

If the position is reached at the right time but not held, the tool currently treats it as fine. A choreographer might call it sloppy. The planted cases class it as harmless for now.

### O4. How far off is wrong? How late is late?

The original numbers (35°, 0.15 s) were fitted on this dance. The plan is to derive them: timing as a fraction of a beat, position from how much *you* vary between two or three takes of your own dance. That needs the extra takes (see the journal). Your blind judgments then check the result.

### O5. Learner 3: mirror image or same side?

The tool cannot tell. The blind judging page asks you directly.

### O6. A limb swings out of line and comes back. Is "you added a move here" good enough?

Sometimes the original reports such a swing as a move that is not in the dance, on its own line, and leaves the move itself alone. The measuring stick counts that as having caught the mistake (B10), because your rule is that an added move is wrong. If you would want the move itself called wrong, with the limb named, say so: the stick goes back to the stricter rule, and the original's score is 41 planted mistakes, not 67.

This no longer changes the new grader's score. It names the limb in every wrong path it catches, so it scores 185 either way (B15). Both numbers are still reported everywhere, because the original is what the new grader is compared with.

### O7. Someone uses the other arm. What should the feedback say?

The original has a special line for it ("other arm"). The new grader calls the move wrong and names the limbs, but does not say "other arm". Is "other arm" a kind of *wrong* for you, or its own kind of mistake worth its own label?

### O8. She freezes halfway through a move, then finishes it. What is that?

The tool now says: an extra stop (which by your rule is a mistake, reported on its own line) and a late arrival. It does not call the move itself wrong, because her limbs were on the move's path the whole time (B15). If a freeze like that should make the move itself wrong, say so. Fourteen planted cases of it are reported, and none is scored until you decide.

---

## Made by you

From the earlier chat. Quoted or paraphrased closely. These are respected unless you change them.

| # | Decision | Consequence in the tool |
|---|---|---|
| D1 | The choreographer's eye is the ground truth. | Accuracy means agreement with your blind judgments. |
| D2 | The unit of feedback is the **move** (go to a position, stop, go on). Not per frame, not per beat. | Every result is one row per move. |
| D3 | Timing is the main kind of error. | Late and early are first-class labels. |
| D4 | The reference is the source of truth for what the dance is. | Moves are defined on the reference only. |
| D5 | A move the learner adds is **wrong** (no separate "extra" label). A skipped move is **missing**. | Five labels. |
| D6 | Match by body shape as well as by order. | Poses are paired by similarity, keeping the order. |
| D7 | "Late" and "started late" are different. | Start and arrival are timed separately. |
| D8 | Feedback names the body part and gives the time. | Each flagged move lists limbs and the learner's own timestamps. |
| D9 | Moves are auto-detected, then the choreographer confirms or edits them, and ticks which limbs each move is about. A small step still counts as a move: no fixed distance threshold. | Marks file per dance. Limb ticks not yet collected. |
| D10 | Selfie or rear camera is recorded per video, and a learner is flipped to match the reference. | `camera` in `dance.json`. |
| D11 | Chest and shoulder rotation are left out for now. | Not measured. |
| D12 | Hole in the wall: every body part must fit, all the time, with a margin, fitted to the learner's own body. | The corridor design (see `specs/`). |
| D13 | Prefer a tool that extends to other dances over one that is perfect on this dance. Limits for now: 2D, about 10 seconds. (10 Dec 2026) | Everything below. |
| D14 | Keep the base so the work can go back to it. Document everything. Above all, be able to explain and teach what was done. (10 Dec 2026) | `baseline/`, the tests, and this folder. |

---

## Made in the build

Each has a reason and the evidence. Any of these can be overturned.

### B1. Freeze the original as `baseline/` and work in a copy (10 Dec 2026)
**Why.** Generalising means changing code that works. A fixed point makes every change measurable and reversible.
**Alternative.** Edit in place and rely on memory. Rejected: no way to tell improvement from damage.
**Evidence.** The frozen code reproduces the stored results for all five learners on this laptop (largest difference 0.000002). `tests/test_base.py`.

### B2. Grade from track files, not videos (10 Dec 2026)
**Why.** Opening a video takes seconds and needs video libraries. A track loads in milliseconds. Tests and experiments that run in seconds get run. Ones that take minutes get skipped.
**Evidence.** All tests, including every planted case graded several times over, run in about a minute.

### B3. The 16-move marks were rebuilt and checked against the old chat's counts (10 Dec 2026)
**Why.** The 16-move list existed only in the old chat. It was rebuilt by adding a boundary at 2.47 s.
**Evidence.** It reproduces the counts the old chat reported for all five learners. `tests/test_base.py`.

### B4. Build the measuring stick before changing the grader (10 Dec 2026)
**Why.** Without a way to score a grader, "better" is an opinion. Two sticks: planted mistakes (logic) and blind judgments (agreement with you).
**Alternative.** Start improving the grader at once. Rejected: that is how the original tolerances came to be fitted to one dance.

### B5. Planted cases are scored only where the answer is not in doubt (10 Dec 2026)
**Why.** 10° off is surely fine and 60° off is surely wrong. Whether 30° is wrong is your tolerance (O4), so sizes in between are reported as a curve and not scored. The same for 0.05 s and 0.30 s.
**Risk.** The "surely" limits are my judgment. If you would pass a limb 60° off, or fail one 10° off, tell me and the limits move.

### B6. Where a mistake is planted is chosen by how far the hand or foot travels (10 Dec 2026)
**Why.** A planted mistake should hit a limb the move is visibly about. Travel finds leg moves that turning misses: in a step the leg turns 20° to 40° while the foot travels 0.5 to 1.0 torso lengths.
**Consequence.** 8 of the 11 moves that get a planted limb mistake get it on a leg. The base misses every leg that never moves (0 of 8) and catches every arm that never moves (3 of 3). This rule only places test mistakes. It is not part of any grader.

### B7. A new grader lives beside the original, never replaces it (10 Dec 2026)
**Why.** So that the two can be run on the same learner at any time, and so that you can go back.
**Evidence.** `tests/test_golden.py` pins the original's results. `tests/test_stress.py` holds any new grader to "never worse than the base in any family of planted cases".

### B8. The repository stays on this laptop (10 Dec 2026)
**Why.** The videos and tracks are your friends' movement and sound. Nothing is uploaded or shared without you saying so.

**Update, 11 Dec 2026.** The course asks for a public repository. What is published is a separate copy made by `tools/make_public_copy.py`: no videos, no learners' tracks or stored results, no song, and a fresh history. This repository itself still stays here.

### B9. A pose may be paired with a pass-through, not only with a stop (10 Dec 2026)
**Why.** Stops come from whole-body speed, so one limb out of line moves them, and a pose nobody stops in has none. The pairing now chooses between stops and the moments the learner comes to a pose and leaves again ([lesson 9](lessons/09-finding-the-moves-again.md)).
**Evidence.** Planted mistakes caught, under the original's checks: 67 to 82 of 189. Under the every-limb checks: 167 to 185. Harmless left alone: 95 to 96 of 97 in both. Real learners 1, 2 and 4 come out identical move by move under the original's checks (a test holds this). Learners 3 and 5 change (7 and 4 of 16 moves).
**Tried and dropped.** Moving a pose to its best-fitting frame near the stop (no gain on planted cases, pose times moved by up to 0.15 s on real learners). A minimum of 0.25 s between two paired moments (lost planted cases). Both are recorded at the top of `dancefb/pairing.py`.
**Risk.** Whether the changed answers for learners 3 and 5 are better is not known until the blind judgments exist. So it is used by the candidate grader only. The original is untouched.

### B10. Ruler: an added move reported inside the spoiled move counts as catching a wrong path (10 Dec 2026)
**Why.** A limb that swings out and back has made a movement that is not in the dance. D-rule: an added move is wrong. "You did something extra here" flags it.
**Effect.** The original goes from 0 to 26 of 66 in that family. I changed this rule while building the grader it measures, so both scores are always shown (`tools/stress_test.py --strict` gives the one without it).
**What it hid.** For an afternoon the every-limb grader needed this rule for 40 of its 65 wrong paths: it noticed them and could not say what they were. I reported both numbers and did not ask why they had come apart. An independent review did (B15). The every-limb grader now scores the same with or without the rule.
**Risk.** This is my reading of your rule. It is open question O6.

### B11. Ruler: "danced with the other arm or leg" is a mistake only where it can be seen (10 Dec 2026)
**Why.** Swapping two legs that are doing the same thing changes nothing. A flag is demanded only on a move whose end pose the swap changes by 60° or more, the same line as every other family. The swap is eased in and out, which is itself a small extra movement, so up to two added moves may be reported.
**Effect.** 8 of the 11 cases are no longer scored (they are reported as open). Scored mistakes: 197 to 189.
**Corrected after review.** The swap used to start easing back 0.05 s before the second pose, so that pose was right again two frames later and graders said "late" where the stick demanded "wrong". It is now held until 0.25 s after the pose. Every grader gained two cases: the original 65 to 67.
**Evidence.** `tests/test_synth.py` checks, with its own measurement and not the one the cases are built with, that every scored case has a pose changed by 60° or more, that every unscored one does not, and that at both poses the swap is complete.

### B12. "Missing" means the limbs did not move. "Wrong" means they went somewhere else (10 Dec 2026)
**Why.** With pass-throughs available, a learner who stands still through a move can be paired with it. If every limb the move is about turned less than a third as far as yours, the every-limb grader says missing. Matches the three answers on the judging page: right, wrong, did not do it.
**Evidence.** Skipped moves reported as missing: 13 of 14 (the original: 12).

### B13. A move outside the learner's video is "not filmed" and is not judged (10 Dec 2026)
**Why.** Learner 2's video ends 0.55 s before pose 16 is due. Any label there is made from almost no footage.
**How.** Going by the music: the move begins before the first frame, or its pose is due more than 0.15 s after the last. (Within 0.15 s, someone on time is still seen arriving. This margin also keeps a one-frame error in lining the music up from deciding the label.) Only the every-limb grader gives this label. Its feedback lists such moves apart, not under "fix these". Scoring against your judgments leaves them out.

### B14. The beat is measured from the sound. Nothing uses it yet (10 Dec 2026)
**Why.** To carry timing tolerances to a song at another speed they must be in beats. `tools/tempo.py dance1`: 0.451 s a beat (133 a minute) from six recordings that agree within 0.011 s. The original's 0.15 s and 0.30 s are 0.33 and 0.66 of a beat.
**Corrected after review.** Silence, a steady hum and a click at 60 a minute used to come out as beats of 0.33 s, −1.99 s and −4.49 s. Where the sound does not fit itself best at some point inside the range, no beat is reported now.
**Limit.** Looks only between 80 and 180 beats a minute, and can be out by a factor of two near the ends of that range. Noise with no beat can still give a figure, so a figure is trusted only when several recordings of the song agree.

### B15. A move with an extra stop in it is judged from where on its path the learner stopped (10 Dec 2026)
**Why.** A learner makes a stop that is no pose of the dance, on the way to a pose. Either she paused on the move's path, or a limb went somewhere else and stopped there. The feedback for the two should differ.
**How.** At the extra stop, find the moment of the reference's move at which the reference looks most like her. If every limb is within the path margin there, she paused: the rest of the move is judged from that moment, and lateness is left to the timing check. If not, the limb furthest off is named as off its path.
**Alternatives, all measured on the same ruler** ([lesson 10](lessons/10-getting-the-work-checked.md)):

| rule for a move with an extra stop in it | caught (strict count) | caught (lenient) | 14 planted pauses called wrong or missing |
|---|---|---|---|
| compare her last stretch with the reference's whole move (as first built) | 185 | 185 | 6 |
| check only the end pose (what I committed first) | 145 | 185 | 0 |
| judge from where she is on the path (now) | 185 | 185 | 0 |

**How it was found.** An independent review. The second row was my own change, and like for like it had taken the every-limb grader from 158 to 145.
**Risk.** A limb that swings *along* the move's own path (too far, or back past the start) looks like a point on the path. No planted case does this at 60° or more, so its size is not known.

### B16. Ruler: every move must be listed exactly once, and a crash is a failed case (10 Dec 2026)
**Why.** The scoring looked only at the moves a grader listed. A grader that listed nothing would have scored 186 of 189. The new pairing could really lose a move (a pose paired twice), so this was not hypothetical.
**Evidence.** `tests/test_synth.py`: a grader that says nothing passes no case. `tests/test_stress.py`: a grader that crashes on every case scores 0 and the run finishes.

### B17. The work is reviewed by a second agent that is given the code and not the conclusions (10 Dec 2026)
**Why.** I wrote the pairing, its tests and its ruler in one sitting. The review found two ways to break the pairing, the hole in B16, and the drop in B15, none of which my own checks could see.
**How.** The reviewer gets the repository and the question "how does this break?", works on copies, and edits nothing. Each finding is reproduced before anything is changed, and gets a test that fails without the fix.
**One suggestion measured and not taken.** Looking for pass-throughs within 0.5 s or 0.6 s of the music, not 1 s. No result changed, planted or real, so it stays at 1 s.

### B18. A third grader option, `onelimb`: the original plus one limb check (10 Dec 2026)
**Why.** The choreographer's own two takes showed the original passing a hand that was off the hip for five moves (average 20, limit 35, the forearm itself 57° off), and the every-limb grader raising false alarms he rejected. He asked for the hand to be caught in the original without making it worse elsewhere.
**What.** After the original has graded, a paired move becomes "wrong" if any one limb is more than 50° from the reference's at the pose. A limb is judged only if it looks at least 0.4 of its usual length, measured during the dance, in both videos. A mistake carried through moves where the reference's limb turns under 25° is reported once. A move just before a move that was not found is left alone.
**Evidence.** Planted mistakes caught 67 to 128 of 189, harmless left alone 95 of 97 unchanged, no family worse (`tests/test_onelimb.py`). His two takes: one new flag each, the hand at move 5.
**Risk.** 50° was chosen with those two takes in view. On the five learners it calls 13 more moves wrong and none of those has been judged. The original stays the default until they are.

### B19. "Can this limb be seen" is measured during the dance, in `onelimb` only for now (10 Dec 2026)
**Why.** The usual length of a limb was the 90th percentile over the whole video. A dancer walking to the phone inflates it (right forearm in IMG_1540: 4.16 torso lengths against 0.49 during the dance), and the limb is then never judged.
**Not done.** The same measure is in `compare.py` (where it sets weights) and `corridor.py`. Changing it there changes their results and the saved goldens, so it waits for a go-ahead and its own before-and-after run. The frozen base keeps it for good.
**Tried on 11 Dec 2026 and undone.** With the dance-only measure in the shared code, the original grader changed only for learner 3 (0 correct moves became 2, against the choreographer's verdict), and the every-limb grader gained a false alarm at move 14 in both of his takes. Not kept.

### B20. The published copy leaves out the learners and the song (11 Dec 2026)
**Why.** The course asks for a public repository. Videos, keypoints and results of the five learners describe real people; the tracks' sound is a commercial song.
**How.** `tools/make_public_copy.py` copies by an allow-list into a new folder with no git history. The choreographer's three tracks go in without sound, with the measured music offsets saved beside them. Tests that need absent data are skipped with the reason shown.

## B21. A pose passed without stopping is missing when a limb is out of place (11 December 2026)

Decided by the choreographer from the training review. In the original grader (and so the one-limb grader): a pose
she only goes past counts as danced only if no clearly seen limb is more than 45 degrees off at that moment; otherwise
it is missing, provided the reference itself stops there. The moment she went past still starts the timing of her
next move. The every-limb grader has its own pairing and is not changed. Evidence and the two dropped versions are in
the journal entry of 11 December, afternoon.

## B22. A straight joint is held to a tighter limit (11 December 2026)

Decided by the choreographer. One-limb grader only: where the reference's elbow or knee is straight (165 degrees or
more) at the end of a move and both of its limbs are clearly seen in both videos, the learner's joint bent 24 degrees
or more beyond it makes the move wrong (first 30, then 24, then 15, then back to 24, all on 11 December; if it is straight
again within 0.3 s the feedback says it was still settling). A limb pointing at the camera is skipped by the existing visibility rule; the
project never set out to judge movement towards the camera. 30 was chosen from the four training videos only.

## B23. Moves are timed against the music (11 December 2026)

Decided by the choreographer after judging the validation videos blind. Before, each move was timed after taking off
the learner's usual gap to the music (the middle value of all their gaps). Learners 4 and 5 skip move 5 and then dance
about a beat ahead; their usual gap came out as 0.43 s early, so the early stretch was called correct and the opening
moves, which were on the music, were called late. Now the usual gap is taken off only when it is within the tolerance
(0.15 s); when it is larger, moves are timed against the music itself. No label changed on the four training videos or
on V1. Agreement with his blind verdicts on L4, L5 and V1 (48 moves) went from 16 to 34 for the original grader and
from 22 to 36 for the one-limb grader; this is not a blind test for L4 and L5, because the rule was changed with their
verdicts in view. The pattern had been noticed on 10 December and kept in a sealed note so the judging stayed blind.
Not fixed: pairing a dancer who falls a whole move behind (L3) or skips twice (L5, moves 11 to 13).

## B24. One grader is delivered: the one-limb grader (11 December 2026)

Decided by the choreographer. The hand-in delivers the one-limb grader. The original grader is kept because the one-limb
grader runs it and adds its checks, and because the report compares the two. The every-limb grader (B9, B12, B13 and B15; lessons 8
to 10) and its own way of pairing were removed from the code. Their numbers stay in the report as the record of what was
tried and dropped: 185 of 189 planted mistakes caught, and 8 to 14 of 16 moves called wrong for every real learner. They
cannot be re-run from the public copy; the code is in this project's history.
