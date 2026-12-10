#!/usr/bin/env python3
"""Сборка светлого аватар-рилса: аватар снизу (полоса 1190–1920) с «наездами» камеры на ключевых словах,
сверху и поверх — overlay.webm (светлая графика + обложка), звук = голос из HeyGen как есть + bed.mp3.
python3 render.py plan.json OUT.mp4
plan = {"total","overlay","voice","voice_offset","bed","avatar":{"src","focus"},"punch":[[t0,t1],...]}"""
import json, os, subprocess, sys
# тёплая коррекция аватара (Дима 04.12: руки бледные → «тёплую коррекцию»)
WARM = "colorbalance=rs=.03:bs=-.03:rm=.04:gm=.005:bm=-.04:rh=.01:bh=-.02,eq=saturation=1.08:contrast=1.03:gamma=0.99"
def main(plan_p, out_p):
    pl = json.load(open(plan_p)); base = os.path.dirname(os.path.abspath(plan_p)); P = lambda x: x if os.path.isabs(x) else os.path.join(base, x)
    T = float(pl["total"]); off = float(pl.get("voice_offset", .25)); ms = int(off * 1000); av = pl["avatar"]; foc = av.get("focus", .3)
    # зум: 1 → 1.18 плавно в окнах punch (лицо крупнее на ключевых словах)
    ah = 730
    zb = float(av.get("zoom", 1.4)); hy = float(av.get("head_y", 0.43))   # head_y — где лицо по высоте исходника
    z = f"{zb}"
    for a, b in pl.get("punch", []):
        z += f"+0.18*clip((in/30-{a})/0.25,0,1)*clip(({b}-in/30)/0.35,0,1)"
    ba = pl.get("blur_at")   # Дима 05.12: последние ~5 с — вопрос на весь экран, его «замутнить»
    BLUR = (f",split[s1][s2];[s2]boxblur=24:3,format=yuva420p,fade=in:st={ba:.2f}:d=0.4:alpha=1[s3];[s1][s3]overlay") if ba else ""
    if av.get("crop"):  # вертикальное видео (Дима снял сам): вырезаем полосу [x, y, w, h] в пикселях исходника → 1080x730
        cx, cy, cw, chh = av["crop"]
        AVF = (f"[1:v]tpad=start_mode=clone:start_duration={off:.3f}:stop_mode=clone:stop_duration={T:.3f},trim=duration={T:.3f},setpts=PTS-STARTPTS,fps=30,"
               f"crop={cw}:{chh}:{cx}:{cy},scale=1080:{ah},setsar=1,{WARM}{BLUR}[av];")
    else:
        AVF = None
    fc = (f"[1:v]tpad=start_mode=clone:start_duration={off:.3f}:stop_mode=clone:stop_duration={T:.3f},trim=duration={T:.3f},setpts=PTS-STARTPTS,fps=30,"
          f"scale=1920:1080,crop=1598:1080:(iw-1598)/2:0,"
          f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='max(0,min(ih-ih/zoom,ih*{hy}-ih/zoom/2))':d=1:s=1080x{ah}:fps=30,setsar=1,{WARM}{BLUR}[av];"
          f"[0:v][av]overlay=0:1190[b];[2:v]format=rgba[o];[b][o]overlay=0:0,format=yuv420p[v];"
          f"[3:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay={ms}:all=1[va];[4:a]aformat=sample_rates=44100:channel_layouts=stereo[ba];"
          f"[va][ba]amix=inputs=2:normalize=0:duration=longest[a]")
    if AVF:
        fc = AVF + fc[fc.index("[0:v][av]overlay"):]
    extra = []
    if av.get("panel"):  # Дима 10.12: «почему я так близко… жесты рук» → весь Дима с руками в рамке-панели на фоне темы (strip 1080x730)
        pn = av["panel"]; cx, cy, cw, chh = av["crop"]; bw = pn.get("border", 8)
        fc = (f"[1:v]tpad=start_mode=clone:start_duration={off:.3f}:stop_mode=clone:stop_duration={T:.3f},trim=duration={T:.3f},setpts=PTS-STARTPTS,fps=30,"
              f"crop={cw}:{chh}:{cx}:{cy},scale={pn['w']}:{pn['h']},setsar=1,{WARM}{BLUR},pad={pn['w']+2*bw}:{pn['h']+2*bw}:{bw}:{bw}:color={pn.get('bc','0x111111')}[av];"
              f"[5:v]format=rgba[st];[0:v][st]overlay=0:1190[bg];[bg][av]overlay={pn['x']-bw}:{pn['y']-bw}[b];" + fc[fc.index("[2:v]format=rgba[o]"):])
        extra = ["-loop", "1", "-framerate", "30", "-t", f"{T:.3f}", "-i", P(av["strip"])]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0xfdf6ee:s=1080x1920:r=30:d={T:.3f}",
                    "-i", P(av["src"]), "-c:v", "libvpx-vp9", "-i", P(pl["overlay"]), "-i", P(pl["voice"]), "-i", P(pl["bed"]), *extra,
                    "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{T:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_p], check=True)
    print("render ok", out_p)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
