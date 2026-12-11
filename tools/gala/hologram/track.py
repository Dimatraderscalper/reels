"""Hands (21 pts) + camera motion of the room, per frame.
   python track.py WORK  -> WORK/track.json"""
import sys, json, glob, cv2, numpy as np
import mediapipe as mp

work = sys.argv[1]
fs = sorted(glob.glob(f"{work}/frames/f*.jpg"))
hands = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=2, model_complexity=1,
                                 min_detection_confidence=0.45, min_tracking_confidence=0.45)
S = 0.5  # world tracking scale
out, T = [], [np.eye(3)]
prev_g = prev_m = None
for i, f in enumerate(fs):
    im = cv2.imread(f)
    H, W = im.shape[:2]
    r = hands.process(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    hs = []
    if r.multi_hand_landmarks:
        for lm, hd in zip(r.multi_hand_landmarks, r.multi_handedness):
            hs.append({"lm": [[p.x * W, p.y * H, p.z * W] for p in lm.landmark],
                       "score": hd.classification[0].score, "label": hd.classification[0].label})
    out.append({"hands": hs})
    g = cv2.cvtColor(cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    m = np.full(g.shape, 255, np.uint8)
    for h in hs:
        a = np.array(h["lm"])[:, :2] * S
        hull = cv2.convexHull(a.astype(np.int32))
        cv2.fillConvexPoly(m, hull, 0)
        # forearm towards bottom/right edge
        w0, mc = a[0], a[9]
        v = w0 - mc; v = v / (np.linalg.norm(v) + 1e-6)
        cv2.line(m, tuple(int(x) for x in w0), tuple(int(x) for x in w0 + v * 900), 0, int(np.linalg.norm(a[5] - a[17]) * 2.2 + 30))
    m = cv2.erode(m, np.ones((41, 41), np.uint8))
    M = np.eye(3)
    if prev_g is not None:
        pts = cv2.goodFeaturesToTrack(prev_g, 500, 0.01, 7, mask=prev_m)
        if pts is not None and len(pts) >= 10:
            nx, st, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, pts, None, winSize=(21, 21), maxLevel=4)
            ok = st[:, 0] == 1
            if ok.sum() >= 10:
                A, inl = cv2.estimateAffinePartial2D(pts[ok], nx[ok], method=cv2.RANSAC, ransacReprojThreshold=1.5)
                if A is not None:
                    A[:, 2] /= S
                    M = np.vstack([A, [0, 0, 1]])
        T.append(M @ T[-1])
    prev_g, prev_m = g, m
    if i % 100 == 0:
        print(i, len(hs), flush=True)
world = [[float(x) for x in Mt[:2].ravel()] for Mt in T]
json.dump({"fps": 30.0, "w": W, "h": H, "frames": out, "world": world}, open(f"{work}/track.json", "w"))
print("done", len(out), "hands in", sum(1 for o in out if o["hands"]))
