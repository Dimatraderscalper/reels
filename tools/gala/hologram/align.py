"""Drift-free room alignment for frames >= START: ECC (euclidean) of each frame to reference frame REF,
on blurred half-res images, hands masked out. Output WORK/align.json: list of 2x3 (ref -> frame) in full-res px.
Frames < START use the chained LK transforms from track.json."""
import sys, json, glob, cv2, numpy as np
work = sys.argv[1]; REF = 480; START = 280
T = json.load(open(f"{work}/track.json")); FR = T["frames"]; N = len(FR)
S = 0.5
def load(i):
    g = cv2.imread(f"{work}/frames/f{i:04d}.jpg", 0)
    g = cv2.resize(g, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(g, (0, 0), 3.0).astype(np.float32)
def mask(i, shape):
    m = np.zeros(shape, np.uint8)
    h, w = shape
    m[:, : int(w * 0.30)] = 255
    m[: int(h * 0.07), :] = 255
    m[int(h * 0.52): int(h * 0.62), : int(w * 0.55)] = 255  # wood strip left part
    for hd in FR[i]["hands"]:
        a = np.array(hd["lm"])[:, :2] * S
        cv2.fillConvexPoly(m, cv2.convexHull(a.astype(np.int32)), 0)
        w0, mc = a[0], a[9]; v = w0 - mc; v /= np.linalg.norm(v) + 1e-6
        cv2.line(m, tuple(int(x) for x in w0), tuple(int(x) for x in w0 + v * 900), 0, int(np.linalg.norm(a[5] - a[17]) * 2.5 + 30))
    return cv2.erode(m, np.ones((15, 15), np.uint8))
ref = load(REF)
crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-5)
res = {}
def run(order):
    W = np.eye(2, 3, dtype=np.float32)
    for i in order:
        g = load(i)
        try:
            _, W2 = cv2.findTransformECC(ref, g, W.copy(), cv2.MOTION_EUCLIDEAN, crit, mask(REF, ref.shape), 5)
            W = W2
        except cv2.error:
            pass
        A = W.astype(np.float64).copy(); A[:, 2] /= S
        res[i] = A
run(range(REF, N)); run(range(REF, START - 1, -1))
# chained transforms for early frames: ref -> i  =  T_i @ inv(T_ref)
Tw = [np.vstack([np.array(m).reshape(2, 3), [0, 0, 1]]) for m in T["world"]]
inv_ref = np.linalg.inv(Tw[REF])
# make chain continuous with ECC at START
corr = np.vstack([res[START], [0, 0, 1]]) @ np.linalg.inv(Tw[START] @ inv_ref)
out = []
for i in range(N):
    if i in res:
        out.append(res[i].ravel().tolist())
    else:
        M = corr @ Tw[i] @ inv_ref
        out.append(M[:2].ravel().tolist())
json.dump(out, open(f"{work}/align.json", "w"))
for i in [0, 60, 100, 140, 165, 240, 400, 800, 1000, 1200]:
    print(i, np.round(np.array(out[i]), 3).tolist())
