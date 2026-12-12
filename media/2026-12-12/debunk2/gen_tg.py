# Улики про Telegram (реальный скрин t.me/s/ORDEN_MAX, 12.12.2026 15:39) + партнёрка №6 + штамп
src = open("../debunk_src/assets.py", encoding="utf-8").read().split("# ---------- 1.")[0]
exec(src)
from PIL import Image, ImageDraw
SHOT = "tg_page.png"
head = crop_scale(SHOT, (0, 0, 1080, 95), 872, circles=[(112, 50, 275, 82)])
btn = crop_scale(SHOT, (110, 1830, 540, 1890), 872, circles=[(100, 8, 420, 52)])
c4 = paper_card("УЛИКА №4", [
    ("txt", "Канал из его шапки — «ПЕРЕХОДНИК»", F(FX, 40), INK), ("img", head),
    ("txt", "24 подписчика, создан 6 октября. Внутри одна кнопка — в закрытый канал:", F(IS, 32), (70, 60, 50, 255)), ("img", btn),
    ("txt", "Скрин t.me/s/ORDEN_MAX, 12.12.2026", F(IS, 28), (110, 100, 90, 255))],
    angle=-3.6, cy=1150)
c4.save("assets/card_tg1.png")
txt = crop_scale(SHOT, (100, 1230, 1000, 1700), 872, circles=[(40, 20, 780, 95), (20, 200, 370, 255), (20, 400, 360, 455)])
c5 = paper_card("УЛИКА №5", [
    ("txt", "Что обещают в переходнике", F(FX, 40), INK), ("img", txt),
    ("txt", "«Торгую в плюс» — ни одной выписки, ни одного подтверждения", F(IS, 32), (70, 60, 50, 255)),
    ("txt", "Скрин t.me/s/ORDEN_MAX, 12.12.2026", F(IS, 28), (110, 100, 90, 255))],
    angle=4.2, cy=1120)
c5.save("assets/card_tg2.png")
big = Image.new("RGBA", (872, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
d.rounded_rectangle((0, 0, 871, 229), 14, fill=(255, 226, 120, 255))
d.text((30, 20), "до 80%", font=F(FB, 150), fill=INK); d.text((560, 70), "комиссии", font=F(FX, 58), fill=INK)
c6 = paper_card("УЛИКА №6", [
    ("txt", "ПАРТНЁРКА POCKET OPTION", F(IB, 34), (90, 80, 70, 255)), ("img", big),
    ("txt", "«Up to 80% commission» — с торговой активности приведённых клиентов", F(IS, 34), INK),
    ("txt", "Цитата: affiliate.pocketoption.com", F(IS, 28), (110, 100, 90, 255))],
    angle=-3.2, cy=1190)
c6.save("assets/card6.png")
stamp("БЕЗ ПРУФОВ", 560, 640, angle=-8, size=96).save("assets/stamp_noproof.png")
print("ok")
