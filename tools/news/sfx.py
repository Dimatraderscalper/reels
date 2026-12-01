#!/usr/bin/env python3
"""Тихие игрушечные звуки под графику новостного рилса (Дима 01.12.2026:
«добавляй не музыку, а прикольные звуки тихие, игрушечные»).

Звуки синтезируются здесь же (чистая цифровая тишина между ними — ничего не «фонит»),
голос Димы не трогается. Результат — sfx.mp3 на всю длину ролика; в vidiq_compose
кладётся как music: {audioUrl: raw-ссылка, volume: 1} (громкость уже зашита тихой).

python3 sfx.py spec.json words.json OUT/timing.json OUT/sfx.mp3
"""
import json, re, subprocess, sys, wave
import numpy as np

SR = 44100
GAIN = 0.7  # пиковый уровень звуков (0.18 было не слышно под голосом — Дима 01.12 «нету звуков»)


def norm(s):
    return re.sub(r"[^\wё-]", "", s.lower().replace("ё", "е"))


def env(n, a=0.004, d=0.12):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def tone(f0, f1, dur, d=0.12, harm=(1.0,)):
    n = int(SR * dur); t = np.arange(n) / SR
    f = np.linspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(w * np.sin((k + 1) * ph) for k, w in enumerate(harm))
    return x * env(n, d=d)


def pop():      # мягкий «поп» — появление карточки
    return 0.9 * tone(900, 300, 0.09, d=0.03)


def plink():    # «плинк» — строка/пункт
    return 0.6 * tone(1568, 1568, 0.35, d=0.09, harm=(1, 0.3, 0.1))


def boing():    # игрушечный «боинг» — штамп
    n = int(SR * 0.45); t = np.arange(n) / SR
    f = 220 + 90 * np.sin(2 * np.pi * 9 * t) * np.exp(-t / 0.2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.8 * np.sin(ph) * env(n, d=0.16)


def ding():     # «дзынь» — цифра досчиталась
    return 0.55 * (tone(2093, 2093, 0.6, d=0.18, harm=(1, 0.4)) + 0.5 * tone(3136, 3136, 0.6, d=0.12))


def tick():     # тиканье счётчика
    return 0.35 * tone(2600, 2400, 0.025, d=0.008)


def chime():    # финальный вопрос — три ноты вверх
    out = np.zeros(int(SR * 0.9))
    for i, f in enumerate((1047, 1319, 1568)):
        s = 0.5 * tone(f, f, 0.5, d=0.15, harm=(1, 0.3)); o = int(SR * 0.12 * i)
        out[o:o + len(s)] += s
    return out


def main(spec_p, words_p, timing_p, out_p):
    spec = json.load(open(spec_p)); words = json.load(open(words_p)); tm = json.load(open(timing_p))
    off = tm.get("voice_offset", 0.25); total = tm["total"]; seg = tm["segments"]

    def cue(c):
        if c is None: return None
        if isinstance(c, (int, float)): return float(c)
        if isinstance(c, str): c = {"word": c}
        if "t" in c: return float(c["t"])
        key = norm(c["word"]); n = c.get("n", 1); k = 0
        for w in words:
            if norm(w["w"]).startswith(key):
                k += 1
                if k == n:
                    return (w["e"] if c.get("end") else w["s"]) + off + c.get("shift", 0)
        return None

    ev = []
    st = (spec.get("cover") or {}).get("stamp")
    if st: ev.append((cue(st.get("at")), boing))
    for i, sc in enumerate(spec.get("scenes", [])):
        if i + 1 < len(seg): ev.append((seg[i + 1], pop))
        if sc.get("stamp"): ev.append((cue(sc["stamp"].get("at")), boing))
        for r in sc.get("rows", []) or []:
            if r.get("at"): ev.append((cue(r["at"]), plink))
        for it in sc.get("items", []) or []:
            if it.get("at"): ev.append((cue(it["at"]), plink))
        if sc.get("type") == "counter" and isinstance(sc.get("count"), list):
            a, b = cue(sc["count"][0]), cue(sc["count"][1])
            if a is not None and b is not None:
                t = a
                while t < b - 0.05:
                    ev.append((t, tick)); t += 0.09
                ev.append((b, ding))
        if sc.get("type") == "big" and sc.get("arrow"):
            ev.append((seg[i + 1] + 0.25 if i + 1 < len(seg) else None, boing))
    if tm.get("end"): ev.append((tm["end"], chime))

    buf = np.zeros(int(SR * (total + 1)))
    for t, fn in ev:
        if t is None or t < 0 or t > total: continue
        s = fn(); o = int(SR * t); buf[o:o + len(s)] += s[:len(buf) - o]
    buf = buf[:int(SR * total)]
    pk = np.max(np.abs(buf)) or 1
    buf = buf / pk * GAIN
    pcm = (buf * 32767).astype(np.int16)
    wav = out_p.rsplit(".", 1)[0] + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "128k", out_p], check=True)
    print("sfx", len(ev), "events ->", out_p)


if __name__ == "__main__":
    main(*sys.argv[1:5])
