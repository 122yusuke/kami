#!/bin/bash
# Rebuild the movie from the PEACH press kit.   ./build.sh KIT_DIR WORK_DIR      (RS=1 ./build.sh ... renders 1080p instead of 4K)
set -e; K="$1"; W="$2"; D=$(cd "$(dirname "$0")"; pwd); mkdir -p "$W"/{fr,mat,seg} "$D/output"; export RS="${RS:-2}"
x(){ mkdir -p "$W/fr/$1"; ffmpeg -v error -y -ss $3 -t $4 -i "$2" -map 0:v -q:v 2 -start_number $5 -vf scale=1920:1080 "$W/fr/$1/%05d.jpg"; }
VJ="$K/VJ_PEACH"; A="$VJ/Intro映像/INTRO①_PEACH.mp4"; E="$VJ/PEACH_VJ映像⑤.mov"
x V27 "$VJ/PEACH_VJ映像③.MP4" 0 11 0
x V23 "$A" 38 8 912; x V23 "$A" 60 15 1440; x V23 "$A" 86 10 2064; x V23 "$A" 105 7 2520
x V29 "$E" 7 11 210; x V29 "$E" 18.5 2.5 555; x V29 "$E" 24 6 720
python3 "$D/src/prep.py" live "$W" "$K/Profile_PEACH/PEACH_Profile.pdf"
P="$K/Artist pic_PEACH"; m(){ [ -f "$W/mat/$1.png" ] || python3 "$D/src/matte.py" "$2" "$W/mat/$1.png"; }
m A13 "$P/PEACH_pic③.jpeg"; m A10 "$P/PEACH_pic_NEW.jpeg"; m A09 "$P/OTHER/IMG_2478.JPG"; m A05 "$P/OTHER/DJ PEACHアー写⑤.jpeg"; m A03 "$P/OTHER/DJ PEACHアー写③.jpeg"; m A01 "$P/OTHER/DJ PEACHアー写①.jpeg"; m L2x "$W/live/L2.jpg"
python3 "$D/src/prep.py" hires "$W" A13 "$P/PEACH_pic③.jpeg"; python3 "$D/src/prep.py" hires "$W" A10 "$P/PEACH_pic_NEW.jpeg"
python3 "$D/src/audio.py" "$D/output/soundtrack.wav"
python3 "$D/src/render.py" "$W" still "$W/warm.png" 65    # fills the numba cache once before going parallel
seq 0 23 | xargs -P 4 -I{} sh -c 'python3 "$0/src/render.py" "$1" range $(({}*136)) $(({}*136+136)) "$1/seg/{}.mp4"' "$D" "$W"
for i in $(seq 0 23); do echo "file '$i.mp4'"; done > "$W/seg/list.txt"
ffmpeg -v error -y -f concat -i "$W/seg/list.txt" -c copy "$W/master.mp4"; O="$D/output/PEACH_OPENING"; AU=(-af volume=-1.8dB -c:a aac -b:a 320k -movflags +faststart); BT=(-color_primaries bt709 -color_trc bt709 -colorspace bt709)
ffmpeg -v error -y -i "$W/master.mp4" -i "$D/output/soundtrack.wav" -c:v libx264 -preset fast -b:v 34M -maxrate 60M -bufsize 60M "${BT[@]}" "${AU[@]}" "${O}_4K60.mp4"
ffmpeg -v error -y -i "$W/master.mp4" -i "$D/output/soundtrack.wav" -vf scale=1920:1080:flags=lanczos -c:v libx264 -preset medium -crf 18 -maxrate 30M -bufsize 30M "${BT[@]}" "${AU[@]}" "${O}_1080p60.mp4"
ffmpeg -v error -y -i "${O}_1080p60.mp4" -an -c:v copy -movflags +faststart "${O}_1080p60_silent.mp4"
