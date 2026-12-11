"""clean plate of the room (half res, reference-frame coords): median of aligned frames with the hand masked out"""
import cv2, numpy as np, json
W_ = "/home/claude/holo/W60"
A = json.load(open(f"{W_}/align.json")); N = len(A); ys = []
for i in range(336, N, 8):
    im = cv2.resize(cv2.imread(f"{W_}/frames/f{i:04d}.jpg"), (540, 960), interpolation=cv2.INTER_AREA).astype(np.float32)
    s = cv2.imread(f"{W_}/seg/f{i:04d}.png"); hand = cv2.dilate(((s[..., 0].astype(int) + s[..., 1]) > 60).astype(np.uint8), np.ones((15, 15), np.uint8))
    M = np.array(A[i]).reshape(2, 3).copy(); M[:, 2] /= 2.0           # ref(half) -> frame(half)
    Mi = cv2.invertAffineTransform(M)
    w = cv2.warpAffine(im, Mi, (540, 960), flags=cv2.INTER_LINEAR, borderValue=np.nan)
    h = cv2.warpAffine(hand, Mi, (540, 960), flags=cv2.INTER_NEAREST, borderValue=1)
    w[h > 0] = np.nan; ys.append(w)
pl = np.nanmedian(np.stack(ys), axis=0); pl = np.where(np.isnan(pl), 0, pl)
cv2.imwrite(f"{W_}/plate_half.png", np.clip(pl, 0, 255).astype(np.uint8))
