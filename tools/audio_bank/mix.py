"""Микс музыки из своего банка (Дима 12.12 01:19: «эту музыку все 4 трека дели, миксуй постоянно. Мешай музыку везде»).
python3 tools/audio_bank/mix.py <длина_сек> <out.mp3> [seed] [доп.треки HeyGen …]
12.12 01:20: «миксуй с хайгеном кусками можно. Главное красиво» — доп. файлы (музыка HeyGen того же настроения/темпа) идут в общий котёл.
Каждый кусок выравнивается по громкости, переходы — кроссфейд 1 с, чтобы звучало цельно.
Берёт куски 4–8 с из РАЗНЫХ треков music/*.mp3 со случайных мест, склеивает с кроссфейдом 1 с, громкость не трогает
(тихо делаешь в сведении, volume 0.06). Печатает рецепт — впиши его в журнал («музыка mix <seed>: …»), чтобы не повторять."""
import sys, os, glob, random, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
def dur(f): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
def main(total, out, seed=None, *extra):
    seed = int(seed) if seed else random.randrange(10**6); rnd = random.Random(seed)
    tracks = sorted(glob.glob(os.path.join(HERE, "music", "*.mp3"))) + [e for e in extra if os.path.exists(e)]; assert tracks
    parts, t, last = [], 0.0, None
    while t < total + 1:
        tr = rnd.choice([x for x in tracks if x != last] or tracks); last = tr
        L = rnd.uniform(4, 8); st = rnd.uniform(0, max(0, dur(tr) - L - 0.1))
        parts.append((tr, round(st, 2), round(L, 2))); t += L - 1
    ins, fl = [], []
    for i, (tr, st, L) in enumerate(parts):
        ins += ["-ss", str(st), "-t", str(L), "-i", tr]
        fl.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-20:TP=-2:LRA=11,aresample=44100[a{i}]")
    cur = "a0"
    for i in range(1, len(parts)):
        fl.append(f"[{cur}][a{i}]acrossfade=d=1:c1=tri:c2=tri[x{i}]"); cur = f"x{i}"
    fl.append(f"[{cur}]atrim=0:{total},afade=t=in:d=0.5,afade=t=out:st={max(0,total-1.5)}:d=1.5[o]")
    subprocess.run(["ffmpeg","-y","-loglevel","error",*ins,"-filter_complex",";".join(fl),"-map","[o]","-c:a","libmp3lame","-q:a","3",out],check=True)
    print(json.dumps({"seed": seed, "parts": [(os.path.basename(a).replace("_1.mp3",""), b, c) for a, b, c in parts]}, ensure_ascii=False))
if __name__ == "__main__": main(float(sys.argv[1]), sys.argv[2], *(sys.argv[3:]))
