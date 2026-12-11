"""v2 composite: white screen hologram; hand in front via colour-projection alpha with background swap
(out = I + (1-alpha)*(panel - alpha_p*B)) so finger edges and motion blur carry no wall-coloured halo.
CHUNK=k/n or PREVIEW=t1,t2,..."""
import json, os, sys, math
import cv2, numpy as np
sys.path.insert(0, "/home/claude/holo/scripts60")
import chart4 as C
import matte5 as matte3

W_ = "/home/claude/holo/W60"
TL = json.load(open(f"{W_}/tl7.json")); N = len(TL["quads"])
SRC = np.float32([[0, 0], [C.CW, 0], [C.CW, C.CH], [0, C.CH]])
KS = {1: C.K1, 4: C.K4}
WH = np.array([214, 212, 232], np.float32); BK = np.array([26, 24, 28], np.float32)   # monitor white / ink as the camera sees them
os.makedirs(f"{W_}/out9", exist_ok=True)
E3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
E10 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))
E15 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))


ALIGN_RAW = json.load(open(f"{W_}/align.json"))
PL = cv2.imread(f"{W_}/plate_half.png")
PLAB = cv2.cvtColor(PL, cv2.COLOR_BGR2LAB).astype(np.float32)
K4_ = np.ones((5, 5), np.uint8)
PL_Lmax = cv2.dilate(PLAB[..., 0], K4_)
PL_amax, PL_amin = cv2.dilate(PLAB[..., 1], K4_), cv2.erode(PLAB[..., 1], K4_)
PL_bmax, PL_bmin = cv2.dilate(PLAB[..., 2], K4_), cv2.erode(PLAB[..., 2], K4_)
PL_bgr_s = cv2.GaussianBlur(PL.astype(np.float32), (0, 0), 2.0)
PSTACK = np.dstack([PL_Lmax, PL_amax, PL_amin, PL_bmax, PL_bmin, PL_bgr_s])
KEY_FROM = 168

def key_alpha(i, im, x0, y0, bw, bh):
    """hand alpha by keying against the clean room plate: brighter than the wall OR more skin-coloured than it"""
    M = np.array(ALIGN_RAW[i]).reshape(2, 3).copy(); M[:, 2] -= [x0, y0]
    Mh = M.copy(); Mh[:, :2] = M[:, :2] * 2.0      # plate is half res: full = M * (2 * half)
    st = cv2.warpAffine(PSTACK, Mh, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    I = cv2.GaussianBlur(im[y0:y0 + bh, x0:x0 + bw], (0, 0), 2.4)
    lab = cv2.cvtColor(I, cv2.COLOR_BGR2LAB).astype(np.float32)
    dL = lab[..., 0] - st[..., 0]
    da = np.maximum(0, np.maximum(lab[..., 1] - st[..., 1], st[..., 2] - lab[..., 1]))
    db = np.maximum(0, np.maximum(lab[..., 2] - st[..., 3], st[..., 4] - lab[..., 2]))
    dC = np.sqrt(da * da + db * db)
    aL = np.clip((dL - 16) / 42, 0, 1); aC = np.clip((dC - 5) / 9, 0, 1)
    a = np.maximum(aL * aL * (3 - 2 * aL), aC * aC * (3 - 2 * aC)).astype(np.float32)
    a = cv2.erode(a, np.ones((3, 3), np.uint8))                                                  # 1px choke: no dark rim
    a = cv2.GaussianBlur(a, (0, 0), 1.8)
    n, lab_, stt, _ = cv2.connectedComponentsWithStats((a > 0.12).astype(np.uint8), 8)
    small = np.zeros(n, bool); small[1:] = stt[1:, 4] < 220
    a[small[lab_]] = 0
    return a, st[..., 5:8]

PLATE_BLUR = cv2.GaussianBlur(cv2.imread(f"{W_}/plate_half.png"), (0, 0), 4)
PLATE_FULL = cv2.imread(f"{W_}/plate_half.png")
WOOD_REF_Y = 1030.0     # top of the wood strip in reference-frame px
def calm_wall(i, im, alpha_full):
    """foam wall above the desk: very light blur against shimmer, hand untouched"""
    if i < 336: return im
    A = np.array(TL["A"][i]).reshape(2, 3); yw = int(A[1, 1] * WOOD_REF_Y + A[1, 2]) - 6
    yw = max(0, min(im.shape[0], yw))
    top = im[:yw]; bl = cv2.GaussianBlur(top, (0, 0), 1.3)
    keep = cv2.GaussianBlur(alpha_full[:yw], (0, 0), 3)[..., None]
    keep = 1 - (1 - keep) * float(np.clip((i - 336) / 30.0, 0, 1))      # fade the calming in
    im[:yw] = (bl * (1 - keep) + top * keep).astype(np.uint8)
    return im

def motion_kernel(vx, vy):
    """continuous sub-pixel motion blur along the panel's velocity (no on/off switching of sharpness)"""
    L = math.hypot(vx, vy) * 0.5
    if L < 0.6: return None
    n = (int(math.ceil(L)) + 2) | 1; k = np.zeros((n, n), np.float32); c = n // 2
    ux, uy = vx / math.hypot(vx, vy), vy / math.hypot(vx, vy)
    for s in np.linspace(-L / 2, L / 2, max(8, int(L * 6))):
        x, y = c + ux * s, c + uy * s; xi, yi = int(math.floor(x)), int(math.floor(y)); fx, fy = x - xi, y - yi
        for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            if 0 <= xi + dx < n and 0 <= yi + dy < n: k[yi + dy, xi + dx] += w
    return k / k.sum()

def nconv(img, w, sig):
    """normalized convolution at 1/4 res -> full size"""
    h, wd = w.shape; sm = (max(1, wd // 4), max(1, h // 4))
    I4 = cv2.resize(img * w[..., None], sm, interpolation=cv2.INTER_AREA); W4 = cv2.resize(w, sm, interpolation=cv2.INTER_AREA)
    I4 = cv2.GaussianBlur(I4, (0, 0), sig); W4 = cv2.GaussianBlur(W4, (0, 0), sig)
    out = I4 / np.maximum(W4, 1e-4)[..., None]
    return cv2.resize(out, (wd, h), interpolation=cv2.INTER_LINEAR)

def hand_alpha(I, mb):
    """I float32 BGR, mb binary uint8 -> alpha (float32), smooth local skin colour F, band mask"""
    core = cv2.erode(mb, E3); outer = cv2.dilate(mb, E15)
    if not mb.any():
        return np.zeros(mb.shape, np.float32), I, outer
    F = nconv(I, core.astype(np.float32), 5.0)
    B = nconv(I, (1 - outer).astype(np.float32), 5.0)
    Ib = cv2.GaussianBlur(I, (0, 0), 2.0)            # kills the wall's diamond texture for the alpha estimate
    d = Ib - B; f = F - B
    ff = (f * f).sum(-1)
    raw = (d * f).sum(-1) / np.maximum(ff, 1.0)
    a = np.clip((raw - 0.26) / 0.60, 0, 1); a = a * a * (3 - 2 * a)
    low = ff < 900
    fb = cv2.GaussianBlur(mb.astype(np.float32), (0, 0), 1.2)
    a = np.where(low, fb, a)
    deep = cv2.GaussianBlur(cv2.erode(mb, E15).astype(np.float32), (0, 0), 3.0)   # interior support, never reaches the edge
    a = np.where(outer > 0, np.maximum(a, deep), 0.0).astype(np.float32)
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))   # no saw-teeth on the edge
    # drop isolated specks (wall-texture highlights): keep only alpha connected to the hand body
    n, lab = cv2.connectedComponents((a > 0.06).astype(np.uint8), connectivity=8)
    if n > 1:
        hit = np.unique(lab[cv2.erode(mb, E3) > 0]); keep = np.isin(lab, hit[hit > 0])
        a = a * keep
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return a, F, outer

def frame(i):
    im0 = cv2.imread(f"{W_}/frames/f{i:04d}.jpg"); im = im0.copy()
    H, Wd = im.shape[:2]
    if i >= 336: im = calm_wall(i, im, cv2.resize(matte3.guided_seg(i, im0), (Wd, H)))
    if TL["opac"][i] > 0.001: im = panel(i, im, im0)
    b = TL["ball"][i]
    if b is not None and b["r"] > 0.3 and b["a"] > 0.01: im = draw_ball(i, im, im0, b)
    return im

def panel(i, im, im0):
    o = TL["opac"][i]; H, Wd = im.shape[:2]; st = TL["states"][i]
    views = [(KS[k], al, st["win"][0], st["win"][1]) for k, al in st["layers"]]
    keys = ("y", "tf", "levels", "cross", "touch", "legend_t", "tb_x0", "tb_sel", "tb_prev", "tb_mix", "tb_press", "popup", "rings", "redraw")
    buf = C.draw(dict(views=views, **{k: st[k] for k in keys if k in st}))
    q = np.float32(TL["quads"][i]); Hm = cv2.getPerspectiveTransform(SRC, q)
    cor = cv2.perspectiveTransform(np.float32([[[0, 0]], [[C.CW, 0]], [[C.CW, C.CANH]], [[0, C.CANH]]]), Hm)[:, 0]
    pad = 30
    x0 = int(max(0, math.floor(cor[:, 0].min()) - pad)); x1 = int(min(Wd, math.ceil(cor[:, 0].max()) + pad))
    y0 = int(max(0, math.floor(cor[:, 1].min()) - pad)); y1 = int(min(H, math.ceil(cor[:, 1].max()) + pad))
    if x1 <= x0 or y1 <= y0: return im
    bw, bh = x1 - x0, y1 - y0
    Tm = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64) @ Hm
    # camera-matched colours (premultiplied): ink -> BK, white -> WH
    a8 = buf[..., 3:4].astype(np.float32)
    col = (BK * (a8 / 255.0) + buf[..., :3].astype(np.float32) * (WH - BK) / 255.0)
    src = np.dstack([col, a8]).astype(np.float32)
    src = cv2.GaussianBlur(src, (0, 0), 1.05)   # no sub-pixel shimmer of thin lines
    cont = cv2.warpPerspective(src, Tm, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    k = motion_kernel(*TL["vel"][i])
    if k is not None: cont = cv2.filter2D(cont, -1, k)
    ap = cont[..., 3] / 255.0 * o * 0.985
    Pc = cont[..., :3] * o * 0.985                      # premultiplied panel colour
    if ap.max() < 1e-3: return im
    I = im[y0:y1, x0:x1].astype(np.float32)
    alpha = matte3.hand_alpha(i, im0, x0, y0, bw, bh)
    A_ = alpha[..., None]
    solid = (alpha > 0.95).astype(np.float32)
    Fs = nconv(I, solid, 3.0) if solid.any() else I
    wI = np.clip((alpha - 0.85) / 0.15, 0, 1)[..., None]
    F = I * wI + Fs * (1 - wI)                         # soft edge uses the hand's own smooth skin colour: no wall rim
    # frosted glass: the room behind the screen, blurred and lifted, hand excluded (no glow of the hand on the glass)
    wpl = float(np.clip((i - 336) / 30.0, 0, 1))
    if wpl < 1:
        keepbg = 1.0 - cv2.dilate((alpha > 0.05).astype(np.float32), np.ones((15, 15), np.uint8))
        Bf = nconv(I, keepbg, 2.0); Bb = nconv(I, keepbg, 10.0)
        cov = np.clip(cv2.GaussianBlur(keepbg, (0, 0), 8.0) * 2.5, 0, 1)[..., None]
        Bg = Bf * cov + Bb * (1 - cov)
    if wpl > 0:
        Mp = np.array(matte3.ALIGN[i]).reshape(2, 3).copy(); Mp[:, 2] -= [x0, y0]; Mp[:, :2] *= 2.0
        Pl = cv2.warpAffine(PLATE_FULL, Mp, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        hm = cv2.GaussianBlur(cv2.dilate((alpha > 0.03).astype(np.float32), np.ones((21, 21), np.uint8)), (0, 0), 4)[..., None]
        Bp = cv2.GaussianBlur(I * (1 - hm) + Pl * hm, (0, 0), 7.0)         # the real wall behind the glass, never the hand
        Bg = Bp if wpl >= 1 else Bg * (1 - wpl) + Bp * wpl
    Bg = Bg * 0.80 + 72.0
    comp = A_ * F + (1 - A_) * (Pc + (1 - ap[..., None]) * Bg)
    sgate = np.clip(ap / max(1e-3, C.BG_A * o * 0.985), 0, 1)[..., None]     # geometric coverage of the screen (+ bar)
    out = I * (1 - sgate) + comp * sgate
    im[y0:y1, x0:x1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    return im

# ---------------- laptop screen goes black the moment the fingers close on it ----------------
K_OFF = np.float32([19, 16, 18])          # switched-off screen, like its own bezel
def _scr(i):
    i = min(max(i, TL["tpf"]), N - 1); m = cv2.imread(f"{W_}/scr/f{i:04d}.png", 0)
    return np.zeros((1920, 1080), np.uint8) if m is None else m
SCRH = json.load(open(f"{W_}/scrH.json")); F0 = cv2.imread(f"{W_}/frames/f0000.jpg").astype(np.float32)
def key_vs_clean(i, I, x0, y0, x1, y1, scrm, core):
    """hand alpha over the screen by comparing with the clean screen of frame 0 warped onto this frame"""
    Hm = np.array(SCRH[str(i)]); T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.0]]) @ Hm
    C = cv2.warpPerspective(F0, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    pure = ((scrm > 0) & (cv2.dilate(core, np.ones((41, 41), np.uint8)) == 0)).astype(np.float32)
    if pure.sum() > 500:     # viewing-angle / exposure drift of the panel: smooth per-channel gain
        R = nconv(I / np.maximum(C, 8.0), pure, 12.0); C = C * np.clip(R, 0.6, 1.6)
    d = np.abs(cv2.GaussianBlur(I, (0, 0), 1.0) - cv2.GaussianBlur(C, (0, 0), 1.0)).max(2)
    d = cv2.GaussianBlur(d, (0, 0), 1.0)
    ak = np.clip((d - 12.0) / 18.0, 0, 1); ak = ak * ak * (3 - 2 * ak)
    body = cv2.morphologyEx((ak > 0.5).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    ak = ak * cv2.GaussianBlur(cv2.dilate(body, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 1.5)   # thin misregistered chart lines are not a hand
    near = cv2.GaussianBlur(cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))).astype(np.float32), (0, 0), 2.5)   # only right at the hand: shadows/glare on the panel are not hand
    ak = ak * near
    lab = cv2.cvtColor(np.clip(I, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.int16)
    pinkish = ((lab[..., 0] > 95) & (lab[..., 1] >= 129) & (lab[..., 2] <= 135) & (lab[..., 1] - lab[..., 2] >= -1))
    gapc = cv2.dilate(((ak < 0.35) & pinkish).astype(np.uint8), np.ones((3, 3), np.uint8))
    deep = cv2.erode(core, np.ones((7, 7), np.uint8)) * (1 - gapc)        # seg body wins, except real screen seen between the fingers
    ak = np.maximum(ak, cv2.GaussianBlur(deep.astype(np.float32), (0, 0), 1.0))
    solid = (ak > 0.5).astype(np.uint8)
    ff = np.pad(solid, 1) * 255; m2 = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
    cv2.floodFill(ff, m2, (0, 0), 255); holes = (ff[1:-1, 1:-1] == 0).astype(np.uint8)
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(holes, 8)
    for k in range(1, n_):
        if st_[k, 4] < 350: ak[lb_ == k] = 1.0          # tiny holes are skin that happens to look like the screen
    return cv2.GaussianBlur(ak, (0, 0), 0.7).astype(np.float32), C

POLY0 = np.array(json.load(open(f"{W_}/screen_poly0.json")), np.float64)
def poly_mask(i):
    P = cv2.perspectiveTransform(POLY0[None], np.array(SCRH[str(i)]))[0]
    m = np.zeros((1920 * 4 // 4, 1080), np.uint8)
    cv2.fillPoly(m, [np.round(P * 16).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=4)
    return cv2.dilate(m, np.ones((5, 5), np.uint8))          # cover the lit edge right up to the bezel
def blackout(i, im, im0):
    if str(i) in SCRH and i <= 252: m = poly_mask(i)
    else: m = np.median(np.stack([_scr(i - 1), _scr(i), _scr(i + 1)]), axis=0).astype(np.uint8) if i > TL["tpf"] else _scr(i)
    if m.max() == 0: return im
    if not (str(i) in SCRH and i <= 252): m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    ys, xs = np.where(m > 0); pad = 24
    x0, x1 = max(0, xs.min() - pad), min(1080, xs.max() + pad + 1); y0, y1 = max(0, ys.min() - pad), min(1920, ys.max() + pad + 1)
    mb = cv2.GaussianBlur(m[y0:y1, x0:x1].astype(np.float32) / 255.0, (0, 0), 1.0)[..., None]
    I = im[y0:y1, x0:x1].astype(np.float32)
    gs = cv2.resize(matte3.guided_seg(i, im0), (1080, 1920), interpolation=cv2.INTER_LINEAR)[y0:y1, x0:x1]
    core = (gs > 0.5).astype(np.uint8)
    out = np.broadcast_to(K_OFF, I.shape).copy()
    if core.any() and str(i) in SCRH:
        a, Cw = key_vs_clean(i, I, x0, y0, x1, y1, m[y0:y1, x0:x1], core); a = a[..., None]
        Bs = cv2.GaussianBlur(Cw, (0, 0), 2.0)
        a = np.clip((a - 0.12) / 0.88, 0, 1)                                          # 1 px choke: no lit rim around the hand
        solid = cv2.erode((a[..., 0] > 0.97).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
        Fs = nconv(I, solid, 2.0) if solid.sum() > 50 else I
        F = np.where(a > 0.97, I, Fs)
        out = a * F + (1 - a) * K_OFF
    elif core.any():
        inner = cv2.erode(core, np.ones((5, 5), np.uint8)); outer = cv2.dilate(core, np.ones((11, 11), np.uint8))
        pure = ((m[y0:y1, x0:x1] > 0) & (cv2.dilate(core, np.ones((17, 17), np.uint8)) == 0)).astype(np.float32)
        B = nconv(I, pure, 3.0) if pure.sum() > 50 else I
        S = nconv(I, inner.astype(np.float32), 4.0) if inner.any() else I
        d = S - B; ap = ((I - B) * d).sum(2) / np.maximum((d * d).sum(2), 400.0)
        lab = cv2.cvtColor(np.clip(I, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.int16)
        pinkish = ((lab[..., 0] > 95) & (lab[..., 1] >= 129) & (lab[..., 2] <= 135) & (lab[..., 1] - lab[..., 2] >= -1)).astype(np.uint8)   # screen light seen through gaps in the hand
        hull = np.zeros_like(core); cv2.fillConvexPoly(hull, cv2.convexHull(cv2.findNonZero(core)), 1)
        dh = cv2.distanceTransform(np.pad(hull, 1), cv2.DIST_L2, 3)[1:-1, 1:-1]
        gap = pinkish & (dh > 9).astype(np.uint8) & (cv2.erode(core, np.ones((9, 9), np.uint8)) == 0).astype(np.uint8) | \
              (pinkish & (dh > 9).astype(np.uint8) & (gs < 0.97).astype(np.uint8))      # screen light through the loop of the fingers, never the finger outline
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats(gap, 8)
        for k in range(1, n_):
            if st_[k, 4] < 40: gap[lb_ == k] = 0
        gap = cv2.dilate(gap, np.ones((7, 7), np.uint8))
        deep = cv2.erode(core, np.ones((15, 15), np.uint8)) & (1 - gap)
        a = np.where(deep > 0, 1.0, np.where(outer > 0, np.clip(ap, 0, 1), 0.0)).astype(np.float32)
        a = a * (1 - cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 1.5))
        a = cv2.GaussianBlur(a, (0, 0), 0.7)[..., None]
        swap = I + (1 - a) * (K_OFF - B)                       # hand stays, the screen light behind its edges becomes black
        w = cv2.GaussianBlur(cv2.dilate(core, np.ones((25, 25), np.uint8)).astype(np.float32), (0, 0), 4)[..., None]
        out = swap * w + out * (1 - w)
        out = np.where(a > 0.99, I, out)
    res = I * (1 - mb) + out * mb
    im[y0:y1, x0:x1] = np.clip(res + 0.5, 0, 255).astype(np.uint8)
    return im

# ---------------- the ball: the chart squeezed into a small holographic sphere ----------------
def draw_ball(i, im, im0, b):
    r = b["r"]; cx, cy = b["x"], b["y"]; ss = 3
    R = int(math.ceil(r * 2.6 + 4)); x0, y0 = int(cx) - R, int(cy) - R; w = h = 2 * R + 1
    if x0 < 0 or y0 < 0 or x0 + w > 1080 or y0 + h > 1920: return im
    yy, xx = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32) / ss
    dx = (xx + x0 - cx) / r; dy = (yy + y0 - cy) / r; d = np.sqrt(dx * dx + dy * dy)
    inside = np.clip((1 - d) * r + 0.5, 0, 1)
    z = np.sqrt(np.clip(1 - d * d, 0, 1))
    lam = np.clip(-0.45 * dx - 0.60 * dy + 0.66 * z, 0, 1)
    edge = np.float32([104, 100, 108]); mid = np.float32([200, 197, 206]); core = np.float32([238, 236, 242])   # BGR, grey glass like the window
    col = edge + (mid - edge) * lam[..., None] ** 0.8
    col = col + (core - col) * (np.clip(1 - d / 0.55, 0, 1) ** 2)[..., None] * 0.55
    fres = np.clip(d, 0, 1) ** 5; col = col + (np.float32([246, 246, 250]) - col) * (fres * 0.7)[..., None]
    ph = b["ph"]
    f = 0.32 * np.sin(2.6 * dx + ph * 5.0) * np.cos(1.3 * dx - ph * 3.1) - 0.08 * dx      # a tiny live price line inside
    line = np.exp(-((dy - f) / 0.085) ** 2) * z
    col = col + (np.float32([96, 92, 98]) - col) * (np.clip(line, 0, 1) * 0.7)[..., None]
    spec = np.exp(-(((dx + 0.38) / 0.22) ** 2 + ((dy + 0.42) / 0.16) ** 2)); col = col + (255 - col) * (spec * 0.9)[..., None]
    glow = np.where(d > 1, np.exp(-((d - 1) / 0.45) ** 2), 0) * 0.28
    ring = np.zeros_like(d)
    if b.get("ring") is not None:
        rr = 1 + 2.6 * b["ring"]; ring = np.exp(-(((d - rr) * r) / 0.9) ** 2) * 0.55 * (1 - b["ring"]) ** 1.5
    def down(x): return cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA)
    A = down(inside) * b["a"]; Cc = down(col.astype(np.float32)); G = down((glow + ring).astype(np.float32)) * b["a"]
    P = im[y0:y0 + h, x0:x0 + w].astype(np.float32)
    lay = P * (1 - A[..., None]) + Cc * A[..., None]
    lay = lay + np.float32([200, 198, 205]) * G[..., None] * 0.5
    if not b["top"]:   # flying off into the wall: behind the opening fingers
        ha = matte3.hand_alpha(i, im0, x0, y0, w, h)[..., None]
        lay = P * ha + lay * (1 - ha)
    im[y0:y0 + h, x0:x0 + w] = np.clip(lay + 0.5, 0, 255).astype(np.uint8)
    return im

if __name__ == "__main__":
    pv = os.environ.get("PREVIEW")
    if pv:
        tiles = []
        for t in [float(x) for x in pv.split(",")]:
            i = min(N - 1, int(round(t * 60))); f = frame(i)
            cv2.imwrite(f"{W_}/pv9_{i:04d}.jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 92])
            tl = cv2.resize(f, (432, 768), interpolation=cv2.INTER_AREA); cv2.putText(tl, f"{t:.2f}", (8, 30), 0, 1.0, (0, 255, 255), 2); tiles.append(tl)
        cv2.imwrite(f"{W_}/preview9.jpg", np.hstack(tiles))
    else:
        kk, n = [int(x) for x in os.environ.get("CHUNK", "0/1").split("/")]
        for i in range(kk, N, n):
            cv2.imwrite(f"{W_}/out9/f{i:04d}.jpg", frame(i), [cv2.IMWRITE_JPEG_QUALITY, 96])
            if i % 100 == kk: print(i, flush=True)
