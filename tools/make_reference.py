"""make_reference.py: get a dance folder's reference video ready, then open the page for marking its moves.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\make_reference.py C:\\path\\to\\my_dance
    .venv\\Scripts\\python.exe tools\\make_reference.py C:\\path\\to\\my_dance --pose-python C:\\path\\to\\python.exe
    .venv\\Scripts\\python.exe tools\\make_reference.py C:\\path\\to\\my_dance --port 8800 --no-browser

The folder must hold reference\\ with exactly one video (.mov or .mp4). This tool:
    1. finds the body in every frame of it (pose_test.py; skipped if work\\ already has the keypoints)
    2. builds its track (see dancefb/tracks.py) in work\\
    3. writes a first marks.txt from the places the dancer stops, if there is no marks.txt yet
    4. makes a small web copy of the video in work\\
    5. starts a page on this computer only (http://127.0.0.1:8800) to check and fix the marks. Ctrl+C stops it.

--pose-python is a Python that has torch and transformers. Without it, the environment variable
DANCEFB_POSE_PYTHON is used, and without that, the Python running this tool.
"""
import argparse
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import folder  # noqa: E402
from dancefb.marks_server import make_server  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Prepare the reference video of a dance folder and open the marks page.")
    ap.add_argument("dance", help="the dance folder (it holds reference\\ and trainee\\)")
    ap.add_argument("--pose-python", help="a Python that has torch and transformers, to find the body in the video")
    ap.add_argument("--port", type=int, default=8800, help="port for the page (default 8800; the next free one is used if taken)")
    ap.add_argument("--no-browser", action="store_true", help="start the page but do not open the browser")
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)       # progress lines appear at once, even when sent to a file
    try:
        dance = folder.dance_folder(args.dance)
        work = dance / "work"
        video = folder.reference_video(dance)
        print(f"Reference video: {video.name}")
        track = folder.track_for(video, work, args.pose_python)
        print(f"  {len(track.times)} frames, {track.duration:.2f} s" + ("" if track.audio is not None else ", NO SOUND (the music cannot be lined up)"))
        marks = dance / "marks.txt"
        if marks.exists():
            print(f"  marks: keeping the existing {marks.name} ({len(folder.read_moves(marks))} moves)")
        else:
            moves = folder.automatic_marks(track)
            marks.write_text(folder.marks_text(moves), encoding="utf-8")
            print(f"  marks: wrote a first {marks.name} with {len(moves)} moves, one per place the dancer stops")
        web = folder.web_video(video, track, work / f"{video.stem}_web.mp4")
    except folder.FolderError as e:
        raise SystemExit(f"\n{e}")

    server = make_server(dance, track, web, args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"\nThe marks page is at {url}  (only this computer can open it)")
    print("Check the moves, fix them, press Save. Then press Ctrl+C here to stop.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
