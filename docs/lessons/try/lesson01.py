"""Lesson 1: a video as numbers.

Run from the project folder:
    .venv\\Scripts\\python.exe docs\\lessons\\try\\lesson01.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))   # lets Python find the dancefb folder

from dancefb.tracks import load_track

track = load_track("IMG_1457")            # the reference video, already turned into numbers
K = track.keypoints                       # a NumPy array

print("shape of the keypoints array:", K.shape)
print("frames:", K.shape[0], "| joints per frame:", K.shape[1], "| numbers per joint:", K.shape[2])
print("the video lasts", round(track.duration, 2), "seconds")

frame = 100
LEFT_WRIST = 9
x, y, confidence = K[frame, LEFT_WRIST]   # one frame, one joint: three numbers
print(f"frame {frame} is at {track.times[frame]:.2f} s")
print(f"left wrist: x = {x:.0f}, y = {y:.0f} pixels, confidence = {confidence:.2f}")

# Every left-wrist height in the video in one go: all frames (:), joint 9, number 1 (y)
heights = K[:, LEFT_WRIST, 1]
highest = heights.argmin()                # y counts from the TOP, so the smallest y is the highest hand
print(f"the left hand is highest at {track.times[highest]:.2f} s (y = {heights[highest]:.0f})")

# Joints 5 to 16 are the body. Number 2 is the confidence.
unsure = (K[:, 5:, 2] < 0.5).mean()
print(f"body-joint readings the pose model was unsure about: {100 * unsure:.1f}%")
