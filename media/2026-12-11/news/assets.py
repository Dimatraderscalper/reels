import json, urllib.request, glob, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont, ImageFilter
d=json.load(urllib.request.urlopen("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=30"))
o=[float(k[1]) for k in d];h=[float(k[2]) for k in d];l=[float(k[3]) for k in d];c=[float(k[4]) for k in d]
fig,ax=plt.subplots(figsize=(9.2,9.0),dpi=100); fig.patch.set_alpha(0); ax.set_facecolor("#ffffff")
for i in range(len(d)):
    col="#17a868" if c[i]>=o[i] else "#e5384f"
    ax.plot([i,i],[l[i],h[i]],color=col,lw=2.2); ax.add_patch(plt.Rectangle((i-.33,min(o[i],c[i])),.66,max(abs(c[i]-o[i]),25),color=col))
lo=min(l); li=l.index(lo); hi=max(h); hi_i=h.index(hi)
ax.axhline(lo,color="#e5384f",ls="--",lw=2)
ax.annotate("ЛОЙ 46 211",xy=(li,lo),xytext=(li-12,lo-330),fontsize=30,fontweight="bold",color="#e5384f",arrowprops=dict(arrowstyle="-|>",color="#e5384f",lw=4))
ax.annotate("49 199",xy=(hi_i,hi),xytext=(hi_i+2,hi+120),fontsize=22,color="#333")
ax.set_ylim(lo-600,hi+350); ax.set_xticks([]); ax.tick_params(labelsize=17)
for s in ax.spines.values(): s.set_visible(False)
ax.grid(axis="y",color="#eee"); fig.tight_layout(); fig.savefig("chart_raw.png",transparent=False,facecolor="white"); plt.close(fig)
FB=glob.glob("/usr/share/fonts/**/FiraSans-Black.ttf",recursive=True) or glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf",recursive=True)
F=lambda s:ImageFont.truetype(FB[0],s)
def card(inner,title,angle,out,sub=None):
    W,H=1080,1920; cw=1000; ch=inner.height+250
    im=Image.new("RGBA",(cw,ch),(0,0,0,0)); dr=ImageDraw.Draw(im)
    dr.rounded_rectangle((0,0,cw-1,ch-1),44,fill=(255,255,255,255))
    dr.rectangle((0,0,cw,16),fill=(255,214,0,255)) if False else None
    dr.text((44,34),title,font=F(52),fill=(18,18,22,255))
    if sub: dr.text((44,104),sub,font=F(34),fill=(110,110,120,255))
    im.paste(inner.convert("RGBA"),(40,190))
    im=im.rotate(angle,expand=True,resample=Image.BICUBIC)
    sh=Image.new("RGBA",(im.width+120,im.height+120),(0,0,0,0)); sh.paste((0,0,0,130),(78,90),im.split()[3]); sh=sh.filter(ImageFilter.GaussianBlur(26))
    out_=Image.new("RGBA",(W,H),(0,0,0,0)); x=(W-sh.width)//2; y=(H-sh.height)//2
    out_.alpha_composite(sh,(x,y)); out_.alpha_composite(im,(x+60,y+60)); out_.save(out)
ch=Image.open("chart_raw.png").convert("RGB"); ch=ch.resize((920,int(ch.height*920/ch.width)))
card(ch,"BTC/USDT · Binance · 1 час","-3".__class__ and 3.5,"chart_card.png","10–11 декабря 2026 · данные Binance")
# вопрос
Q=Image.new("RGBA",(1080,1920),(0,0,0,0)); dq=ImageDraw.Draw(Q)
lines=["СТРАШНО","ИЛИ ПОРА","БРАТЬ?"]; cols=[(255,255,255),(255,214,0),(255,255,255)]
y=640
for t,cl in zip(lines,cols):
    f=F(190); w=dq.textlength(t,font=f)
    for k in range(10,0,-1): dq.text(((1080-w)/2+k,y+k),t,font=f,fill=(0,0,0,200))
    dq.text(((1080-w)/2,y),t,font=f,fill=cl+(255,)); y+=235
dq.rounded_rectangle((120,1420,960,1560),40,fill=(255,214,0,255))
f=F(62); t="ПИШИТЕ В КОММЕНТЫ 👇".replace(" 👇",""); w=dq.textlength(t,font=f); dq.text(((1080-w)/2,1458),t,font=f,fill=(18,18,22,255))
Q.save("question.png")
# плашка темы
P=Image.new("RGBA",(1080,1920),(0,0,0,0)); dp=ImageDraw.Draw(P); t="НОВОСТИ ДНЯ · КОРОЧЕ"; f=F(40); w=dp.textlength(t,font=f)
dp.rounded_rectangle((540-w/2-34,70,540+w/2+34,142),36,fill=(255,214,0,255)); dp.text((540-w/2,80),t,font=f,fill=(18,18,22,255)); P.save("pill.png")
# обложка
C=Image.new("RGB",(1080,1920)); px=C.load()
for yy in range(1920):
    for xx in range(0,1080):
        t=(yy/1920*.7+xx/1080*.3); px[xx,yy]=(int(255*(1-t)+120*t),int(120*(1-t)+90*t),int(150*(1-t)+255*t))
C=C.convert("RGBA"); dc=ImageDraw.Draw(C)
def big(t,y,s,cl):
    f=F(s); w=dc.textlength(t,font=f)
    for k in range(12,0,-1): dc.text(((1080-w)/2+k,y+k),t,font=f,fill=(30,20,60,230))
    dc.text(((1080-w)/2,y),t,font=f,fill=cl)
big("БИТОК",230,250,(255,255,255,255)); big("СЛИЛИ ДО",520,190,(255,236,60,255)); big("МИНИМУМА:",760,150,(255,255,255,255))
big("46 211",1010,290,(255,255,255,255)); big("ЭТО ДНО?",1380,170,(255,236,60,255))
C.convert("RGB").save("cover.png")
