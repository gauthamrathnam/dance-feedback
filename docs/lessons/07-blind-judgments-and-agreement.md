# Lesson 7: Blind judgments and agreement

**In one sentence.** The only proof that a grader is right is that it agrees with you, and that only counts if you judged without seeing its answer.

## Why it matters for a dance

You set the rule yourself: the choreographer's eye is the ground truth. So "is the tool good?" means "does it say what you would say?" The planted mistakes of lesson 6 cannot answer that, because they have your body and your style.

There is a trap. On the old review page you saw the tool's label first and then clicked agree or disagree. Seeing an answer pulls your judgment towards it. This is called **anchoring**, and it happens to everyone. The old page collected 18 answers: 17 agree, 1 disagree. That looks like 94% agreement, but it cannot be trusted as a measure of the tool.

A **blind** judgment is one made without seeing the tool's answer. Those are the ones that count.

## How you judge

A local page shows your reference and one learner side by side, lined up by the music, with no labels, no colours and no skeleton. For each of the 16 moves you answer two things:

- **Position:** right, wrong, or did not do it.
- **Timing:** on time, late, or early.

and optionally which body part was wrong, whether an extra move was added after it, and "not sure" when you cannot tell. Five learners × 16 moves = 80 judgments. Every click is saved straight into `data/labels/dance1_blind.json`, so you can stop and continue later.

The page also asks one question per learner: is this learner dancing as your mirror image, or with the same arms and legs as you? For learner 3 the tool cannot tell (its two guesses scored 446 against 449, under 1% apart), so your answer settles it.

## How agreement is counted

Your two answers become one label the same way the tool makes its label: did not do it → *missing*; wrong position → *wrong*; right position → *late*, *early* or *correct*.

Then three numbers, from loosest to strictest. Take eight made-up moves:

| grader | you |
|---|---|
| correct | correct |
| correct | correct |
| late | late |
| late | correct |
| correct | wrong |
| wrong | wrong |
| early | late |
| missing | missing |

- **Same on fine / not fine: 6 of 8 = 75%.** Did you both say "fine" or both say "something is off"? Row 7 counts: you disagree on *what* is off, but agree that something is.
- **Same label: 5 of 8 = 62%.** The same one of the five labels.
- **Kappa: 0.50.** If most moves are correct, a grader that says "correct" every time gets a high same-label score while knowing nothing. **Kappa** removes the agreement that luck alone would give. 0 means no better than guessing, 1 means perfect.

And two that tell you what kind of errors it makes:

- **Of the moves you flagged, how many did the grader flag?** (4 of 5 here.) Low means it misses mistakes.
- **Of the moves the grader flagged, how many did you flag?** (4 of 5 here.) Low means it nags about things that are fine.

## The rule this makes possible

**No change to the grader is accepted because it "looks better".** It is accepted when it (a) does better on the planted cases, (b) agrees more with your blind judgments, and (c) does so on a dance it was *not* developed on. A dance kept aside for this is called **held out**. Tuning on a dance and then testing on the same dance is marking your own homework.

## Where it is in the code

- `tools/labeling/`: the page and the small local program that serves it and saves your answers
- [dancefb/score.py](../../dancefb/score.py): turns answers into labels and counts agreement
- [tools/score_labels.py](../../tools/score_labels.py): prints the comparison for any grader
- [tests/test_score.py](../../tests/test_score.py): checks the counting against the hand-worked example above

## Try it

The worked example:

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson07.py
```

Start judging (see [docs/LABELLING.md](../LABELLING.md) for the full steps):

```powershell
.venv\Scripts\python.exe tools\labeling\label_server.py dance1
```

Then, at any point, see how a grader compares with what you have judged so far:

```powershell
.venv\Scripts\python.exe tools\score_labels.py dance1 --grader base
```

## Check yourself

1. A dance has 16 moves and a learner gets 14 right. A "grader" that always says *correct* scores what on same-label? What is its kappa?
2. Why is "same on fine / not fine" worth reporting when it is the loosest number?
3. Why must you not look at the tool's feedback for a learner before judging that learner?

<details><summary>Answers</summary>

1. 14 of 16 = 88%, and kappa 0, because it never did better than its fixed guess.
2. For a learner the first question is "which moves do I need to fix?" Getting that right is most of the value, even when the tool says "late" and you would say "wrong".
3. You would be anchored, and the judgments could no longer measure the tool.

</details>

## Python in this lesson

- **A tuple.** `("late", "correct")` is a fixed pair. `for grader, choreographer in pairs:` unpacks each pair into two names.
- **Counting with a loop.** Start a counter at 0 and add 1 each time a condition holds. `sum(a == b for a, b in pairs)` does the same in one line.
- **`None`.** Python's word for "no value". A move you have not finished judging has the label `None` and is left out of the count.
