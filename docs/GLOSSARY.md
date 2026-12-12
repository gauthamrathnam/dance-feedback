# Glossary

Terms as they are used in this project. Dance terms first, then measuring terms, then programming terms.

## The dance

**Reference.** The choreographer's own video of the dance. The source of truth.

**Learner.** Someone dancing the same choreography, to be graded against the reference. Dance 1 has five: L1 to L5.

**Move.** The unit of feedback: going from one position to the next. Dance 1 has 16.

**Pose.** The position at the end of a move. With the starting pose, 16 moves have 17 poses.

**Mark.** A time in the reference video where the choreographer says a move ends. Kept in a marks file (`marks_16.txt`).

**Stop.** A moment the body nearly stands still, found by the tool from the speed of the joints. Usually a pose.

**Pass-through.** A moment the learner comes to a pose and leaves again without stopping. Found as a dip in "how far is she from this pose", frame by frame. (Lesson 9.)

**Pairing.** Deciding which moment of the learner's video goes with each of the reference's poses. Everything else is judged from it.

**Not filmed.** The label of a move that falls after the end, or before the start, of the learner's video. It is not judged.

**Extra stop.** A stop the learner makes that is not one of the dance's poses. The tool reports it as a move that is not in the dance. If it falls in the middle of a move, the tool also asks whether she was on that move's path there (a pause) or not (a limb off its path). (Lesson 10.)

**Hold.** The time the tool finally uses for a pose: the mark, moved to a stop if one is within 0.15 s.

**Label.** The tool's verdict on a move: *correct*, *late*, *early*, *wrong* or *missing*. A move the learner adds that is not in the reference is labelled *wrong*.

**Lag.** How far a learner usually runs behind (+) or ahead of (−) the music over the whole dance.

**Mirror image.** A learner who uses the left arm where the reference uses the right, as when copying a teacher who faces you.

## Measuring

**Keypoint.** One of 17 points on the body that the pose model reports for each frame, with x, y and a confidence.

**Confidence.** How sure the pose model is about a keypoint, 0 to 1. Under 0.5 the tool treats the point as not seen.

**Track.** One video reduced to numbers: keypoints, frame times, soundtrack, picture size. Saved once so that grading never opens the video.

**Torso length.** Distance from the middle of the hips to the middle of the shoulders. The tool's ruler: all distances are in torso lengths.

**Limb direction.** Where one limb segment (upper arm, forearm, thigh or shin) points. Poses are compared through these, so arm and leg length do not matter.

**Pose difference.** The original grader's single number for how far a learner's pose is from the reference's, in degrees, averaged over limbs and joints.

**Tolerance.** How far off something may be and still count as right. For example 35° for position and 0.15 s for arrival in the original grader.

**Fitted.** A tolerance chosen by trying values until the results looked right on the data at hand. It may not hold on other data.

**Derived.** A tolerance worked out from something measurable, such as the song's tempo or the difference between two takes of the reference. It carries over to a new dance without re-tuning.

**Foreshortening.** A limb pointing towards or away from the camera looks short in the picture, and its direction becomes unreliable. The main limit of working from one flat video.

**Music offset.** How many seconds later the song is in the learner's video than in the reference. Found from the soundtracks, and used to put both videos on one clock.

**Beat.** One pulse of the music. Dance 1's song is 133 beats a minute, so a beat is 0.451 s. Measured from the sound by `tools/tempo.py`.

**Corridor.** The idea behind the every-limb grader, tried and dropped (its code was removed): for each limb, the path it should take through a move with a margin either side. A limb is right if it stays inside its corridor. (Lessons 8 to 10. Not the default yet.)

## Testing

**Planted mistake.** A fake learner made by spoiling the reference in one known way, so the right answer is known without a human judge.

**Harmless change.** A fake learner changed in a way that is not a mistake (smaller, longer arms, mirror image). The grader must not flag it.

**Scorecard.** The count of planted mistakes caught and harmless changes left alone, by family.

**Ground truth.** The answer taken to be right. Here: the choreographer's judgment.

**Blind.** Judged without seeing the tool's answer.

**Anchoring.** The pull that a shown answer has on your own judgment. The reason judgments must be blind.

**Agreement.** How often the tool and the choreographer give the same answer. See lesson 7 for the three ways it is counted.

**Kappa.** Agreement with the part that luck alone would produce removed. 0 is guessing, 1 is perfect.

**Held out.** Data kept away from development and used only to check the result. A dance the grader was not tuned on.

**Base (baseline).** The grader exactly as handed over, kept frozen in `baseline/`.

**Living code.** The copy in `dancefb/` that changes.

**Golden file.** A saved result that later runs must reproduce exactly.

**Regression.** Something that used to work and no longer does. Regression tests are there to catch that.

**Like for like.** Comparing two versions on the same measuring stick, counted the same way. A number from before a change to the stick cannot be set beside one from after it.

**Strict count.** The planted-mistake score when reporting "a move that is not in the dance" does not count as catching a limb that swings out of line and back. The move itself must be called wrong. (`tools/stress_test.py --strict`, decision B10.)

**Independent review.** Having someone who did not write the code, and was not told what it is supposed to prove, try to break it. (Lesson 10.)

**Breaking a rule on purpose.** Deleting one rule from the code and running the tests. If they all still pass, no test was protecting that rule.

## Programming

**Repository (repo).** A folder whose history is kept by git.

**Commit.** One saved snapshot of the repository, with a message.

**Tag.** A permanent name for one commit. `base-v0` is the frozen starting point.

**Virtual environment (`.venv`).** A private copy of Python and the libraries this project needs, kept inside the project folder so nothing else on the laptop is affected.

**Module.** One `.py` file. **Package.** A folder of modules, such as `dancefb`.

**Function.** A named piece of code that takes inputs and gives back a result.

**Array.** A block of numbers (from the NumPy library). **Shape.** Its size in each direction, for example `(245, 17, 3)`.

**Test.** A small program that checks one fact and passes or fails. Run with `pytest`.
