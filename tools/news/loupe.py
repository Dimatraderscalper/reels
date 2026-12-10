#!/usr/bin/env python3
"""Эффект «Лупа» по скрину-пруфу (Дима 10.12: «лупа появляется и красиво выделяет важное»).
python3 tools/news/loupe.py card.png card.json out.webm [--dur 2.6] [--zoom 1.9] [--r 190] [--from br|bl|tr|tl]
card.png/json — из shot.py --card (json: центр выделенной фразы). Выход — webm с прозрачностью 1080×1920, 30 к/с:
0–0.25 с скрин влетает (масштаб 0.85→1), 0.35–0.85 с лупа въезжает к фразе, дальше держит и увеличивает её."""
import sys, json, math, argparse, subprocess, os, tempfile
from PIL import Image, ImageDraw, ImageFilter
ap=argparse.ArgumentParser(); ap.add_argument("card"); ap.add_argument("meta"); ap.add_argument("out")
ap.add_argument("--dur",type=float,default=2.6); ap.add_argument("--zoom",type=float,default=1.9)
ap.add_argument("--r",type=int,default=190); ap.add_argument("--from",dest="frm",default="br")
a=ap.parse_args()
card=Image.open(a.card).convert("RGBA"); m=json.load(open(a.meta)); W,H=card.size; R=a.r; fps=30
ease=lambda t: 1-(1-max(0,min(1,t)))**3
sx,sy={"br":(W+R,H*0.85),"bl":(-R,H*0.85),"tr":(W+R,H*0.15),"tl":(-R,H*0.15)}[a.frm]
tx,ty=m["cx"],m["cy"]
vis=2*R/a.zoom*0.9
if m.get("w",0)>vis:  # длинная фраза — лупа на её начало
    off=m["w"]/2-vis/2; th=math.radians(m.get("angle",0)); tx-=off*math.cos(th); ty+=off*math.sin(th)
rim=Image.new("RGBA",(2*R+60,2*R+60),(0,0,0,0)); d=ImageDraw.Draw(rim)
d.ellipse((30,30,30+2*R,30+2*R),outline=(255,255,255,255),width=14); d.ellipse((44,44,16+2*R,16+2*R),outline=(255,196,0,255),width=6)
mask=Image.new("L",(2*R,2*R),0); ImageDraw.Draw(mask).ellipse((0,0,2*R,2*R),fill=255)
tmp=tempfile.mkdtemp(); n=int(a.dur*fps)
for i in range(n):
    t=i/fps; f=Image.new("RGBA",(W,H),(0,0,0,0))
    k=0.85+0.15*ease(t/0.25); c=card.resize((int(W*k),int(H*k)))
    c.putalpha(c.split()[3].point(lambda v: int(v*min(1,t/0.2))))
    f.alpha_composite(c,((W-c.width)//2,(H-c.height)//2))
    p=ease((t-0.35)/0.5)
    if t>0.35:
        x=sx+(tx-sx)*p; y=sy+(ty-sy)*p + (math.sin(t*2.2)*6 if p>=1 else 0)
        z=1+(a.zoom-1)*ease((t-0.6)/0.4)
        src=f.crop((int(x-R/z),int(y-R/z),int(x+R/z),int(y+R/z))).resize((2*R,2*R),Image.LANCZOS)
        lens=Image.new("RGBA",(2*R,2*R),(255,255,255,255)); lens.alpha_composite(src); lens.putalpha(mask)
        sh=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sh).ellipse((x-R+14,y-R+22,x+R+14,y+R+22),fill=(0,0,0,110))
        f.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
        hx,hy=x+R*0.72,y+R*0.72; ImageDraw.Draw(f).line((hx,hy,hx+R*0.75,hy+R*0.75),fill=(40,40,45,255),width=34)
        ImageDraw.Draw(f).line((hx,hy,hx+R*0.3,hy+R*0.3),fill=(255,196,0,255),width=34)
        f.alpha_composite(lens,(int(x-R),int(y-R))); f.alpha_composite(rim,(int(x-R-30),int(y-R-30)))
    f.save(f"{tmp}/{i:04d}.png")
subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate",str(fps),"-i",f"{tmp}/%04d.png","-c:v","libvpx-vp9","-pix_fmt","yuva420p","-b:v","4M","-deadline","realtime","-cpu-used","8",a.out],check=True)
print(a.out, n, "кадров")
