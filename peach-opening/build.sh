#!/bin/bash
# build.sh <press kit folder> <work folder>   (press kit = the artist's Drive folder, see src/fetch_kit.py)
set -euo pipefail
KIT=$(realpath "$1"); mkdir -p "$2"/{cut,fonts,voice,logo,out}; W=$(realpath "$2"); cd "$(dirname "$0")/src"
font() { [ -f "$W/fonts/$2" ] || curl -sSL "$(curl -sS "https://fonts.googleapis.com/css2?family=$1" | grep -o 'https://[^)]*ttf' | head -1)" -o "$W/fonts/$2"; }
font "Archivo:wdth,wght@125,900" ArchivoExpBlack.ttf; font "Archivo:wdth,wght@125,600" ArchivoExpSemi.ttf; font "JetBrains+Mono:wght@500" JBMono.ttf
V=https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/high/en_US-ljspeech-high.onnx
[ -f "$W/voice/lj.onnx" ] || { curl -sSL "$V" -o "$W/voice/lj.onnx"; curl -sSL "$V.json" -o "$W/voice/lj.onnx.json"; }
[ -f "$W/voice/peach_full.wav" ] || (P=$PWD; cd "$W/voice" && python3 "$P/voice.py")
[ -f "$W/plates/eye.rgb" ] || python3 plates.py "$KIT" "$W/plates"
[ -f "$W/logo/logo3d.npz" ] || python3 logo3d.py "$(find "$KIT" -name 'PEACH_logo.ai' | head -1)" "$W/logo/logo3d.npz" "$W/logo/logo.png"
for k in 0 2 4 5 8 9 10 11 12; do [ -f "$W/cut/p$(printf %02d $k).png" ] || python3 cutout.py "$KIT" "$W/cut" $k; done
python3 audio.py "$W/voice" "$W/soundtrack.wav"
# picture: twenty 3-second slices, four at a time
seq 0 19 | LP_NUM_THREADS=1 xargs -P 4 -I{} bash -c 'i={}; python3 render.py "$0" "$0/out/c$(printf %02d $i).mp4" --from $((i*3)) --to $((i*3+3)) --crf 14' "$W"
(cd "$W/out"; for i in $(seq -w 0 19); do echo "file 'c$i.mp4'"; done > list.txt; ffmpeg -v error -y -f concat -safe 0 -i list.txt -c copy PEACH_OPENING_nosound.mp4
 # delivery size: two-pass 24 Mbit/s. Sound is lowered 2.2 dB because AAC overshoots a club-loud master (the WAV keeps full level)
 C="-c:v libx264 -preset medium -b:v 24M -maxrate 45M -bufsize 60M -pix_fmt yuv420p -g 60 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"
 ffmpeg -v error -y -i PEACH_OPENING_nosound.mp4 $C -pass 1 -an -f null /dev/null
 ffmpeg -v error -y -i PEACH_OPENING_nosound.mp4 $C -pass 2 -an -movflags +faststart PEACH_OPENING_nosound_1080p60.mp4
 ffmpeg -v error -y -i PEACH_OPENING_nosound_1080p60.mp4 -i ../soundtrack.wav -map 0:v -map 1:a -c:v copy -af volume=-2.2dB -c:a aac -b:a 320k -cutoff 20000 -movflags +faststart PEACH_OPENING_1080p60.mp4)
