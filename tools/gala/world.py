"""Камера-трекинг комнаты: на каждом кадре сдвиг+масштаб фона (без человека) относительно первого кадра.
Нужен, чтобы окно «висело в комнате», а не на экране: python world.py WORK → WORK/world.json"""
import sys, json, glob, cv2, numpy as np
work = sys.argv[1]
fs = sorted(glob.glob(f"{work}/frames/f*.jpg"))
def gray(i):
    g = cv2.imread(fs[i], 0); s = 540 / g.shape[1]
    return cv2.resize(g, None, fx=s, fy=s), s
def bgmask(i, shape):
    try:
        m = cv2.imread(f"{work}/person/f{i:04d}.png", 0); m = cv2.resize(m, shape[::-1])
        return np.uint8(cv2.dilate(m, np.ones((25, 25), np.uint8)) < 90) * 255
    except Exception: return None
T = [np.eye(3)]; pg, s = gray(0)
for i in range(1, len(fs)):
    g, _ = gray(i); M = np.eye(3)
    pts = cv2.goodFeaturesToTrack(pg, 400, 0.01, 8, mask=bgmask(i - 1, pg.shape))
    if pts is not None and len(pts) >= 8:
        nx, st, _ = cv2.calcOpticalFlowPyrLK(pg, g, pts, None)
        a, b = pts[st[:, 0] == 1], nx[st[:, 0] == 1]
        if len(a) >= 8:
            A, _ = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=2)
            if A is not None: M = np.vstack([A, [0, 0, 1]])
    T.append(M @ T[-1]); pg = g
out = []
for M in T:
    sc = float(np.sqrt(abs(np.linalg.det(M[:2, :2]))))
    out.append([float(M[0, 2] / s), float(M[1, 2] / s), sc, float(M[0, 0]), float(M[0, 1]), float(M[1, 0]), float(M[1, 1])])
json.dump(out, open(f"{work}/world.json", "w")); print("world:", len(out), "кадров; сдвиг до", int(max(abs(o[0]) for o in out)), "px")
