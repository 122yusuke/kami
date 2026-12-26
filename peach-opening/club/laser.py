"""LASER: black room, haze, green light that cuts. 140 BPM, 35 bars. python3 laser.py <assets> <out>"""
from club import *
B, BAR = 60/140, 240/140
SMK = '''float fb(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*N(p);p=p*2.03+vec2(3.1,1.7);a*=.5;}return v;}
'''
BEAMS = GL+SMK+'''uniform vec4 bm[48];uniform vec4 en[48];uniform int nb;uniform vec3 col;uniform float wid,cutoff;void main(){vec2 s=scr();float I=0.,C=0.;float hz=.35+1.3*pow(fb(s*2.6+vec2(tm*.22,-tm*.07)),1.5)+.25*N(s*19.+tm);
 for(int i=0;i<nb;i++){vec2 o0=bm[i].xy,v=en[i].xy-o0;float L=length(v);v/=max(L,1e-4);vec2 q=s-o0;float t=dot(q,v);float d=abs(q.x*v.y-q.y*v.x);if(t<0.||t>L)continue;float w=wid*(1.+bm[i].w*t);float f=bm[i].z*exp(-t*en[i].z);I+=f*(.0000065/(d*d+.0000065)*.55+w*.9/(d+w)*.10+.010/(d+.05)*.035);C+=f*smoothstep(w,w*.2,d);}
 o=vec4((col*I*(.4+hz)+(col*.6+vec3(.75))*C*(.55+.45*hz))*1.2,0);}'''
# a flat sheet of light seen edge on, smoke rolling through it
SHEET = GL+SMK+'''uniform vec2 c;uniform float a0,sp,inten,len,sd;uniform vec3 col;void main(){vec2 q=scr()-c;float r=length(q);float a=atan(q.x,-q.y)-a0;a=mod(a+3.14159,TAU)-3.14159;float e=smoothstep(sp,sp-.015,abs(a));if(e<=0.)discard;float ln=smoothstep(sp-.03,sp-.002,abs(a))*1.6;
 vec2 p=vec2(a*3.2+sd,r*2.2-tm*.55);float sm=fb(p*vec2(2.,1.6)+fb(p*3.+tm*.2)*1.3);sm=pow(smoothstep(.22,.86,sm),1.7);float st=.75+.25*N(vec2(a*160.+sd,tm*3.));float f=exp(-r*len)*(1.-exp(-r*14.));o=vec4(col*(sm*1.5+.10+ln*.5)*st*f*e*inten,0);}'''
HAZE = GL+SMK+'''uniform vec3 col;uniform vec2 c;uniform float k;void main(){vec2 s=scr();float n=fb(s*1.6+vec2(tm*.06,tm*.03))*fb(s*3.1-vec2(tm*.09,0))*2.;o=vec4(col*k*n*exp(-dot(s-c,s-c)*2.2),1);}'''
GR, WT, RD, PCH, ICE = (.03, 1., .16), (.75, .95, 1.), (1., .02, .03), (1., .30, .12), (.05, .42, 1.)
class S(Club):
    def __init__(s, *a): super().__init__(*a, beams=BEAMS, sheet=SHEET, haze=HAZE)
    def beams(s, L, col, wid=.0016, decay=.25):                           # L: (x0, y0, x1, y1, strength)
        L = list(L)[:48]; n = len(L); z = [(0., 0., 0., 0.)]*(48-n); s.go('beams', add=True, bm=[(x, y, k, 1.2) for x, y, _, _, k in L]+z, en=[(X, Y, decay, 0.) for _, _, X, Y, _ in L]+z, nb=n, col=col, wid=wid)
    def fan(s, x, y, a, sp, n, col, k=1., L=2.4, **q): s.beams([(x, y, x+L*math.sin(b), y-L*math.cos(b), k) for b in (np.linspace(a-sp, a+sp, n) if n > 1 else [a])], col, **q)
    def sheet(s, x, y, a, sp, col, k=1., ln=.9, sd=0.): s.go('sheet', add=True, c=(x, y), a0=a, sp=sp, inten=k, len=ln, sd=sd, col=col)
    def haze(s, col, k=1., c=(0, .1)): s.go('haze', col=col, c=c, k=k)
    def trace(s, x, y, h, src, col, p0=0., p1=1., k=1., nb=16):          # the logo written by light, with the beams that write it
        t, a = s.sd('LOGO'); t.use(0); s.go('line', tx=0, c=(x, y), sz=(a+1.6, 2.6), h=h, col=mul(col, k), p0=p0 if p0 > 0 else -.3, p1=p1 if p1 < .999 else 1.3); P = s.rim(); X = P[:, 0]/(a)+.5; i0, i1 = np.searchsorted(X, (p0, p1)); L = []
        for j in range(nb):
            if i1-i0 < 4: break
            i = i0+int(((rnd(j, 3)+s.t*(.35+.3*rnd(j, 4))*(1 if j % 2 else -1)) % 1)*(i1-i0-1)); L.append((src[0], src[1], x+P[i, 0]*h, y+P[i, 1]*h, .55*k))
        s.beams(L, col, wid=.0011, decay=.1)
    def lher(s, n, x, y, h, A, C=WT, key=1., rim=1., **k): w = .55 if n == 'p10' else 1.; s.her(n, x, y, h, **{**dict(la=(1, .45), lb=(-1, .45), ra=mul(A, 2.6*rim*w), rb=mul(C, 1.9*rim*w), key=tuple(key*w*(.86+.14*c) for c in A), fill=tuple(key*w*(.36+.30*c) for c in A), expo=.74, sat=.80), **k})
LINE = GL+'''uniform sampler2D tx;uniform vec2 c,sz;uniform float h,p0,p1;uniform vec3 col;void main(){vec2 q=(scr()-c)/h;vec2 u=vec2(q.x,-q.y)/sz+.5;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)discard;float X=q.x/(sz.x-1.6)+.5;float m=smoothstep(p0-.004,p0,X)*smoothstep(p1+.004,p1,X);if(m<=0.)discard;float d=abs(texture(tx,u).r)*h;float jit=.80+.20*N(vec2(X*90.,tm*22.));o=vec4(((col+vec3(1.))*smoothstep(.0030,.0008,d)*1.6+col*(.00004/(d*d+.00004)*.8+.004/(d+.02)*.35))*m*jit*smoothstep(.6*h,.2*h,d),0);}'''
_i = S.__init__
def init(s, *a): _i(s, *a); p = s.c.program(vertex_shader=VS, fragment_shader=LINE); s.P['line'] = (p, s.c.vertex_array(p, []))
S.__init__ = init
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 19 or 20 <= n < 28 or 30 <= n < 34; k = math.exp(-v/.13) if on else 0.; r = lambda i, j=0: rnd(i, j)-.5; s.begin(); FL = dict(tint=(1, 1, 1), base=(.001, .002, .002), amp=.035)
    if n < 4:                                                            # one beam finds the haze, then two, then a sheet
        p = n/4; e = ss(.15, .5, n); s.haze(GR, .02+.05*p); a = lp(-1.15, .75, ss(.2, 3.6, n)); s.fan(-.62, .56, a*.8+.35, 0, 1, GR, 1.5*e, decay=.15)
        if n > 1: s.fan(.62, .56, -a*.8-.35, 0, 1, GR, 1.5*ss(1, 1.2, n), decay=.15)
        if n > 2: s.sheet(0, .62, .25*math.sin(t), lp(.02, .75, ss(2, 3.7, n)), GR, 1.3*ss(2, 2.4, n))
        s.floor(-.33, refl=.8, **FL); return s.end(bloom=.8, vig=1., fade=ss(0, .25, t)*(1-ss(3.94, 3.99, n)))
    if n < 8:                                                            # lasers write the name
        p = ss(0, 2.7, n-4); s.haze(GR, .05+.04*k); sw = .55*math.sin(t*1.1); s.sheet(-.95, .55, .75+sw*.3, .22, GR, .7, sd=3.); s.sheet(.95, .55, -.75+sw*.3, .22, GR, .7, sd=9.); s.trace(0, .04, .34*(1+.012*k), (0, .62), GR, 0., p, 1.1+.5*k, nb=18)
        if n > 6.7: s.fan(0, .60, sw*.4, .95, 13, GR, .55*(.4+k))
        s.floor(-.30, refl=.8, **FL); return s.end(bloom=.9, vig=1., fade=ss(0, .1, u+.02) if n < 5 else 1.)
    if n < 12:                                                           # a figure against the light, then the light turns round
        T = t-8*BAR; L = eo(t-10*BAR, 6) if n >= 10 else 0.; z = 1.46+.06*T/BAR/2; s.haze(GR, .12+.06*k, (0, .15)); a = t*.9
        for i in range(2): s.sheet(0, .05, a*(1 if i else -1)*.35+math.pi+(i-.5)*1.2, .55, GR, .9*(1-.5*L), .6, sd=i*5.)
        s.fan(0, .10, math.pi+.3*math.sin(t), 1.45, 15, GR, .8+.5*k, decay=.4); s.lher('p12', 0, .17, z, GR, GR if L < .01 else WT, key=.02+1.0*L, rim=1.0+.25*k, sweep=lp(-1.2, 1.4, ss(10.1, 11.8, n))); s.floor(-.42, refl=.75, **FL); return s.end(bloom=.7, vig=1., flash=.35*math.exp(-(t-10*BAR)/.10) if n >= 10 else 0., fc=(.5, 1.2, .6))
    if n < 16:                                                           # results
        i = min(int((n-12)/(4/3)+1e-6), 2); T = t-(12+i*4/3)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; s.haze(GR, .08, (sd*.4, .1)); s.fan(-sd*.95, .56, sd*(.95+.25*math.sin(t*1.3)), .40, 9, GR, .55+.4*k, decay=.5); s.sheet(sd*.95, .60, -sd*(.5+.2*math.sin(t)), .3, GR, .8, sd=i*4.); z = 1.52+.05*T; e = back(T/.3); s.lher(ph, sd*(.45+.5*(1-e)), .17, z, GR, WT, la=(-sd, .45), lb=(sd, .45), sweep=lp(-1., 1.3, ss(.3, 2, T)), key=1.05); H = .30 if len(big) == 1 else .225
        for j, w in enumerate(big): h = s.fit(w, .98, H*1.42); q = ss(.02+.07*j, .30+.07*j, T); y = .15 if len(big) == 1 else .28-.27*j; s.black(w, -sd*.82, y, h, c0=(1.5, 1.6, 1.55), anchor=-sd, wipe=q); X = -.82 if sd > 0 else .82-h*s.tt(w, 'ArchivoExpBlack', 0)[1]; s.beams([(0, .75, X+h*s.tt(w, 'ArchivoExpBlack', 0)[1]*q, y+.13, 1.2)] if 0 < q < 1 else [], GR)
        y = -.08 if len(big) == 1 else -.17
        for j, (w, h, c) in enumerate(((l1, .052, (1.3, 1.4, 1.35)), (l2, .040, mul(GR, 1.6)))): h = min(h, .93/s.tt(w)[1]); s.type(w, -sd*.82, y-.064*j, h, c, anchor=-sd, wipe=ss(.28+.1*j, .65+.1*j, T)*1.05)
        s.floor(-.42, refl=.6, **FL); return s.end(bloom=.7, vig=1.)
    if n < 19:                                                           # a place a beat, between two walls of beams
        j = min(int((n-16)*4+1e-6), 10); q = t-(16*BAR+j*B); w = PLACES[j]; h = s.fit(w, 1.50, .46)*(1+.05*q); s.haze(GR, .10); J = j == 10; C = RD if J else GR
        for sd in (-1, 1): s.beams([(sd*(.10+.06*i)*(1+q*.25), .02, sd*(.35+.62*i)*1.5, .85-.0*i, .8*(1-.06*i)) for i in range(7)]+[(sd*(.10+.06*i)*(1+q*.25), .02, sd*(.35+.62*i)*1.5, -.85, .8*(1-.06*i)) for i in range(7)], C, decay=.2) if (j+(sd > 0)) % 2 or J else s.sheet(sd*1.0, .0, -sd*math.pi/2, .30, C, 1.2, sd=j*2.)
        s.black(w, 0, 0, h, c0=(1.7, 1.75, 1.7) if not J else (1.8, 1.5, 1.45), alpha=ss(-.01, .03, q)); return s.end(bloom=.75, vig=1., ca=.002+.012*math.exp(-q/.06))
    if n < 20:                                                           # everything narrows to one line, and goes out
        q = n-19; s.haze(GR, .05*(1-q)); s.fan(0, .62, 0, .95*(1-ss(0, .78, q))+.0005, 17, GR, .8*(1-q*.4)); s.floor(-.33, refl=.8, **FL); return s.end(bloom=.9, vig=1., fade=1-ss(.80, .86, q))
    if n < 28 or 30 <= n < 34:                                           # drops
        second = n >= 30; g = b-30 if second else b-20; T = u; q = T/BAR; e = back(T/.28); A = (GR, GR, ICE, ICE, GR, GR, RD, RD)[g] if not second else (PCH, PCH, GR, PCH)[g]; tg = t-(30 if second else 20)*BAR; s.haze(A, .14+.10*k); d = 1 if bt % 2 else -1
        kind = (0, 1, 2, 0, 1, 2, 0, 1)[g] if not second else (3, 3, 3, 3)[g]; P = ('p12', 'p09', 'p02', 'p05', 'p00', 'p11', 'p12', 'p04')[g]
        aim = d*eo(v, 14)*.5-d*.25
        for sd in (-1, 1): s.fan(sd*.98, .58, -sd*.80+aim, .42, 11, A, .55+.55*k, decay=.3)
        if kind == 0:                                                    # centre, light from behind
            s.fan(0, .12, math.pi+aim*.6, 1.5, 17, A, .7+.7*k, decay=.45); s.trace(0, .20, .37, (0, .75), WT, k=.55+.5*k, nb=6); z = 1.45*lp(1.18, 1, e)+.07*q; s.lher(P, 0, .15, z, A, WT, rim=1.1+.4*k, key=1.05, sweep=lp(-1.1, 1.3, q))
        elif kind == 1:                                                  # her at one side, the name three times
            sd = 1 if g % 2 else -1; s.sheet(-sd*.9, .1, sd*math.pi/2, .5, A, 1.1, .7, sd=g*3.)
            for i in range(3): s.black('LOGO', -sd*.36+.015*d*k*(i-1), .27-.27*i, .205, c0=mul(WT, 1.25) if (bt+i) % 3 == 0 else mul(A, .16), alpha=1.)
            z = 1.85*lp(1.15, 1, e)+.08*q; s.lher(P, sd*.42, .12, z, A, WT, la=(-sd, .4), lb=(sd, .4), rim=1.1+.4*k, key=1.05, sweep=lp(-1.1, 1.3, q))
        elif kind == 2:                                                  # three slits
            for i in range(3):
                c = (i-1)*.56; e2 = back((T-.07*i)/.30); s.lher((P, 'p12', 'p09')[i], c, .10+(1-e2)*.9*(-1)**i, 1.62+.06*q, A, WT, cut=(c-.235, -9, c+.235, 9), rim=1.+.4*k, sweep=lp(-1.1, 1.3, q))
            s.beams([(x, .6, x, -.6, 1.1+.7*k) for i in range(3) for x in ((i-1)*.56-.24, (i-1)*.56+.24)], A, wid=.0022, decay=0.); s.black('LOGO', 0, -.30, .235*(1+.02*k), c0=(1.5, 1.6, 1.55))
        else:                                                            # all five
            s.fan(0, .05, math.pi+aim*.5, 1.5, 17, A, .7+.7*k, decay=.45); zz = 1+.02*tg/BAR
            for i, (p, x, h, y) in enumerate((('p10', -.70, 1.06, .16), ('p04', .70, 1.06, .16), ('p02', -.37, 1.16, .185), ('p09', .38, 1.18, .185), ('p12', 0, 1.36, .20))): e3 = back((tg-.07*i)/.34); s.lher(p, x*zz, y-(1-e3)*1.1+.006*k, h*zz, A, WT, la=(1 if x >= 0 else -1, .5), lb=(-1 if x >= 0 else 1, .5), rim=1.+.4*k, sweep=lp(-2, 2, q))
            s.black('LOGO', 0, -.285, .27*(1+.025*k), c0=(1.6, 1.65, 1.6), alpha=ss(.05, .15, tg))
        s.floor(-.43, refl=.55, **FL) if kind in (0,) else None; return s.end(bloom=.75+.3*k, vig=.9, ca=.002+.004*k, flash=.30*math.exp(-tg/.11) if tg < .8 else 0., fc=(.8, 1.2, .9) if not second else (1.2, .7, .5))
    if n < 30:                                                           # break: a single thin sheet passes down over her face
        T = t-28*BAR; p = T/(2*BAR); y = lp(.86, -.62, ss(0, 1, p)); s.haze(ICE, .03); z = 2.1+.05*T; s.lher('p12', .0, .06, z, ICE, ICE, key=.10, rim=.45, sat=.35); c = .30+.05*p
        s.lher('p12', 0, .06, z, ICE, WT, key=1.25, rim=.9, cut=(-9, y-c, 9, y+c)); s.beams([(-1.0, y+c, 1.0, y+c, 1.1), (1.0, y-c, -1.0, y-c, 1.1)], ICE, decay=0.); return s.end(bloom=.7, vig=1.3, fade=min(ss(0, .15, T+.02), 1-ss(.93, .98, p)))
    q = n-34; T = t-34*BAR; s.haze(PCH, .10*(1-q)); s.trace(0, .03, .36, (0, .66), PCH, k=1.4*(1-ss(.72, .80, q)), nb=14); s.floor(-.30, refl=.8, **FL); return s.end(bloom=.9, vig=1., flash=.18*math.exp(-T/.11), fc=(1.2, .7, .5), fade=1-ss(.80, .95, q))
if __name__ == '__main__': main(S, film)
