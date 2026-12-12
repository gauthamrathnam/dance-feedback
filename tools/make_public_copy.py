"""make_public_copy.py: build a copy of this project that is safe to publish.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\make_public_copy.py C:\\some\\new\\folder

What goes in:  the code, the tests, the lessons and other documents, the report, and the
               choreographer's own four tracks (the reference and three later takes) WITHOUT their sound.
What stays out: every video, every learner's keypoints, tracks, stored results and golden files,
               the notes about learners, and the song (the tracks' audio is removed; the music
               offsets that were measured with the sound are saved in its place).

The copy gets no git history: this project's history contains the learners' data.

The script ends by checking its own work (check() below). If a check fails it prints what it found and stops
with an error: that folder must not be published.
"""
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dancefb import run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import load_track  # noqa: E402

OWN_TRACKS = ["IMG_1457", "IMG_1540", "IMG_1541", "IMG_1549"]   # the choreographer's own videos
FOLDERS = ["dancefb", "tools", "tests", "docs", "report", "baseline/code", "data/dances"]
FILES = ["README.md", "requirements.txt", ".gitignore", ".gitattributes", "pytest.ini", "baseline/README.md", "data/labels/dance1_new_clips_review_2026-12-10.md"]
# Part of a path. The lesson figure draws a learner's pose; fig4_real is an unused figure of every learner's counts.
LEAVE_OUT = ["SEALED", "__pycache__", ".pytest_cache", "dance1_L", "report_draft.", "SUBMIT_CHECKLIST", "ieee_template",
             "report_v2.", "build_report_v2", "to_pdf_v2", "validation_text_to_paste", "~$", "WRITEUP_NOTES",
             "02_same_pose_two_dancers", "report/build_report.py", "report/to_pdf.ps1", "fig4_real"]
TEXT = (".md", ".py", ".txt", ".json", ".ps1", ".html", ".ini", ".csv", ".js", ".css")
MEDIA = (".mov", ".mp4", ".m4v", ".avi", ".mkv", ".webm", ".wav", ".mp3", ".m4a", ".aac", ".jpg", ".jpeg", ".heic", ".gif", ".npy")
ALLOWED = TEXT + (".png", ".npz", ".docx", ".pdf", ".gitignore", ".gitattributes")
DANCE_FILE = "data/dances/dance1/dance.json"
VIDEOS = "data/videos"
ME = "tools/make_public_copy.py"
PLACEHOLDER = "track not included in the public copy"
NOT_HERE = "(not in the public copy)"
BANNERED = ["docs/JOURNAL.md", "docs/DECISIONS.md", "docs/START_HERE.md"]
BANNER = ("> **In the public copy.** This file is part of the working record of the private project and is kept as it was "
          "written, for the choreographer. It names files that are not published (the learners' tracks and "
          "results, notes about learners) and says that the project stays on one laptop. All of that is about the "
          "private project. This copy holds none of it.")
NOTES = {   # a note under the title of a document that reads differently without the learners' videos and tracks
    "docs/LABELLING.md": "> **In the public copy.** The judging page needs working files that are not in this copy, "
                         "so the commands below cannot be run here. The page and its small server are in `tools/labeling/`.",
    "docs/lessons/README.md": "> **In the public copy.** The practice scripts of lessons 2 and 4 read a learner's track, which "
                              "is not published, so they stop with a \"file not found\" message here. The other nine run as written."}
LEARNER_PRONOUN = re.compile(r"\b(?:[Ll]earner \d|L[1-5])\b[^.\n]{0,60}\b(?:he|she|his|her|hers|him)\b")
LINK = re.compile(r"(!?)\[([^\]\n]*)\]\(([^)\s]+)\)")


def read(path):
    """A text file's words with plain line ends, and whether the file itself uses Windows line ends."""
    raw = path.read_bytes().decode("utf-8", errors="surrogateescape")
    return raw.replace("\r\n", "\n"), "\r\n" in raw


def write(path, text, windows):
    path.write_bytes((text.replace("\n", "\r\n") if windows else text).encode("utf-8", errors="surrogateescape"))


def copy_videos(dest):
    """The videos, shared with every dancer's permission, and the side-by-side clips made for the blind judging."""
    (dest / VIDEOS / "side_by_side").mkdir(parents=True, exist_ok=True)
    for path in sorted((ROOT / "data" / "videos").iterdir()):
        if path.suffix.lower() in (".mov", ".mp4"):
            shutil.copy2(path, dest / VIDEOS / path.name)
    for path in sorted((ROOT / "out" / "blind" / "dance1").glob("L*.mp4")):
        shutil.copy2(path, dest / VIDEOS / "side_by_side" / f"{path.stem}_beside_reference.mp4")
    ignore = dest / ".gitignore"; text, windows = read(ignore)
    keep = [row for row in text.split("\n") if row not in ("*.mov", "*.MOV", "*.mp4") and not row.startswith("# Videos are large")]
    write(ignore, "\n".join(keep), windows)


def copy_files(dest):
    for folder in FOLDERS:
        for path in (ROOT / folder).rglob("*"):
            rel = path.relative_to(ROOT).as_posix()
            if path.is_file() and rel != DANCE_FILE and not any(word in rel for word in LEAVE_OUT):
                (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, dest / rel)
    for rel in FILES:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest / rel)


def describe_dance(dest):
    """The dance's description is never copied as it is: it is written without the notes on what learners look like."""
    described = json.loads((ROOT / DANCE_FILE).read_text(encoding="utf-8"))
    private = [learner.get("note") or "" for learner in described["learners"]]
    for learner in described["learners"]:
        learner["note"] = PLACEHOLDER
    (dest / DANCE_FILE).parent.mkdir(parents=True, exist_ok=True)
    (dest / DANCE_FILE).write_text(json.dumps(described, indent=2), encoding="utf-8")
    return private


def clean_text(dest):
    """No Windows user name in any text file, and the documents say plainly what the copy does not hold."""
    home = str(Path.home())
    for path in dest.rglob("*"):
        rel = path.relative_to(dest).as_posix()
        if not path.is_file() or path.suffix.lower() not in TEXT or rel == ME:
            continue
        text, windows = read(path)
        clean = text.replace(home, r"C:\Users\you").replace(home.replace("\\", "/"), "C:/Users/you")
        if rel == "docs/lessons/02-making-two-dancers-comparable.md":      # the figure that draws a learner, and its caption
            clean, n = re.subn(r"!\[The same moment for two dancers\]\(figures/02_same_pose_two_dancers\.png\)\n\nLeft: [^\n]*\n",
                               "*(The figure that belongs here draws a learner's pose beside the choreographer's, so it is "
                               "left out of the public copy.)*\n", clean)
            assert n == 1, "lesson 2: the learner figure and its caption were not found"
        if rel == "docs/START_HERE.md":                                  # the row for the sealed note, which is not published
            rows = clean.split("\n")
            kept = [row for row in rows if not (row.startswith("|") and "SEALED_open_after_blind_judging" in row)]
            assert len(rows) - len(kept) == 1, "START_HERE: the row for the sealed note was not found"
            clean = "\n".join(kept)
        if rel in BANNERED or rel in NOTES:
            rows = clean.split("\n")
            title = next(i for i, row in enumerate(rows) if row.startswith("# "))
            clean = "\n".join(rows[:title + 1] + ["", NOTES.get(rel, BANNER)] + rows[title + 1:])
        if path.suffix.lower() == ".md":
            clean = dead_links(clean, path, dest)
        if clean != text:
            write(path, clean, windows)


def dead_links(text, path, dest):
    """A link to a file that is not in the copy becomes plain words that say so."""
    def plain(match):
        picture, words, target = match.groups()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            return match.group(0)
        there = (path.parent / unquote(target.split("#")[0])).resolve()
        if there.exists() and dest.resolve() in [there, *there.parents]:
            return match.group(0)
        return f"*(figure {NOT_HERE[1:-1]})*" if picture else f"{words} {NOT_HERE}"
    return LINK.sub(plain, text)


def own_tracks(dest):
    """The choreographer's own tracks, without sound, and the music offsets measured while the sound was there."""
    dance = load_dance("dance1"); ref = dance.reference_track(); dc = run.grader("living")
    tracks = dest / "data" / "tracks"; tracks.mkdir(parents=True)
    offsets = {}
    for name in OWN_TRACKS:
        t = load_track(name)
        np.savez_compressed(tracks / f"{name}.npz", keypoints=t.keypoints, times=t.times, audio=np.zeros(0, np.float32), sr=t.sr, width=t.width, height=t.height)
        if name != ref.name:
            offsets[f"{ref.name}|{name}"] = [float(x) for x in run.music_offset(dc, ref, t)]
    (tracks / "music_offsets.json").write_text(json.dumps(offsets, indent=1), encoding="utf-8")


def check(dest, private_notes):
    """Look at the finished copy as a stranger would get it. Returns the list of things that must not be there."""
    wrong = []
    files = [p for p in sorted(dest.rglob("*")) if p.is_file()]
    home = str(Path.home()); user = re.compile(r"users[\\/]+" + re.escape(Path.home().name) + r"\b", re.I)
    for p in files:
        rel = p.relative_to(dest).as_posix(); kind = p.suffix.lower() or p.name
        if any(word in rel for word in LEAVE_OUT):
            wrong.append(f"{rel}: a file that was to be left out")
        video = rel.startswith(VIDEOS + "/") and kind in (".mov", ".mp4")
        if not video and (kind in MEDIA or kind not in ALLOWED):
            wrong.append(f"{rel}: a kind of file that does not belong in the copy")
        if kind == ".npz" and not rel.startswith("data/tracks/"):
            wrong.append(f"{rel}: movement data outside data/tracks")
        if p.stat().st_size > (95_000_000 if video else 5_000_000):
            wrong.append(f"{rel}: {p.stat().st_size / 1e6:.1f} MB, too large to be code, text or a figure")
        if kind in TEXT:
            text = p.read_bytes().decode("utf-8", errors="replace")
            if home in text or home.replace("\\", "/") in text or user.search(text):
                wrong.append(f"{rel}: holds this computer's user folder")
            said = LEARNER_PRONOUN.search(text) if rel != ME else None
            if said:
                wrong.append(f"{rel}: says whether a coded learner is a man or a woman ({said.group(0)!r})")
            for note in private_notes:
                if len(note) >= 8 and note in text and rel != DANCE_FILE:
                    wrong.append(f"{rel}: holds a private note about a learner")
    tracks = sorted(p.name for p in (dest / "data" / "tracks").iterdir())
    if tracks != sorted([f"{name}.npz" for name in OWN_TRACKS] + ["music_offsets.json"]):
        wrong.append(f"data/tracks holds {tracks}: it must hold the choreographer's own tracks and the music offsets, nothing else")
    for name in OWN_TRACKS:
        with np.load(dest / "data" / "tracks" / f"{name}.npz") as t:
            if t["audio"].size:
                wrong.append(f"data/tracks/{name}.npz still carries sound")
    described = json.loads((dest / DANCE_FILE).read_text(encoding="utf-8"))
    if any(learner["note"] != PLACEHOLDER for learner in described["learners"]):
        wrong.append(f"{DANCE_FILE}: a learner's note is still there")
    if (dest / ".git").exists():
        wrong.append("the copy already has a git history")
    return wrong, files


def main():
    dest = Path(sys.argv[1])
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} is not empty. Give a new folder.")
    private_notes = describe_dance(dest)           # first, so that the notes on learners are never in the folder at all
    copy_files(dest)
    clean_text(dest)
    copy_videos(dest)
    own_tracks(dest)
    wrong, files = check(dest, private_notes)
    print(f"wrote {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB, to {dest}")
    for p in files:
        if p.suffix.lower() in (".npz", ".json") and "golden" not in p.as_posix():
            print("   data file:", p.relative_to(dest).as_posix(), p.stat().st_size)
    if wrong:
        print("\nDO NOT PUBLISH THIS FOLDER. The check found:")
        for line in wrong:
            print("   " + line)
        raise SystemExit(1)
    print("checked: videos only in data/videos, no learner tracks or notes, no user folder name, only the choreographer's own tracks")


if __name__ == "__main__":
    main()
