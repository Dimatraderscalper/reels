#!/usr/bin/env python3
"""«Реплей» — анимированный график на РЕАЛЬНЫХ свечах Binance (cairo → ffmpeg), 1080×1920.

Два стиля по референсам Димы (12.12.2026):
  dark  — тёмный реплей-разбор: свечи печатаются по одной под слова, камера подъезжает,
          края экрана светятся цветом свечи, термины всплывают плашками ровно на слове
          (равные лои + облако SL, вынос, ММ набрал, слом, фибо курсором → 50 %, позиция,
          тейк + «+R»), субтитры Oswald по слову, вторая строка цветная.
  light — светлый экран биржи: свечи летят с автоскроллом и автомасштабом, шапка с живой
          ценой (зелёная/красная), объёмы, макс/мин окна, «B» на дне, полоса покупки/продажи
          из taker-buy, в конце отъезд на всю историю.

python3 replay.py dark  out.mp4 [--find]     # сетап ищет find_setup.py (5м по умолчанию)
python3 replay.py light out.mp4
"""
import cairocffi as cairo, math, json, glob, subprocess, sys, os, random, urllib.request

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("REPLAY_DATA", os.path.join(HERE, "data"))
BANK = os.environ.get("AUDIO_BANK", os.path.join(HERE, "..", "audio_bank"))
HANDLE = "@dima_trader_scalper"

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eob(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def rgb(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
def fmt(p, d=0): return f"{p:,.{d}f}".replace(",", " ")
def setc(cx, c, a=1.0): cx.set_source_rgba(c[0], c[1], c[2], c[3] * a)
def rrect(cx, x, y, w, h, r):
    r = max(0.1, min(r, w / 2, h / 2)); cx.new_sub_path()
    cx.arc(x + w - r, y + r, r, -math.pi / 2, 0); cx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cx.close_path()
def font(cx, fam, size, bold=False):
    cx.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cx.set_font_size(size)
def text(cx, s, x, y, size, col, fam='Fira Sans', bold=False, ax=0.0, ay=0.5, al=1.0):
    font(cx, fam, size, bold); adv = cx.text_extents(s)[4]; ch = size * 0.72
    cx.move_to(x - adv * ax, y + ch * (1 - ay)); setc(cx, col, al); cx.show_text(s)
    return adv, ch
def pill(cx, s, x, y, size, bg, fg, fam='Fira Sans', bold=True, ax=.5, ay=.5, sc=1.0, al=1.0,
         px=None, py=None, r=None, arrow=None, glow=None):
    if al <= 0.01 or sc <= 0.01: return
    font(cx, fam, size, bold); tw = cx.text_extents(s)[4]; ch = size * 0.72
    px = size * 0.5 if px is None else px; py = size * 0.42 if py is None else py
    w, h = tw + 2 * px, ch + 2 * py; r = h * 0.26 if r is None else r
    cx.save(); cx.translate(x, y); cx.scale(sc, sc); x0, y0 = -w * ax, -h * ay
    if glow:
        for k in range(6, 0, -1):
            rrect(cx, x0 - k * 3, y0 - k * 3, w + k * 6, h + k * 6, r + k * 3); setc(cx, glow, al * 0.05); cx.fill()
    rrect(cx, x0, y0, w, h, r); setc(cx, bg, al); cx.fill()
    if arrow == 'up':
        cx.move_to(x0 + w / 2 - 9, y0 + 1); cx.line_to(x0 + w / 2, y0 - 9); cx.line_to(x0 + w / 2 + 9, y0 + 1); setc(cx, bg, al); cx.fill()
    if arrow == 'down':
        cx.move_to(x0 + w / 2 - 9, y0 + h - 1); cx.line_to(x0 + w / 2, y0 + h + 9); cx.line_to(x0 + w / 2 + 9, y0 + h - 1); setc(cx, bg, al); cx.fill()
    font(cx, fam, size, bold); setc(cx, fg, al); cx.move_to(x0 + px, y0 + py + ch); cx.show_text(s)
    cx.restore()
def vis(t, tin, tout=None, fin=0.28, fout=0.22):
    """(scale, alpha) of an element that pops in at tin and fades at tout"""
    if t < tin: return 0.0, 0.0
    sc = eob((t - tin) / fin); al = clamp((t - tin) / 0.1)
    if tout is not None: al *= 1 - clamp((t - tout) / fout)
    return sc, al
def kf(keys, t, f=eio):
    """keyframes [(t, v...)] → interpolated tuple"""
    if t <= keys[0][0]: return keys[0][1:]
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = f((t - k0[0]) / max(1e-6, k1[0] - k0[0]))
            return tuple(lerp(a, b, u) for a, b in zip(k0[1:], k1[1:]))
    return keys[-1][1:]
def nice_step(r, n=7):
    raw = r / n; m = 10 ** math.floor(math.log10(raw))
    for s in (1, 2, 2.5, 5, 10):
        if raw <= s * m: return s * m
    return 10 * m

# ---------------------------------------------------------------- data
def fetch(symbol="BTCUSDT", iv="5m", n=4000, cache=True):
    """real candles from Binance public data API (works from the cloud; api.binance.com is geo-blocked)"""
    path = os.path.join(DATA, f"{symbol}_{iv}.json")
    if cache and os.path.exists(path): return json.load(open(path))
    rows, end = [], ""
    while len(rows) < n:
        url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval={iv}&limit=1000{end}"
        part = json.load(urllib.request.urlopen(url, timeout=30))
        if not part: break
        rows = part + rows; end = f"&endTime={part[0][0] - 1}"
    rows = sorted({r[0]: r for r in rows}.values(), key=lambda r: r[0])[-n:]
    B = [dict(t=r[0], o=float(r[1]), h=float(r[2]), l=float(r[3]), c=float(r[4]), v=float(r[5]),
              q=float(r[7]), tb=float(r[9])) for r in rows]
    os.makedirs(DATA, exist_ok=True); json.dump(B, open(path, "w")); return B

def forming(b, u):
    """partial candle at fraction u: price walks o → low/high → high/low → c"""
    bull = b['c'] >= b['o']; pts = [b['o'], b['l'] if bull else b['h'], b['h'] if bull else b['l'], b['c']]
    u = clamp(u); seg = min(2, int(u * 3)); w = u * 3 - seg; p = lerp(pts[seg], pts[seg + 1], w)
    walked = pts[:seg + 1] + [p]
    return dict(o=b['o'], h=max(walked), l=min(walked), c=p)

# ---------------------------------------------------------------- render loop
def render(draw, dur, out, audio=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cx = cairo.Context(surf)
    tmp = out + ".silent.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                           "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                           "-color_trc", "bt709", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    for i in range(n):
        draw(cx, i / FPS); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait()
    if audio:
        mux_audio(tmp, out, dur, *audio); os.remove(tmp)
    else:
        os.replace(tmp, out)

def still(draw, t, out, frames=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cx = cairo.Context(surf)
    if frames:  # warm up stateful camera
        for i in range(frames): draw(cx, t - (frames - i) / FPS)
    draw(cx, t); surf.write_to_png(out)

def mux_audio(video, out, dur, music_seed, events, music_vol=0.07):
    """music = Dima's own bank mix (mix.py), SFX from tools/audio_bank, all quiet"""
    mus = video + ".music.mp3"
    subprocess.run([sys.executable, os.path.join(BANK, "mix.py"), str(dur + 0.5), mus, str(music_seed)], check=True,
                   capture_output=True)
    ins = ["-i", video, "-i", mus]; fl = [f"[1:a]volume={music_vol}[m]"]; labs = ["[m]"]
    for j, (t, f, v) in enumerate(events):
        p = f if os.path.isabs(f) else os.path.join(BANK, f)
        if not os.path.exists(p): continue
        ins += ["-i", p]; k = len(ins) // 2 - 1; ms = int(t * 1000)
        fl.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms},volume={v}[s{j}]"); labs.append(f"[s{j}]")
    fl.append("".join(labs) + f"amix=inputs={len(labs)}:normalize=0:duration=first,atrim=0:{dur},alimiter=limit=0.9[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    os.remove(mus)

# ================================================================ DARK «Реплей»
class Dark:
    G, R, O, Y, BL, WH = rgb('#2fd67b'), rgb('#ff4b6e'), rgb('#ffa31a'), rgb('#ffd21f'), rgb('#5b6cff'), rgb('#f4f6f8')
    X0, X1, Y0, Y1 = 46, 928, 230, 1770

    def __init__(self, B, S, tf_label="5М", date_label=""):
        self.B, self.S, self.tf, self.date = B, S, tf_label, date_label
        a, b, s, k, t, e = (S[x] for x in 'abskte')
        self.hbar = max(range(b, s + 1), key=lambda i: B[i]['h'])      # structure high (BOS line)
        self.hibar = max(range(s, t), key=lambda i: B[i]['h'])         # fib top
        # replay position: bars < f are complete, bar int(f) is forming
        self.K = [(0, s + 1), (2.6, s + 1), (3.1, a - 3), (5.2, b + 1), (7.3, b + 1), (8.4, s), (9.7, s + 1), (13.2, s + 1),
                  (14.4, k + 1), (16.3, k + 1), (17.2, t), (21.2, t), (22.4, t + 1), (24.4, t + 1), (27.4, e + 1), (30, e + 1)]
        self.CAM = [(0, a - 4, s + 10), (2.6, a - 4, s + 10), (3.3, a - 14, b + 12), (7.2, a - 14, b + 12), (8.2, a - 4, s + 10),
                    (13.2, a - 4, s + 10), (14.2, b - 16, t + 12), (24.0, b - 16, t + 12), (25.0, b - 10, e + 8),
                    (27.6, b - 10, e + 8), (30, a - 12, e + 8)]
        self.CAP = [(0.12, 2.5, "ВИДИШЬ ЭТОТ ВЫНОС?", "ЭТО ТВОЙ ВХОД", self.G),
                    (5.2, 7.3, "ПОД ДВУМЯ ЛОЯМИ", "СТОПЫ ЛОНГИСТОВ", self.R),
                    (7.45, 9.5, "ЦЕНА ПРОКАЛЫВАЕТ", "ВСЕ СТОПЫ", self.R),
                    (9.7, 11.4, "ЭТО СНЯТИЕ", "ЛИКВИДНОСТИ", self.O),
                    (11.5, 13.2, "ММ НАБРАЛ ЛОНГ", "НА ТВОИХ СТОПАХ", self.R),
                    (14.5, 16.3, "ПРОБИЛИ ХАЙ —", "СЛОМ СТРУКТУРЫ", self.Y),
                    (17.3, 19.1, "ФИБА ОТ ВЫНОСА", "ДО ХАЯ", self.Y),
                    (19.3, 21.2, "ВХОД —", "НА ПОЛОВИНЕ", self.G),
                    (22.5, 24.3, "ЛОНГ. СТОП —", "ПОД ВЫНОСОМ", self.R),
                    (24.45, 27.25, "ТЕЙК —", "ХАЙ СЛЕВА", self.G),
                    (27.5, 30.2, "ТЕЙК", "ВЗЯТ", self.G)]
        self.T_TP = 27.4; self.T_POS = 22.4; self.T_SW = (8.4, 9.7)
        self.cam = None; self.last_t = -1; self.glow = (self.G, 0.0); self.last_done = None
        self.bg = self._bg()
        rr = S['R']; self.badge = f"+{rr:.2f}R".replace(".", ",")

    def _bg(self):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cx = cairo.Context(s)
        cx.set_source_rgb(*rgb('#0c1013')[:3]); cx.paint()
        g = cairo.RadialGradient(W / 2, H * 0.48, 200, W / 2, H * 0.48, 1250)
        g.add_color_stop_rgba(0, 0.075, 0.095, 0.105, 1); g.add_color_stop_rgba(1, 0.02, 0.025, 0.03, 1)
        cx.set_source(g); cx.paint()
        # watermark (logo ring + handle), very faint
        mx, my = (self.X0 + self.X1) / 2, (self.Y0 + self.Y1) / 2
        cx.set_line_width(14); cx.arc(mx, my - 60, 95, 0, 2 * math.pi); cx.set_source_rgba(1, 1, 1, 0.035); cx.stroke()
        text(cx, "D", mx, my - 60, 120, (1, 1, 1, 0.04), 'Oswald', True, .5, .5)
        text(cx, HANDLE.upper(), mx, my + 110, 46, (1, 1, 1, 0.035), 'Oswald', True, .5, .5)
        return s

    # ---- mapping
    def f(self, t): return kf(self.K, t, sm)[0]
    def X(self, i): return self.X0 + (i + 0.5 - self.cam[0]) / (self.cam[1] - self.cam[0]) * (self.X1 - self.X0)
    def Yp(self, p): return self.Y0 + (self.cam[3] - p) / (self.cam[3] - self.cam[2]) * (self.Y1 - self.Y0)

    def candle_at(self, i, f):
        if i < int(f): return self.B[i]
        if i == int(f): return forming(self.B[i], f - int(f))
        return None

    def update_cam(self, t, f):
        i0, i1 = kf(self.CAM, t)
        lo, hi = 1e18, -1e18
        for i in range(max(0, int(i0)), min(int(f) + 1, int(math.ceil(i1)) + 1, len(self.B))):
            c = self.candle_at(i, f)
            if c: lo, hi = min(lo, c['l']), max(hi, c['h'])
        S = self.S
        if t >= self.T_POS - 0.2: lo, hi = min(lo, S['sl']), max(hi, S['tp'])
        r = max(hi - lo, 1e-9); tgt = (i0, i1, lo - 0.50 * r, hi + 0.14 * r)
        if self.cam is None or t <= self.last_t or t - self.last_t > 0.5: self.cam = list(tgt)
        else:
            k = 1 - math.exp(-(t - self.last_t) / 0.22)
            self.cam = [tgt[0], tgt[1]] + [c + (g - c) * k for c, g in zip(self.cam[2:], tgt[2:])]
        self.last_t = t

    # ---- draw
    def __call__(self, cx, t):
        B, S = self.B, self.S; a, b, s, k, tt, e = (S[x] for x in 'abskte')
        f = self.f(t); self.update_cam(t, f)
        done = int(f) - 1
        if self.last_done is not None and done != self.last_done and done >= 0:
            bb = B[done]; self.glow = (self.G if bb['c'] >= bb['o'] else self.R, 1.0, t)
        self.last_done = done
        cx.set_source_surface(self.bg, 0, 0); cx.paint()
        # edge glows (colour of the candle that just closed)
        if len(self.glow) == 3:
            col, lv, t0 = self.glow; lv = 0.25 + 0.75 * math.exp(-(t - t0) / 0.7)
            for side in (0, W):
                cx.save(); cx.translate(side, H * 0.52); cx.scale(170, 760)
                g = cairo.RadialGradient(0, 0, 0, 0, 0, 1); g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.30 * lv)
                g.add_color_stop_rgba(1, col[0], col[1], col[2], 0); cx.set_source(g); cx.paint(); cx.restore()
        # grid + axis
        p0, p1 = self.cam[2], self.cam[3]; st = nice_step(p1 - p0, 14)
        font(cx, 'Fira Sans', 24); v = math.ceil(p0 / st) * st
        while v < p1:
            y = self.Yp(v)
            if self.Y0 < y < self.Y1:
                cx.rectangle(self.X0, y, self.X1 - self.X0, 1); cx.set_source_rgba(1, 1, 1, 0.035); cx.fill()
                text(cx, fmt(v, 0 if st >= 1 else 1), 1050, y, 23, (0.45, 0.5, 0.55, 0.9), 'Fira Sans', False, 1, .5)
            v += st
        cx.rectangle(940, self.Y0 - 30, 1, self.Y1 - self.Y0 + 60); cx.set_source_rgba(1, 1, 1, 0.05); cx.fill()
        # ticker pill
        pill(cx, f"BTCUSDT · {self.tf}", 70, 150, 26, rgb('#0f1a16'), self.WH, ax=0, px=18, py=11, r=16)
        # candles
        cx.save(); cx.rectangle(self.X0, self.Y0 - 40, self.X1 - self.X0, self.Y1 - self.Y0 + 80); cx.clip()
        sp = (self.X1 - self.X0) / (self.cam[1] - self.cam[0]); bw = max(2.0, sp * 0.62)
        for i in range(max(0, int(self.cam[0]) - 1), min(len(B), int(math.ceil(self.cam[1])) + 1)):
            c = self.candle_at(i, f)
            if not c: continue
            x = self.X(i); col = self.G if c['c'] >= c['o'] else self.R
            setc(cx, col); cx.rectangle(x - 1, self.Yp(c['h']), 2, max(1, self.Yp(c['l']) - self.Yp(c['h']))); cx.fill()
            yo, yc = self.Yp(c['o']), self.Yp(c['c']); cx.rectangle(x - bw / 2, min(yo, yc), bw, max(2, abs(yc - yo))); cx.fill()
        cx.restore()
        self.overlays(cx, t, f)
        # live price tag
        cur = self.candle_at(int(f), f) or B[int(f) - 1]; pc = cur['c']; y = self.Yp(pc); col = self.G if cur['c'] >= cur['o'] else self.R
        cx.set_dash([4, 6]); cx.set_line_width(1.5); setc(cx, col, 0.55); cx.move_to(self.X0, y); cx.line_to(940, y); cx.stroke(); cx.set_dash([])
        pill(cx, fmt(pc, 1), 1060, y, 23, col, rgb('#06110b') if col == self.G else self.WH, ax=1, px=10, py=9, r=6)
        self.captions(cx, t)
        self.rewind(cx, t)
        if t > 27.6:
            al = clamp((t - 27.6) / 0.4)
            text(cx, f"реальные свечи BTCUSDT · {self.tf.lower()} · {self.date}", W / 2, 1840, 26, (0.6, 0.65, 0.7, al * 0.9), 'Fira Sans', False, .5, .5)

    def overlays(self, cx, t, f):
        B, S = self.B, self.S; a, b, s, k, tt, e = (S[x] for x in 'abskte')
        eq, lo, hi, H_ = S['eq'], S['lo'], S['hi'], B[self.hbar]['h']
        # 1 equal lows: dashed orange line + plate (hook shows it too)
        for tin, tout in ((0.2, 2.55), (5.2, 14.3)):
            sc, al = vis(t, tin, tout)
            if al > 0:
                xa, xb = self.X(a) - 10, self.X(b) + 40; xg = lerp(xa, xb, sm((t - tin) / 0.35)); y = self.Yp(eq)
                cx.set_dash([8, 7]); cx.set_line_width(2.5); setc(cx, self.O, al); cx.move_to(xa, y); cx.line_to(xg, y); cx.stroke(); cx.set_dash([])
                pill(cx, "РАВНЫЕ ЛОИ", xb + 8, y, 22, self.O, rgb('#1a1206'), ax=0, sc=sc, al=al)
        # 2 cloud of stop plates under the lows; they get eaten when the sweep wick passes
        rnd = random.Random(7); n = 12
        for j in range(n):
            u = (j + 0.5) / n; ox = lerp(self.X(a) + 10, self.X(b) - 10, u) + rnd.uniform(-8, 8); oy = 42 + (j % 2) * 34 + rnd.uniform(-4, 4)
            tin = 5.75 + j * 0.08; tout = self.T_SW[0] + 0.55 + j * 0.035
            sc, al = vis(t, tin, tout, fin=0.22, fout=0.14)
            if t > tout: sc *= 1 - clamp((t - tout) / 0.14)
            pill(cx, "SL", ox, self.Yp(eq) + oy, 17, self.R, self.WH, sc=sc, al=al, px=7, py=6, r=5)
        # 3 sweep plate + "MM bought"
        for tin, tout in ((0.35, 2.55), (9.7, None)):
            sc, al = vis(t, tin, tout)
            pill(cx, "ВЫНОС", self.X(s), self.Yp(lo) + 30, 24, self.O, rgb('#1a1206'), ay=0, sc=sc, al=al, arrow='up')
        sc, al = vis(t, 11.6, 14.3)
        pill(cx, "ММ НАБРАЛ", self.X(s) + 22, self.Yp(lo) - 4, 22, self.G, rgb('#06140c'), ax=0, ay=1, sc=sc, al=al)
        # 4 break of structure
        sc, al = vis(t, 14.45)
        if al > 0:
            y = self.Yp(H_); x0, x1 = self.X(self.hbar), self.X(k) + 6; xg = lerp(x0, x1, sm((t - 14.45) / 0.3))
            cx.set_line_width(2.5); setc(cx, self.WH, al * 0.9); cx.move_to(x0, y); cx.line_to(xg, y); cx.stroke()
            pill(cx, "СЛОМ", (x0 + x1) / 2, y - 12, 22, self.WH, rgb('#0c1013'), ay=1, sc=sc, al=al, arrow='down')
        # 5 fibonacci dragged by the cursor, then only 0.5 stays
        lv = [0, .236, .382, .5, .618, .786, 1]
        xs, ys = self.X(s), self.Yp(lo); xh, yh = self.X(self.hibar), self.Yp(hi)
        if 17.35 <= t < self.T_POS + 0.3:
            u = eio((t - 17.4) / 1.2); top = lerp(lo, hi, u); xr = lerp(xs, xh, u) + 70
            fa = 1 - clamp((t - self.T_POS) / 0.3)
            for r in lv:
                p = top - (top - lo) * r; y = self.Yp(p)
                keep = r == .5; a_ = fa * (1.0 if keep else 1 - clamp((t - 19.2) / 0.35)) * clamp((t - 17.4) / 0.1)
                if a_ <= 0: continue
                xe = xr if not keep else lerp(xr, self.X(tt) + 120, sm((t - 19.2) / 0.4))
                cx.set_line_width(4 if keep and t > 19.2 else 1.5); setc(cx, self.Y, a_ * (1 if keep else 0.75))
                cx.move_to(xs, y); cx.line_to(xe, y); cx.stroke()
                if t < 19.6: text(cx, f"{r:g}", xe + 6, y, 18, self.Y, 'Fira Sans', True, 0, .5, a_ * 0.9)
            sc, al = vis(t, 19.25); al *= fa
            pill(cx, f"50% · {fmt(lo + (hi - lo) * 0.5)}", self.X(tt) + 126, self.Yp((lo + hi) / 2), 24, self.Y, rgb('#151000'), ax=0, sc=sc, al=al)
        # 6 position tool
        if t >= self.T_POS:
            g = eob((t - self.T_POS) / 0.35); al = clamp((t - self.T_POS) / 0.12)
            xa, xb = self.X(tt) - 4, min(self.X1 - 4, self.X(e + 3)); ye, ys_, yt = self.Yp(S['entry']), self.Yp(S['sl']), self.Yp(S['tp'])
            hit = t >= self.T_TP; pulse = (0.5 + 0.5 * math.sin((t - self.T_TP) * 7)) if hit else 0
            setc(cx, self.R, 0.22 * al); cx.rectangle(xa, ye, xb - xa, (ys_ - ye) * g); cx.fill()
            setc(cx, self.G, (0.18 + (0.22 + 0.1 * pulse) * hit) * al); cx.rectangle(xa, ye, xb - xa, (yt - ye) * g); cx.fill()
            if hit:
                for kk in range(5, 0, -1):
                    rrect(cx, xa - kk * 5, yt - kk * 5, xb - xa + kk * 10, ye - yt + kk * 10, kk * 5); setc(cx, self.G, 0.05 * (0.6 + 0.4 * pulse)); cx.fill()
            cx.set_line_width(3); setc(cx, self.BL, al); cx.move_to(xa, ye); cx.line_to(xb, ye); cx.stroke()
            sc, al2 = vis(t, self.T_POS + 0.15)
            pill(cx, f"ВХОД {fmt(S['entry'])}", xb, ye, 20, self.BL, self.WH, ax=1, ay=1.15, sc=sc, al=al2)
            sc, al2 = vis(t, self.T_POS + 0.3)
            pill(cx, f"СТОП {fmt(S['sl'])}", xb, ys_, 20, self.R, self.WH, ax=1, ay=-0.15, sc=sc, al=al2)
            sc, al2 = vis(t, self.T_POS + 0.45)
            pill(cx, f"ТЕЙК {fmt(S['tp'])}", xb, yt, 20, self.G, rgb('#06140c'), ax=1, ay=-0.15, sc=sc, al=al2)
            if hit:
                bx, by = (xa + xb) / 2 - 30, (yt + ye) / 2; sc, al3 = vis(t, self.T_TP + 0.05, fin=0.35)
                pill(cx, self.badge, bx, by, 46, self.G, rgb('#04130a'), sc=sc, al=al3, glow=self.G, px=22, py=16)
                for ring in range(3):  # sparkle arcs
                    for d in range(6):
                        td = self.T_TP + 0.15 + ring * 0.12 + d * 0.05; aa = clamp((t - td) / 0.1) * (1 - clamp((t - td - 0.9) / 0.5))
                        if aa <= 0: continue
                        ang = -2.3 + ring * 1.9 + d * 0.22 + (t - self.T_TP) * 0.4; rr_ = 130 + ring * 22 + (t - td) * 30
                        cx.arc(bx + math.cos(ang) * rr_, by + math.sin(ang) * rr_ * 0.8, 4.5, 0, 2 * math.pi); setc(cx, self.G, aa); cx.fill()
        # 7 cursor (fib drag and position click)
        cur = None
        if 16.9 <= t < 19.0:
            if t < 17.4: u = eio((t - 16.9) / 0.5); cur = (lerp(xs + 160, xs, u), lerp(ys + 120, ys, u))
            else: u = eio((t - 17.4) / 1.2); cur = (lerp(xs, xh + 70, u), lerp(ys, yh, u))
        elif 21.6 <= t < 23.2:
            u = eio((t - 21.6) / 0.7); cur = (lerp(xh + 120, self.X(tt), u), lerp(yh + 80, self.Yp(S['entry']), u))
        if cur:
            x, y = cur; cx.save(); cx.translate(x, y); cx.scale(1.25, 1.25)
            pts = [(0, 0), (0, 30), (8, 23), (14, 36), (19, 34), (13, 21), (23, 21)]
            cx.move_to(*pts[0]); [cx.line_to(*p) for p in pts[1:]]; cx.close_path()
            cx.set_source_rgb(1, 1, 1); cx.fill_preserve(); cx.set_line_width(1.6); cx.set_source_rgb(0, 0, 0); cx.stroke(); cx.restore()

    def captions(self, cx, t):
        for (t0, t1, l1, l2, c2) in self.CAP:
            if not (t0 <= t <= t1 + 0.25): continue
            out = 1 - clamp((t - t1) / 0.22); words = [(w, 0) for w in l1.split()] + [(w, 1) for w in l2.split()]
            size = 92; font(cx, 'Oswald', size, True)
            lines = [[w for w, ln in words if ln == 0], [w for w, ln in words if ln == 1]]
            yb = [1555, 1665]; idx = 0
            for li, ws in enumerate(lines):
                sp = cx.text_extents(" ")[4]; widths = [cx.text_extents(w)[4] for w in ws]; tot = sum(widths) + sp * (len(ws) - 1)
                x = W / 2 - tot / 2
                for w, wd in zip(ws, widths):
                    tw = t0 + idx * 0.16; idx += 1
                    if t >= tw:
                        u = clamp((t - tw) / 0.18); sc = lerp(1.25, 1.0, eob(u)); al = u * out
                        cx.save(); cx.translate(x + wd / 2, yb[li]); cx.scale(sc, sc)
                        cx.move_to(-wd / 2, size * 0.36); cx.text_path(w)
                        cx.set_line_width(10); cx.set_line_join(cairo.LINE_JOIN_ROUND); cx.set_source_rgba(0, 0, 0, 0.55 * al); cx.stroke_preserve()
                        col = self.WH if li == 0 else c2; setc(cx, col, al); cx.fill(); cx.restore()
                    x += wd + sp

    def rewind(self, cx, t):
        if 2.55 <= t <= 3.25:
            al = math.sin(clamp((t - 2.55) / 0.7) * math.pi); cx.save(); cx.translate(W / 2, 760)
            for dx in (-38, 18):
                cx.move_to(dx + 40, -42); cx.line_to(dx, 0); cx.line_to(dx + 40, 42); cx.close_path()
            cx.set_source_rgba(1, 1, 1, 0.85 * al); cx.fill(); cx.restore()

    sfx = [(0.0, "sfx/whoosh_1.mp3", 0.35), (2.6, "sfx/swipe_2.mp3", 0.45), (5.2, "sfx/pop_1.mp3", 0.35),
           (5.75, "sfx/glass_tap_1.mp3", 0.18), (6.2, "sfx/glass_tap_2.mp3", 0.18), (6.55, "sfx/glass_tap_3.mp3", 0.18),
           (8.9, "sfx/down_drop_1.mp3", 0.30), (9.7, "sfx/pop_2.mp3", 0.4), (11.6, "sfx/coins_1.mp3", 0.3),
           (14.45, "sfx/impact_1.mp3", 0.3), (17.4, "sfx/swipe_1.mp3", 0.3), (19.25, "sfx/pop_3.mp3", 0.35),
           (22.4, "sfx/stamp_1.mp3", 0.3), (25.0, "sfx/whoosh_2.mp3", 0.25), (27.4, "sfx/ding_1.mp3", 0.45),
           (27.45, "sfx/cash_1.mp3", 0.3)]


# ================================================================ LIGHT «Биржа»
class Light:
    G, R, INK, GR, LG = rgb('#20b26c'), rgb('#ef454a'), rgb('#121212'), rgb('#8a8f98'), rgb('#eef0f3')
    X0, X1, Y0, Y1 = 22, 905, 330, 1190
    VY0, VY1 = 1245, 1395

    def __init__(self, B, caption=("Биток за 1000 дней.", "Ты бы выдержал?"), win=90, run=17.5, zoom=2.0, hold=1.6):
        self.B, self.cap, self.win, self.run, self.zoom = B, caption, win, run, zoom
        self.dur = run + zoom + hold; self.cam = None; self.last_t = -1; self.ratio = 0.5
        self.low_i = min(range(len(B)), key=lambda i: B[i]['l'])

    def f(self, t):
        n = len(self.B); u = clamp(t / self.run); u = u * u * (3 - 2 * u) * 0.25 + u * 0.75
        return lerp(self.win, n - 0.001, u)

    def window(self, t, f):
        z = eio((t - self.run) / self.zoom)
        return lerp(f - self.win, 0, z), lerp(f, len(self.B), z)

    def X(self, i): return self.X0 + (i + 0.5 - self.cam[0]) / (self.cam[1] - self.cam[0]) * (self.X1 - self.X0)
    def Yp(self, p): return self.Y0 + (self.cam[3] - p) / (self.cam[3] - self.cam[2]) * (self.Y1 - self.Y0)

    def cand(self, i, f):
        if i < int(f): return self.B[i]
        if i == int(f): return forming(self.B[i], f - int(f))
        return None

    def __call__(self, cx, t):
        B = self.B; f = self.f(t); i0, i1 = self.window(t, f)
        idx = range(max(0, int(i0)), min(len(B), int(f) + 1))
        cs = [(i, self.cand(i, f)) for i in idx]; cs = [(i, c) for i, c in cs if c]
        lo = min(c['l'] for _, c in cs); hi = max(c['h'] for _, c in cs); r = hi - lo
        vmax = max(B[i]['v'] for i, _ in cs)
        tgt = [i0, i1, lo - 0.08 * r, hi + 0.10 * r, vmax]
        if self.cam is None or t <= self.last_t or t - self.last_t > 0.5: self.cam = tgt
        else:
            k = 1 - math.exp(-(t - self.last_t) / 0.12); self.cam = tgt[:2] + [c + (g - c) * k for c, g in zip(self.cam[2:], tgt[2:])]
        self.last_t = t
        cur = cs[-1][1]; prev = B[cs[-1][0] - 1] if cs[-1][0] > 0 else cur; p = cur['c']
        up = p >= prev['c']; col = self.G if up else self.R
        cx.set_source_rgb(1, 1, 1); cx.paint()
        # header
        text(cx, "←", 34, 58, 40, self.INK, 'DejaVu Sans', False, 0, .5)
        text(cx, "BTC/USDT", 96, 58, 34, self.INK, 'Fira Sans', True, 0, .5)
        text(cx, "▾", 262, 60, 24, self.GR, 'DejaVu Sans', False, 0, .5)
        cx.save(); cx.translate(990, 56); cx.move_to(0, -20)
        for k_ in range(1, 10): ang = -math.pi / 2 + k_ * math.pi / 5; rr = 20 if k_ % 2 == 0 else 8.5; cx.line_to(math.cos(ang) * rr, math.sin(ang) * rr)
        cx.close_path(); setc(cx, rgb('#ff5a36')); cx.fill(); cx.restore()
        text(cx, fmt(p), 32, 140, 80, col, 'Fira Sans', True, 0, .5)
        ch = p - prev['c']; pct = ch / prev['c'] * 100
        text(cx, f"{'▲' if up else '▼'} {fmt(abs(ch), 2)} ({abs(pct):.2f}%) 24ч".replace(".", ","), 34, 205, 25, col, 'DejaVu Sans', False, 0, .5)
        stats = [("Макс 24ч", fmt(cur['h'])), ("Объём 24ч", f"{B[cs[-1][0]]['v'] / 1000:.2f}K BTC".replace(".", ",")),
                 ("Мин 24ч", fmt(cur['l'])), ("Оборот 24ч", f"${B[cs[-1][0]]['q'] / 1e9:.2f}B".replace(".", ","))]
        for j, (lab, val) in enumerate(stats):
            x = 640 + (j % 2) * 225; y = 112 + (j // 2) * 78
            text(cx, lab, x, y, 21, self.GR, 'Fira Sans', False, 0, .5); text(cx, val, x, y + 32, 23, self.INK, 'Fira Sans', True, 0, .5)
        tabs = ["15м", "1ч", "4ч", "1Д", "1Н", "1М", "Ещё"]; x = 34
        for tb in tabs:
            act = tb == "1Д"; w_, _ = text(cx, tb, x, 278, 25, self.INK if act else self.GR, 'Fira Sans', act, 0, .5)
            if act: cx.rectangle(x, 300, w_, 4); setc(cx, self.INK); cx.fill()
            x += w_ + 46
        text(cx, "▾", x - 40, 280, 22, self.GR, 'DejaVu Sans', False, 0, .5)
        cx.rectangle(0, 318, W, 1.5); setc(cx, self.LG); cx.fill()
        # chart
        text(cx, "dima_trader", (self.X0 + self.X1) / 2, (self.Y0 + self.Y1) / 2, 110, (0, 0, 0, 0.035), 'Oswald', True, .5, .5)
        for j in range(6):
            y = self.Y0 + 40 + j * (self.Y1 - self.Y0 - 80) / 5; pv = self.cam[3] - (y - self.Y0) / (self.Y1 - self.Y0) * (self.cam[3] - self.cam[2])
            text(cx, fmt(pv), 1058, y, 21, self.GR, 'Fira Sans', False, 1, .5)
        sp = (self.X1 - self.X0) / (self.cam[1] - self.cam[0]); bw = max(1.0, sp * 0.66); lw = 1.0 if sp > 3 else 0.8
        cx.save(); cx.rectangle(self.X0, self.Y0 - 10, self.X1 - self.X0 + 6, self.VY1 - self.Y0 + 20); cx.clip()
        for i, c in cs:
            x = self.X(i); cc = self.G if c['c'] >= c['o'] else self.R; setc(cx, cc)
            cx.rectangle(x - lw / 2, self.Yp(c['h']), lw, max(1, self.Yp(c['l']) - self.Yp(c['h']))); cx.fill()
            yo, yc = self.Yp(c['o']), self.Yp(c['c']); cx.rectangle(x - bw / 2, min(yo, yc), bw, max(1.2, abs(yc - yo))); cx.fill()
            vh = B[i]['v'] / max(1, self.cam[4]) * (self.VY1 - self.VY0 - 10) * (c is B[i] and 1 or clamp(f - int(f)))
            setc(cx, cc, 0.85); cx.rectangle(x - bw / 2, self.VY1 - vh, bw, vh); cx.fill()
        cx.restore()
        # window max / min labels
        hi_i, hi_c = max(cs, key=lambda q: q[1]['h']); lo_i, lo_c = min(cs, key=lambda q: q[1]['l'])
        for i, pr, dy in ((hi_i, hi_c['h'], -1), (lo_i, lo_c['l'], 1)):
            x, y = self.X(i), self.Yp(pr) + dy * 4; left = x > (self.X0 + self.X1) / 2
            cx.set_line_width(1.2); setc(cx, self.GR); cx.move_to(x, y); cx.line_to(x + (-26 if left else 26), y); cx.stroke()
            text(cx, fmt(pr, 2).replace(".", ","), x + (-32 if left else 32), y, 20, self.GR, 'Fira Sans', False, 1 if left else 0, .5)
        # "B" at the real cycle low when it is on screen
        if cs[0][0] <= self.low_i <= cs[-1][0]:
            x, y = self.X(self.low_i), self.Yp(B[self.low_i]['l']) + 36; rrect(cx, x - 15, y - 15, 30, 30, 6); setc(cx, self.G); cx.fill()
            text(cx, "B", x, y, 20, (1, 1, 1, 1), 'Fira Sans', True, .5, .5)
        # last price box
        y = clamp(self.Yp(p), self.Y0, self.Y1); cx.set_dash([3, 5]); cx.set_line_width(1); setc(cx, self.GR, 0.6)
        cx.move_to(self.X0, y); cx.line_to(self.X1 + 10, y); cx.stroke(); cx.set_dash([])
        font(cx, 'Fira Sans', 21, False); tw = cx.text_extents(fmt(p))[4]
        rrect(cx, 1064 - tw - 16, y - 17, tw + 16, 34, 6); cx.set_source_rgb(1, 1, 1); cx.fill_preserve(); setc(cx, self.INK); cx.set_line_width(1.5); cx.stroke()
        text(cx, fmt(p), 1056, y, 21, self.INK, 'Fira Sans', False, 1, .5)
        # caption box (static, like the reference)
        font(cx, 'Fira Sans', 34, True); ws = [cx.text_extents(s)[4] for s in self.cap]; bw_ = max(ws) + 44
        rrect(cx, W / 2 - bw_ / 2 - 50, 1010, bw_, 104, 14); cx.set_source_rgba(0.05, 0.05, 0.05, 0.95); cx.fill()
        for j, s in enumerate(self.cap): text(cx, s, W / 2 - 50, 1040 + j * 44, 34, (1, 1, 1, 1), 'Fira Sans', True, .5, .5)
        # volume label
        text(cx, f"VOL: {B[cs[-1][0]]['v'] / 1000:.2f}K".replace(".", ","), 26, 1228, 20, self.GR, 'Fira Sans', False, 0, .5)
        # indicator tabs, order book / trades, buy/sell ratio from taker-buy volume
        x = 26
        for tb in ["MA", "EMA", "BOLL", "VOL", "MACD", "KDJ", "RSI", "WR"]:
            w_, _ = text(cx, tb, x, 1440, 23, self.INK if tb == "VOL" else self.GR, 'Fira Sans', tb == "VOL", 0, .5); x += w_ + 52
        cx.rectangle(0, 1475, W, 1.5); setc(cx, self.LG); cx.fill()
        text(cx, "Стакан", 30, 1530, 27, self.GR, 'Fira Sans', False, 0, .5)
        w_, _ = text(cx, "Сделки", 190, 1530, 27, self.INK, 'Fira Sans', True, 0, .5); cx.rectangle(190, 1556, w_, 4); setc(cx, self.INK); cx.fill()
        bc = B[cs[-1][0]]; rt = bc['tb'] / max(1e-9, bc['v']); self.ratio += (rt - self.ratio) * 0.25
        text(cx, f"{self.ratio * 100:.2f}%".replace(".", ","), 30, 1620, 22, self.G, 'Fira Sans', True, 0, .5)
        text(cx, f"{(1 - self.ratio) * 100:.2f}%".replace(".", ","), 1050, 1620, 22, self.R, 'Fira Sans', True, 1, .5)
        xa, xb = 140, 940; xm = lerp(xa, xb, self.ratio)
        rrect(cx, xa, 1614, xm - xa - 4, 12, 6); setc(cx, self.G); cx.fill(); rrect(cx, xm + 4, 1614, xb - xm - 4, 12, 6); setc(cx, self.R); cx.fill()
        text(cx, "Покупка", 30, 1665, 21, self.GR, 'Fira Sans', False, 0, .5); text(cx, "Продажа", 1050, 1665, 21, self.GR, 'Fira Sans', False, 1, .5)
        text(cx, HANDLE, W / 2, 1790, 30, self.INK, 'Fira Sans', True, .5, .5, 0.8)
        text(cx, "реальные дневные свечи BTCUSDT", W / 2, 1838, 22, self.GR, 'Fira Sans', False, .5, .5)

    sfx = [(0.0, "sfx/whoosh_1.mp3", 0.3), (15.0, "sfx/riser_1.mp3", 0.22), (17.5, "sfx/impact_2.mp3", 0.3),
           (17.55, "sfx/camera_zoom_1.mp3", 0.3)]


def main():
    sys.path.insert(0, HERE); import find_setup as FS
    style, out = sys.argv[1], sys.argv[2]; seed = random.randrange(10 ** 6)
    if style == "dark":
        iv = os.environ.get("TF", "5m"); B = fetch("BTCUSDT", iv, 4000)
        cands = FS.find(B); S = cands[int(os.environ.get("PICK", "-1"))]
        import datetime as dt
        d = (dt.datetime.utcfromtimestamp(B[S['s']]['t'] / 1000) + dt.timedelta(hours=7)).strftime('%d.%m.%Y')
        D = Dark(B, S, {"5m": "5М", "15m": "15М", "1h": "1Ч"}[iv], d)
        if "--still" in sys.argv:
            for tt in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
                still(D, tt, f"{out}_{tt:05.1f}.png", frames=12)
            return
        render(D, 30.0, out, (seed, D.sfx))
    else:
        B = fetch("BTCUSDT", "1d", 1000); L = Light(B)
        if "--still" in sys.argv:
            for tt in [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]:
                still(L, tt, f"{out}_{tt:05.1f}.png", frames=8)
            return
        render(L, L.dur, out, (seed, L.sfx))
    print("music seed", seed)

if __name__ == "__main__":
    main()
