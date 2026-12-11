"""Light (TradingView-style) hologram screen. draw(st) -> BGRA premultiplied (CANH x CW x 4), design colours.
Panel = (0,0,CW,CH), window bar below it."""
import json, math, datetime as dt
import numpy as np
import cairocffi as cairo

CW, CH = 1470, 1230
CANH = 1300
R = 30
X0, X1, Y0, Y1 = 30, CW - 34, 400, 1130
AX = X0 + 12
TB_Y0, TB_Y1 = 200, 300          # timeframe toolbar band
FONT = "Inter"
INK = (0.075, 0.09, 0.13)        # #131722
GREY = (0.47, 0.49, 0.56)
UP = (0.03, 0.60, 0.51)          # #089981
DN = (0.95, 0.21, 0.27)          # #F23645
BLUE = (0.16, 0.38, 1.0)         # #2962FF
GRN = (0.13, 0.62, 0.36); RED = (0.89, 0.20, 0.22); GRY = (0.42, 0.44, 0.50)
MONTHS = ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
TFS = ["1м", "5м", "15м", "1ч", "4ч", "1Д", "1Н"]
TB_W = 112
BG_A = 0.40

def load(path):
    d = json.load(open(path))
    return np.array([[x[0] / 3600000.0 + 7, float(x[1]), float(x[2]), float(x[3]), float(x[4])] for x in d])
K1 = load("/home/claude/holo/data/k_1h.json"); K4 = load("/home/claude/holo/data/k_4h.json")
LAST = float(K1[-1, 4]); CHG = (K1[-1, 4] / K1[-25, 4] - 1) * 100

def _tl():
    t, h, l = K1[:, 0], K1[:, 2], K1[:, 3]; n = len(K1)
    k1 = max(range(n - 72, n), key=lambda k: h[k])
    s, kk = max(((h[k] - h[k1]) / (t[k] - t[k1]), k) for k in range(k1 + 3, n - 2))
    k0 = min(range(n - 200, n), key=lambda k: l[k])
    s2, kk2 = min(((l[k] - l[k0]) / (t[k] - t[k0]), k) for k in range(k0 + 6, n - 1))
    return (t[k1] + 0.5, h[k1], s, t[kk] + 0.5), (t[k0] + 0.5, l[k0], s2, t[kk2] + 0.5)
TL_DOWN, TL_UP = _tl()

# his own drawings, read off his tablet (Bybit 1ч) and converted to time/price (local hours since epoch, USD)
import datetime as _dt
_D1 = (_dt.datetime(2026, 12, 1) - _dt.datetime(1970, 1, 1)).total_seconds() / 3600.0
def _T(day, h, m=0): return _D1 + (day - 1) * 24 + h + m / 60.0
TRED = (0.90, 0.22, 0.25); TGRN_F = (0.70, 0.86, 0.45); TGRN_B = (0.42, 0.66, 0.20); TBLK = (0.10, 0.10, 0.12)
DRAW = [
    ("zone", "zone", _T(6, 10, 30), 43820, 44020),
    ("hA", "hray", _T(6, 21, 0), 46110),
    ("hB", "hray", _T(6, 19, 36), 45985),
    ("hC", "hray", _T(6, 20, 44), 45425),
    ("desc", "line", (_T(6, 3, 30), 49894), (_T(14, 0, 24), 45186)),
    ("asc", "line", (_T(4, 21, 34), 43403), (_T(13, 13, 7), 50859)),
    ("steep", "seg", (_T(9, 1, 2), 43852), (_T(9, 21, 32), 51405)),
    ("arrow", "arrow", (_T(12, 4, 24), 42659), (_T(13, 2, 39), 43728)),
]
LEVELS = []

def fmt(p): return f"{p:,.0f}".replace(",", " ")
def fmt1(p): return f"{p:,.1f}".replace(",", " ").replace(".", ",")

def rrect(c, x, y, w, h, r):
    r = max(0.1, min(r, w / 2, h / 2)); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def font(c, size, bold=False):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
def tw(c, s, size, bold=False): font(c, size, bold); return c.text_extents(s)[4]
def text(c, s, x, y, size, rgba, bold=False, align="l"):
    font(c, size, bold); xa = c.text_extents(s)[4]
    if align == "r": x -= xa
    elif align == "c": x -= xa / 2
    c.move_to(x, y); c.set_source_rgba(*rgba); c.show_text(s); return xa

def plate(c, s, x, y, bg, fg, size, a, sc, anchor="r"):
    w = tw(c, s, size, True) + 28; h = size + 18
    if anchor == "r": x -= w
    c.save(); c.translate(x + w / 2, y); c.scale(sc, sc); c.translate(-(x + w / 2), -y)
    rrect(c, x, y - h / 2, w, h, 9); c.set_source_rgba(*bg, 0.95 * a); c.fill()
    text(c, s, x + 14, y + size * 0.36, size, (*fg, a), True); c.restore()

def axis_tag(c, s, y, bg, fg=(1, 1, 1), a=1.0):
    w = tw(c, s, 30, True) + 24
    rrect(c, X0 + 4, y - 24, w, 48, 7); c.set_source_rgba(*bg, a); c.fill()
    text(c, s, X0 + 16, y + 11, 30, (*fg, a), True)

def nice_step(rng, n=6):
    raw = rng / n; mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag: return m * mag
    return 10 * mag

def candle_at(K, t):
    per = K[1, 0] - K[0, 0]; k = int(np.clip(np.searchsorted(K[:, 0], t, "right") - 1, 0, len(K) - 1)); return K[k], per

def draw(st):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CANH); c = cairo.Context(surf)
    fo = cairo.FontOptions(); fo.set_antialias(cairo.ANTIALIAS_GRAY); fo.set_hint_style(cairo.HINT_STYLE_NONE); c.set_font_options(fo)
    ylo, yhi = st["y"]; py = lambda p: Y1 - (p - ylo) / (yhi - ylo) * (Y1 - Y0)
    Kmain, _, tl0, tr0 = st["views"][-1]; span = tr0 - tl0
    tx = lambda t: X0 + (t - tl0) / span * (X1 - X0)

    # ---- screen ----
    rrect(c, 0, 0, CW, CH, R); c.set_source_rgba(1, 1, 1, BG_A); c.fill()
    rrect(c, 1.5, 1.5, CW - 3, CH - 3, R - 1.5); c.set_line_width(3); c.set_source_rgba(1, 1, 1, 0.9); c.stroke()
    # header
    text(c, "BTCUSDT", 40, 82, 52, (*INK, 1), True)
    text(c, "Bitcoin / TetherUS · Binance", 42, 132, 28, (*GREY, 1))
    text(c, fmt1(LAST), CW - 40, 84, 56, (*INK, 1), True, "r")
    chs = f"{CHG:+.2f}%".replace(".", ",").replace("-", "−")
    text(c, chs, CW - 40, 132, 30, (*(DN if CHG < 0 else UP), 1), True, "r")
    # toolbar
    c.rectangle(0, TB_Y0 - 22, CW, 1.6); c.set_source_rgba(*INK, 0.10); c.fill()
    c.rectangle(0, TB_Y1 + 20, CW, 1.6); c.set_source_rgba(*INK, 0.10); c.fill()
    x0 = st["tb_x0"]; sel = st["tb_sel"]; mix = st.get("tb_mix", 1.0); press = st.get("tb_press", 0.0)
    cy = (TB_Y0 + TB_Y1) / 2
    for k, it in enumerate(TFS):
        bx = x0 + k * TB_W
        on_new = (k == sel) * mix; on_old = (k == st.get("tb_prev", sel)) * (1 - mix) if k != sel else 0
        on = max(on_new, on_old)
        c.save()
        if k == sel and press > 0:
            sc = 1 - 0.10 * press; c.translate(bx + TB_W / 2, cy); c.scale(sc, sc); c.translate(-(bx + TB_W / 2), -cy)
            rrect(c, bx + 6, TB_Y0 + 8, TB_W - 12, TB_Y1 - TB_Y0 - 16, 16); c.set_source_rgba(*INK, 0.22 * press); c.fill()
        if on > 0:
            rrect(c, bx + 8, TB_Y0 + 12, TB_W - 16, TB_Y1 - TB_Y0 - 24, 16); c.set_source_rgba(*BLUE, 0.95 * on); c.fill()
        col = tuple(INK[j] * (1 - on) + 1.0 * on for j in range(3))
        text(c, it, bx + TB_W / 2, cy + 12, 34, (*col, 0.6 + 0.4 * on), True, "c")
        c.restore()
    ix = x0 + len(TFS) * TB_W + 30
    c.rectangle(ix, TB_Y0 + 22, 1.6, TB_Y1 - TB_Y0 - 44); c.set_source_rgba(*INK, 0.15); c.fill()
    text(c, "Индикаторы", ix + 28, cy + 11, 30, (*INK, 0.55))

    # watermark
    text(c, f"BTCUSDT, {st['tf']}", (X0 + X1) / 2, (Y0 + Y1) / 2 + 40, 110, (*INK, 0.045), True, "c")
    # grid + price axis
    step = nice_step(yhi - ylo); p = math.ceil(ylo / step) * step; ticks = []
    while p < yhi:
        y = py(p)
        if Y0 + 10 < y < Y1 - 10:
            c.rectangle(X0, y - 0.8, X1 - X0, 1.6); c.set_source_rgba(*INK, 0.065); c.fill(); ticks.append((p, y))
        p += step
    c.rectangle(X0, Y1 + 18, X1 - X0, 1.6); c.set_source_rgba(*INK, 0.12); c.fill()
    for p, y in ticks:
        w_ = tw(c, fmt(p), 29) + 18
        rrect(c, AX - 9, y - 21, w_, 42, 8); c.set_source_rgba(1, 1, 1, 0.82); c.fill()
        text(c, fmt(p), AX, y + 10, 29, (*INK, 0.8))
    every = 24 if span < 260 else (48 if span < 520 else (24 * 7 if span < 2000 else 24 * 14))
    t = math.floor(tl0 / 24) * 24
    while t <= tr0:
        if tl0 < t < tr0:
            x = tx(t); dd = dt.datetime.fromtimestamp(t * 3600, dt.UTC)
            if every == 24 or (every == 48 and dd.day % 2 == 0) or (every >= 168 and dd.weekday() == 0):
                c.rectangle(x - 0.8, Y0, 1.6, Y1 - Y0); c.set_source_rgba(*INK, 0.05); c.fill()
                if 70 < x < X1 - 50: text(c, f"{dd.day} {MONTHS[dd.month - 1]}", x, Y1 + 66, 29, (*INK, 0.7), False, "c")
        t += 24

    c.save(); c.rectangle(X0, Y0 - 30, X1 - X0, Y1 - Y0 + 48); c.clip()
    lv = st["levels"]
    def ext(pr): return X0 + (X1 - X0) * min(1.0, pr / 0.8)
    for did, kind, *g in DRAW:
        pr = lv.get(did, 0)
        if pr <= 0 or kind != "zone": continue
        t0_, lo, hi = g; xs = max(X0, tx(t0_)); xe = min(ext(pr), X1)
        if xe > xs:
            y1, y2 = py(hi), py(lo)
            c.rectangle(xs, y1, xe - xs, max(3, y2 - y1)); c.set_source_rgba(*TGRN_F, 0.75); c.fill()
            c.rectangle(xs, y1, xe - xs, max(3, y2 - y1)); c.set_line_width(2.2); c.set_source_rgba(*TGRN_B, 0.95); c.stroke()
    # touched-candle highlight band
    hl = st.get("touch")
    if hl and hl[1] > 0.01:
        cd, per = candle_at(Kmain, hl[0]); xc = tx(cd[0] + per / 2); bw = max(6, per / span * (X1 - X0))
        c.rectangle(xc - bw * 0.75, Y0, bw * 1.5, Y1 - Y0); c.set_source_rgba(*BLUE, 0.07 * hl[1]); c.fill()
    # candles
    redraw = st.get("redraw", 1.0)
    for li, (K, al, tl, tr) in enumerate(st["views"]):
        if al <= 0.01: continue
        per = K[1, 0] - K[0, 0]; sp = tr - tl
        main = li == len(st["views"]) - 1
        bw = max(2.6, per / sp * (X1 - X0) * 0.70); ww = max(2.2, min(3.4, bw * 0.16))
        sel_ = (K[:, 0] + per > tl) & (K[:, 0] < tr)
        for to, o, h, l, cl in K[sel_]:
            x = X0 + (to + per / 2 - tl) / sp * (X1 - X0); col = UP if cl >= o else DN
            ak = al
            if main and redraw < 1: ak = al * max(0.0, min(1.0, (redraw * 1.25 - (x - X0) / (X1 - X0)) / 0.25))
            if ak <= 0.01: continue
            c.set_source_rgba(*col, ak)
            c.rectangle(x - ww / 2, py(h), ww, max(1, py(l) - py(h))); c.fill()
            yt, yb = py(max(o, cl)), py(min(o, cl)); c.rectangle(x - bw / 2, yt, bw, max(2, yb - yt)); c.fill()
    for did, kind, *g in DRAW:
        pr = lv.get(did, 0)
        if pr <= 0 or kind == "zone": continue
        xe = ext(pr)
        c.save(); c.rectangle(X0, Y0 - 30, xe - X0, Y1 - Y0 + 48); c.clip()
        if kind == "hray":
            t0_, p_ = g; xs = max(X0, tx(t0_)); y = py(p_)
            c.move_to(xs, y); c.line_to(X1, y); c.set_source_rgba(*TRED, 0.9); c.set_line_width(2.4); c.stroke()
        elif kind in ("line", "seg"):
            (ta, pa), (tb, pb) = g; s_ = (pb - pa) / (tb - ta)
            if kind == "line": t_a, t_b = tl0 - span, tr0 + span
            else: t_a, t_b = ta, tb
            c.move_to(tx(t_a), py(pa + s_ * (t_a - ta))); c.line_to(tx(t_b), py(pa + s_ * (t_b - ta)))
            c.set_source_rgba(*TRED, 0.95); c.set_line_width(3.0); c.stroke()
        elif kind == "arrow":
            (ta, pa), (tb, pb) = g; xa, ya, xb, yb = tx(ta), py(pa), tx(tb), py(pb)
            ang = math.atan2(yb - ya, xb - xa); hl = 34
            c.move_to(xa, ya); c.line_to(xb - math.cos(ang) * hl * 0.6, yb - math.sin(ang) * hl * 0.6)
            c.set_source_rgba(*TBLK, 0.95); c.set_line_width(7); c.stroke()
            c.move_to(xb, yb)
            c.line_to(xb - hl * math.cos(ang - 0.42), yb - hl * math.sin(ang - 0.42))
            c.line_to(xb - hl * math.cos(ang + 0.42), yb - hl * math.sin(ang + 0.42)); c.close_path(); c.fill()
        c.restore()
    c.restore()

    # last price line + tag
    yl = py(LAST); colL = UP if K1[-1, 4] >= K1[-1, 1] else DN
    if Y0 < yl < Y1:
        c.set_dash([3, 6]); c.move_to(X0, yl); c.line_to(X1, yl); c.set_source_rgba(*colL, 0.9); c.set_line_width(2); c.stroke(); c.set_dash([])
    if Y0 < yl < Y1: axis_tag(c, fmt1(LAST), yl, colL)

    # legend (OHLC of touched / last candle)
    lg = st.get("legend_t")
    cd, per = candle_at(Kmain, lg if lg is not None else Kmain[-1, 0])
    o, h, l, cl = cd[1:5]; colc = UP if cl >= o else DN
    xx = X0 + 8; yy = Y0 - 42
    for lab_, v in (("О", o), ("В", h), ("Н", l), ("З", cl)):
        xx += text(c, lab_ + " ", xx, yy, 27, (*INK, 0.6)); xx += text(c, fmt1(v) + "   ", xx, yy, 27, (*colc, 1), True)

    # crosshair
    cr = st.get("cross")
    if cr and cr[2] > 0.01:
        x, y, a = cr
        if X0 < x < X1 and Y0 < y < Y1:
            c.set_dash([6, 6]); c.set_line_width(1.8); c.set_source_rgba(*INK, 0.55 * a)
            c.move_to(X0, y); c.line_to(X1, y); c.stroke(); c.move_to(x, Y0); c.line_to(x, Y1); c.stroke(); c.set_dash([])
            pr_ = ylo + (Y1 - y) / (Y1 - Y0) * (yhi - ylo)
            axis_tag(c, fmt1(pr_), y, INK, (1, 1, 1), a)
            tt = tl0 + (x - X0) / (X1 - X0) * span; dd = dt.datetime.fromtimestamp(tt * 3600, dt.UTC)
            s2 = f"{dd.day} {MONTHS[dd.month - 1]} '26  {dd.hour:02d}:00"; w2 = tw(c, s2, 27, True) + 24
            rrect(c, x - w2 / 2, Y1 + 30, w2, 46, 7); c.set_source_rgba(*INK, a); c.fill()
            text(c, s2, x, Y1 + 63, 27, (1, 1, 1, a), True, "c")


    # alert popup (closed by the first tap on its x)
    pp = st.get("popup")
    if pp and pp["a"] > 0.01:
        a = pp["a"]; sc = pp.get("s", 1.0); bxx, byy = pp["x"], pp["y"]      # centre of the close button
        w, h = 560, 170; x = bxx + 44 - w; y = byy - 44
        c.save(); c.translate(x + w / 2, y + h / 2); c.scale(sc, sc); c.translate(-(x + w / 2), -(y + h / 2))
        for k in range(8, 0, -1):
            rrect(c, x - k, y + 6 - k * 0.6, w + 2 * k, h + 2 * k, 26 + k); c.set_source_rgba(0, 0, 0, 0.018 * a); c.fill()
        rrect(c, x, y, w, h, 24); c.set_source_rgba(1, 1, 1, 0.97 * a); c.fill()
        rrect(c, x, y, w, h, 24); c.set_line_width(2); c.set_source_rgba(*INK, 0.10 * a); c.stroke()
        # bell
        bx_, by_ = x + 50, y + 62
        c.arc(bx_, by_, 26, 0, 2 * math.pi); c.set_source_rgba(*BLUE, 0.14 * a); c.fill()
        c.move_to(bx_ - 12, by_ + 9); c.curve_to(bx_ - 12, by_ - 16, bx_ + 12, by_ - 16, bx_ + 12, by_ + 9); c.close_path()
        c.set_source_rgba(*BLUE, a); c.fill(); c.arc(bx_, by_ + 12, 4, 0, 2 * math.pi); c.fill()
        text(c, "Оповещение", x + 92, y + 58, 30, (*INK, a), True)
        text(c, "BTCUSDT пересёк 47 000 ↑", x + 92, y + 104, 28, (*INK, 0.75 * a))
        text(c, "только что", x + 92, y + 146, 24, (*GREY, a))
        pr = pp.get("press", 0.0)
        c.arc(bxx, byy, 26, 0, 2 * math.pi); c.set_source_rgba(*INK, (0.07 + 0.20 * pr) * a); c.fill()
        c.set_line_width(3.5); c.set_source_rgba(*INK, 0.7 * a)
        c.move_to(bxx - 9, byy - 9); c.line_to(bxx + 9, byy + 9); c.move_to(bxx + 9, byy - 9); c.line_to(bxx - 9, byy + 9); c.stroke()
        c.restore()
    # touch indicators (finger contact)
    for (rx, ry, p) in st.get("rings", []):
        if 0 <= p <= 1:
            c.arc(rx, ry, 24 + 26 * p, 0, 2 * math.pi); c.set_source_rgba(*BLUE, 0.16 * (1 - p)); c.fill()
            c.arc(rx, ry, 24 + 26 * p, 0, 2 * math.pi); c.set_line_width(4); c.set_source_rgba(*BLUE, 0.55 * (1 - p)); c.stroke()
    # handle, faint
    text(c, "@dima_trader_scalper", X0 + 6, CH - 22, 24, (*INK, 0.35))
    # window bar
    rrect(c, CW / 2 - 105, CH + 34, 210, 16, 8); c.set_source_rgba(1, 1, 1, 0.85 * st.get("bar", 1.0)); c.fill()
    surf.flush()
    return np.frombuffer(surf.get_data(), np.uint8).reshape(CANH, surf.get_stride() // 4, 4)[:, :CW].copy()

_PM = None
def panel_mask():
    global _PM
    if _PM is None:
        s = cairo.ImageSurface(cairo.FORMAT_A8, CW, CANH); c = cairo.Context(s)
        rrect(c, 0, 0, CW, CH, R); c.set_source_rgba(1, 1, 1, 1); c.fill(); s.flush()
        _PM = np.frombuffer(s.get_data(), np.uint8).reshape(CANH, s.get_stride())[:, :CW].copy()
    return _PM

def fit_y(K, tl, tr):
    per = K[1, 0] - K[0, 0]; sel = (K[:, 0] + per > tl) & (K[:, 0] < tr)
    lo, hi = K[sel, 3].min(), K[sel, 2].max(); r = hi - lo
    return lo - 0.10 * r, hi + 0.10 * r
