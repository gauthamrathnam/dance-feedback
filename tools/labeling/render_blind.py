"""render_blind.py: side-by-side videos for BLIND labelling.

Usage (from the project folder)
    .venv\\Scripts\\python.exe tools\\labeling\\render_blind.py dance1
    .venv\\Scripts\\python.exe tools\\labeling\\render_blind.py dance1 --learner L2 --height 720

For every learner of the dance this writes out/blind/<dance>/<learner>.mp4: the reference on the
left, the learner on the right, both on the reference's clock, with the reference's sound. It
also writes out/blind/<dance>/session.json, which tells the labelling page where each move is.

BLIND means that nothing in these videos comes from the grader:
    - the two videos are lined up by their MUSIC only (run.music_offset),
    - the bar at the top shows only the move number from the choreographer's own marks,
    - compare.compare is never called and no results file is read.
Keep it that way: the choreographer's answers are only worth having if he cannot see ours.
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from dancefb import compare, run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402
from dancefb.tracks import ROOT, load_track  # noqa: E402

VIDEOS = ROOT / "data" / "videos"
OUT = ROOT / "out" / "blind"
FPS = 30
MARGIN = 1.0          # s shown before the first mark and after the last one (if the reference video has them)
KEYFRAME_EVERY = 15   # frames. The page seeks all the time (looping one move, stepping frames), so keyframes are close together.


def find_video(track):
    """The video file of a track: same name, any upper or lower case, any video ending."""
    hits = sorted(p for p in VIDEOS.iterdir()
                  if p.is_file() and p.stem.lower() == track.lower() and p.suffix.lower() in (".mov", ".mp4", ".m4v"))
    if not hits:
        raise SystemExit(f"No video called {track}.mov (or .mp4) in {VIDEOS}")
    return hits[0]


def nearest(times, T):
    """Index of the frame whose true timestamp is nearest to T."""
    return int(np.argmin(np.abs(times - T)))


def move_at(marks, T):
    """Number of the move whose span holds reference time T; None before the first and after the last boundary."""
    return next((k for k in range(1, len(marks)) if marks[k - 1] <= T < marks[k]), None)


def blind_frames(ref_path, lrn_path, ref, lrn, marks, offset, learner_id, t0, count, height, flip_learner):
    """Frames with the reference on the left and the learner on the right, and a plain bar on top.

    The clock is the reference video's time T. The learner's frame is the one at T + offset in
    her own video (offset = how much later the music is there). Where her video has no frame
    for that moment, its first or last frame is held and the bar says so.
    """
    import cv2
    FA, FB = compare.FrameReader(ref_path, height), compare.FrameReader(lrn_path, height, flip=flip_learner)
    wa, w = FA.frame.shape[1], FA.frame.shape[1] + FB.frame.shape[1]
    bar_h = max(24, int(round(height * 0.06 / 2)) * 2)
    font, size, thick = cv2.FONT_HERSHEY_SIMPLEX, bar_h / 62, max(1, int(round(bar_h / 26)))
    half = 0.5 / FPS

    def write(bar, x, room, text):
        s = min(size, size * (room - 24) / max(cv2.getTextSize(text, font, size, thick)[0][0], 1))     # shrink long lines to fit
        text_h = cv2.getTextSize(text, font, s, thick)[0][1]
        cv2.putText(bar, text, (x + 12, (bar_h + text_h) // 2), font, s, (235, 235, 235), thick, cv2.LINE_AA)

    def frames():
        for n in range(count):
            T = t0 + n / FPS
            ia = nearest(ref.times, min(max(T, ref.times[0]), ref.times[-1]))
            Tl = T + offset
            ib = nearest(lrn.times, min(max(Tl, lrn.times[0]), lrn.times[-1]))
            k = move_at(marks, T)
            held = "  (video not started)" if Tl < lrn.times[0] - half else "  (video ended)" if Tl > lrn.times[-1] + half else ""
            bar = np.full((bar_h, w, 3), 34, np.uint8)
            write(bar, 0, wa, f"REFERENCE  move {k}" if k else "REFERENCE")
            write(bar, wa, w - wa, f"LEARNER {learner_id}{held}")
            picture = np.hstack([FA.get(ia), FB.get(ib)])
            picture[:, wa - 1:wa + 1] = 34                      # a thin line between the two dancers
            yield np.vstack([bar, picture])
    return frames(), (w, height + bar_h)


def write_clip(path, frames, size, audio, sr):
    """compare.write_video (H.264 + AAC through PyAV) with two changes that matter in a browser:
    a keyframe every KEYFRAME_EVERY frames so that jumping to any moment is instant, and the
    index at the front of the file so that playback can start before the whole file has arrived.
    """
    import av
    w, h = size
    with av.open(str(path), "w", options={"movflags": "+faststart"}) as c:
        vs = c.add_stream("libx264", rate=FPS, options={"g": str(KEYFRAME_EVERY), "keyint_min": str(KEYFRAME_EVERY),
                                                         "sc_threshold": "0", "bf": "0", "crf": "26"})
        vs.width, vs.height, vs.pix_fmt = w, h, "yuv420p"
        sound = c.add_stream("aac", rate=sr) if audio is not None and len(audio) else None
        for img in frames:
            for pkt in vs.encode(av.VideoFrame.from_ndarray(np.ascontiguousarray(img), format="bgr24")):
                c.mux(pkt)
        for pkt in vs.encode():
            c.mux(pkt)
        if sound is not None:
            fr = av.AudioFrame.from_ndarray(np.ascontiguousarray(audio, dtype=np.float32).reshape(1, -1), format="fltp", layout="mono")
            fr.sample_rate = sr
            for pkt in sound.encode(fr):
                c.mux(pkt)
            for pkt in sound.encode():
                c.mux(pkt)


def main():
    ap = argparse.ArgumentParser(description="Render the side-by-side videos for blind labelling (no grades in them).")
    ap.add_argument("dance")
    ap.add_argument("--learner", help="only render this learner, e.g. L2 (session.json still lists every video that exists)")
    ap.add_argument("--height", type=int, default=720, help="height of each dancer's picture in pixels (default 720)")
    args = ap.parse_args()

    try:
        dance = load_dance(args.dance)
    except FileNotFoundError:
        raise SystemExit(f"There is no dance called {args.dance} (no data/dances/{args.dance}/dance.json).")
    ids = [who.id for who in dance.learners]
    if args.learner and args.learner not in ids:
        raise SystemExit(f"{dance.name} has no learner {args.learner}. It has: {', '.join(ids)}")
    height = max(240, args.height // 2 * 2)
    marks = compare.read_marks(dance.marks_path())
    ref, ref_path = dance.reference_track(), find_video(dance.reference)

    # The clip: a second either side of the marked moves, as far as the reference video goes
    t0, t1 = max(float(ref.times[0]), marks[0] - MARGIN), min(float(ref.times[-1]), marks[-1] + MARGIN)
    count = len(np.arange(t0, t1, 1 / FPS))
    length = count / FPS
    sound = ref.audio[int(t0 * ref.sr):int((t0 + length) * ref.sr)] if ref.audio is not None else None    # the reference's music
    out = OUT / dance.name
    out.mkdir(parents=True, exist_ok=True)
    print(f"{dance.name}: reference {dance.reference}, marks {dance.marks_file} ({len(marks) - 1} moves), "
          f"clip {compare.clock(t0)} to {compare.clock(t0 + length)} of the reference video")
    if sound is None:
        print("  note: the reference video has no sound, so the clips are silent")

    learners = []
    for who in dance.learners:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", who.id):
            raise SystemExit(f"Learner id {who.id!r} cannot be used as a file name (letters, digits, - and _ only).")
        lrn = load_track(who.track)
        offset, match = run.music_offset(compare, ref, lrn)
        target = out / f"{who.id}.mp4"
        if offset is None:
            print(f"  {who.id} {who.track}: SKIPPED. Its music could not be matched to the reference's (match {match:.2f}), "
                  "and a blind clip may be lined up by the music only.")
            continue
        flipped = dance.reference_camera is not None and who.camera is not None and dance.reference_camera != who.camera
        if not args.learner or args.learner == who.id:
            frames, size = blind_frames(ref_path, find_video(who.track), ref, lrn, marks, offset, who.id, t0, count, height, flipped)
            part = out / f"{who.id}.part.mp4"
            write_clip(part, frames, size, sound, ref.sr)
            os.replace(part, target)
            print(f"  {who.id} {who.track}: {target.relative_to(ROOT)}  {size[0]}x{size[1]}, {length:.2f} s, "
                  f"{target.stat().st_size / 1e6:.1f} MB; music {offset:+.3f} s (match {match:.2f})"
                  + ("; picture flipped left-right" if flipped else ""))
        if not target.exists():
            continue
        # the part of the clip for which the learner's own video has pictures (outside it, a frame is held)
        covers = [max(0.0, float(lrn.times[0]) - offset - t0), min(length, float(lrn.times[-1]) + 1 / FPS - offset - t0)]
        learners.append({"id": who.id, "video": target.name, "music_offset": round(float(offset), 4), "music_match": round(float(match), 4),
                         "flipped": bool(flipped), "video_covers": [round(covers[0], 3), round(covers[1], 3)],
                         "rendered_at": datetime.datetime.fromtimestamp(target.stat().st_mtime).isoformat(timespec="seconds")})
        if covers[0] > marks[0] - t0 or covers[1] < marks[-1] - t0:
            cut = [k for k in range(1, len(marks)) if covers[0] > marks[k - 1] - t0 + 0.02 or covers[1] < marks[k] - t0 - 0.02]
            print(f"       note: {who.id}'s own video does not cover all of move(s) {', '.join(map(str, cut))}; a still picture is shown there")

    session = {"dance": dance.name, "marks_file": dance.marks_file,
               "moves": [{"move": k, "start": round(marks[k - 1] - t0, 3), "end": round(marks[k] - t0, 3)} for k in range(1, len(marks))],
               "learners": learners, "clip_start_reference_time": round(t0, 4), "clip_duration": round(length, 4), "fps": FPS}
    part = out / "session.json.part"
    part.write_text(json.dumps(session, indent=1), encoding="utf-8")
    os.replace(part, out / "session.json")
    print(f"  session.json lists {len(learners)} of {len(ids)} learners: {', '.join(x['id'] for x in learners) or 'none'}")
    if learners:
        print(f"Next: .venv\\Scripts\\python.exe tools\\labeling\\label_server.py {dance.name}")


if __name__ == "__main__":
    main()
