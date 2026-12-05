"""Находит свайпы руки в треке (track.json): быстрые горизонтальные движения кончика указательного пальца справа налево.
    python3 swipes.py WORK [side]   → печатает времена свайпов (с) и пишет WORK/swipes.json
Дима 05.12: смена окна «Гала» — ровно на реальный свайп аватара, а не по таймеру."""
import json, sys, numpy as np
work = sys.argv[1]; side = sys.argv[2] if len(sys.argv) > 2 else "any"
T = json.load(open(f"{work}/track.json")); FR = T["frames"]; fps = T["fps"]; W = T["w"]
x = np.full(len(FR), np.nan); y = np.full(len(FR), np.nan)
for i, f in enumerate(FR):
    hs = f["hands"]
    if not hs: continue
    if side in ("left", "right"):
        h = (max if side == "right" else min)(hs, key=lambda h: h["lm"][0][0])
    else:
        h = min(hs, key=lambda h: h["lm"][8][1])  # самая поднятая
    x[i], y[i] = h["lm"][8][0], h["lm"][8][1]
ok = ~np.isnan(x)
v = np.zeros(len(FR))
for i in range(2, len(FR) - 2):
    if ok[i - 2] and ok[i + 2]: v[i] = (x[i + 2] - x[i - 2]) / 4 / W * fps   # доля ширины кадра в секунду
ev = []; i = 0
while i < len(FR):
    if v[i] < -0.35 or v[i] > 0.35:   # быстрое горизонтальное движение
        j = i
        while j < len(FR) and abs(v[j]) > 0.15: j += 1
        seg = range(i, j); pk = max(seg, key=lambda k: abs(v[k]))
        dist = (np.nanmax(x[i:j + 1]) - np.nanmin(x[i:j + 1])) / W if j > i else 0
        if dist > 0.06: ev.append({"t": round(pk / fps, 2), "dir": "left" if v[pk] < 0 else "right", "dist": round(float(dist), 3)})
        i = j + int(0.4 * fps)
    else: i += 1
json.dump(ev, open(f"{work}/swipes.json", "w"), indent=1)
print("свайпы:", ev, "| рука видна в", int(ok.mean() * 100), "% кадров")
