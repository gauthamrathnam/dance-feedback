"""Web videos and page data for every dancer of dance 1: the five earlier learners and the two new clips.

Usage:  python split_all.py OUT_FOLDER
Writes  OUT_FOLDER/ref.mp4, one mp4 per dancer, and OUT_FOLDER/data.json
"""
import json, sys
from fractions import Fraction
from pathlib import Path

import av
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from dancefb import run, compare                    # noqa: E402
from dancefb.dances import load_dance               # noqa: E402
from dancefb.tracks import load_track               # noqa: E402

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
H = 640                                             # height of the web video
MARGIN = 1.0                                        # seconds kept before and after the dance
ARM_LEG = {"left arm": [5, 7, 9], "right arm": [6, 8, 10], "left leg": [11, 13, 15], "right leg": [12, 14, 16]}
LIMB = {"left upper arm": [5, 7], "left forearm": [7, 9], "right upper arm": [6, 8], "right forearm": [8, 10],
        "left thigh": [11, 13], "left shin": [13, 15], "right thigh": [12, 14], "right shin": [14, 16],
        "left elbow": [5, 7, 9], "right elbow": [6, 8, 10], "left knee": [11, 13, 15], "right knee": [12, 14, 16]}
SWAP = list(compare.SWAP_KEYPOINTS)


def video_file(name):
    return next(p for p in (ROOT / "data" / "videos").iterdir() if p.stem == name and p.suffix.lower() in (".mov", ".mp4"))


def write_video(track, t0, t1, path, sound):
    """Frames of the track between t0 and t1 as an H.264 file whose clock starts at the first kept frame."""
    keep = [i for i, t in enumerate(track.times) if t0 <= t <= t1]
    if path.exists():
        return keep
    cap = cv2.VideoCapture(str(video_file(track.name)))
    out = av.open(str(path), "w")
    stream = None
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok or i > keep[-1]:
            break
        if i >= keep[0]:
            h, w = frame.shape[:2]
            W = int(round(w * H / h / 2)) * 2
            if stream is None:
                stream = out.add_stream("libx264", rate=30)
                stream.width, stream.height, stream.pix_fmt = W, H, "yuv420p"
                stream.options = {"crf": "27", "preset": "slow"}
                stream.codec_context.time_base = Fraction(1, 1000)
                if sound:
                    audio = out.add_stream("aac", rate=track.sr)
                    audio.layout = "mono"
            small = cv2.cvtColor(cv2.resize(frame, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
            f = av.VideoFrame.from_ndarray(small, format="rgb24")
            f.pts = int(round((track.times[i] - track.times[keep[0]]) * 1000)); f.time_base = Fraction(1, 1000)
            for packet in stream.encode(f):
                out.mux(packet)
        i += 1
    cap.release()
    for packet in stream.encode():
        out.mux(packet)
    if sound:
        y = np.asarray(track.audio, dtype=np.float32)
        y = y[int(track.times[keep[0]] * track.sr):int(track.times[keep[-1]] * track.sr)]
        done = 0
        for start in range(0, len(y), 1024):
            chunk = y[start:start + 1024]
            a = av.AudioFrame.from_ndarray(chunk[None, :], format="fltp", layout="mono")
            a.sample_rate = track.sr; a.pts = done; a.time_base = Fraction(1, track.sr); done += len(chunk)
            for packet in audio.encode(a):
                out.mux(packet)
        for packet in audio.encode():
            out.mux(packet)
    out.close()
    return keep


def points(track, keep):
    k = track.keypoints[keep]
    xy = np.stack([k[:, :, 0] / track.width, k[:, :, 1] / track.height], axis=2)
    return [round(float(track.times[i] - track.times[keep[0]]), 3) for i in keep], np.round(xy, 3).tolist()


def joints(names, table, swap):
    js = sorted({j for name in names for key, value in table.items() if key in name for j in value})
    return sorted(SWAP[j] for j in js) if swap else js


def why(row):
    if row["label"] == "not filmed":
        return "not on the video"
    return compare.detail(row)


dance = load_dance("dance1"); ref = dance.reference_track()
keep = write_video(ref, -1, 1e9, OUT / "ref.mp4", sound=True)
ta, ka = points(ref, keep)
data = dict(ref=dict(file="ref.mp4", t=ta, k=ka), videos=[])

people = [(f"{w.id} · {w.track}", w.track, w.camera, w.id in ("L3", "L4", "L5")) for w in dance.learners] + \
         [("IMG_1540", "IMG_1540", None, False), ("IMG_1541", "IMG_1541", None, False), ("V1 · IMG_1549 (validation)", "IMG_1549", None, True)]
for shown, name, camera, blind in people:
    lrn = load_track(name); res = {}
    for g in ("living", "onelimb", "corridor"):
        dc = run.grader(g)
        res[g], R, L = run.grade_pair(dc, ref, lrn, dc.read_marks(dance.marks_path()), dance.reference_camera, camera)
    og, el = res["living"], res["corridor"]
    assert og["reference_mirrored"] == el["reference_mirrored"] and og["learner_flipped"] == el["learner_flipped"]
    swap_ref, swap_her = bool(og["reference_mirrored"]), bool(og["learner_flipped"])
    music = og["music_offset"]                                   # her clock minus the reference's, by the music alone
    ends = [row["learner_span"][1] for r in res.values() for row in r["rows"] if row.get("learner_span")]
    keep = write_video(lrn, max(0.0, music - MARGIN), max([music + ref.times[-1]] + ends) + MARGIN, OUT / f"{name}.mp4", sound=False)
    start = float(lrn.times[keep[0]]); last = float(lrn.times[keep[-1]])
    tb, kb = points(lrn, keep)
    off = music - start                                          # clip time of the dancer = reference time + off

    def clip(span):
        return None if span is None else [round(min(max(span[0], start), last) - start, 2), round(min(max(span[1], start), last) - start, 2)]

    def side(row, kind):
        if row is None:
            return None
        one = row.get("one_limb") or {}
        named = [limb for limb in LIMB if row["label"] == "wrong" and limb in compare.detail(row)] if kind != "og" else []
        watch = row["parts"] if (not named and row["label"] not in ("correct", "not filmed")) else []
        if kind == "og":
            watch, named = (row["parts"] if row["label"] not in ("correct", "not filmed") else []), []
        text = why(row)
        if kind == "ol" and one.get("carried"):
            named = named + one["carried"]
            text = (text + "; " if text else "") + ", ".join(one["carried"]) + " still off: same mistake as the move before, not flagged again"
        top = None
        if kind == "ol" and one.get("off"):
            ok = [(deg, limb) for deg, limb in zip(one["off"], compare.LIMB_NAMES) if limb not in one["not_judged"]]
            if ok:
                deg, limb = max(ok); top = dict(limb=limb, deg=round(deg), limit=50, skipped=bool(one.get("skipped")))
        return dict(top=top, label=row["label"], why=text, span=None if row.get("learner_span") is None else [round(x, 2) for x in row["learner_span"]],
                    ja=joints(watch + named, {**ARM_LEG, **LIMB}, swap_ref), jb=joints(watch + named, {**ARM_LEG, **LIMB}, swap_her))

    by = {g: {r["ref"]: r for r in res[g]["rows"] if r["ref"] is not None} for g in res}
    cards = []
    for n in range(1, 17):
        og_row, ol_row, el_row = by["living"].get(n), by["onelimb"].get(n), by["corridor"].get(n)
        base = og_row or el_row
        span = (og_row and og_row.get("learner_span")) or (el_row and el_row.get("learner_span"))
        cards.append(dict(n=n, a=[round(x, 2) for x in base["ref_span"]], b=clip(span), her=None if span is None else [round(x, 2) for x in span],
                          og=side(og_row, "og"), ol=side(ol_row, "ol"), el=side(el_row, "el")))
    extras = []
    for g, key in (("living", "og"), ("onelimb", "ol"), ("corridor", "el")):
        for r in res[g]["rows"]:
            if r["ref"] is not None:
                continue
            same = next((e for e in extras if abs(e["her"][0] - r["learner_span"][0]) < 0.15 and abs(e["her"][1] - r["learner_span"][1]) < 0.15), None)
            if same is None:
                b = clip(r["learner_span"])
                same = dict(n=None, a=[round(max(0.0, b[0] - off), 2), round(max(0.0, b[1] - off), 2)], b=b,
                            her=[round(x, 2) for x in r["learner_span"]], og=None, ol=None, el=None)
                extras.append(same)
            same[key] = dict(label="extra", why="a stop that is not in the reference", span=same["her"], ja=[], jb=[])
    cards = sorted(cards + extras, key=lambda c: (c["a"][0], c["n"] is None))
    data["videos"].append(dict(name=shown, file=f"{name}.mp4", blind=blind, mirror=swap_ref != swap_her, off=round(off, 3), begins=round(start, 2),
                               lag=round(og["lag"], 2), counts={g: run.counts(res[g]) for g in res}, t=tb, k=kb, cards=cards))
    print(name, "clip", round(start, 2), "to", round(last, 2), "off", round(off, 3), "mirror", swap_ref != swap_her, "cards", len(cards))

(OUT / "data.json").write_text(json.dumps(data, separators=(",", ":")))
for p in sorted(OUT.iterdir()):
    print(p.name, p.stat().st_size)
