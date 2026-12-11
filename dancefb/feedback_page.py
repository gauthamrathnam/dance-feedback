"""feedback_page.py: the side-by-side feedback page that tools/grade_folder.py writes.

For every graded trainee it makes one video, reference on the left and trainee on the right,
lined up by the music, and one entry in the page's data. The page itself is a fixed file,
tools/feedback_page/index.html, copied next to the data:

    feedback/page/index.html   the page (open it by double-click: it needs no server)
    feedback/page/data.js      window.DATA = {...}: every trainee's moves, labels and reasons
    feedback/page/sbs/<name>.mp4   the side-by-side videos

Times in the page data are reference times, in seconds. The side-by-side video's clock is
reference time minus the clip's start (`begins`). A trainee time is turned into a reference
time by taking off the music offset (`off`): the music is `off` seconds later in the trainee's video.
The card logic follows tools/page/split_all.py, for the original and one-limb graders only.
"""
import json
import shutil
from fractions import Fraction
from pathlib import Path

import numpy as np

from .tracks import ROOT

TEMPLATE = ROOT / "tools" / "feedback_page" / "index.html"
HEIGHT = 640        # height of each half of the side-by-side video
FPS = 30            # frames per second of the side-by-side video
MARGIN = 1.0        # seconds shown before the dance starts and after it ends


def music_offset(result):
    """How many seconds later the music is in the trainee's video. Without a music match, the offset the grader used."""
    return result["music_offset"] if result["music_offset"] is not None else result["offset"]


def mirrored(result):
    """True if the trainee danced the reference as a mirror image (so the trainee's half is flipped to match). As in split_all.py."""
    return bool(result["reference_mirrored"]) != bool(result["learner_flipped"])


def why(dc, row):
    """The reason shown beside a move's label, with the one-limb grader's "same mistake as before" note."""
    text = dc.detail(row)
    carried = (row.get("one_limb") or {}).get("carried")
    if carried:
        text = (text + "; " if text else "") + ", ".join(carried) + " still off: same mistake as the move before, not flagged again"
    return text


def cards(dc, result, off):
    """One card per move of the reference, plus one per extra stop, in the order they happen.

    n      move number (None for a stop that is not in the reference)
    a      the move's span in the reference, in reference time
    b      the trainee's span, in reference time (None if the move is missing)
    label  correct / late / early / wrong / missing / extra
    why    what is wrong, in a few words
    """
    out = []
    for row in result["rows"]:
        span = row.get("learner_span")
        b = None if span is None else [round(span[0] - off, 2), round(span[1] - off, 2)]
        if row["ref"] is None:
            out.append(dict(n=None, a=b, b=b, label="extra", why="a stop that is not in the reference"))
        else:
            out.append(dict(n=row["ref"], a=[round(x, 2) for x in row["ref_span"]], b=b, label=row["label"], why=why(dc, row)))
    return sorted(out, key=lambda c: (c["a"][0], c["n"] is None))


def counts(card_list):
    """How many moves got each label on the page. Extra stops are counted only as "extra"."""
    out = {label: sum(c["n"] is not None and c["label"] == label for c in card_list) for label in ("correct", "late", "early", "wrong", "missing")}
    out["extra"] = sum(c["n"] is None for c in card_list)
    return out


def result_counts(result):
    """The same counts as counts(), straight from the grader's rows: used for summary.txt and the .txt files."""
    rows = result["rows"]
    out = {label: sum(r["ref"] is not None and r["label"] == label for r in rows) for label in ("correct", "late", "early", "wrong", "missing")}
    out["extra"] = sum(r["ref"] is None for r in rows)
    return out


def moves_block(result):
    """The MOVES block at the top of a .txt file, counted as on the page (an extra stop is "extra", not "wrong")."""
    c = result_counts(result)
    return "\n".join([f"MOVES: {sum(r['ref'] is not None for r in result['rows'])} in the reference"] +
                     [f"  {label.capitalize():8s} {c[label]}" for label in c] +
                     ["  (extra: a stop the dancer made that is not in the reference)" if c["extra"] else ""]).rstrip("\n")


def clip_range(ref_times, lrn_times, card_list, off):
    """Start and end of the side-by-side clip, in reference time.

    From MARGIN before the reference's dance starts to MARGIN after the later of the reference's
    end and the trainee's last stop, but never past both videos: where only one video still has
    frames, the other one holds its first or last frame.
    """
    starts = [c["a"][0] for c in card_list if c["n"] is not None]
    ends = [c["a"][1] for c in card_list if c["n"] is not None] + [c["b"][1] for c in card_list if c["b"]]
    lo = min(float(ref_times[0]), float(lrn_times[0]) - off)
    hi = max(float(ref_times[-1]), float(lrn_times[-1]) - off)
    return round(max(min(starts) - MARGIN, lo), 3), round(min(max(ends) + MARGIN, hi), 3)


# ---------------------------------------------------------------- the side-by-side video
class Frames:
    """Reads one video's frames in order, resized to HEIGHT, giving the frame shown at any later time."""

    def __init__(self, path, times, flip=False):
        import cv2
        self.cv2, self.cap, self.times, self.flip = cv2, cv2.VideoCapture(str(path)), np.asarray(times), flip
        self.index, self.image = -1, None

    def at(self, t):
        want = int(np.clip(np.searchsorted(self.times, t + 1e-6) - 1, 0, len(self.times) - 1))   # last frame at or before t
        while self.index < want:
            ok, frame = self.cap.read()
            if not ok:
                break                                     # the file ran out: keep the last frame
            self.index += 1
            if self.index == want:
                h, w = frame.shape[:2]
                small = self.cv2.resize(frame, (int(round(w * HEIGHT / h / 2)) * 2, HEIGHT), interpolation=self.cv2.INTER_AREA)
                self.image = small[:, ::-1] if self.flip else small
        return self.image


def write_sbs(ref_video, lrn_video, ref, lrn, start, end, off, flip, path):
    """Reference left, trainee right; the frame at reference time T beside the trainee's at T + off. Sound from the reference."""
    import av

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    left, right = Frames(ref_video, ref.times), Frames(lrn_video, lrn.times, flip)
    n = int(round((end - start) * FPS)) + 1
    tmp = path.with_name(path.stem + ".part.mp4")
    out = av.open(str(tmp), "w")
    stream = None
    for k in range(n):
        T = start + k / FPS
        a, b = left.at(T), right.at(T + off)
        if a is None or b is None:
            out.close()
            tmp.unlink(missing_ok=True)
            raise RuntimeError(f"could not read frames for the side-by-side video at {T:.2f} s")
        img = np.ascontiguousarray(np.hstack([a, b])[:, :, ::-1])         # BGR to RGB
        if stream is None:
            stream = out.add_stream("libx264", rate=FPS)
            stream.width, stream.height, stream.pix_fmt = img.shape[1], img.shape[0], "yuv420p"
            stream.options = {"crf": "25", "preset": "fast"}
            sound = out.add_stream("aac", rate=ref.sr) if ref.audio is not None else None
            if sound is not None:
                sound.layout = "mono"
        f = av.VideoFrame.from_ndarray(img, format="rgb24")
        f.pts, f.time_base = k, Fraction(1, FPS)
        for packet in stream.encode(f):
            out.mux(packet)
    for packet in stream.encode():
        out.mux(packet)
    if sound is not None:
        y = np.zeros(int(round(n / FPS * ref.sr)), np.float32)               # silence where the reference has no sound
        first = int(round(start * ref.sr))
        src = np.asarray(ref.audio, np.float32)[max(0, first):max(0, first) + len(y)]
        y[max(0, -first):max(0, -first) + len(src)] = src[:len(y) - max(0, -first)]
        done = 0
        for i in range(0, len(y), 1024):
            chunk = y[i:i + 1024]
            fr = av.AudioFrame.from_ndarray(chunk[None, :], format="fltp", layout="mono")
            fr.sample_rate, fr.pts, fr.time_base = ref.sr, done, Fraction(1, ref.sr)
            done += len(chunk)
            for packet in sound.encode(fr):
                out.mux(packet)
        for packet in sound.encode():
            out.mux(packet)
    out.close()
    tmp.replace(path)
    return path


# ---------------------------------------------------------------- the page
def entry(dc, result, ref_video, lrn_video, ref, lrn, page_folder):
    """Make one trainee's side-by-side video and return the trainee's entry in the page data."""
    off = music_offset(result)
    card_list = cards(dc, result, off)
    start, end = clip_range(ref.times, lrn.times, card_list, off)
    flip = mirrored(result)
    print(f"  side-by-side video: {end - start:.1f} s" + (" (trainee flipped: danced as a mirror image)" if flip else ""))
    write_sbs(ref_video, lrn_video, ref, lrn, start, end, off, flip, Path(page_folder) / "sbs" / f"{lrn.name}.mp4")
    return dict(name=lrn.name, file=f"sbs/{lrn.name}.mp4", mirror=flip, off=round(off, 3), begins=start, ends=end,
                music=result["music_offset"] is not None, counts=counts(card_list), cards=card_list)


def write_page(page_folder, grader, reference_name, entries, failed):
    """data.js and index.html. `failed` lists (name, reason) for videos that could not be graded."""
    page_folder = Path(page_folder)
    page_folder.mkdir(parents=True, exist_ok=True)
    data = dict(grader=grader, reference=reference_name, trainees=entries, failed=[dict(name=n, reason=r) for n, r in failed])
    (page_folder / "data.js").write_text("window.DATA = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    shutil.copyfile(TEMPLATE, page_folder / "index.html")
    return page_folder / "index.html"
