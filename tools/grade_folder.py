"""grade_folder.py: grade every trainee video in a dance folder against its reference.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\grade_folder.py C:\\path\\to\\my_dance
    .venv\\Scripts\\python.exe tools\\grade_folder.py C:\\path\\to\\my_dance --pose-python C:\\path\\to\\python.exe
    .venv\\Scripts\\python.exe tools\\grade_folder.py C:\\path\\to\\my_dance --grader living
    .venv\\Scripts\\python.exe tools\\grade_folder.py C:\\path\\to\\my_dance --no-browser

Run tools\\make_reference.py on the folder first: it makes the reference's track and marks.txt.
For each video in trainee\\ this finds the body in every frame (skipped if work\\ already has the
keypoints), grades it with the one-limb grader (--grader living: the original grader) and writes
feedback\\<video name>.txt. feedback\\summary.txt has one line per trainee. A video that cannot be
graded is reported there and the others carry on.

It also writes a page, feedback\\page\\index.html, with the reference and each trainee side by side
and every move's label and reason (see dancefb/feedback_page.py), and opens it in the browser.
The page works when opened by double-click: it needs no server.
"""
import argparse
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dancefb import feedback_page, folder, run  # noqa: E402
from dancefb.tracks import load_track  # noqa: E402


def feedback_for(dc, reference, track, marks, grader):
    """The grade, as (result, counts, the feedback text with a short header on top)."""
    result, _, _ = run.grade_pair(dc, reference, track, marks)       # cameras unknown: both ways round are tried
    head = [f"{track.name} against the reference {reference.name} ({grader} grader)"]
    if result["music_offset"] is None:
        head.append("Music: no reliable match between the two soundtracks, so the videos were lined up by movement.")
    head.append("The dancer copied the reference " + ("as a mirror image." if result["reference_mirrored"] else "the same way round."))
    if result.get("marks_not_at_a_stop"):
        head.append("Note: the reference does not actually stop at the end of move(s) " + ", ".join(map(str, result["marks_not_at_a_stop"])) + ".")
    body = dc.feedback_text(result)
    if body.startswith("MOVES:") and "\n\n" in body:     # the grader's count block calls an extra stop "wrong": count it as the page does
        body = feedback_page.moves_block(result) + body[body.index("\n\n"):]
        body = body.replace("WRONG   not in the reference", "EXTRA   not in the reference")
    return result, feedback_page.result_counts(result), "\n".join(head) + "\n\n" + body + "\n"


def summary_line(name, counts):
    return f"{name}: " + ", ".join(f"{label} {n}" for label, n in counts.items())


def main():
    ap = argparse.ArgumentParser(description="Grade every trainee video in a dance folder.")
    ap.add_argument("dance", help="the dance folder (it holds reference\\, trainee\\, work\\ and marks.txt)")
    ap.add_argument("--pose-python", help="a Python that has torch and transformers, to find the body in the videos")
    ap.add_argument("--grader", choices=["onelimb", "living"], default="onelimb", help="onelimb (default) or living (the original grader)")
    ap.add_argument("--no-browser", action="store_true", help="do not open the feedback page at the end")
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)       # progress lines appear at once, even when sent to a file
    try:
        dance = folder.dance_folder(args.dance)
        ref_video = folder.reference_video(dance)
    except folder.FolderError as e:
        raise SystemExit(str(e))
    work, marks_file, out = dance / "work", dance / "marks.txt", dance / "feedback"
    if not (work / f"{ref_video.stem}.npz").exists() or not marks_file.exists():
        raise SystemExit(f"The reference is not ready yet. First run:\n  .venv\\Scripts\\python.exe tools\\make_reference.py \"{dance}\"")
    trainees = folder.videos_in(dance / "trainee")
    if not trainees:
        raise SystemExit(f"No videos (.mov or .mp4) in {dance / 'trainee'}")

    dc = run.grader(args.grader)
    reference = load_track(ref_video.stem, work)
    marks = dc.read_marks(marks_file)
    print(f"Reference {ref_video.name}, {len(marks) - 1} moves in marks.txt, {len(trainees)} trainee video(s), {args.grader} grader")
    out.mkdir(exist_ok=True)
    summary, entries, failed = [], [], []
    for video in trainees:
        print(f"\n=== {video.name} ===")
        clash = folder.same_work_name(video, [ref_video] + trainees)
        if clash is not None:                          # work\<name>_keypoints.npy would be shared: the video would be graded on the wrong body
            reason = f"has the same name as {clash.parent.name}\\{clash.name}; rename one of them"
            print(f"  could not grade {video.name}: it {reason}")
            summary.append(f"{video.stem}: NOT GRADED - {reason}")
            failed.append((video.stem, reason))
            continue
        try:
            track = folder.track_for(video, work, args.pose_python)
            result, counts, text = feedback_for(dc, reference, track, marks, args.grader)
        except KeyboardInterrupt:
            raise
        except BaseException as e:                     # one bad video must not stop the others
            reason = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
            print(f"  could not grade {video.name}:\n  " + str(e).strip().replace("\n", "\n  "))
            summary.append(f"{video.stem}: NOT GRADED - {reason}")
            failed.append((video.stem, reason))
            continue
        (out / f"{video.stem}.txt").write_text(text, encoding="utf-8")
        print("\n" + text)
        summary.append(summary_line(video.stem, counts) + ("" if "no reliable match" not in text else "  (no music match)"))
        try:
            entries.append(feedback_page.entry(dc, result, ref_video, video, reference, track, out / "page"))
        except Exception as e:                         # the text feedback is written already; only the page misses this video
            print(f"  could not make the side-by-side video: {e}")
            failed.append((video.stem, f"graded (see {video.stem}.txt), but the side-by-side video failed: {e}"))
    (out / "summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n=== Summary ===\n" + "\n".join(summary))
    page = feedback_page.write_page(out / "page", args.grader, reference.name, entries, failed)
    print(f"\nFeedback is in {out}")
    print(f"Feedback page: {page}")
    if not args.no_browser:
        webbrowser.open(page.as_uri())


if __name__ == "__main__":
    main()
