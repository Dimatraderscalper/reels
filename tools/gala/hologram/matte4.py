"""Hand matte v3: neural skin segmentation (robust: where the hand is, also over the tablet and when blurred)
+ clean-plate colour key (precise edges against the wall) + edge-aware refinement. Returns alpha for a bbox."""
import json, cv2, numpy as np

W_ = "/home/claude/holo/W60"
ALIGN = json.load(open(f"{W_}/align.json"))
PL = cv2.imread(f"{W_}/plate_half.png")
PLAB = cv2.cvtColor(PL, cv2.COLOR_BGR2LAB).astype(np.float32)
K5 = np.ones((5, 5), np.uint8)
PSTACK = np.dstack([cv2.dilate(PLAB[..., 0], K5), cv2.dilate(PLAB[..., 1], K5), cv2.erode(PLAB[..., 1], K5),
                    cv2.dilate(PLAB[..., 2], K5), cv2.erode(PLAB[..., 2], K5)])
KEY_FROM = 336

def box(x, r): return cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT)
def guided(I, p, r, eps):
    mI, mp = box(I, r), box(p, r); cIp = box(I * p, r) - mI * mp; vI = box(I * I, r) - mI * mI
    a = cIp / (vI + eps); b = mp - a * mI
    return box(a, r) * I + box(b, r)

NSEG = 2454
def _seg1(i):
    i = min(max(i, 0), NSEG - 1)
    s = cv2.imread(f"{W_}/seg/f{i:04d}.png").astype(np.float32) / 255.0   # B = skin, G = clothes
    if i < KEY_FROM:   # over the tablet the net splits the hand between "skin" and "clothes": take both (sleeve is in front too)
        return np.clip(s[..., 0] + s[..., 1], 0, 1)
    return s[..., 0]
def load_seg(i):
    """temporal median of 5 frames (60 fps): kills one-frame false blobs, no lag on a moving edge"""
    return np.median(np.stack([_seg1(i + k) for k in (-2, -1, 0, 1, 2)]), axis=0)

def guided_seg(i, im):
    sk = load_seg(i)                                   # 960x540
    small = cv2.resize(im, (540, 960), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
    g = 0.55 * np.clip((lab[..., 2] - 118) / 40, 0, 1) + 0.45 * lab[..., 0] / 255.0   # yellowness separates skin from pink screen / grey wall
    p = cv2.GaussianBlur(sk, (0, 0), 1.0)
    q = guided(g, p, 6, 4e-3)
    q = guided(g, np.clip((q - 0.5) * 2.2 + 0.5, 0, 1), 3, 2e-3)
    return np.clip((q - 0.5) * 1.8 + 0.5, 0, 1)

def key_alpha(i, im, x0, y0, bw, bh):
    M = np.array(ALIGN[i]).reshape(2, 3).copy(); M[:, 2] -= [x0, y0]
    Mh = M.copy(); Mh[:, :2] = M[:, :2] * 2.0
    st = cv2.warpAffine(PSTACK, Mh, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    I = cv2.GaussianBlur(im[y0:y0 + bh, x0:x0 + bw], (0, 0), 2.0)
    lab = cv2.cvtColor(I, cv2.COLOR_BGR2LAB).astype(np.float32)
    dL = lab[..., 0] - st[..., 0]
    da = np.maximum(0, np.maximum(lab[..., 1] - st[..., 1], st[..., 2] - lab[..., 1]))
    db = np.maximum(0, np.maximum(lab[..., 2] - st[..., 3], st[..., 4] - lab[..., 2]))
    dC = np.sqrt(da * da + db * db)
    aL = np.clip((dL - 14) / 34, 0, 1); aC = np.clip((dC - 4) / 8, 0, 1)
    return np.maximum(aL * aL * (3 - 2 * aL), aC * aC * (3 - 2 * aC)).astype(np.float32)

def hand_alpha(i, im, x0, y0, bw, bh):
    H, W = im.shape[:2]
    gs = cv2.resize(guided_seg(i, im), (W, H), interpolation=cv2.INTER_LINEAR)[y0:y0 + bh, x0:x0 + bw]
    if i >= KEY_FROM:
        ak = key_alpha(i, im, x0, y0, bw, bh)
        # key only near the hand (kills stray wall/edge specks), seg fills where the key is weak (shadowed skin, blur)
        near = cv2.dilate((gs > 0.25).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
        ak = ak * near                                               # the key only refines edges next to the hand
        a = np.maximum(ak, gs)
    else:
        a = gs
    # fill small enclosed holes that are skin coloured (never a pinch ring showing the wall)
    core = (a > 0.5).astype(np.uint8)
    if core.any():
        ff = np.pad(core, 1) * 255; m2 = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
        cv2.floodFill(ff, m2, (0, 0), 255); holes = (ff[1:-1, 1:-1] == 0).astype(np.uint8)
        if holes.any():
            bb = cv2.cvtColor(im[y0:y0 + bh, x0:x0 + bw], cv2.COLOR_BGR2LAB)[..., 2]
            n, lab, stt, _ = cv2.connectedComponentsWithStats(holes, 8)
            for k in range(1, n):
                if stt[k, 4] < 6000 and bb[lab == k].mean() > 136: a[lab == k] = 1.0
    # solid interior: anything deeper than 7 px inside the hand is fully opaque (no see-through skin)
    core = (a > 0.5).astype(np.uint8)
    if core.any():
        dist = cv2.distanceTransform(core, cv2.DIST_L2, 3)
        a = np.maximum(a, np.clip((dist - 4) / 4, 0, 1))
    a = cv2.erode(a, np.ones((3, 3), np.uint8))          # 1 px choke: no wall rim around fingers
    a = cv2.GaussianBlur(a, (0, 0), 1.4)
    a = 1 - (1 - a) ** 1.8          # motion-blurred skin stays solid, no see-through fingers
    return a.astype(np.float32)
