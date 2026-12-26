#!/bin/bash
# The twelve alternative openings (A MONOLITH, B ARENA, C PEACH POP, D LIQUID, E NEON CITY, F BLOSSOM, G LASER, H WAREHOUSE, I INFERNO, J MIRROR, K PULSE, L COLOR BOMB).   ./build_patterns.sh KIT_DIR WORK_DIR
# Uses the photos prepared by build.sh; run that first with the same folders. Finished chunks are kept, so it can be resumed. Full HD; RS=2 ./build_patterns.sh ... draws in 4K and writes both sizes.
set -e; K="$1"; W="$2"; D=$(cd "$(dirname "$0")"; pwd); P="$K/Artist pic_PEACH"; export RS="${RS:-1}" D W; mkdir -p "$W/seg3" "$W/snd" "$D/output"
[ -f "$W/mat/A11.png" ] || python3 "$D/src/matte.py" "$P/PEACH_pic①.jpeg" "$W/mat/A11.png"; [ -f "$W/mat/A12.png" ] || python3 "$D/src/matte.py" "$P/PEACH_pic②.jpeg" "$W/mat/A12.png"
[ -f "$W/fire/burst.npy" ] && [ -f "$W/fire/jets.npy" ] || python3 "$D/src/firesim.py" "$W"      # flames for I, powder for L
for k in A B C D E F G H I J K L; do python3 "$D/src/audio3.py" $k "$W/snd/$k.wav"; python3 "$D/src/patterns.py" "$W" $k still "$W/warm.png" 34; done      # the stills fill the numba cache before going parallel
one(){ f="$W/seg3/$1$(printf %02d $2).mp4"; [ -s "$f" ] && exit 0; n=$(($2*4*$3)); python3 "$D/src/patterns.py" "$W" $1 range $n $((n+4*$3)) "$W/seg3/t$1$2.mp4" && mv "$W/seg3/t$1$2.mp4" "$f"; }; export -f one
for k in "A 23" "B 26" "C 24" "D 25" "E 24" "F 27" "G 26" "H 24" "I 23" "J 29" "K 28" "L 22"; do set -- $k; for i in $(seq 0 23); do echo $1 $i $2; done; done | xargs -P 4 -L1 bash -c 'one $0 $1 $2'
AU=(-c:a aac -b:a 320k -movflags +faststart); BT=(-color_primaries bt709 -color_trc bt709 -colorspace bt709)
for k in A_MONOLITH B_ARENA C_PEACHPOP D_LIQUID E_NEONCITY F_BLOSSOM G_LASER H_WAREHOUSE I_INFERNO J_MIRROR K_PULSE L_COLORBOMB; do l=${k%%_*}; O="$D/output/PEACH_$k"
  for f in "$W"/seg3/$l??.mp4; do echo "file '$(basename "$f")'"; done > "$W/seg3/$l.txt"; ffmpeg -v error -y -f concat -i "$W/seg3/$l.txt" -c copy "$W/master_$l.mp4"
  [ $RS = 1 ] || ffmpeg -v error -y -i "$W/master_$l.mp4" -i "$W/snd/$l.wav" -af volume=-1.8dB -c:v libx264 -preset fast -b:v 34M -maxrate 60M -bufsize 60M "${BT[@]}" "${AU[@]}" "${O}_4K60.mp4"
  VF=scale=1920:1080:flags=lanczos; VOL=-1.8; [ $l = F ] && VOL=-3.6
  if [ $l = E ]; then      # softer flicker in the fast street flights: blended frames, or (while her photos fill the screen) dimmed light, so faces stay sharp
    r(){ echo "clip(min(t-$1,$2-t)/0.3,0,1)"; }; K="(1-0.36*max($(r 18.9 22.9),$(r 31.95 33.75)))"
    VF="$VF,format=yuv420p,split[a][b];[b]tmix=frames=3[m];[a][m]overlay=format=yuv420:enable='between(t,2.6,6.6)+between(t,8.6,12)+between(t,22.75,23.93)',eq=contrast='$K':brightness='0.437*($K-1)':saturation='$K':eval=frame"
  fi
  case $l in      # same idea, only where no face is in the picture
    G) VF="$VF,format=yuv420p,split[a][b];[b]tmix=frames=3[m];[a][m]overlay=format=yuv420:enable='between(t,10.4,13.1)',eq=contrast='1-0.2*clip(min(t-10.6,13.3-t)/0.3,0,1)':brightness='-0.0874*clip(min(t-10.6,13.3-t)/0.3,0,1)':eval=frame";;
    H) VF="$VF,format=yuv420p,split[a][b];[b]tmix=frames=3[m];[a][m]overlay=format=yuv420:enable='between(t,2.8,6.38)+between(t,9.61,12.1)'";;
    I) VF="$VF,format=yuv420p,split[a][b];[b]tmix=frames=5[m];[a][m]overlay=format=yuv420:enable='between(t,9.21,11.6)'";;
    L) VF="$VF,format=yuv420p,split[a][b];[b]tmix=frames=3[m];[a][m]overlay=format=yuv420:enable='between(t,8.82,11)'";;
  esac
  ffmpeg -v error -y -i "$W/master_$l.mp4" -i "$W/snd/$l.wav" -vf "$VF" -af volume=${VOL}dB -c:v libx264 -preset medium -crf 16 -maxrate 40M -bufsize 40M "${BT[@]}" "${AU[@]}" "${O}_1080p60.mp4"
done
