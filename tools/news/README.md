# Новостной рилс — движок графики

> **КАРТА КОДА** (Дима 07.12.2026): перед работой с кодом поставь graphify и сверься с картой — `pip install --break-system-packages -q graphifyy && cd <репо>/tools && graphify update .`, потом `graphify query "…"` / `explain` / `def` / `outline`. Подробно — tools/GRAPHIFY.md. Не вышло — работай как раньше.

`engine.py` рисует прозрачный слой (overlay.webm, VP9 с альфой) поверх b-roll:
газета-обложка с первого кадра → штамп → карточки сцен под слова голоса → «ПОДПИСЫВАЙТЕСЬ».
Титры — слово в слово по таймингам ElevenLabs Scribe.

```
python3 engine.py spec.json words.json OUT          # OUT/overlay.webm, OUT/dim.png, OUT/timing.json
PREVIEW=1 python3 engine.py spec.json words.json OUT  # OUT/sheet.jpg — проверка кадров
PREVIEW=3.5,10,15 ...                                 # конкретные секунды
```

Типы сцен: `headline`, `counter`, `bars`, `rows`, `big` (+`arrow: down|up`), `chart` (свечи + уровни + пометки, см. tools/top/README.md). У любой сцены может быть `stamp`.
Обложка: по умолчанию газета; `"cover": {"style": "loud", "headline": "…"}` — крупные «громкие слова» (для топ-роликов).
Момент (cue): `"слово"` | `{"word":"слово","n":2,"end":true,"shift":-0.2}` | `{"t":3.5}`.
`"light": true` — светлый фон (Дима 04.12: «не нравится тёмный фон, хочу светлый»): мелкие подписи внизу тёмные, в render.py фон — светлый lavfi-градиент
(`lavfi:gradients=s=1080x1920:n=3:c0=0xfdf3e1:c1=0xdbe9fb:c2=0xfde4d0:speed=0.008:r=30`) и прозрачный dim (пример media/2026-12-06/el/plan.json).
`ai_note` — маленькая неприметная пометка внизу слева (по умолчанию «Голос скопирован ИИ», так просил Дима 01.12).
`replace` — что показать вместо сказанного слова в титрах (тезер → USDT). `hide` — слова-паразиты, которые не показывать.
Пример: `example_spec.json` + `example_words.json` (новость 01.12.2026).

Все эффекты и стиль Димы (лупа, зум, зоны, цели, потенциалы, «Стекло», «Шляпа», слова-удары, плашки титров, жёлтый финал) — в `EFFECTS.md`. МИКСОВАТЬ.

Эту папку `tools/` и `log/` при ежемесячной очистке репозитория НЕ удалять.

music: https://ai-music-tracks.s3.us-east-1.amazonaws.com/0934d8df-6d59-4e08-a425-616c3d70eda9/7c441f0e-9cd1-40c2-be03-0e7f94f09533.mp3 (тихий спокойный фон; 01.12 Дима: «маленько тихую музыку спокойную» — volume 0.08, duckTo 0.05, fadeMs 400, loop; звуки sfx.py не класть; голос TTS не чистить)


sfx.py — звуковая подложка: каждый раз РАЗНАЯ музыка (генерируется в ElevenLabs Music под настроение новости) + РАЗНЫЕ звуки под графику
(кит toy/arcade/glass/cartoon/news выбирается по дате: свуши/переходы, поп/клик на строки, удар/боинг на штампы, тиканье+дзынь на счётчик,
перезвон на финальный вопрос). Музыка сама приглушается под голосом по таймингам слов. Дима 01.12: «музыку разную постоянно и весёлую…
и звуки разные тоже во все ролики, всегда разные».
```
python3 sfx.py spec.json words.json OUT/timing.json OUT/bed.mp3 music.mp3   # → compose music {audioUrl: raw bed.mp3, volume: 1}, без duckTo
sh studio_voice.sh tts.mp3 voice.mp3                                         # студийный голос (рецепт «версия 3» без шумодава)
```

## Банк звуков
Свои звуки и музыка — tools/audio_bank/ (см. README там). Брать оттуда в дополнение к HeyGen search_audio_sounds, всё тихо, набор каждый раз разный.
