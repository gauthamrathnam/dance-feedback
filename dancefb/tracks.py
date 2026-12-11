"""tracks.py: one video, reduced to the numbers the grading needs.

A "track" is everything the comparison uses from one video, saved in one .npz file so
the comparison never has to open the video again:

    keypoints  (frames, 17, 3)  x, y and confidence for every body point (made by pose_test.py)
    times      (frames,)        the true timestamp of every frame, in seconds
    audio      (samples,)       the soundtrack, mono, `sr` samples per second (empty if the video is silent)
    sr                          audio sample rate
    width, height               size of one video frame in pixels (needed to flip a rear-camera video)

Why this exists: reading a video takes seconds and needs PyAV and OpenCV. Reading a track
takes milliseconds and needs only NumPy, so tests and experiments stay fast, and the
grading code is cleanly separated from the video-reading code.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TRACKS = ROOT / "data" / "tracks"


@dataclass
class Track:
    name: str              # the video's name without its ending, e.g. "IMG_1457"
    keypoints: np.ndarray  # (frames, 17, 3)
    times: np.ndarray      # (frames,)
    audio: np.ndarray      # (samples,), or None for a silent video
    sr: int
    width: int
    height: int

    @property
    def duration(self):
        return float(self.times[-1] - self.times[0])


def build_track(video_path, keypoints_path):
    """Read a video once and return its Track. Slow (decodes the whole video)."""
    import cv2

    from . import compare          # the frame-time and audio reader lives with the comparison code

    video_path = Path(video_path)
    keypoints = np.load(keypoints_path).astype(float)
    times, audio, sr = compare.read_times_and_audio(video_path)
    if len(keypoints) != len(times):
        raise SystemExit(f"{video_path.name}: {len(keypoints)} keypoint frames but {len(times)} video frames.")
    ok, frame = cv2.VideoCapture(str(video_path)).read()
    if not ok:
        raise SystemExit(f"Could not read a frame from {video_path}")
    return Track(video_path.stem, keypoints, np.asarray(times, float), audio, int(sr), int(frame.shape[1]), int(frame.shape[0]))


def save_track(track, folder=TRACKS):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    audio = track.audio if track.audio is not None else np.zeros(0, np.float32)
    np.savez_compressed(folder / f"{track.name}.npz", keypoints=track.keypoints, times=track.times, audio=audio,
                        sr=track.sr, width=track.width, height=track.height)
    return folder / f"{track.name}.npz"


def load_track(name, folder=TRACKS):
    with np.load(Path(folder) / f"{name}.npz") as z:
        audio = z["audio"]
        return Track(name, z["keypoints"], z["times"], audio if len(audio) else None, int(z["sr"]), int(z["width"]), int(z["height"]))
