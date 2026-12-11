"""Сравнение нового аватар-рендера с эталоном — первым аватаром «Dima -- 1» (04.12).
python3 tools/news/avatar_compare.py twin.mp4 [out.jpg]
Печатает цифры движения и сохраняет лист кадров: сверху эталон, снизу новый (Read его глазами)."""
import sys, os, cv2, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "avatars", "reference_dima1.mp4")
def metrics(f, n=7):
    cap = cv2.VideoCapture(f); fps = cap.get(5) or 30; prev = None; up = []; lo = []; frames = []; i = 0
    step = None; total = int(cap.get(7)) or 1; step = max(1, total // n)
    while True:
        ok, fr = cap.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(fr, (fr.shape[1] // 4, fr.shape[0] // 4)), cv2.COLOR_BGR2GRAY).astype(np.int16)
        h = g.shape[0]
        if prev is not None:
            d = np.abs(g - prev); up.append(d[:int(h * .45)].mean()); lo.append(d[int(h * .45):].mean())
        prev = g
        if i % step == 0 and len(frames) < n: frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        i += 1
    up = np.array(up); lo = np.array(lo)
    return dict(sec=round(i / fps, 1), head=round(float(up.mean()), 2), hands=round(float(lo.mean()), 2),
                hands_active_pct=int(round((lo > lo.mean() * 1.3).mean() * 100))), frames
def strip(frames):
    ims = [Image.fromarray(x).resize((240, int(240 * x.shape[0] / x.shape[1]))) for x in frames]
    s = Image.new("RGB", (sum(i.width for i in ims), max(i.height for i in ims)), "white"); x = 0
    for im in ims: s.paste(im, (x, 0)); x += im.width
    return s
if __name__ == "__main__":
    new = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else "compare.jpg"
    mr, fr = metrics(REF); mn, fn = metrics(new)
    print("эталон Dima-1:", mr); print("новый:        ", mn)
    a, b = strip(fr), strip(fn); s = Image.new("RGB", (max(a.width, b.width), a.height + b.height), "white")
    s.paste(a, (0, 0)); s.paste(b, (0, a.height)); s.save(out); print("лист:", out)
