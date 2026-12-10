#!/usr/bin/env python3
"""Текст со скрина выезжает вперёд под тем же углом, что и скрин (Дима 11.12: «именно текст красиво чтобы вылазил…
как боком стоит скрин, так и текст боком вылазит; следующий скрин другим боком и текст так же другим боком»).
python3 tools/news/text_pop.py card.png card.json out.webm [--dur 3.5] [--text "своя фраза"] [--size 92]
card.png/json — из shot.py --card ... --text ... (json: центр фразы, угол скрина, настоящий текст со страницы)."""
import sys, json, math, argparse, subprocess, tempfile, glob, textwrap
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont
ap=argparse.ArgumentParser(); ap.add_argument("card"); ap.add_argument("meta"); ap.add_argument("out")
ap.add_argument("--dur",type=float,default=3.5); ap.add_argument("--text"); ap.add_argument("--size",type=int,default=92)
a=ap.parse_args(); fps=30
card=Image.open(a.card).convert("RGBA"); W,H=card.size; m=json.load(open(a.meta)); ang=m.get("angle",0)
txt=(a.text or m.get("text") or "").replace("\n"," ").strip()
if len(txt)>95: txt=txt[:95].rsplit(" ",1)[0]+"…"
FB=next(iter(glob.glob("/usr/share/fonts/**/FiraSans-Black.ttf",recursive=True)),None) or next(iter(glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf",recursive=True)))
font=ImageFont.truetype(FB,a.size)
lines=textwrap.wrap(txt, width=max(8,int(900/(a.size*0.55))))
lh=int(a.size*1.22); pad=26; d0=ImageDraw.Draw(Image.new("RGB",(10,10)))
tw=max(d0.textlength(l,font=font) for l in lines); th=lh*len(lines)
T=Image.new("RGBA",(int(tw+2*pad+40),int(th+2*pad+40)),(0,0,0,0)); d=ImageDraw.Draw(T)
for i,l in enumerate(lines):  # жёлтый маркер под каждой строкой
    w=d.textlength(l,font=font); y=pad+i*lh
    d.rounded_rectangle((pad-14,y+int(a.size*0.12),pad+w+14,y+lh-4),18,fill=(255,214,0,255))
ext=Image.new("RGBA",T.size,(0,0,0,0)); de=ImageDraw.Draw(ext)
for i,l in enumerate(lines):
    for k in range(9,0,-1):  # объём: слои вниз-вправо
        de.text((pad+k*0.9,pad+i*lh+k),l,font=font,fill=(120,80,0,255))
T.alpha_composite(ext)
for i,l in enumerate(lines): d.text((pad,pad+i*lh),l,font=font,fill=(18,18,22,255))
if m.get("text_png") and not a.text:  # текст КАК ЕСТЬ со страницы: свой шрифт и цвет, без фона и выделения
    T=Image.open(m["text_png"]).convert("RGBA"); bb=T.getbbox()
    if bb: T=T.crop(bb)
    lim=int(T.width*0.42)  # длинный пост — берём первые строки, режем по пустой строке между строками текста
    if T.height>lim:
        al=T.split()[3]; rows=[sum(al.crop((0,y,T.width,y+1)).getdata()) for y in range(T.height)]
        cut=next((y for y in range(lim,T.height) if rows[y]==0), None) or next((y for y in range(lim,0,-1) if rows[y]==0), lim)
        T=T.crop((0,0,T.width,cut)); bb=T.getbbox(); T=T.crop(bb) if bb else T
    T=T.resize((960, int(T.height*960/T.width)), Image.LANCZOS)
T=T.rotate(ang,expand=True,resample=Image.BICUBIC)
sh=Image.new("RGBA",T.size,(0,0,0,0)); sh.paste((0,0,0,110),(0,0),T.split()[3]); sh=sh.filter(ImageFilter.GaussianBlur(10))
scale_to=min(1.0,1000/T.width); s0=max(0.25,min(0.6,m.get("w",400)/max(1,T.width)))
ease=lambda t: 1-(1-max(0,min(1,t)))**3
back=lambda t: 1+2.2*(max(0,min(1,t))-1)**3+1.2*(max(0,min(1,t))-1)**2
tmp=tempfile.mkdtemp(); n=int(a.dur*fps); tx,ty=W/2,H*0.42
for i in range(n):
    t=i/fps; f=Image.new("RGBA",(W,H),(0,0,0,0))
    p=ease((t-0.6)/0.5); pb=back((t-0.6)/0.55) if t>0.6 else 0
    k=(0.85+0.15*ease(t/0.25))*(1-0.08*p); c=card.resize((int(W*k),int(H*k)))
    if p>0:
        c=ImageEnhance.Brightness(c).enhance(1-0.12*p)
        if p>0.05: c=c.filter(ImageFilter.GaussianBlur(7*p))
    c.putalpha(card.resize(c.size).split()[3].point(lambda v: int(v*min(1,t/0.2))))
    f.alpha_composite(c,((W-c.width)//2,(H-c.height)//2))
    if t>0.6:
        s=(s0+(scale_to-s0)*pb); bob=math.sin((t-1.15)*2.4)*7 if t>1.15 else 0
        x=m["cx"]+(tx-m["cx"])*p; y=m["cy"]+(ty-m["cy"])*p+bob
        Ts=T.resize((max(1,int(T.width*s)),max(1,int(T.height*s))),Image.LANCZOS)
        Ss=sh.resize(Ts.size); Ss.putalpha(Ss.split()[3].point(lambda v:int(v*p)))
        f.alpha_composite(Ss,(int(x-Ts.width/2+8),int(y-Ts.height/2+16)))
        Ts.putalpha(Ts.split()[3].point(lambda v:int(v*min(1,(t-0.6)/0.12))))
        f.alpha_composite(Ts,(int(x-Ts.width/2),int(y-Ts.height/2)))
    f.save(f"{tmp}/{i:04d}.png")
subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(fps),"-i",f"{tmp}/%04d.png","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-b:v","4M","-deadline","realtime","-cpu-used","8",a.out],check=True)
print(a.out,n,"кадров | текст:",txt)
