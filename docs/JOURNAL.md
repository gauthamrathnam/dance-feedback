# Journal

> **In the public copy.** This file is part of the working record of the private project and is kept as it was written, for the choreographer. It names files that are not published (the learners' tracks and results, notes about learners) and says that the project stays on one laptop. All of that is about the private project. This copy holds none of it.

Newest entry first. Each entry says what was done, why, what the evidence was, and what comes next. Evidence means a command you can run and the numbers it printed.

---

## 11 December 2026, overnight: getting ready to hand in

**In short.** The course wants a GitHub repository with documented, runnable code and a 2 to 5 page report in IEEE conference format. A report draft, its figures, a public-safe copy of the project and a demo command now exist. Nothing has been pushed anywhere. What is left is yours: see SUBMIT_CHECKLIST.md (not in the public copy).

### What was made

- `report/report_draft.docx` and `.pdf`: 4 pages, IEEE layout, built by `report/build_report.py` so every number comes from `report/figures/numbers.json`. Yellow passages are for you to fill in or rewrite.
- `tools/report_figures.py`: the five figures.
- `tools/make_public_copy.py`: builds a copy with no videos, no learner data and no song. The copy is at `C:\Users\you\dance-feedback-public`, with its own fresh git history, because this project's history contains your friends' tracks and must never be pushed.
- `tools/demo.py`: grades your two takes with all three graders. It works in the public copy.
- Tests skip, with the reason, when learners' data is absent: 60 run and 23 are skipped in the public copy; all 83 run here.

### One thing tried and not kept

You asked for the walking-to-the-phone fix in the other graders if it was cheap. I put the dance-only measure into the shared code and compared before with after on all seven videos:

- Original grader: nothing changed except learner 3, who went from 0 correct moves to 2. You had judged that learner 3 has no correct move, so that is worse.
- Every-limb grader: it now caught your hand in IMG_1540 (moves 5 to 9), but also called move 14 wrong in both of your takes, which is the limb pointing at the camera.

So the change was undone. The fix stays inside the one-limb grader, where a stricter visibility rule goes with it. As you said, cropping the video does the same job for the others.

### Two numbers I had wrong

- Lesson 11 said the every-limb grader leaves 97 of 97 harmless changes alone. It is 96 of 97.
- Lesson 11's table of "wrong" moves per learner counted the dancer's extra stops as well. It now counts only moves of the dance (L1 1, 5, 12 and so on). The difference between graders, 13 moves, was right.

## 10 December 2026, fourth session: your two new takes, and a hand that hid in an average

**In short.** You filmed two more takes (IMG_1540, IMG_1541) and reviewed them move by move on a side-by-side page. Your review showed one real mistake that the original grader misses: your right hand off your hip from move 5. A new grader option, `onelimb`, catches it and changes nothing else in those two videos. The original is still the default. Lesson: [11](lessons/11-one-limb-hiding-in-an-average.md).

### What you found

Written up in full in `data/labels/dance1_new_clips_review_2026-12-10.md`. The short version:

- IMG_1541: the every-limb grader was right about the hand (moves 5 to 9) and the original missed it. Both called move 14 late by 0.16 s; true, but you would never flag it.
- IMG_1540: both missed the hand. The every-limb grader called moves 11, 12, 13 and 15 wrong, and you say they were fine. You suspect the phone on the floor.
- Your ask: catch the hand in the original, without making it worse elsewhere.

### What was built

`dancefb/onelimb.py`, run with `--grader onelimb`. It is the original plus one question per move: at the pose, is any single limb more than 50° from yours? A mistake that is carried through moves where that limb is not asked to move is reported once. Six tests in `tests/test_onelimb.py`.

### What the checks say

- Planted mistakes caught: original 67 of 189, `onelimb` 128, every-limb 185. Harmless changes left alone: 95 of 97 for the original and for `onelimb`. No family got worse.
- Your two takes: one new "wrong" each, move 5, right forearm 58° and 57°. Nothing else changed.
- The five learners: 13 more moves called wrong in total (L1 4, L2 2, L3 4, L4 2, L5 1). **Not yet known whether those are right.**

### Two bugs found on the way

1. **Limbs hidden by walking to the phone.** Whether a limb can be judged was measured against its length over the whole video. In IMG_1540 you walk up to the phone, so your limbs looked "short" all through the dance and 5 to 7 of 8 were not judged. `onelimb` measures on the dance only. The original and the every-limb grader still have the old measure; changing them changes results for everyone and has not been done.
2. **A limb pointing at the camera read as 102° off.** At move 14 your reference's left upper arm points at the lens. `onelimb` does not judge a limb that looks under 0.4 of its usual length.

### Bad news, plainly

- The 50° limit was picked with your two takes in view. It needs your judgments of the five learners to stand on.
- The first version of `onelimb` broke two planted cases beside a skipped move. Fixed by leaving such moves as the original graded them, and covered by a test.
- The page now shows both graders' labels for the five learners, at your request. Judgments you make of those videos from now on are not blind, so they are weaker evidence than the blind ones would have been.

### What I need from you

1. Your judgment of the 13 newly flagged learner moves. Run `tools\run_dance.py dance1 --grader onelimb`, or ask me to add `onelimb` to the page.
2. Your decision on the 0.15 s arrival window (move 14).
3. Whether to fix the limb-visibility bug in the original and every-limb graders too.

## 10 December 2026, third session: the work is checked by someone else

### Where things stood

The second session ended with a new pairing, four graders and a headline of 183 of 189 planted mistakes caught (143 by a stricter count). I had also started an independent review, and wrote that entry before it reported.

It reported. Some of what the entry below says did not survive it. This entry says what, and [lesson 10](lessons/10-getting-the-work-checked.md) teaches it.

### What was done

**1. A second agent reviewed the pairing, the every-limb grader, the tempo measure and the measuring stick.** It was given the code and the question "how does this break?", and none of my reasoning. It worked on copies and changed nothing. It made 843 awkward videos (cut short, standing still first, music lined up wrongly, bad keypoints) and ran every grader on them. It also deleted rules from the code, one at a time, to see whether any test noticed.

**2. Every finding was reproduced before anything was fixed**, and each fix has a test that fails without it.

**3. Fixed in the pairing:** a crash on a video that starts mid-dance, and a pose that could be paired twice so that one move was listed twice and another not at all.

**4. Fixed in the every-limb grader:** how a move with an extra stop in it is judged (below), the "not filmed" label, and the feedback text for it.

**5. Fixed in the measuring stick:** a case now fails if any move is missing from the grader's answer or listed twice, a crash counts as a failed case, and the planted arm swap is held until after the pose. A new family, a freeze halfway through a move, is reported and not scored.

**6. Fixed in the tempo measure:** it no longer reports impossible beats.

**7. Lesson 10, and 22 more automatic checks** (77 in all).
*Run:* `.venv\Scripts\python.exe -m pytest -q` → `77 passed`.

### What was found

**The headline number had gone down, like for like, and I had not seen it.** Three versions of the every-limb grader on today's measuring stick:

| version | caught, strict count | caught, if "you added a move" also counts |
|---|---|---|
| as first built (first session) | 158 of 189 | 158 |
| as committed in the second session | 145 | 185 |
| now | **185** | **185** |

In the second session I told the grader to check only the end pose of any move with an extra stop in it. A limb that swings out of line usually causes an extra stop. So for 40 of the 66 wrong paths, the only thing left to notice the mistake was the "added move" line, and the limb was never named. One count went up, the other went down, and I reported the gap between them as a question for you. It was a bug.

**The fix.** At an extra stop the grader now asks whether any moment of your move looks like her. If one does, she paused on the path: the rest of the move is judged from there and she is late, not wrong. If none does, the limb furthest off is named.
*Run:* `.venv\Scripts\python.exe docs\lessons\try\lesson10.py`

**All four graders, on today's stick:**

| position check | pairing | planted mistakes caught | ...strict count | harmless left alone |
|---|---|---|---|---|
| original | original | 67 of 189 | 41 | 95 of 97 |
| original | new | 82 of 189 | 42 | 96 of 97 |
| every limb | original | 167 of 189 | 167 | 95 of 97 |
| every limb | new | **185 of 189** | **185** | **96 of 97** |

*Run:* `.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor` and the same with `--strict`. The other three are `base`, `paired`, `corridor1`.

Every row is two higher than in the entry below because of the arm-swap correction. That is the stick changing, not the graders.

**The fourteen planted pauses** (a 0.30 s freeze halfway through a move): every grader says late with an extra stop in eleven, early in one, correct in two. None calls the move wrong. The first-built rule, run with today's other code, calls six of them wrong or missing.

**The measuring stick had a hole.** It checked the label of each move a grader listed and never checked that all sixteen were listed. A grader that answered nothing would have scored 186 of 189.

**The other findings**, each fixed: a click at 60 beats a minute measured as a beat of −4.49 s. A last pose could be called "not filmed" because the music line-up was one frame out. Several tests would still pass with the rule they were named after deleted.

**Checked and found sound:** the original grader is untouched (identical on every planted case and all five learners, feedback text included). The planted videos themselves did not change when the ruler did. Inventing added moves does not help a grader: one invented move per video takes "harmless left alone" to 0 of 97.

**One suggestion measured and not taken.** Looking for pass-throughs within half a second of the music and not a whole one. No result changed anywhere, so there was no reason to change it.

**Your real learners: nothing that matters has moved.** The every-limb grader calls 8 to 14 of 16 moves wrong for each. For one learner that count rose by two with the new rule. For learners 1, 2 and 4 the new pairing still changes nothing under the original's checks, and a test now holds that.

### What I got wrong

Plainly, so you know how much weight to put on the entry below.

1. I changed a rule and wrote "reverted". It was a new rule, and a worse one.
2. I regenerated the saved scorecard in the same change. The test that exists to catch the grader getting worse was left comparing it with itself.
3. I saw two counts come apart (183 and 143) and reported both, as a decision for you, when the right thing was to find out why.
4. I called `corridor1` "the corridor grader as first built". It was not: its checks had changed too. So the table that was supposed to separate "better checks" from "better pairing" did not compare with the first version at all.
5. I reported to you before the review came back.

There is now a fixed floor for the strict count written into a test, which does not depend on any saved file.

### What this does not show

- Nothing about real learners has been checked against blind judgments. That has not changed.
- The reviewer looked at the grading logic. It did not look at the timeline picture, the side-by-side video or the lesson text, and it did not open the sealed note.
- The two faults in the pairing were invisible on every planted case. Planted learners all start and end where your video does. Real phone videos do not, so there may be more faults of that kind.
- The new "is she on the path?" rule treats a limb that swings *along* the move's own path (too far, or back past the start) as a pause. No planted case does that by 60° or more, so I cannot say how often it matters.

### What I need from you

The same four things, in the same order: the blind judging ([LABELLING.md](LABELLING.md)), two more takes of yourself, one or two more short dances, and a sentence each on the open questions in [DECISIONS.md](DECISIONS.md). There is one new question, **O8**: she freezes halfway through a move and then finishes it. Is the move wrong, or only late with an extra stop?

Please still do not open SEALED_open_after_blind_judging.md (not in the public copy) before the judging is done. Nothing in this session changed it.

### Next

1. When the judgments exist: agreement numbers for all four graders, and the sealed note checked against them.
2. When your extra takes exist: margins per limb and per move.
3. Without you, if you want: cut-short versions of the planted cases added to the measuring stick (the review showed that is where the faults were hiding), "other arm" named in the every-limb grader, and the code that turns your takes into margins.

---

## 10 December 2026, second session: finding the moves

*(Corrected the same day by the entry above. The every-limb grader's 183 and 143 in this entry are 185 and 185 now, and why they differed is explained there. Read that one first.)*

### Where things stood

The first session ended with an every-limb grader that caught far more planted mistakes and called most moves of every real learner wrong. Its remaining misses clustered around the one pose nobody stops in. You said: work on finding the moves while I do the blind judging.

### What was done

**1. A second way of deciding when the learner is in each pose.** A pose can now be paired with the moment the learner passes through it, not only with a stop. It sits beside the original in `dancefb/pairing.py`. The original is untouched and a test checks that. ([Lesson 9](lessons/09-finding-the-moves-again.md))
*Run:* `.venv\Scripts\python.exe docs\lessons\try\lesson09.py`

**2. The path check now looks at every frame of the learner's move.** It had been going through your frames and looking up hers, which skipped some of hers whenever her version of a move took longer. A planted 60° detour was being measured as 18°.

**3. "Did not move" and "moved somewhere else" are told apart.** The first is *missing*, the second is *wrong*.

**4. A move outside the learner's video is labelled "not filmed"** and is not judged. Learner 2's move 16 is the one case.

**5. The beat is measured from the sound.** 0.451 s, 133 beats a minute, from six recordings that agree within 0.011 s. In the first entry I quoted 133 from the old chat without checking it. It is now checked. The original's 0.15 s and 0.30 s are 0.33 and 0.66 of a beat.
*Run:* `.venv\Scripts\python.exe tools\tempo.py dance1`

**6. The measuring stick was corrected in two places** (decisions B10 and B11), and everything was measured again with it.

**7. Lesson 9, one new picture, and 14 new automatic checks** (55 in all).
*Run:* `.venv\Scripts\python.exe -m pytest -q` → `55 passed`.

### What was found

**The numbers, under the corrected measuring stick.** Four graders, so each change shows on its own.

| position check | pairing | planted mistakes caught | ...if "you added a move" does not count | harmless left alone |
|---|---|---|---|---|
| original | original | 65 of 189 | 39 | 95 of 97 |
| original | new | 80 of 189 | 40 | 96 of 97 |
| every limb | original | 165 of 189 | 139 | 95 of 97 |
| every limb | new | **183 of 189** | **143** | **96 of 97** |

*Run:* `.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor` (the other three are `base`, `paired`, `corridor1`). Add `--strict` for the second "caught" column.

With both changes: every one of the 66 limbs off at the pose, 65 of 66 wrong paths, all 22 limbs that never move or go a quarter of the way, 13 of 14 skipped moves.

**The two "caught" columns are the most important thing in this entry.** Of the 65 wrong paths the new grader catches, it names the limb in 25. The other 40 it reports only as "a move that is not in the dance". Whether that counts as catching the mistake is a rule of the measuring stick that I changed in this session, and it is yours to decide (open question O6). If it does not count, the new grader's number is 143, the every-limb checks are still worth a hundred cases, and the new pairing is worth 4, not 18.

**Why the original's number is 65 and not 40.** Nothing in the original changed. Two things in the measuring stick did.
- A limb that swings out and back is sometimes reported as "a move that is not in the dance" and not as the move being wrong. I had been counting that as a miss. Your rule is that an added move is wrong, so it now counts. The original gains 26 cases from this and the new grader 40. (If you disagree, see open question O6: the stick goes back, and the third column of the table is the one to read.)
- "Danced with the other leg" was being demanded as a mistake even where both legs were doing the same thing and the swap changed nothing visible. It is now demanded only where a pose changes by 60° or more. Eight of eleven cases dropped out, so 197 scored mistakes became 189.

Numbers in the entry below use the first version of the stick. They are not comparable with these.

**Three ideas that were measured and thrown away.**
1. Taking each pose at the best-fitting frame near the stop. Planted cases: no change at all. Real learners: 12 of learner 1's 16 pose times moved, by up to 0.15 s, and timing labels changed for every learner.
2. Forbidding two poses within 0.25 s of each other. Planted cases: 177 caught down to 172, 96 left alone down to 94.
3. Judging a move across an added move in between. All three repeated-moves cases then called the following move wrong.

The first is the one to remember. A change that is invisible on 525 planted cases was large on five real people. Planted learners have your timing to the frame. They cannot show what happens when timing is loose.

**On your real learners, nothing that matters has moved.** The every-limb grader still calls 8 to 14 of 16 moves wrong for each of them. That was never about pairing. It is the single 35° margin, and it waits on your extra takes and your judgments.

With the new pairing under the original's checks, learners 1, 2 and 4 come out identical, move for move. Learners 3 and 5 change (7 and 4 of their 16 moves), because poses that had been "missing" are now found. I cannot tell you whether the new answers are better. Your judgments can.

**The music line-up is not in doubt.** I checked it because of something in the timing numbers. For all five learners the sound matches at the chosen offset (0.45 to 0.65 on the tool's scale) and nowhere else within a second (under 0.1).

**There is a timing finding I am not telling you yet.** It is about particular moves of particular learners, and knowing it would colour your blind judgments. It is written down in SEALED_open_after_blind_judging.md (not in the public copy). Please open that only when the judging is done. It bears on open question O1.

### What this does not show

- The new pairing has only been proved on planted cases. On real learners it changes two of five, with nothing yet to say whether for the better.
- The six planted mistakes still missed: three "other arm" cases (flagged, but not as wrong on both moves), one early move the original also misses, one skipped move called wrong, one wrong path beside the pose nobody stops in.
- Still nothing checked against blind judgments, and still nothing tried on a second dance.

### What I need from you

The same four things as before, in the same order: the blind judging ([LABELLING.md](LABELLING.md)), two more takes of yourself, one or two more short dances, and a sentence each on the open questions in [DECISIONS.md](DECISIONS.md). There are two new ones, O6 and O7, both about what the feedback should *say*.

### Next

1. When the judgments exist: agreement numbers for all four graders, and the sealed note checked against them.
2. When your extra takes exist: margins per limb and per move.
3. Meanwhile, if you want more done without you: name "used the other arm" in the every-limb grader, and write the code that turns your takes into margins, so it is ready the day the videos arrive.

---

## 10 December 2026: taking over, freezing the base, building the measuring stick, first new grader

### Where things stood

The project was a folder in Downloads (`Stats507_Final`) and a long chat. It graded one 8-second Bollywood dance for five learners. You asked for the harder goal: a tool that extends to other dances, within the limits of 2D video and dances of about 10 seconds. You approved this order of work: (0) consolidate, (1) build a way to measure a grader, (2+3) grade every limb through the whole move with tolerances that are derived and not tuned, (4) better move detection, (5) more body signals. Then: "Get to work, document everything," and above all be able to teach it.

### What was done

**1. A proper home for the project.** `C:\Users\you\dance-feedback`, under version history (git), with its own Python environment. The original folder in Downloads was only copied from and is unchanged.

**2. The original, frozen.** `baseline/` holds the handed-over code and results byte for byte, plus two review pages that existed only in the cloud and are now saved locally.
*Evidence:* the frozen code, run here, reproduces the stored results for all five learners. Largest difference in any number: 0.000002.

**3. Videos turned into track files once.** Grading now takes a fraction of a second and never opens a video. ([Lesson 1](lessons/01-a-video-as-numbers.md))

**4. The 16-move list, rebuilt.** It had existed only in the old chat. Rebuilt by adding the boundary at 2.47 s.
*Evidence:* it gives the same counts the old chat reported for every learner (for example L2: 8 correct, 1 late, 3 early, 3 wrong, 1 missing).

**5. Regression tests.** 41 automatic checks. They fail if the frozen base, or the living copy of the original grader, changes any label or number by accident. ([Lesson 5](lessons/05-a-base-you-can-go-back-to.md))
*Run:* `.venv\Scripts\python.exe -m pytest -q` → `41 passed`.

**6. Measuring stick, part one: planted mistakes.** 525 fake learners made from your reference, each with one known change. Works on any reference with marks. ([Lesson 6](lessons/06-planted-mistakes.md))
*Run:* `.venv\Scripts\python.exe tools\stress_test.py dance1 --grader base`

**7. Measuring stick, part two: your blind judgments.** A local page that shows reference and learner side by side with no grades, and saves your answers as you click. And the code that counts how often a grader agrees with you. ([Lesson 7](lessons/07-blind-judgments-and-agreement.md), [LABELLING.md](LABELLING.md))

**8. This documentation.** Eight lessons with runnable examples and pictures drawn from your data, a glossary, a decisions log, a one-page overview.

**9. A first new grader, `corridor`.** It keeps the original's music line-up, pairing and timing, and replaces the averaged position check with three checks on every limb: did it make the move, does it end in the right place, does it stay on its path on the way. It lives beside the original. ([Lesson 8](lessons/08-judging-every-limb.md), design (not in the public copy))
*Run:* `.venv\Scripts\python.exe tools\stress_test.py dance1 --grader corridor`

### What was found

*(These numbers use the first version of the measuring stick. It was corrected in the second session, above: the original's 40 of 197 is 65 of 189 under the corrected one.)*

**The original grader catches 40 of 197 planted mistakes, and leaves 95 of 97 harmless changes alone.**

| Planted mistake | Caught |
|---|---|
| moves late (0.3 s and more) | 10 of 10 |
| moves repeated | 3 of 3 |
| move skipped | 12 of 14 |
| moves early | 4 of 5 |
| limb never moves | 3 of 11 (arms 3 of 3, legs 0 of 8) |
| limb goes a quarter of the way | 3 of 11 |
| danced with the other arm or leg | 1 of 11 |
| limb 60° to 90° off at the pose | 4 of 66 |
| limb takes a wrong path, ends right | 0 of 66 |

So: timing and skipped moves, which it was tuned for, are solid. Single-limb position mistakes are nearly invisible. Two causes, both built into the method and not fixable by tuning:

1. **It averages.** A leg sticking out sideways, 89° off, averages to 21.7° over all limbs and joints. The tolerance is 35°. ([picture](lessons/figures/04_one_limb_hidden_by_average.png))
2. **It looks only at the stop.** A limb that goes the wrong way round and ends in the right place is never seen.

I did not take the first number on trust. Before believing it I measured one case directly (the leg really is 89° off in the fake learner, and the foot really moves 2.2 torso lengths), and wrote tests that check every planted change does what its name says.

It almost never raises a false alarm: a smaller dancer, longer arms, a mirror image, shaky keypoints and small differences in style are all left alone. That is worth keeping.

One more thing the numbers show: **the original 0.15 s and 0.30 s timing tolerances are one third and two thirds of a beat** of your song (133 beats per minute, 0.45 s per beat). That suggests how to carry timing tolerances to a dance at another tempo without re-tuning.

**The corridor grader catches 161 of 197, with the same 95 of 97.** Limb off at the pose: 64 of 66 (was 4). Limb never moves: 10 of 11 (was 3). Wrong path: 43 of 66 (was 0). Timing and skipped moves: unchanged, as intended.

**But on your five real learners it calls 7 to 13 of 16 moves wrong each.** Learner 1, whom you reviewed as nearly all correct, gets 12. So it is **not accepted**, and the original stays the default. The cause is measurable: real learners' legs sit within 23° of yours nine times in ten, while their forearms are more than 35° off three times in ten. One margin for all limbs is too loose for a leg and far too tight for an arm. The planted tests could not show this because the fake learners have your arms.

This is the most useful thing learned today. It is exactly what the two measuring sticks are for, and it says what the next step must be: margins per limb and per move, derived from how much *you* vary between takes, then checked against your blind judgments.

A second finding from the same run: judging limbs one by one makes the tool depend on pairing the right moments. Around move 4, the one pose with no stop, a single limb out of line shifts the stops and the neighbouring moves get paired wrongly. The average had been hiding that.

One fact from building the judging page: **learner 2's video ends just as move 16 begins** (going by the music), so there are 79 moves to judge. Both graders still give that move a label, from almost no footage. It should not be counted, and a grader ought to say "not on the video" there. That is now on the list.

### What this does not show

- Planted mistakes have your body and your style. They test the grader's logic. They cannot show that it judges a different person the way you would.
- Nothing yet has been checked against blind judgments. The 18 answers recovered from the old review page were given with the tool's label in view.
- Nothing yet has been tried on a second dance.

### What I need from you

In order of how much each unblocks:

1. **Blind judgments: 79 moves, probably under an hour.** Open [LABELLING.md](LABELLING.md). Please do this *before* looking at any new grader's output for these learners. It also settles learner 3's mirror question.
2. **Two more takes of you dancing dance 1**, same song, same framing, filmed like the reference. The spread between your own takes is how position tolerances get derived instead of tuned.
3. **One or two more short dances** (about 10 s): a reference plus at least one learner each. Different style if possible, ideally one with flowing moves. These are held out: the grader is not developed on them, only checked.
4. **Your answers to the open questions O1 to O3** in [DECISIONS.md](DECISIONS.md). A sentence each is enough.

Items 1 and 2 are what the corridor grader is now waiting on. Without them its margins would have to be guessed, which is the mistake this project is trying not to repeat.

### Next

1. With your extra takes: build per-limb, per-move margins from the spread between them, and re-run both measuring sticks.
2. With your blind judgments: the first real agreement numbers, for the original and for the corridor grader.
3. Meanwhile, work that needs neither: make the finding and pairing of moves robust to one limb going wrong (per-limb speed, and the beat as a guide), since the planted cases can measure that; and measure the song's tempo in code so timing tolerances can be set in beats.

## 11 December 2026, afternoon: the training review, and "passed without stopping"

**What happened.** You reviewed the four training videos (IMG_1540, IMG_1541, L1, L2) on the side-by-side page. Your
verdicts are in `data/labels/dance1_training_review_2026-12-11.md`, and a move-by-move table against both graders is in
`data/labels/dance1_training_summary_2026-12-11.csv`. The every-limb grader is out of the comparison from here on.

**What you found that the graders had wrong.** L1 never does move 5: you pause with the hand at your head, L1 goes
from move 4 straight into move 6. The original grader called L1's move 5 correct. Its "passing through" rule looks for
the moment a learner is nearest a pose they did not stop at, and accepts it if the *average* over limbs is within 35 degrees.
L1's left forearm was 55 degrees off at that moment and three good limbs hid it. Going from pose 4 to pose 6 takes
anyone past something like pose 5.

**Your idea, and what was built.** You said: both dancers stop at 4, both stop at 6, only you stop at 5, so 5 is
missing. Then you noticed that L1's move 6 would be timed from the stop at move 4 and look early, and said to time it
from where the learner is when move 5 was due. Both ideas are now in `dancefb/compare.py` (in `compare`, marked "No stop, no
move"). A passed-by pose is missing when a limb is more than 45 degrees off as the learner goes past, and the reference itself
stops at that pose. The moment of going past stays as the starting line for timing the next move.

**Two versions that were tried first and dropped.**
- "No stop always means missing": your own reference has no clean stop at move 4, so that called move 4 missing.
- Using the music as the starting line when the learner never came near the pose: it removed the "early" on L2's move 6,
  which you had agreed with.

**Checks.** All seven real videos before and after: only L1 changes (move 5 missing; times on moves 11, 14, 15, 16
shift by 0.02 to 0.03 s). `tests/test_golden.py` passes with a new test for this case; the saved results for L1 were
regenerated on purpose. You said the planted cases are not a part of the project you care about, so the full planted
run and the rest of the test suite were not re-run after the final version. One run of the planted cases on that
version, made before you said so, showed no case changed for either grader.

**Not fixed.** L2's move 5: the graders say missing, you say L2 did it, oddly (wrong). And the one-limb false alarm on
L1 move 3.

## 11 December 2026, late afternoon: straight joints

**Your idea.** L2 lifts and bends the left leg at move 7 where you stand on a straight one. The one-limb check missed
it: it looks at which way the thigh points, and 49 degrees is under its 50 degree limit. You said a straight limb
should have a much smaller margin than a bent one, because straight has one right answer.

**Two different measurements.** The bend of a joint (180 is straight, 90 is a right angle) is not the direction a limb
points (0 is straight down). Your knee there is 177, L2's is 126. The new rule uses the bend.

**What was built.** In `dancefb/onelimb.py`: `STRAIGHT = 165`, `BENT = 30`, `JOINTS`, and the function `opening`.
Where your elbow or knee is straight and clearly seen, a learner's joint bent 30 degrees or more beyond yours makes the
move wrong, and the joint is named. The same "report it once" and "skip the move before a missing move" rules apply.

**Where 30 comes from.** The four training videos only. Your own takes are never more than 8 degrees more bent than
your reference on a straight joint. Every gap over 25 is on a move you called wrong (51 to 128 degrees). 30 sits in
the empty space between. It is one dance and four videos, so treat it as a first value.

**Checks.** Seven videos before and after. Training: only L2 move 7 changes (early becomes wrong and early, left
knee). Validation: three moves change in L3 and L5; those are yours to judge blind. Quick tests pass (15), with a new
test for L2 move 7. The planted cases were not run, as you asked.

**Later the same afternoon.** You lowered the straight-joint limit from 30 to 24, the lowest value at which no verdict
in the four training videos changes. You also asked for a trial of an "arms and legs out of sync" check. The trial is
in `tools/trials/limb_sync.py` and is not part of any grader; what it found is in the review log.

**Evening, same day.** The limb-sync trial was dropped: you would not flag anything it flagged, and timing arms against
legs is too noisy when the legs hardly move. You set the straight-joint limit to 15. A joint that is straight again
within 0.3 s is reported as "still settling when the move ends", which says the timing problem you described in L2's
left leg. Training videos: L2 move 2 is now flagged for that; nothing else changes label.

**Night, same day.** Two more decisions of yours. (1) The straight-joint limit went back from 15 to 24: at 15 it
flagged learner 1's left knee at move 9, which you called technically right but a body difference you would let go.
That example is saved in `docs/WRITEUP_NOTES.md`. (2) A held mistake is flagged once and then noted on every move for
as long as the hold lasts (the reference keeps the limb still and the learner's is still more than 25 degrees away).
Before, the note stopped as soon as the limb dipped under 50 degrees, which lost moves 8 and 9 of the hand on the hip.
No label changed in the four training videos. Counting a note as agreement, the one-limb grader matches your review
on 64 of 65 verdicts and the original on 47. Remember what that number is: the rules were shaped on these four videos.

**Validation, same day.** You filmed one more take (IMG_1549, called V1) and judged L3, L4, L5 and V1 with the labels
hidden; your words are in `data/labels/dance1_validation_review_2026-12-11.md`. With the code frozen the graders
matched you on 16 (original) and 22 (one-limb) of 48 moves on L4, L5 and V1. V1 went like the training videos. L4 and L5
went badly, for the reason in the sealed note of 10 December: both skip move 5 and run a beat ahead, and the "usual
gap" rule then treated early as their normal. You judged them without having read the note and saw the same thing.
Then the timing rule was changed (decision B23) and the same videos were graded again: 34 and 36 of 48. L3 was not
counted move by move: L3 falls a move behind and the pairing gives the stops to the wrong poses. That is still open.

**Two commands for anyone's videos.** `tools/make_reference.py` prepares a reference and opens a page on your own
computer where the automatic move marks can be corrected (on your reference the automatic stops merge moves 4 and 5).
`tools/grade_folder.py` grades every video in a `trainee` folder against it. Directions are in `docs/HOW_TO_USE.md`.


### Both pages rebuilt on the choreographer's own designs (11 Dec, evening)

The first marks page worked but looked home-made. The choreographer drew the two pages in another tool, and both were rebuilt to follow them. The marks page (`tools/reference_page/`) shows the video beside a body-speed plot with the marks on it and a table of moves; marks are dragged, typed, or set with the S and E keys, and saved to `marks.txt`. Grading now also writes `feedback\page\index.html`: one video per learner with the reference on the left and the learner on the right, lined up by the music with a second of footage before and after, and the list of moves with the label and reason; clicking a move plays it and freezes on its end. Checked on the test folder with three learners, one of them filmed mirrored (the page flips that half so both dancers move the same way).

## 11 December 2026, evening: figures for the results, three checks, and the copy for GitHub

**In short.** The report now shows the validation results as two figures and a third table, and is still 5 pages. Three
helpers checked the work: one the two new tools, one the report's numbers, one what the public copy gives away. What
they found is fixed. The copy for GitHub is made by a script that checks its own work and refuses to finish if
something private is left in.

**New in the report.**
- Fig. 3 (`report/figures/fig6_timing.png`): when each move's end pose arrived against the music, for L4, L5 and your
  own new take. After the skipped move 5 both learners run about 0.4 s ahead. The frozen code measured each dancer
  from that gap, which is why it called their early moves correct.
- Fig. 4 (`fig7_grid.png`): every move of the three videos as one cell. Your verdict is the top row of each block, the
  graders' labels before and after the timing fix are under it, and a boxed cell is a disagreement.
- Table III: the disagreements left after the fix, by cause. 14 for the original grader, 12 for the one-limb grader.
- Both figures are drawn by `tools/validation_figures.py` from `report/figures/validation.json`. The script stops if
  the counts in the grid are not the counts in Table II.

**What the checks found, and what was done.**
- *The two tools.* While the marks page was open, another website open in the same browser could have overwritten
  `marks.txt`. The server now takes a save only from its own page. Also fixed: an extra stop was counted three
  different ways (text file, summary, page) and is now "extra" in all three; a trainee video with the same name as the
  reference was graded on the reference's body and is now refused with a reason; a folder that does not exist gave a
  confusing message. The text the tools write for a trainee no longer says "she".
- *The report's numbers.* Every table agrees with the data. Four sentences said more than the data does and were
  tightened. "The opening moves, which were on the music, were called late" was true for L4 only: it is now "seven of
  the eight opening moves, which were closer to the music". The conclusion said the limb checks "held up", though the
  one-limb grader also flagged four moves you had not faulted: it now says both.
- *The planted cases, measured again.* The report said those counts had not been re-measured after today's rules. Now
  they have: 67 and 128 of 189 mistakes caught, 95 of 97 harmless changes left alone, the same as before. One of the
  539 cases changed, and it is meant to: "the whole dance 0.30 s behind the music" used to pass, because the old rule
  took a dancer's usual gap off first. With decision B23 it is late on every move. The results from before are kept in
  `out/stress_backup_1211/`.
- *A test that had gone stale.* `tests/test_pairing.py` held the claim that the trial pairing from lesson 9 leaves
  learners 1, 2 and 4 unchanged. Since this afternoon's rule (a pose passed without stopping, with a limb out of
  place, is missing) learner 1 is meant to differ, so the test now covers learners 2 and 4. It had been failing since
  the afternoon without anyone seeing it, because the whole test suite was not run again then. It is now: 102 pass
  here, and in the public copy 77 run and 25 are skipped for want of the learners' data.
- *What the public copy gives away.* A lesson and this journal described learners (who looked larger in the frame,
  who stood closer, "he" and "she"). Those lines are reworded. `tools/make_public_copy.py` now writes the dance's
  description without the notes on learners before it copies anything else, turns links to files that are not
  published into plain words, and ends with a check: no video or sound, no learner tracks or notes, no user folder
  name, only your own four tracks. If the check fails it prints "DO NOT PUBLISH THIS FOLDER" and stops.

- *A last read of the finished folder, by a fresh helper.* It found one word: a test's description said "his" of
  learner 2. Reworded, and the copy script now refuses a folder in which a coded learner is called he or she. It also
  found instructions that would fail for a stranger. `tools/report_figures.py` stopped for want of the learners'
  tracks: it now keeps their stored counts and says so. The README said which grader each script uses, wrongly for
  two of them. The practice scripts of lessons 2 and 4 need a learner's track: the public copy says so at the top of
  the lesson list, and the page about blind judging says that it needs the videos.
- *The README's commands, tried in a scratch copy of the public folder.* The demo, the planted cases for all three
  graders (67, 128 and 185 of 189, as the README says), both figure scripts (the redrawn numbers and pictures are
  the stored ones, byte for byte), the tests, and nine of the eleven practice scripts all run there.
- *The five references.* Each was looked up again tonight: four on Crossref or arXiv, the 1970 paper on PubMed.
  Authors, title, journal, volume, pages and year agree with the report's list.

**What a reader of the public copy can still see about your friends.** Codes only (L1 to L5), the label each grader
gave each of their moves, and your verdicts on L4 and L5 move by move (Fig. 4). No video, no keypoints, no names.

**Not checked.** The two pages were tested by a helper in a browser without a person clicking; nobody has yet
double-clicked the feedback page in everyday Chrome. A video with a changing frame rate, slow-motion video, and a
second dance are untested.

**Published.** At 7:06 pm the copy went to GitHub as a new public repository:
https://github.com/gauthamrathnam/dance-feedback. It holds one commit, shown there as made by you and Claude together.
The folder `dance-feedback-github` on the laptop is linked to it. The project folder itself is linked to nothing and
stays private. `report/github_link.txt` holds the link for the submission.

**To change something after publishing.** Change it in the project folder as usual. The copy is then made again from
scratch, checked, laid over the linked folder and pushed. Nothing is edited by hand in the linked folder, so the check
cannot be skipped.

**Videos added, same evening.** You said that everyone in the videos agreed to be seen and shared. The nine videos are now in the
public copy under `data/videos/`, with the side-by-side clips from the blind judging, and the README and the report say so.
The learners' keypoint tracks are still left out; they can be recomputed from the videos.

**One grader is delivered, night of 11 December.** You said the hand-in should deliver the one-limb grader only, with the
original as where it started, and that the every-limb grader's code should not be in the repository. Removed:
`dancefb/corridor.py`, `dancefb/pairing.py` (the second way of pairing, which only that grader and one experiment used),
their tests, the design note in `docs/specs/`, and the try-it scripts of lessons 8 to 10. Lessons 8 to 10 stay as a
record, each with a note at the top. `run.grader` now knows `onelimb`, `living` and `base`. The original grader's code
stays because the one-limb grader runs it and adds its checks on top. The beat tests moved to `tests/test_tempo.py`, and
the stored figures of the planted cases were redrawn with two graders. The 80 remaining tests pass; the 22 that went were
the removed grader's own. The report's Contributions now say "a one-limb grader, built on the original grader". The
every-limb grader's numbers in the report and the README (185 of 189 planted mistakes; 8 to 14 of 16 moves called wrong
for every real learner) can no longer be re-run from the public copy. The code is still in this project's history.

**Your edits on GitHub, same night.** At 9:44 pm you changed three lines of the README on GitHub itself. Those changes
existed only on GitHub, and laying a fresh copy over the linked folder would have wiped them, so they were copied into
this project's README first. After any edit made on GitHub: tell Claude, or make the same edit here.
