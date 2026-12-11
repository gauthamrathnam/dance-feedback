# How to do the blind judging

> **In the public copy.** The judging page plays the learners' videos, which are not published, so the commands below cannot be run here. The page and its small server are in `tools/labeling/`.

You watch each learner beside your reference and say what *you* see, move by move, without seeing anything the tool said. These judgments are the ground truth every grader is measured against ([lesson 7](lessons/07-blind-judgments-and-agreement.md)).

**Before you start: do not open anything in `out/`, and do not run `run_dance.py`, until you have finished.** Those show the tool's answers. The judging page itself shows none.

## Start

From the project folder:

```powershell
.venv\Scripts\python.exe tools\labeling\label_server.py dance1
```

It prints an address such as `http://127.0.0.1:8766`. Open that address in Edge or Chrome. Leave the PowerShell window open while you judge. Close it (or press Ctrl+C in it) when you are done.

Nothing leaves your laptop: the page talks only to that small program, which reads the clips and writes one file.

## What you see

Your reference on the left, one learner on the right, playing on one clock lined up by the music, with the reference's sound. A bar on top says which move is playing. The clip of the current move loops.

Learner 2 filmed with the rear camera and is shown flipped left to right so that both videos face the same way, as the tool does.

## What you answer, for each of the 16 moves

| Question | Buttons | Keys |
|---|---|---|
| Position | Right / Wrong / Did not do it | `1` `2` `3` |
| Timing (not asked if they did not do it) | On time / Late / Early | `4` `5` `6` |

Optional, when useful:

- **Which body part** was wrong. Use the *learner's own* left and right.
- **A note**, one line.
- **"Added an extra move right after this one"**, if the learner did something that is not in the dance.
- **Not sure** (`U`). Use it freely. An honest "not sure" is worth more than a guess, and those moves can be left out of the scoring.

And once per learner, at the top: are they dancing as your **mirror image**, or with the **same** arms and legs as you? Judge from the video as shown.

Other keys: `Space` play or pause, `↑` `↓` previous or next move, `←` `→` one frame back or forward, `S` change speed (1×, 0.5×, 0.25×), `Enter` go to the next unanswered move.

After you answer position and timing the page moves on to the next move by itself. After "Wrong" it waits, so you can pick body parts. Press `Enter` to go on.

## Things to know

- **Every click is saved at once** to `data/labels/dance1_blind.json`. A small "Saved" marker is always visible. You can stop at any time and continue later: the page reopens where you left off.
- **79 moves, not 80.** Learner 2's video ends before move 16, so there is nothing to judge there and the page says so.
- **Judge the move, not the dancer.** Each move on its own: was the position right, was it on time. Do not let a bad move 3 colour move 4.
- **Use your own standard.** There is no right strictness. If you would let it pass in class, it is right. The tool is supposed to learn your standard, not the other way round.
- **Do one learner in a sitting** if you can, so your standard does not drift within a learner.

## Afterwards

See how any grader compares with you:

```powershell
.venv\Scripts\python.exe tools\score_labels.py dance1 --grader base
```

```powershell
.venv\Scripts\python.exe tools\score_labels.py dance1 --grader corridor
```

## If the clips need to be made again

Only needed if the marks or the videos change. Takes about a minute.

```powershell
.venv\Scripts\python.exe tools\labeling\render_blind.py dance1
```
