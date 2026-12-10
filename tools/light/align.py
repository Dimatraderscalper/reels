#!/usr/bin/env python3
"""words.json из озвучки без тайм-кодов HeyGen: faster-whisper (слова с временем) + выравнивание по тексту сценария.
python3 align.py voice.mp3 script.txt words.json  — слова берутся из сценария (как написано), время из Whisper;
непойманные слова получают время интерполяцией между соседями."""
import difflib, json, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
def nrm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е").replace("́", ""))
def main(audio, script, out):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(a, language="ru", word_timestamps=True, beam_size=5, initial_prompt=open(script).read())
    H = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
    S = [w for w in open(script).read().replace("́", "").split() if nrm(w)]
    sm = difflib.SequenceMatcher(a=[nrm(x) for x in S], b=[nrm(h[0]) for h in H], autojunk=False)
    T = [None] * len(S)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): T[blk.a + k] = (H[blk.b + k][1], H[blk.b + k][2])
    for op, i1, i2, j1, j2 in sm.get_opcodes():   # замены: раздаём время куска Whisper поровну
        if op == "replace" and j2 > j1:
            s0, e0 = H[j1][1], H[j2 - 1][2]; n = i2 - i1
            for k in range(n): T[i1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
    for i in range(len(S)):
        if T[i] is None:
            p = next((T[j][1] for j in range(i - 1, -1, -1) if T[j]), 0.0)
            q = next((T[j][0] for j in range(i + 1, len(S)) if T[j]), p + .3)
            T[i] = (p, max(p + .05, q))
    W = [{"w": w, "s": round(t[0], 3), "e": round(t[1], 3)} for w, t in zip(S, T)]
    json.dump(W, open(out, "w"), ensure_ascii=False, indent=0)
    miss = sum(1 for k in range(len(S)) if not any(b.a <= k < b.a + b.size for b in sm.get_matching_blocks()))
    print("words", len(W), "not matched", miss, "| whisper:", " ".join(h[0] for h in H))
if __name__ == "__main__":
    main(*sys.argv[1:4])
