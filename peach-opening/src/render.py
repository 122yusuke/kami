"""render.py <assets> <out.mp4|sheet.jpg> [--size 1920x1080] [--from s --to s] [--sheet t1,t2,...|n]"""
import argparse, subprocess, sys, time, numpy as np
from PIL import Image, ImageDraw
import timeline as T, film
from gfx import Stage
a = argparse.ArgumentParser(); a.add_argument('assets'); a.add_argument('out'); a.add_argument('--size', default='1920x1080'); a.add_argument('--from', dest='t0', type=float, default=0); a.add_argument('--to', dest='t1', type=float, default=T.DUR)
a.add_argument('--sheet'); a.add_argument('--cols', type=int, default=4); a.add_argument('--fps', type=int, default=T.FPS); a.add_argument('--crf', default='15'); a = a.parse_args(); W, H = map(int, a.size.split('x')); s = Stage(W, H, a.assets)
if a.sheet:
    ts = [float(x) for x in a.sheet.split(',')] if ',' in a.sheet else list(np.linspace(a.t0, a.t1, int(a.sheet), endpoint=False)); R = -(-len(ts)//a.cols); im = Image.new('RGB', (W*a.cols, H*R)); d = ImageDraw.Draw(im)
    for i, t in enumerate(ts): x, y = i % a.cols*W, i//a.cols*H; im.paste(Image.fromarray(film.frame(s, t)), (x, y)); d.text((x+4, y+2), f'{t:.2f}', fill=(0, 255, 120))
    im.save(a.out, quality=88); sys.exit()
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(a.fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-g', str(a.fps), '-bf', '2',
  '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-video_track_timescale', '60000', '-threads', '2', a.out], stdin=subprocess.PIPE)
n0, n1 = round(a.t0*a.fps), round(a.t1*a.fps); c = time.time()
for n in range(n0, n1): p.stdin.write(film.frame(s, n/a.fps).tobytes())
p.stdin.close(); p.wait(); print(a.out, n1-n0, 'frames', round((time.time()-c)/max(n1-n0, 1), 3), 's/frame')
