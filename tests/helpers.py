"""Shared by the tests: compare two results, and load the things every test needs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dancefb import run  # noqa: E402
from dancefb.dances import load_dance  # noqa: E402

LEARNERS = ["L1", "L2", "L3", "L4", "L5"]
# keys that describe how a run was started, not what the grading found
RUN_KEYS = {"cameras", "camera", "music_match", "learner_flipped"}


def plain(result):
    """A result as plain JSON data (NumPy numbers become ordinary floats), without the run keys."""
    data = json.loads(json.dumps(result, default=float))
    return {k: v for k, v in data.items() if k not in RUN_KEYS}


def differences(new, old, tol=1e-4, path=""):
    """Every place where two results differ, as a list of readable lines. Numbers may differ by up to `tol`."""
    out = []
    if isinstance(new, dict) and isinstance(old, dict):
        for key in sorted(set(new) | set(old)):
            if key not in new or key not in old:
                out.append(f"{path}/{key}: only in the {'new' if key in new else 'old'} result")
            else:
                out += differences(new[key], old[key], tol, f"{path}/{key}")
    elif isinstance(new, list) and isinstance(old, list):
        if len(new) != len(old):
            out.append(f"{path}: {len(new)} items, was {len(old)}")
        else:
            for i, (a, b) in enumerate(zip(new, old)):
                out += differences(a, b, tol, f"{path}[{i}]")
    elif isinstance(new, (int, float)) and isinstance(old, (int, float)) and not isinstance(new, bool) and not isinstance(old, bool):
        if abs(new - old) > tol:
            out.append(f"{path}: {new} was {old}")
    elif new != old:
        out.append(f"{path}: {new!r} was {old!r}")
    return out


__all__ = ["ROOT", "LEARNERS", "run", "load_dance", "plain", "differences"]
