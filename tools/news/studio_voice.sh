#!/bin/sh
# Студийный голос Димы для новостей: его рецепт «версия 3» (дорогой микрофон) БЕЗ шумоподавления
# (arnndn/afftdn убраны — от них голос «фонил»). Тёплый низ, срез «каши», чёткость, воздух, де-эссер,
# мягкая компрессия, гейт в паузах (тишина между фразами), лимитер. Утверждено 01.12.2026.
# sh studio_voice.sh tts.mp3 voice.mp3
set -e
ffmpeg -y -loglevel error -i "$1" -ar 48000 -ac 1 -af "highpass=f=85,equalizer=f=140:t=q:w=0.9:g=2,equalizer=f=300:t=q:w=1.2:g=-4,equalizer=f=650:t=q:w=1.6:g=-1.5,equalizer=f=1600:t=q:w=1.2:g=3,equalizer=f=2700:t=q:w=1.0:g=5,equalizer=f=5000:t=q:w=1.2:g=1.5,highshelf=f=10000:g=2.5,aexciter=amount=1.0:drive=6:freq=4500:ceil=15000,deesser=i=0.6:m=0.6:f=0.5,acompressor=threshold=-20dB:ratio=4:attack=3:release=60:makeup=2,acompressor=threshold=-15dB:ratio=2:attack=20:release=220:makeup=2,agate=threshold=0.02:ratio=6:range=0.005:attack=3:release=180,alimiter=limit=0.89:attack=3:release=40" -c:a libmp3lame -b:a 192k "$2"
