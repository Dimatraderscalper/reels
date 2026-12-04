#!/usr/bin/env python3
"""Звуковая подложка новостного рилса: музыка + звуки под графику, каждый раз РАЗНЫЕ.

Дима 01.12.2026: «добавляй не только музыку, разную постоянно и весёлую и т. д. под новости,
но и звуки разные тоже во все ролики, всегда разные». Голос Димы этот скрипт НЕ трогает.

Звуки синтезируются здесь (между ними чистая тишина — ничего не «фонит»). Набор звуков (кит)
и их параметры выбираются по seed (по умолчанию — дата из spec.json), так что каждый ролик звучит иначе.
Музыка (если передана) приглушается под голосом по таймингам слов и смешивается со звуками.

python3 sfx.py spec.json words.json OUT/timing.json OUT/bed.mp3 [music.mp3] [seed]
→ в vidiq_compose: music {audioUrl: raw bed.mp3, volume: 1} (без duckTo — приглушение уже внутри).
"""
import json, os, re, subprocess, sys, wave, zlib
import numpy as np

SR = 44100
MUSIC_LEVEL = 0.09   # музыка в паузах — тихо (Дима: «музыку не громко»)
MUSIC_UNDER = 0.045  # музыка под голосом
SFX_LEVEL = 0.16     # звуки тише (Дима 04.12: «звуки свечей… делай маленько тише, чтобы не бились в ухо»)


def norm(s):
    return re.sub(r"[^\wё-]", "", s.lower().replace("ё", "е"))


def tt(d): return np.arange(int(SR * d)) / SR
def hp(x): return np.diff(np.diff(x, prepend=0), prepend=0)


def add(buf, t0, x, g=1.0):
    if t0 is None: return
    i = int(t0 * SR)
    if i >= len(buf) or i < 0: return
    e = min(len(buf), i + len(x)); buf[i:e] += g * x[:e - i]


def sweep(f0, f1, d, dec, harm=(1.0,), shape="sin"):
    t = tt(d); f = f0 * (f1 / f0) ** (t / d); ph = 2 * np.pi * np.cumsum(f) / SR
    if shape == "sq":
        x = np.sign(np.sin(ph)) * .5
    elif shape == "tri":
        x = 2 / np.pi * np.arcsin(np.sin(ph))
    else:
        x = sum(w * np.sin((k + 1) * ph) for k, w in enumerate(harm))
    return x * np.minimum(1, t / .003) * np.exp(-t * dec)


class Kit:
    def __init__(self, name, r):
        self.name, self.r = name, r
        self.p = 0.8 + 0.4 * r.random()   # сдвиг высоты — каждый ролик чуть другой

    def trans(self):
        k, p = self.name, self.p
        if k == "arcade": return sweep(300 * p, 1400 * p, .18, 8, shape="sq") * .6
        if k == "glass": return sweep(2400 * p, 3200 * p, .25, 14, harm=(1, .3)) * .5
        if k == "cartoon": return sweep(500 * p, 1600 * p, .22, 6, shape="tri") * .7
        d = .45 + .25 * self.r.random(); t = tt(d); env = np.sin(np.pi * t / d) ** 2
        y = np.convolve(self.r.standard_normal(len(t)), np.ones(9) / 9, mode="same")
        return (hp(y) * 2 + y * .6) * env * .55                                  # свуш

    def item(self):
        k, p = self.name, self.p
        if k == "arcade": return sweep(880 * p, 880 * p, .09, 25, shape="sq") * .5
        if k == "glass": return sweep(2093 * p, 2093 * p, .5, 9, harm=(1, .5, .2)) * .5
        if k == "cartoon": return sweep(700 * p, 1100 * p, .12, 20) * .8
        if k == "news": return sweep(1200 * p, 1200 * p, .05, 60, harm=(1, .4)) * .7   # клик
        return sweep(900 * p, 380 * p, .16, 26) * .9                                  # поп

    def stamp(self):
        k, p = self.name, self.p
        x = np.zeros(int(SR * 1.0))
        if k == "cartoon":
            t = tt(.5); f = 200 * p + 90 * np.sin(2 * np.pi * 10 * t) * np.exp(-t / .2)
            add(x, 0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * .9)    # боинг
        elif k == "arcade":
            add(x, 0, sweep(600 * p, 90, .35, 7, shape="sq") * .6)
        else:
            add(x, 0, sweep(110, 42, 1.0, 3.5) * .9)                                   # удар
            t = tt(.25); add(x, 0, np.sin(2 * np.pi * np.cumsum(140 + 120 * np.exp(-t * 60)) / SR) * np.exp(-t * 28) * .8)
        return x

    def tick(self): return sweep(2600 * self.p, 2400 * self.p, .03, 180) * .45

    def ding(self):
        k, p = self.name, self.p
        if k == "news":
            x = np.zeros(int(SR * 1.0)); add(x, 0, sweep(2637 * p, 2637 * p, .9, 5, harm=(1, .5)) * .5)
            add(x, .06, sweep(3520 * p, 3520 * p, .8, 6) * .35); return x
        if k == "arcade":
            x = np.zeros(int(SR * .5))
            for i, f in enumerate((988, 1319)): add(x, .08 * i, sweep(f * p, f * p, .25, 10, shape="sq") * .45)
            return x
        return sweep(1318 * p, 1318 * p, 1.1, 4.5, harm=(1, .5, .25)) * .55

    def end(self):
        x = np.zeros(int(SR * 1.6)); add(x, 0, self.trans(), .8)
        notes = {"arcade": (523, 659, 784, 1047), "glass": (1568, 2093, 2637), "cartoon": (392, 523, 659)}.get(self.name, (1047, 1319, 1568))
        for i, f in enumerate(notes):
            add(x, .3 + .11 * i, sweep(f * self.p, f * self.p, .6, 6, harm=(1, .3)) * .45)
        return x


KITS = ["toy", "arcade", "glass", "cartoon", "news"]


def main(spec_p, words_p, timing_p, out_p, music_p=None, seed=None):
    spec = json.load(open(spec_p)); words = json.load(open(words_p)); tm = json.load(open(timing_p))
    off = tm.get("voice_offset", 0.25); total = tm["total"]; seg = tm["segments"]
    seed = int(seed) if seed not in (None, "") else zlib.crc32(spec.get("date", "").encode())
    r = np.random.default_rng(seed)
    kit = Kit(KITS[seed % len(KITS)], r)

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

    sfx = np.zeros(int(SR * (total + 1)))
    st = (spec.get("cover") or {}).get("stamp")
    if st: add(sfx, cue(st.get("at")), kit.stamp())
    for i, sc in enumerate(spec.get("scenes", [])):
        if i + 1 < len(seg): add(sfx, seg[i + 1] - 0.12, kit.trans())
        if sc.get("stamp"): add(sfx, cue(sc["stamp"].get("at")), kit.stamp())
        for it in (sc.get("rows") or []) + (sc.get("items") or []):
            if it.get("at"): add(sfx, cue(it["at"]), kit.item())
        if sc.get("type") == "counter" and isinstance(sc.get("count"), list):
            a, b = cue(sc["count"][0]), cue(sc["count"][1])
            if a is not None and b is not None:
                t = a
                while t < b - 0.05: add(sfx, t, kit.tick()); t += 0.09
                add(sfx, b, kit.ding())
        if sc.get("type") == "big" and sc.get("arrow") and i + 1 < len(seg):
            add(sfx, seg[i + 1] + 0.3, kit.stamp(), .8)
    if tm.get("end"): add(sfx, tm["end"], kit.end())
    sfx = sfx[:int(SR * total)]
    sfx = sfx / (np.max(np.abs(sfx)) or 1) * SFX_LEVEL

    out = sfx.copy()
    if music_p:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", music_p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        m = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
        if len(m) < len(out): m = np.tile(m, int(np.ceil(len(out) / max(len(m), 1))))
        m = m[:len(out)]
        m = m / (np.sqrt(np.mean(m ** 2)) or 1) * 0.25
        g = np.full(len(out), MUSIC_LEVEL)
        for w in words:
            a, b = int((w["s"] + off - .08) * SR), int((w["e"] + off + .12) * SR)
            g[max(a, 0):max(b, 0)] = MUSIC_UNDER
        k = int(SR * .25); g = np.convolve(g, np.ones(k) / k, mode="same")
        fade = int(SR * .6); g[:fade] *= np.linspace(0, 1, fade); g[-fade:] *= np.linspace(1, 0, fade)
        out = out + m * g
    out = np.clip(out, -0.98, 0.98)
    wav = out_p.rsplit(".", 1)[0] + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "160k", out_p], check=True)
    os.remove(wav)
    print(f"bed ok: kit={kit.name} seed={seed} music={'yes' if music_p else 'no'} -> {out_p}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else None, a[5] if len(a) > 5 else None)
