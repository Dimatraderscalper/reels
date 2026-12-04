#!/usr/bin/env python3
"""Карусель «древняя книга» для Instagram Димы (1080×1350, 3–4 слайда).

Дима 01.12.2026: «2 раза в неделю вечером делай карусели, реальные слова, всё красиво, про психологию, про графики,
про трейдинг… проверяй на сто раз и перевод, и правильность написанного, и достоверность, карусель из 3–4 слайдов».
И: «меняй каждый раз образ книги старинной, не одну и ту же» → 12 разных образов (THEMES), подряд не повторять.

python3 make.py carousel.json OUTDIR   → OUTDIR/slide1.jpg … slideN.jpg + OUTDIR/sheet.jpg (лист для проверки)
Код выхода 2 = текст не влез (шрифт ужался слишком сильно) → сократи текст/раздели на слайды.

carousel.json:
{
  "theme": "scroll|folio|manuscript|birch|ledger|gazette|washi|letter|typewriter|papyrus|lubok|oldrus",
  "seed": 123,
  "dateline": "НЬЮ-ЙОРК · 1902",            # (необяз.) для газеты; иначе берётся kicker обложки
  "slides": [
    {"type": "cover", "kicker": "АМСТЕРДАМ · 1688", "title": "Смятение|смятений", "sub": "…", "seal": "1688"},
    {"type": "quote", "num": "ПРАВИЛО I", "text": "…", "src": "— Хосе де ла Вега, «Смятение смятений», 1688",
       "note": "по-нашему: …", "sketch": "candles|up|down|scales|eye|hourglass|none"},
    {"type": "figure", "num": "ГРАФИК ИЗ КНИГИ", "img": "fig1.png",            # реальный скан рисунка из книги (только обрезан)
       "caption": "Рис. 12 из книги …, 1930, с. 45", "explain": "что на графике (1–2 фразы)",
       "callouts": [{"x": 0.55, "y": 0.62, "text": "пробой", "dx": -0.18, "dy": 0.12, "circle": 0.05}]},   # x,y — доли рисунка
    {"type": "explain", "num": "ЧТО ТУТ ПРОИСХОДИТ", "points": ["…", "…", "…"], "note": "…", "sketch": "up"},   # наше пояснение, не цитата
    {"type": "end", "text": "А ты какое правило нарушаешь чаще всего?", "sub": "сохрани себе — перечитаешь перед сделкой"}
  ]
}
Текст цитат — современная орфография. Церковнославянские шрифты (Shafarik, Monomakh, Ponomar) НЕ использовать: в них «Н» похожа на N, «ч» на «у» — читается как опечатка. Декоративные слова с «ъ» (АРХИВЪ ТРЕЙДЕРА) зашиты в код и проверены.
"""
import html, json, os, random, subprocess, sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
FONTDIR = os.path.join(HERE, "fonts")
GF = "https://raw.githubusercontent.com/google/fonts/main/"
FONTS = [  # family, file, extra descriptor, путь в google/fonts (для докачки)
    ("Ruslan", "RuslanDisplay-Regular.ttf", "", "ofl/ruslandisplay/RuslanDisplay-Regular.ttf"),
    ("Old", "OldStandard-Regular.ttf", "", "ofl/oldstandardtt/OldStandard-Regular.ttf"),
    ("Old", "OldStandard-Italic.ttf", "font-style:italic;", "ofl/oldstandardtt/OldStandard-Italic.ttf"),
    ("Old", "OldStandard-Bold.ttf", "font-weight:bold;", "ofl/oldstandardtt/OldStandard-Bold.ttf"),
    ("Hand", "BadScript-Regular.ttf", "", "ofl/badscript/BadScript-Regular.ttf"),
    ("Marck", "MarckScript-Regular.ttf", "", "ofl/marckscript/MarckScript-Regular.ttf"),
    ("Caveat", "Caveat.ttf", "font-weight:400 700;", "ofl/caveat/Caveat%5Bwght%5D.ttf"),
    ("Garamond", "EBGaramond.ttf", "font-weight:400 800;", "ofl/ebgaramond/EBGaramond%5Bwght%5D.ttf"),
    ("Garamond", "EBGaramond-Italic.ttf", "font-style:italic;font-weight:400 800;", "ofl/ebgaramond/EBGaramond-Italic%5Bwght%5D.ttf"),
    ("Yeseva", "YesevaOne-Regular.ttf", "", "ofl/yesevaone/YesevaOne-Regular.ttf"),
    ("Kurale", "Kurale-Regular.ttf", "", "ofl/kurale/Kurale-Regular.ttf"),
    ("Alice", "Alice-Regular.ttf", "", "ofl/alice/Alice-Regular.ttf"),
    ("Prata", "Prata-Regular.ttf", "", "ofl/prata/Prata-Regular.ttf"),
    ("Playfair", "PlayfairDisplay.ttf", "font-weight:400 900;", "ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf"),
    ("CormSC", "CormorantSC-Bold.ttf", "", "ofl/cormorantsc/CormorantSC-Bold.ttf"),
    ("Vibes", "GreatVibes-Regular.ttf", "", "ofl/greatvibes/GreatVibes-Regular.ttf"),
    ("Mono", "PTM55FT.ttf", "", "ofl/ptmono/PTM55FT.ttf"),
    ("Philo", "Philosopher-Regular.ttf", "", "ofl/philosopher/Philosopher-Regular.ttf"),
    ("Philo", "Philosopher-Bold.ttf", "font-weight:bold;", "ofl/philosopher/Philosopher-Bold.ttf"),
    ("Alegreya", "Alegreya.ttf", "font-weight:400 900;", "ofl/alegreya/Alegreya%5Bwght%5D.ttf"),
    ("Alegreya", "Alegreya-Italic.ttf", "font-style:italic;font-weight:400 900;", "ofl/alegreya/Alegreya-Italic%5Bwght%5D.ttf"),
    ("AlegSC", "AlegreyaSC-Bold.ttf", "", "ofl/alegreyasc/AlegreyaSC-Bold.ttf"),
]


def ensure_fonts():
    os.makedirs(FONTDIR, exist_ok=True)
    for _, f, _, path in FONTS:
        p = os.path.join(FONTDIR, f)
        if not os.path.exists(p):
            subprocess.run(["curl", "-sfL", "-o", p, GF + path], check=True)


E = html.escape
ARROW = ('<svg viewBox="0 0 64 26"><path d="M3 13 H56 M44 3 L59 13 L44 23" fill="none" stroke="currentColor" '
         'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
T = lambda s, **kw: Template(s).safe_substitute(**kw)

SKETCH = {
    "candles": '<g stroke="INK" stroke-width="4" fill="none" stroke-linecap="round" opacity=".85"><line x1="40" y1="60" x2="40" y2="200"/><rect x="28" y="95" width="24" height="70" fill="RED"/><line x1="95" y1="40" x2="95" y2="170"/><rect x="83" y="60" width="24" height="80"/><line x1="150" y1="20" x2="150" y2="150"/><rect x="138" y="35" width="24" height="75"/><line x1="205" y1="70" x2="205" y2="220"/><rect x="193" y="90" width="24" height="90" fill="RED"/></g>',
    "up": '<g stroke="INK" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".85"><path d="M20 220 L80 160 L120 185 L190 90 L235 40"/><path d="M200 40 L235 40 L235 75" stroke="RED"/></g>',
    "down": '<g stroke="INK" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".85"><path d="M20 40 L80 100 L120 75 L190 170 L235 220"/><path d="M200 220 L235 220 L235 185" stroke="RED"/></g>',
    "scales": '<g stroke="INK" stroke-width="4" fill="none" stroke-linecap="round" opacity=".85"><line x1="130" y1="30" x2="130" y2="220"/><line x1="70" y1="225" x2="190" y2="225"/><line x1="40" y1="70" x2="220" y2="55"/><path d="M40 70 L15 140 L65 140 Z"/><path d="M220 55 L195 125 L245 125 Z" stroke="RED"/><circle cx="130" cy="30" r="8" fill="INK"/></g>',
    "eye": '<g stroke="INK" stroke-width="4" fill="none" stroke-linecap="round" opacity=".85"><path d="M15 130 Q130 30 245 130 Q130 230 15 130 Z"/><circle cx="130" cy="130" r="40"/><circle cx="130" cy="130" r="14" fill="RED" stroke="RED"/></g>',
    "hourglass": '<g stroke="INK" stroke-width="4" fill="none" stroke-linecap="round" opacity=".85"><line x1="60" y1="30" x2="200" y2="30"/><line x1="60" y1="230" x2="200" y2="230"/><path d="M75 30 C75 100 125 110 130 130 C135 110 185 100 185 30"/><path d="M75 230 C75 160 125 150 130 130 C135 150 185 160 185 230"/><path d="M100 230 Q130 190 160 230 Z" fill="RED" stroke="RED"/></g>',
}

# ─────────────────────────────── образы книги ───────────────────────────────
# Каждый образ: фон стола, лист, шрифты, цвета, декор. Подряд не повторять (см. задачу).
THEMES = {
    "scroll": dict(  # обгоревший пергамент
        name="обгоревший пергамент", bg="repeating-linear-gradient(92deg,#1e130b 0 14px,#24170d 14px 22px,#1a1009 22px 40px)",
        L=70, T=80, W=940, H=1190, rot=0, PX=100, PT=115, paper="#e2cc98", edge="#2a1305", burn=38,
        title="Ruslan", tw="normal", TS=2.35, body="Old", BS=48, LH=1.45, capf="Ruslan", CS=3.7, numf="Ruslan", NS=54,
        small="Old", notef=["Hand", "Marck"], ink="#2b190c", red="#8e1d12", rule="#5a3518", handle="rgba(240,215,170,.8)"),
    "folio": dict(  # страница кожаного фолианта
        name="кожаный фолиант", bg="radial-gradient(ellipse at 50% 40%,#5a2c17,#2a120a 72%)",
        L=95, T=70, W=900, H=1210, rot=0, PX=105, PT=150, paper="#eee1bf", edge="#6b4a26", burn=0,
        title="Yeseva", tw="normal", TS=2.05, body="Garamond", BS=50, LH=1.42, capf="Yeseva", CS=3.4, numf="CormSC", NS=50,
        small="Garamond", notef=["Marck", "Hand"], ink="#2a1c10", red="#7e1a12", rule="#7a5a32", handle="rgba(230,200,140,.8)"),
    "manuscript": dict(  # рукопись на пергаменте с золотой буквицей
        name="рукопись с золотой буквицей", bg="radial-gradient(ellipse at 50% 40%,#1f2a4a,#0a0f1f 75%)",
        L=80, T=75, W=920, H=1200, rot=0, PX=120, PT=125, paper="#f1e4c3", edge="#8a6a3a", burn=12,
        title="CormSC", tw="normal", TS=2.2, body="Kurale", BS=46, LH=1.5, capf="Playfair", CS=3.3, numf="CormSC", NS=54,
        small="Garamond", notef=["Caveat"], ink="#2a1f16", red="#a3221a", rule="#b8860b", handle="rgba(220,200,150,.8)"),
    "birch": dict(  # берестяная грамота
        name="берестяная грамота", bg="linear-gradient(170deg,#26301d,#0f140b)",
        L=60, T=95, W=960, H=1160, rot=None, PX=95, PT=120, paper="#e7d4b3", edge="#7a5a3a", burn=22,
        title="Kurale", tw="normal", TS=2.3, body="Kurale", BS=48, LH=1.48, capf="Kurale", CS=3.4, numf="Kurale", NS=52,
        small="Kurale", notef=["Caveat"], ink="#45301f", red="#8a2a14", rule="#6b4a2e", handle="rgba(225,215,180,.8)"),
    "ledger": dict(  # купеческая конторская книга
        name="купеческая конторская книга", bg="radial-gradient(ellipse at 50% 40%,#2a4a33,#0e1d13 75%)",
        L=70, T=75, W=940, H=1200, rot=None, PX=0, PT=232, paper="#f3ead3", edge="#8a7a5a", burn=0,
        title="Marck", tw="normal", TS=2.15, body="Marck", BS=52, LH="64px", capf="Vibes", CS=2.6, numf="Old", NS=40,
        small="Old", notef=["Caveat"], ink="#1d2650", red="#9b1c16", rule="#9b1c16", handle="rgba(215,230,210,.8)"),
    "gazette": dict(  # пожелтевшая газета начала XX века
        name="старая биржевая газета", bg="linear-gradient(160deg,#34322d,#151412)",
        L=60, T=65, W=960, H=1220, rot=None, PX=95, PT=268, paper="#e6dcc0", edge="#5a5240", burn=0,
        title="Playfair", tw="900", TS=1.95, body="Old", BS=46, LH=1.45, capf="Playfair", CS=3.4, numf="Playfair", NS=42,
        small="Old", notef=["Hand", "Caveat"], ink="#1d1a14", red="#7a1a12", rule="#1d1a14", handle="rgba(230,225,210,.75)"),
    "washi": dict(  # японский свиток на рисовой бумаге
        name="японский свиток (рисовая бумага)", bg="linear-gradient(180deg,#1a0f0e,#050303)",
        L=110, T=85, W=860, H=1180, rot=0, PX=95, PT=125, paper="#f4eee0", edge="#a89a80", burn=14,
        title="Prata", tw="normal", TS=2.05, body="Alice", BS=46, LH=1.5, capf="Prata", CS=3.2, numf="Prata", NS=44,
        small="Alice", notef=["Caveat"], ink="#1a1714", red="#b3261e", rule="#b3261e", handle="rgba(235,220,200,.75)"),
    "letter": dict(  # старое письмо с сургучом
        name="старое письмо с сургучной печатью", bg="radial-gradient(ellipse at 45% 35%,#4a2e18,#160b05 75%)",
        L=80, T=85, W=920, H=1180, rot=None, PX=100, PT=130, paper="#efe4ca", edge="#7a5a36", burn=8,
        title="Vibes", tw="normal", TS=2.6, body="Garamond", BS=50, LH=1.42, capf="Vibes", CS=3.0, numf="CormSC", NS=48,
        small="Garamond", notef=["Hand", "Marck"], ink="#3a2416", red="#7a1d12", rule="#7a5a36", handle="rgba(240,215,170,.8)", italic=True),
    "typewriter": dict(  # машинописный лист 1920-х
        name="машинописная выписка 1920-х", bg="linear-gradient(160deg,#2f3631,#151a17)",
        L=90, T=70, W=900, H=1210, rot=None, PX=95, PT=135, paper="#f1ebdc", edge="#8a826a", burn=0,
        title="Mono", tw="normal", TS=1.85, body="Mono", BS=42, LH=1.55, capf="Mono", CS=1.0, numf="Mono", NS=38,
        small="Mono", notef=["Caveat", "Hand"], ink="#1b1b1d", red="#b0201a", rule="#1b1b1d", handle="rgba(220,225,220,.75)"),
    # Дима 01.12.2026: «можно ещё папирус добавить, русские народные старые книги древние рваные, чёрно-белые»
    "papyrus": dict(  # египетский папирус: волокна полосами, рваные края, цветной фриз
        name="папирус", bg="radial-gradient(ellipse at 50% 40%,#3d2c17,#120b04 75%)",
        L=70, T=80, W=940, H=1190, rot=None, PX=105, PT=150, paper="#d8bd84", edge="#6b4a1e", burn=24,
        title="Philo", tw="bold", TS=1.95, body="Alegreya", BS=48, LH=1.45, capf="Philo", CS=3.4, numf="AlegSC", NS=50,
        small="Alegreya", notef=["Caveat", "Hand"], ink="#2e1d0c", red="#9a2f14", rule="#7a5320", handle="rgba(235,210,160,.8)"),
    "lubok": dict(  # старая русская народная книга (лубок): гравюрная заставка, ручная раскраска, рваный лист
        name="русская народная книга (лубок), рваная", bg="linear-gradient(170deg,#2a1d14,#0f0906)",
        L=70, T=75, W=940, H=1200, rot=None, PX=110, PT=190, paper="#ece0c3", edge="#5a4026", burn=0,
        title="Ruslan", tw="normal", TS=2.2, body="Old", BS=48, LH=1.45, capf="Ruslan", CS=3.6, numf="Ruslan", NS=52,
        small="Old", notef=["Hand", "Marck"], ink="#1b130d", red="#b3261e", rule="#1b130d", handle="rgba(235,215,180,.8)", torn=True),
    "oldrus": dict(  # чёрно-белая старопечатная русская страница, рваная
        name="старопечатная русская книга, чёрно-белая, рваная", bg="linear-gradient(165deg,#2c2c2c,#0d0d0d)",
        L=70, T=75, W=940, H=1200, rot=None, PX=110, PT=190, paper="#e9e6de", edge="#555555", burn=0,
        title="Kurale", tw="normal", TS=2.3, body="Old", BS=48, LH=1.45, capf="Kurale", CS=3.6, numf="Kurale", NS=52,
        small="Old", notef=["Caveat"], ink="#141414", red="#5a1410", rule="#141414", handle="rgba(225,225,225,.75)", torn=True, bw=True),
}


def theme_extra_css(k, t, r):
    """Особый CSS каждого образа."""
    gold = "linear-gradient(135deg,#f9e79a,#c9971c 45%,#8a6212 70%,#f3d77a)"
    if k == "scroll":
        return """.paper{border-radius:6px;filter:url(#burn);box-shadow:inset 0 0 120px rgba(90,50,15,.75),0 20px 60px rgba(0,0,0,.5)}"""
    if k == "folio":
        return """.paper{border-radius:2px 6px 6px 2px;box-shadow:inset 26px 0 40px -10px rgba(60,30,10,.55),inset 0 0 70px rgba(110,70,30,.4),
  3px 2px 0 #e2d3ad,6px 4px 0 #cfbd93,9px 6px 0 #e0cfa6,12px 8px 0 #bba77c,15px 10px 0 #d6c49a,18px 12px 0 #a8946a,0 30px 60px rgba(0,0,0,.6)}
.frame{position:absolute;inset:44px;border:2px solid #7a5a32;opacity:.55} .frame2{position:absolute;inset:54px;border:1px solid #7a5a32;opacity:.45}
.rh{position:absolute;top:78px;left:0;right:0;text-align:center;font-family:Garamond;font-style:italic;font-size:28px;letter-spacing:.12em;opacity:.7}
.slide::after{content:"";position:absolute;inset:22px;border:2px solid rgba(201,162,77,.35);box-shadow:0 0 0 8px rgba(0,0,0,.08),inset 0 0 0 6px rgba(201,162,77,.12);pointer-events:none}
.pg::before{content:"— "} .pg::after{content:" —"}"""
    if k == "manuscript":
        return f""".paper{{filter:url(#burn);box-shadow:inset 0 0 90px rgba(140,100,40,.45),0 25px 60px rgba(0,0,0,.6)}}
.cap{{float:left;width:2.75em;height:2.75em;font-size:1em;margin:.12em .35em .05em 0;box-sizing:border-box;background:#1d3a8a;border:6px solid #c9971c;box-shadow:inset 0 0 0 3px #f3d77a,inset 0 0 30px rgba(0,0,0,.35);
  display:flex;align-items:center;justify-content:center;line-height:1}}
.cap b{{font-family:Playfair;font-weight:900;font-size:2.2em;background:{gold};-webkit-background-clip:text;background-clip:text;color:transparent;transform:translateY(.04em)}}
.rule{{background:linear-gradient(90deg,transparent,#c9971c,transparent)}} .rule::after{{background:#1d3a8a;box-shadow:0 0 0 3px #c9971c}}
h1{{color:$red}} h1 .red{{color:#1d3a8a}}
.ill{{position:absolute;inset:34px;border:5px solid transparent;border-image:{gold} 1;opacity:.9}}
.ill2{{position:absolute;inset:48px;border:2px solid #a3221a;opacity:.55}}
.knot{{position:absolute;width:34px;height:34px;border-radius:50%;background:#1d3a8a;box-shadow:0 0 0 5px #c9971c,0 0 0 8px #a3221a}}"""
    if k == "birch":
        return """.paper{filter:url(#burn);border-radius:30px 18px 26px 22px;box-shadow:inset 0 46px 40px -24px rgba(110,70,40,.55),inset 0 -46px 40px -24px rgba(110,70,40,.55),inset 0 0 60px rgba(120,80,40,.35),0 25px 60px rgba(0,0,0,.6)}
.ink{text-shadow:1px 1px 0 rgba(255,246,228,.65),-1px -1px 0 rgba(70,40,20,.3)}"""
    if k == "ledger":
        return """.paper{box-shadow:inset 0 0 70px rgba(120,100,60,.35),0 25px 60px rgba(0,0,0,.6)}
.box{left:178px;right:262px}
.ruled{position:absolute;left:0;right:0;top:200px;bottom:60px;background:repeating-linear-gradient(180deg,transparent 0 62px,rgba(60,95,170,.38) 62px 64px)}
.vl{position:absolute;top:120px;bottom:60px;width:2px;background:rgba(170,30,25,.55)}
.lh{position:absolute;top:140px;font-family:Old;font-size:24px;color:#6a5a3a;letter-spacing:.06em}
.topband{position:absolute;left:0;right:0;top:120px;height:2px;background:rgba(170,30,25,.55)}
.text .cap{margin-top:-.05em}
h1{text-align:left} .kicker,.sub{text-align:left} .rule{margin:.4em 0;background:rgba(155,28,22,.6);height:2px} .rule::after{display:none}
.endq,.endsub{text-align:left}"""
    if k == "gazette":
        return """.paper{box-shadow:inset 0 0 80px rgba(120,95,50,.4),0 25px 60px rgba(0,0,0,.6)}
.crease{position:absolute;inset:0;background:linear-gradient(90deg,transparent 49.4%,rgba(0,0,0,.10) 49.8%,rgba(255,255,255,.35) 50.2%,transparent 50.8%),linear-gradient(180deg,transparent 49.5%,rgba(0,0,0,.08) 49.85%,rgba(255,255,255,.3) 50.15%,transparent 50.6%)}
.dots{position:absolute;inset:0;background-image:radial-gradient(rgba(30,25,15,.10) 1px,transparent 1.4px);background-size:6px 6px;mix-blend-mode:multiply}
.mast{position:absolute;left:60px;right:60px;top:58px;text-align:center;color:$ink}
.mt{font-family:Playfair;font-weight:900;font-size:76px;letter-spacing:.01em;line-height:1;white-space:nowrap}
.cover-kicker-hide .kicker{display:none}
.mr1{height:6px;background:$ink;margin-top:22px} .mr2{height:2px;background:$ink;margin-top:4px}
.ml{display:flex;justify-content:space-between;font-family:Old;font-size:24px;padding:10px 4px;letter-spacing:.08em}
.mr3{height:2px;background:$ink} .mr4{height:6px;background:$ink;margin-top:4px}
.rule{background:$ink;height:2px;margin:.5em 0} .rule::after{display:none}
h1{line-height:1.02;letter-spacing:-.01em}"""
    if k == "washi":
        return """.paper{filter:url(#burn);box-shadow:inset 0 0 60px rgba(150,120,70,.25),0 25px 60px rgba(0,0,0,.7)}
.rod{position:absolute;left:-34px;right:-34px;height:36px;border-radius:18px;background:linear-gradient(180deg,#6a4426,#2a160a 60%,#120803);box-shadow:0 6px 14px rgba(0,0,0,.6)}
.rod::before,.rod::after{content:"";position:absolute;top:-4px;width:30px;height:44px;border-radius:9px;background:linear-gradient(180deg,#f0cf74,#8a6212 70%,#5a3e0a)}
.rod::before{left:-6px} .rod::after{right:-6px}
.hanko{position:absolute;width:150px;height:150px;border:8px solid #b3261e;border-radius:12px;color:#b3261e;box-sizing:border-box;
  font-family:'Noto Serif CJK JP','Noto Serif CJK SC',serif;font-weight:700;font-size:56px;line-height:1;writing-mode:vertical-rl;
  display:flex;align-items:center;justify-content:center;letter-spacing:2px;opacity:.88;filter:url(#stamp)}
.brush{position:absolute;left:52px;top:150px;bottom:150px;width:10px;border-radius:6px;background:#b3261e;opacity:.75;filter:url(#brushf)}
.num{letter-spacing:.3em}"""
    if k == "letter":
        return """.paper{filter:url(#burn);box-shadow:inset 0 0 90px rgba(120,80,40,.4),0 25px 60px rgba(0,0,0,.6)}
.fold{position:absolute;inset:0;background:
 linear-gradient(180deg,transparent 32.6%,rgba(90,60,30,.16) 33.2%,rgba(255,250,235,.55) 33.5%,transparent 34.4%),
 linear-gradient(180deg,transparent 65.8%,rgba(90,60,30,.16) 66.4%,rgba(255,250,235,.55) 66.7%,transparent 67.6%),
 linear-gradient(180deg,rgba(120,90,50,.07) 0 33.3%,transparent 33.3% 66.6%,rgba(120,90,50,.05) 66.6%)}
.text{font-style:italic} .src{font-style:italic}"""
    if k == "typewriter":
        return """.paper{box-shadow:inset 0 0 50px rgba(150,130,90,.3),0 25px 60px rgba(0,0,0,.6)}
.ink{filter:url(#typef)} .ink .box{text-shadow:0 0 .6px rgba(0,0,0,.6)}
h1{text-transform:uppercase;letter-spacing:.08em;text-align:left} .kicker,.sub,.endq,.endsub{text-align:left}
h1::after{content:"";display:block;margin-top:.25em;border-bottom:3px dashed $ink;opacity:.7}
.cap{float:none;font-size:1em;line-height:inherit;margin:0;color:$red}
.num{text-align:left} .rule{background:none;border-top:3px dashed $ink;height:0;margin:.6em 0;opacity:.6} .rule::after{display:none}
.stamp{position:absolute;border:7px double #b0201a;color:#b0201a;font-family:Mono;font-size:44px;padding:8px 22px;letter-spacing:.12em;opacity:.8;filter:url(#stamp)}"""
    if k == "papyrus":
        return """.paper{filter:url(#burn);border-radius:4px;box-shadow:inset 0 0 90px rgba(110,70,20,.55),0 22px 60px rgba(0,0,0,.6)}
.strips{position:absolute;inset:0;mix-blend-mode:multiply;background:
 repeating-linear-gradient(90deg,rgba(255,240,200,.10) 0 58px,rgba(110,70,25,.10) 58px 62px,rgba(255,240,200,0) 62px 118px,rgba(110,70,25,.07) 118px 121px),
 repeating-linear-gradient(0deg,rgba(255,240,200,.08) 0 64px,rgba(110,70,25,.10) 64px 67px,rgba(255,240,200,0) 67px 128px)}
.frieze{position:absolute;left:56px}
h1{text-transform:uppercase;letter-spacing:.05em} .num{letter-spacing:.18em}
.cart{position:absolute;width:250px;height:104px;border:6px solid $ink;border-radius:52px;display:flex;align-items:center;justify-content:center;
  font-family:Philo;font-weight:bold;font-size:50px;color:$red;letter-spacing:.06em;box-shadow:inset 0 0 0 4px rgba(154,47,20,.25)}
.cart::after{content:"";position:absolute;right:-22px;top:10px;bottom:10px;width:8px;background:$ink;border-radius:3px}"""
    if k in ("lubok", "oldrus"):
        css = """.tw{position:absolute;inset:0;filter:drop-shadow(0 18px 26px rgba(0,0,0,.65))}
.rim{position:absolute;inset:0;transform:scale(1.009);background:#f6efdc}
.paper{box-shadow:inset 0 0 70px rgba(110,80,40,.35)}
.wframe{position:absolute;inset:40px;border:7px solid $ink;outline:2px solid $ink;outline-offset:-18px;opacity:.9}
.zast{position:absolute;left:72px;top:62px}
.rule{background:$ink;height:3px;margin:.45em 10%} .rule::after{background:$red;width:14px;height:14px}"""
        if k == "lubok":
            css += """
.cap{text-shadow:5px 4px 0 rgba(201,138,43,.6)} h1 .red{text-shadow:4px 3px 0 rgba(201,138,43,.45)}"""
        else:
            css += """
.slide{filter:grayscale(1) contrast(1.12)} .rim{background:#f4f4f2}
.paper>svg.tex{opacity:.6}"""
        return css
    return ""


def ink_blot(r, x, y):
    c = "".join(f'<circle cx="{x + r.randint(-30, 30)}" cy="{y + r.randint(-24, 24)}" r="{r.randint(3, 16)}" fill="#1d2650" opacity=".75"/>' for _ in range(9))
    return f'<svg class="tex" style="opacity:1;mix-blend-mode:normal"><g filter="url(#brushf)">{c}</g></svg>'


def frieze(r, w, h=26):
    """Египетский фриз: цветные блоки между чёрными линиями."""
    cols = ["#c98a2b", "#2f6f6a", "#9a2f14", "#c98a2b", "#1f4f7a"]
    out, x, i = [], 4, 0
    while x < w - 20:
        out.append(f'<rect x="{x}" y="5" width="16" height="{h - 10}" fill="{cols[i % len(cols)]}" opacity=".85"/>'
                   f'<rect x="{x + 16}" y="5" width="5" height="{h - 10}" fill="#2e1d0c"/>')
        x += 21; i += 1
    return (f'<svg width="{w}" height="{h}"><rect x="1" y="1" width="{w - 2}" height="3" fill="#2e1d0c"/>{"".join(out)}'
            f'<rect x="1" y="{h - 4}" width="{w - 2}" height="3" fill="#2e1d0c"/></svg>')


def zastavka(r, w, h, colored):
    """Заставка старой русской книги (гравюра): рамка, медальон, ромбы, вьюн. Лубок — ручная раскраска со сдвигом."""
    cx, cy = w / 2, h / 2
    ink = "#141414"
    red, ochre, green = ("#b3261e", "#c98a2b", "#3d6b35") if colored else ("#444", "#777", "#555")
    fills, lines = [], []
    lines.append(f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" fill="none" stroke="{ink}" stroke-width="5"/>'
                 f'<rect x="11" y="11" width="{w - 22}" height="{h - 22}" fill="none" stroke="{ink}" stroke-width="2"/>')
    amp = h / 2 - 20
    for side in (-1, 1):  # вьюн от медальона к краям
        d = f"M{cx + side * 36} {cy}"
        x = cx + side * 36
        up = True
        while (x < w - 30) if side > 0 else (x > 30):
            nx = x + side * 31
            d += f" Q{(x + nx) / 2} {cy + (-amp if up else amp)} {nx} {cy}"
            x = nx; up = not up
        lines.append(f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="2.5"/>')
    x, i = cx + 78, 0
    while x < w - 40:
        for xx in (x, w - x):
            pts = f"{xx},{cy - 17} {xx + 13},{cy} {xx},{cy + 17} {xx - 13},{cy}"
            fills.append(f'<polygon points="{pts}" fill="{(ochre, green)[i % 2]}"/>')
            lines.append(f'<polygon points="{pts}" fill="none" stroke="{ink}" stroke-width="2.5"/><circle cx="{xx}" cy="{cy}" r="3.5" fill="{ink}"/>')
        x += 62; i += 1
    fills.append(f'<circle cx="{cx}" cy="{cy}" r="31" fill="{red}"/>')
    petals = "".join(f'<ellipse cx="{cx}" cy="{cy - 17}" rx="6" ry="13" fill="none" stroke="{ink}" stroke-width="2.2" transform="rotate({a} {cx} {cy})"/>'
                     for a in range(0, 360, 45))
    lines.append(f'<circle cx="{cx}" cy="{cy}" r="31" fill="none" stroke="{ink}" stroke-width="3"/>{petals}<circle cx="{cx}" cy="{cy}" r="5" fill="{ink}"/>')
    dx, dy = (r.uniform(2, 5), r.uniform(1, 4)) if colored else (0, 0)
    return (f'<svg class="zast" width="{w}" height="{h}"><g transform="translate({dx:.1f} {dy:.1f})" opacity=".85">{"".join(fills)}</g>'
            f'{"".join(lines)}</svg>')


def torn_poly(r, W, H, d=11):
    """Рваный край листа + оторванный угол + надрыв: точки для clip-path."""
    pts = []
    x = 0
    while x < W: pts.append([x, r.uniform(0, d)]); x += r.uniform(6, 22)
    y = 0
    while y < H: pts.append([W - r.uniform(0, d), y]); y += r.uniform(6, 22)
    x = W
    while x > 0: pts.append([x, H - r.uniform(0, d)]); x -= r.uniform(6, 22)
    y = H
    while y > 0: pts.append([r.uniform(0, d), y]); y -= r.uniform(6, 22)
    cx, cy = r.choice([(0, 0), (W, 0), (W, H), (0, H)])
    a, b = r.uniform(80, 160), r.uniform(60, 140)
    sx, sy = (1 if cx == 0 else -1), (1 if cy == 0 else -1)
    out = []
    for px, py in pts:
        dx, dy = abs(px - cx), abs(py - cy)
        q = dx / a + dy / b
        if q < 1:
            if q < 0.02:
                continue
            px, py = cx + sx * dx / q + r.uniform(-4, 4), cy + sy * dy / q + r.uniform(-4, 4)
        out.append([px, py])
    y0 = r.uniform(H * .3, H * .7)  # надрыв на левом или правом краю
    side_left = r.random() < .5
    depth = r.uniform(28, 46)
    best = min(range(len(out)), key=lambda j: abs(out[j][1] - y0) + (0 if (out[j][0] < W / 2) == side_left else 9e9))
    notch = ([[depth * .5, y0 + 7], [depth, y0], [depth * .35, y0 - 6]] if side_left
             else [[W - depth * .5, y0 - 7], [W - depth, y0], [W - depth * .35, y0 + 6]])
    out[best + 1:best + 1] = notch
    return ", ".join(f"{px:.0f}px {py:.0f}px" for px, py in out)


def paper_decor(k, r, W, H):
    """Текстура и детали внутри листа (под текстом)."""
    if k == "papyrus":
        fib = "".join(f'<line x1="0" y1="{y}" x2="{W}" y2="{y + r.randint(-5, 5)}" stroke="#7a5320" stroke-width="{r.uniform(.5, 1.4):.1f}" opacity="{r.uniform(.15, .35):.2f}"/>'
                      for y in range(6, H, r.randint(5, 9)))
        fib += "".join(f'<line x1="{x}" y1="0" x2="{x + r.randint(-4, 4)}" y2="{H}" stroke="#7a5320" stroke-width="{r.uniform(.4, 1.0):.1f}" opacity="{r.uniform(.08, .2):.2f}"/>'
                       for x in range(10, W, r.randint(14, 24)))
        return (f'<div class="strips"></div><svg class="tex" style="opacity:1" viewBox="0 0 {W} {H}" preserveAspectRatio="none">{fib}</svg>'
                f'<div class="frieze" style="top:48px">{frieze(r, W - 112)}</div><div class="frieze" style="top:{H - 64}px">{frieze(r, W - 112)}</div>')
    if k in ("lubok", "oldrus"):
        spots = "".join(f'<circle cx="{r.randint(0, W)}" cy="{r.randint(0, H)}" r="{r.randint(3, 22)}" fill="#8a6a3a" opacity="{r.uniform(.05, .16):.2f}"/>' for _ in range(26))
        return (f'<svg class="tex" style="opacity:1" viewBox="0 0 {W} {H}">{spots}</svg><div class="wframe"></div>'
                + zastavka(r, W - 144, 96, k == "lubok"))
    if k == "folio":
        return '<div class="frame"></div><div class="frame2"></div>'
    if k == "manuscript":
        return ('<div class="ill"></div><div class="ill2"></div>'
                + "".join(f'<div class="knot" style="left:{x}px;top:{y}px"></div>' for x, y in ((20, 20), (W - 54, 20), (20, H - 54), (W - 54, H - 54))))
    if k == "birch":  # чечевички бересты
        dots = "".join(
            f'<ellipse cx="{r.randint(0, W)}" cy="{r.randint(0, H)}" rx="{r.randint(8, 42)}" ry="{r.uniform(1.3, 2.8):.1f}" fill="#4a3224" opacity="{r.uniform(.14, .34):.2f}"/>'
            for _ in range(70))
        lines = "".join(
            f'<line x1="0" y1="{y}" x2="{W}" y2="{y + r.randint(-6, 6)}" stroke="#8a6a4a" stroke-width="{r.uniform(.6, 1.6):.1f}" opacity="{r.uniform(.15, .35):.2f}"/>'
            for y in range(20, H, r.randint(16, 24)))
        return f'<svg class="tex" style="opacity:1" viewBox="0 0 {W} {H}" preserveAspectRatio="none">{lines}{dots}</svg>'
    if k == "ledger":
        x1, x2, x3 = 150, W - 240, W - 140
        return (f'<div class="topband"></div><div class="ruled"></div>'
                f'<div class="vl" style="left:{x1}px"></div><div class="vl" style="left:{x1 + 8}px"></div>'
                f'<div class="vl" style="left:{x2}px"></div><div class="vl" style="left:{x3}px"></div><div class="vl" style="left:{x3 + 8}px"></div>'
                f'<div class="lh" style="left:46px">Число</div><div class="lh" style="left:{x1 + 40}px">Статья</div>'
                f'<div class="lh" style="left:{x2 + 22}px">Руб.</div><div class="lh" style="left:{x3 + 26}px">Коп.</div>'
                + ink_blot(r, r.choice([W - 120, 130]), r.choice([H - 140, 170])))
    if k == "gazette":
        return '<div class="dots"></div><div class="crease"></div>'
    if k == "washi":  # волокна рисовой бумаги
        fib = []
        for _ in range(140):
            x, y = r.randint(0, W), r.randint(0, H)
            fib.append(f'<path d="M{x} {y} q{r.randint(-60, 60)} {r.randint(-40, 40)} {r.randint(-120, 120)} {r.randint(-60, 60)}" stroke="#9a7a4a" '
                       f'stroke-width="{r.uniform(.6, 1.8):.1f}" fill="none" opacity="{r.uniform(.12, .32):.2f}"/>')
        return f'<svg class="tex" style="opacity:1" viewBox="0 0 {W} {H}">{"".join(fib)}</svg>'
    if k == "letter":
        return '<div class="fold"></div>'
    if k == "typewriter":
        cx, cy = r.choice([(W - 170, H - 200), (190, H - 230), (W - 190, 260)])
        return (f'<svg class="tex" style="opacity:1" viewBox="0 0 {W} {H}"><g filter="url(#coffee)">'
                f'<circle cx="{cx}" cy="{cy}" r="118" fill="none" stroke="#8b5a2b" stroke-width="9" opacity=".28"/>'
                f'<circle cx="{cx + 6}" cy="{cy - 4}" r="110" fill="none" stroke="#8b5a2b" stroke-width="3" opacity=".2"/></g></svg>')
    return ""


def page_over(k, r, t, W, H):
    """Детали поверх листа на всех слайдах (стержни свитка, скрепка и т.п.)."""
    if k == "washi":
        return (f'<div class="rod" style="top:-28px"></div><div class="rod" style="bottom:-28px"></div>'
                f'<svg style="position:absolute;left:0;top:-80px" width="{W}" height="60"><path d="M10 58 L{W // 2} 4 L{W - 10} 58" stroke="#c9a24d" stroke-width="3" fill="none"/></svg>')
    if k == "typewriter":
        x = r.randint(W - 210, W - 150)  # скрепка справа: слева она наезжала на заголовок (02.12.2026)
        clip = "M20 160 L20 30 A15 15 0 0 1 50 30 L50 170 A22 22 0 0 1 6 170 L6 50"
        return (f'<svg style="position:absolute;left:{x}px;top:-46px" width="70" height="200" viewBox="0 0 70 200">'
                f'<path d="{clip}" fill="none" stroke="#9aa3a8" stroke-width="7" stroke-linecap="round"/>'
                f'<path d="{clip}" fill="none" stroke="#e8eef0" stroke-width="2" stroke-linecap="round" opacity=".7"/></svg>')
    return ""


def wax(r, x, y, label, size=210):
    col = r.choice(["#8e1d12", "#6d1414", "#7a2a10", "#1f3b6e", "#2d4a22"])
    return (f'<div class="seal" style="left:{x}px;top:{y}px;width:{size}px;height:{size}px;transform:rotate({r.randint(-18, 12)}deg);'
            f'background:radial-gradient(circle at 40% 35%,{col}cc,{col} 55%,#1a0503)">{E(label)}</div>')


def cover_extra(k, r, t, s, W, H):
    seal = s.get("seal", "")
    if k in ("scroll", "letter") and seal:
        return wax(r, r.randint(W - 300, W - 250), r.randint(H - 380, H - 330), seal, 230 if k == "letter" else 210)
    if k == "folio" and seal:
        return (f'<div style="position:absolute;left:50%;top:{H - 330}px;transform:translateX(-50%);width:170px;height:170px;border-radius:50%;'
                f'border:3px solid #a8842f;box-shadow:inset 0 0 0 8px rgba(168,132,47,.18);display:flex;align-items:center;justify-content:center;'
                f'font-family:Yeseva;font-size:46px;color:#8a6a24">{E(seal)}</div>')
    if k == "manuscript":
        return (f'<svg style="position:absolute;left:{W // 2 - 150}px;top:{H - 360}px" width="300" height="200" viewBox="0 0 180 120">'
                f'<defs><linearGradient id="gd" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#f9e79a"/><stop offset=".5" stop-color="#c9971c"/><stop offset="1" stop-color="#8a6212"/></linearGradient></defs>'
                f'<g fill="none" stroke="url(#gd)" stroke-width="5" stroke-linecap="round"><path d="M10 60 C40 10 70 110 90 60 C110 10 140 110 170 60"/>'
                f'<circle cx="90" cy="60" r="16" fill="#a3221a"/><circle cx="30" cy="45" r="8" fill="#1d3a8a"/><circle cx="150" cy="75" r="8" fill="#1d3a8a"/></g></svg>')
    if k == "ledger" and seal:
        return (f'<div style="position:absolute;left:{W - 330}px;top:{H - 390}px;width:190px;height:190px;border-radius:50%;border:5px solid #2a3a8a;box-sizing:border-box;'
                f'color:#2a3a8a;display:flex;align-items:center;justify-content:center;font-family:Old;font-weight:bold;font-size:48px;opacity:.75;'
                f'transform:rotate({r.randint(-20, 15)}deg);filter:url(#stamp);outline:3px solid rgba(42,58,138,.6);outline-offset:-18px">{E(seal)}</div>')
    if k == "washi":
        return (f'<svg style="position:absolute;left:{W // 2 - 260}px;top:150px;filter:url(#brushf)" width="520" height="520" viewBox="0 0 400 400"><g fill="none" stroke="#1a1714" stroke-linecap="round">'
                f'<path d="M200 40 A160 160 0 1 1 {r.randint(80, 100)} 85" stroke-width="30" opacity=".13"/><path d="M206 54 A146 146 0 1 1 104 95" stroke-width="8" opacity=".1"/></g></svg>'
                f'<div class="hanko" style="right:{r.randint(90, 130)}px;top:{H - 360}px;transform:rotate({r.randint(-6, 6)}deg)">相場</div>')
    if k == "papyrus" and seal:
        return f'<div class="cart" style="left:{W // 2 - 125}px;top:{H - 330}px">{E(seal)}</div>'
    if k in ("lubok", "oldrus") and seal:
        z = zastavka(r, 220, 96, k == "lubok").replace('class="zast"', f'style="position:absolute;left:{W // 2 - 110}px;top:{H - 350}px"')
        return z + (f'<div style="position:absolute;left:0;right:0;top:{H - 240}px;text-align:center;font-family:Ruslan;font-size:48px;color:{t["red"]}">{E(seal)}</div>')
    if k == "typewriter":
        return f'<div class="stamp" style="right:{r.randint(90, 140)}px;top:{H - 360}px;transform:rotate({r.randint(-14, -6)}deg)">АРХИВЪ{(" · " + E(seal)) if seal else ""}</div>'
    return ""


def build(cfg):
    k = cfg.get("theme", "scroll")
    t = dict(THEMES[k])
    r = random.Random(cfg.get("seed", 1))
    if t["rot"] is None:
        t["rot"] = round(r.uniform(-1.4, 1.4), 2)
    W, H = t["W"], t["H"]
    notef = r.choice(t["notef"])
    notec = r.choice(["#123a7a", "#1c2f6b", "#3a1c6b", "#0f4a3a", "#7a1a12"] if k != "washi" else ["#2b3a55", "#3a3a3a"])
    hue = r.uniform(-7, 7)
    faces = "".join(f"@font-face{{font-family:{fam};src:url(fonts/{f});{ext}}}" for fam, f, ext, _ in FONTS)
    lh = t["LH"] if isinstance(t["LH"], str) else str(t["LH"])
    base = Template("""$faces
html,body{margin:0;padding:0;background:#111}
.slide{position:relative;width:1080px;height:1350px;overflow:hidden;background:$bg}
.slide>.glow{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 42%,rgba(255,180,90,.13),transparent 62%)}
.slide>svg.gr{position:absolute;inset:0;opacity:.35;mix-blend-mode:overlay}
.page{position:absolute;left:${L}px;top:${T}px;width:${W}px;height:${H}px;transform:rotate(${rot}deg);filter:hue-rotate(${hue}deg)}
.paper{position:absolute;inset:0;background:radial-gradient(ellipse at 30% 25%,rgba(255,250,232,.75),transparent 55%),
  radial-gradient(ellipse at ${bx1}% ${by1}%,rgba(150,95,40,.22),transparent 50%),radial-gradient(ellipse at ${bx2}% ${by2}%,rgba(120,70,25,.2),transparent 40%),$paper}
.paper>svg.tex{position:absolute;inset:0;width:100%;height:100%;mix-blend-mode:multiply;opacity:.45}
.ink{position:absolute;inset:0;color:$ink;filter:url(#inkbleed)}
.box{position:absolute;left:${PX}px;right:${PX}px;top:${PT}px;font-family:$body;font-size:${BS}px;line-height:$lh}
.kicker{font-family:$small;font-style:italic;font-size:.7em;letter-spacing:.14em;text-align:center;color:$red}
h1{font-family:$title;font-weight:$tw;font-size:${TS}em;line-height:1.06;text-align:center;margin:.3em 0 .1em;color:$ink}
h1 .red{color:$red}
.sub{font-size:.82em;line-height:1.38;text-align:center;font-style:italic;margin-top:.55em}
.num{font-family:$numf;font-size:${NS}px;line-height:1.2;color:$red;text-align:center;letter-spacing:.1em}
.text{text-align:left}
.cap{float:left;font-family:$capf;font-size:${CS}em;line-height:.82;color:$red;margin:.06em .12em 0 0}
.src{margin-top:.8em;font-size:.62em;line-height:1.35;font-family:$small;font-style:italic;text-align:right;opacity:.85}
.endq{font-family:$title;font-weight:$tw;font-size:1.7em;line-height:1.16;text-align:center}
.endsub{font-size:.78em;text-align:center;margin-top:1.1em;font-style:italic;opacity:.85}
.rule{height:2px;margin:.55em 8%;background:linear-gradient(90deg,transparent,$rule,transparent);position:relative}
.rule::after{content:"";position:absolute;left:50%;top:50%;width:12px;height:12px;background:$red;transform:translate(-50%,-50%) rotate(45deg)}
.note{position:absolute;font-family:$notef;color:$notec;font-size:46px;line-height:1.12;transform:rotate(-3deg)}
.sk{position:absolute}
.pg{position:absolute;left:0;right:0;bottom:142px;text-align:center;font-family:$small;font-weight:700;font-size:38px;color:$ink;opacity:.9}
.pg.last{bottom:92px}
.swipe{position:absolute;left:0;right:0;bottom:76px;display:flex;align-items:center;justify-content:center;gap:18px;
  font-family:$numf;font-weight:$tw;font-size:46px;line-height:1;letter-spacing:.08em;text-transform:uppercase;color:$red}
.swipe svg{width:78px;height:32px;flex:none}
.handle{position:absolute;bottom:22px;right:40px;font-family:Old;font-style:italic;font-size:28px;color:$handle}
.seal{position:absolute;border-radius:50%;box-shadow:0 6px 18px rgba(0,0,0,.45),inset 0 0 25px rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;
  font-family:Ruslan;color:rgba(255,225,200,.8);font-size:52px}
.seal::after{content:"";position:absolute;inset:18px;border-radius:50%;border:3px dashed rgba(255,210,180,.35)}
.fig{position:relative;margin:.5em auto 0;text-align:center}
.plate{position:relative;display:inline-block;padding:14px;background:rgba(255,252,240,.35);box-shadow:inset 0 0 0 2px rgba(60,40,20,.35),0 0 0 6px rgba(60,40,20,.06)}
.plate img{display:block}
.plate svg.co{position:absolute;inset:14px;width:calc(100% - 28px);height:calc(100% - 28px);overflow:visible}
.cl{position:absolute;font-family:$notef;color:$notec;font-size:40px;line-height:1.05;white-space:nowrap;transform:translate(-50%,-50%) rotate(-3deg);background:rgba(255,253,245,.86);padding:0 .14em;border-radius:.18em;
  text-shadow:0 0 6px rgba(255,250,235,.95),0 0 3px rgba(255,250,235,.95)}
.figcap{font-family:$small;font-style:italic;font-size:.56em;line-height:1.3;margin-top:.5em;opacity:.85;text-align:center}
.figtx{font-size:.8em;line-height:1.38;margin-top:.55em;text-align:left}
.pts{margin-top:.4em} .pts div{position:relative;padding-left:1.25em;margin:.35em 0;line-height:1.38}
.pts div::before{content:"↳";position:absolute;left:0;color:$red;font-family:Old}
.ours{font-family:$small;font-style:italic;font-size:.5em;opacity:.7;text-align:right;margin-top:.8em}
""").safe_substitute(faces=faces, lh=lh, hue=f"{hue:.1f}", notef=notef, notec=notec,
                     bx1=r.randint(60, 88), by1=r.randint(68, 92), bx2=r.randint(5, 28), by2=r.randint(76, 96),
                     **{kk: v for kk, v in t.items() if not isinstance(v, list) and kk != "LH"})
    css = base + T(theme_extra_css(k, t, r), ink=t["ink"], red=t["red"])
    if t.get("italic"):
        css += ".box{font-style:italic}"
    burn = t["burn"]
    defs = f"""<svg width="0" height="0" style="position:absolute"><defs>
<filter id="burn" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="4" seed="{r.randint(1, 99)}" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="{burn}" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feMorphology in="d" operator="erode" radius="1" result="e"/><feComposite in="d" in2="e" operator="out" result="edge"/>
<feFlood flood-color="{t['edge']}" result="c"/><feComposite in="c" in2="edge" operator="in" result="ec"/><feGaussianBlur in="ec" stdDeviation="{3 if k == 'scroll' else 1.2}" result="eb"/>
<feMerge><feMergeNode in="d"/><feMergeNode in="eb"/></feMerge></filter>
<filter id="inkbleed"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="1" seed="3" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="1.3"/></filter>
<filter id="typef"><feTurbulence type="fractalNoise" baseFrequency="1.3" numOctaves="1" seed="9" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="1.6" result="d"/>
<feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="2" seed="4" result="n"/><feColorMatrix in="n" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -1.4 1.55" result="m"/><feComposite in="d" in2="m" operator="in"/></filter>
<filter id="stamp"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="{r.randint(1, 99)}" result="n"/>
<feColorMatrix in="n" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -2.5 2.1" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>
<filter id="brushf"><feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="{r.randint(1, 99)}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="9"/></filter>
<filter id="coffee"><feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="{r.randint(1, 99)}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="14" result="d"/><feGaussianBlur in="d" stdDeviation="1.5"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="3" seed="{r.randint(1, 99)}"/><feColorMatrix values="0 0 0 0 .45 0 0 0 0 .3 0 0 0 0 .15 0 0 0 .9 0"/></filter>
<filter id="blot"><feTurbulence type="fractalNoise" baseFrequency="0.006" numOctaves="3" seed="{r.randint(1, 99)}"/><feColorMatrix values="0 0 0 0 .5 0 0 0 0 .3 0 0 0 0 .1 0 0 0 -2.2 1.25"/></filter>
</defs></svg>"""
    tex = '<svg class="tex"><rect width="100%" height="100%" filter="url(#grain)"/><rect width="100%" height="100%" filter="url(#blot)"/></svg>'
    paper = f'<div class="paper">{tex}{paper_decor(k, r, W, H)}</div>'
    over = page_over(k, r, t, W, H)
    slides_cfg = cfg["slides"]
    n = len(slides_cfg)
    cover_kicker = next((s.get("kicker", "") for s in slides_cfg if s["type"] == "cover"), "")
    out = []
    PX, PT = t["PX"], t["PT"]
    for i, s in enumerate(slides_cfg, 1):
        ink_extra, page_extra = "", ""
        if k == "folio" and s["type"] != "cover":
            ink_extra += f'<div class="rh">{E(cover_kicker)}</div>'
        if k == "gazette":
            ink_extra += (f'<div class="mast"><div class="mt">АРХИВЪ ТРЕЙДЕРА</div><div class="mr1"></div><div class="mr2"></div>'
                          f'<div class="ml"><span>{E(cfg.get("dateline", cover_kicker))}</span><span>СТР. {i}</span><span>@dima_trader_scalper</span></div>'
                          f'<div class="mr3"></div><div class="mr4"></div></div>')
        if k == "washi" and s["type"] != "cover":
            page_extra += '<div class="brush"></div>'
        reserve = 410
        if s["type"] == "cover":
            parts = s["title"].split("|")
            title = E(parts[0]) + ("<br><span class='red'>" + E(parts[1]) + "</span>" if len(parts) > 1 else "")
            top = PT + (40 if k not in ("gazette", "ledger") else 0)
            maxh = H - top - 340
            sub = E(s.get("sub", "")).replace(chr(10), " " if k in ("ledger", "typewriter") else "<br>")
            kick = "" if k == "gazette" else f'<div class="kicker">{E(s.get("kicker", ""))}</div><div class="rule"></div>'
            body = (f'<div class="box" data-fit="{maxh}" style="top:{top}px">{kick}'
                    f'<h1>{title}</h1><div class="sub">{sub}</div></div>')
            page_extra += cover_extra(k, r, t, s, W, H)
        elif s["type"] == "quote":
            txt = s["text"].strip()
            cap = f'<span class="cap"><b>{E(txt[0])}</b></span>' if k == "manuscript" else f'<span class="cap">{E(txt[0])}</span>'
            maxh = H - PT - reserve
            body = (f'<div class="box" data-fit="{maxh}"><div class="num">{E(s.get("num", ""))}</div><div class="rule"></div>'
                    f'<div class="text">{cap}{E(txt[1:])}</div><div class="src">{E(s.get("src", ""))}</div></div>')
            if s.get("note"):
                nx = PX + 10 if k != "ledger" else 170
                page_extra += (f'<div class="note" data-fit="150" style="left:{nx}px;top:{H - reserve + r.randint(15, 35)}px;'
                               f'width:{W - nx - 370}px;transform:rotate({r.uniform(-4.5, -1.5):.1f}deg)">{E(s["note"]).replace(chr(10), "<br>")}</div>')
            sk = s.get("sketch", "none")
            if sk in SKETCH:
                page_extra += (f'<svg class="sk" style="left:{W - max(PX, 95) - 245 + r.randint(-15, 15)}px;top:{H - reserve + r.randint(0, 15)}px" width="220" height="220" viewBox="0 0 260 260">'
                               + SKETCH[sk].replace("INK", t["ink"]).replace("RED", t["red"]) + "</svg>")
        elif s["type"] == "figure":
            # Реальный график/рисунок из книги как есть (скан, только обрезан по рамке рисунка). Пояснения — рукописные пометки Димы поверх.
            img = os.path.abspath(s["img"])
            maxh = H - PT - 215  # на слайде с графиком нет пометки/рисунка снизу — место под график больше
            maxw, maxh_img = int(s.get("max_w", W - 2 * max(PX, 95) - 28)), int(s.get("max_h", maxh - (300 if s.get("explain") else 175)))
            cos, labels = [], []
            for c in s.get("callouts", []):
                x, y = float(c["x"]), float(c["y"])
                lx, ly = x + float(c.get("dx", 0)), y + float(c.get("dy", -0.12))
                cos.append(f'<line x1="{lx * 100:.1f}%" y1="{ly * 100:.1f}%" x2="{x * 100:.1f}%" y2="{y * 100:.1f}%" stroke="NOTE" stroke-width="3.5" stroke-linecap="round" marker-end="url(#ah)"/>')
                if c.get("circle"):
                    cos.append(f'<ellipse cx="{x * 100:.1f}%" cy="{y * 100:.1f}%" rx="{float(c["circle"]) * 100:.1f}%" ry="{float(c["circle"]) * 70:.1f}%" fill="none" stroke="NOTE" stroke-width="3.5"/>')
                labels.append(f'<div class="cl" style="left:{lx * 100:.1f}%;top:{ly * 100:.1f}%">{E(c["text"])}</div>')
            co_svg = (f'<svg class="co"><defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                      f'<path d="M0 0 L10 5 L0 10 z" fill="NOTE"/></marker></defs>{"".join(cos)}</svg>').replace("NOTE", notec)
            body = (f'<div class="box" data-fit="{maxh}"><div class="num">{E(s.get("num", "ГРАФИК ИЗ КНИГИ"))}</div><div class="rule"></div>'
                    f'<div class="fig"><div class="plate"><img src="file://{img}" style="max-width:{maxw}px;max-height:{maxh_img}px">{co_svg}'
                    f'<div style="position:absolute;inset:14px">{"".join(labels)}</div></div></div>'
                    f'<div class="figcap">{E(s.get("caption", ""))}</div>'
                    + (f'<div class="figtx">{E(s["explain"])}</div>' if s.get("explain") else "") + '</div>')
        elif s["type"] == "explain":
            # Наше пояснение (не цитата): заголовок + пункты «↳», подпись «пояснение @dima_trader_scalper»
            maxh = H - PT - reserve + 60
            pts = "".join(f"<div>{E(x)}</div>" for x in s.get("points", []))
            body = (f'<div class="box" data-fit="{maxh}"><div class="num">{E(s.get("num", "ЧТО ТУТ ПРОИСХОДИТ"))}</div><div class="rule"></div>'
                    f'<div class="pts">{pts}</div><div class="ours">пояснение @dima_trader_scalper</div></div>')
            if s.get("note"):
                nx = PX + 10 if k != "ledger" else 170
                page_extra += (f'<div class="note" data-fit="150" style="left:{nx}px;top:{H - reserve + r.randint(15, 35)}px;'
                               f'width:{W - nx - 370}px;transform:rotate({r.uniform(-4.5, -1.5):.1f}deg)">{E(s["note"]).replace(chr(10), "<br>")}</div>')
            sk = s.get("sketch", "none")
            if sk in SKETCH:
                page_extra += (f'<svg class="sk" style="left:{W - max(PX, 95) - 245 + r.randint(-15, 15)}px;top:{H - reserve + r.randint(0, 15)}px" width="220" height="220" viewBox="0 0 260 260">'
                               + SKETCH[sk].replace("INK", t["ink"]).replace("RED", t["red"]) + "</svg>")
        elif s["type"] == "end":
            top = PT + 140
            maxh = H - top - 300
            body = (f'<div class="box" data-fit="{maxh}" style="top:{top}px"><div class="endq">{E(s["text"])}</div><div class="rule" style="margin-top:1em"></div>'
                    f'<div class="endsub">{E(s.get("sub", ""))}</div></div>')
        else:
            raise SystemExit("unknown slide type " + s["type"])
        # Дима 01.12.2026: «чуть жирнее цифры страниц и слово листай дальше со стрелкой большими буквами снизу»
        if i < n:
            page_extra += f'<div class="swipe">Листай дальше{ARROW}</div>'
        if s["type"] != "cover":
            page_extra += f'<div class="pg{" last" if i == n else ""}">{i} / {n}</div>'
        paper_s = paper
        if t.get("torn"):  # рваный лист: свой край на каждом слайде
            poly = torn_poly(r, W, H)
            paper_s = (f'<div class="tw"><div class="rim" style="clip-path:polygon({poly})"></div>'
                       + paper.replace('<div class="paper">', f'<div class="paper" style="clip-path:polygon({poly})">', 1) + '</div>')
        out.append(f'<div class="slide" id="s{i}"><div class="glow"></div><svg class="gr" width="1080" height="1350"><rect width="100%" height="100%" filter="url(#grain)"/></svg>'
                   f'<div class="page">{paper_s}<div class="ink">{ink_extra}{body}</div>{page_extra}{over}</div>'
                   f'<div class="handle">@dima_trader_scalper</div></div>')
    page = f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{defs}{"".join(out)}</body></html>'
    return page, n


FIT_JS = """() => { const res = [];
  document.querySelectorAll('[data-fit]').forEach(el => {
    const maxH = +el.dataset.fit; let fs = parseFloat(getComputedStyle(el).fontSize); const base = fs;
    while (el.scrollHeight > maxH && fs > 18) { fs -= 1; el.style.fontSize = fs + 'px'; }
    res.push({slide: el.closest('.slide').id, cls: el.className, base, fs, ok: el.scrollHeight <= maxH});
  }); return res; }"""


def render(cfg, outdir, sheet=True):
    ensure_fonts(); os.makedirs(outdir, exist_ok=True)
    page, n = build(cfg)
    hp = os.path.join(HERE, f"_carousel_{os.getpid()}.html"); open(hp, "w").write(page)
    from playwright.sync_api import sync_playwright
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1350})
        pg.goto("file://" + hp); pg.evaluate("document.fonts.ready")
        pg.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)", timeout=20000)
        pg.wait_for_timeout(700)
        for f in pg.evaluate(FIT_JS):
            if not f["ok"] or f["fs"] < f["base"] * 0.74:
                bad.append(f)
        files = []
        for i in range(1, n + 1):
            f = os.path.join(outdir, f"slide{i}.jpg")
            pg.locator(f"#s{i}").screenshot(path=f, type="jpeg", quality=92); files.append(f)
        b.close()
    os.remove(hp)
    if sheet:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum([["-i", f] for f in files], []),
                        "-filter_complex", "".join(f"[{q}]scale=432:540[v{q}];" for q in range(n)) + "".join(f"[v{q}]" for q in range(n)) + f"hstack=inputs={n}",
                        os.path.join(outdir, "sheet.jpg")], check=False)
    for f in bad:
        print(f"ВНИМАНИЕ: текст не влезает ({f['slide']} {f['cls']}: шрифт {f['base']:.0f}→{f['fs']:.0f}px, ok={f['ok']}) — сократи текст", file=sys.stderr)
    print(f"ok {n} slides theme={cfg.get('theme')} -> {outdir}")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(render(json.load(open(sys.argv[1])), sys.argv[2]))
