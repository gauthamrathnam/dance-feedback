"""Lesson 2: making two dancers comparable.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson02.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from dancefb import compare
from dancefb.tracks import load_track

ref = load_track("IMG_1457")
frame = 100
xy = ref.keypoints[frame, :, :2]          # x and y of all 17 joints in one frame

# 1. Measure from the hips, in torso lengths
hips = (xy[11] + xy[12]) / 2              # the point halfway between the two hip joints
shoulders = (xy[5] + xy[6]) / 2
torso = np.linalg.norm(shoulders - hips)  # length of the line from hips to shoulders, in pixels
wrist = (xy[9] - hips) / torso
print(f"hips at {hips.round(0)} pixels, torso {torso:.0f} pixels long")
print("left wrist measured from the hips, in torso lengths:", wrist.round(2))

# The tool does the same for every frame (it also smooths, and uses the usual torso length of the whole video)
dancer = compare.Dancer(ref.keypoints, ref.times)
print("the tool's value for the same thing:                ", dancer.P[frame, 9].round(2))

# 2. Where a limb points: a direction of length 1
forearm = xy[9] - xy[7]                   # from the left elbow (7) to the left wrist (9)
direction = forearm / np.linalg.norm(forearm)
print("\nleft forearm points along", direction.round(2), "(x to the right, y DOWN)")
print("the tool's value:         ", dancer.limb_dir[frame, 1].round(2), " (limb 1 is the", compare.LIMB_NAMES[1] + ")")

# 3. The angle between two directions, which is how two poses are compared
other = np.array([0.0, -1.0])             # straight up
angle = np.degrees(np.arccos(np.clip(direction @ other, -1, 1)))
print(f"angle between the forearm and straight up: {angle:.0f} degrees")

# 4. Why the torso is the ruler: people stand at different distances from the camera
print("\ntorso length in pixels:")
for name, who in (("IMG_1457", "reference"), ("IMG_1462", "learner 1"), ("IMG_8180", "learner 5")):
    k = load_track(name).keypoints
    length = np.median(np.linalg.norm((k[:, 5, :2] + k[:, 6, :2]) / 2 - (k[:, 11, :2] + k[:, 12, :2]) / 2, axis=1))
    print(f"    {who:10s} {length:4.0f}")
