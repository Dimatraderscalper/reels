#!/bin/sh
# usage: sh studio_voice_clean.sh in.mp3 out.mp3  (Дима 09.12: в старом studio_voice.sh «шуршание» от экситера и подъёма шума в паузах; этот вариант без него)
# sv2: студийный звук без «шуршания»: без экситера и воздуха выше 12 кГц, мягче компрессия, глубже гейт в паузах
ffmpeg -y -loglevel error -i "$1" -ar 48000 -ac 1 -af "highpass=f=85,equalizer=f=140:t=q:w=0.9:g=2,equalizer=f=300:t=q:w=1.2:g=-4,equalizer=f=650:t=q:w=1.6:g=-1.5,equalizer=f=1600:t=q:w=1.2:g=2.5,equalizer=f=2700:t=q:w=1.0:g=3.5,equalizer=f=5000:t=q:w=1.2:g=0.5,lowpass=f=12000,deesser=i=0.5:m=0.5:f=0.5,acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=1,agate=threshold=0.012:ratio=6:range=0.02:attack=5:release=180,alimiter=limit=0.89:attack=3:release=40,loudnorm=I=-16:TP=-1.5:LRA=7" "$2"
