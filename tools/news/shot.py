#!/usr/bin/env python3
"""Настоящий скрин страницы для пруфа (Дима 10.12: «нужны реальные скрины»).
python3 tools/news/shot.py URL out.png [--sel "CSS"] [--text "фраза"] [--h 1400] [--wait 2500]
--sel   скрин конкретного блока (заголовок статьи, пост Telegram: .tgme_widget_message_wrap:last-of-type)
--text  прокрутить к первому элементу с этой фразой и снять вокруг него; --hl подсветить её жёлтым маркером
--card  сразу сделать «красивый скрин»: скругления, тень, лёгкий поворот (угол в градусах, напр. -4) → PNG 1080×1920 с прозрачным фоном
Без опций — верх страницы (телефонный вид, ширина 1080 px)."""
import sys, argparse, asyncio
from playwright.async_api import async_playwright
tgt = None; ttext = ""; tpng = ""
ACCEPT = ["Accept all","Accept","I agree","Agree","Принять","Принять все","Согласен","Хорошо","OK","Got it","Allow all"]
async def main(a):
    async with async_playwright() as p:
        global tgt, ttext, tpng
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width":360,"height":int(a.h/3) if a.h else 620}, device_scale_factor=3,
              is_mobile=True, has_touch=True, locale="ru-RU",
              user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
        pg = await ctx.new_page()
        await pg.goto(a.url, wait_until="domcontentloaded", timeout=45000)
        await pg.wait_for_timeout(a.wait)
        for t in ACCEPT:
            try:
                btn = pg.get_by_role("button", name=t, exact=True)
                if await btn.count(): await btn.first.click(timeout=1500); await pg.wait_for_timeout(400); break
            except Exception: pass
        await pg.evaluate("""()=>{for(const e of document.querySelectorAll('body *')){const st=getComputedStyle(e);
          if((st.position==='fixed'||st.position==='sticky')&&/cookie|куки|cookies|соглашаетесь|consent/i.test(e.innerText||'')) e.remove();}}""")
        if a.sel:
            el = pg.locator(a.sel).last
            await el.scroll_into_view_if_needed(); await pg.wait_for_timeout(500)
            await el.screenshot(path=a.out)
        elif a.text:
            el = pg.get_by_text(a.text, exact=False).first
            if a.hl:
                await el.evaluate("e=>{e.style.background='linear-gradient(transparent 35%,rgba(255,221,0,.75) 35%)';e.style.boxDecorationBreak='clone'}")
            await el.scroll_into_view_if_needed(); await pg.wait_for_timeout(500)
            bb = await el.bounding_box(); vh = pg.viewport_size["height"]
            await pg.evaluate(f"window.scrollBy(0,{max(0,bb['y']-vh*0.3)})"); await pg.wait_for_timeout(400)
            await pg.screenshot(path=a.out)
            bb = await el.bounding_box(); k = 3
            tgt = (bb["x"]*k, bb["y"]*k, bb["width"]*k, bb["height"]*k)
            global ttext; ttext = (await el.inner_text()).strip()
            # вырезаем САМ текст как есть (шрифт и цвет страницы), без фона — для text_pop.py
            await el.evaluate("""e=>{const st=document.createElement('style');
              st.textContent='*,*::before,*::after{background:transparent!important;background-image:none!important;box-shadow:none!important;border-color:transparent!important}canvas,video,svg:not(e *){visibility:hidden!important}';
              document.head.appendChild(st);
              for(const x of document.querySelectorAll('*')){x.style.setProperty('background','transparent','important');
              x.style.setProperty('box-shadow','none','important');x.style.setProperty('text-shadow','none','important')}
              document.documentElement.style.setProperty('background','transparent','important');
              e.style.setProperty('white-space','normal','important');e.style.setProperty('overflow','visible','important');
              e.style.setProperty('text-overflow','clip','important');e.style.setProperty('display','block','important');
              e.style.setProperty('width','330px','important');e.style.setProperty('max-width','330px','important');
              e.style.setProperty('-webkit-line-clamp','unset','important');e.style.setProperty('height','auto','important');
              e.style.setProperty('max-height','none','important')}""")
            await pg.wait_for_timeout(300)
            global tpng; tpng = a.out.rsplit(".",1)[0]+"_text.png"
            await el.screenshot(path=tpng, omit_background=True)
        else:
            await pg.screenshot(path=a.out)
        await b.close()
    if a.card is not None: card(a.out, a.card, tgt)

def card(path, angle, tgt=None):
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.open(path).convert("RGB")
    W, H = 1080, 1920; maxw, maxh = 1100, 1840
    s = min(maxw/im.width, maxh/im.height); im = im.resize((int(im.width*s), int(im.height*s)), Image.LANCZOS)
    r = 38; pad = 14
    fr = Image.new("RGBA", (im.width+2*pad, im.height+2*pad), (0,0,0,0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle((0,0,fr.width-1,fr.height-1), r+pad, fill=(255,255,255,255))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0,0,im.width-1,im.height-1), r, fill=255)
    fr.paste(im, (pad,pad), m)
    fr = fr.rotate(angle, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", (fr.width+120, fr.height+120), (0,0,0,0))
    sh.paste((0,0,0,120), (60+18, 60+30), fr.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(28))
    out = Image.new("RGBA", (W,H), (0,0,0,0))
    x, y = (W-sh.width)//2, (H-sh.height)//2
    out.alpha_composite(sh, (x,y)); out.alpha_composite(fr, (x+60, y+60))  # края повёрнутого скрина могут чуть выходить за кадр — так живее
    out.save(path)
    if tgt:  # центр и размер выделенной фразы в координатах итогового кадра 1080×1920 (для лупы)
        import math, json
        bx, by, bw, bh = [v*s for v in tgt]; cx0, cy0 = bx+bw/2+pad, by+bh/2+pad
        fw, fh = im.width+2*pad, im.height+2*pad; rw, rh = fr.size
        th = math.radians(angle); dx, dy = cx0-fw/2, cy0-fh/2
        rx = dx*math.cos(th) + dy*math.sin(th); ry = -dx*math.sin(th) + dy*math.cos(th)
        json.dump({"cx": round(rx+rw/2+x+60), "cy": round(ry+rh/2+y+60), "w": round(bw), "h": round(bh), "angle": angle, "text": ttext, "text_png": tpng},
                  open(path.rsplit(".",1)[0]+".json","w"))
ap = argparse.ArgumentParser(); ap.add_argument("url"); ap.add_argument("out")
ap.add_argument("--sel"); ap.add_argument("--text"); ap.add_argument("--h", type=int, default=1900); ap.add_argument("--wait", type=int, default=2500)
ap.add_argument("--hl", action="store_true"); ap.add_argument("--card", type=float)
asyncio.run(main(ap.parse_args()))
