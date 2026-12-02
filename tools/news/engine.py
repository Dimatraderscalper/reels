"""Движок графики для новостного рилса Димы (@dima_trader_scalper).

Рисует прозрачный слой поверх b-roll: обложка-газета (видна с первого кадра),
штампы, карточки сцен (счётчик, сравнение столбиками, строки, крупная цифра,
заголовок), титры слово-в-слово под голос, концовка «ПОДПИСЫВАЙТЕСЬ».

Запуск:
  python3 engine.py spec.json words.json OUTDIR            -> OUTDIR/overlay.webm, dim.png, timing.json
  PREVIEW=1 python3 engine.py spec.json words.json OUTDIR  -> OUTDIR/sheet.jpg (контактный лист на тёмном фоне)

words.json — список {"w": слово, "s": начало, "e": конец} в секундах от начала голоса
(из ElevenLabs Scribe). Голос в итоговом ролике начинается в OFFSET=0.25 с.

Ключ «момента» (cue) в spec: "слово" | {"word": "слово", "n": 2, "end": true, "shift": -0.2} | {"t": 3.5}
Слово ищется по началу (без регистра и знаков): "мосбирж" найдёт «Мосбирже».
Пример spec — example_spec.json рядом.
"""
import json, os, sys, math, asyncio, shutil, subprocess, re, html as H

W, HGT, FPS = 1080, 1920, 30
OFFSET, TAIL = 0.25, 0.9

def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower())

def load(spec_p, words_p):
    spec = json.load(open(spec_p)); words = json.load(open(words_p))
    if isinstance(words, dict): words = words.get("words", [])
    out = []
    for w in words:
        t = (w.get("w") or w.get("text") or w.get("word") or "").strip()
        if not t or w.get("type") in ("spacing", "audio_event"): continue
        s = float(w.get("s", w.get("start", 0))); e = float(w.get("e", w.get("end", s)))
        out.append({"w": t, "s": s + OFFSET, "e": e + OFFSET})
    return spec, out

def make_cue(words):
    def cue(x, default=None):
        if x is None: return default
        if isinstance(x, (int, float)): return float(x)
        if isinstance(x, str): x = {"word": x}
        if "t" in x: return float(x["t"]) + x.get("shift", 0)
        k, want = 0, norm(x["word"])
        for w in words:
            if norm(w["w"]).startswith(want):
                k += 1
                if k == x.get("n", 1):
                    return round((w["e"] if x.get("end") else w["s"]) + x.get("shift", 0), 3)
        raise SystemExit(f"нет слова в голосе: {x}")
    return cue

ACC = {"red": "#e11d48", "green": "#16a34a", "yellow": "#ffd400", "blue": "#2563eb", "orange": "#f97316"}
def col(c, d="#e11d48"): return ACC.get(c, c) if c else d

def fmt_py(sc):
    d = sc.get("decimals", 0); x = f"{abs(sc['to']):,.{d}f}".replace(",", "§").replace(".", ",").replace("§", sc.get("thousands", " "))
    return ("-" if sc["to"] < 0 else "") + sc.get("prefix", "") + x + sc.get("suffix", "")

def build(spec, words):
    cue = make_cue(words)
    TOTAL = round(words[-1]["e"] + TAIL, 3)
    scenes = spec.get("scenes", [])
    end_at = cue(spec.get("end", {}).get("at"), None)
    if end_at is None:
        end_at = None
        for w in ("знаете", "подписыва"):
            try: end_at = cue(w); break
            except SystemExit: pass
        if end_at is None: end_at = TOTAL - 1.2
    starts = [cue(s["start"]) for s in scenes]
    bounds = starts + [end_at]
    cover = spec.get("cover", {})
    tear = (starts[0] if starts else end_at) - 0.35

    # ---- титры ----
    keys = [norm(k) for k in spec.get("keywords", [])]
    repl = {norm(k): v for k, v in spec.get("replace", {}).items()}
    hide = {norm(k) for k in spec.get("hide", ["э", "ээ", "эээ", "мм"])}
    sents, cur = [], []
    for w in words:
        if norm(w["w"]) in hide:
            if cur and re.search(r"[.!?…]$", w["w"]): sents.append(cur); cur = []
            continue
        cur.append(w)
        if re.search(r"[.!?…]$", w["w"]) or len(cur) >= 7 and re.search(r"[,;:]$", w["w"]): sents.append(cur); cur = []
    if cur: sents.append(cur)
    cap = []
    for i, s in enumerate(sents):
        s0 = s[0]["s"] - .05; s1 = sents[i + 1][0]["s"] - .05 if i + 1 < len(sents) else TOTAL + 1
        sp = []
        for w in s:
            n = norm(w["w"]); txt = w["w"]
            if n in repl: txt = repl[n] + re.sub(r"^[\w\-́]+", "", w["w"])
            k = any(n.startswith(kk) for kk in keys if kk)
            sp.append(f'<span class="w{" k" if k else ""}" data-s="{w["s"]:.3f}">{H.escape(txt)}</span> ')
        cap.append(f'<div class="sent" data-s0="{s0:.3f}" data-s1="{s1:.3f}">{"".join(sp)}</div>')

    # ---- сцены ----
    parts, js_sc = [], []
    for i, sc in enumerate(scenes):
        a, b = bounds[i], bounds[i + 1]
        acc = col(sc.get("accent"))
        sid = f"s{i}"; t = sc["type"]; ev = {"id": sid, "type": t, "a": a, "b": b}
        if t == "counter":
            c0, c1 = sc.get("count", [None, None]) if isinstance(sc.get("count"), list) else (sc.get("count"), None)
            ca = cue(c0, a + .2); cb = cue(c1, ca + 1.0)
            ev.update(ca=ca, cb=max(cb, ca + .5), v0=sc.get("from", 0), v1=sc["to"], dec=sc.get("decimals", 0),
                      pre=sc.get("prefix", ""), suf=sc.get("suffix", ""), th=sc.get("thousands", " "))
            parts.append(f'<div id="{sid}" class="abs card cnt"><div class="lab">{sc.get("label","")}</div>'
                         f'<div class="num" id="{sid}n" style="color:{acc}">{fmt_py(sc)}</div><div class="note">{sc.get("note","")}</div></div>')
        elif t == "bars":
            rows = []
            for j, it in enumerate(sc["items"]):
                rows.append(f'<div class="bar"><div class="nm">{it["name"]}</div><div class="tr"><div class="fl" id="{sid}b{j}" '
                            f'style="background:{col(it.get("color"), "#9ca3af" if j < len(sc["items"]) - 1 else acc)}">{it["label"]}</div></div></div>')
            mx = max(abs(it["value"]) for it in sc["items"]) or 1
            ev["bars"] = [{"w": 95 * abs(it["value"]) / mx, "t": cue(it.get("at"), a + .15 + .3 * j)} for j, it in enumerate(sc["items"])]
            parts.append(f'<div id="{sid}" class="abs card cmp"><div class="t">{sc.get("title","")}</div>{"".join(rows)}</div>')
        elif t == "rows":
            rr = []
            for j, r in enumerate(sc["rows"]):
                rr.append(f'<div class="row" id="{sid}r{j}"><span>{r["k"]}</span><span class="v" style="color:{col(r.get("color"), acc)}">{r["v"]}</span></div>')
            ev["rows"] = [cue(r.get("at"), a + .25 + .35 * j) for j, r in enumerate(sc["rows"])]
            parts.append(f'<div id="{sid}" class="abs card pan"><div class="t">{sc.get("title","")}</div>{"".join(rr)}</div>')
        elif t == "big":
            arrow = sc.get("arrow")
            parts.append(f'<div id="{sid}" class="abs card big"><div class="lab">{sc.get("label","")}</div><div class="p">{sc["value"]}</div>'
                         f'<div class="s" style="color:{acc}">{sc.get("sub","")}</div></div>')
            if arrow in ("down", "up"):
                rot = "" if arrow == "down" else "transform:rotate(180deg);"
                parts.append(f'<svg id="{sid}a" class="abs arrow" width="140" height="230" viewBox="0 0 140 230"><g style="transform-origin:70px 115px;{rot}">'
                             f'<path d="M70 0 L70 170" stroke="{acc}" stroke-width="26" stroke-linecap="round"/>'
                             f'<path d="M10 140 L70 220 L130 140" fill="none" stroke="{acc}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/></g></svg>')
                ev["arrow"] = arrow
        elif t == "chart":
            # График свечей: реальные данные (label: «BTC/USDT · 1H · Binance · дата») или СХЕМА (label: «схема»).
            # candles: [[o,h,l,c],...]; reveal: [cue,cue] — свечи появляются по очереди; levels: [{y,text,at,color}]; marks: [{i,text,at,color,dir}]
            cd = sc["candles"]; n = len(cd); CW, CH, PADL, PADT, PADB = 860, 720, 24, 70, 40
            lo = min(c[2] for c in cd + [[0, 0, min([l["y"] for l in sc.get("levels", [])] or [cd[0][2]]), 0]])
            hi = max(c[1] for c in cd + [[0, max([l["y"] for l in sc.get("levels", [])] or [cd[0][1]]), 0, 0]])
            pad = (hi - lo) * .08 or 1; lo -= pad; hi += pad
            Y = lambda v: PADT + (CH - PADT - PADB) * (hi - v) / (hi - lo)
            step = (CW - PADL * 2) / n; bw = max(4, step * .62)
            g = [f'<line x1="0" x2="{CW}" y1="{PADT + k * (CH - PADT - PADB) / 5:.0f}" y2="{PADT + k * (CH - PADT - PADB) / 5:.0f}" stroke="#ffffff14" stroke-width="2"/>' for k in range(6)]
            real = "схема" not in sc.get("label", "схема").lower()
            if real:  # шкала цен справа — только для реальных данных
                CW_PLOT = CW - 120
                for k in range(6):
                    yy = PADT + k * (CH - PADT - PADB) / 5; pv = hi - (hi - lo) * k / 5
                    txt = f"{pv:,.0f}".replace(",", " ") if pv >= 100 else f"{pv:.2f}"
                    g.append(f'<text x="{CW - 4}" y="{yy - 8:.0f}" text-anchor="end" font-size="26" font-weight="700" fill="#94a3b8">{txt}</text>')
                step = (CW_PLOT - PADL * 2) / n; bw = max(4, step * .62)
            cs_ = []
            for j, (o, h_, l_, c) in enumerate(cd):
                x = PADL + step * j + step / 2; up = c >= o; colr = "#22c55e" if up else "#ef4444"
                y1, y2 = Y(max(o, c)), Y(min(o, c))
                cs_.append(f'<g id="{sid}c{j}" style="opacity:0"><line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(h_):.1f}" y2="{Y(l_):.1f}" stroke="{colr}" stroke-width="3"/>'
                           f'<rect x="{x - bw / 2:.1f}" y="{y1:.1f}" width="{bw:.1f}" height="{max(3, y2 - y1):.1f}" fill="{colr}" rx="2"/></g>')
            lv, lv_ev = [], []
            for j, L in enumerate(sc.get("levels", [])):
                yy = Y(L["y"]); cc = col(L.get("color"), "#ffd400")
                lv.append(f'<g id="{sid}l{j}" style="opacity:0"><line id="{sid}ll{j}" x1="0" x2="{CW}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{cc}" stroke-width="5" stroke-dasharray="18 12"/>'
                          f'<text x="{CW - 16}" y="{yy - 14:.1f}" text-anchor="end" font-size="34" font-weight="900" fill="{cc}">{H.escape(L.get("text", ""))}</text></g>')
                lv_ev.append(cue(L.get("at"), a + .6 + .4 * j))
            mk, mk_ev = [], []
            for j, M in enumerate(sc.get("marks", [])):
                i_ = max(0, min(n - 1, int(M["i"]))); x = PADL + step * i_ + step / 2; o, h_, l_, c = cd[i_]; cc = col(M.get("color"), "#ffd400")
                down = M.get("dir", "down") == "down"  # стрелка сверху вниз к свече (над хаем) или снизу вверх (под лоу)
                ty = Y(h_) - 24 if down else Y(l_) + 24; ly = ty - 150 if down else ty + 150
                ly = max(PADT + 40, min(CH - 20, ly))
                ax = max(150, min(CW - 150, x))
                tip = (f'{x - 16:.1f},{ty - 22:.1f} {x + 16:.1f},{ty - 22:.1f} {x:.1f},{ty:.1f}' if down else f'{x - 16:.1f},{ty + 22:.1f} {x + 16:.1f},{ty + 22:.1f} {x:.1f},{ty:.1f}')
                mk.append(f'<g id="{sid}m{j}" style="opacity:0"><line x1="{x:.1f}" y1="{ly + (34 if down else -50):.1f}" x2="{x:.1f}" y2="{ty + (-18 if down else 18):.1f}" stroke="{cc}" stroke-width="7"/>'
                          f'<polygon points="{tip}" fill="{cc}"/>'
                          f'<text x="{ax:.1f}" y="{ly + (16 if down else 0):.1f}" text-anchor="middle" font-size="38" font-weight="900" fill="{cc}" stroke="#0b1220" stroke-width="8" paint-order="stroke">{H.escape(M["text"])}</text></g>')
                mk_ev.append(cue(M.get("at"), a + 1 + .5 * j))
            r0, r1 = sc.get("reveal", [None, None]) if isinstance(sc.get("reveal"), list) else (None, None)
            ra = cue(r0, a + .1); rb = cue(r1, ra + 1.4)
            ev.update(n=n, ra=ra, rb=max(rb, ra + .4), lv=lv_ev, mk=mk_ev)
            lab = sc.get("label", "схема")
            parts.append(f'<div id="{sid}" class="abs card chart"><div class="ct">{sc.get("title", "")}</div>'
                         f'<div class="cl{" sch" if "схема" in lab.lower() else ""}">{H.escape(lab)}</div>'
                         f'<svg width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}" style="display:block;margin:8px auto 0;font-family:Inter,DejaVu Sans,sans-serif">'
                         f'{"".join(g)}{"".join(cs_)}{"".join(lv)}{"".join(mk)}</svg></div>')
        elif t == "headline":
            parts.append(f'<div id="{sid}" class="abs card hd" style="--acc:{acc}"><div class="lab" style="color:{acc}">{sc.get("label","")}</div>'
                         f'<div class="h">{sc["text"]}</div><div class="note">{sc.get("note","")}</div></div>')
        else:
            raise SystemExit("неизвестный тип сцены " + t)
        st = sc.get("stamp")
        if st:
            sty = st.get("style", "red")
            parts.append(f'<div id="{sid}st" class="abs stamp {sty}">{st["text"]}</div>')
            ev["st"] = cue(st.get("at"), a + .6)
        js_sc.append(ev)

    cst = cover.get("stamp")
    cover_stamp = cue(cst.get("at"), .6) if cst else None
    hl = cover.get("headline", "")
    paper_in = (f'<div class="mast">{cover.get("mast","КРИПТО-ВЕСТНИК")}</div>'
                f'<div class="dl"><span>{cover.get("left","")}</span><span>{cover.get("right","")}</span></div>'
                f'<div class="hl">{hl}</div><div class="sub">{cover.get("sub","")}</div>'
                '<div class="cols"><div class="col"><div class="ln"></div><div class="ln"></div><div class="ln" style="width:80%"></div><div class="ln"></div></div>'
                '<div class="col"><div class="ln"></div><div class="ln" style="width:70%"></div><div class="ln"></div><div class="ln"></div></div></div>')
    loud = cover.get("style") == "loud"   # обложка «громкие слова» (топ-ролики): крупный текст с первого кадра
    loud_html = (f'<div id="loud" class="abs"><div class="l">{cover.get("headline", "")}</div>'
                 + (f'<div class="s">{cover["sub"]}</div>' if cover.get("sub") else "") + '</div>')
    T = dict(tear=tear, cover_stamp=cover_stamp, end=end_at, total=TOTAL, scenes=js_sc, loud=loud)
    PREVIEW = os.environ.get("PREVIEW")
    bg = "background:linear-gradient(160deg,#2b3646,#0f141c);" if PREVIEW else "background:transparent;"
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;width:{W}px;height:{HGT}px;overflow:hidden;{bg}font-family:Inter,'DejaVu Sans',sans-serif}}
.abs{{position:absolute}}
#top{{left:48px;top:70px;display:flex;gap:14px;align-items:center}}
.pill{{background:#e11d48;color:#fff;font-weight:900;font-size:34px;padding:10px 22px;border-radius:14px;letter-spacing:1px}}
.pill2{{background:rgba(255,255,255,.92);color:#111;font-weight:800;font-size:30px;padding:10px 18px;border-radius:14px}}
#paper{{left:90px;top:300px;width:900px;height:860px}}
.half{{position:absolute;left:0;top:0;width:900px;height:860px;background:#f4efe3;border-radius:6px;box-shadow:0 30px 60px rgba(0,0,0,.45);overflow:hidden}}
.half .in{{position:absolute;left:0;top:0;width:900px;height:860px;padding:38px 46px;box-sizing:border-box;font-family:'DejaVu Serif',serif;color:#111}}
.mast{{font-size:60px;white-space:nowrap;font-weight:900;text-align:center;letter-spacing:2px;border-bottom:6px double #111;padding-bottom:10px}}
.dl{{display:flex;justify-content:space-between;font-family:Inter;font-size:24px;font-weight:700;margin:10px 0 18px;border-bottom:2px solid #111;padding-bottom:8px}}
.hl{{font-size:{cover.get("hl_size",76)}px;font-weight:900;line-height:1.02;text-transform:uppercase}}
.hl b{{color:#c1121f}}
.sub{{font-size:34px;margin-top:18px;font-style:italic}}
.cols{{display:flex;gap:26px;margin-top:26px}} .col{{flex:1}} .ln{{height:14px;background:#cfc8b8;margin:12px 0;border-radius:3px}}
.stamp{{transform-origin:center;font-weight:900;border-radius:16px;text-align:center;line-height:1.1;white-space:nowrap;opacity:0}}
.stamp.red{{border:10px solid #e11d48;color:#e11d48;font-size:84px;padding:6px 26px;letter-spacing:3px;background:rgba(255,255,255,.14)}}
.stamp.green{{border:10px solid #16a34a;color:#16a34a;font-size:84px;padding:6px 26px;letter-spacing:3px;background:rgba(255,255,255,.14)}}
.stamp.yellow{{border:9px solid #111;color:#111;background:#ffd400;font-size:56px;padding:12px 26px}}
#cst{{top:860px}}
.card{{background:rgba(255,255,255,.95);border-radius:34px;box-shadow:0 30px 70px rgba(0,0,0,.45);color:#111;opacity:0;left:70px;width:940px;box-sizing:border-box}}
.cnt{{top:420px;padding:44px 50px}} .cnt .lab,.big .lab,.hd .lab{{font-size:40px;font-weight:800;color:#444}}
.cnt .num{{font-size:136px;white-space:nowrap;font-weight:900;letter-spacing:-4px;line-height:1.05;margin-top:6px}}
.note{{font-size:32px;font-weight:600;color:#666;margin-top:8px}}
.cmp{{top:330px;padding:40px 48px}} .cmp .t,.pan .t{{font-size:44px;font-weight:900}}
.bar{{margin-top:34px}} .bar .nm{{font-size:32px;font-weight:700;color:#444}}
.bar .tr{{height:84px;background:#eee;border-radius:16px;margin-top:10px;position:relative;overflow:hidden}}
.bar .fl{{position:absolute;left:0;top:0;bottom:0;width:0;border-radius:16px;display:flex;align-items:center;justify-content:flex-end;padding-right:22px;box-sizing:border-box;color:#fff;font-weight:900;font-size:40px;white-space:nowrap}}
.pan{{top:360px;padding:40px 48px}}
.row{{display:flex;justify-content:space-between;align-items:center;gap:20px;border-top:2px solid #e5e5e5;padding:26px 0;font-size:38px;font-weight:700;opacity:0}}
.row .v{{font-weight:900;text-align:right}}
.big{{left:140px;width:800px;top:520px;padding:46px 50px;text-align:center}}
.big .p{{font-size:150px;font-weight:900;letter-spacing:-3px;white-space:nowrap}} .big .s{{font-size:40px;font-weight:800;margin-top:6px}}
.arrow{{left:470px;top:1000px;opacity:0}}
.hd{{top:400px;padding:46px 52px}} .hd .h{{font-size:{spec.get('headline_size',92)}px;font-weight:900;line-height:1.05;margin-top:10px}} .hd .h b{{color:var(--acc)}}
.chart{{top:250px;padding:28px 40px 30px;background:rgba(11,18,32,.96);color:#fff}} .chart .ct{{font-size:50px;font-weight:900;line-height:1.08}}
.chart .cl{{display:inline-block;margin-top:12px;font-size:26px;font-weight:800;color:#cbd5e1;background:rgba(255,255,255,.08);padding:6px 14px;border-radius:10px}} .chart .cl.sch{{color:#111;background:#ffd400}}
#loud{{left:60px;top:330px;width:960px;opacity:1;text-align:center}}
#loud .l{{font-size:{cover.get("loud_size",116)}px;font-weight:900;line-height:1.02;color:#fff;text-transform:uppercase;letter-spacing:-1px;
  text-shadow:0 6px 0 #000,0 0 30px rgba(0,0,0,.85),4px 4px 0 #000,-4px -4px 0 #000,4px -4px 0 #000,-4px 4px 0 #000}}
#loud .l b{{color:#ffd400}} #loud .s{{margin-top:34px;font-size:46px;font-weight:800;color:#fff;background:#e11d48;display:inline-block;padding:12px 26px;border-radius:16px}}
#end{{left:0;top:0;width:{W}px;height:{HGT}px;display:flex;flex-direction:column;align-items:center;justify-content:center;padding-bottom:380px;box-sizing:border-box;background:rgba(10,12,18,.6);opacity:0}}
#end .a{{font-size:{spec.get("end",{}).get("size",80)}px;font-weight:900;color:#fff;letter-spacing:1px;text-align:center;line-height:1.08;padding:0 80px}} #end .b{{font-size:46px;font-weight:800;color:#ffd400;margin-top:26px;text-align:center;padding:0 80px}}
#cap{{left:60px;top:1440px;width:960px;height:300px}}
.sent{{position:absolute;left:0;top:50%;transform:translateY(-50%);width:960px;text-align:center;font-weight:900;font-size:66px;line-height:1.18;color:#fff;
  text-shadow:0 4px 0 #000,0 0 18px rgba(0,0,0,.9),3px 3px 0 #000,-3px -3px 0 #000,3px -3px 0 #000,-3px 3px 0 #000;opacity:0}}
.w{{display:inline-block;opacity:0}} .k{{color:#ffd400}}
#src{{left:60px;top:1800px;font-size:26px;font-weight:600;color:rgba(255,255,255,.85);text-shadow:0 2px 6px #000}}
#handle{{right:60px;top:1800px;font-size:30px;font-weight:800;color:#fff;text-shadow:0 2px 6px #000}}
#ainote{{left:60px;top:1840px;font-size:21px;font-weight:600;color:rgba(255,255,255,.6);text-shadow:0 1px 4px #000}}
</style></head><body>
<div id="top" class="abs"><div class="pill">{spec.get("tag","НОВОСТИ КРИПТЫ")}</div><div class="pill2">{spec.get("date","")}</div></div>
{loud_html if loud else f'<div id="paper" class="abs"><div class="half" id="hl1"><div class="in">{paper_in}</div></div><div class="half" id="hl2"><div class="in">{paper_in}</div></div></div>'}
{f'<div id="cst" class="abs stamp {cst.get("style","red")}">{cst["text"]}</div>' if cst else ''}
{''.join(parts)}
<div id="end" class="abs"><div class="a">{spec.get("end",{}).get("text","А ВЫ ЗНАЕТЕ?")}</div><div class="b">{spec.get("end",{}).get("sub","Пишите своё мнение в комментариях")}</div></div>
<div id="cap" class="abs">{''.join(cap)}</div>
<div id="src" class="abs">{spec.get("source","")}</div>
<div id="handle" class="abs">{spec.get("handle","@dima_trader_scalper")}</div>
<div id="ainote" class="abs">{spec.get("ai_note","Голос скопирован ИИ")}</div>
<script>
const T={json.dumps(T, ensure_ascii=False)};
const cl=x=>Math.max(0,Math.min(1,x)), e3=p=>1-Math.pow(1-p,3), back=p=>{{const c=2.0;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)}};
const $=id=>document.getElementById(id);
function center(el){{ el.style.left=Math.round(({W}-el.offsetWidth)/2)+'px'; }}
// штампы и стрелки: по центру, под карточкой своей сцены (считаем при первом кадре, когда шрифты уже загружены)
const cs=$('cst');
function layout(){{ if(window._lay) return; window._lay=1; if(cs) center(cs);
  for(const s of T.scenes){{ const c=$(s.id), st=$(s.id+'st'), ar=$(s.id+'a'), bot=c.offsetTop+c.offsetHeight;
    if(st){{ center(st); st.style.top=Math.min(1250,bot+70)+'px'; }}
    if(ar) ar.style.top=(st?Math.min(1250,bot+70)+st.offsetHeight+30:bot+40)+'px'; }} }}
function show(el,a,b,inD=.35,outD=.3){{
  const t=window._t; let o=0,dy=0,sc=1;
  if(t>=a&&t<b+outD){{ const pi=cl((t-a)/inD), po=cl((t-b)/outD); o=e3(pi)*(1-po); dy=(1-e3(pi))*120-po*60; sc=.92+.08*back(pi)-.05*po; }}
  el.style.opacity=o; el.style.transform=`translateY(${{dy}}px) scale(${{sc}})`; return o;
}}
function stamp(el,at,until,rot){{ const t=window._t, q=cl((t-at)/.22);
  el.style.opacity=(t>=at&&t<until)?1:0; el.style.transform=`rotate(${{rot}}deg) scale(${{2.3-1.3*e3(q)}})`; }}
function fmt(v,s){{ let x=v.toFixed(s.dec), [i,f]=x.split('.'); i=i.replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,s.th); return s.pre+i+(f?','+f:'')+s.suf; }}
const S=[...document.querySelectorAll('.sent')].map(s=>({{s,s0:+s.dataset.s0,s1:+s.dataset.s1,w:[...s.querySelectorAll('.w')].map(w=>({{w,t:+w.dataset.s}}))}}));
window.setT=(t)=>{{ layout(); window._t=t;
  if(T.loud){{ const L=$('loud'), q=cl(t/.3), out=cl((t-T.tear)/.3);
    L.style.opacity=1-out; L.style.transform=`scale(${{1.12-.12*e3(q)+.25*out}}) rotate(${{Math.sin(t*2)*0.6}}deg)`; }}
  const fl=Math.sin(t*1.6)*4, tp=cl((t-T.tear)/.45), h1=$('hl1'), h2=$('hl2');
  if(h1){{
  h1.style.clipPath='polygon(0 0,52% 0,47% 22%,53% 41%,46% 63%,52% 81%,48% 100%,0 100%)';
  h2.style.clipPath='polygon(52% 0,100% 0,100% 100%,48% 100%,52% 81%,46% 63%,53% 41%,47% 22%)';
  h1.style.transform=`translate(${{-tp*520}}px,${{fl+tp*tp*260}}px) rotate(${{-2-tp*24}}deg)`;
  h2.style.transform=`translate(${{tp*520}}px,${{fl+tp*tp*300}}px) rotate(${{-2+tp*22}}deg)`;
  $('paper').style.opacity=1-cl((t-T.tear-.3)/.2); }}
  if(cs){{ stamp(cs,T.cover_stamp,T.tear+.1,-12);
    const sh=(t>=T.cover_stamp+.2&&t<T.cover_stamp+.45)?Math.sin(t*90)*10*(1-(t-T.cover_stamp-.2)/.25):0; const pp=$('paper')||$('loud'); pp.style.marginLeft=sh+'px'; }}
  for(const s of T.scenes){{ const el=$(s.id); show(el,s.a+(s===T.scenes[0]?.15:-.05),s.b-.12);
    if(s.type=='counter'){{ const p=e3(cl((t-s.ca)/Math.max(.6,s.cb-s.ca))); $(s.id+'n').textContent=fmt(s.v0+(s.v1-s.v0)*p,s); }}
    if(s.type=='chart'){{ for(let j=0;j<s.n;j++){{ const tj=s.ra+(s.rb-s.ra)*j/Math.max(1,s.n-1); $(s.id+'c'+j).style.opacity=cl((t-tj)/.12); }}
      s.lv.forEach((a,j)=>{{ const p=cl((t-a)/.45); $(s.id+'l'+j).style.opacity=p>0?1:0; $(s.id+'ll'+j).setAttribute('x2',860*e3(p)); }});
      s.mk.forEach((a,j)=>{{ const g=$(s.id+'m'+j), p=cl((t-a)/.3); g.style.opacity=p; g.style.transform=`translateY(${{(1-e3(p))*-40}}px)`; }}); }}
    if(s.type=='bars') s.bars.forEach((b,j)=>{{ $(s.id+'b'+j).style.width=(b.w*e3(cl((t-b.t)/.6)))+'%'; }});
    if(s.type=='rows') s.rows.forEach((a,j)=>{{ const r=$(s.id+'r'+j), p=cl((t-a)/.35); r.style.opacity=p; r.style.transform=`translateX(${{(1-e3(p))*160}}px)`; }});
    if(s.arrow){{ const ar=$(s.id+'a'), ap=cl((t-s.a-.2)/.4); ar.style.opacity=(t>s.a&&t<s.b)?1:0; const d=s.arrow=='down'?1:-1;
      ar.style.transform=`translateY(${{d*(-90+90*e3(ap))+Math.sin(t*6)*8}}px)`; }}
    const st=$(s.id+'st'); if(st) stamp(st,s.st,s.b-.1,-6);
  }}
  const ep=cl((t-T.end)/.35); $('end').style.opacity=ep; $('end').style.transform=`scale(${{1.15-.15*e3(ep)}})`;
  for(const x of S){{ const vis=t>=x.s0&&t<x.s1; x.s.style.opacity=vis?cl((t-x.s0)/.1):0;
    if(vis) for(const w of x.w){{const p=cl((t-w.t+.03)/.12); w.w.style.opacity=p; w.w.style.transform=`scale(${{.7+.3*back(p)}})`;}} }}
}};
</script></body></html>"""
    timing = {"total": TOTAL, "voice_offset": OFFSET, "tear": tear, "end": end_at,
              "segments": [0.0] + [round(x, 3) for x in starts] + [round(end_at, 3), TOTAL]}
    return page, timing

def make_dim(path):
    from PIL import Image
    im = Image.new("RGBA", (W, HGT)); px = im.load()
    for y in range(HGT):
        f = y / HGT
        a = .16 + .35 * max(0, 1 - f / .28) + .55 * max(0, (f - .62) / .38)
        a = min(.85, a); A = int(255 * a)
        for x in range(W): px[x, y] = (0, 0, 0, A)
    im.save(path)

async def render(page_path, times, fr, transparent):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": W, "height": HGT})
        await pg.goto("file://" + page_path); await pg.wait_for_timeout(500)
        for i, t in enumerate(times):
            await pg.evaluate(f"setT({t})")
            await pg.screenshot(path=os.path.join(fr, f"f{i:05d}.png"), omit_background=transparent)
        await b.close()

def main():
    spec_p, words_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    spec, words = load(spec_p, words_p)
    page, timing = build(spec, words)
    hp = os.path.abspath(os.path.join(out, "overlay.html")); open(hp, "w").write(page)
    json.dump(timing, open(os.path.join(out, "timing.json"), "w"), ensure_ascii=False, indent=1)
    if os.environ.get("PREVIEW"):
        seg = timing["segments"]
        times = [0.1] + [min(b - .3, a + 1.4) for a, b in zip(seg[1:-2], seg[2:-1])] + [timing["tear"] + .1, timing["end"] + .5]
        times = sorted(set(round(x, 2) for x in times if 0 <= x < timing["total"]))
        if re.search(r"\d", os.environ["PREVIEW"]): times = [float(x) for x in os.environ["PREVIEW"].split(",")]
        fr = os.path.join(out, "pframes"); shutil.rmtree(fr, ignore_errors=True); os.makedirs(fr)
        asyncio.run(render(hp, times, fr, False))
        n = len(times)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(fr, "f%05d.png"), "-vf",
                        f"scale=360:640,tile={min(n,4)}x{math.ceil(n/4)}", "-frames:v", "1", "-q:v", "3", os.path.join(out, "sheet.jpg")], check=True)
        print("sheet", times); return
    make_dim(os.path.join(out, "dim.png"))
    fr = os.path.join(out, "frames"); shutil.rmtree(fr, ignore_errors=True); os.makedirs(fr)
    times = [i / FPS for i in range(int(math.ceil(timing["total"] * FPS)))]
    asyncio.run(render(hp, times, fr, True))
    tmp = os.path.join(out, "overlay.tmp.webm")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(fr, "f%05d.png"), "-c:v", "libvpx-vp9",
                    "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "26", "-row-mt", "1", "-deadline", "good", "-cpu-used", "4",
                    "-auto-alt-ref", "0", tmp], check=True)
    os.replace(tmp, os.path.join(out, "overlay.webm"))
    shutil.rmtree(fr, ignore_errors=True)
    print("ok", json.dumps(timing, ensure_ascii=False))

if __name__ == "__main__":
    main()
