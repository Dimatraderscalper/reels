#!/usr/bin/env python3
"""СВЕТЛЫЙ анимированный движок для аватар-рилсов (Дима 04.12.2026: «не нравится тёмный фон, хочу светлый,
надоели свечи», «делай в видео все анимации»). Верх 0–1190 — живая графика, всё время что-то движется;
снизу — его аватар (render.py). Каждый beat привязан к слову из words.json (тайминги Scribe).

python3 engine.py spec.json words.json OUT [PREVIEW=t1,t2,...]
spec: {"theme":"pastel","cover":{...},"beats":[{"type":..,"at":cue,..}],"end_q":..}
Типы beats: kinetic (слова вылетают под голос), chart (плавная линия рисуется, бейджи, уровни, зоны, наезд камеры),
bars (растущие столбики сравнения), stamp (штамп с тряской), cards (карточки правил), versus (две мини-схемы),
question (финальный вопрос + конфетти). Cover = первый кадр: хук сверху + его лицо (face) снизу.
"""
import asyncio, json, math, os, re, shutil, subprocess, sys
W, H, TOP, FPS = 1080, 1920, 1190, 30

def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))

def make_cue(words):
    N = [norm(w["w"]) for w in words]
    def cue(c):
        if c is None: return None
        if isinstance(c, (int, float)): return float(c)
        n = 1; sh = 0
        if isinstance(c, dict): n = c.get("n", 1); sh = c.get("shift", 0); c = c["word"]
        k = norm(c); hit = 0
        for i, x in enumerate(N):
            if x and x.startswith(k):
                hit += 1
                if hit == n: return words[i]["s"] + sh
        raise SystemExit(f"cue not found: {c} #{n}")
    return cue

def resolve(o, cue):
    if isinstance(o, dict):
        r = {}
        for k, v in o.items():
            if k in ("at", "until", "t") or k.endswith("_at") or k.endswith("_t") or k.endswith("until"): r[k] = cue(v)
            elif k == "relabel": r[k] = [cue(x) for x in v]
            else: r[k] = resolve(v, cue)
        return r
    if isinstance(o, list): return [resolve(x, cue) for x in o]
    return o

CSS = r"""
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:transparent;font-family:Inter,sans-serif}
#stage{position:absolute;left:0;top:0;width:1080px;height:1190px;overflow:hidden;background:#fdf6ee}
.bl{position:absolute;border-radius:50%;filter:blur(70px);opacity:.75}
#grid{position:absolute;inset:0;background-image:radial-gradient(rgba(60,40,120,.13) 2px,transparent 2.5px);background-size:44px 44px}
.sc{position:absolute;inset:0;opacity:0;will-change:transform,opacity}
.kw{position:absolute;left:0;right:0;text-align:center;font-weight:900;letter-spacing:-3px;line-height:1.02;color:#17123a}
.w{display:inline-block;margin:0 12px;position:relative;opacity:0}
.w .mk{position:absolute;left:-10px;right:-10px;bottom:6px;height:42%;border-radius:10px;z-index:-1;transform-origin:left center;transform:scaleX(0)}
.emo{position:absolute;font-size:150px;filter:drop-shadow(0 12px 18px rgba(0,0,0,.18))}
.card{position:absolute;background:#fff;border-radius:34px;box-shadow:0 22px 50px rgba(40,20,110,.18);padding:30px 38px;font-weight:800;color:#17123a}
.badge{position:absolute;width:92px;height:92px;margin:-46px 0 0 -46px;border-radius:50%;display:flex;align-items:center;justify-content:center;
 font:900 50px Inter;color:#fff;box-shadow:0 10px 24px rgba(0,0,0,.22);border:6px solid #fff}
.stamp{position:absolute;left:50%;top:50%;font:900 170px Inter;letter-spacing:-4px;color:#ff2d6f;border:16px solid #ff2d6f;border-radius:30px;padding:0 40px;
 transform:translate(-50%,-50%) rotate(-10deg);background:rgba(255,255,255,.85)}
#subs{position:absolute;left:40px;right:40px;top:1062px;height:104px;display:flex;justify-content:center;align-items:center;gap:14px;flex-wrap:nowrap}
#subs span{font:900 52px Inter;color:#17123a;background:#fff;padding:8px 18px;border-radius:18px;box-shadow:0 8px 18px rgba(30,20,90,.15);white-space:nowrap}
#subs span.on{background:linear-gradient(90deg,#ff3d8b,#7a4bff);color:#fff;transform:scale(1.12)}
#prog{position:absolute;left:0;top:0;height:12px;background:linear-gradient(90deg,#ff3d8b,#7a4bff,#21c7a8)}
#seam{position:absolute;left:0;top:1184px;width:1080px;height:12px;background:linear-gradient(90deg,#ff3d8b,#7a4bff,#21c7a8)}
#cover{position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:1;overflow:hidden}
#world{position:absolute;left:0;top:0;width:1080px;height:1190px}
#flash{position:absolute;left:0;top:0;width:1080px;height:1190px;background:#fff;opacity:0;pointer-events:none}
#deco{position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none}
.photo{position:absolute;background:#fff;padding:14px 14px 18px;border-radius:10px;box-shadow:0 22px 46px rgba(30,20,80,.28)}
.photo img{width:100%;display:block;border-radius:4px}
.photo .cap{font:800 34px Inter;color:#17123a;text-align:center;margin-top:10px;white-space:nowrap}
.bubble{position:absolute;background:#fff;border:6px solid #17123a;border-radius:44px;padding:20px 34px;font:900 64px Inter;color:#17123a;line-height:1.05;text-align:center}
.bubble::after{content:'';position:absolute;bottom:-50px;left:90px;border-style:solid;border-width:50px 18px 0 30px;border-color:#17123a transparent transparent transparent}
.bubble::before{content:'';position:absolute;bottom:-34px;left:97px;border-style:solid;border-width:38px 12px 0 22px;border-color:#fff transparent transparent transparent;z-index:2}
.bubble.br::after{left:auto;right:90px;border-width:50px 30px 0 18px}.bubble.br::before{left:auto;right:97px;border-width:38px 22px 0 12px}
.bubble.box{border-radius:6px}.bubble.box::after,.bubble.box::before{display:none}
.tagx{position:absolute;padding:6px 22px;font:900 40px Inter;color:#fff;border-radius:10px;white-space:nowrap}
"""

JS = r"""
const $=id=>document.getElementById(id), cl=x=>Math.max(0,Math.min(1,x));
const eo=x=>1-Math.pow(1-cl(x),3), eio=x=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2};
const back=x=>{x=cl(x);const c=2.2;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
const elas=x=>{x=cl(x);if(x==0||x==1)return x;return Math.pow(2,-10*x)*Math.sin((x*10-.75)*2*Math.PI/3)+1};
const P=x=>Math.max(0,x);
let SH=[]; // тряски
function shake(t){let s=0;for(const k of SH){const d=t-k;if(d>=0&&d<.45)s+=Math.exp(-d*9)*26;}return s}
"""

def kinetic_html(i, b):
    lines = []
    for li, line in enumerate(b["lines"]):
        ws = []
        for wi, w in enumerate(line["words"]):
            mk = f'<i class="mk" style="background:{w.get("mk")}"></i>' if w.get("mk") else ""
            ws.append(f'<span class="w" id="k{i}_{li}_{wi}" style="color:{w.get("c","#17123a")}">{w["x"]}{mk}</span>')
        lines.append(f'<div class="kw" style="top:{line["y"]}px;font-size:{line.get("size",120)}px">{"".join(ws)}</div>')
    emo = "".join(f'<div class="emo" id="ke{i}_{j}" style="left:{e["x"]}px;top:{e["y"]}px;font-size:{e.get("size",150)}px">{e["e"]}</div>' for j, e in enumerate(b.get("emoji", [])))
    return "".join(lines) + emo

def theme_css(th):
    """Тема оформления (Дима 10.12: «каждый раз меняй стиль и графику верхнего видео и никогда не повторяй предыдущий»)."""
    c = []
    if th.get("stage"): c.append(f"#stage{{background:{th['stage']}}}")
    if th.get("pattern"): c.append(f"#grid{{{th['pattern']}}}")
    if th.get("blobs") == []: c.append(".bl{display:none}")
    elif th.get("blobs"): c += [f"#b{k+1}{{background:{v}}}" for k, v in enumerate(th["blobs"])]
    if th.get("font"): c.append(f"#stage *,#cover *,#final *,#deco *{{font-family:{th['font']} !important}}")
    if th.get("bar"): c.append(f"#prog,#seam{{background:{th['bar']}}}")
    c.append(th.get("css", ""))
    return "\n".join(c)

def absimg(o, base):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("img", "src_img") and isinstance(v, str) and not v.startswith(("file:", "http")): o[k] = "file://" + os.path.abspath(os.path.join(base, v))
            else: absimg(v, base)
    elif isinstance(o, list):
        for x in o: absimg(x, base)

def build(spec, words):
    cue = make_cue(words)
    B = resolve(spec["beats"], cue)
    total = round(words[-1]["e"] + spec.get("voice_offset", .25) + spec.get("tail", 2.2), 2)
    off = spec.get("voice_offset", .25)
    # конец каждого beat = начало следующего
    for k, b in enumerate(B):
        b["at"] += off
        b["end"] = (B[k + 1]["at"] + off) if k + 1 < len(B) else total
        for key in ("pivots_at",):
            pass
    def shift(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if (k in ("t", "until") or k.endswith("_at") or k.endswith("_t") or k.endswith("until")) and isinstance(v, (int, float)): o[k] = v + off
                elif k == "relabel": o[k] = [x + off for x in v]
                else: shift(v)
        elif isinstance(o, list):
            for x in o: shift(x)
    for b in B: shift({k: v for k, v in b.items() if k not in ("at", "end")})
    html = []
    for i, b in enumerate(B):
        t = b["type"]; inner = ""
        if t == "chart":
            inner = f'<svg id="cs{i}" width="1080" height="1190" style="position:absolute;left:0;top:0"><g id="cam{i}"></g></svg><div id="cl{i}"></div>'
        elif t in ("stamp", "bars", "cards", "versus", "question", "gala"):
            inner = f'<div id="in{i}" style="position:absolute;inset:0"></div>'
        html.append(f'<div class="sc" id="sc{i}">{inner}</div>')
    cover = spec["cover"]
    subs_words = [{"w": w["w"], "s": w["s"] + off, "e": w["e"] + off} for w in words if norm(w["w"]) and norm(w["w"]) not in [norm(h) for h in spec.get("hide", [])]]
    fin = spec.get("final")
    if fin:
        fin = resolve(fin, cue); fin["t"] = max(fin["t"], total - fin.get("last", 5.0)) if fin.get("last") else fin["t"] + off
        for ln in fin.get("lines", []):
            for w in ln["words"]: w["t"] = max(w.get("t", 0) + off, fin["t"] + .1 + .12 * ln["words"].index(w))
    deco = spec.get("deco", [])
    th = spec.get("theme", {})
    data = {"B": B, "total": total, "subs": subs_words if spec.get("subs", True) else [], "cover": cover, "cover_end": B[0]["at"], "final": fin, "theme": th, "deco": deco}
    absimg(data, spec.get("_base", "."))
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}
{theme_css(spec.get("theme", {}))}</style></head><body>
<div id="stage"><div class="bl" id="b1" style="width:620px;height:620px;background:#ffc4dd"></div><div class="bl" id="b2" style="width:560px;height:560px;background:#c9d6ff"></div>
<div class="bl" id="b3" style="width:520px;height:520px;background:#bff3e3"></div><div id="grid"></div>
<div id="world">{''.join(html)}</div><div id="subs"></div><div id="prog"></div><div id="flash"></div></div><div id="seam"></div><div id="deco"></div>
<div id="final" style="position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0"></div><div id="cover"></div>
<script>{JS}
const D={json.dumps(data, ensure_ascii=False)};
</script><script src="file://{os.path.dirname(os.path.abspath(__file__))}/runtime.js"></script></body></html>"""
    return page, {"total": total, "voice_offset": off, "blur_at": fin["t"] if fin else None, "beats": [(b["type"], round(b["at"], 2)) for b in B], "sfx": []}

async def shoot(page_path, times, fr, transparent):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": W, "height": H})
        await pg.goto("file://" + page_path); await pg.wait_for_timeout(800)
        for i, t in enumerate(times):
            await pg.evaluate(f"setT({t})")
            await pg.screenshot(path=os.path.join(fr, f"f{i:05d}.png"), omit_background=transparent)
        sfx = await pg.evaluate("window.SFX||[]")
        await b.close()
        return sfx

def main():
    spec_p, words_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    spec = json.load(open(spec_p)); words = json.load(open(words_p)); spec["_base"] = os.path.dirname(os.path.abspath(spec_p))
    page, timing = build(spec, words)
    hp = os.path.abspath(os.path.join(out, "overlay.html")); open(hp, "w").write(page)
    pv = os.environ.get("PREVIEW")
    if pv:
        times = [float(x) for x in pv.split(",")]
        fr = os.path.join(out, "pframes"); shutil.rmtree(fr, ignore_errors=True); os.makedirs(fr)
        asyncio.run(shoot(hp, times, fr, False)); n = len(times)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(fr, "f%05d.png"), "-vf",
                        f"scale=360:640,tile={min(n,5)}x{math.ceil(n/5)}", "-frames:v", "1", "-q:v", "3", os.path.join(out, "sheet.jpg")], check=True)
        print("sheet", times); return
    fr = os.path.join(out, "frames"); shutil.rmtree(fr, ignore_errors=True); os.makedirs(fr)
    times = [i / FPS for i in range(int(math.ceil(timing["total"] * FPS)))]
    sfx = asyncio.run(shoot(hp, times, fr, True))
    timing["sfx"] = sfx
    tmp = os.path.join(out, "overlay.tmp.webm")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(fr, "f%05d.png"), "-c:v", "libvpx-vp9",
                    "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "24", "-row-mt", "1", "-deadline", "good", "-cpu-used", "5",
                    "-auto-alt-ref", "0", tmp], check=True)
    os.replace(tmp, os.path.join(out, "overlay.webm"))
    shutil.rmtree(fr, ignore_errors=True)
    json.dump(timing, open(os.path.join(out, "timing.json"), "w"), ensure_ascii=False, indent=1)
    print("ok", timing["total"])

if __name__ == "__main__":
    main()
