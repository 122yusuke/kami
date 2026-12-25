"""LIQUID GOLD: molten rose gold pours, sets into her name and uncovers her. 124 BPM, 31 bars. python3 gold.py <assets> <out>"""
from glam import *
B, BAR = 60/124, 240/124
MET = GL+'''uniform vec3 g0,g1;uniform float lt;
vec3 env(vec3 r){float a=atan(r.x,r.z+1.4)+lt,y=r.y;float m=smoothstep(-.9,.75,y+.35*sin(a*2.+.6));vec3 c=mix(g1*.30,g0*.80,m*m*(3.-2.*m));
 float st=smoothstep(.16,.02,abs(fract(a*.42+.1)-.5));c+=(g0*.9+vec3(.35,.32,.28))*st*smoothstep(-.7,.2,y)*1.05;float br=smoothstep(.09,.0,abs(y-.55+.15*sin(a)));c+=vec3(1.,.84,.70)*br*1.2;c*=mix(1.,.30,smoothstep(.10,.02,abs(y+.12+.2*sin(a*1.3)))*.8);return c;}
vec3 metal(vec3 n){vec3 r=reflect(normalize(vec3(scr()*vec2(.9,1.1),-1.)),n);float f=pow(1.-max(n.z,0.),4.);return env(r)*(1.+.8*f);}
float wav(vec2 p){p=rot(-.45)*p*vec2(.42,1.35);vec2 q=vec2(N(p*1.1+vec2(tm*.10,0)),N(p*1.1+vec2(4.3,-tm*.12)));vec2 r=p+1.5*q;return N(r*1.5+vec2(0,tm*.16))*.65+N(r*3.1-q*2.)*.25+.10*N(r*5.);}
'''
LIQ = MET+'''uniform float amp,zoom,bright;uniform vec2 off;uniform vec4 pour;uniform float edge;void main(){vec2 s=scr();float a=1.,lip=0.,L=1.;
 // pour: x how far the sheet reaches down, y its upper edge, z drip length
 float dr=N(vec2(s.x*5.+pour.w,1.))*.55+N(vec2(s.x*13.+pour.w,7.))*.30+pow(N(vec2(s.x*24.+pour.w*2.,3.)),3.)*.5;float lo=s.y-(pour.x-pour.z*dr),hi=(pour.y-pour.z*.45*N(vec2(s.x*3.7+pour.w,2.))-.04*N(vec2(s.x*11.,pour.w)))-s.y;float d=min(lo*.55,hi*.8);if(d<0.)discard;
 vec2 p=(s+off)*zoom;float e=.012;float h=wav(p);vec2 g=vec2(wav(p+vec2(e,0))-h,wav(p+vec2(0,e))-h)/e*amp;float b=clamp(d/.045,0.,1.);float sl=(1.-b)*(1.-b)*2.2;g+=(lo*.55<hi*.8?vec2(0,1):vec2(0,-1))*-sl;vec3 n=normalize(vec3(-g,1.));
 float c=smoothstep(0.,.004,d);o=vec4(metal(n)*bright*(.55+.45*smoothstep(0.,.03,d)),1)*c;}'''
WORD = MET+'''uniform sampler2D tx;uniform float asp,h,melt,rt,bev,alpha,bright,seed,soft;uniform vec2 c;uniform vec4 dr[14];uniform int nd;
float F(vec2 s){vec2 q=rot(rt)*(s-c)/h;q+=melt*.35*(vec2(N(q*3.+seed),N(q*3.+9.+seed))-.5);float d=-9.;vec2 sz=vec2(asp,1.)+1.6;int M=melt>.003?34:1;for(int i=0;i<M;i++){float k=M>1?float(i)/33.:0.;float len=melt*(pow(N(vec2(q.x*4.2+seed*3.,2.)),2.)*2.4+.1);vec2 v=(q+vec2(0,len*k))*vec2(1.+.0*k,1.);vec2 u=vec2(v.x,-v.y)/sz+.5;float t=(u.x<0.||u.x>1.||u.y<0.||u.y>1.)?-.8:texture(tx,u).r-k*melt*.045;d=M>1?-smin(-d,-t,.05):t;}
 d=d*h-soft;for(int i=0;i<nd;i++){vec2 v=s-dr[i].xy;v.y*=mix(1.,.72,step(0.,v.y));d=-smin(-d,-(dr[i].z-length(v)),.09);}return d;}
void main(){vec2 s=scr();float d=F(s);if(d<-.05)discard;float e=.0016;vec2 g=vec2(F(s+vec2(e,0))-F(s-vec2(e,0)),F(s+vec2(0,e))-F(s-vec2(0,e)))/(2.*e);float b=clamp(d/bev,0.,1.);float sl=pow(1.-b,1.4)*1.9;float w=wav(s*2.4+seed);vec2 gw=vec2(wav(s*2.4+seed+vec2(.02,0))-w,wav(s*2.4+seed+vec2(0,.02))-w)/.02*(.10+.5*melt);vec3 n=normalize(vec3(-g*sl-gw,1.));float a=smoothstep(-.0008,.0012,d)*alpha;
 vec3 k=metal(n)*bright;float sh=smoothstep(-.05,.0,d)*.55*alpha;o=vec4(k*a,max(a,sh*sh));}'''
BACK = MET+'''uniform vec3 ca,cb;uniform vec2 sp;uniform float amt;void main(){vec2 s=scr();float d=length((s-sp)*vec2(.8,1.));vec3 c=mix(ca,cb,smoothstep(.0,1.0,d));float w=wav(s*1.3+3.);float k=pow(smoothstep(.45,.75,w),2.);o=vec4(c+g0*k*amt*.10*exp(-d*1.6),1);}'''
SPK = GL+'''uniform float amt,fall;uniform vec3 col;void main(){vec2 s=scr();vec3 c=vec3(0);for(int j=0;j<3;j++){float z=5.+5.*float(j);vec2 p=s*z+vec2(float(j)*3.1,tm*fall*(1.+.4*float(j)));vec2 i=floor(p),f=fract(p)-.5;float r=H(i+float(j)*7.);vec2 o2=(vec2(H(i+3.),H(i+8.))-.5)*.7;float d=length((f-o2)*vec2(1.,mix(1.,.5,min(fall*.3,1.))));float tw=.35+.65*pow(.5+.5*sin(tm*(1.5+2.*r)+r*40.),3.);c+=col*step(.62,r)*tw*(smoothstep(.10+.05*r,.0,d)*.25+smoothstep(.03,.0,d)*2.);}o=vec4(c*amt,0);}'''
G0, G1 = (1.0, .44, .19), (.60, .10, .06)
WINE, BLK, CREAM, PEA, ROSE = (.10, .008, .018), (.006, .003, .005), (1., .86, .74), (1., .50, .32), (.42, .05, .08)
class S(Glam):
    def __init__(s, *a): super().__init__(*a, liq=LIQ, word=WORD, back=BACK, spk=SPK)
    def liq(s, **k): s.go('liq', **{**dict(g0=G0, g1=G1, lt=s.t*.25, amp=.55, zoom=1.1, bright=1., off=(0, 0), pour=(-9, 9, 0, 0), edge=1.), **k})
    def word(s, w, x, y, h, melt=0., rot=0., drops=(), bev=None, alpha=1., bright=1., lt=None, seed=0., soft=0., fit=None, anchor=0., c=None):
        t, a = s.sd(w); h = min(h, fit/a) if fit else h; t.use(0); d = list(drops)[:14]; s.go('word', tx=0, asp=a, h=h, melt=melt, rt=rot, c=(x-anchor*h*a/2, y), bev=bev or h*.085, alpha=alpha, bright=bright, seed=seed, soft=soft, g0=(c or (G0, G1))[0], g1=(c or (G0, G1))[1], lt=s.t*.5 if lt is None else lt, nd=len(d), dr=[tuple(q)+(0,)*(4-len(q)) for q in d]+[(0, 0, -9, 0)]*(14-len(d))); return h
    def back(s, ca=WINE, cb=BLK, sp=(0, .1), amt=1., dust=.8, fall=.2): s.go('back', ca=ca, cb=cb, sp=sp, amt=amt, g0=G0, g1=G1, lt=0.); s.spk(dust, fall)
    def spk(s, a, fall=.15, col=(1., .72, .5)): s.go('spk', add=True, amt=a, fall=fall, col=col)
    def gher(s, n, x, y, h, **k): s.her(n, x, y, h, **{**dict(ra=(1.5, .75, .42), rb=(.9, .22, .20), la=(1, .35), lb=(-1, .2), key=(1.0, .90, .84), fill=(.55, .34, .34), expo=.80), **k})
def pour(s, T, seed, d=.62):                                              # gold runs down over the picture and off its foot
    q = T/d
    if 0 <= q < 1: s.liq(pour=(lp(.75, -1.15, min(q*1.9, 1)), lp(3.2, -.62, ss(.30, 1., q)), .40, seed), off=(0, q*1.2), zoom=.9, amp=.6)
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 15 or 16 <= n < 24 or 26 <= n < 30; k = math.exp(-v/.13) if on else 0.; r = lambda i, j=0: rnd(i, j)-.5
    s.begin(BLK)
    if n < 2:                                                            # macro: metal rolling in the dark
        p = n/2; s.liq(zoom=lp(.55, .8, p), amp=lp(.35, .6, p), bright=ss(0, .8, p)*.95, off=(t*.10, 0), lt=t*.55); return s.end(fade=ss(0, 1.2, t)*(1-ss(.93, 1, p)), vig=1.5)
    if n < 6:                                                            # drops rain in and set into the name
        q = (n-2)/2; s.back(amt=2.); s.spk(.5); e = ss(.35, 1.0, q); D = []
        for i in range(12):
            a = i/12; tt = min(max((q-.04*i)*2.2, 0), 1); x = (a-.46)*1.4; D.append((x, lp(.75, r(i, 3)*.10, 1-(1-tt)**2), (.030+.028*rnd(i, 5))*(1-ss(.62, .98, q))-.001))
        z = 1+.05*max(n-4, 0)+.012*k; s.word('LOGO', 0, .0, .335*z, melt=.85*(1-e)*(1 if q < 1 else 0)+.0, soft=.12*(1-ss(.25, .8, q)), drops=D if q < 1 else (), alpha=1., bright=ss(0, .3, q)*(1+.25*k)); s.floor(-.30, tint=(1., .75, .62), refl=.55, base=(.004, .001, .002)); return s.end(vig=1.)
    if n < 8:                                                            # she is uncovered
        T = t-6*BAR; s.back(ca=(.36, .055, .050), sp=(.1, .15), amt=3.); s.word('LOGO', 0, .10-.0*T, .43, bright=.55+.2*k, bev=.03); z = 1.42+.05*T; s.her('p12', .02, .16, z, shadow=.6, alpha=.8); s.gher('p12', .0, .17, z, sweep=lp(-1.2, 1.4, ss(.3, 2.4, T)))
        if T < .62: s.liq(pour=(lp(.0, -1.15, min(T/.2, 1)), lp(1.8, -.62, ss(.0, .62, T)), .40, 3.), zoom=.9, off=(0, T))
        return s.end(vig=1.)
    if n < 12:                                                           # results, cast in gold
        i = min(int((n-8)/(4/3)+1e-6), 2); T = t-(8+i*4/3)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; s.back(ca=((.30, .035, .05), (.34, .12, .06), (.20, .03, .10))[i], sp=(sd*.42, .15), amt=2.5); z = 1.50+.05*T; s.her(ph, sd*.45, .17, z, shadow=.5); s.gher(ph, sd*.43, .18, z, la=(-sd, .3), lb=(sd, .3), sweep=lp(-1., 1.2, ss(.3, 1.9, T))); H = .27 if len(big) == 1 else .205
        for j, w in enumerate(big): m = 1-ss(0, .5, T-.10-.12*j); s.word(w, -sd*.80, (.13 if len(big) == 1 else .27-.25*j), H*(1+.02*k), melt=.55*m, soft=.02*m, anchor=-sd, alpha=ss(.05, .2, T-.1*j), seed=i+j, bright=1.05)
        y = -.09 if len(big) == 1 else -.17
        for j, (w, h, c) in enumerate(((l1, .052, CREAM), (l2, .040, PEA))): h = min(h, .93/s.tt(w)[1]); s.type(w, -sd*.80, y-.062*j, h, c, anchor=-sd, wipe=ss(.35+.15*j, .85+.15*j, T)*1.05)
        if i and T < .42: s.liq(pour=(lp(-.35, -1.3, T/.30), lp(1.1, -.66, eo(T, 9)), .34, 7.+i), zoom=.9, off=(0, T*2))
        return s.end(vig=1.)
    if n < 15:                                                           # one place a beat, stamped over a slow row of her
        j = min(int((n-12)*4+1e-6), 11); T = t-12*BAR; w = PLACES[min(j, 10)]; q = t-(12*BAR+min(j, 10)*B); ph = ('p12', 'p04', 'p09')[min(j//4, 2)]; tt = T-(j//4)*BAR; s.back(ca=((.34, .05, .05), (.30, .13, .05), (.22, .03, .07))[j//4], amt=2.5); z = 1.9+.09*tt; s.gher(ph, .0, .13, z, expo=.72, sweep=lp(-1.2, 1.4, tt/BAR)); m = 1-ss(0, .16, q); s.word(w, 0, -.20, .24*(1+.10*m), melt=.35*m, fit=1.56*(1+.10*m), seed=j*1., bright=1.05+.5*m, bev=.016); return s.end(vig=1.2)
    if n < 16:                                                           # flood
        q = n-15; s.back(amt=2.); s.word('JAPAN', 0, -.20, .24*(1-0*q), fit=1.56, melt=1.2*ss(0, .5, q), alpha=1-ss(.5, .7, q)); s.liq(pour=(lp(.8, -1.0, ss(0, .62, q)), 9, .5, 21.), zoom=lp(.9, 2.2, q*q), amp=lp(.5, 1.0, q), off=(0, q*q*1.6), lt=t*.6+q*q*3); return s.end(vig=1.+2*q, fade=1-ss(.90, .97, q))
    if n < 24:                                                           # drop: a new portrait every bar, the name behind and before her
        g = b-16; T = u; q = T/BAR; P = ('p12', 'p02', 'p09', 'p00', 'p05', 'p10', 'p04', 'p12')[g]; pal = (((.50, .06, .05), (1.5, .7, .4)), ((.30, .05, .22), (1.3, .65, .9)), ((.42, .16, .05), (1.6, .85, .4)), ((.26, .02, .05), (1.5, .6, .45)))[g % 4]; e = back(T/.32); side = (0, .36, -.36, 0)[g % 4]; s.back(ca=pal[0], sp=(side, .15), amt=3.5)
        if g % 4 in (0, 3):                                              # centred: the name behind, molten on every kick
            s.word('LOGO', 0, .12, .46*(1+.03*k), bright=.9+.35*k, melt=.10*k, bev=.035); z = 1.40*lp(1.18, 1, e)+.07*q; s.her(P, .02, .15, z, shadow=.6); s.gher(P, 0, .16, z, ra=pal[1], sweep=lp(-1.1, 1.3, q)); s.floor(-.36, refl=.0+.75, tint=(1., .62, .48), base=(.01, .002, .003), amp=.05+.05*k)
        elif g % 4 == 1:                                                 # off centre, tall and close, the name standing on edge
            s.word('LOGO', -.50, 0, .27*(1+.03*k), rot=math.pi/2, bright=1.+.3*k, melt=.08*k, bev=.022); s.word('LOGO', -.17, lp(-.2, .15, q), .10, rot=math.pi/2, bright=.45, bev=.008); z = 1.9*lp(1.15, 1, e)+.08*q; s.gher(P, side, .13, z, ra=pal[1], la=(-1, .4), lb=(1, .2), sweep=lp(-1.1, 1.3, q))
        else:                                                            # three of her, cut by bars of gold
            for i in range(3):
                x0, x1 = -.889+i*.5927, -.889+(i+1)*.5927; e2 = back((T-.07*i)/.34); s.gher((P, 'p11', 'p02') [i] if g < 4 else (P, 'p00', 'p09')[i], (x0+x1)/2, .10-(1-e2)*.9*(-1)**i, 1.45+.05*q, ra=pal[1], cut=(x0+.006, -9, x1-.006, 9), fill=(.6, .4, .4), sweep=lp(-1.1, 1.3, q))
            s.word('LOGO', 0, -.27, .22*(1+.03*k), bright=1.05+.3*k, melt=.10*k, bev=.018)
        if g: s.liq(pour=(-9 if T < 0 else lp(-.35, -1.3, T/.30), lp(1.1, -.66, eo(T, 9)), .34, 30.+g), zoom=.9, off=(0, T*2)) if T < .42 else None
        return s.end(flash=.45*math.exp(-T/.12) if g == 0 else 0., fc=(1.6, .62, .34), vig=.9)
    if n < 26:                                                           # break: quiet, near, gold dust falling
        T = t-24*BAR; z = 2.25+.09*T; s.back(ca=(.22, .03, .035), sp=(.25, .1), amt=1.5); s.gher('p12', .20-.012*T, .06, z, key=(1.02, .84, .74), fill=(.20, .09, .11), ky=1.6, la=(-1, .5), lb=(1, .3), ra=(1.6, .8, .42), sweep=lp(-1.3, 1.5, ss(.4, 3.4, T))); return s.end(vig=1.4, fade=1-ss(3.55, 3.75, T))
    if n < 30:                                                           # all of her, the name in front
        T = t-26*BAR; q = T/(4*BAR); g = int(n-26); s.back(ca=(.50, .10, .06), sp=(0, .2), amt=4.); zz = 1+.06*q
        for i, (P, x, h, y) in enumerate((('p10', -.70, 1.06, .16), ('p04', .70, 1.06, .16), ('p02', -.37, 1.16, .185), ('p09', .38, 1.18, .185), ('p12', 0, 1.36, .20))): e = back((T-.08*i)/.38); X = x*zz; s.her(P, X+.015, y-(1-e)*1.1, h*zz, shadow=.55); s.gher(P, X, y-(1-e)*1.1+.006*k, h*zz, la=(1 if x >= 0 else -1, .4), lb=(-1 if x >= 0 else 1, .3), fill=(.7, .5, .48), sweep=lp(-2, 2, (T/BAR/2) % 1))
        m = 1-ss(.1, .5, T); s.word('LOGO', 0, -.285, .275*(1+.03*k), melt=.6*m+.10*k, bright=1.1+.35*k, alpha=ss(.05, .2, T), bev=.024); return s.end(flash=.45*math.exp(-T/.12), fc=(1.6, .62, .34), vig=.9)
    q = n-30; T = t-30*BAR; s.back(amt=1.5); s.word('LOGO', 0, 0, .335*(1+.02*q), melt=.5*(1-ss(0, .25, q)), lt=T*1.6+2., bright=1.1); s.floor(-.30, tint=(1., .75, .62), refl=.5); s.spk(.7); return s.end(fade=1-ss(.68, .96, q), flash=.35*math.exp(-T/.12), fc=(1.6, .62, .34), vig=1.)
if __name__ == '__main__': main(S, film)
