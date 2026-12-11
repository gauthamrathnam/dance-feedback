"""Draw the skeleton plus a live confidence panel on every frame.

Uses the saved keypoints, so the models are not run again.
Usage: python confidence_overlay.py IMG_1457.mov IMG_1457_keypoints.npy
Output: <name>_confidence.mp4
"""
import sys
from pathlib import Path
import cv2
import numpy as np

JOINTS = ["nose", "left_eye", "right_eye", "left_ear", "right_ear",
          "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
          "left_wrist", "right_wrist", "left_hip", "right_hip",
          "left_knee", "right_knee", "left_ankle", "right_ankle"]
BONES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12),
         (11, 13), (13, 15), (12, 14), (14, 16)]


def colour(c):
    """Green at confidence 1, yellow at 0.5, red at 0 (BGR)."""
    c = float(np.clip(c, 0, 1))
    return (0, int(255 * min(1, 2 * c)), int(255 * min(1, 2 * (1 - c))))


def main():
    video, kp_path = Path(sys.argv[1]), sys.argv[2]
    kps = np.load(kp_path)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    out_path = video.with_name(video.stem + "_confidence.mp4")
    writer = None
    i = 0
    while i < len(kps):
        ok, frame = cap.read()
        if not ok:
            break
        kp = kps[i]
        h, w = frame.shape[:2]
        t = max(2, h // 400)
        for a, b in BONES:
            cv2.line(frame, tuple(map(int, kp[a, :2])), tuple(map(int, kp[b, :2])),
                     colour(min(kp[a, 2], kp[b, 2])), t)
        for x, y, c in kp:
            cv2.circle(frame, (int(x), int(y)), t * 2, colour(c), -1)
            cv2.circle(frame, (int(x), int(y)), t * 2, (0, 0, 0), 1)
        # confidence panel, top-left
        row, pad, bar_w = h // 55, h // 100, w // 5
        scale = row / 38
        pw, ph = int(w * 0.52), row * (len(JOINTS) + 2) + pad
        panel = frame[pad:pad + ph, pad:pad + pw]
        frame[pad:pad + ph, pad:pad + pw] = (panel * 0.35).astype(np.uint8)
        cv2.putText(frame, f"confidence   t = {i / fps:4.2f} s", (pad * 2, pad + row),
                    cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 2, cv2.LINE_AA)
        for j, name in enumerate(JOINTS):
            y = pad + row * (j + 2)
            c = float(np.clip(kp[j, 2], 0, 1))
            cv2.putText(frame, name, (pad * 2, y + row // 3), cv2.FONT_HERSHEY_SIMPLEX,
                        scale * 0.85, (255, 255, 255), 1, cv2.LINE_AA)
            x0 = pad + int(pw * 0.42)
            cv2.rectangle(frame, (x0, y - row // 3), (x0 + bar_w, y + row // 3), (90, 90, 90), 1)
            cv2.rectangle(frame, (x0, y - row // 3), (x0 + int(bar_w * c), y + row // 3), colour(c), -1)
            cv2.putText(frame, f"{c:.2f}", (x0 + bar_w + pad, y + row // 3), cv2.FONT_HERSHEY_SIMPLEX,
                        scale * 0.85, (255, 255, 255), 1, cv2.LINE_AA)
        if writer is None:
            writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        writer.write(frame)
        i += 1
    cap.release()
    writer.release()
    print("wrote", out_path, "frames:", i)


if __name__ == "__main__":
    main()
