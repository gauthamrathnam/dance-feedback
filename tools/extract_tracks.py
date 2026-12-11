"""extract_tracks.py: turn every video in data/videos into a track file in data/tracks.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\extract_tracks.py            # every video that has keypoints
    .venv\\Scripts\\python.exe tools\\extract_tracks.py IMG_1457   # just one

A video needs its keypoints first: data/keypoints/<name>_keypoints.npy, made by pose_test.py.
See dancefb/tracks.py for what a track holds and why.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb.tracks import ROOT, build_track, save_track  # noqa: E402

VIDEOS, KEYPOINTS = ROOT / "data" / "videos", ROOT / "data" / "keypoints"


def main():
    wanted = set(sys.argv[1:])
    for video in sorted(VIDEOS.iterdir()):
        if video.suffix.lower() not in (".mov", ".mp4") or (wanted and video.stem not in wanted):
            continue
        keypoints = KEYPOINTS / f"{video.stem}_keypoints.npy"
        if not keypoints.exists():
            print(f"{video.name}: no keypoints yet (run pose_test.py on it first), skipped")
            continue
        track = build_track(video, keypoints)
        save_track(track)
        sound = f"{len(track.audio) / track.sr:.2f} s of sound" if track.audio is not None else "no sound"
        print(f"{video.name}: {len(track.times)} frames, {track.duration:.2f} s, {track.width}x{track.height}, {sound}")


if __name__ == "__main__":
    main()
