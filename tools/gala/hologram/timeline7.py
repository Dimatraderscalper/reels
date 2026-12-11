"""v2 plan: white TradingView screen pulled out of the tablet; zoom follows the real finger spread;
first one-finger touch = tap on a candle (small zoom + highlight); later one-finger press on the top TF bar = 1ч -> 4ч."""
import json, math, sys
import numpy as np, cv2
sys.path.insert(0, "/home/claude/holo/scripts60")
import chart4 as C

W_ = "/home/claude/holo/W60"
T = json.load(open(f"{W_}/track.json")); FR = T["frames"]; N = len(FR); FPS = 60.0
Araw = np.array([np.array(a).reshape(2, 3) for a in json.load(open(f"{W_}/align.json"))])
# temporal smoothing of the room alignment (kills jitter, keeps real camera motion)
A = Araw.copy()
for i in range(N):
    sig = 4.4 if i >= 300 else 2.0
    ks = np.arange(max(0, i - 14), min(N, i + 15)); w = np.exp(-0.5 * ((ks - i) / sig) ** 2)
    if i >= 300: ks, w = ks[ks >= 300], w[ks >= 300]
    elif True: ks, w = ks[ks < 300], w[ks < 300]
    A[i] = (Araw[ks] * w[:, None, None]).sum(0) / w.sum()
A3 = [np.vstack([a, [0, 0, 1]]) for a in A]
t_of = lambda i: i / FPS
fr_of = lambda t: int(round(t * FPS))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def sstep(x): x = clamp(x); return x * x * (3 - 2 * x)
def std_ease(x):  # material standard (0.2,0,0,1) approx
    x = clamp(x); return 1 - (1 - x) ** 4

# ---------- hands ----------
LM = np.full((N, 21, 2), np.nan)
for i, f in enumerate(FR):
    if f["hands"]:
        h = max(f["hands"], key=lambda h: np.linalg.norm(np.array(h["lm"][0][:2]) - np.array(h["lm"][9][:2])))
        LM[i] = np.array(h["lm"])[:, :2]
have = ~np.isnan(LM[:, 0, 0])
LMF = LM.copy(); idx = np.where(have)[0]
for a, b in zip(idx[:-1], idx[1:]):
    if 1 < b - a <= 80:
        for k in range(a + 1, b):
            u = (k - a) / (b - a); LMF[k] = LM[a] * (1 - u) + LM[b] * u
haveF = ~np.isnan(LMF[:, 0, 0])
pinch = np.where(haveF[:, None], (LMF[:, 4] + LMF[:, 8]) / 2, np.nan)
dpx = np.where(haveF, np.linalg.norm(LMF[:, 4] - LMF[:, 8], axis=1), np.nan)

# ---------- panel geometry (ref = frame 240 coords) ----------
CWp, CHp = C.CW, C.CH; PX0, PW = 40.0, 970.0; S = CWp / PW
SRC = np.float32([[0, 0], [CWp, 0], [CWp, CHp], [0, CHp]])
def to_ref(i, p): M = np.linalg.inv(A3[i]); return (M[:2, :2] @ np.asarray(p, float)) + M[:2, 2]
def apply(M, P): P = np.asarray(P, float); return (M[:2, :2] @ P.T).T + M[:2, 2]
import matte4 as matte3
TIP = {}
def tip_of(i):
    if i in TIP: return TIP[i]
    if not have[i]: return None
    im = cv2.imread(f"{W_}/frames/f{i:04d}.jpg"); a = matte3.hand_alpha(i, im, 0, 0, im.shape[1], im.shape[0])
    p6, p8 = LM[i, 6], LM[i, 8]; d = p8 - p6; d /= np.linalg.norm(d) + 1e-6
    ys, xs = np.where(a > 0.5); P = np.stack([xs, ys], 1).astype(float)
    rel = P - p8; along = rel @ d; perp = np.abs(rel @ np.array([-d[1], d[0]]))
    sel = (np.linalg.norm(rel, axis=1) < 110) & (perp < 26) & (along > -40)
    if not sel.any(): TIP[i] = p8.copy(); return TIP[i]
    k = np.argmax(along[sel]); t = P[sel][k] - d * 7          # 7 px back from the very end = the pad that touches
    TIP[i] = t; return t
# the press: the frame in 23.75-24.15 where the fingertip stops (slowest)
cand = [i for i in range(fr_of(24.95), fr_of(25.25)) if have[i]]
PRESS_I = max(cand, key=lambda i: tip_of(i)[1]); PRESS = PRESS_I / FPS      # the finger dips into the screen = the press
press_ref = to_ref(PRESS_I, tip_of(PRESS_I))
print("press at", round(PRESS, 2), np.round(tip_of(PRESS_I)))
TOP = press_ref[1] - ((C.TB_Y0 + C.TB_Y1) / 2) / S
REF_RECT = np.float64([[PX0, TOP], [PX0 + PW, TOP], [PX0 + PW, TOP + PW * CHp / CWp], [PX0, TOP + PW * CHp / CWp]])
TB_X0 = (press_ref[0] - PX0) * S - 3.5 * C.TB_W   # the 1ч button sits under the pressing fingertip
SCREEN57 = np.float64([[-30, 410], [1062, 420], [1058, 1128], [-30, 1150]])
L0, L1, S0, S1 = 1.85, 2.75, 5.10, 5.85
CARRY_W = 620.0; BAR = np.array([CWp / 2, CHp + 42.0])

def rect_quad(cx_bar, cy_bar, w, rot_deg):
    s = w / CWp; r = math.radians(rot_deg); Rm = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
    return (Rm @ ((SRC - BAR) * s).T).T + [cx_bar, cy_bar]

ps = pinch.copy()
for k in range(1, N):
    if np.isnan(ps[k, 0]): ps[k] = ps[k - 1]
    elif not np.isnan(ps[k - 1, 0]): ps[k] = ps[k - 1] + 0.384 * (ps[k] - ps[k - 1])
vel = np.zeros(N)
for k in range(2, N - 2):
    if not np.isnan(ps[k + 2, 0]) and not np.isnan(ps[k - 2, 0]): vel[k] = (ps[k + 2, 0] - ps[k - 2, 0]) / 4
roll = np.zeros(N); r = 0
for k in range(N): r += 0.134 * (clamp(-vel[k] * 0.24, -2.5, 2.5) - r); roll[k] = r

RC = REF_RECT.mean(0)
cw = np.array([apply(A3[i], RC[None])[0] for i in range(N)])
cws = cw.copy()
for i in range(300, N):
    ks = np.arange(max(300, i - 36), min(N, i + 37)); w = np.exp(-0.5 * ((ks - i) / 12.0) ** 2)
    cws[i] = (cw[ks] * w[:, None]).sum(0) / w.sum()
def level_rect(i): return REF_RECT - RC + cws[i]
def zsmooth(x, sig):
    """zero-phase gaussian smoothing over valid samples (offline: no lag, no jitter)"""
    x = np.asarray(x, float); ok = ~np.isnan(x)
    if ok.sum() < 2: return x
    xi = np.interp(np.arange(len(x)), np.where(ok)[0], x[ok])
    r = int(3 * sig); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    y = np.convolve(np.pad(xi, r, mode="edge"), k, mode="valid"); y[~ok] = np.nan; return y
TPF, TOF, FLYF = 122, 298, 9            # fingers close on the laptop / fingers open / ball flight frames
T_BURST = (TOF + FLYF) / FPS; UNF = 0.40
def eob(x, k=1.70158):
    x = clamp(x); return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2
quads, opac = [], []
for i in range(N):
    t = t_of(i); Fq = level_rect(i) if i >= 300 else apply(A3[i], REF_RECT)
    if t < T_BURST: quads.append(Fq); opac.append(0.0); continue
    if t < T_BURST + UNF:
        u = (t - T_BURST) / UNF; sc = 0.03 + 0.97 * eob(u, 1.1); c = Fq.mean(0)
        quads.append(c + (Fq - c) * sc); opac.append(sstep(u / 0.22)); continue
    quads.append(Fq); opac.append(1.0)
# --- the ball: held at the pinch point, flies off at release, bursts into the window
BT = json.load(open(f"{W_}/ball_track.json")); bt = np.array([BT[str(i)] for i in range(TPF, TOF + 1)])
bt[:, 0] = zsmooth(bt[:, 0], 0.8); bt[:, 1] = zsmooth(bt[:, 1], 0.8)
hc = np.array([np.nanmean(LMF[i, [5, 9, 13]], axis=0) if haveF[i] else [np.nan, np.nan] for i in range(TPF, TOF + 1)])
hc[:, 0] = zsmooth(hc[:, 0], 6.0); hc[:, 1] = zsmooth(hc[:, 1], 6.0)
RB = 20.0
ball = [None] * N
for i in range(TPF, min(N, TOF + FLYF + int(0.16 * FPS))):
    if i <= TOF:
        p = bt[i - TPF]; d = p - hc[i - TPF]; d = d / max(1e-6, np.linalg.norm(d)) if not np.isnan(d[0]) else np.array([-1.0, 0])
        p = p + d * RB * 0.45
        u = (i - TPF) / 6.0; r = RB * (eob(u, 2.2) if u < 1 else 1.0)
        ring = clamp((i - TPF) / (0.30 * FPS)) if i - TPF < 0.30 * FPS else None
        ball[i] = dict(x=float(p[0]), y=float(p[1]), r=float(r), a=1.0, top=1, ring=ring, ph=float((i - TPF) / FPS))
        p_rel = p
    elif i <= TOF + FLYF:
        u = (i - TOF) / FLYF; e = eout(u); c = np.mean(quads[TOF + FLYF], axis=0)
        p = p_rel * (1 - e) + c * e; p = p + np.array([0, -28.0]) * math.sin(math.pi * u)   # a short arc into the wall
        ball[i] = dict(x=float(p[0]), y=float(p[1]), r=float(RB * (1 - 0.25 * e)), a=1.0, top=0, ring=None, ph=float((i - TPF) / FPS))
    else:
        u = (i - TOF - FLYF) / (0.16 * FPS); c = np.mean(quads[i], axis=0)
        ball[i] = dict(x=float(c[0]), y=float(c[1]), r=float(RB * 0.75 * (1 + 2.5 * eout(u))), a=float(1 - sstep(u)), top=0, ring=None, ph=float((i - TPF) / FPS))
quads = np.array(quads); cen = quads.mean(1); v = np.zeros((N, 2)); v[1:] = cen[1:] - cen[:-1]
Hs = [cv2.getPerspectiveTransform(SRC, np.float32(q)) for q in quads]
def content_pt(i, p):
    h = np.linalg.inv(Hs[i]) @ [p[0], p[1], 1]; return h[:2] / h[2]
def frac(cx): return clamp((cx - C.X0) / (C.X1 - C.X0))


# ---------- chart: 4ч at start; swipe left -> chart slides left, alert appears; poke closes the alert; press 1ч -> hourly ----------
K1, K4 = C.K1, C.K4
NOW1 = K1[-1, 0] + 1; NOW4 = K4[-1, 0] + 4
def frac(cx): return clamp((cx - C.X0) / (C.X1 - C.X0))
def clampwin(tl, tr, now, fut):
    sp = tr - tl
    if sp > 300: fut = max(0.15, fut - (sp - 300) / 900)
    if tr > now + fut * sp: tl -= tr - (now + fut * sp); tr = now + fut * sp
    k0 = K1[0, 0] if now == NOW1 else K4[0, 0]
    if tl < k0: tr += k0 - tl; tl = k0
    return tl, tr
def zoom_about(tl, tr, a, f, per, now, fut):
    sp = tr - tl; ta = tl + a * sp; sp2 = min(max(sp / f, 18 * per), (520 if per == 1 else 400) * per)
    tl2 = ta - a * sp2; return clampwin(tl2, tl2 + sp2, now, fut)
SYN = [(9.85, 40), (10.0, 190), (10.2, 365), (10.45, 500), (10.7, 560), (10.75, 560)]
def dsyn(t): return float(np.interp(t, [a for a, _ in SYN], [b for _, b in SYN]))
GEST = [(9.85, 10.75, "syn", 864.0, 0.85), (20.25, 21.60, "trk", None, 0.85), (28.95, 30.40, "trk", None, 0.5), (33.45, 34.90, "trk", None, 0.85)]
Cc = 120.0
def zsmooth(x, sig):
    """zero-phase gaussian smoothing over valid samples (offline: no lag, no jitter)"""
    x = np.asarray(x, float); ok = ~np.isnan(x)
    if ok.sum() < 2: return x
    xi = np.interp(np.arange(len(x)), np.where(ok)[0], x[ok])
    r = int(3 * sig); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    y = np.convolve(np.pad(xi, r, mode="edge"), k, mode="valid"); y[~ok] = np.nan; return y
dsm = zsmooth(np.where(have, dpx, np.nan), 5.0)
_tipx = np.array([tip_of(i)[0] if (have[i] and fr_of(15.3) <= i <= fr_of(15.9)) else np.nan for i in range(N)])
tipx_s = zsmooth(_tipx, 2.5)
# swipe left (one finger) 15.43-15.68
SW0, SW1 = fr_of(15.43), fr_of(15.68)
SWIPE_P = tip_of(SW0)
# poke = the finger dips into the screen around 19.0-19.2
pk = [i for i in range(fr_of(18.95), fr_of(19.25)) if have[i]]
POKE_I = max(pk, key=lambda i: tip_of(i)[1]); POKE_T, POKE_P = POKE_I / FPS, tip_of(POKE_I)
print("swipe at", round(SW0 / FPS, 2), np.round(SWIPE_P), "poke at", round(POKE_T, 2), np.round(POKE_P))
poke_c = content_pt(POKE_I, POKE_P); press_c = content_pt(PRESS_I, tip_of(PRESS_I)); swipe_c = content_pt(SW0, SWIPE_P)

tf = 4; tl, tr = C._T(1, 0), C._T(14, 0)          # 4ч: Dec 1 -> Dec 14, his levels and the arrow in view
TAB1 = (C._T(4, 14), C._T(16, 6))                 # 1ч: exactly the window of his tablet chart
states = []; ylo = yhi = None; dprev = None; t_sw = None; panv = 0.0
for i in range(N):
    t = t_of(i); per = float(tf); now = NOW4 if tf == 4 else NOW1; fut = 0.30 if tf == 4 else 0.45
    g = next((g for g in GEST if g[0] <= t <= g[1]), None)
    if g:
        d = dsyn(t) if g[2] == "syn" else dsm[i]
        ax = g[3] if g[3] else (pinch[i, 0] if haveF[i] else None)
        if dprev is not None and not np.isnan(d) and ax is not None:
            f = ((d + Cc) / (dprev + Cc)) ** g[4]
            tl, tr = zoom_about(tl, tr, frac(content_pt(i, [ax, cen[i][1]])[0]), f, per, now, fut)
        dprev = d
    else: dprev = None
    # swipe: chart follows the finger a little to the left, then glides to a stop
    if SW0 < i <= SW1 and not np.isnan(tipx_s[i]) and not np.isnan(tipx_s[i - 1]):
        dx = (tipx_s[i] - tipx_s[i - 1]) * S
        panv = -0.22 * dx * (tr - tl) / (C.X1 - C.X0)
    else: panv *= 0.86
    if abs(panv) > 1e-4: tl, tr = clampwin(tl + panv, tr + panv, now, 0.40)
    if tf == 4 and t >= PRESS:
        tf = 1; t_sw = t; tl, tr = TAB1
    layers = [(tf, 1.0)]; win = (tl, tr); redraw = 1.0
    if T_BURST <= t < T_BURST + 0.6: redraw = (t - T_BURST) / 0.6
    if t_sw is not None and t - t_sw < 0.45:
        u = (t - t_sw) / 0.45; redraw = u; layers = [(4, max(0.0, 1 - u / 0.3)), (1, 1.0)]
    tgt = None
    for k, al in layers:
        if al <= 0: continue
        y_ = C.fit_y(K1 if k == 1 else K4, *win); tgt = y_ if tgt is None else tgt
    ylo, yhi = tgt
    lv = {}
    for k_, did in enumerate(("zone", "hA", "hB", "hC", "desc", "asc", "steep", "arrow")):
        a_ = 5.95 + 0.28 * k_; prg = clamp((t - a_) / 0.55)
        if prg > 0: lv[did] = eout(prg)
    st = dict(win=[float(win[0]), float(win[1])], layers=[[k, float(al)] for k, al in layers if al > 0], y=[float(ylo), float(yhi)],
              tf="4ч" if tf == 4 else "1ч", levels=lv, tb_x0=float(TB_X0), redraw=float(redraw))
    if t < PRESS - 0.07: st.update(tb_sel=4)
    elif t < PRESS: st.update(tb_sel=3, tb_prev=4, tb_mix=0.0, tb_press=sstep((t - PRESS + 0.07) / 0.07))
    else: st.update(tb_sel=3, tb_prev=4, tb_mix=std_ease((t - PRESS) / 0.12), tb_press=1 - sstep((t - PRESS) / 0.18))
    rings = []
    for (tt, pc) in ((SW0 / FPS, swipe_c), (POKE_T, poke_c), (PRESS, press_c)):
        if 0 <= t - tt <= 0.45: rings.append([float(pc[0]), float(pc[1]), float((t - tt) / 0.45)])
    st["rings"] = rings
    # alert pops up right after the swipe, the poke on its x closes it
    if 15.80 <= t <= POKE_T + 0.30:
        a = sstep((t - 15.80) / 0.25); s_ = 0.92 + 0.08 * eout((t - 15.80) / 0.3); pr = 0.0
        if t >= POKE_T:
            pr = sstep((t - POKE_T) / 0.08); cl = sstep((t - POKE_T - 0.08) / 0.2); a *= (1 - cl); s_ *= 1 - 0.08 * cl
        st["popup"] = dict(a=float(a), s=float(s_), x=float(poke_c[0]), y=float(poke_c[1]), press=float(pr))
    states.append(st)

# zero-phase smoothing of the price scale, separately before / after the timeframe switch
ys = np.array([st["y"] for st in states]); swi = fr_of(PRESS) + 1
for a_, b_ in ((0, swi), (swi, N)):
    for k in (0, 1): ys[a_:b_, k] = zsmooth(ys[a_:b_, k], 9.0)
for st, y_ in zip(states, ys): st["y"] = [float(y_[0]), float(y_[1])]

events = [{"t": 1.9, "k": "open"}, {"t": 5.2, "k": "open"}] + [{"t": round(5.95 + 0.28 * k, 2), "k": "mark"} for k in range(0, 8, 2)] + \
         [{"t": 9.9, "k": "swipe"}, {"t": round(SW0 / FPS, 2), "k": "swipe"}, {"t": 15.8, "k": "mark"}, {"t": round(POKE_T, 2), "k": "tap"},
          {"t": 20.3, "k": "swipe"}, {"t": round(PRESS, 2), "k": "tap"}, {"t": 29.0, "k": "swipe"}, {"t": 33.5, "k": "swipe"}, {"t": 38.0, "k": "chime"}]
json.dump(dict(quads=quads.tolist(), opac=opac, ball=ball, tpf=TPF, vel=v.tolist(), states=states, lmf=np.nan_to_num(LMF, nan=-1).tolist(),
               havef=haveF.tolist(), A=[a.ravel().tolist() for a in A]), open(f"{W_}/tl7.json", "w"))
json.dump(events, open(f"{W_}/events7.json", "w"))
print("TOP", round(TOP), "TB_X0", round(TB_X0), "press", round(PRESS, 2))
for tt in (8, 10.8, 15.4, 15.9, 19.0, 21.7, 25.0, 25.2, 29.2, 30.5, 35.0):
    s_ = states[fr_of(tt)]; print(tt, s_["tf"], "span h", round(s_["win"][1] - s_["win"][0], 1), "right-now", round(s_["win"][1] - (NOW4 if s_['tf'] == '4ч' else NOW1), 1))
