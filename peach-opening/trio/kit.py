"""Shared parts of the three films: assets, context, frame loop. Inputs are still photos and the logo only."""
import argparse, math, subprocess, sys, numpy as np, moderngl
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
TAU = 2*math.pi
def ss(a, b, x): x = min(max((x-a)/(b-a), 0), 1); return x*x*(3-2*x)
def eo(x, k=5.): return 1-math.exp(-k*max(x, 0))
def lp(a, b, x): return a+(b-a)*x
def back(x): x = min(max(x, 0), 1)-1; return 1+2.4*x**3+1.4*x*x                 # overshoots, then settles
def rnd(i, k=0): return (math.sin(i*127.1+k*311.7+1.7)*43758.5453) % 1
VS = '#version 330\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0,1);}'
FACE = dict(p12=(.535, .27), p09=(.49, .22), p08=(.50, .24), p02=(.48, .245), p00=(.48, .20), p11=(.52, .19), p10=(.49, .23), p05=(.53, .235), p04=(.51, .19))
CRED = [('p09', ('NO.1',), 'JAPANESE FEMALE DJ RANKING', 'FRESH TOP20 DJANES AWARD 2022'), ('p11', ('TOP', '50'), 'DJANEMAG ASIA 2023', '16TH IN ASIA / 3RD IN JAPAN'), ('p02', ('NO.1', 'X3'), 'ITUNES DANCE ALBUM CHART', 'VOL.4 / VOL.5 / VOL.6 IN A ROW')]
PLACES = ['THAILAND', 'SINGAPORE', 'PHILIPPINES', 'MALAYSIA', 'HONG KONG', 'TAIWAN', 'MACAU', 'CHINA', 'CAMBODIA', 'SRI LANKA', 'JAPAN']
class Base:
    def __init__(s, W, H, A):
        s.W, s.H, s.A, s.asp = W, H, A, W/H; s.c = moderngl.create_standalone_context(backend='egl')
    def tex(s, a):
        a = np.ascontiguousarray(a); t = s.c.texture((a.shape[1], a.shape[0]), 1 if a.ndim == 2 else a.shape[2], a.tobytes(), alignment=1, dtype='f4' if a.dtype == np.float32 else 'f1'); t.build_mipmaps(); t.anisotropy = 8.; t.repeat_x = t.repeat_y = False; return t
    @lru_cache(None)
    def img(s, n, h=1600):
        im = Image.open(f'{s.A}/cut/{n}.png').convert('RGBA'); return im.resize((round(im.width*h/im.height), h), Image.LANCZOS)
    @lru_cache(None)
    def logoim(s): return Image.open(f'{s.A}/logo/logo.png').convert('L').resize((2072, 452), Image.LANCZOS)
    @lru_cache(None)
    def textim(s, x, f='ArchivoExpBlack', tr=0):
        F = ImageFont.truetype(f'{s.A}/fonts/{f}.ttf', 300); w = sum(F.getlength(c)+tr for c in x)+40; im = Image.new('L', (int(w), 300)); d = ImageDraw.Draw(im); X = 20
        for c in x: d.text((X, 258), c, 255, font=F, anchor='ls'); X += F.getlength(c)+tr
        return im
def setu(p, /, **k):
    for n, v in k.items():
        if n in p: p[n].value = v
def main(cls, film, step=1):
    a = argparse.ArgumentParser(); a.add_argument('assets'); a.add_argument('out'); a.add_argument('--size', default='1920x1080'); a.add_argument('--from', dest='a', type=float, default=0); a.add_argument('--to', dest='b', type=float, default=60); a.add_argument('--crf', default='15'); a.add_argument('--sheet'); a.add_argument('--cols', type=int, default=4); a = a.parse_args()
    W, H = map(int, a.size.split('x')); s = cls(W, H, a.assets)
    if a.sheet:
        ts = [float(x) for x in a.sheet.split(',')]; im = Image.new('RGB', (W*a.cols, H*-(-len(ts)//a.cols))); d = ImageDraw.Draw(im)
        for i, t in enumerate(ts): x, y = i % a.cols*W, i//a.cols*H; im.paste(Image.fromarray(film(s, t)), (x, y)); d.text((x+4, y+2), f'{t:.2f}', fill=(0, 200, 255), stroke_width=1, stroke_fill=0)
        im.save(a.out, quality=90); return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-g', '60', '-bf', '2', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-threads', '2', a.out], stdin=subprocess.PIPE)
    old = None
    for i in range(round(a.a*60), round(a.b*60)):
        if i//step != old: old = i//step; f = film(s, old*step/60).tobytes()
        p.stdin.write(f)
    p.stdin.close(); sys.exit(p.wait())
