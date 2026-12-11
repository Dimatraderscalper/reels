"""Hand matte v5: physical colour-projection alpha against the aligned clean plate (correct for motion blur:
a half-blurred finger gets alpha 0.5, not a lumpy seg blob), seg only says WHERE the hand is + fills the interior."""
import cv2, numpy as np
from matte4 import *          # ALIGN, PL, KEY_FROM, guided_seg, load_seg, key_alpha
import matte4 as M4
PLF = cv2.GaussianBlur(PL, (0, 0), 1.0).astype(np.float32)

def nconv(img, w, sig):
    num = cv2.GaussianBlur(img * (w[..., None] if img.ndim == 3 else w), (0, 0), sig)
    den = cv2.GaussianBlur(w, (0, 0), sig)[..., None] if img.ndim == 3 else cv2.GaussianBlur(w, (0, 0), sig)
    return num / np.maximum(den, 1e-4)

LMAX = cv2.dilate(cv2.cvtColor(PL, cv2.COLOR_BGR2LAB)[..., 0], np.ones((5, 5), np.uint8)).astype(np.float32)
def proj_alpha(i, im, x0, y0, bw, bh, gs):
    """alpha along lightness: (L - brightest wall nearby) / (local skin L - brightest wall nearby).
    A motion-blurred finger over the dark wall gets its true partial coverage; wall texture can't exceed its own max."""
    Mx = np.array(ALIGN[i]).reshape(2, 3).copy(); Mx[:, 2] -= [x0, y0]; Mx[:, :2] *= 2.0
    Lw = cv2.warpAffine(LMAX, Mx, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) + 6.0
    L = cv2.GaussianBlur(cv2.cvtColor(im[y0:y0 + bh, x0:x0 + bw], cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32), (0, 0), 1.0)
    core = cv2.erode((gs > 0.9).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
    if core.sum() < 50: return None
    Ls = nconv(L, core, 25.0)                            # local skin lightness, spread over the blur band
    c = Ls - Lw
    ap = np.clip((L - Lw) / np.maximum(c, 1.0), 0, 1)
    w = np.clip((c - 30) / 30, 0, 1)                     # contrast to trust the key (wood desk ~ skin: no)
    return ap, w

def hand_alpha(i, im, x0, y0, bw, bh):
    H, W = im.shape[:2]
    gs = cv2.resize(guided_seg(i, im), (W, H), interpolation=cv2.INTER_LINEAR)[y0:y0 + bh, x0:x0 + bw]
    a = gs
    if i >= KEY_FROM:
        r = proj_alpha(i, im, x0, y0, bw, bh, gs)
        if r is not None:
            ap, w = r
            near = cv2.dilate((gs > 0.2).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (141, 141))).astype(np.float32)
            ap = ap * cv2.GaussianBlur(near, (0, 0), 8)
            # only alpha connected to the hand body (no stray wall specks)
            n_, lab = cv2.connectedComponents((ap > 0.15).astype(np.uint8), connectivity=8)
            ids = np.unique(lab[(gs > 0.5) & (lab > 0)])
            conn = cv2.dilate(np.isin(lab, ids).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
            ap = ap * conn
            interior = cv2.erode((gs > 0.6).astype(np.float32), np.ones((7, 7), np.uint8))
            a = np.maximum(w * ap + (1 - w) * gs, interior)
    core = (a > 0.5).astype(np.uint8)
    if core.any():
        ff = np.pad(core, 1) * 255; m2 = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
        cv2.floodFill(ff, m2, (0, 0), 255); holes = (ff[1:-1, 1:-1] == 0).astype(np.uint8)
        if holes.any():
            bb = cv2.cvtColor(im[y0:y0 + bh, x0:x0 + bw], cv2.COLOR_BGR2LAB)[..., 2]
            n, lab, stt, _ = cv2.connectedComponentsWithStats(holes, 8)
            for k in range(1, n):
                if stt[k, 4] < 6000 and bb[lab == k].mean() > 136: a[lab == k] = 1.0
        dist = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 3)
        a = np.maximum(a, np.clip((dist - 4) / 4, 0, 1))
    if i < KEY_FROM:
        a = cv2.erode(a, np.ones((3, 3), np.uint8)); a = cv2.GaussianBlur(a, (0, 0), 1.4); a = 1 - (1 - a) ** 1.8
    else:
        a = np.clip(cv2.GaussianBlur(a, (0, 0), 0.8), 0, 1); a = 1 - (1 - a) ** 1.25
    return a.astype(np.float32)
