#!/usr/bin/env python3
"""Сборка новостного рилса ЦЕЛИКОМ у себя, без vidIQ compose (Дима 01.12.2026: «видикью портит звук, собирай иначе»).

Голос — mp3 прямо из ElevenLabs, БЕЗ обработки (ни громкости, ни фильтров), подложка bed.mp3 (тихая музыка + звуки из sfx.py)
просто подмешивается под него. Картинка: b-roll (скачанные mp4) → кроп 1080×1920 → затемнение dim.png → графика overlay.webm.
vidIQ потом только публикует готовый файл (vidiq_video_upload по raw-ссылке GitHub).

python3 render.py plan.json OUT.mp4
plan.json = {
  "total": 46.21,
  "scenes": [{"src": "clip1.mp4", "dur": 5.0, "from": 0}, ...],   # локальные файлы или https-ссылки (videos.pexels.com)
  "dim": "out/dim.png", "overlay": "out/overlay.webm",
  "voice": "tts.mp3", "voice_offset": 0.25, "bed": "bed.mp3",
  "avatar": {"src": "avatar.mp4", "y": 1190, "focus": 0.35}   # необязательно: Дима снизу (spec "layout": "split")
}
avatar — его клип с перерисованным под голос ртом (ElevenLabs sync-lipsync-v3 / heygen-avatar6); звук аватара НЕ берём,
голос только tts.mp3 как есть. Аватар стартует вместе с голосом (voice_offset), первый/последний кадр держатся.
focus — где лицо по вертикали (0 — верх кадра, 1 — низ) при обрезке в полосу 1080×(1920−y).
"""
import json, os, subprocess, sys, tempfile, urllib.request
# тёплая коррекция аватара (Дима 04.12: руки бледные → «тёплую коррекцию»)
WARM = "colorbalance=rs=.03:bs=-.03:rm=.04:gm=.005:bm=-.04:rh=.01:bh=-.02,eq=saturation=1.08:contrast=1.03:gamma=0.99"


def run(cmd):
    subprocess.run(cmd, check=True)


def fetch(src, d, i):
    if not src.startswith("http"): return src
    p = os.path.join(d, f"src{i}.mp4")
    if not os.path.exists(p):
        run(["curl", "-sfL", "-o", p, src])
    return p


def main(plan_p, out_p):
    plan = json.load(open(plan_p)); base = os.path.dirname(os.path.abspath(plan_p))
    P = lambda x: x if (x.startswith("http") or os.path.isabs(x)) else os.path.join(base, x)
    total = float(plan["total"]); tmp = tempfile.mkdtemp(prefix="render_")
    parts = []
    for i, sc in enumerate(plan["scenes"]):
        part = os.path.join(tmp, f"p{i:02d}.mp4")
        if sc["src"].startswith("lavfi:"):   # запасной фон, если стоки недоступны: lavfi:gradients=s=1080x1920:c0=0x0b1020:c1=0x1d2a55:speed=0.01
            inp = ["-f", "lavfi", "-i", sc["src"][6:] + f":d={sc['dur'] + 0.5:.2f}"]
        else:
            inp = ["-ss", str(sc.get("from", 0)), "-i", fetch(P(sc["src"]), tmp, i)]
        run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-t", f"{sc['dur']:.3f}",
             "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,format=yuv420p",
             "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", part])
        parts.append(part)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    broll = os.path.join(tmp, "broll.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", broll])

    off = float(plan.get("voice_offset", 0.25)); ms = int(off * 1000)
    # голос: только задержка на старт, без какой-либо обработки; подложка подмешивается как есть
    # mono → stereo копированием канала (pan c1=c0): штатный апмикс ffmpeg режет голос на −3 дБ, а голос должен быть «как есть»
    vch = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0",
                          P(plan["voice"])], capture_output=True, text=True).stdout.strip()
    up = "pan=stereo|c0=c0|c1=c0," if vch == "1" else ""
    fc = (f"[0:v][1:v]overlay=0:0[b];[2:v]format=rgba[o];[b][o]overlay=0:0:shortest=0,format=yuv420p[v];"
          f"[3:a]aresample=44100,{up}aformat=channel_layouts=stereo,adelay={ms}:all=1[va];"
          f"[4:a]aformat=sample_rates=44100:channel_layouts=stereo[ba];"
          f"[va][ba]amix=inputs=2:normalize=0:duration=longest[a]")
    av = plan.get("avatar"); extra = []
    if av:  # полоса снизу: его аватар поверх фона и затемнения, под графикой
        ay = int(av.get("y", 1190)); ah = 1920 - ay; foc = float(av.get("focus", .35))
        fc = (f"[0:v][1:v]overlay=0:0[b0];"
              f"[5:v]scale=1080:{ah}:force_original_aspect_ratio=increase,crop=1080:{ah}:(iw-1080)/2:(ih-{ah})*{foc},fps=30,setsar=1,{WARM},"
              f"tpad=start_mode=clone:start_duration={off:.3f}:stop_mode=clone:stop_duration={total:.3f},trim=duration={total:.3f},setpts=PTS-STARTPTS[av];"
              f"[b0][av]overlay=0:{ay}[b];" + fc.split("[b];", 1)[1])
        extra = ["-i", P(av["src"])]
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", broll, "-loop", "1", "-i", P(plan["dim"]),
         "-c:v", "libvpx-vp9", "-i", P(plan["overlay"]), "-i", P(plan["voice"]), "-i", P(plan["bed"]), *extra,
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", out_p])
    print("render ok ->", out_p, os.path.getsize(out_p) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
