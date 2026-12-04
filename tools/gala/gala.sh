#!/bin/sh
# «Гала» целиком:  sh gala.sh видео.mp4 spec.json ГОТОВО.mp4 [WORK]
# 1) track.py — руки/поза/силуэт  2) cards.py — содержимое окон  3) compose.py — стекло в кадре  4) sfx.py — тихие звуки+музыка
# Голос Димы из его видео идёт как есть (без чистки), подложка тихо снизу.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
VENV=${GALA_VENV:-/home/claude/mp312}
IN=$1; SPEC=$2; OUT=$3; WORK=${4:-/tmp/gala_work}
[ -x "$VENV/bin/python" ] || sh "$HERE/setup.sh"
mkdir -p "$WORK"
[ -f "$WORK/track.json" ] || "$VENV/bin/python" "$HERE/track.py" "$IN" "$WORK" 2>&1 | grep -v -E "^(W0000|I0000|INFO)" || true
python3 "$HERE/cards.py" "$SPEC" "$WORK"
rm -rf "$WORK/out"
CHUNK=0/2 "$VENV/bin/python" "$HERE/compose.py" "$SPEC" "$WORK" > "$WORK/c0.log" 2>&1 &
CHUNK=1/2 "$VENV/bin/python" "$HERE/compose.py" "$SPEC" "$WORK" > "$WORK/c1.log" 2>&1
wait
FPS=$(python3 -c "import json;print(json.load(open('$WORK/track.json'))['fps'])")
NF=$(python3 -c "import json;print(len(json.load(open('$WORK/track.json'))['frames']))")
[ "$(ls "$WORK/out" | wc -l)" -eq "$NF" ] || { echo "compose: не все кадры"; cat "$WORK/c0.log" "$WORK/c1.log"; exit 1; }
DUR=$(python3 -c "print($NF/$FPS)")
SEED=$(python3 -c "import json,time;print(json.load(open('$SPEC')).get('seed', int(time.time())%100000))")
python3 "$HERE/sfx.py" "$WORK/events.json" "$DUR" "$SEED" "$WORK/bed.wav"
if ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$IN" | grep -q .; then
  BED=${GALA_BED_DB:--16}   # подложка под голосом — тихо
  ffmpeg -y -loglevel error -framerate "$FPS" -i "$WORK/out/f%04d.jpg" -i "$IN" -i "$WORK/bed.wav" \
    -filter_complex "[2:a]volume=${BED}dB[b];[1:a][b]amix=inputs=2:duration=first:normalize=0[a]" \
    -map 0:v -map "[a]" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
else
  ffmpeg -y -loglevel error -framerate "$FPS" -i "$WORK/out/f%04d.jpg" -i "$WORK/bed.wav" -af "volume=7dB,alimiter=limit=0.89" \
    -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
fi
echo "gala → $OUT"
