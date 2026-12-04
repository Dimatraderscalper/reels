#!/usr/bin/env python3
"""Подложка для светлого движка: тихая музыка (приглушается под голосом) + звуки по событиям анимации (timing.json["sfx"]).
Уровни те же, что в news/sfx.py (Дима 04.12: «эффекты тише делай» → SFX_LEVEL 0.10). Голос не трогаем.
python3 bed.py words.json OUT/timing.json bed.mp3 music.mp3 [seed]"""
import json, os, subprocess, sys, wave, zlib
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "news"))
from sfx import Kit, KITS, add, SR, SFX_LEVEL, MUSIC_LEVEL, MUSIC_UNDER

def main(words_p, timing_p, out_p, music_p, seed=None):
    words = json.load(open(words_p)); tm = json.load(open(timing_p)); total = tm["total"]; off = tm.get("voice_offset", .25)
    seed = int(seed) if seed else zlib.crc32(out_p.encode())
    kit = Kit(KITS[seed % len(KITS)], np.random.default_rng(seed))
    gen = {"pop": (kit.item, .55), "whoosh": (kit.trans, .5), "trans": (kit.trans, .8), "tick": (kit.tick, .6),
           "ding": (kit.ding, .6), "stamp": (kit.stamp, 1.0), "end": (kit.end, .9)}
    ev = sorted(tm.get("sfx", []), key=lambda e: e["t"]); last = -9; buf = np.zeros(int(SR * (total + 2)))
    for e in ev:
        if e["t"] - last < .14 and e["k"] not in ("stamp", "end"): continue  # не частить
        f, g = gen.get(e["k"], (kit.item, .5)); add(buf, e["t"], f(), g); last = e["t"]
    buf = buf[:int(SR * total)]; buf = buf / (np.max(np.abs(buf)) or 1) * SFX_LEVEL
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", music_p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    m = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if len(m) < len(buf): m = np.tile(m, int(np.ceil(len(buf) / max(len(m), 1))))
    m = m[:len(buf)]; m = m / (np.sqrt(np.mean(m ** 2)) or 1) * .25
    g = np.full(len(buf), MUSIC_LEVEL)
    for w in words:
        a, b = int((w["s"] + off - .08) * SR), int((w["e"] + off + .12) * SR); g[max(a, 0):max(b, 0)] = MUSIC_UNDER
    k = int(SR * .25); g = np.convolve(g, np.ones(k) / k, mode="same")
    fd = int(SR * .6); g[:fd] *= np.linspace(0, 1, fd); g[-fd:] *= np.linspace(1, 0, fd)
    out = np.clip(buf + m * g, -.98, .98); wav = out_p + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "160k", out_p], check=True); os.remove(wav)
    print("bed ok", kit.name, len(ev), "events")

if __name__ == "__main__":
    a = sys.argv[1:]; main(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else None)
