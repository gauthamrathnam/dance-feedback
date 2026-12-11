"""dances.py: what the tool knows about one dance.

A dance is a folder in data/dances/ holding dance.json and one or more marks files:

    dance.json   which track is the reference, which tracks are learners, which camera filmed each
    marks_*.txt  the choreographer's move boundaries, lines like "3. 1.14-1.62 s"

Nothing in the grading code names a particular dance or video. To add a new dance, add a
folder here; the code does not change.
"""
import json
from dataclasses import dataclass
from pathlib import Path

from .tracks import ROOT, load_track

DANCES = ROOT / "data" / "dances"


@dataclass
class Learner:
    id: str          # short name used in reports, e.g. "L1"
    track: str       # name of the track file, e.g. "IMG_1462"
    camera: str      # "selfie", "rear", or None if nobody knows
    note: str = ""


@dataclass
class Dance:
    name: str
    folder: Path
    reference: str           # name of the reference's track
    reference_camera: str
    marks_file: str          # the marks used unless another file is asked for
    learners: list

    def marks_path(self, file=None):
        return self.folder / (file or self.marks_file)

    def learner(self, learner_id):
        return next(x for x in self.learners if x.id == learner_id)

    def reference_track(self):
        return load_track(self.reference)

    def learner_track(self, learner_id):
        return load_track(self.learner(learner_id).track)


def load_dance(name):
    folder = DANCES / name
    cfg = json.loads((folder / "dance.json").read_text(encoding="utf-8"))
    learners = [Learner(x["id"], x["track"], x.get("camera"), x.get("note", "")) for x in cfg["learners"]]
    return Dance(name, folder, cfg["reference"]["track"], cfg["reference"].get("camera"), cfg["marks"], learners)
