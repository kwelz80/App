#!/bin/bash
# Usage: IMG=food.png LINES='[["LINE ONE",72,2],["LINE TWO",72,2]]' [GAP WSCALE EX DROP EUP ROT SCENE] toad/make_video.sh out.mp4 [preview]
# SCENE=field (green field, fez toad; the default) or SCENE=winter (snowy forest, bowler hat) or SCENE=classic (jungle, original).
# preview mode writes preview.png (4 frames) into the work dir instead of rendering.
set -e
T="$(cd "$(dirname "$0")" && pwd)"
W="${TOAD_WORK:-/tmp/toad_work}"
: "${SCENE:=field}"
mkdir -p "$W"
cp "$T/comp.py" "$T/wcomp.py" "$T/wprep.py" "$T/fcomp.py" "$T/fprep.py" "$T/text.py" "$T/track.json" "$T/whtrack.json" "$T/wshift.json" "$W/"
cd "$W"
if [ "$SCENE" = field ]; then
  SRC="$T/field.mp4"; COMP=fcomp.py; PF="40 120 220 320"; CROP="60,150,660,850"
  : "${GAP:=12}" "${WSCALE:=2.3}" "${EX:=0.72}" "${DROP:=0.3}" "${EUP:=0.45}" "${ROT:=0}"
  mkdir -p ffull; [ "$(ls ffull | wc -l)" -ge 362 ] || ffmpeg -v error -y -i "$SRC" -vf scale=720:1280:flags=lanczos ffull/%03d.png
  [ -f fshift.json ] && [ -f ffez.json ] && [ -f fmos.png ] && [ -f fsky.png ] || python3 fprep.py
elif [ "$SCENE" = winter ]; then
  SRC="$T/winter.mp4"; COMP=wcomp.py; PF="70 150 250 400"; CROP="60,250,660,950"
  : "${GAP:=12}" "${WSCALE:=1.1}" "${EX:=0.56}" "${DROP:=0.13}" "${EUP:=0.5}" "${ROT:=0}"
  mkdir -p wfull; [ "$(ls wfull | wc -l)" -ge 462 ] || ffmpeg -v error -y -i "$SRC" -vf scale=720:1280:flags=lanczos wfull/%03d.png
  [ -f wmosaic.png ] && [ -f wbg.png ] || python3 wprep.py
else
  SRC="$T/source.mp4"; COMP=comp.py; PF="60 120 200 300"; CROP="60,300,660,1000"
  : "${GAP:=12}" "${WSCALE:=1.3}" "${EX:=0.7}" "${DROP:=0.1}" "${EUP:=0.52}" "${ROT:=0}"
  mkdir -p full; [ "$(ls full | wc -l)" -ge 390 ] || ffmpeg -v error -y -i "$SRC" full/%03d.png
fi
export IMG LINES GAP WSCALE EX DROP EUP ROT
echo "scene: $SCENE"
if [ "$2" = "preview" ]; then
  python3 $COMP $PF
  python3 -c "
from PIL import Image
c=tuple(int(v) for v in '$CROP'.split(','))
ims=[Image.open('prev_%03d.png'%int(i)).crop(c).resize((360,420)) for i in '$PF'.split()]
S=Image.new('RGB',(1440,420)); [S.paste(o,(360*k,0)) for k,o in enumerate(ims)]; S.save('preview.png')"
  echo "$W/preview.png"; exit 0
fi
python3 $COMP
ffmpeg -v error -y -i noaudio.mp4 -i "$SRC" -map 0:v -map 1:a -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "$1"
ffmpeg -v error -y -i "$1" -vf "fps=2,scale=180:-1,tile=7x5" "$W/sheet.png"
echo "done: $1 ; contact sheet $W/sheet.png"
