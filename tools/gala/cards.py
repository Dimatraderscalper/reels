"""Гала, шаг 2: содержимое стеклянных окон (прозрачные PNG).

    python3 cards.py spec.json WORK

Стекло (размытие того, что за окном) и свечение краёв делает compose.py, здесь только текст, цифры, график.
Типы карточек: coin, market, news, question, text, tag (поля см. README.md).
Цифры coin/market — живые с Binance (data-api.binance.vision) в момент сборки.
"""
import json, os, sys, urllib.request
from playwright.sync_api import sync_playwright

spec = json.load(open(sys.argv[1]))
work = sys.argv[2]
os.makedirs(f"{work}/cards", exist_ok=True)
SC = 1.5  # PNG рисуются в 1,5x, compose уменьшает

NAMES = {"BTCUSDT": ("Bitcoin", "BTC", "#F7931A", "₿", "Биток"), "ETHUSDT": ("Ethereum", "ETH", "#627EEA", "Ξ", "Эфир"),
         "SOLUSDT": ("Solana", "SOL", "#9945FF", "S", "Солана"), "BNBUSDT": ("BNB", "BNB", "#F3BA2F", "B", "BNB"),
         "XRPUSDT": ("XRP", "XRP", "#3d4752", "X", "XRP"), "DOGEUSDT": ("Dogecoin", "DOGE", "#C2A633", "Ð", "Доге"),
         "TONUSDT": ("Toncoin", "TON", "#0098EA", "T", "Тон"), "PEPEUSDT": ("Pepe", "PEPE", "#3d9a3d", "P", "Пепе")}
_cache = {}

def binance(sym):
    if sym not in _cache:
        base = "https://data-api.binance.vision/api/v3"
        t = json.load(urllib.request.urlopen(f"{base}/ticker/24hr?symbol={sym}", timeout=20))
        k = json.load(urllib.request.urlopen(f"{base}/klines?symbol={sym}&interval=30m&limit=48", timeout=20))
        _cache[sym] = {"last": float(t["lastPrice"]), "pct": float(t["priceChangePercent"]), "hi": float(t["highPrice"]),
                       "lo": float(t["lowPrice"]), "closes": [float(x[4]) for x in k]}
    return _cache[sym]

def nf(v, d): return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")
def dec(v): return 0 if v >= 1000 else 2 if v >= 10 else 4
def pct(p): return ("−" if p < 0 else "+") + nf(abs(p), 1) + "%"
def col(p): return ("#ff6157", "rgba(255,80,70,.28)", "#ffb3ad") if p < 0 else ("#3ee08f", "rgba(40,200,120,.28)", "#b5f5d4")

def spark(cl, up, W=440, H=150):
    mn, mx = min(cl), max(cl)
    pts = [(8 + i * (W - 22) / (len(cl) - 1), 10 + (H - 20) * (1 - (v - mn) / ((mx - mn) or 1))) for i, v in enumerate(cl)]
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts); lx, ly = pts[-1]
    c = "#3ee08f" if up else "#ff7a70"
    return (f'<svg width="{W}" height="{H}"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{c}" stop-opacity=".45"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></linearGradient></defs>'
            f'<polygon points="0,{H} {p} {W},{H}" fill="url(#g)"/><polyline points="{p}" fill="none" stroke="{c}" stroke-width="4.5" '
            f'stroke-linejoin="round" stroke-linecap="round"/><circle cx="{lx}" cy="{ly}" r="9" fill="#fff"/><circle cx="{lx}" cy="{ly}" r="5" fill="{c}"/></svg>')

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{background:transparent;font-family:'Inter',sans-serif;color:#fff;-webkit-font-smoothing:antialiased}
.p{position:absolute;left:0;top:0;border-radius:48px;padding:34px 38px;border:2.5px solid rgba(255,255,255,.85);box-shadow:inset 0 0 0 1px rgba(255,255,255,.15);overflow:hidden}
.ts{text-shadow:0 2px 12px rgba(0,0,0,.4)}
.top{display:flex;align-items:center;gap:18px}
.b{width:70px;height:70px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:36px;color:#fff;box-shadow:0 0 24px rgba(255,255,255,.35);flex:none}
.n{font-size:34px;font-weight:700}
.n small{display:block;font-size:24px;font-weight:500;color:rgba(255,255,255,.78)}
.h{margin-left:auto;font-size:24px;font-weight:700;background:rgba(255,255,255,.18);padding:8px 16px;border-radius:14px;white-space:nowrap}
.mid{display:flex;align-items:flex-end;margin-top:18px}
.hl{font-size:30px;font-weight:600;color:rgba(255,255,255,.92)}
.big{position:relative;display:inline-block;font-size:104px;font-weight:800;letter-spacing:-3px;line-height:1.02}
.mk{position:absolute;left:-4px;right:-4px;bottom:10px;height:24px;background:#FFCC00;border-radius:6px;z-index:-1;opacity:.9}
.pr{margin-left:auto;text-align:right;font-size:50px;font-weight:700;letter-spacing:-1px}
.pr small{display:block;font-size:22px;font-weight:600;color:rgba(255,255,255,.75);letter-spacing:0}
.row2{display:flex;gap:22px;margin-top:10px;align-items:flex-end}
.st{display:flex;flex-direction:column;gap:12px;flex:1}
.st div{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.25);border-radius:18px;padding:10px 16px;font-size:20px;color:rgba(255,255,255,.78);font-weight:600}
.st b{display:block;font-size:28px;color:#fff}
.bar{display:flex;align-items:center;gap:12px;margin:-6px -4px 10px}
.dot{width:20px;height:20px;border-radius:50%}
.t{margin-left:14px;font-size:32px;font-weight:700}
.s{margin-left:auto;font-size:24px;color:rgba(255,255,255,.75);font-weight:600}
.r{display:flex;align-items:center;padding:12px 14px;border-radius:22px;margin-top:4px}
.r .b{width:54px;height:54px;font-size:28px;box-shadow:none}
.r .nm{margin-left:18px;font-size:30px;font-weight:700}
.r .pp{margin-left:auto;font-size:30px;font-weight:600;margin-right:16px}
.pc{font-weight:800;font-size:26px;padding:6px 14px;border-radius:12px}
.r.hi{background:rgba(255,204,0,.30)}
.src{display:inline-flex;align-items:center;gap:10px;font-size:24px;font-weight:700;background:rgba(255,255,255,.18);padding:8px 16px;border-radius:14px}
.src i{width:14px;height:14px;border-radius:50%;background:#FFCC00;display:inline-block}
.nt{margin-top:22px;font-size:50px;font-weight:800;line-height:1.08;letter-spacing:-1px}
.nx{margin-top:18px;font-size:30px;font-weight:500;line-height:1.3;color:rgba(255,255,255,.92)}
.nb{margin-top:14px}
.hlt{background:linear-gradient(transparent 60%,rgba(255,204,0,.95) 60%)}
.fin{display:flex;flex-direction:column;justify-content:center;padding:44px 50px}
.fin .q{font-size:58px;font-weight:800;line-height:1.08;letter-spacing:-1px}
.fin .a{margin-top:26px;font-size:34px;font-weight:600;color:rgba(255,255,255,.92)}
.fin .tg{margin-top:28px;font-size:26px;font-weight:700;color:rgba(255,255,255,.75)}
.tx .tt{font-size:44px;font-weight:800;line-height:1.1}
.tx ul{margin-top:18px;list-style:none}
.tx li{font-size:32px;font-weight:600;line-height:1.3;margin-top:12px;padding-left:34px;position:relative}
.tx li:before{content:'';position:absolute;left:4px;top:15px;width:14px;height:14px;border-radius:50%;background:#FFCC00}
.tag{position:absolute;left:0;top:0;height:64px;padding:0 26px 0 14px;border-radius:999px;display:flex;align-items:center;gap:12px;font-size:28px;font-weight:700;border:2px solid rgba(255,255,255,.8);white-space:nowrap}
.v{width:36px;height:36px;border-radius:50%;background:#2f8cff;font-size:22px;display:flex;align-items:center;justify-content:center}
"""

def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;")

def hl_text(s, hl):
    s = esc(s)
    return s.replace(esc(hl), f'<span class="hlt">{esc(hl)}</span>', 1) if hl else s

def coin(c, w, h, marker):
    sym = c["symbol"].upper(); d = binance(sym)
    nm, tk, cc, g, ru = NAMES.get(sym, (sym.replace("USDT", ""), sym.replace("USDT", ""), "#555", sym[0], sym.replace("USDT", "")))
    big, _, _ = col(d["pct"])
    mk = '<span class="mk"></span>' if marker else ""
    head = esc(c.get("title", f"{ru} за сутки"))
    return (f'<div class="p" style="width:{w}px;height:{h}px"><div class="top"><div class="b" style="background:{cc}">{g}</div>'
            f'<div class="n ts">{nm}<small>{tk}/USDT · Binance</small></div><div class="h">24ч</div></div>'
            f'<div class="mid"><div><div class="hl ts">{head}</div><div class="big" style="color:{big};text-shadow:0 0 30px {big}66">{mk}{pct(d["pct"])}</div></div>'
            f'<div class="pr ts"><small>цена</small>${nf(d["last"], dec(d["last"]))}</div></div>'
            f'<div class="row2">{spark(d["closes"], d["pct"] >= 0)}<div class="st"><div>Макс<b>{nf(d["hi"], dec(d["hi"]))}</b></div>'
            f'<div>Мин<b>{nf(d["lo"], dec(d["lo"]))}</b></div></div></div></div>')

def market(c, w, h, hi):
    syms = c.get("symbols", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"])
    rows = ""
    for i, s in enumerate(syms):
        d = binance(s); nm, tk, cc, g, ru = NAMES.get(s, (s, s, "#555", s[0], s))
        _, bg, fg = col(d["pct"])
        rows += (f'<div class="r{" hi" if (hi and i == c.get("highlight", 0)) else ""}"><div class="b" style="background:{cc}">{g}</div>'
                 f'<div class="nm ts">{nm}</div><div class="pp ts">${nf(d["last"], dec(d["last"]))}</div>'
                 f'<div class="pc" style="background:{bg};color:{fg}">{pct(d["pct"])}</div></div>')
    return (f'<div class="p" style="width:{w}px;height:{h}px"><div class="bar"><span class="dot" style="background:#ff5f57"></span>'
            f'<span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span>'
            f'<span class="t ts">{esc(c.get("title", "Рынок · 24 часа"))}</span><span class="s">Binance</span></div>{rows}</div>')

def news(c, w, h, marker):
    big = ""
    if c.get("big"):
        clr = c.get("big_color", "#FFCC00"); mk = '<span class="mk"></span>' if marker else ""
        big = f'<div class="nb"><span class="big" style="font-size:88px;color:{clr};text-shadow:0 0 30px {clr}66">{mk}{esc(c["big"])}</span></div>'
    return (f'<div class="p" style="width:{w}px;height:{h}px"><div class="top"><span class="src"><i></i>{esc(c.get("source", "Новости"))}</span>'
            f'<div class="h">{esc(c.get("date", ""))}</div></div><div class="nt ts">{hl_text(c["title"], c.get("highlight"))}</div>{big}'
            f'<div class="nx ts">{esc(c.get("text", ""))}</div></div>')

def question(c, w, h):
    return (f'<div class="p fin" style="width:{w}px;height:{h}px"><div class="q ts">{hl_text(c["text"], c.get("highlight"))}</div>'
            f'<div class="a ts">{esc(c.get("sub", "Пишите своё мнение в комментарии, увидимся"))}</div>'
            f'<div class="tg">@{esc(spec.get("handle", "dima_trader_scalper"))}</div></div>')

def text(c, w, h):
    li = "".join(f"<li class='ts'>{esc(x)}</li>" for x in c.get("lines", []))
    return f'<div class="p tx" style="width:{w}px;height:{h}px"><div class="tt ts">{hl_text(c["title"], c.get("highlight"))}</div><ul>{li}</ul></div>'

def tag(c):
    return f'<div class="tag"><span class="v">✓</span>{esc(c.get("handle", spec.get("handle", "dima_trader_scalper")))}</div>'

jobs = {}  # name -> html
manifest = {}
for win in spec["windows"]:
    w, h = win.get("size", [760, 560])
    lst = []
    for j, c in enumerate(win["cards"]):
        base = f'{win["id"]}_{j}'
        t = c["type"]
        ent = {"type": t, "at": c.get("at", win["from"]), "file": f"{base}.png"}
        if t == "coin":
            jobs[base] = coin(c, w, h, False); jobs[base + "m"] = coin(c, w, h, True); ent["file_m"] = f"{base}m.png"
        elif t == "market":
            jobs[base] = market(c, w, h, False)
            if c.get("tap") is not None:
                jobs[base + "m"] = market(c, w, h, True); ent["file_m"] = f"{base}m.png"; ent["tap"] = c["tap"]
        elif t == "news":
            jobs[base] = news(c, w, h, False)
            if c.get("big"):
                jobs[base + "m"] = news(c, w, h, True); ent["file_m"] = f"{base}m.png"
        elif t == "question":
            jobs[base] = question(c, w, h)
        elif t == "text":
            jobs[base] = text(c, w, h)
        elif t == "tag":
            jobs[base] = tag(c)
        else:
            raise SystemExit(f"неизвестный тип карточки: {t}")
        lst.append(ent)
    manifest[win["id"]] = lst

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": 1400, "height": 1400}, device_scale_factor=SC)
    for name, html in jobs.items():
        pg.set_content(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>")
        pg.locator(".p, .tag").first.screenshot(path=f"{work}/cards/{name}.png", omit_background=True)
    b.close()
json.dump({"scale": SC, "windows": manifest}, open(f"{work}/cards/manifest.json", "w"), ensure_ascii=False, indent=1)
print(f"cards: {len(jobs)} картинок")
