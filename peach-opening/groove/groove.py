"""groove.py <assets> <wav> <out.mp4|jpg> [--size WxH --from s --to s --crf n --sub n --sheet t,t --cols n]
THE GROOVE: one record groove draws everything. Inputs: still photos, the logo, the soundtrack. No video footage."""
import argparse, math, subprocess, sys, wave, numpy as np, moderngl
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser(); ap.add_argument('assets'); ap.add_argument('wav'); ap.add_argument('out'); ap.add_argument('--size', default='1920x1080'); ap.add_argument('--from', dest='a', type=float, default=0); ap.add_argument('--to', dest='b', type=float, default=60)
ap.add_argument('--crf', default='14'); ap.add_argument('--sub', type=int, default=4); ap.add_argument('--sheet'); ap.add_argument('--cols', type=int, default=4)
B = 60/128; BAR = 4*B; FPS = 60; TAU = 2*math.pi
PLUM, FLESH, HOT, LEAF, CREAM = (.075, .012, .06), (1., .70, .52), (1., .22, .26), (.72, .93, .20), (1., .91, .80)
FS = '''#version 330
uniform vec2 res,jit,foc,ctr,pos,mpos,clip,cdir;uniform sampler2D ph,mk;uniform sampler2D snd;
uniform float zoom,N,rot,tilt,amp,amt,front,mh,mw,mode,circ,lo,hi,thin,kr,ka,flipx,mon,alpha,dot_,roll;uniform vec3 bg,ink,hot,leaf;out vec4 o;
vec4 P(vec2 p){vec2 s=vec2(textureSize(ph,0));p-=pos;p.x*=flipx;vec2 u=foc+vec2(p.x*s.y/s.x,-p.y)/zoom;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return vec4(0);return texture(ph,u);}
float M(vec2 p){if(mon<=0.)return 0.;vec2 s=vec2(textureSize(mk,0));p-=mpos;vec2 u=vec2(p.x/(mh*s.x/s.y),-p.y/mh)+.5;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return 0.;return texture(mk,u).r*mon;}
void main(){vec2 s=(gl_FragCoord.xy+jit-.5*res)/res.y;float px=1./res.y;
 float A=alpha;float cd=dot(s,cdir);A*=smoothstep(clip.x-px*.5,clip.x+px*.5,cd)*(1.-smoothstep(clip.y-px*.5,clip.y+px*.5,cd));if(A<=0.)discard;
 vec2 p=s;if(roll!=0.){float c=cos(roll),n=sin(roll);p=mat2(c,n,-n,c)*p;}
 if(tilt>0.){float k=1./(1.-tilt*p.y);p*=k;}
 px=max(px,max(length(dFdx(p)),length(dFdy(p))));
 vec2 q=p-ctr;float r=length(q);if(circ<9.)A*=1.-smoothstep(circ-px,circ+px,r);if(A<=0.)discard;
 float g=M(s);vec4 v=P(p);
 if(mode>1.5){if(g<=0.)discard;o=vec4(ink,g*A);return;}                                   // plain lettering
 if(mode>.5){o=vec4(mix(bg,v.rgb/max(v.a,.001),v.a),A);return;}                             // the photograph itself
 float a=atan(q.y,q.x)+rot;float w0=(r-kr)/.10;float rr=r+ka*exp(-w0*w0)*sin((r-kr)*30.);   // every kick sends a ring through the grooves
 float turn=a/6.2831853,x=rr*N-turn+g*.5,k=floor(x),f=x-k,al=k+turn;                         // al: distance along the one line
 float e=max(px*N*.75,.008);float sw=texture(snd,vec2(fract(al*.37),.5)).r;float d=abs(f-.5-amp*sw*(1.-g));
 float l=smoothstep(lo,hi,dot(v.rgb,vec3(.3,.55,.15)))*amt;float w=mix(mix(thin,.47,pow(l,.85)),mw,g);
 float m=smoothstep(w+e,w-e,d);m*=1.-smoothstep(front-.004,front,al-g*.5);
 vec3 c=mix(ink,hot,smoothstep(.25,.0,l)*v.a*amt*.9);c=mix(c,hot,g);
 vec3 col=mix(bg,c,m);if(dot_>0.)col=mix(col,leaf,1.-smoothstep(dot_-px,dot_+px,r));
 if(front<900.){float tip=front;float fr=(tip+.5+0.)/N;vec2 T=ctr;float ta=fract(tip)*6.2831853-rot;float tr=(floor(tip)+.5+fract(tip))/N;T+=tr*vec2(cos(ta),sin(ta));col=mix(col,leaf,(1.-smoothstep(.16/N,.16/N+px*2.,length(p-T)))*(1.-smoothstep(4.,9.,front)));}
 o=vec4(col,A);}'''
def wavread(p):
    w = wave.open(p); r = np.frombuffer(w.readframes(w.getnframes()), 'u1').reshape(-1, 2, 3); return ((r[..., 0].astype('i4') | r[..., 1].astype('i4') << 8 | (r[..., 2].astype('i1').astype('i4') << 16))/8388608.).mean(1)
class Stage:
    def __init__(s, W, H, A, wav, sub):
        s.W, s.H, s.A, s.sub = W, H, A, sub; c = s.c = moderngl.create_standalone_context(backend='egl'); c.enable(moderngl.BLEND)
        s.p = c.program(vertex_shader='#version 330\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0,1);}', fragment_shader=FS); s.va = c.vertex_array(s.p, []); s.fb = c.simple_framebuffer((W, H), 3)
        for n, i in (('ph', 0), ('mk', 1), ('snd', 2)): s.p[n].value = i
        s.black = c.texture((1, 1), 4, b'\0'*4)
        s.au = np.convolve(wavread(wav), np.ones(48)/48, 'same')[::16].astype('f4'); s.st = c.texture((1024, 1), 1, dtype='f4')
    @lru_cache(None)
    def photo(s, n):
        a = np.asarray(Image.open(f'{s.A}/cut/{n}.png').convert('RGBA')).astype('f4')/255; a = a.copy(); a[..., :3] *= a[..., 3:]; t = s.c.texture((a.shape[1], a.shape[0]), 4, (a*255+.5).astype('u1').tobytes(), alignment=1); t.build_mipmaps(); t.anisotropy = 8.; t.repeat_x = t.repeat_y = False; return t
    def mask(s, im): t = s.c.texture(im.size, 1, im.tobytes(), alignment=1); t.build_mipmaps(); t.anisotropy = 8.; t.repeat_x = t.repeat_y = False; return t
    @lru_cache(None)
    def logo(s): return s.mask(Image.open(f'{s.A}/logo/logo.png').convert('L'))
    @lru_cache(None)
    def text(s, x, f='ArchivoExpBlack', tr=0):
        F = ImageFont.truetype(f'{s.A}/fonts/{f}.ttf', 300); w = sum(F.getlength(c)+tr for c in x)+40; im = Image.new('L', (int(w), 300)); d = ImageDraw.Draw(im); X = 20
        for c in x: d.text((X, 258), c, 255, font=F, anchor='ls'); X += F.getlength(c)+tr
        return s.mask(im)
    def layer(s, photo=None, mask=None, **k):
        d = dict(res=(s.W, s.H), jit=s.jit, foc=(.5, .2), ctr=(0, 0), pos=(0, 0), mpos=(0, 0), clip=(-9, 9), cdir=(.70710678, .70710678), zoom=3., N=62., rot=0., tilt=0., amp=.10, amt=1., front=999., mh=.3, mw=.42, mode=0., circ=99., lo=.05, hi=.85, thin=.045, kr=0., ka=0., flipx=1., mon=1. if mask else 0., alpha=1., dot_=0., roll=0., bg=PLUM, ink=FLESH, hot=HOT, leaf=LEAF); d.update(k)
        (s.photo(photo) if photo else s.black).use(0); (mask or s.black).use(1); s.st.use(2)
        for n, v in d.items(): s.p[n].value = v
        s.va.render(moderngl.TRIANGLES, vertices=3)
    def frame(s, t):
        acc = np.zeros((s.H, s.W, 3), 'u2')
        for j in range(s.sub):
            u = min(max(t+(j/s.sub-.375)*.5/FPS, 0), 59.9999); s.jit = ((j+.5)/s.sub-.5, ((j*2+1) % (s.sub+1))/(s.sub+1)-.5+.5/(s.sub+1)) if s.sub > 1 else (0., 0.)
            i = int(t*3000); w = s.au[max(i-1024, 0):i]; w = np.pad(w, (1024-len(w), 0)); w = w*np.minimum(1, np.minimum(np.arange(1024), np.arange(1024)[::-1])/60); s.st.write(np.tanh(w*1.6).astype('f4').tobytes())
            s.fb.use(); film(s, u); acc += np.frombuffer(s.fb.read(components=3, alignment=1), 'u1').reshape(s.H, s.W, 3)
        return (acc[::-1]//s.sub).astype('u1')
# ------------------------------------------------------------------ the film
def ss(a, b, x): x = min(max((x-a)/(b-a), 0), 1); return x*x*(3-2*x)
def eo(x, k=5.): return 1-math.exp(-k*max(x, 0))
def lp(a, b, x): return a+(b-a)*x
FOC = dict(p00=(.41, .19), p02=(.45, .22), p04=(.49, .19), p05=(.53, .26), p08=(.47, .22), p09=(.47, .20), p10=(.50, .22), p11=(.50, .20), p12=(.48, .23))
KON = lambda b: 4 <= b < 24 or 28 <= b < 30
def film(s, t):
    n = t/BAR; b = int(n); u = (n-b)*BAR; hit = t % B; k = math.exp(-hit/.10) if KON(b) and not (b == 15 and u > 3*B) else 0.
    base = dict(rot=-t*TAU*.555, kr=.05+hit*2.4, ka=.0065*(1 if k else 0)*math.exp(-hit/.28), amp=.17)
    def F(photo, mask=None, **q): d = dict(base, foc=FOC.get(photo, (.5, .2))); d.update(q); s.layer(photo, mask, **d)
    def T(x, x0, y, h, col, al=1., f='ArchivoExpSemi', tr=10, anchor='l'): m = s.text(x, f, tr); w = h*m.width/m.height; s.layer(None, m, mode=2., mh=h, mpos=(x0+(w/2 if anchor == 'l' else -w/2 if anchor == 'r' else 0), y), ink=col, alpha=al)
    if n < 4:                                                          # the needle lands, one line starts to run and becomes her
        z = eo(max(t-.47, 0)/4.6, 2.3); N = lp(9, 66, ss(.3, 2.7, n)); fr = -1. if t < .47 else (max(t-.47, 0)*1.55)+max(t-1.4, 0)**2.55*3.2
        F('p12', N=N, front=min(fr, 998) if fr < 95 else 999., amt=ss(2.0, 3.6, n), amp=lp(.30, .14, ss(1, 3, n)), pos=(.10, -.02), zoom=lp(2.6, 3.0, ss(2, 4, n)), ctr=(lp(0, -.25, ss(1, 3.4, n)), lp(0, .16, ss(1, 3.4, n))), dot_=.012 if t > .47 else 0.)
    elif n < 8:
        i = int((n-4)//2); v = (n-4) % 2
        if i == 0: F('p12', N=66, pos=(.10, -.02), zoom=3.0+.12*v+.05*k, ctr=(-.25-.05*v, .16), dot_=.012+.006*k)
        else:
            F('p12', N=66, pos=(.10, -.02), zoom=3.24+.05*k, ctr=(-.35, .16), dot_=.012)
            c = 1.9*eo(v*BAR, 2.6); F(None, s.logo(), N=34, ctr=(-.35, .16), circ=c, mh=.33*(1+.02*v), mpos=(0, 0), amp=.20, dot_=.014+.008*k)
    elif n < 12:                                                       # what she has won
        i = min(int((n-8)/(4/3)), 2); v = n-8-i*4/3; e = eo(v*BAR, 7); ph, big, l1, l2, sd = (('p09', ('NO.1',), 'JAPANESE FEMALE DJ RANKING', 'FRESH TOP20 DJANES AWARD 2022', 1), ('p08', ('TOP', '50'), 'DJANEMAG ASIA 2023', '16TH IN ASIA / 3RD IN JAPAN', -1), ('p02', ('NO.1', 'X3'), 'ITUNES DANCE ALBUM CHART', 'VOL.4 / VOL.5 / VOL.6 IN A ROW', 1))[i]
        bgc, ik, ht, cp = ((PLUM, FLESH, HOT, CREAM), (HOT, CREAM, PLUM, PLUM), (PLUM, FLESH, LEAF, CREAM))[i]; c = (sd*lp(1.05, .86, ss(0, 1.33, v)), .34)
        if i: F(('p09', 'p08')[i-1], N=60, bg=(PLUM, HOT)[i-1], ink=(FLESH, CREAM)[i-1], hot=(HOT, PLUM)[i-1], pos=((.53, -.53)[i-1], -.03), zoom=2.75, ctr=((.86, -.86)[i-1], .34))
        cl = dict(clip=(lp(1.0, -1.1, e), 9) if i else (-9, 9), cdir=(.7071*sd, .7071))
        F(ph, N=60, bg=bgc, ink=ik, hot=ht if i != 2 else HOT, pos=(sd*.53, -.03), zoom=2.6+.12*v+.04*k, ctr=c, **cl)
        if e > .55:
            x0 = -sd*.83; hs = .34 if len(big) == 1 else .27
            for j, w in enumerate(big): m = s.text(w); ww = hs*m.width/m.height; y = (.12 if len(big) == 1 else .25-.23*j)-(1-eo(v*BAR-.18-.1*j, 9))*.06; s.layer(None, m, mode=2., mh=hs, mpos=(x0+sd*ww/2, y), ink=cp if i != 2 else LEAF, alpha=ss(.12+.1*j, .26+.1*j, v*BAR))
            an = 'l' if sd > 0 else 'r'; T(l1, x0+sd*.012, -.13 if len(big) == 1 else -.19, .050, cp, ss(.35, .55, v*BAR), anchor=an); T(l2, x0+sd*.012, -.19 if len(big) == 1 else -.25, .038, cp, ss(.45, .65, v*BAR)*.85, anchor=an)
    elif n < 15:                                                       # where she has played: the names are pressed into the record
        P = ('THAILAND', 'SINGAPORE', 'PHILIPPINES', 'MALAYSIA', 'HONG KONG', 'TAIWAN', 'MACAU', 'CHINA', 'CAMBODIA', 'SRI LANKA', 'JAPAN', 'JAPAN'); i = min(int((n-12)*4+1e-6), 11); v = t-(12*BAR+i*B); v += B*(i == 11); m = s.text(P[i]); h = 1.52*m.height/m.width; h = min(h, .44); a = i*.9+.5*eo(v, 6)
        F(None, m, N=42, ctr=(.55*math.cos(a), .27*math.sin(a)), mh=h*(1+.03*v), mon=ss(0, .09, v), mw=.455, hot=FLESH if i < 10 else LEAF, ink=HOT, thin=.05, amp=.22, dot_=.016+.01*k)
    elif n < 16:                                                       # pulled into the centre, then the hand stops the record
        p = min(u/(3*B), 1); st = max(u-3*B, 0); w = math.sin(st/B*TAU*1.0)*.9*(st > 0)
        F('p12', N=lp(42, 8, ss(0, 1, p)**1.0) if st == 0 else 8., amt=0., pos=(0, 0), ctr=(0, 0), rot=base['rot']-9*p**3+w, thin=lp(.05, .36, p*p), ink=lp3(HOT, FLESH, p), dot_=lp(.02, .16, p**3)*(1+.1*k), amp=lp(.2, .05, p))
    elif n < 20:                                                       # drop one: the mark
        v = n-16; e = eo(v*BAR, 5); q = int(v); c = [(0, 0), (-.62, .30), (.62, -.30), (0, .55)][q]; d = [(0, 0), (0, 0), (-.62, .30), (.62, -.30)][q]; e2 = eo((v-q)*BAR, 6); c = (lp(d[0], c[0], e2), lp(d[1], c[1], e2))
        g = v >= 2; F(None, s.logo(), N=lp(8, 30, e), ctr=c, bg=LEAF if g else HOT, ink=PLUM if g else CREAM, hot=HOT if g else PLUM, leaf=HOT if g else LEAF, mh=.345*(1.0+.5*(1-e))+.012*k, mw=.45, thin=.05+.05*k, amp=.24, ka=base['ka']*2, dot_=.03+.12*(1-e)+.01*k, roll=0.)
    elif n < 22:
        v = n-20; j = int(v); w = v-j; ph = ('p09', 'p00')[j]; F(ph, N=58, bg=HOT, ink=CREAM, hot=PLUM, pos=((.22, -.22)[j], -.02), zoom=3.0+.25*w+.05*k, ctr=(lp((-.7, .7)[j], (-.35, .35)[j], eo(w, 2)), .1), thin=.05, dot_=.014+.008*k, lo=.10, hi=.9)
    elif n < 24:                                                       # the cut: groove on one side, the photograph on the other
        v = (n-22)/2; c = lp(-1.05, 1.05, .5-.5*math.cos(math.pi*min(v*1.35, 1))) if v < .75 else lp(1.05, -.02, eo((v-.75)*8, 1.6)); q = dict(pos=(.05, -.03), zoom=2.75+.25*v)
        F('p12', N=64, ctr=(-.42, .2), dot_=.012, **q); F('p12', mode=1., bg=LEAF, clip=(-9, c), **q) ; s.layer(None, None, mode=0., thin=.9, amt=0., bg=HOT, ink=HOT, clip=(c-.007, c+.007))
    elif n < 28:                                                       # break: slow, close
        v = n-24; i = int(v//2) if v < 3 else 1; w = v-2*i; ph = ('p02', 'p12')[i]; p = ss(3, 4, v); st = max(u-3*B, 0) if b == 27 else 0
        F(ph, N=lp(88, 74, w/2) if p == 0 else lp(74+7*0, 12, p**1.3)+0, foc=FOC[ph], pos=(lp((.16, -.14)[i], (.10, -.06)[i], w/2), -.05), zoom=lp(4.0, 4.5, w/2), ctr=(lp((-.7, .72)[i], (-.5, .5)[i], w/2)*(1-p), .28*(1-p)), rot=-t*TAU*.18-6*p**3+math.sin(st/B*TAU)*.9, amp=.12, amt=1-ss(3.1, 3.6, v), thin=lp(.04, .30, p*p), dot_=lp(.01, .15, p**3))
    elif n < 30:                                                       # drop two: five of her on the logo's diagonal
        v = n-28; e = eo(v*BAR, 3.5); PH = ('p10', 'p08', 'p12', 'p09', 'p02'); C = ((PLUM, FLESH, HOT), (HOT, CREAM, PLUM), None, (HOT, CREAM, PLUM), (PLUM, FLESH, HOT)); D = (.9578, .2874); W = .345
        for j, ph in enumerate(PH):
            o = (j-2)*W; sh = (1-eo(v*BAR-.05*abs(j-2), 4))*1.3*(1 if j % 2 else -1); cl = dict(clip=(o-W/2-(j == 0), o+W/2+(j == 4)), cdir=D); q = dict(pos=(o*1.044-.04, .115+sh+.012*k*(1 if j % 2 else -1)), zoom=1.72+.10*v)
            if v >= 1: q['zoom'] += .06
            if C[j] is None: F(ph, mode=1., bg=LEAF, **q, **cl)
            else: F(ph, N=74, bg=C[j][0], ink=C[j][1], hot=C[j][2], ctr=(o*1.044-.13, .56), **q, **cl)
        L = s.logo(); h = .25*(1+.35*(1-e))+.008*k; y = -.31; hw = h*L.width/L.height/2+.05
        F(None, L, N=26, ctr=(0, y), bg=PLUM, ink=FLESH, hot=CREAM, mh=h, mpos=(0, y), mw=.5, thin=.05, clip=(-9, y+.165), cdir=(0, 1), amp=.24, alpha=ss(0, .12, v*BAR))
    else:                                                              # the record runs backwards, the line goes home
        v = u+(b-30)*BAR; p = ss(2*B, 2*B+1.55, v); e = eo(v, 5); fr = 999. if p <= 0 else 34*(1-p)**1.5-.2; last = t > 59.0
        F(None, s.logo(), N=30, mh=.345*(1+.3*(1-e)), mw=.45, front=fr if not last else -1., rot=-t*TAU*.555*0+v*lp(-1.5, 14, p), amp=.2*(1-p)+.03, dot_=.02+.1*(1-e) if t < 59.0 else .02*(1-ss(59.0, 59.35, t)), hot=HOT)
def lp3(a, b, x): return tuple(lp(p, q, x) for p, q in zip(a, b))
if __name__ == '__main__':
    a = ap.parse_args(); W, H = map(int, a.size.split('x')); s = Stage(W, H, a.assets, a.wav, a.sub)
    if a.sheet:
        ts = [float(x) for x in a.sheet.split(',')]; im = Image.new('RGB', (W*a.cols, H*-(-len(ts)//a.cols))); d = ImageDraw.Draw(im)
        for i, t in enumerate(ts): x, y = i % a.cols*W, i//a.cols*H; im.paste(Image.fromarray(s.frame(t)), (x, y)); d.text((x+4, y+2), f'{t:.2f}', fill=(0, 200, 255))
        im.save(a.out, quality=90); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-g', '60', '-bf', '2', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-threads', '2', a.out], stdin=subprocess.PIPE)
    for i in range(round(a.a*60), round(a.b*60)): p.stdin.write(s.frame(i/60).tobytes())
    p.stdin.close(); sys.exit(p.wait())
