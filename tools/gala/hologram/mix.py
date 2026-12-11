"""final sound: action score quieter (-23 LUFS) + web sfx on the gestures (peaks -5 dBFS, limiter, no auto-level).
usage: python3 mix.py video_in.mp4 music.mp3 music_start_s out.mp4   (edit EV below: file, event time, sound onset, extra dB)"""
import subprocess, re, sys
SFX = "/home/claude/reels/tools/audio_bank/sfx_web"
EV = [("3160", 2.03, 0.14, 0), ("166", 4.97, 0.13, 0), ("3082", 5.12, 0.02, 0), ("913", 9.85, 0.19, 0), ("3113", 15.43, 0.11, 0),
      ("2344", 15.80, 0.10, 0), ("3083", 19.08, 0.46, 0), ("2617", 20.25, 0.10, 0), ("2580", 25.12, 0.0, 0), ("3115", 25.14, 0.08, -5),
      ("2616", 28.95, 0.09, 0), ("913", 33.45, 0.19, 0)]
vin, mus, m0, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vin], capture_output=True, text=True).stdout)
def peak(f):
    o = subprocess.run(["ffmpeg", "-i", f, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.search(r"max_volume: ([-0-9.]+)", o).group(1))
inp = ["-i", vin, "-i", mus]
fc = [f"[1:a]atrim={m0}:{m0 + dur},asetpts=N/SR/TB,loudnorm=I=-23:TP=-2:LRA=11,afade=t=in:st=0:d=0.05,afade=t=out:st={dur - 1.5}:d=1.5,aresample=48000,aformat=channel_layouts=stereo[mus]"]
lab = ["[mus]"]
for k, (f, t, on, db) in enumerate(EV):
    p = f"{SFX}/{f}.mp3"; g = -5.0 - peak(p) + db; st = max(0, t - on); inp += ["-i", p]
    fc.append(f"[{k + 2}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:2.6,afade=t=out:st=2.2:d=0.4,volume={g:.2f}dB,adelay={int(st * 1000)}|{int(st * 1000)}[s{k}]")
    lab.append(f"[s{k}]")
fc.append("".join(lab) + f"amix=inputs={len(lab)}:duration=first:normalize=0,alimiter=limit=0.8:attack=1:release=80:level=disabled[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(dur), out], check=True)
