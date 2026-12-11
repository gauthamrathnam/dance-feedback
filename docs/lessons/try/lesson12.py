"""Lesson 12: the marks the page sends, and the checks Python makes before saving them.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson12.py

No video, no server, no browser: it calls the same functions the marks page's server calls.
Then add your own list to TRIES below and run it again.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare, folder
from dancefb.dances import load_dance

# 1. The automatic marks, made exactly as make_reference.py makes the first marks.txt
dance = load_dance("dance1")
track = dance.reference_track()
automatic = folder.automatic_marks(track)
yours = folder.read_moves(dance.marks_path())
print(f"Automatic: {len(automatic)} moves.  Yours: {len(yours)} moves.\n")
print("move   automatic       yours")
for n in range(max(len(automatic), len(yours))):
    a = f"{automatic[n][0]:.2f}-{automatic[n][1]:.2f}" if n < len(automatic) else ""
    b = f"{yours[n][0]:.2f}-{yours[n][1]:.2f}" if n < len(yours) else ""
    print(f"{n + 1:4}   {a:14}  {b}")

# 2. What the page sends when you press Save: a list of [start, end] pairs, as JSON text
END = float(track.times[-1])            # the last frame time: no move may end after it
print(f"\nThe video ends at {END:.2f} s. What the server says to each list the page could send:\n")
TRIES = [
    [[0.26, 0.71], [0.71, 1.14]],                 # fine
    [[0.261, 0.7149], [0.7149, 1.2]],             # fine, but rounded to 0.01 s
    [[0.26, 0.71], [0.80, 1.14]],                 # a gap between move 1 and move 2
    [[0.26, 0.71], [0.65, 1.14]],                 # move 2 starts before move 1 ends
    [[1.14, 0.71]],                               # ends before it starts
    [[0.26, 99.0]],                               # past the end of the video
    [],                                           # nothing at all
]
for moves in TRIES:
    sent = json.dumps(moves)                      # the text that travels from the page to Python
    try:
        checked = folder.check_marks(json.loads(sent), END)
    except ValueError as problem:
        print(f"  {sent:34} REFUSED: {problem}")
    else:
        print(f"  {sent:34} saved as:")
        for line in folder.marks_text(checked).splitlines():
            print("      " + line)

# 3. marks.txt keeps only the boundaries, which is why a gap cannot be saved
with tempfile.TemporaryDirectory() as scratch:      # a throw-away folder, deleted at the end
    path = Path(scratch) / "marks.txt"
    path.write_text(folder.marks_text(yours), encoding="utf-8")
    bounds = compare.read_marks(path)
print(f"\nYour {len(yours)} moves written as marks.txt and read back as the grader reads it:\n  {bounds}")
print(f"That is {len(bounds)} numbers: where the dance starts, then where each move ends.")
