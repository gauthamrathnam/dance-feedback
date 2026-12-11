# Lesson 12: Grading your own videos

**In one sentence.** Two tools turn everything in lessons 1 to 11 into something anyone can use on their own dance: `make_reference.py` prepares the choreographer's video once and opens a page for checking its moves, and `grade_folder.py` grades every learner against it and writes a side-by-side page to watch the feedback.

## Why it matters for a dance

Until now the tool only knew one dance, yours, and it was run by someone who knew the code. To be useful it has to work on a dance it has never seen, for someone who has never opened a Python file.

The work splits in two, because the people and the timing are different:

- **The choreographer prepares the reference once.** The tool finds the body in your video, guesses where each move ends, and you correct it. This is the only step that needs your eye.
- **Then any number of learners are graded.** Each new learner's video is dropped in a folder and graded against the same reference and the same marks. Nobody has to decide anything again.

The step-by-step directions for a user are in [docs/HOW_TO_USE.md](../HOW_TO_USE.md). This lesson is about what happens inside.

## The dance folder

A dance lives in one folder, anywhere on the computer. You make two folders inside it:

```
C:\path\to\my_dance\
  reference\   exactly one video: the choreographer
  trainee\     any number of videos: the learners
```

The tools add three things:

```
  work\        working files: body positions, tracks, a small copy of the reference video
  marks.txt    where each move of the reference starts and ends
  feedback\    one text file per learner, summary.txt, and page\ with the side-by-side page
```

`marks.txt` is the same kind of file as your `marks_16.txt` from lesson 3, one line per move:

```
1. 0.26-0.71 s
2. 0.71-1.14 s
...
16. 7.45-8.12 s
```

A video counts if its name ends in `.mov` or `.mp4`. If `reference\` holds no video or two, the tool stops and says so. It does not guess which one you meant.

## Inside make_reference.py

```powershell
.venv\Scripts\python.exe tools\make_reference.py C:\path\to\my_dance
```

It does five things, and each one is something you already know:

1. **Find the body in every frame** (lesson 1). It runs the same pose finder as always, `pose_test.py`, as a separate program, and prints its progress. This is the slow step: 3 to 6 minutes for a short video. The first time ever, it also downloads the pose models (about 520 MB). The pose finder needs the large packages torch and transformers. If the project's own Python does not have them, `--pose-python` points at one that does.
2. **Build the track** (lesson 1): the keypoints, the time of every frame, and the soundtrack, saved in one file in `work\`. If the video has no sound, it warns you: without the song the music cannot be lined up.
3. **Write a first `marks.txt` from the stops** (lesson 3), but only if there is no `marks.txt` yet. The first mark is where the body first starts moving, and every later mark is a stop the tool found. Move 1 runs from the first mark to the second, move 2 from the second to the third, and so on.
4. **Make a web copy of the video** in `work\`: smaller (640 pixels high), in a format called H.264 that Chrome and Edge can always play. Phone `.mov` files are often in a newer format (HEVC) that a browser may refuse.
5. **Start a local page** for checking and fixing the marks, and open it in the browser. It keeps running until you press Ctrl+C.

## Why the automatic marks need a person

On your reference, step 3 finds **15 moves**. You count 16.

| | Automatic | Yours |
|---|---|---|
| Start of the dance | 0.30 s | 0.26 s |
| Move 4 | 1.67 to 2.47 s | 1.62 to 2.11 s |
| Move 5 | (part of move 4) | 2.11 to 2.47 s |
| End of the dance | 8.00 s | 8.12 s |

It missed your boundary at **2.11 s**. That is the same place lesson 3 found: you pass through the end pose of move 4 and go straight into the hand to the head, without a pause. No pause, no dip in the speed, no stop. So moves 4 and 5 came out as one move.

Every other boundary is within about 0.1 s of yours. That is good, and it is not good enough: a merged move means a learner who skips the hand to the head is never told. **Only you know how many moves the dance has.** The page exists so that the person who knows decides.

## What "a local page" means

The marks page looks like a website, but nothing about it is on the internet.

- A **web server** is a program that waits for a browser to ask for something and answers. Here, the server is a small part of `make_reference.py` itself (the code is in `dancefb/marks_server.py`). It uses `http.server`, which comes with Python.
- **127.0.0.1**, also called **localhost**, is the address every computer uses for itself. A server that listens on 127.0.0.1 can only be reached from the same computer. Other computers, even on the same Wi-Fi, cannot reach it.
- A **port** is a numbered door on that address, so several servers can run side by side. This one uses door **8800**: the page is at `http://127.0.0.1:8800/`. If 8800 is taken, the tool tries 8801, then 8802, up to 20 doors. `--port` picks another number.

So the video and the marks go from your disk, through a program on your computer, to a browser on your computer, and stop there. The page loads nothing from the internet. The only download in the whole tool is the pose models, the first time, and that brings files in; it sends nothing out.

### How the page and Python talk

The page and the Python program are two separate programs. They talk in short messages over that door:

- The page asks for **the page itself**, then for **the video** (in pieces, so you can jump around in it without waiting for the whole file).
- The page asks for **the marks**. Python answers with everything the page draws: the moves in `marks.txt`, the automatic moves, the stops, the time of every frame, and the body's speed in every frame. The answer is in **JSON**, a plain-text way of writing lists and numbers that both Python and a browser can read.
- When you press **Save**, the page sends the moves back as a JSON list of pairs, `[[0.26, 0.71], [0.71, 1.14], ...]`.

**Python checks the moves before it saves them, and refuses bad ones.** The page has its own checks too, but the page is only a helper: what reaches `marks.txt` is decided in Python, in `check_marks()` in `dancefb/folder.py`. The rules:

1. There must be at least one move.
2. Each move must be two numbers, a start and an end, in seconds. (Text, or a yes/no, is not a time.)
3. Each move must end after it starts.
4. No move may start before 0 s or end after the last frame of the video.
5. Each move must start exactly where the one before it ends. No overlap, and no gap.

Times are rounded to 0.01 s before saving. If any rule is broken, nothing is written: `marks.txt` stays as it was, and the page shows the reason in red, for example "There is a gap between move 1 (ends 0.71 s) and move 2 (starts 0.80 s)." If the page sends something that is not JSON at all, or far too much of it, that is refused too.

One more check comes before all of these: Python only accepts a save that comes from the marks page itself. Your browser may have other websites open in other tabs, and a website can try to send messages to an address on your own computer. A save that does not come from the page at `127.0.0.1` (or `localhost`) on the right port is refused with "Only the marks page on this computer can save marks."

Why no gaps? Because `marks.txt` is read as a list of boundaries (lesson 3). Seventeen numbers make sixteen moves. A gap would need an extra number that belongs to no move, and the grader has nowhere to put it.

## Working the marks page

The video is on the left. On the right are a plot of the body's speed (the dips are stillness), the moves shaded in blue and numbered, the marks as blue lines, the detected stops as faint dashed lines, the playhead as a red line, and under it a table with one row per move.

What each control really does:

- **Click or drag on the plot** (not on a line): the video jumps there and pauses.
- **Drag a blue line:** that mark moves, one frame at a time, and the video shows the frame under it. A mark cannot be dragged past the marks beside it.
- **Type a time** in the table: the mark goes to the nearest frame. The end of move 3 and the start of move 4 are the same mark, so changing one changes both. A time past a neighbouring mark is refused with a message. **now** next to a time sets it to the frame on screen.
- **S** or **E** (or the two buttons): add a mark at the frame on screen. Inside the dance, both do the same thing: they split the move the frame falls in. They differ only at the ends. Before the first mark, S makes the dance start there (E is refused). After the last mark, E makes the last move end there (S is refused). A mark where there already is one is refused.
- **Left and right arrow keys** (or **◀ frame / frame ▶**): one frame back or forward. **Shift + arrow** (or **◀ mark / mark ▶**): move the selected mark one frame. Click a line first to select it; it turns orange. The **space bar** plays and pauses. The keys do nothing while you are typing in a box.
- **Play** in a row: plays just that move and freezes on its end pose. **Speed** slows it to 0.5x or 0.25x.
- **Join with next** (on the last row, **Join with previous**): removes the mark between two moves, so they become one. **Delete this mark** or the Delete key does the same for the selected mark. The first and last marks cannot be deleted, only moved.
- **Reset to automatic stops:** asks first, then puts back the tool's own guess. Nothing is saved until you press Save.
- **Save:** sends the moves to Python. If Python accepts them, the page says "Saved N moves to marks.txt" and shows the times as Python rounded them. Until then it shows "unsaved changes", and the browser warns you if you try to close the page.

On your reference, the fix is one key press: put the video on 2.11 s and press E. Move 4 becomes moves 4 and 5.

Running `make_reference.py` again later reopens the page with your saved marks. It never overwrites a `marks.txt` that is already there.

## Inside grade_folder.py

```powershell
.venv\Scripts\python.exe tools\grade_folder.py C:\path\to\my_dance
```

First it checks that the reference is ready: its track is in `work\` and `marks.txt` exists. If not, it tells you to run `make_reference.py` first. It also checks names. If another video in the folder has the same name with a different ending (`take1.mov` and `take1.mp4`), or the same name as the reference, the video is not graded, and the summary says to rename one. Their files in `work\` would have the same names, so one would be graded with the other's body (see "Cached" below).

Then, for every video in `trainee\`:

1. **Find the body and build the track**, exactly as for the reference (and skipped if already done).
2. **Grade** with the one-limb grader from lesson 11: the original grader, plus "is any single limb far off at the pose?". `--grader living` uses the original alone. The tool does not know which camera each video was filmed with, so it grades both ways round, as the same image and as a mirror image, and keeps the one that fits better (lesson 7 explains why this matters).
3. **Write `feedback\<video name>.txt`**: a short header, then the same feedback text as the other tools: the counts (a stop the learner added that is not in your dance is counted as "extra", as on the page), the overall timing against the music, and each move to fix. The header says which grader was used, whether the music could be matched, whether the learner danced it as a mirror image, and whether any of your marks is not at a real stop (on your dance: 2.11 s, lesson 3).
4. **Add one line to `summary.txt`** with the counts.
5. **Make the side-by-side video** for the page.

**One failure does not stop the others.** If a video cannot be graded (for example the pose finder fails on it, or the file cannot be read), the error is printed, `summary.txt` gets a line saying `NOT GRADED` and why, and the next video is graded. If the grading works but the side-by-side video fails, the text file is still written, and the page names that learner at the bottom as missing. Only Ctrl+C stops the whole run.

## The side-by-side video

For each learner the tool writes one video, `feedback\page\sbs\<name>.mp4`: your reference on the left, the learner on the right, at the same moment in the song.

**Lined up by the music.** Lesson 4: the tool compares the two soundtracks and finds how many seconds later the song is in the learner's video, the **music offset**. For learner 1 it is 1.45 s. So the side-by-side video puts your frame at 2.00 s next to learner 1's frame at 3.45 s, and so on for every frame. If the two soundtracks do not match well enough, the offset the grader used instead (found from the movement) is used, and the page says "No music match: lined up by movement, so timing is less sure." The sound in the side-by-side video is your reference's soundtrack.

**One second either side.** The clip starts 1 second before your first move starts and ends 1 second after the later of your last move's end and the learner's last move or stop. So a learner who finishes late is seen to the end.

**When one video runs out.** The two videos rarely start and stop at the same moment in the song. If the learner pressed record later than you, there is a moment at the start of the clip where only your video has frames. The tool does not leave a black hole there: the video that has no frame for that moment **holds a frame**. Before it starts, it shows its first frame; after it ends, it shows its last frame. The clip never starts before both videos have started, and never runs past the moment where both have ended.

**The mirror flip.** If the grader decided the learner danced as your mirror image (for example, filmed with the other camera, or copying you as if in a mirror), the learner's half is flipped left to right. Then both dancers raise "the same" arm on screen, and you can compare them by eye. The page then says "(mirrored)" next to the learner's name.

### Why the page's data is a .js file

The page itself, `feedback\page\index.html`, is a fixed file: the same for every dance, copied from `tools/feedback_page/index.html`. Everything that changes (each learner's moves, labels, reasons, offset, and which video to play) is written by `dancefb/feedback_page.py` into `feedback\page\data.js`, as one line of JavaScript: `window.DATA = {...};`.

Why not a plain data file? When you double-click an HTML file, the browser opens it straight from the disk, with no server. For safety, a browser does not let such a page read other files with the usual "fetch this file" command. But it does still run a script file named in the page, `<script src="data.js">`, and play videos next to it. Writing the data *as a script* is the trick that lets the page open by double-click: no server, no running tool, no internet. To share the page, copy the whole `feedback\page\` folder.

All times inside the page are times in your reference. A learner's time is turned into reference time by taking off the music offset: learner 1's pose at 3.45 s in their video is shown at 2.00 s. The page adds the offset back when it prints the trainee's own time next to each move, so both times are there.

## Cached: done once, kept

**Cached** means "worked out once, kept, and reused instead of worked out again". Finding the body takes 3 to 6 minutes per video (about 0.7 s per frame, lesson 1). Grading takes a fraction of a second. So the slow part is done once per video and kept in `work\`:

| File in work\ | What it is | Made again when |
|---|---|---|
| `<video>_keypoints.npy` | where the 17 body points are, every frame | never, as long as the file is there |
| `<video>.npz` | the track | the keypoints file is newer than it |
| `<video>_web.mp4` | the web copy of the reference | the video is newer than it |
| `<video>_overlay.jpg` and `.mp4` | the pose finder's own pictures of what it found | (not used by the tools; moved here to keep the video folders tidy) |

Adding one more learner later costs only that learner's 3 to 6 minutes. Everything else is reused.

**When to delete it.** The keypoints are found by the video's *file name* only. If you replace a video with a different one **under the same name**, the old keypoints are reused, and the grade is of the old video. In that case delete that video's files from `work\` (or the whole `work\` folder: it is all remade). The same reason is why `grade_folder.py` refuses two videos whose names differ only in the ending. If you change the reference video, also delete `marks.txt`, because it holds the old video's times. To start a dance over completely, delete `work\` and `marks.txt`.

The side-by-side videos and the page are not cached: they are made again on every grading run.

## What this does not do

- **One dancer per video.** The pose finder looks for one body. A second person in the picture, even walking through the back, can confuse it.
- **A still phone.** The tool measures movement in the picture. If the phone moves, the dancer seems to move.
- **The song must be audible in both videos.** It is how the videos are lined up. Without it the tool falls back to lining up by movement, and the timing feedback is less trustworthy. The feedback file says so.
- **2D only** (lesson 2). A move towards or away from the phone is hard to judge.
- **The automatic marks need checking.** They missed one boundary in 16 on your dance. On a dance with more flowing moves they will miss more.
- **Only tested on this project's own videos:** your reference and the takes of dance 1. A new dance, a new room or a new phone may find problems nobody has seen yet.
- **The pages were tested in Chromium-based browsers** (Chrome and Edge). Other browsers may work and have not been checked.
- **The directions are written for Windows.** The commands in HOW_TO_USE.md are for PowerShell.

## Where it is in the code

- [tools/make_reference.py](../../tools/make_reference.py) and [tools/grade_folder.py](../../tools/grade_folder.py): the two commands. Short, and they read top to bottom in the order of this lesson.
- [dancefb/folder.py](../../dancefb/folder.py): the shared steps. `reference_video()`, `keypoints_for()` and `track_for()` (the cache), `automatic_marks()`, `check_marks()`, `marks_text()`, `read_moves()`, `web_video()`.
- [dancefb/marks_server.py](../../dancefb/marks_server.py): the local server. `do_GET()` answers the page's questions, `do_POST()` receives the saved marks, `make_server()` finds a free port on 127.0.0.1.
- [tools/reference_page/index.html](../../tools/reference_page/index.html): the marks page. `addMark()`, `setMark()` and `removeMark()` are the editing rules on the page side.
- [dancefb/feedback_page.py](../../dancefb/feedback_page.py): `music_offset()`, `mirrored()`, `clip_range()` (one second either side), `Frames.at()` (holding a frame), `write_sbs()` (the side-by-side video), `write_page()` (data.js).
- [tools/feedback_page/index.html](../../tools/feedback_page/index.html): the feedback page.
- [tests/test_folder.py](../../tests/test_folder.py): the parts that need no video. That `marks.txt` is read back exactly as written, eleven kinds of bad marks that must be refused, the page's move list in reference time, the one-second margin, and the mirror flag.

## Try it

```powershell
.venv\Scripts\python.exe docs\lessons\try\lesson12.py
```

[The script](try/lesson12.py) needs no video and starts no server. It prints the automatic moves next to yours (the merged move 4 is easy to spot), then sends seven lists of moves through `check_marks()`, the same function the server calls when you press Save, and prints what Python would save or why it refuses. Add your own list to `TRIES` and run it again. Can you write one that the page would let you make but Python refuses?

## Check yourself

1. You film a learner, grade them, then notice the video was cut short and film the whole dance again. You save it under the same file name and grade again. What does the feedback describe, and what should you do?
2. The marks page is open and a friend on the same Wi-Fi types your computer's address and `:8800` into their browser. What happens, and why?
3. A learner pressed record 3 seconds after the song started; you pressed record before it. What does the left half of the side-by-side video show for the first moments of the clip, and what does the right half show?
4. The page already stops a mark from being dragged past its neighbour. Why does Python check the marks again before saving?

<details><summary>Answers</summary>

1. The first, cut-short video. Its keypoints are in `work\` under the file name, and the tool reuses them. Delete that video's files from `work\` (the `_keypoints.npy` and the `.npz`) and grade again.
2. Nothing: the page does not open for them. The server listens on 127.0.0.1, the address that only your own computer can use.
3. The left half shows your video. The right half holds the learner's first frame until their video reaches that moment in the song, then plays.
4. Because the page is not the only way something can reach the server, and the page can have mistakes. A typed time, an old copy of the page, or a bug in the page's own checks could send bad marks. The rule that matters, what may go into `marks.txt`, is kept in one place, in Python, where it is tested.

</details>

## Python in this lesson

- **Raising and catching an error with a message.** `check_marks()` does `raise ValueError("There is a gap ...")` the moment a rule is broken. The server does `try: ... except ValueError as e:` and sends `str(e)` to the page. The message is written for the person, so it can be shown as it is.
- **`try / except / else`.** In the try script, the `else:` part runs only if nothing went wrong in the `try:` part. It keeps "what to do when it worked" apart from "what might fail".
- **Your own kind of error.** `class FolderError(Exception)` in `folder.py` is a new kind of error for "something the user has to fix". The tools catch it and print just the message, without the long Python error listing.
- **JSON.** `json.dumps(moves)` turns a Python list into text; `json.loads(text)` turns it back. That text is what travels between the page and Python.
- **Checking a cache by date.** `saved.stat().st_mtime >= keypoints.stat().st_mtime` compares when two files were last changed. If the saved track is at least as new as the keypoints it was made from, it is reused.
- **A web server in a few lines.** A class based on `BaseHTTPRequestHandler` with a method `do_GET` (answer a question) and `do_POST` (receive something). Python's `http.server` does the rest.
