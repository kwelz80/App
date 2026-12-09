#!/bin/bash
# Usage: IMG=food.png LINES='[["LINE ONE",72,2],["LINE TWO",72,2]]' [GAP WSCALE EX DROP EUP ROT] toad/make_video.sh out.mp4 [preview]
# preview mode writes prev_*.png for frames 60 120 200 300 into the work dir instead of rendering.
set -e
T="$(cd "$(dirname "$0")" && pwd)"
W="${TOAD_WORK:-/tmp/toad_work}"
mkdir -p "$W/full"
[ "$(ls "$W/full" | wc -l)" -ge 390 ] || ffmpeg -v error -y -i "$T/source.mp4" "$W/full/%03d.png"
cp "$T/comp.py" "$T/text.py" "$T/track.json" "$W/"
: "${GAP:=12}" "${WSCALE:=1.3}" "${EX:=0.7}" "${DROP:=0.1}" "${EUP:=0.52}" "${ROT:=0}"
export IMG LINES GAP WSCALE EX DROP EUP ROT
cd "$W"
if [ "$2" = "preview" ]; then
  python3 comp.py 60 120 200 300
  python3 -c "
from PIL import Image
ims=[Image.open('prev_%03d.png'%i).crop((60,300,660,1000)).resize((360,420)) for i in (60,120,200,300)]
S=Image.new('RGB',(1440,420)); [S.paste(o,(360*k,0)) for k,o in enumerate(ims)]; S.save('preview.png')"
  echo "$W/preview.png"; exit 0
fi
python3 comp.py
ffmpeg -v error -y -i noaudio.mp4 -i "$T/source.mp4" -map 0:v -map 1:a -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -c:a copy -movflags +faststart "$1"
ffmpeg -v error -y -i "$1" -vf "fps=2,scale=180:-1,tile=7x4" "$W/sheet.png"
echo "done: $1 ; contact sheet $W/sheet.png"
