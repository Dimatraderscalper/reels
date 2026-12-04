"""Гала, шаг 4: тихие звуки под окна + тихая спокойная музыка (каждый раз разные — seed).

    python3 sfx.py WORK/events.json DURATION SEED WORK/bed.wav

Звуки: open — свуш+поп, swipe — клик+свуш, tap — клик+поп, mark — тихий поп, close — обратный свуш, chime — перезвон.
Голос Димы сюда не входит и НЕ обрабатывается — gala.sh кладёт эту подложку под его звук как есть.
"""
import json, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

events = json.load(open(sys.argv[1])); DUR = float(sys.argv[2]); seed = int(sys.argv[3]); outp = sys.argv[4]
SR = 48000; N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(seed)

def add(sig, t, gain=1.0, pan=0.0):
    i = int(max(0, t) * SR); j = min(N, i + len(sig))
    if j <= i: return
    s = sig[: j - i] * gain
    L[i:j] += s * np.sqrt((1 - pan) / 2); R[i:j] += s * np.sqrt((1 + pan) / 2)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)

def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)

def whoosh(dur, lo, hi, rise, rev=False):
    n = int(dur * SR); x = rng.standard_normal(n)
    a = bp(x, lo, lo * 3); b = bp(x, hi / 3, hi); m = np.linspace(0, 1, n) ** 0.7
    y = a * (1 - m) + b * m; t = np.arange(n) / SR
    e = np.where(t < rise, (t / rise) ** 2, np.exp(-(t - rise) / (dur * 0.35)))
    y = y * e / (np.abs(y).max() + 1e-9)
    return y[::-1] if rev else y

def pop(f0, f1, dur=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.018)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.035)

def click(freq):
    n = int(0.05 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * freq * t) * env(n, 0.0005, 0.008) + bp(rng.standard_normal(n), 3000, 9000) * env(n, 0.0003, 0.004) * 0.6

def chime(base):
    n = int(1.6 * SR); t = np.arange(n) / SR
    s = sum(g * np.sin(2 * np.pi * base * m * t) for m, g in [(1, 1), (1.5, .55), (2, .25)])
    return s * env(n, 0.004, 0.45) / 1.8

# «кит» звуков меняется от ролика к ролику
kit = dict(pop=rng.uniform(850, 1300), click=rng.uniform(1700, 2900), hi=rng.uniform(2000, 3400), chime=rng.choice([1174.7, 1318.5, 1396.9, 1568.0]))
for e in events:
    t, k = e["t"], e["k"]
    if k == "open":
        add(whoosh(0.8, 180, kit["hi"] * 0.8, 0.45), t - 0.1, .24); add(pop(kit["pop"] + 150, kit["pop"] * 0.6), t + 0.2, .2)
    elif k == "swipe":
        add(click(kit["click"]), t - 0.12, .3); add(whoosh(0.6, 350, kit["hi"], 0.22), t - 0.08, .26, pan=-0.25)
    elif k == "tap":
        add(click(kit["click"]), t - 0.1, .36); add(pop(kit["pop"] * 0.7, kit["pop"] * 0.42), t - 0.05, .18)
    elif k == "mark":
        add(pop(kit["pop"] + rng.uniform(-80, 120), kit["pop"] * 0.62), t, .15)
    elif k == "close":
        add(whoosh(0.6, 200, kit["hi"] * 0.6, 0.3, rev=True), t - 0.15, .2)
    elif k == "chime":
        add(chime(kit["chime"]), t, .22)

# тихая спокойная музыка: мягкие аккорды + редкие ноты, прогрессия случайная
PROGS = [[[174.6, 220.0, 261.6, 329.6], [164.8, 196.0, 246.9, 293.7], [146.8, 174.6, 220.0, 261.6], [130.8, 164.8, 196.0, 246.9]],
         [[130.8, 164.8, 196.0, 246.9], [110.0, 130.8, 164.8, 196.0], [174.6, 220.0, 261.6, 329.6], [196.0, 246.9, 293.7, 349.2]],
         [[146.8, 185.0, 220.0, 277.2], [123.5, 146.8, 185.0, 220.0], [164.8, 196.0, 246.9, 293.7], [110.0, 138.6, 164.8, 207.7]]]
prog = PROGS[int(rng.integers(len(PROGS)))]
def pad(freqs, dur):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        for det in (-0.6, 0.6): s += np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6.28))
    s *= np.minimum(1, t / 0.9) * np.clip((dur - t) / 0.9, 0, 1)
    return sosfilt(butter(2, 1400, btype="low", fs=SR, output="sos"), s) / len(freqs) / 2
seg = max(2.5, DUR / 4)
for i in range(int(np.ceil(DUR / seg))):
    add(pad(prog[i % 4], seg + 0.9), max(0, i * seg - 0.45), .10)
step = rng.uniform(0.75, 1.05); t = 0.4
while t < DUR - 0.5:
    f = rng.choice(prog[int(t / seg) % 4]) * 2
    n = int(0.9 * SR); tt = np.arange(n) / SR
    add((np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * env(n, 0.005, 0.28), t, .045, pan=rng.uniform(-.35, .35))
    t += step

fade = int(0.6 * SR)
for ch in (L, R): ch[-fade:] *= np.linspace(1, 0, fade)
g = 10 ** (-6 / 20) / max(np.abs(L).max(), np.abs(R).max(), 1e-9)
pcm = (np.clip(np.stack([L * g, R * g], 1), -1, 1) * 32767).astype(np.int16)
with wave.open(outp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("sfx:", len(events), "событий, прогрессия", PROGS.index(prog), "→", outp)
