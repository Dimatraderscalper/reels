"""Гала, шаг 3: прозрачные окна в воздухе, привязанные к руке / голове / месту в кадре.

    $VENV/bin/python compose.py spec.json WORK            # WORK/out/f0000.jpg … + WORK/events.json
    PREVIEW=2.5,6,11 $VENV/bin/python compose.py …      # только эти секунды → WORK/preview.jpg

Якоря (anchor.type): hand (point: tips|index|palm|wrist, side: any|left|right — рука самого Димы),
head (над головой), body (у груди/плеча), point (место в кадре на секунде at, дальше следим оптическим потоком),
screen (просто точка экрана). Окно: стекло = размытый фон + лёгкий тон + светящийся край, сверху PNG из cards.py.
Рука (или весь человек) рисуется ПЕРЕД окном — front: hand|person|none.
"""
import json, math, os, sys
import cv2
import numpy as np

spec = json.load(open(sys.argv[1])); work = sys.argv[2]
T = json.load(open(f"{work}/track.json")); FR = T["frames"]
FPS, W, H, N = T["fps"], T["w"], T["h"], len(T["frames"])
MAN = json.load(open(f"{work}/cards/manifest.json")); SC = MAN["scale"]
rng = np.random.default_rng(spec.get("seed", 7))

# ---------------- helpers ----------------
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def eio(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def spr(x): return 0 if x <= 0 else 1 - math.exp(-6.5 * x) * math.cos(8.5 * x)

def follow(a, k):
    a = np.array(a, float).copy()
    for i in range(1, len(a)):
        a[i] = a[i - 1] + k * (a[i] - a[i - 1])
    return a

def fill_gaps(arr, valid):
    """линейно заполняет кадры, где якорь не найден"""
    arr = np.array(arr, float); idx = np.where(valid)[0]
    if len(idx) == 0:
        return None
    for c in range(arr.shape[1]):
        arr[:, c] = np.interp(np.arange(len(arr)), idx, arr[idx, c])
    return arr

def rr_mask(w, h, r):
    m = np.zeros((h, w), np.float32)
    cv2.rectangle(m, (r, 0), (w - r, h), 1, -1); cv2.rectangle(m, (0, r), (w, h - r), 1, -1)
    for cx, cy in [(r, r), (w - r, r), (r, h - r), (w - r, h - r)]:
        cv2.circle(m, (cx, cy), r, 1, -1, cv2.LINE_AA)
    return m

def load(name):
    return cv2.imread(f"{work}/cards/{name}", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0

# ---------------- hands / pose per frame ----------------
def hsize(lm): return float(np.linalg.norm(np.array(lm[0][:2]) - np.array(lm[9][:2])))

def pick_hand(i, side):
    hs = FR[i]["hands"]
    if not hs:
        return None
    if side in ("left", "right") and FR[i]["pose"]:
        pw = np.array(FR[i]["pose"][15 if side == "left" else 16][:2])
        return min(hs, key=lambda h: np.linalg.norm(np.array(h["lm"][0][:2]) - pw))["lm"]
    if side in ("left", "right"):  # без позы: по положению на экране (вид от первого лица)
        return (max if side == "right" else min)(hs, key=lambda h: h["lm"][0][0])["lm"]
    return max(hs, key=lambda h: hsize(h["lm"]))["lm"]

def hand_point(lm, point):
    a = np.array(lm)[:, :2]
    if point == "index": return a[8]
    if point == "palm": return a[[0, 5, 9, 13, 17]].mean(0)
    if point == "wrist": return a[0]
    return a[[8, 12, 16]].mean(0)  # tips

def pose_hand(i, side, point):
    P = FR[i]["pose"]
    if not P: return None
    w_, e_, ix = (15, 13, 19) if side != "right" else (16, 14, 20)
    if side == "any":  # рука, что выше
        if P[16][1] < P[15][1]: w_, e_, ix = 16, 14, 20
    if P[w_][3] < 0.5: return None
    wr, el, ind = (np.array(P[k][:2]) for k in (w_, e_, ix))
    s = 0.55 * np.linalg.norm(wr - el)
    pt = {"wrist": wr, "palm": (wr + ind) / 2}.get(point, ind + (ind - wr) * 0.6)
    v = ind - wr
    return pt, s, math.degrees(math.atan2(v[0], -v[1]))

def resolve(win):
    """→ (N,2) центр-якорь, (N,) единица длины, (N,) наклон в градусах"""
    a = win["anchor"]; typ = a["type"]
    pts = np.zeros((N, 2)); unit = np.ones(N); roll = np.zeros(N); ok = np.zeros(N, bool)
    if typ == "hand":
        side, point = a.get("side", "any"), a.get("point", "tips")
        for i in range(N):
            lm = pick_hand(i, side)
            if lm is not None:
                v = np.array(lm[9][:2]) - np.array(lm[0][:2])
                pts[i] = hand_point(lm, point); unit[i] = hsize(lm); roll[i] = math.degrees(math.atan2(v[0], -v[1])); ok[i] = True
            else:
                r = pose_hand(i, side, point)
                if r: pts[i], unit[i], roll[i] = r; ok[i] = True
        k, rk = 0.30, 0.35
    elif typ in ("head", "body"):
        for i in range(N):
            P = FR[i]["pose"]
            if not P or P[11][3] < 0.4 or P[12][3] < 0.4: continue
            P = np.array(P)
            sw = np.linalg.norm(P[11, :2] - P[12, :2]); v = P[11, :2] - P[12, :2]
            pts[i] = P[0, :2] if typ == "head" else (P[11, :2] + P[12, :2]) / 2
            unit[i] = sw; roll[i] = math.degrees(math.atan2(v[1], v[0])); ok[i] = True
        if typ == "head": roll[:] = 0
        k, rk = 0.25, 0.15
    elif typ == "point":
        pts, unit, roll = track_point(a["x"] * W, a["y"] * H, int(round(a.get("at", win["from"]) * FPS)))
        ok[:] = True; k, rk = 0.5, 1.0
        unit = unit * W
    elif typ == "world":   # точка в комнате: двигается вместе с камерой (world.py)
        WJ = json.load(open(f"{work}/world.json")); x0, y0 = a.get("x", .5) * W, a.get("y", .4) * H
        for i in range(N):
            tx, ty, sc, a00, a01, a10, a11 = WJ[min(i, len(WJ) - 1)]
            pts[i] = [a00 * x0 + a01 * y0 + tx, a10 * x0 + a11 * y0 + ty]; unit[i] = W * sc
        ok[:] = True; k, rk = 0.6, 0; win.setdefault("scale_with_anchor", True)
        unit_med = np.median(unit)
    else:  # screen
        pts[:] = [a.get("x", .5) * W, a.get("y", .4) * H]; unit[:] = W; ok[:] = True; k, rk = 1, 0
    if not ok.any():
        raise SystemExit(f"окно {win['id']}: якорь {typ} не найден ни в одном кадре")
    pts = fill_gaps(pts, ok); unit = fill_gaps(unit[:, None], ok)[:, 0]; roll = fill_gaps(roll[:, None], ok)[:, 0]
    lag = win.get("lag")
    if lag is not None: k = 1 - lag
    pts = np.stack([follow(pts[:, 0], k), follow(pts[:, 1], k)], 1)
    unit = follow(unit, 0.15)
    roll = follow(roll - np.median(roll), 0.2) * win.get("roll", rk)
    return pts, unit, roll, ok

def track_point(x0, y0, f0):
    """следим за местом в кадре: особые точки вокруг него (без человека) → сдвиг/поворот/масштаб кадр к кадру"""
    pts = np.zeros((N, 2)); sc = np.ones(N); rot = np.zeros(N)
    gray = lambda i: cv2.cvtColor(cv2.imread(f"{work}/frames/f{i:04d}.jpg"), cv2.COLOR_BGR2GRAY)
    pmask = lambda i: cv2.imread(f"{work}/person/f{i:04d}.png", 0)
    R = int(0.22 * W)
    def feats(g, c, i):
        m = np.zeros_like(g); cv2.circle(m, (int(c[0]), int(c[1])), R, 255, -1)
        m[pmask(i) > 100] = 0
        return cv2.goodFeaturesToTrack(g, 200, 0.01, 8, mask=m)
    for direction in (1, -1):
        c = np.array([x0, y0], float); s, r = 1.0, 0.0
        pts[f0] = c; i = f0; g0 = gray(i); p0 = feats(g0, c, i)
        while 0 <= i + direction < N:
            j = i + direction; g1 = gray(j)
            if p0 is not None and len(p0) >= 6:
                p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p0, None, winSize=(21, 21), maxLevel=3)
                good0, good1 = p0[st[:, 0] == 1], p1[st[:, 0] == 1]
                M = None
                if len(good0) >= 6:
                    M, _ = cv2.estimateAffinePartial2D(good0, good1, method=cv2.RANSAC, ransacReprojThreshold=3)
                if M is not None:
                    c = M[:, :2] @ c + M[:, 2]
                    s *= math.hypot(M[0, 0], M[1, 0]); r += math.degrees(math.atan2(M[1, 0], M[0, 0]))
                p0 = good1.reshape(-1, 1, 2) if len(good1) >= 40 else feats(g1, c, j)
            else:
                p0 = feats(g1, c, j)
            pts[j] = c; sc[j] = s; rot[j] = r; g0 = g1; i = j
    return pts, sc, rot

# ---------------- occlusion masks ----------------
BONES = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]
TIPS = [(3, 4), (7, 8), (11, 12), (15, 16), (19, 20)]
def hand_mask(i, fu8):
    m_all = np.zeros((H, W), np.float32)
    if not FR[i]["hands"]: return m_all
    ycc = cv2.cvtColor(fu8, cv2.COLOR_BGR2YCrCb)
    for hnd in FR[i]["hands"]:
        p = np.array(hnd["lm"])[:, :2]; s = hsize(hnd["lm"])
        core = np.zeros((H, W), np.uint8); reg = np.zeros((H, W), np.uint8)
        ext, short = p.copy(), p.copy()
        for a, b in TIPS:
            ext[b] = p[b] + (p[b] - p[a]) * 0.35; short[b] = p[a] + (p[b] - p[a]) * 0.55
        for a, b in BONES:
            cv2.line(core, tuple(np.int32(short[a])), tuple(np.int32(short[b])), 255, max(2, int(0.11 * s)), cv2.LINE_AA)
            cv2.line(reg, tuple(np.int32(ext[a])), tuple(np.int32(ext[b])), 255, max(2, int(0.30 * s)), cv2.LINE_AA)
        poly = np.int32(p[[0, 1, 5, 9, 13, 17]])
        cv2.fillPoly(core, [poly], 255); cv2.fillPoly(reg, [poly], 255)
        reg = cv2.dilate(reg, np.ones((9, 9), np.uint8))
        crs = ycc[..., 1][cv2.erode(core, np.ones((9, 9), np.uint8)) > 0]
        thr = (np.median(crs) - 12) if len(crs) > 50 else 134  # порог кожи по самой ладони
        skin = ((ycc[..., 1] > thr) & (ycc[..., 0] > 35)).astype(np.uint8) * 255
        m = cv2.bitwise_or(cv2.bitwise_and(reg, skin), cv2.erode(core, np.ones((7, 7), np.uint8)))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        m_all = np.maximum(m_all, cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.6))
    return m_all

def person_mask(i):
    m = cv2.imread(f"{work}/person/f{i:04d}.png", 0).astype(np.float32) / 255
    if m.shape != (H, W): m = cv2.resize(m, (W, H))
    m = np.clip((m - 0.35) / 0.3, 0, 1)
    return cv2.GaussianBlur(m, (0, 0), 2.0)

# ---------------- geometry ----------------
def quad(cx, cy, w, h, roll_deg, yaw_deg, dx, f=1500.0):
    yaw, rl = math.radians(yaw_deg), math.radians(roll_deg); q = []
    for x, y in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        x += dx * w
        X, Z = x * math.cos(yaw), -x * math.sin(yaw)
        X2 = X * math.cos(rl) - y * math.sin(rl); Y2 = X * math.sin(rl) + y * math.cos(rl)
        k = f / (f + Z); q.append([cx + X2 * k, cy + Y2 * k])
    return np.float32(q)

def warp(img, q):
    h, w = img.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), q)
    return cv2.warpPerspective(img, M, (W, H), flags=cv2.INTER_LINEAR)

def glass(out, blur, shp, alpha, glow=0.55):
    m = shp * alpha
    if m.max() <= 0: return
    ys, xs = np.where(m > 0.5)
    lum = float(blur[ys, xs].mean()) if len(ys) else 0.3
    dark = clamp(0.10 + (lum - 0.45) * 0.75, 0.0, 0.42)   # светлый фон → темнее стекло, чтобы белый текст читался
    lift = clamp(0.10 - (lum - 0.35) * 0.25, 0.02, 0.10)
    g = blur * (0.84 - dark) + lift
    out[:] = out * (1 - m[..., None]) + g * m[..., None]
    edge = cv2.morphologyEx(shp, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    gl = cv2.GaussianBlur(edge, (0, 0), 14) * 2.2 * alpha * glow
    out[:] = np.clip(out + gl[..., None] * np.array([1.0, 0.98, 0.92]), 0, 1)

def glass_vp(out, blur, shp, alpha):
    """visionOS: матовое стекло пропускает свет комнаты, без внешнего свечения; тонкий блик по верхней кромке, лёгкая тень, планка окна снизу."""
    m = shp * alpha
    if m.max() <= 0: return
    ys, xs = np.where(m > 0.5)
    if not len(ys): return
    lum = float(blur[ys, xs].mean())
    sh = cv2.GaussianBlur(np.roll(shp, 18, axis=0), (0, 0), 26) * alpha * 0.22 * (1 - shp)
    out[:] = out * (1 - sh[..., None])
    tint = np.array([0.30, 0.30, 0.31]) if lum > 0.55 else np.array([0.24, 0.24, 0.26])
    g = blur * 0.35 + tint * 0.65
    out[:] = out * (1 - m[..., None]) + g * m[..., None]
    ys0, ys1 = ys.min(), ys.max()
    v = np.zeros_like(shp); v[ys0:ys1 + 1] = np.linspace(1, 0, ys1 - ys0 + 1)[:, None] ** 3
    out[:] = np.clip(out + (v * m * 0.10)[..., None], 0, 1)
    rim = cv2.morphologyEx(shp, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
    rim = cv2.GaussianBlur(rim, (0, 0), 0.8) * (0.35 + 0.65 * v) * alpha * 0.5
    out[:] = np.clip(out + rim[..., None], 0, 1)
    cx = int(xs.mean()); w = int((xs.max() - xs.min()) * 0.16); y = int(ys1 + 22)
    bar = np.zeros_like(shp); cv2.line(bar, (cx - w // 2, y), (cx + w // 2, y), 1.0, 9, cv2.LINE_AA)
    cv2.circle(bar, (cx + w // 2 + 26, y), 6, 1.0, -1, cv2.LINE_AA)
    bar = bar * alpha * 0.55
    out[:] = out * (1 - bar[..., None]) + 0.97 * bar[..., None]

def over(out, rgba, alpha):
    a = rgba[..., 3:4] * alpha
    out[:] = out * (1 - a) + rgba[..., :3] * a

# ---------------- windows ----------------
TR = 0.5
wins = []
for win in spec["windows"]:
    cards = MAN["windows"][win["id"]]
    imgs = {}
    for c in cards:
        imgs[c["file"]] = load(c["file"])
        if c.get("file_m"): imgs[c["file_m"]] = load(c["file_m"])
    if win.get("carousel"):  # Дима 05.12: «галу круглую — по кругу мутная информация, к зрителю чёткая»
        for c in cards:
            im = imgs[c["file"]]; b = cv2.GaussianBlur(im, (0, 0), 3.5); imgs["blur:" + c["file"]] = b
    ch, cw = imgs[cards[0]["file"]].shape[:2]
    shape = rr_mask(cw, ch, ch // 2 if cards[0]["type"] == "tag" else int(48 * SC))
    pts, unit, roll, ok = resolve(win)
    a = win["anchor"]
    front = win.get("front", {"hand": "hand", "screen": "none", "head": "none"}.get(a["type"], "person"))
    wins.append(dict(spec=win, cards=cards, imgs=imgs, shape=shape, cw=cw / SC, ch=ch / SC,
                     pts=pts, unit=unit, roll=roll, ok=ok, front=front, umed=float(np.median(unit))))

def layers(cards, t):
    out = []
    for j, c in enumerate(cards):
        t0 = c["at"]; t1 = cards[j + 1]["at"] if j + 1 < len(cards) else 1e9
        if t < t0 or t >= t1 + TR: continue
        mt = c.get("tap", t0 + 0.55)
        f = c["file_m"] if (c.get("file_m") and t >= mt) else c["file"]
        if t >= t1:
            v = eio(clamp((t - t1) / TR)); out.append((f, -0.75 * v, 38 * v, 1 - v))
        else:
            u = eio(clamp((t - t0) / TR)) if j > 0 else 1.0
            out.append((f, 0.75 * (1 - u), -38 * (1 - u), u))
    return out

events = []
for w in wins:
    s = w["spec"]; events.append({"t": s["from"], "k": "open"})
    for j, c in enumerate(w["cards"]):
        if j > 0: events.append({"t": c["at"], "k": "swipe"})
        if c.get("file_m"): events.append({"t": c.get("tap", c["at"] + 0.55), "k": "tap" if c.get("tap") else "mark"})
        if c["type"] == "question": events.append({"t": c["at"] + 0.3, "k": "chime"})
    if s.get("to") and s["to"] < N / FPS - 0.2: events.append({"t": s["to"] - 0.35, "k": "close"})
json.dump(sorted(events, key=lambda e: e["t"]), open(f"{work}/events.json", "w"))

grade = spec.get("grade")
prev = os.environ.get("PREVIEW")
IDX = sorted({min(N - 1, int(float(x) * FPS)) for x in prev.split(",")}) if prev else range(N)
if not prev and os.environ.get("CHUNK"):  # CHUNK=0/2 и CHUNK=1/2 — два процесса параллельно
    k_, n_ = map(int, os.environ["CHUNK"].split("/")); IDX = range(k_, N, n_)
os.makedirs(f"{work}/out", exist_ok=True)
shots = []
for i in IDX:
    t = i / FPS
    fu8 = cv2.imread(f"{work}/frames/f{i:04d}.jpg")
    fr = fu8.astype(np.float32) / 255
    if grade:
        fr = np.clip((fr * grade.get("gain", 1.0) + grade.get("lift", 0.0)) * np.array(grade.get("bgr", [1, 1, 1])), 0, 1)
    out = fr.copy(); blur = cv2.GaussianBlur(fr, (0, 0), 22)
    masks = {}
    def occ(kind):  # маска того, что ПЕРЕД окном (считаем один раз на кадр)
        if kind not in masks:
            masks[kind] = (person_mask(i) if kind == "person" else hand_mask(i, fu8))[..., None]
        return masks[kind]
    if any(w["spec"].get("style") == "visionos" and w["front"] == "person" for w in wins):
        pm = occ("person"); bgm = (fr * (1 - pm)).sum((0, 1)) / max(float((1 - pm).sum()), 1.0)
        blur = cv2.GaussianBlur(fr * (1 - pm) + bgm * pm, (0, 0), 22)   # человек не просвечивает сквозь стекло — нет ореола у головы
    for w in wins:
        s = w["spec"]; a = s["anchor"]; t_from, t_to = s["from"], s.get("to", 1e9)
        if t < t_from or t > t_to: continue
        po = spr(clamp((t - t_from) / 0.9))
        pc = eio(clamp((t - (t_to - 0.35)) / 0.35)) if t_to < 1e8 else 0
        appear = po * (1 - pc)
        if appear <= 0.01: continue
        ax, ay = w["pts"][i]; u = w["unit"][i]
        sz = clamp(u / w["umed"], 0.88, 1.12) if s.get("scale_with_anchor", a["type"] != "screen") else 1.0
        width = s.get("width", 0.70 if w["cards"][0]["type"] != "tag" else 0.30) * W * sz
        k = width / w["cw"]; pw, ph = w["cw"] * k, w["ch"] * k
        off = s.get("offset", {"hand": [0, -1.0], "head": [0, -1.3], "body": [0.9, 0]}.get(a["type"], [0, 0]))
        unit_px = u if a["type"] in ("hand", "head", "body") else W
        cx = ax + off[0] * unit_px; cy = ay + off[1] * unit_px
        if a["type"] == "hand" and off[1] < 0: cy = ay - ph / 2 + s.get("overlap", 0.27) * unit_px  # кончики пальцев заходят на низ окна
        if s.get("keep_on_screen", True):
            cx = clamp(cx, pw / 2 + 24, W - pw / 2 - 24); cy = clamp(cy, ph / 2 + 60, H - ph / 2 - 60)
        ox, oy = ax + (cx - ax) * po, ay + (cy - ay) * po        # раскрытие из якоря
        sc_ = (0.90 + 0.10 * appear) if s.get("style") == "visionos" else 0.06 + 0.94 * appear
        if s.get("style") == "visionos": ox, oy = cx, cy
        flick = (0.55 + 0.45 * rng.random()) if t - t_from < 0.4 else 1.0
        al = clamp((t - t_from) / 0.2) * flick * (1 - pc * 0.6)
        rl = float(w["roll"][i])
        base = out.copy() if w["front"] in ("hand", "person") else None
        if s.get("carousel"):
            cs = w["cards"]; cur = max([j for j, c in enumerate(cs) if c["at"] <= t] or [0]); nC = len(cs)
            sw = 0.0  # во время свайпа кольцо проворачивается
            for c in cs[1:]:
                uu = (t - c["at"]) / TR
                if 0 <= uu < 1: sw = 1 - eio(uu)
            # орбита — светящийся эллипс за карточками
            orb = np.zeros((H, W), np.float32)
            if s.get("orbit", False): cv2.ellipse(orb, (int(ox), int(oy + ph * sc_ * 0.52)), (int(pw * sc_ * 0.95), int(ph * sc_ * 0.16)), 0, 0, 360, 1, 3, cv2.LINE_AA)
            orb = cv2.GaussianBlur(orb, (0, 0), 3)[..., None] * 0.55 * al
            out[:] = np.clip(out + orb * np.array([1.0, 0.9, 0.55]), 0, 1)
            for dj in (-2, 2, -1, 1):
                k = (cur + dj) % nC
                if k == cur: continue
                side = 1 if dj > 0 else -1; far = abs(dj) == 2
                pos = abs(dj) - sw * (1 if dj > 0 else -1) * 0.0 + (sw if dj < 0 else -sw) * 0.0
                scg = (0.62 if far else 0.8); dxg = side * (0.62 if far else 0.42) / scg + side * sw * 0.25
                yawg = -side * (55 if far else 34); ag = (0.6 if far else 0.85) * al
                q = quad(ox, oy - ph * sc_ * (0.02 if far else 0.0), pw * sc_ * scg, ph * sc_ * scg, rl, yawg, dxg)
                (glass_vp(out, blur, warp(w["shape"], q), ag * 0.7) if s.get("style") == "visionos" else glass(out, blur, warp(w["shape"], q), ag, glow=0.45 * w.get("glow", 1.0)))
                over(out, warp(w["imgs"]["blur:" + cs[k]["file"]], q), ag)
        for f, dx, yaw, alpha in layers(w["cards"], t):
            if alpha <= 0.01: continue
            q = quad(ox, oy, pw * sc_, ph * sc_, rl, yaw, dx)
            (glass_vp(out, blur, warp(w["shape"], q), alpha * al) if s.get("style") == "visionos" else glass(out, blur, warp(w["shape"], q), alpha * al, glow=(0.35 if w["cards"][0]["type"] == "tag" else 0.55) * w.get("glow", 1.0)))
            over(out, warp(w["imgs"][f], q), alpha * al)
        if s.get("style") == "visionos":
            qm = warp(w["shape"], quad(ox, oy, pw * sc_, ph * sc_, rl, 0, 0)) * al
            for hnd in FR[i]["hands"]:   # hover: стекло подсвечивается под пальцем, как в Vision Pro
                p = hnd["lm"][8]; px, py = int(p[0]), int(p[1])
                if 0 <= px < W and 0 <= py < H and qm[py, px] > 0.3:
                    spot = np.zeros((H, W), np.float32); cv2.circle(spot, (px, py), int(pw * 0.22), 1, -1)
                    spot = cv2.GaussianBlur(spot, (0, 0), pw * 0.10) * qm * 0.16
                    out[:] = np.clip(out + spot[..., None], 0, 1)
            for tt in [c["at"] for c in w["cards"][1:]]:   # тихое белое кольцо у пальца на свайпе
                uu = (t - (tt - 0.10)) / 0.40
                if 0 < uu < 1 and FR[i]["hands"]:
                    p = min(FR[i]["hands"], key=lambda h: (h["lm"][8][0] - ox) ** 2 + (h["lm"][8][1] - oy) ** 2)["lm"][8]
                    ring = np.zeros((H, W), np.float32); cv2.circle(ring, (int(p[0]), int(p[1])), int(14 + 46 * (1 - (1 - uu) ** 3)), 1, 3, cv2.LINE_AA)
                    ring = cv2.GaussianBlur(ring, (0, 0), 1.5) * (1 - uu) * 0.7
                    out[:] = np.clip(out * (1 - ring[..., None]) + ring[..., None], 0, 1)
            nz = rng.normal(0, s.get("grain", 0.012), (H, W, 1)).astype(np.float32)   # зерно как у камеры, чтобы окно не было «цифровой наклейкой»
            out[:] = np.clip(out + nz * qm[..., None], 0, 1)
        # кольцо у пальца на каждом перелистывании/тапе
        if a["type"] == "hand" and s.get("ripple", True) and FR[i]["hands"] and s.get("style") != "visionos":
            lm = pick_hand(i, a.get("side", "any"))
            for tt in [c["at"] for c in w["cards"][1:]] + [c["tap"] for c in w["cards"] if c.get("tap")]:
                uu = (t - (tt - 0.12)) / 0.45
                if lm is not None and 0 < uu < 1:
                    p = lm[8]; rr = int(20 + 70 * (1 - (1 - uu) ** 3))
                    ring = np.zeros((H, W), np.float32)
                    cv2.circle(ring, (int(p[0]), int(p[1])), rr, 1, 5, cv2.LINE_AA)
                    ring = cv2.GaussianBlur(ring, (0, 0), 2)[..., None] * (1 - uu)
                    out[:] = np.clip(out * (1 - ring) + np.array([0.1, 0.85, 1.0]) * ring, 0, 1)
        if base is not None:  # рука/человек этого окна — перед ним (у каждого окна свой «передний план»)
            m = occ(w["front"]); out = out * (1 - m) + base * m
    o8 =np.uint8(np.clip(out, 0, 1) * 255)
    if prev: shots.append(cv2.resize(o8, (W // 3, H // 3)))
    else: cv2.imwrite(f"{work}/out/f{i:04d}.jpg", o8, [cv2.IMWRITE_JPEG_QUALITY, 93])
    if not prev and i % 50 == 0: print("compose", i, N, flush=True)
if prev:
    cv2.imwrite(f"{work}/preview.jpg", np.hstack(shots)); print("preview →", f"{work}/preview.jpg")
