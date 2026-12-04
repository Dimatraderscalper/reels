"""Гала, шаг 1: трекинг рук, позы и силуэта человека в видео Димы.

    $VENV/bin/python track.py in.mp4 WORK

WORK/frames/f0000.jpg …  — кадры (ширина 1080, вертикаль как в исходнике)
WORK/person/f0000.png …  — маска человека (0..255), чтобы он проходил ПЕРЕД окнами
WORK/track.json          — fps, размер, по кадрам: руки (21 точка) и поза (33 точки)
"""
import json, os, sys
import cv2
import numpy as np
import mediapipe as mp

video, work = sys.argv[1], sys.argv[2]
os.makedirs(f"{work}/frames", exist_ok=True)
os.makedirs(f"{work}/person", exist_ok=True)

cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
hands = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=2, model_complexity=1,
                                 min_detection_confidence=0.4, min_tracking_confidence=0.4)
pose = mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1, enable_segmentation=True,
                               min_detection_confidence=0.5, min_tracking_confidence=0.5)
selfie = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0)

out = []
i = 0
W = H = None
while True:
    ok, im = cap.read()
    if not ok:
        break
    if W is None:
        h0, w0 = im.shape[:2]
        W = 1080 if w0 >= 1080 else w0 - (w0 % 2)
        H = int(round(h0 * W / w0 / 2) * 2)
    if im.shape[1] != W:
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    rec = {"hands": [], "pose": None}
    r = hands.process(rgb)
    if r.multi_hand_landmarks:
        for lm, hd in zip(r.multi_hand_landmarks, r.multi_handedness):
            rec["hands"].append({"lm": [[p.x * W, p.y * H, p.z * W] for p in lm.landmark],
                                 "score": hd.classification[0].score})
    p = pose.process(rgb)
    if p.pose_landmarks:
        rec["pose"] = [[q.x * W, q.y * H, q.z * W, q.visibility] for q in p.pose_landmarks.landmark]
    if p.segmentation_mask is not None:
        m = p.segmentation_mask
    else:
        m = selfie.process(rgb).segmentation_mask
    cv2.imwrite(f"{work}/person/f{i:04d}.png", np.uint8(np.clip(m, 0, 1) * 255))
    cv2.imwrite(f"{work}/frames/f{i:04d}.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])
    out.append(rec)
    i += 1

json.dump({"fps": fps, "w": W, "h": H, "frames": out}, open(f"{work}/track.json", "w"))
nh = sum(1 for r in out if r["hands"]); npz = sum(1 for r in out if r["pose"])
print(f"track: {i} кадров, {fps:.2f} fps, {W}x{H}; руки в {nh}, поза в {npz} кадрах")
