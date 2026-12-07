# Карта кода (graphify) — для КАЖДОЙ автозадачи, которая работает с этим репо

Дима (07.12.2026) сказал «да»: каждая задача ставит graphify и сверяется с картой кода, а не перечитывает все файлы подряд — так меньше токенов и быстрее.

## Шаг (≈ 15 с, бесплатно, без ИИ)
    pip install --break-system-packages -q graphifyy    # не вышло → uv tool install graphifyy
    cd <репо>/tools && graphify update .                  # карта → tools/graphify-out/

## Как пользоваться (из папки <репо>/tools)
- `graphify query "как собирается аватар-ролик"` — что связано с вопросом (файлы, разделы README, функции);
- `graphify explain "render.py"` / `graphify explain "build"` — узел и его связи;
- `graphify def build` · `graphify callers build` · `graphify outline news/engine.py` — где определено, кто вызывает, оглавление файла со строками;
- `graphify section "news/AVATAR.md#Уроки"` — текст одного раздела README.
Сначала карта → потом читаешь ТОЛЬКО нужные строки (Read с offset/limit). Файлы, которые задача велит «ПРОЧИТАЙ ЦЕЛИКОМ», всё равно читай целиком — карта их не заменяет.

## Правила
- tools/graphify-out/ в git НЕ коммить (есть в .gitignore).
- Не поставилось или ошибка — работай как раньше, Диме не пиши.
