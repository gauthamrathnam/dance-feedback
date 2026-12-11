"""First test run: person detection + pose estimation on one dance clip.

Usage:
    python pose_test.py IMG_1457.mov
    python pose_test.py IMG_1457.mov --step 2      # every 2nd frame (faster)

Outputs (written next to the video):
    <name>_keypoints.npy   array of shape (frames, 17, 3) -> x, y, confidence
    <name>_overlay.jpg     skeleton drawn on a middle frame (Figure 1)
    <name>_overlay.mp4     skeleton drawn on every processed frame
and prints clip stats, seconds per frame for each model, and confidence per joint.
"""
import argparse
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor, RTDetrForObjectDetection, VitPoseForPoseEstimation

DETECTOR_ID = "PekingU/rtdetr_r50vd_coco_o365"
POSE_ID = "usyd-community/vitpose-base-simple"

JOINTS = ["nose", "left_eye", "right_eye", "left_ear", "right_ear",
          "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
          "left_wrist", "right_wrist", "left_hip", "right_hip",
          "left_knee", "right_knee", "left_ankle", "right_ankle"]
BONES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12),
         (11, 13), (13, 15), (12, 14), (14, 16)]


def load_models():
    det_proc = AutoProcessor.from_pretrained(DETECTOR_ID)
    det = RTDetrForObjectDetection.from_pretrained(DETECTOR_ID).eval()
    pose_proc = AutoProcessor.from_pretrained(POSE_ID)
    pose = VitPoseForPoseEstimation.from_pretrained(POSE_ID).eval()
    return det_proc, det, pose_proc, pose


def find_person(image, det_proc, det):
    """Return the largest 'person' box as [x, y, width, height], or None."""
    inputs = det_proc(images=image, return_tensors="pt")
    with torch.inference_mode():
        out = det(**inputs)
    res = det_proc.post_process_object_detection(
        out, target_sizes=torch.tensor([(image.height, image.width)]), threshold=0.3)[0]
    best, best_area = None, 0.0
    for label, box in zip(res["labels"], res["boxes"]):
        if det.config.id2label.get(int(label), "").lower() != "person":
            continue
        x1, y1, x2, y2 = box.tolist()
        area = (x2 - x1) * (y2 - y1)
        if area > best_area:
            best, best_area = [x1, y1, x2 - x1, y2 - y1], area
    return best


def find_pose(image, box, pose_proc, pose):
    """Return a (17, 3) array of x, y, confidence for the person in the box."""
    boxes = [np.array([box], dtype=np.float32)]
    inputs = pose_proc(image, boxes=boxes, return_tensors="pt")
    with torch.inference_mode():
        out = pose(**inputs)
    person = pose_proc.post_process_pose_estimation(out, boxes=boxes)[0][0]
    xy = person["keypoints"].numpy()
    conf = person["scores"].numpy().reshape(-1, 1)
    return np.hstack([xy, conf])


def draw(frame, kp, min_conf=0.3):
    out = frame.copy()
    t = max(2, frame.shape[0] // 400)
    for a, b in BONES:
        if kp[a, 2] >= min_conf and kp[b, 2] >= min_conf:
            cv2.line(out, tuple(map(int, kp[a, :2])), tuple(map(int, kp[b, :2])), (0, 255, 0), t)
    for x, y, c in kp:
        if c >= min_conf:
            cv2.circle(out, (int(x), int(y)), t * 2, (0, 0, 255), -1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--step", type=int, default=1, help="process every Nth frame")
    args = ap.parse_args()

    path = Path(args.video)
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise SystemExit(f"Could not open {path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    size = None
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print("Loading models (first run downloads about 520 MB)...")
    det_proc, det, pose_proc, pose = load_models()

    keypoints, frames_kept = [], []
    det_time = pose_time = 0.0
    missed = 0
    writer = None
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        size = (frame.shape[1], frame.shape[0])
        if i % args.step == 0:
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            t0 = time.perf_counter()
            box = find_person(image, det_proc, det)
            t1 = time.perf_counter()
            if box is None:                      # no person found: use the whole frame
                missed += 1
                box = [0, 0, image.width, image.height]
            kp = find_pose(image, box, pose_proc, pose)
            t2 = time.perf_counter()
            det_time += t1 - t0
            pose_time += t2 - t1
            keypoints.append(kp)
            frames_kept.append(i)
            drawn = draw(frame, kp)
            if writer is None:
                h, w = frame.shape[:2]
                writer = cv2.VideoWriter(str(path.with_name(path.stem + "_overlay.mp4")),
                                         cv2.VideoWriter_fourcc(*"mp4v"), fps / args.step, (w, h))
            writer.write(drawn)
            if len(keypoints) == max(1, (total // args.step) // 2):
                cv2.imwrite(str(path.with_name(path.stem + "_overlay.jpg")), drawn)
            if len(keypoints) % 25 == 0:
                print(f"  {len(keypoints)} frames done")
        i += 1
    cap.release()
    if writer is not None:
        writer.release()
    if not keypoints:
        raise SystemExit("No frames were read from the video.")

    kps = np.stack(keypoints)
    np.save(path.with_name(path.stem + "_keypoints.npy"), kps)
    n = len(kps)

    print("\n--- Clip stats ---")
    print(f"frames in file: {i}   processed: {n}   fps: {fps:.2f}   duration: {i / fps:.2f} s")
    print(f"frame size as read (width x height): {size[0]} x {size[1]}")
    print(f"keypoint array shape: {kps.shape}")
    print(f"frames where no person was detected: {missed}")
    print("\n--- Speed ---")
    print(f"detector: {det_time / n:.3f} s/frame   pose: {pose_time / n:.3f} s/frame")
    print(f"total model time: {det_time + pose_time:.1f} s   detector share: {det_time / (det_time + pose_time):.0%}")
    print("\n--- Confidence per joint (mean, and share of frames below 0.5) ---")
    for j, name in enumerate(JOINTS):
        c = kps[:, j, 2]
        print(f"{name:15s} mean {c.mean():.2f}   below 0.5: {(c < 0.5).mean():.0%}")


if __name__ == "__main__":
    main()
