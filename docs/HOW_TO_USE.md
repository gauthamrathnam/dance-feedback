# How to use: grade your own dance videos

You have a video of the choreographer (the **reference**) and one or more videos of people learning
the dance (the **trainees**). These steps give each trainee a short text file saying which moves were
correct, late, early, wrong or missing.

You need a Windows computer. Every command below is typed into **PowerShell**, from the project
folder (the folder that holds `README.md`).

---

## 1. Set up (once)

1. Install Python 3.12 or 3.13 from python.org. Tick "Add python.exe to PATH" during the install.
2. Open PowerShell in the project folder and make a private Python environment for the project:

```powershell
cd C:\path\to\dance-feedback
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

3. The step that finds the body in each video also needs three large packages (about 1 GB in all):

```powershell
.venv\Scripts\python.exe -m pip install torch transformers pillow
```

   If you already have these in another Python environment, you can skip this and point the tools at
   that Python instead, with `--pose-python C:\path\to\other\python.exe` (see step 4).

The first time the body finder runs it downloads its two models (about 520 MB). After that it works offline.

## 2. Film the videos

The tools only work if:

- **one dancer** is in the video (nobody walking through the background),
- the phone **does not move** (lean it on something or use a stand),
- the dancer **faces the phone**, and their whole body is in the picture,
- the **same song is playing and can be heard** in every video. The music is how the tools line the
  videos up, so do not mute it and do not use a different version of the song,
- each video has a **different file name**.

Everything is judged from the flat picture (2D): a move made towards or away from the phone is hard to judge.

## 3. Make the folders

Make one folder per dance, anywhere you like, with two folders inside it:

```
my_dance\
  reference\   put exactly ONE video here: the choreographer
  trainee\     put every learner's video here (as many as you like)
```

```powershell
mkdir C:\path\to\my_dance\reference
mkdir C:\path\to\my_dance\trainee
```

Copy the videos in (`.mov` or `.mp4`, straight from the phone is fine).

The tools will add:

```
my_dance\
  work\        working files (body positions, sound, a small copy of the video). Safe to delete; it is remade.
  marks.txt    where each move of the reference starts and ends
  feedback\    one text file per trainee, plus summary.txt
```

## 4. Prepare the reference and mark its moves

```powershell
.venv\Scripts\python.exe tools\make_reference.py C:\path\to\my_dance
```

If torch is in another Python environment, add `--pose-python`:

```powershell
.venv\Scripts\python.exe tools\make_reference.py C:\path\to\my_dance --pose-python C:\path\to\other\python.exe
```

(Instead of typing `--pose-python` every time, you can set it once per PowerShell window:
`$env:DANCEFB_POSE_PYTHON = "C:\path\to\other\python.exe"`.)

This takes **3 to 6 minutes** the first time (finding the body in every frame), and a few seconds after
that. It then opens a page in your web browser (Chrome or Edge). The page runs on your own computer
only; nothing is uploaded.

### The marks page

A **move** is one step of the dance, from one pose to the next. A **mark** is the moment one move ends
and the next one begins: the moment the dancer *arrives* in a pose. If the dance has 16 moves there
are 17 marks: where the dance starts, then where each move ends. The end of one move is always the
start of the next.

The page has the video on the left (it stays in view while you scroll) and, on the right:

- a **plot** of how fast the dancer moves. Each dip is a moment of stillness. The shaded blue blocks
  are the moves, numbered; the blue lines between them are the marks; the faint dashed lines are the
  places the tool found the dancer stopping; the red line is where the video is.
- the buttons **A move starts here (S)** and **A move ends here (E)**,
- a **table of the moves**, one row per move, with its start, end and length.

The tool makes a first guess at the marks from the places where the dancer stops for a moment. A
quick move that flows into the next one without a stop can be missed, so two moves become one.
Check every move:

- **Watch one move:** press **Play** in its row. The video plays just that move and stops on its end
  pose. Use **Speed** (1x, 0.5x, 0.25x) to watch slowly, and **◀ frame / frame ▶** (or the left/right
  arrow keys) to step one frame at a time. The space bar plays and pauses.
- **Move the video:** click or drag anywhere on the plot.
- **Move a mark:** drag its blue line on the plot; the video shows the frame you are on. Or type a
  new time into the table (changing the end of move 3 also changes the start of move 4), or press
  **now** next to a time to set it to the frame on screen. For fine changes, click a mark to select it
  and press **Shift + left/right arrow** (or **◀ mark / mark ▶**) to move it one frame.
- **Split a move in two:** put the video on the moment the dancer arrives in the missing pose and
  press **S** or **E** (or the buttons). The new mark splits the move it falls in. Pressing **S** before
  the first mark makes the dance start there; pressing **E** after the last mark makes the dance end there.
- **Join two moves:** press **Join with next** in a row, or select a mark and press **Delete this mark**
  (or the Delete key). The first and last marks cannot be deleted, only moved.
- **Start again:** **Reset to automatic stops** puts back the tool's own guess.
- **Save:** press **Save**. The page says "Saved N moves to marks.txt", or what is wrong. Until you
  save, it shows "unsaved changes".

When you are done, close the page and press **Ctrl+C** in PowerShell to stop the tool.

You can run `make_reference.py` again at any time to reopen the page; it keeps your saved marks.
(You can also edit `marks.txt` by hand: one line per move, like `3. 1.14-1.62 s`, each move starting
where the one before ends.)

## 5. Grade the trainees

```powershell
.venv\Scripts\python.exe tools\grade_folder.py C:\path\to\my_dance
```

(add `--pose-python C:\path\to\other\python.exe` here too if you used it in step 4).

Each new trainee video takes **3 to 6 minutes** the first time (finding the body), then a few seconds.
A video that was already done is not redone, so adding one more trainee later only costs that one video.

## 6. Read the feedback

- `my_dance\feedback\<video name>.txt`: the feedback for one trainee. It counts the moves that were
  correct, late, early, wrong and missing, and the extra stops (a stop the trainee made that is not
  in the reference; it is counted only as "extra", the same in the text file, summary.txt and the page), says whether the trainee was ahead of or behind the music
  overall, and lists each move to fix with its time in the trainee's video and what is wrong (for
  example which arm or leg).
- `my_dance\feedback\summary.txt`: one line per trainee with the counts. A video that could not be
  graded is listed there with the reason, and the others are still graded.

The same text is printed in PowerShell as it goes.

### The feedback page

When grading is done, a page opens in your browser: `my_dance\feedback\page\index.html`. You can
open it again later by double-clicking that file; it needs no internet and no running tool.
(Add `--no-browser` to the grading command if you do not want it to open by itself.)

- Pick a trainee from the menu at the top.
- The video shows the reference on the left and the trainee on the right, lined up by the music. If
  the trainee danced it as a mirror image (for example the video was filmed with the other camera), the trainee's half
  is flipped so both move the same way, and the trainee's name says "(mirrored)".
- The list on the right has every move with a coloured label (correct, late, early, wrong, missing,
  extra) and what is wrong. At the top are the trainee's counts.
- Click a move to watch it. **Play move, then freeze** plays just that move and stops when both
  dancers have finished it, so a late move is seen to the end. **Play on from move** keeps playing.
  For a missing move, the reference's move is played.
- **Play** plays the whole clip (it starts a second before the dance and ends a second after),
  **Replay move** plays the last move again, and **1×, 0.5×, 0.25×** set the speed.

The page and its videos are in `my_dance\feedback\page\`. To share it, copy that whole folder.

By default the tool uses the "one-limb" grader. To use the original grader instead, add `--grader living`.

## How long it takes

| Step | Time |
|---|---|
| Set-up | 10 to 20 minutes, once |
| Finding the body in a video | 3 to 6 minutes per video, once per video |
| Marking the moves | 5 to 15 minutes for a short dance |
| Grading, once the body is found | a few seconds per video, plus about 10 seconds to make its side-by-side video |

## If something goes wrong

- **"cannot run the pose finder (it needs torch, transformers and pillow)"**: install them (step 1.3),
  or point at a Python that has them with `--pose-python`.
- **"must hold exactly one video"**: the `reference` folder must hold one video and nothing else that ends in `.mov` or `.mp4`.
- **"The reference is not ready yet"**: run `make_reference.py` before `grade_folder.py`.
- **"no reliable match between the two soundtracks"** in a feedback file: the music could not be
  heard well enough in one of the videos, so the videos were lined up by movement instead. Timing
  feedback is less trustworthy; film again with the song clearly audible.
- **"has the same name as reference\..."** (or as another trainee video): the tools keep their working
  files by video name, so two videos with the same name (even with different endings, like `.mov` and
  `.mp4`) would get mixed up. Rename one of them and run again.
- **"port 8800 is taken"**: the tool tries the next port by itself. To choose one, add `--port 8900`.
- To start a dance over, delete its `work` folder and `marks.txt`.
