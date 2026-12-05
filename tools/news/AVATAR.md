# ⚠️⚠️ ГЛАВНОЕ С 05.12 21:46 (важнее раздела ниже)
Дима: «глаза постоянно смотрят почти в одну точку — надо маленько шевелить. Хотя бы чуть веселее меня можно. Чередуй.
Обложки меняй. Видео миксуй. Чуть длиннее ролики, секунд по 30–35. Более быстрее, чтобы я говорил, и интереснее темы —
чтобы в 30 секунд, к примеру, 3 темы было разные. В ролике миксуй свечи, линии и ещё чё-нибудь, можешь туда и галу
виртуально вставлять, на новости какие-нибудь интересные. Без руки — чисто представь, что рука листает, а руки нет».
1) ДЛИНА 30–35 с (≈80–95 слов при speed 1.1), ТРИ разные темы/новости в одном ролике: хук → тема 1 → «в то же время…» тема 2 →
   «и ещё…» тема 3 → вопрос. Темы — самые интересные за сутки, каждая проверена (2 источника).
2) ГОЛОС: create_speech_without_player(voiceId, текст, language "ru", speed 1.1, mp3) → проверка трудных мест →
   create_video_from_avatar(audioUrl=…). Не по script.
3) motionPrompt (руки по-прежнему НЕ показываем), чередуй настроение по журналу («настроение весёлое/спокойное»):
   «NO hand gestures: both hands stay down out of frame for the whole video. Eyes are alive: natural blinking, every few seconds
   the eyes glance briefly left, right or slightly up as if thinking, then come back to the camera — never a fixed stare.
   Natural head movement: nods, small tilts and turns. Slowly swivels the gaming chair a little left and right a few times.
   <ВЕСЁЛОЕ: Upbeat, friendly, energetic mood with frequent light smiles and a playful raised eyebrow. |
    СПОКОЙНОЕ: Calm confident mood with an occasional soft smile.> All motion smooth and fluid.»
4) ВЕРХ — МИКС, на каждую тему своя сцена (tools/light): "gala" (стеклянные окна-новости, slides, листаются невидимой рукой),
   "chart" со свечами ("candles": реальные OHLC Binance, "hide_line": true, "reveal"), "chart" с линией и бейджами, bars/versus.
   Минимум 2 разных типа сцен в ролике, набор не как в прошлом. Числа в окнах — с неразрывным пробелом (42\u00a0000, $3,5\u00a0млрд).
5) ЦИФРЫ ПАДЕНИЯ (Дима 05.12 22:08: «бери всегда самый минимум, понял?»): при падении называй и рисуй САМЫЙ МИНИМУМ
   (low свечей Binance за период, проверь прямо перед записью голоса), а не первый пролив и не текущую цену; текущую — только
   как «сейчас отскок к …». Пример 05.12: ночью 42 000, вечером 40 833 → «сходил до 40 833».
6) ОБЛОЖКА каждый раз другая: новые цвета bg0/bg1/bg2, другая подача (вопрос / цифра / провокация / эмодзи), не повторять 3 прошлых.

# ⚠️ ГЛАВНОЕ С 05.12.2026 (важнее всего ниже и текста автозадач)
Дима 05.12: «без жестов… камера приближенно, крутился на стуле и головой двигал… сверху без слов — график на светлом фоне,
стрелками и приближением… в конце вопрос на весь экран, меня замутни, последние 5 секунд… обложку на весь экран, хук-интрига,
меня не надо на обложку… маленько тёплую коррекцию».
1) HeyGen: motionExpressiveness "less", motionPrompt РОВНО такой (жестов НЕТ):
   «NO hand gestures at all: both hands stay down, resting still in his lap below the frame for the whole video, never raised.
   Only natural head movement: calm nods, slight head tilts, looking at the camera. Slowly and smoothly swivels the gaming chair
   a little left and right a few times. All motion slow, smooth and fluid, relaxed confident man talking to friends.»
   (раздел «Жесты» ниже — пока НЕ использовать.)
2) Монтаж — ТОЛЬКО tools/light (engine.py + bed.py + render.py), читать tools/light/README.md и example_spec.json.
   Старый tools/news/engine.py (тёмный фон, слова, свечи) для аватар-роликов больше НЕ использовать.
3) Сверху без слов и субтитров: один график, стрелки, наезды. Обложка на весь экран без лица, новый хук-интрига.
   Финал: вопрос на весь экран последние 5 с, Дима размыт. Камера на Диму крупно + наезды. Тёплая коррекция мягкая.
4) Ролик 20–25 с — это по-прежнему (Эллиотт-обучалка была исключением).
5) ПРОИЗНОШЕНИЕ (Дима 05.12: «вместо волны C произносит се» — большой косяк): в script для HeyGen НИКАКИХ латинских букв и
   аббревиатур — пиши так, как Дима говорит: A, B, C → «а, бэ, цэ»; ETF → «и-ти-эф»; BTC → «биток»; USDT → «юсдт»; SEC → «эс-и-си»;
   CEO → «гендиректор»; X (соцсеть) → «икс». Названия компаний — по-русски («Бинанс», «Тесла»). Перед отправкой проверь script
   регуляркой [A-Za-z] — должно быть пусто. Одиночную букву «а» HeyGen глотает как союз (05.12: «он не сказал а, только бэ цэ») —
   ПРОВЕРЕНО Димой на слух 05.12 (лучший вариант): буквы ЗАГЛАВНЫМИ, через запятую после тире —
   «коррекция из трёх волн — А, Бэ, Цэ». Строчная одиночная «а» читается как вздох «эаэа» — так НЕ писать.
   ВАЖНО (05.12, 3 пересъёмки): видео по script озвучивает текст заново и может снова проглотить «а». Надёжный путь:
   1) create_speech_without_player(voiceId, весь текст, language "ru", mp3) → голос целиком;
   2) проверить сомнительные места (буквы, термины) — Scribe по этому mp3;
   3) create_video_from_avatar(avatarId, audioUrl = audio_url из шага 1, motionExpressiveness "less", motionPrompt) —
      губы подгоняются под готовый голос, звук не меняется.
   Для писем с буквами А/Б/В формула, одобренная Димой: «из трёх волн — А, Бэ, Цэ. Первая — волна А».

# Аватар-ролики Димы: «я снизу, а ты видео сверху»

Дима, 03.12.2026: «аватар сделаю и будешь делать ролики, я снизу, а ты видео сверху, и будешь соединять. И сам монтировать».
Дима, 04.12.2026: «голос хайген бери» · «больше с элевен лабс не бери голос, в хай ген уже всё готовое».
Дима, 04.12.2026 (главное ТЗ): «чтобы моя рука показывала пальцем вверх… или жестикулировала маленько… чтобы в каждом ролике
делались какие-то определённые жесты, чтобы я маленько мог крутиться на кресле… Пускай каждый ролик будет секунд по 20–25, чтобы
ролик был безумно интересный. Не только про свечи, не только про тени, а именно даже пускай это будет новость… и потом задать
в конце зрителям вопрос… поменьше звуковых эффектов, делай громкость звуковых эффектов чуть ниже, добавляй маленько музыки…
фоновая, тихая… будь маленько умнее, учись и обучайся сам».

## HeyGen (коннектор Heygen_MCP, тариф Creator, 600 кредитов/мес, сброс 4-го числа)
- Двойник: look **«Dima -- 1»** `avatar_id = 0e3c74d32e1a4d35b5bef72b5d4ed573` (digital_twin, 1920×1080, кресло, фон-акустика).
  Группа `6d280859c6d14ccd8a3ee48e266ced99`. Новые образы (одежда/фон) — create_avatar_looks (Дима жмёт «создать» в карточке);
  когда появятся — чередовать, для движения: `engine {"type":"heygen-avatar-6-turbo","reference_look_id": "0e3c…"}`.
- Голос Димы в HeyGen: `voice_id = 472b9dea62bf4c56ba862024a3b3b599`,
  `voiceSettings = {"engine_settings": {"engine_type": "heygen_voice", "model": "heygen-voice-1"}}`.
  Голос НЕ из ElevenLabs. Звук из видео HeyGen — как есть, без обработки.
- Видео: `create_video_from_avatar(avatarId, script, voiceId, voiceSettings, motionExpressiveness "default", motionPrompt, title)`
  → `get_video` раз в 30 с → `files2.heygen.ai/...mp4` (домен *.heygen.ai разрешён 04.12). ~8 кредитов за 20–25 с (Avatar 6 Turbo).
- `show_video` в автозадаче НЕ вызывать (ролик — часть монтажа).

## Жесты — в КАЖДОМ ролике свои (motionPrompt, англ., до 4 ПЛАВНЫХ действий по ходу текста)
Набор, миксуй и меняй порядок; не повторяй набор прошлого ролика (журнал «жесты»):
- raises index finger up as if saying "listen" / "attention"
- small dismissive wave of the hand + slight smirk (фейк, ерунда)
- open-palm explaining gestures with both hands, hands rising and lowering
- counts on fingers one, two (перечисление)
- points down/forward at the screen above (на график)
- thumbs up (хорошая новость) · shrugs shoulders (непонятно)
- swivels the gaming chair slightly left and right · leans back relaxed · leans forward for the final question, open hand toward camera
- natural head nods, short laugh on «хех»
Всегда: «Relaxed confident man in a gaming chair talking to friends», calm, lively. motionExpressiveness "default".
ПЛАВНО (Дима 04.12, 23:57: «давай плавное жестикулирование»): в КАЖДЫЙ motionPrompt добавлять в начало
«All hand and body movements are slow, smooth and fluid, gently easing in and out, never sudden or jerky; hands move calmly
at chest height and return softly to rest between gestures.» Не больше 4 жестов на ролик, без резких взмахов и быстрых тычков (это ГЛАВНЕЕ «4–6 действий» в тексте автозадач).
Тёплая коррекция аватара (руки были бледные): WARM в news/render.py и light/render.py — включена всегда, не убирать.

## Ролик 20–25 с (50–65 слов)
1) Хук-новость/громкие слова (2–4 с) → 2) суть «по полкам» (12–15 с) → 3) полноценный вопрос зрителям + «Пишите в комментариях».
Темы миксуй: горячие новости крипты/техно/миллиардеров (Маск, Хуанг, ETF, биржи, регулирование…), разоблачение фейков,
торговые приёмы. Всё сверено минимум в 2 надёжных источниках; вирусный слух = подаём как «говорят… так вот, это фейк» только
если есть фактчек. Стиль — /topics/dima-style.md, ровно одно «э-э», без «Подписывайтесь».

## Монтаж (engine.py `"layout": "split"`)
- Верх 0…1190: графика (обложка loud+box, headline/counter/rows, chart с эффектами, slams, жёлтый финал) — 2–4 эффекта.
- Жёлтый шов 1190; низ 1190…1920: двойник (`render.py` plan `"avatar": {"src": "twin.mp4", "y": 1190, "focus": 0.3}`).
- Надписей про ИИ в кадре и в подписи НЕТ (Дима 04.12: «больше не подписывай, что ролики… сделанные с ИИ… пускай типа они живой»): `"ai_note": ""` — ставить ЯВНО в spec аватар-роликов. Уточнение Димы 04.12: «там, где ты делаешь чисто голос, там метку делай из элевен лабс» — в роликах только с голосом ElevenLabs строка «Голос скопирован ИИ» остаётся (это значение по умолчанию в engine.py).
- Тайминги слов: звук из mp4 → mp3 → в репо media/<дата>/voice.mp3 (raw-ссылка) → ElevenLabs creative_attach_reference_file
  (url) → creative_transcribe_audio (eleven_scribe_v1, connect_from узел аудио) → words.json; «э-э-э»/«а-а-а» → hide.
- Музыка (с 04.12 — из HeyGen, бесплатно): `mcp__Heygen_MCP__search_audio_sounds(query, type "music", limit 10)` — query каждый раз
  другой жанр («calm lo-fi background, no vocals», «soft warm acoustic background», «light playful pizzicato background», «minimal
  ambient electronic background», «gentle jazzy rhodes background» …), трек ≥ длины ролика, не из 5 прошлых (id в журнале).
  `curl -sL -o music.wav "<audio_url>"` (домен heygen-product.s3-accelerate.amazonaws.com разрешён 04.12) →
  `ffmpeg -i music.wav -c:a libmp3lame -q:a 3 music.mp3` → в sfx.py. Тихо (sfx.py: MUSIC_*). ElevenLabs Music — только запасной вариант
  (duration_seconds 30), если HeyGen не отдал трек.
- Звуки можно брать оттуда же: `search_audio_sounds(type "sound_effects")` — тоже тихо.
- Звуки: sfx.py `SFX_LEVEL = 0.10` (04.12 вечером Дима: «эффекты тише делай»). Не повышать, даже если в тексте задачи написано 0.16.
- render.py: voice = mp3 из видео HeyGen, voice_offset 0.25, avatar стартует вместе с голосом.


## Косяки 05.12 (Эллиотт, 7 версий) — НЕ ПОВТОРЯТЬ
- Латинские буквы в script → HeyGen читает по-английски («C» = «се»). Только кириллица.
- Строчная одиночная «а» → проглатывается вздохом «эаэа»; «волна а, волна бэ» — тоже. Работает: «из трёх волн — А, Бэ, Цэ. Первая — волна А».
- Видео по script каждый раз озвучивается заново и может испортить то, что было чисто в пробе. Поэтому ВСЕГДА: голос через
  create_speech_without_player → проверить трудные места (Scribe) → видео по audioUrl.
- Жесты руками у двойника выглядят неестественно (бледные руки) → пока без жестов (motionPrompt «без жестов»).
- Тёмный фон и слова сверху Диме не нравятся → светлый движок, сверху только график, вопрос на весь экран последние 5 с.
- Лицо на обложке не нужно → обложка на весь экран, хук-интрига.
- Перед отправкой Диме смотри кадры И слушай сомнительные места: если не можешь проверить на слух — пришли ему кусок звука до видео.

## Уроки
- 05.12: голос HeyGen ≈ 2,6 слова/с — 60 слов дали 27,7 с (перебор). Для 20–25 с держать 45–50 слов. Scribe пишет числа цифрами (466, 1000) — в words.json заменить на слова-якоря до engine.py; якоря проверять на startswith («хай» ≠ «хая»). engine.py в полном рендере > 2 мин — запускать через nohup и ждать until-циклом.
- 05.12 (вечер): 52 слова → 23,4 с — норма. «Минимум за N лет» считать по Binance (когда цена последний раз была ниже) — проверяющий поймал «два года» вместо «три». Голос через create_speech_without_player с withTimestamps → видео по audioUrl: звук видео совпадает с TTS (сдвиг 0 мс по корреляции), тайминги слов можно брать прямо из TTS.
