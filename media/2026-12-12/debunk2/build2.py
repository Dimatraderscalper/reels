#!/usr/bin/env python3
"""Разоблачение v2 12.12 (образ 19, «скамина», больше про Telegram). Запуск из debunk2: python3 build2.py [out.mp4]"""
import subprocess, sys, os
OUT = sys.argv[1] if len(sys.argv) > 1 else "debunk.mp4"
SFX = "/home/claude/reels/tools/audio_bank/sfx"
WARM = "colorbalance=rs=.03:bs=-.03:rm=.04:gm=.005:bm=-.04:rh=.01:bh=-.02,eq=saturation=1.08:contrast=1.03:gamma=0.99"

# сегменты: ("v", t0, t1) — двойник (видео+голос); ("c", src_t0, play, freeze) — их кусок
SEGS = [("v", 0.00, 5.11), ("c", 9.0, 2.05, 0.15), ("v", 5.11, 17.20), ("c", 20.00, 2.35, 0.15),
        ("v", 17.20, 24.76), ("c", 36.45, 2.25, 0.15), ("v", 24.76, 44.83)]
starts, t = [], 0.0
for s in SEGS:
    starts.append(round(t, 3)); t += (s[2] - s[1]) if s[0] == "v" else (s[2] + s[3])
TOTAL = round(t, 3)
print("starts", starts, "total", TOTAL)
OFF_V2, OFF_V3, OFF_V4 = starts[2] - 5.11, starts[4] - 17.20, starts[6] - 24.76   # voice t -> out t
BLUR = round(41.48 + OFF_V4, 2)

inputs = ["-i", "twin.mp4", "-i", "src_maxim.mp4"]
fl, vlabels, alabels = [], [], []
for i, s in enumerate(SEGS):
    if s[0] == "v":
        _, a, b = s
        fl.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,fps=30,scale=1080:1920,setsar=1,{WARM},format=yuv420p[v{i}]")
        fl.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo,volume=1.41,alimiter=limit=0.95:level=disabled[a{i}]")
    else:
        _, a, play, fr = s; dur = play + fr
        fl.append(f"[1:v]trim={a}:{a+play},setpts=PTS-STARTPTS,fps=30,scale=1080:1920:flags=lanczos,setsar=1,"
                  f"fade=t=in:st=0:d=0.10:color=white,tpad=stop_mode=clone:stop_duration={fr},"
                  f"noise=alls=38:allf=t:enable='gte(t,{play})',format=yuv420p[v{i}]")
        fl.append(f"[1:a]atrim={a}:{a+play},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo,volume=3.2,alimiter=limit=0.9:level=disabled,"
                  f"apad=pad_dur={fr},atrim=0:{dur}[a{i}]")
    vlabels.append(f"[v{i}]"); alabels.append(f"[a{i}]")
cat = "".join(f"{v}{a}" for v, a in zip(vlabels, alabels))
fl.append(f"{cat}concat=n={len(SEGS)}:v=1:a=1[vc][ac]")

# размытие Димы под финальным вопросом
fl.append(f"[vc]split=2[vm][vb];[vb]gblur=sigma=26,eq=brightness=-0.10[blur];[vm][blur]overlay=0:0:enable='gte(t,{BLUR})'[vbase]")

# оверлеи: (файл, t0, t1, направление) — направление L/R слайд, N без слайда
O = [
    ("hook_plate", 0.25, 5.00, "L"),
    ("claim_plate", starts[1] + 0.05, starts[1] + 2.2, "N"),
    ("claim_plate", starts[3] + 0.05, starts[3] + 2.5, "N"),
    ("claim_plate", starts[5] + 0.05, starts[5] + 2.4, "N"),
    ("card1", 5.25 + OFF_V2, 9.10 + OFF_V2, "L"),
    ("card2", 9.17 + OFF_V2, 13.00 + OFF_V2, "R"),
    ("stamp_cbr", 10.38 + OFF_V2, 13.00 + OFF_V2, "N"),
    ("pop_fca", 13.09 + OFF_V2, 13.09 + OFF_V2 + 2.6, "V"),
    ("stamp_fca", 14.45 + OFF_V2, 13.09 + OFF_V2 + 2.6, "N"),
    ("stamp_flag", 15.70 + OFF_V2, 17.15 + OFF_V2, "N"),
    ("card3", 19.77 + OFF_V3, 24.70 + OFF_V3, "L"),
    ("stamp_mismatch", 23.92 + OFF_V3, 24.70 + OFF_V3, "N"),
    ("card_tg1", 25.99 + OFF_V4, 29.88 + OFF_V4, "R"),
    ("card_tg2", 29.93 + OFF_V4, 35.97 + OFF_V4, "L"),
    ("stamp_noproof", 34.49 + OFF_V4, 35.97 + OFF_V4, "N"),
    ("card6", 36.02 + OFF_V4, 41.45 + OFF_V4, "R"),
    ("question", BLUR, TOTAL, "Q"),
]
cur = "vbase"; n_in = 2
for k, (name, t0, t1, d) in enumerate(O):
    t0, t1 = round(t0, 2), round(t1, 2)
    if name == "pop_fca":
        inputs += ["-c:v", "libvpx-vp9", "-i", "assets/pop_fca.webm"]
        fl.append(f"[{n_in}:v]format=rgba,setpts=PTS-STARTPTS+{t0}/TB[o{k}]")
        fl.append(f"[{cur}][o{k}]overlay=0:0:eof_action=pass[v{100+k}]")
    else:
        inputs += ["-loop", "1", "-t", f"{TOTAL}", "-i", f"assets/{name}.png"]
        if d == "L": x = f"if(lt(t,{t0}+0.25),-1080+(t-{t0})*4320,0)"
        elif d == "R": x = f"if(lt(t,{t0}+0.25),1080-(t-{t0})*4320,0)"
        else: x = "0"
        pre = f"[{n_in}:v]format=rgba"
        if d == "Q": pre += f",fade=t=in:st={t0}:d=0.2:alpha=1"
        fl.append(f"{pre}[o{k}]")
        fl.append(f"[{cur}][o{k}]overlay=x='{x}':y=0:enable='between(t,{t0},{t1})'[v{100+k}]")
    cur = f"v{100+k}"; n_in += 1

# звук
inputs += ["-i", "assets/music.mp3"]; mu = n_in; n_in += 1
fl.append(f"[{mu}:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.06,afade=t=in:d=0.5,afade=t=out:st={TOTAL-1.8}:d=1.8,atrim=0:{TOTAL}[mu]")
sfx_list = []   # (file, t, vol, trim)
for (name, t0, t1, d) in O:
    if d in ("L", "R", "V"): sfx_list.append(("whoosh_1.mp3" if d == "L" else "whoosh_2.mp3", t0, 0.30, 0.9))
    if name.startswith("stamp_") and name != "stamp_mismatch": sfx_list.append((f"stamp_{1 + len(sfx_list) % 3}.mp3", t0, 0.30, 0.8))
    if name == "stamp_mismatch": sfx_list.append(("wrong_buzzer_1.mp3", t0, 0.22, 0.8)); sfx_list.append(("stamp_2.mp3", t0, 0.30, 0.8))
for i in (1, 3, 5):
    sfx_list.append(("whoosh_3.mp3", starts[i], 0.30, 0.8))
    sfx_list.append((f"record_scratch_{(i + 1) // 2}.mp3", starts[i] + SEGS[i][2], 0.22, 0.40))
amix_in = ["[ac]", "[mu]"]
for j, (f, t0, vol, tr) in enumerate(sfx_list):
    inputs += ["-i", f"{SFX}/{f}"]
    ms = int(t0 * 1000)
    fl.append(f"[{n_in}:a]atrim=0:{tr},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=stereo,volume={vol},"
              f"afade=t=out:st={max(0.0, tr-0.15)}:d=0.15,adelay={ms}:all=1[s{j}]")
    amix_in.append(f"[s{j}]"); n_in += 1
fl.append("".join(amix_in) + f"amix=inputs={len(amix_in)}:normalize=0:duration=first,alimiter=limit=0.89:level=disabled,atrim=0:{TOTAL}[aout]")

cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(fl), "-map", f"[{cur}]", "-map", "[aout]",
       "-t", f"{TOTAL}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", OUT]
open("build.cmd.txt", "w").write(" ".join(map(repr, cmd)))
subprocess.run(cmd, check=True)
print("done", OUT, TOTAL)
