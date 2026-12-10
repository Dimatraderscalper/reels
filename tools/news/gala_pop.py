#!/usr/bin/env python3
"""«Гала»-выезд важного со скрина (Дима 11.12: «убери лупу, пускай как Гала выезжает, вылазит важное»).
python3 tools/news/gala_pop.py card.png card.json out.webm [--dur 3.5] [--w 960] [--y 0.40]
card.png/json — из shot.py --card (json: центр/размер подсвеченной фразы). Выход — webm с прозрачностью 1080×1920, 30 к/с:
0–0.25 с скрин влетает; 0.6–1.1 с подсвеченный кусок вырезается стеклянным окном «Гала», увеличивается и выезжает вперёд,
скрин за ним темнеет и размывается; дальше окно мягко парит."""
import sys, json, math, argparse, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
ap=argparse.ArgumentParser(); ap.add_argument("card"); ap.add_argument("meta"); ap.add_argument("out")
ap.add_argument("--dur",type=float,default=3.5); ap.add_argument("--w",type=int,default=1040); ap.add_argument("--y",type=float,default=0.40)
a=ap.parse_args(); fps=30
card=Image.open(a.card).convert("RGBA"); W,H=card.size; m=json.load(open(a.meta))
ease=lambda t: 1-(1-max(0,min(1,t)))**3
pw,ph=m["w"]+80,m["h"]+70; big=max(pw,ph)+40
crop=card.crop((m["cx"]-big//2,m["cy"]-big//2,m["cx"]+big//2,m["cy"]+big//2)).rotate(-m.get("angle",0),resample=Image.BICUBIC)
piece=crop.crop(((big-pw)//2,(big-ph)//2,(big+pw)//2,(big+ph)//2))
def glass(img, k):
    w,h=img.size; r=int(28/k) if k else 28; b=max(6,int(14/k*1))
    out=Image.new("RGBA",(w+2*b,h+2*b),(0,0,0,0)); d=ImageDraw.Draw(out)
    d.rounded_rectangle((0,0,w+2*b-1,h+2*b-1),r+b,fill=(255,255,255,120),outline=(255,255,255,235),width=3)
    msk=Image.new("L",(w,h),0); ImageDraw.Draw(msk).rounded_rectangle((0,0,w-1,h-1),r,fill=255)
    out.paste(img,(b,b),msk)
    sheen=Image.new("RGBA",out.size,(0,0,0,0)); sd=ImageDraw.Draw(sheen)
    sd.polygon([(0,0),(out.width*0.55,0),(out.width*0.25,out.height),(0,out.height)],fill=(255,255,255,38))
    out.alpha_composite(sheen); return out
tmp=tempfile.mkdtemp(); n=int(a.dur*fps)
tw=a.w; tk=max(1.15,tw/pw); tx,ty=W/2,H*a.y
back=lambda t: 1+2.2*(max(0,min(1,t))-1)**3+1.2*(max(0,min(1,t))-1)**2  # easeOutBack — окно «выпрыгивает»
for i in range(n):
    t=i/fps; f=Image.new("RGBA",(W,H),(0,0,0,0))
    p=ease((t-0.6)/0.5); pb=back((t-0.6)/0.5) if t>0.6 else 0
    k=(0.85+0.15*ease(t/0.25))*(1-0.08*p); c=card.resize((int(W*k),int(H*k)))
    if p>0:
        c=ImageEnhance.Brightness(c).enhance(1-0.35*p)
        if p>0.05: c=c.filter(ImageFilter.GaussianBlur(4*p))
    c.putalpha(card.resize(c.size).split()[3].point(lambda v: int(v*min(1,t/0.2))))
    f.alpha_composite(c,((W-c.width)//2,(H-c.height)//2))
    if p>0:
        s=1+(tk-1)*pb; bob=math.sin((t-1.1)*2.4)*8 if t>1.1 else 0
        x=m["cx"]+(tx-m["cx"])*p; y=m["cy"]+(ty-m["cy"])*p+bob
        g=glass(piece.resize((int(pw*s),int(ph*s)),Image.LANCZOS), s)
        sh=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle(
            (x-g.width/2+10, y-g.height/2+30*p, x+g.width/2+10, y+g.height/2+30*p+10), 40, fill=(0,0,0,int(140*p)))
        f.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
        glow=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(glow).rounded_rectangle(
            (x-g.width/2-10,y-g.height/2-10,x+g.width/2+10,y+g.height/2+10),44,outline=(255,255,255,int(150*p)),width=10)
        f.alpha_composite(glow.filter(ImageFilter.GaussianBlur(12)))
        f.alpha_composite(g,(int(x-g.width/2),int(y-g.height/2)))
    f.save(f"{tmp}/{i:04d}.png")
subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(fps),"-i",f"{tmp}/%04d.png","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-b:v","4M","-deadline","realtime","-cpu-used","8",a.out],check=True)
print(a.out,n,"кадров")
