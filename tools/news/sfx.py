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
GAIN = 0.95  # громко и чётко (Дима 01.12: «сделай нормальные звуки как раньше… чтобы их слышно было»)


def norm(s):
    return re.sub(r"[^\wё-]", "", s.lower().replace("ё", "е"))


rng = np.random.default_rng(5)


def tt(d): return np.arange(int(SR * d)) / SR
def hp(x): return np.diff(np.diff(x, prepend=0), prepend=0)


def add(buf, t0, x, g=1.0):
    i = int(t0 * SR); e = min(len(buf), i + len(x)); buf[i:e] += g * x[:e - i]


# звуки «как раньше» (из прошлых роликов Димы: свуш, поп, дзынь, удар, стук)
def whoosh(d=.6):
    t = tt(d); nz = rng.standard_normal(len(t)); env = np.sin(np.pi * t / d) ** 2
    y = np.convolve(nz, np.ones(9) / 9, mode="same"); return (hp(y) * 2 + y * .6) * env * .6


def pop():
    t = tt(.16); f = 900 - 450 * t / .16; ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 26) * .9 + .4 * hp(rng.standard_normal(len(t))) * np.exp(-t * 200)


def ding():
    t = tt(1.2); return (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 1976 * t) + .25 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 4.5) * .55


def knock():
    t = tt(.25); f = 140 + 120 * np.exp(-t * 60); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 28) + .5 * np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 160)


def impact():
    t = tt(1.0); f = 45 + 70 * np.exp(-t * 14); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 3.5) * .9


def stampfx():   # штамп: удар + стук
    x = np.zeros(int(SR * 1.0)); add(x, 0, impact(), .8); add(x, 0, knock(), .9); return x


def tick():
    t = tt(.03); return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 180) * .5


def endfx():     # финальный вопрос: свуш + дзынь
    x = np.zeros(int(SR * 1.6)); add(x, 0, whoosh(.5), .8); add(x, .35, ding(), 1.0); return x


plink = pop
boing = stampfx
chime = endfx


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
        if i + 1 < len(seg): ev.append((seg[i + 1] - 0.15, whoosh))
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
