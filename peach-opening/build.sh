#!/bin/bash
# Rebuild the movie from the PEACH press kit.   ./build.sh KIT_DIR WORK_DIR
set -e; K="$1"; W="$2"; D=$(cd "$(dirname "$0")"; pwd); mkdir -p "$W"/{fr,mat,seg} "$D/output"
x(){ mkdir -p "$W/fr/$1"; ffmpeg -v error -y -ss $3 -t $4 -i "$2" -map 0:v -q:v 2 -start_number $5 -vf scale=1920:1080 "$W/fr/$1/%05d.jpg"; }
VJ="$K/VJ_PEACH"; A="$VJ/Intro映像/INTRO①_PEACH.mp4"; C="$VJ/PEACH_VJ映像④.mp4"; E="$VJ/PEACH_VJ映像⑤.mov"
x V24 "$VJ/Intro映像/イントロ②_PEACH.mp4" 0 22 0; x V27 "$VJ/PEACH_VJ映像③.MP4" 0 11 0
x V23 "$A" 38 8 912; x V23 "$A" 60 15 1440; x V23 "$A" 86 10 2064; x V23 "$A" 105 7 2520
x V28 "$C" 28 5 672; x V28 "$C" 41 4 984; x V28 "$C" 55 34 1320
x V29 "$E" 7 11 210; x V29 "$E" 24 6 720
P="$K/Artist pic_PEACH"; m(){ [ -f "$W/mat/$1.png" ] || python3 "$D/src/matte.py" "$2" "$W/mat/$1.png"; }
m A13 "$P/PEACH_pic③.jpeg"; m A10 "$P/PEACH_pic_NEW.jpeg"; m A09 "$P/OTHER/IMG_2478.JPG"; m A03 "$P/OTHER/DJ PEACHアー写③.jpeg"; m A01 "$P/OTHER/DJ PEACHアー写①.jpeg"
python3 "$D/src/audio.py" "$D/output/soundtrack.wav"
python3 "$D/src/render.py" "$W" still "$W/warm.png" 65    # fills the numba cache once before going parallel
seq 0 11 | xargs -P 4 -I{} sh -c 'python3 "$0/src/render.py" "$1" range $(({}*272)) $(({}*272+272)) "$1/seg/{}.mp4"' "$D" "$W"
for i in $(seq 0 11); do echo "file '$i.mp4'"; done > "$W/seg/list.txt"
N="$D/output/PEACH_OPENING_1080p60"
ffmpeg -v error -y -f concat -i "$W/seg/list.txt" -c copy -movflags +faststart "${N}_silent.mp4"
ffmpeg -v error -y -i "${N}_silent.mp4" -i "$D/output/soundtrack.wav" -c:v copy -af volume=-1.8dB -c:a aac -b:a 320k -movflags +faststart "$N.mp4"
