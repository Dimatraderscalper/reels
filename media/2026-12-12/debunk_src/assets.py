#!/usr/bin/env python3
"""Графика разоблачения 12.12 — стиль «ДЕЛО / УЛИКИ»: бумажные карточки со скотчем, красные штампы, ярлыки «УЛИКА №».
Запуск из debunk_src: python3 assets.py"""
import os, math, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = "assets"; os.makedirs(OUT, exist_ok=True)
FB = "/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-Black.ttf"
FX = "/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-ExtraBold.ttf"
IB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
IS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
def F(p, s): return ImageFont.truetype(p, s)

RED = (214, 37, 43, 255); INK = (24, 22, 20, 255); PAPER = (248, 242, 227, 255); PAPER2 = (238, 228, 204, 255)
W, H = 1080, 1920

def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def shadow_paste(canvas, im, xy, blur=22, off=(0, 14), alpha=120):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").point(lambda v: alpha if v > 10 else 0))
    pad = blur * 3; big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0)); big.paste(sh, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(big, (xy[0] - pad + off[0], xy[1] - pad + off[1])); canvas.alpha_composite(im, xy)

def circle(im, box, w=7, pad=14):
    """красная «рукописная» обводка вокруг прямоугольника box=(x0,y0,x1,y1)"""
    d = ImageDraw.Draw(im); x0, y0, x1, y1 = box; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
    for k, (dx, dy) in enumerate(((0, 0), (3, -2))):
        d.ellipse((x0 + dx - k * 4, y0 + dy - k * 3, x1 + dx + k * 5, y1 + dy + k * 4), outline=RED, width=w)
    return im

def crop_scale(src, box, width, circles=()):
    im = Image.open(src).convert("RGB").crop(box); k = width / im.width
    im = im.resize((width, int(im.height * k)), Image.LANCZOS).convert("RGBA")
    for c in circles:
        circle(im, tuple(int(v * k) for v in c))
    return im

def tape(w=220, h=62, ang=-3):
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.rectangle((0, 0, w, h), fill=(236, 214, 150, 205))
    for x in range(0, w, 14): d.line((x, 0, x - 10, h), fill=(255, 255, 255, 40), width=3)
    for y in range(0, h, 6):  # рваные края
        d.polygon([(0, y), (6, y + 3), (0, y + 6)], fill=(0, 0, 0, 0))
    return t.rotate(ang, expand=True, resample=Image.BICUBIC)

def tag(text, size=46):
    f = F(FB, size); d0 = ImageDraw.Draw(Image.new("RGBA", (5, 5))); w = int(d0.textlength(text, font=f)) + 56; h = int(size * 1.5)
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 14, fill=RED); d.text((28, (h - size) // 2 - 6), text, font=f, fill=(255, 255, 255, 255))
    return t

def paper_card(tag_text, parts, angle, cy, width=940, pad=34, gap=18):
    """parts: [('img', RGBA)] | [('txt', text, font, color)] | [('gap', px)]"""
    d0 = ImageDraw.Draw(Image.new("RGBA", (5, 5))); inner = width - pad * 2; items = []; h = pad + 40
    for p in parts:
        if p[0] == "img": items.append(("img", p[1], h)); h += p[1].height + gap
        elif p[0] == "gap": h += p[1]
        else:
            _, text, font, col = p; lines = wrap(d0, text, font, inner); lh = int(font.size * 1.22)
            items.append(("txt", (lines, font, col, lh), h)); h += lh * len(lines) + gap
    h += pad - gap
    card = Image.new("RGBA", (width, h), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, width - 1, h - 1), 18, fill=PAPER, outline=(60, 52, 40, 255), width=3)
    for y in range(40, h, 38): d.line((10, y, width - 10, y), fill=(0, 0, 0, 10), width=1)
    for kind, obj, y in items:
        if kind == "img": card.alpha_composite(obj, (pad, y))
        else:
            lines, font, col, lh = obj
            for i, l in enumerate(lines): d.text((pad, y + i * lh), l, font=font, fill=col)
    tg = tag(tag_text); card.alpha_composite(tg, (28, -4))
    big = Image.new("RGBA", (width + 160, h + 160), (0, 0, 0, 0)); big.alpha_composite(card, (80, 80))
    tp = tape(); big.alpha_composite(tp, (big.width // 2 - tp.width // 2 + 150, 80 - tp.height // 2 + 6))
    big = big.rotate(angle, expand=True, resample=Image.BICUBIC)
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_paste(cv, big, ((W - big.width) // 2, int(cy - big.height / 2)))
    return cv

def stamp(text, cx, cy, angle=-9, size=84, color=RED, sub=None):
    f = F(FB, size); d0 = ImageDraw.Draw(Image.new("RGBA", (5, 5))); tw = int(d0.textlength(text, font=f)); th = size
    pad = 26; w = tw + pad * 2 + 20; h = th + pad * 2 + (int(size * .42) if sub else 0)
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 16, outline=color, width=9, fill=(255, 250, 240, 210))
    d.rounded_rectangle((12, 12, w - 13, h - 13), 10, outline=color, width=3)
    d.text((pad + 10, pad - 8), text, font=f, fill=color)
    if sub: d.text((pad + 10, pad + th - 4), sub, font=F(IB, int(size * .34)), fill=color)
    s = s.rotate(angle, expand=True, resample=Image.BICUBIC)
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_paste(cv, s, (int(cx - s.width / 2), int(cy - s.height / 2)), blur=10, off=(0, 8), alpha=90)
    return cv

def band(text_big, text_small, x, y, w=None, big=64, small=34, bg=RED, angle=0):
    fb, fs = F(FB, big), F(IB, small); d0 = ImageDraw.Draw(Image.new("RGBA", (5, 5)))
    tw = max(d0.textlength(text_big, font=fb), d0.textlength(text_small, font=fs)) if text_small else d0.textlength(text_big, font=fb)
    w = w or int(tw + 70); h = int(big * 1.35 + (small * 1.9 if text_small else 0))
    b = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    top = int(big * 1.35)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 16, fill=PAPER, outline=(60, 52, 40, 255), width=3)
    d.rounded_rectangle((0, 0, w - 1, top), 16, fill=bg); d.rectangle((0, top - 16, w - 1, top), fill=bg)
    d.text((35, int((top - big) / 2) - 8), text_big, font=fb, fill=(255, 255, 255, 255))
    if text_small: d.text((35, top + int(small * .45)), text_small, font=fs, fill=INK)
    if angle: b = b.rotate(angle, expand=True, resample=Image.BICUBIC)
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0)); shadow_paste(cv, b, (x, y), blur=14, off=(0, 10), alpha=100)
    return cv

# ---------- 1. плашки ----------
band("РАЗБОР", "«15k за 67 секунд» · TikTok", 44, 150, big=60, small=34, angle=-2).save(f"{OUT}/hook_plate.png")
band("ЗАЯВЛЕНИЕ", "@maxim_milian1 · TikTok", 60, 118, w=960, big=76, small=40).save(f"{OUT}/claim_plate.png")

# ---------- 2. карточки-улики ----------
# №1 — омнибокс из их видео
im1 = crop_scale("z/z_9.5.png", (118, 415, 448, 478), 872, circles=[(50, 30, 280, 56)])
card1 = paper_card("УЛИКА №1", [
    ("txt", "Сервис называет себя:", F(IB, 40), INK), ("img", im1),
    ("txt", "Из их же ролика, 9-я секунда: «Signal — авто-торговля для Pocket Option»", F(IS, 34), (70, 60, 50, 255))],
    angle=-3.5, cy=1180)
card1.save(f"{OUT}/card1.png")

# №2 — цитата карточки ЦБ (набранный текст, НЕ скриншот)
hl = Image.new("RGBA", (872, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(hl)
d.rounded_rectangle((0, 0, 871, 189), 12, fill=(255, 226, 120, 255))
for i, l in enumerate(wrap(d, "Признаки нелегального профессионального участника рынка ценных бумаг", F(FX, 46), 820)):
    d.text((24, 18 + i * 56), l, font=F(FX, 46), fill=INK)
card2 = paper_card("УЛИКА №2", [
    ("txt", "БАНК РОССИИ · Список компаний с выявленными признаками нелегальной деятельности", F(IB, 30), (90, 80, 70, 255)),
    ("txt", "POCKET OPTION · PO TRADE LTD (Сент-Люсия)", F(FB, 50), INK), ("img", hl),
    ("txt", "Дата внесения: 14.09.2021 · данные обновлены 27.11.2026", F(IB, 36), INK),
    ("txt", "Цитата карточки на cbr.ru (id 10634)", F(IS, 28), (110, 100, 90, 255))],
    angle=4.2, cy=1150)
card2.save(f"{OUT}/card2.png")

# №3 — сравнение цен
a = crop_scale("z/z_21.png", (30, 685, 545, 820), 872, circles=[(10, 100, 76, 128)])
b = crop_scale("z/z_15.5.png", (38, 545, 340, 585), 872, circles=[(2, 4, 150, 36)])
card3 = paper_card("УЛИКА №3", [
    ("txt", "ОТВЕТ СЕРВИСА: «Цена с фото 1.08452»", F(FX, 38), INK), ("img", a),
    ("txt", "ГРАФИК, КОТОРЫЙ ЗАГРУЗИЛИ: 1,1214", F(FX, 38), INK), ("img", b),
    ("txt", "Кадры 15 и 21 сек их же ролика", F(IS, 30), (110, 100, 90, 255))],
    angle=-3.8, cy=1090)
card3.save(f"{OUT}/card3.png")

# №4 — Telegram
tg = crop_scale("z/z_37.png", (0, 395, 576, 500), 872, circles=[(62, 57, 574, 101)])
card4 = paper_card("УЛИКА №4", [
    ("txt", "Его Telegram-канал, 13 880 подписчиков", F(FX, 38), INK), ("img", tg),
    ("txt", "Закреплённое: «Что здесь происходит? И как ты можешь заработать со мной в команд…» — текст обрезан", F(IS, 32), (70, 60, 50, 255)),
    ("txt", "Кадр 37 сек их ролика", F(IS, 28), (110, 100, 90, 255))],
    angle=4.6, cy=1160)
card4.save(f"{OUT}/card4.png")

# №5 — партнёрка
big = Image.new("RGBA", (872, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
d.rounded_rectangle((0, 0, 871, 229), 14, fill=(255, 226, 120, 255))
d.text((30, 20), "до 80%", font=F(FB, 150), fill=INK); d.text((560, 70), "комиссии", font=F(FX, 58), fill=INK)
card5 = paper_card("УЛИКА №5", [
    ("txt", "ПАРТНЁРКА POCKET OPTION", F(IB, 34), (90, 80, 70, 255)), ("img", big),
    ("txt", "«Up to 80% commission» — с торговой активности приведённых клиентов", F(IS, 34), INK),
    ("txt", "Цитата: affiliate.pocketoption.com", F(IS, 28), (110, 100, 90, 255))],
    angle=-3.2, cy=1190)
card5.save(f"{OUT}/card5.png")

# ---------- 3. штампы ----------
stamp("В СПИСКЕ ЦБ", 560, 650, angle=-9, size=96).save(f"{OUT}/stamp_cbr.png")
stamp("FCA: НЕ АВТОРИЗОВАНА", 540, 1520, angle=-6, size=70).save(f"{OUT}/stamp_fca.png")
stamp("НЕ СОВПАДАЕТ", 560, 630, angle=-10, size=100).save(f"{OUT}/stamp_mismatch.png")
stamp("ПРОВЕРЬ САМ", 520, 790, angle=-8, size=92, sub="рефка? смотри ссылку").save(f"{OUT}/stamp_check.png")
stamp("КРАСНЫЙ ФЛАГ", 540, 1330, angle=-7, size=104).save(f"{OUT}/stamp_flag.png")

# ---------- 4. финальный вопрос ----------
q = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(q)
f1 = F(FB, 132); lines = ["Доверили бы", "деньги такой", "нейронке?"]
y0 = 560
tg = tag("ВОПРОС", 60); q.alpha_composite(tg, ((W - tg.width) // 2, y0 - 130))
for i, l in enumerate(lines):
    tw = d.textlength(l, font=f1); x = (W - tw) / 2; y = y0 + i * 168
    for dx, dy in [(-6, 0), (6, 0), (0, -6), (0, 6), (-5, -5), (5, 5), (-5, 5), (5, -5), (0, 9)]:
        d.text((x + dx, y + dy), l, font=f1, fill=(20, 18, 16, 255))
    d.text((x, y), l, font=f1, fill=(255, 255, 255, 255))
d.rounded_rectangle((90, 1130, 990, 1250), 24, fill=(255, 226, 120, 255), outline=INK, width=5)
t2 = "Пишите в комментарии ваше мнение"; f2 = F(FX, 50); tw = d.textlength(t2, font=f2); d.text(((W - tw) / 2, 1160), t2, font=f2, fill=INK)
q.save(f"{OUT}/question.png")

# ---------- 5. обложка (без лица, хук-интрига) ----------
C = Image.new("RGB", (W, H), (248, 242, 227))
d = ImageDraw.Draw(C)
for y in range(0, H, 44): d.line((0, y, W, y), fill=(236, 228, 208), width=1)
d.polygon([(-40, 220), (W + 40, 120), (W + 40, 260), (-40, 360)], fill=(214, 37, 43))
d.text((70, 170), "ПРОВЕРКА  ПРОВЕРКА  ПРОВЕРКА", font=F(FB, 70), fill=(255, 255, 255))
fh = F(FB, 215); lines = ["15K", "ЗА 67", "СЕКУНД?"]; ys = [520, 790, 1060]
bb = d.textbbox((70, ys[1]), lines[1], font=fh)
d.rounded_rectangle((bb[0] - 24, bb[1] - 18, bb[2] + 30, bb[3] + 18), 24, fill=(255, 226, 120))
for l, y in zip(lines, ys): d.text((70, y), l, font=fh, fill=(24, 22, 20))
d.text((72, 1420), "«Нейронка сама всё проанализирует».", font=F(FX, 50), fill=(24, 22, 20))
d.text((72, 1490), "Смотрю, что в кадре. Факты и источники.", font=F(IS, 44), fill=(70, 60, 50))
C = C.convert("RGBA"); C.alpha_composite(stamp("ЧТО В КАДРЕ?", 690, 1700, angle=-6, size=90))
C.convert("RGB").save(f"{OUT}/cover.png")
print("ok")
