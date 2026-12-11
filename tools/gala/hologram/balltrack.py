"""track the pinch contact point (ball anchor) from the pinch frame to the release frame with LK features on the fingertips"""
import cv2, numpy as np, json, sys
W_ = "/home/claude/holo/W60"
F0, F1 = int(sys.argv[1]), int(sys.argv[2]); P0 = np.float32([float(sys.argv[3]), float(sys.argv[4])])
def gray(i): return cv2.cvtColor(cv2.imread(f"{W_}/frames/f{i:04d}.jpg"), cv2.COLOR_BGR2GRAY)
def seg(i):
    s = cv2.imread(f"{W_}/seg/f{i:04d}.png"); m = (s[..., 0].astype(int) + s[..., 1]) > 128
    return cv2.resize(m.astype(np.uint8), (1080, 1920), interpolation=cv2.INTER_NEAREST)
def detect(g, p, i):
    m = np.zeros_like(g); cv2.circle(m, (int(p[0]), int(p[1])), 70, 255, -1); m &= (seg(i) * 255)
    pts = cv2.goodFeaturesToTrack(g, 60, 0.01, 5, mask=m, blockSize=7)
    return pts.reshape(-1, 2) if pts is not None else np.zeros((0, 2), np.float32)
lk = dict(winSize=(31, 31), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))
p = P0.copy(); g0 = gray(F0); pts = detect(g0, p, F0); out = {F0: p.tolist()}
for i in range(F0 + 1, F1 + 1):
    g1 = gray(i)
    if len(pts) < 12: pts = detect(g0, p, i - 1)
    n1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts.reshape(-1, 1, 2), None, **lk)
    b0, st2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, n1, None, **lk)
    fb = np.linalg.norm(b0.reshape(-1, 2) - pts, axis=1)
    ok = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 1.0)
    a, b = pts[ok], n1.reshape(-1, 2)[ok]
    if len(a) >= 6:
        M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        p = (M[:, :2] @ p + M[:, 2]).astype(np.float32)
        keep = inl.ravel() == 1; pts = b[keep]
        # keep features near the anchor only
        pts = pts[np.linalg.norm(pts - p, axis=1) < 90]
    else:
        pts = detect(g1, p, i)
    out[i] = p.tolist(); g0 = g1
    if i % 20 == 0: print(i, p.round(1), len(pts), flush=True)
json.dump(out, open(f"{W_}/ball_track.json", "w"))
