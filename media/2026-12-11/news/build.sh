set -e
T=21.4
WARM="colorbalance=rs=.03:bs=-.03:rm=.04:gm=.005:bm=-.04:rh=.01:bh=-.02,eq=saturation=1.08:contrast=1.03:gamma=0.99"
ffmpeg -y -loglevel error -i twin.mp4 -i chart_card.png -i pill.png -loop 1 -t 22 -i question.png \
 -c:v libvpx-vp9 -i pop3.webm -c:v libvpx-vp9 -i pop2.webm -c:v libvpx-vp9 -i pop4.webm \
 -i music.wav -i whoosh.mp3 \
 -filter_complex "
[0:v]crop=864:1536:108:300,scale=1080:1920,fps=30,setsar=1,$WARM,format=yuv420p,split=2[a][b];
[b]gblur=sigma=28,eq=brightness=-0.12[blur];
[a][blur]overlay=0:0:enable='gte(t,18.35)'[v0];
[v0][2:v]overlay=0:0:enable='lt(t,18.3)'[v1];
[1:v]format=rgba[ch];
[v1][ch]overlay=x='if(lt(t,3.25),-1080+(t-3.0)*4320,0)':y=0:enable='between(t,3.0,5.0)'[v2];
[4:v]setpts=PTS-STARTPTS+5.05/TB[p3];
[5:v]setpts=PTS-STARTPTS+10.45/TB[p2];
[6:v]setpts=PTS-STARTPTS+15.65/TB[p4];
[v2][p3]overlay=0:0:eof_action=pass[v3];
[v3][p2]overlay=0:0:eof_action=pass[v4];
[v4][p4]overlay=0:0:eof_action=pass[v5];
[3:v]format=rgba,fade=t=in:st=18.35:d=0.2:alpha=1[q];
[v5][q]overlay=0:0:enable='gte(t,18.35)'[vout];
[0:a]aresample=44100,aformat=channel_layouts=stereo[va];
[7:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.10,afade=t=out:st=19.6:d=1.8,atrim=0:$T[mu];
[8:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.35,asplit=5[w1][w2][w3][w4][w5];
[w1]adelay=2950:all=1[d1];[w2]adelay=5000:all=1[d2];[w3]adelay=10400:all=1[d3];[w4]adelay=15600:all=1[d4];[w5]adelay=18300:all=1[d5];
[va][mu][d1][d2][d3][d4][d5]amix=inputs=7:normalize=0:duration=first[aout]" \
 -map "[vout]" -map "[aout]" -t $T -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 44100 -movflags +faststart news.mp4
