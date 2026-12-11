"""Проверка текста ПЕРЕД озвучкой в HeyGen (Дима 08.12: орфография → пунктуация → ударения, только потом голос).
python3 tools/news/prevoice.py script.txt  → печатает ошибки/предупреждения и pronunciationDictionary для create_speech_without_player.
Ошибки (errors) исправить обязательно; предупреждения (warnings) проверить глазами по gramota.ru."""
import os, json, re, sys, os

D = json.load(open(os.path.join(os.path.dirname(__file__), "stress_dict.json")))
D = {k.lower(): v for k, v in D.items() if not k.startswith("_")}
YO = {"еще": "ещё", "ее": "её", "отчет": "отчёт", "счет": "счёт", "расчет": "расчёт", "учет": "учёт", "объем": "объём", "подъем": "подъём",
      "прием": "приём", "взлет": "взлёт", "полет": "полёт", "легкий": "лёгкий", "темный": "тёмный", "зеленый": "зелёный", "черный": "чёрный",
      "желтый": "жёлтый", "четко": "чётко", "причем": "причём", "четвертый": "четвёртый", "трех": "трёх", "четырех": "четырёх", "вперед": "вперёд",
      "идет": "идёт", "пойдет": "пойдёт", "придет": "придёт", "уйдет": "уйдёт", "растет": "растёт", "упадет": "упадёт", "пробьет": "пробьёт",
      "дает": "даёт", "берет": "берёт", "ведет": "ведёт", "несет": "несёт", "живет": "живёт", "зовет": "зовёт", "ждет": "ждёт", "врет": "врёт",
      "ведетесь": "ведётесь", "приведенных": "приведённых", "партнерам": "партнёрам", "партнеры": "партнёры", "партнер": "партнёр",
      "сольет": "сольёт", "слился": "слился", "пролет": "пролёт", "звезды": "звёзды", "лед": "лёд", "четенько": "чётенько", "трехсот": "трёхсот"}

def main(path):
    raw = open(path, encoding="utf-8").read()
    t = re.sub(r"<pron[^>]*>.*?</pron>", " ", raw)          # IPA-вставки не проверяем
    t = re.sub(r"\[[^\]]+\]", " ", t)                        # теги эмоций HeyGen
    errors, warns, used = [], [], {}
    if re.search(r"\d", t): errors.append("цифры → писать словами: " + ", ".join(sorted(set(re.findall(r"\d[\d.,]*", t)))))
    lat = sorted(set(re.findall(r"[A-Za-z]+", t)))
    if lat: errors.append("латиница → кириллицей, как говорит Дима: " + ", ".join(lat))
    for w in re.findall(r"[А-Яа-яЁё-]+", t):
        lw = w.lower()
        if lw in YO and YO[lw] != lw: errors.append(f"нужна ё: {w} → {YO[lw]}")
        if lw in D: used[lw] = D[lw]
        elif re.search(r"(сот|стам|стах|стами|десяти|надцати)$", lw): warns.append(f"числительное не в словаре — проверь ударение и добавь: {w}")
    for m in re.finditer(r"[^,.!?:;—(\s]\s+(а|но|что|чтобы|потому что)\s", t):
        warns.append(f"запятая перед «{m.group(1)}»? …{t[max(0, m.start()-20):m.end()+10].strip()}…")
    VW = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_words.json"), encoding="utf-8"))
    for b in VW["bad"]:
        m = re.search(b["pattern"], raw if b["pattern"] == "[A-Za-z]" else t, 0 if b.get("case_sensitive") else re.I)
        if m: errors.append(f"голос HeyGen: «{m.group(0)}» — {b['problem']} → {b['replace']}")
    if re.search(r"\s[,.!?:;]", t): errors.append("пробел перед знаком препинания")
    if re.search(r"[,.!?:;][^\s»)\]—]", t): warns.append("нет пробела после знака препинания")
    if t.count("!") > 3: warns.append("слишком много «!» — восклицание только в хуке и в громких местах")
    if not re.search(r"[.?!]\s*$", t.strip()): errors.append("последняя фраза без точки (нужна падающая интонация)")
    caps = sorted(set(w for w in re.findall(r"(?<![.!?]\s)(?<!^)\b[А-ЯЁ][а-яё]{2,}", t) if w.lower() not in D))
    if caps: warns.append("имена/бренды не в словаре — сверь ударение (gramota.ru / как говорит Дима) и добавь: " + ", ".join(caps))
    print(json.dumps({"errors": errors, "warnings": warns, "pronunciationDictionary": used}, ensure_ascii=False, indent=1))
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main(sys.argv[1])
