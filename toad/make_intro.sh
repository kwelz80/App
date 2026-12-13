#!/bin/bash
# Usage: toad/make_intro.sh <Day> out.mp4   (e.g. toad/make_intro.sh Monday intro.mp4)
set -e
DIR=$(cd "$(dirname "$0")" && pwd)
DAY=$1; OUT=$2; DUR=${DUR:-6}; ES=${ES:-300}
TMP=$(mktemp -d)
EY=$(python3 "$DIR/intro_card.py" "$DAY" "$TMP/card.png")
ffmpeg -v error -y -loop 1 -framerate 30 -i "$DIR/lunch_bg.jpg" -i "$TMP/card.png" \
  -ignore_loop 0 -i "$DIR/think.gif" -f lavfi -i anullsrc=r=48000:cl=stereo \
  -filter_complex "[0:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1[bg];[bg][1:v]overlay=0:0[t];[2:v]scale=$ES:$ES:flags=lanczos[e];[t][e]overlay=(W-w)/2:$EY:shortest=0,fps=30,format=yuv420p[v]" \
  -map "[v]" -map 3:a -t "$DUR" -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 128k -movflags +faststart "$OUT"
rm -rf "$TMP"; echo "done: $OUT"
