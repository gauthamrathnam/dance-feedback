"""folder.py: the shared steps of the two folder tools (make_reference.py and grade_folder.py).

A dance folder, anywhere on disk, looks like this:

    my_dance/
      reference/   exactly one video of the choreographer
      trainee/     any number of videos of learners
      work/        made by the tools: keypoints, tracks, the web copy of the video (safe to delete)
      marks.txt    where each reference move starts and ends, lines like "1. 0.26-0.71 s"
      feedback/    one text file per trainee, plus summary.txt

The grading itself is not here: it is run.grade_pair, exactly as the other tools use it.
"""
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

from . import compare
from .tracks import ROOT, build_track, load_track, save_track

VIDEO_ENDINGS = (".mov", ".mp4")
POSE_SCRIPT = ROOT / "baseline" / "code" / "pose_test.py"
POSE_OUTPUTS = ("_keypoints.npy", "_overlay.jpg", "_overlay.mp4")     # what pose_test.py writes next to the video
WEB_HEIGHT = 640                                                         # height of the web copy of the video


class FolderError(Exception):
    """Something about the folder or a video that the user has to fix. The message says what."""


# ---------------------------------------------------------------- finding things
def dance_folder(given):
    """The dance folder from the command line, or a FolderError. In cmd, "C:\\my dance\\" arrives with a stray quote at the end."""
    dance = Path(given.strip().strip('"').strip()).resolve()
    if not dance.is_dir():
        raise FolderError(f"There is no folder {dance}")
    return dance


def same_work_name(video, others):
    """The video among `others` whose files in work\\ would have the same names as this one's (same name, any ending), or None."""
    return next((o for o in others if o != video and o.stem.lower() == video.stem.lower()), None)


def videos_in(folder):
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_ENDINGS)


def reference_video(dance):
    found = videos_in(Path(dance) / "reference")
    if len(found) != 1:
        raise FolderError(f"{Path(dance) / 'reference'} must hold exactly one video (.mov or .mp4); it holds {len(found)}.")
    return found[0]


def pose_python(given=None):
    """The Python that runs pose_test.py: --pose-python, else DANCEFB_POSE_PYTHON, else this one."""
    return given or os.environ.get("DANCEFB_POSE_PYTHON") or sys.executable


# ---------------------------------------------------------------- keypoints and tracks
def keypoints_for(video, work, python=None):
    """work/<stem>_keypoints.npy, made by pose_test.py the first time (3 to 6 minutes on a laptop)."""
    video, work = Path(video), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    cached = work / f"{video.stem}_keypoints.npy"
    if cached.exists():
        print(f"  keypoints: already made ({cached.name})")
        return cached
    python = pose_python(python)
    print(f"  keypoints: finding the body in every frame with {python}")
    print("  (this takes 3 to 6 minutes per video; the first run also downloads about 520 MB of models)")
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.Popen([python, "-u", str(POSE_SCRIPT), str(video)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", env=env)
    lines = []
    for line in proc.stdout:
        lines.append(line.rstrip())
        print("    " + line.rstrip(), flush=True)
    proc.wait()
    made = video.with_name(video.stem + "_keypoints.npy")
    if proc.returncode != 0 or not made.exists():
        said = "\n".join(lines[-15:])
        if "No module named" in said or "ModuleNotFoundError" in said:
            raise FolderError(f"The Python at {python} cannot run the pose finder (it needs torch, transformers and pillow).\n"
                              "Either install them into it:  pip install torch transformers pillow\n"
                              "or point at a Python that has them:  --pose-python C:\\path\\to\\python.exe\n"
                              "(or set the environment variable DANCEFB_POSE_PYTHON to that path).")
        raise FolderError(f"pose_test.py failed on {video.name} (exit code {proc.returncode}). Its last lines are above.")
    for ending in POSE_OUTPUTS:                     # keep the video folders holding only videos
        out = video.with_name(video.stem + ending)
        if out.exists():
            shutil.move(str(out), str(work / out.name))
    return cached


def track_for(video, work, python=None):
    """The video's track (see tracks.py), saved as work/<stem>.npz and reused after that."""
    video, work = Path(video), Path(work)
    keypoints = keypoints_for(video, work, python)
    saved = work / f"{video.stem}.npz"
    if saved.exists() and saved.stat().st_mtime >= keypoints.stat().st_mtime:
        print(f"  track: already made ({saved.name})")
        return load_track(video.stem, work)
    print("  track: reading frame times and sound")
    track = build_track(video, keypoints)
    save_track(track, work)
    return track


# ---------------------------------------------------------------- marks
def automatic_marks(track):
    """A first set of moves from where the reference stops, as a list of (start, end).

    This uses compare.reference_poses without marks, the same poses the grader uses when it is
    given no marks: pose 0 is where the dance starts (the first moment the body keeps moving,
    Dancer.first_movement), and every later pose is a detected stop. Move k runs from pose k-1
    to pose k. For dance 1 the start comes out at 0.30 s, next to the choreographer's 0.26 s.
    """
    dancer = compare.Dancer(track.keypoints, track.times)
    poses = [round(T, 2) for T, _, _ in compare.reference_poses(dancer)]
    return [(a, b) for a, b in zip(poses, poses[1:])]


def auto_stops(track):
    return [round(float(x), 3) for x in compare.Dancer(track.keypoints, track.times).stops()]


def body_speed(track):
    """How fast the body moves in every frame (torso lengths per second): the curve drawn on the marks page."""
    return [round(float(x), 3) for x in compare.Dancer(track.keypoints, track.times).speed]


def check_marks(moves, end_of_video):
    """The moves, rounded to 0.01 s, or a ValueError saying what is wrong with them.

    marks.txt keeps only where the first move starts and where each move ends (that is all
    read_marks reads), so each move must start where the one before it ends.
    """
    if not isinstance(moves, list) or not moves:
        raise ValueError("There must be at least one move.")
    out = []
    for n, pair in enumerate(moves, 1):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in pair):
            raise ValueError(f"Move {n} must be two numbers: its start and end in seconds.")
        start, end = round(float(pair[0]), 2), round(float(pair[1]), 2)
        if not (np.isfinite(start) and np.isfinite(end)):
            raise ValueError(f"Move {n} has a time that is not a number.")
        if end <= start:
            raise ValueError(f"Move {n} must end after it starts (start {start:.2f} s, end {end:.2f} s).")
        if start < 0 or end > end_of_video + 0.01:
            raise ValueError(f"Move {n} ({start:.2f}-{end:.2f} s) is outside the video (0-{end_of_video:.2f} s).")
        if out and start < out[-1][1] - 0.005:
            raise ValueError(f"Move {n} starts ({start:.2f} s) before move {n - 1} ends ({out[-1][1]:.2f} s).")
        if out and start > out[-1][1] + 0.005:
            raise ValueError(f"There is a gap between move {n - 1} (ends {out[-1][1]:.2f} s) and move {n} (starts {start:.2f} s).")
        out.append((start, end))
    return out


def marks_text(moves):
    """The text of marks.txt: lines like '1. 0.26-0.71 s', the format compare.read_marks reads."""
    return "".join(f"{n}. {start:.2f}-{end:.2f} s\n" for n, (start, end) in enumerate(moves, 1))


def read_moves(path):
    """marks.txt as a list of (start, end): read with compare.read_marks, so it is read as the grader reads it."""
    bounds = compare.read_marks(path)
    return [(a, b) for a, b in zip(bounds, bounds[1:])]


# ---------------------------------------------------------------- web copy of the video
def web_video(video, track, path, height=WEB_HEIGHT):
    """A small H.264 mp4 with sound that Chrome and Edge can play (phone .mov files are often HEVC, which they may not).

    Frame i is shown at track.times[i] - track.times[0], so a time on the page plus times[0]
    is a time in the track. Adapted from write_video in tools/page/split_all.py.
    """
    import av
    import cv2

    path = Path(path)
    if path.exists() and path.stat().st_mtime >= Path(video).stat().st_mtime:
        print(f"  web copy: already made ({path.name})")
        return path
    print("  web copy: making a small mp4 the browser can play")
    tmp = path.with_name(path.stem + ".part.mp4")
    t0 = float(track.times[0])
    out = av.open(str(tmp), "w")
    cap = cv2.VideoCapture(str(video))
    stream, sound = None, track.audio is not None and len(track.audio) > 0
    i = 0
    while i < len(track.times):
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        width = int(round(w * height / h / 2)) * 2
        if stream is None:
            stream = out.add_stream("libx264", rate=30)
            stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
            stream.options = {"crf": "25", "preset": "fast"}
            stream.codec_context.time_base = Fraction(1, 1000)
            if sound:
                audio = out.add_stream("aac", rate=track.sr)
                audio.layout = "mono"
        small = cv2.cvtColor(cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        f = av.VideoFrame.from_ndarray(small, format="rgb24")
        f.pts, f.time_base = int(round((track.times[i] - t0) * 1000)), Fraction(1, 1000)
        for packet in stream.encode(f):
            out.mux(packet)
        i += 1
    cap.release()
    if stream is None:
        out.close()
        raise FolderError(f"Could not read any frames from {video}")
    for packet in stream.encode():
        out.mux(packet)
    if sound:
        y = np.asarray(track.audio, dtype=np.float32)[int(t0 * track.sr):]
        done = 0
        for start in range(0, len(y), 1024):
            chunk = y[start:start + 1024]
            a = av.AudioFrame.from_ndarray(chunk[None, :], format="fltp", layout="mono")
            a.sample_rate, a.pts, a.time_base = track.sr, done, Fraction(1, track.sr)
            done += len(chunk)
            for packet in audio.encode(a):
                out.mux(packet)
        for packet in audio.encode():
            out.mux(packet)
    out.close()
    tmp.replace(path)
    return path
