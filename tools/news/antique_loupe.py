"""Старинная лупа (Дима 10.12: «красивую старинную лупу»): латунная оправа с бусинами и гравировкой, точёная деревянная ручка."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
def _brass(h, w, cx, cy, r0, r1, light=135):
    yy, xx = np.mgrid[0:h, 0:w]; dx, dy = xx-cx, yy-cy; rr = np.hypot(dx, dy); ang = np.degrees(np.arctan2(dy, dx))
    shine = 0.55 + 0.45*np.cos(np.radians(ang + light)); t = (rr-r0)/max(1, r1-r0); prof = 0.75 + 0.25*np.sin(np.pi*np.clip(t,0,1))
    k = (shine*prof)[..., None]
    dark, lite = np.array([92, 58, 18]), np.array([255, 214, 120])
    rgb = dark + (lite-dark)*k; a = ((rr >= r0) & (rr <= r1)).astype(np.uint8)*255
    return Image.fromarray(np.dstack([rgb.clip(0,255).astype(np.uint8), a]), "RGBA")
def make(R, ss=2):
    """→ (картинка RGBA, (ox, oy) центр линзы в картинке, блик RGBA размера линзы 2R×2R)"""
    R2 = R*ss; rim = int(R2*0.17); L = int(R2*1.55)
    S = int(2*(R2+rim) + L*0.75) + 20; c = R2+rim+10
    im = Image.new("RGBA", (S, S), (0,0,0,0))
    # ручка вдоль +x, потом поворот на 45° вниз-вправо
    hw = int(R2*0.16); hand = Image.new("RGBA", (L+40, hw*2+40), (0,0,0,0)); hd = ImageDraw.Draw(hand)
    yy = np.linspace(-1, 1, hw*2)
    for i, y in enumerate(yy):  # дерево: тёмный орех с бликом
        sh = 0.45 + 0.55*max(0, 1-abs(y+0.35)*1.4); col = tuple(int(v) for v in (np.array([58, 30, 14]) + np.array([120, 70, 35])*sh))
        hd.line((int(L*0.22), 20+i, L, 20+i), fill=col+(255,))
    for f in (0.36, 0.52, 0.86):  # точёные кольца
        x = int(L*f); hd.rectangle((x-6, 18, x+6, 22+2*hw), fill=(40, 20, 8, 255))
    hd.ellipse((L-hw, 20, L+hw, 20+2*hw), fill=(96, 52, 22, 255))
    ferr = _brass(2*hw+40, int(L*0.24), 0, hw+20, 0, 10**6, light=90).crop((0, 0, int(L*0.24), 2*hw+40))
    m = Image.new("L", ferr.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 14, ferr.width, ferr.height-14), 10, fill=255); ferr.putalpha(m)
    hand.alpha_composite(ferr, (0, 0))
    hand = hand.rotate(-45, expand=True, resample=Image.BICUBIC)
    hx = c + int((R2+rim*0.6)*math.cos(math.radians(45))) - 20; hy = hx
    sh = Image.new("RGBA", (S, S), (0,0,0,0)); sh.paste((0,0,0,120), (hx+18, hy+26), hand.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(14*ss))
    im.alpha_composite(sh); im.alpha_composite(hand, (hx, hy))
    # оправа
    ring = _brass(S, S, c, c, R2, R2+rim); im.alpha_composite(ring)
    d = ImageDraw.Draw(im)
    d.ellipse((c-R2-rim, c-R2-rim, c+R2+rim, c+R2+rim), outline=(70, 42, 10, 255), width=3*ss)
    d.ellipse((c-R2, c-R2, c+R2, c+R2), outline=(60, 36, 8, 255), width=4*ss)
    d.ellipse((c-R2-6*ss, c-R2-6*ss, c+R2+6*ss, c+R2+6*ss), outline=(255, 230, 160, 200), width=2*ss)
    br = rim*0.22; rm = R2+rim*0.55
    for k in range(40):  # бусины-гравировка
        a = 2*math.pi*k/40; x, y = c+rm*math.cos(a), c+rm*math.sin(a)
        lit = 0.5+0.5*math.cos(a+math.radians(135))
        d.ellipse((x-br, y-br, x+br, y+br), fill=(int(120+120*lit), int(78+110*lit), int(22+70*lit), 255), outline=(70, 42, 10, 255), width=max(1, ss))
    # блик на стекле
    gl = Image.new("RGBA", (2*R2, 2*R2), (0,0,0,0)); gd = ImageDraw.Draw(gl)
    gd.arc((int(R2*0.18), int(R2*0.18), int(R2*1.82), int(R2*1.82)), 200, 250, fill=(255, 255, 255, 150), width=int(R2*0.07))
    gd.ellipse((int(R2*0.42), int(R2*0.38), int(R2*0.56), int(R2*0.52)), fill=(255, 255, 255, 110))
    gl = gl.filter(ImageFilter.GaussianBlur(3*ss))
    im = im.resize((S//ss, S//ss), Image.LANCZOS); gl = gl.resize((2*R, 2*R), Image.LANCZOS)
    return im, (c//ss, c//ss), gl
