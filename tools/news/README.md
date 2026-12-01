# Новостной рилс — движок графики

`engine.py` рисует прозрачный слой (overlay.webm, VP9 с альфой) поверх b-roll:
газета-обложка с первого кадра → штамп → карточки сцен под слова голоса → «ПОДПИСЫВАЙТЕСЬ».
Титры — слово в слово по таймингам ElevenLabs Scribe.

```
python3 engine.py spec.json words.json OUT          # OUT/overlay.webm, OUT/dim.png, OUT/timing.json
PREVIEW=1 python3 engine.py spec.json words.json OUT  # OUT/sheet.jpg — проверка кадров
PREVIEW=3.5,10,15 ...                                 # конкретные секунды
```

Типы сцен: `headline`, `counter`, `bars`, `rows`, `big` (+`arrow: down|up`). У любой сцены может быть `stamp`.
Момент (cue): `"слово"` | `{"word":"слово","n":2,"end":true,"shift":-0.2}` | `{"t":3.5}`.
`ai_note` — маленькая неприметная пометка внизу слева (по умолчанию «Голос скопирован ИИ», так просил Дима 01.12).
`replace` — что показать вместо сказанного слова в титрах (тезер → USDT). `hide` — слова-паразиты, которые не показывать.
Пример: `example_spec.json` + `example_words.json` (новость 01.12.2026).

Эту папку `tools/` и `log/` при ежемесячной очистке репозитория НЕ удалять.

music: https://ai-music-tracks.s3.us-east-1.amazonaws.com/0934d8df-6d59-4e08-a425-616c3d70eda9/7c441f0e-9cd1-40c2-be03-0e7f94f09533.mp3 (тихий фон для новостей, 56 с; в compose: volume 0.08, duckTo 0.05, fadeMs 400; голос всегда через voice-isolator, чтобы не фонил)
