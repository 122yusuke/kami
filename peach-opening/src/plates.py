"""Decode the live-action / motion-graphics clips used in the film to raw 1280x720 RGB plates.
Anime / CG-character clips of the press kit (イントロ②, VJ映像④) are deliberately not listed here."""
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
KIT, OUT = sys.argv[1], sys.argv[2]
I1 = 'VJ_PEACH/Intro映像/INTRO①_PEACH.mp4'; V5 = 'VJ_PEACH/PEACH_VJ映像⑤.mov'; V3 = 'VJ_PEACH/PEACH_VJ映像③.MP4'; V2='VJ_PEACH/PEACH_VJ映像②.MP4'
CLIPS = {  # name: (file, start, seconds)
 'eye': (I1, 89.80, 7.1), 'iris': (I1, 39.5, 5.3), 'liquid': (I1, 54.25, 5.2), 'live': (I1, 69.65, 4.9),
 'bulbs': (I1, 77.0, 5.3), 'club': (I1, 104.8, 7.2), 'perf': (I1, 45.0, 7.0),
 'carline': (V5, 7.0, 1.4), 'kalei': (V5, 13.0, 3.6), 'bokeh': (V5, 17.05, 1.95), 'road': (V5, 36.5, 4.4),
 'faces': (V5, 3.8, 1.6), 'hud': (V3, 1.5, 9.0), 'glitchlogo': (V2, 0.6, 5.0)}
def go(kv):
    n, (f, s, d) = kv; o = f'{OUT}/{n}.rgb'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(s),'-t',str(d),'-i',f'{KIT}/{f}','-an','-vf','fps=30,scale=1280:720:flags=lanczos',
                    '-pix_fmt','rgb24','-f','rawvideo',o], check=True)
    return n, os.path.getsize(o)//(1280*720*3)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(go, CLIPS.items()): print(*r)
