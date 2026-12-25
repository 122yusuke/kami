"""NEON: in a dark room, bent glass draws a peach, then her; its light finds the real her. 132 BPM, 33 bars. python3 neon.py <assets> <out>"""
from glam import *
B, BAR = 60/132, 240/132
# glass tubes: a distance field, drawn as white-hot core, coloured glass and glow
TUBE = GL+'''uniform sampler2D tx;uniform vec2 c,sz;uniform float h,rt,w,on,iso,dir,flip,spread,cut;uniform vec3 col,col2;void main(){vec2 s=scr();vec2 q=rot(rt)*(s-c)/h;q.x*=flip;vec2 u=vec2(q.x,-q.y)/sz+.5;float edge=min(min(u.x,1.-u.x),min(u.y,1.-u.y));if(edge<0.||s.y<cut)discard;
 float d=abs(texture(tx,u).r-iso)*h;float a=dir>0.5?fract(atan(q.x,q.y)/TAU+.5):clamp(q.x/sz.x+.5+.12*q.y,0.,1.);float tip=on*1.06;float m=smoothstep(tip,tip-.02,a);float hot=exp(-abs(a-tip)*40.)*step(on,.999);
 vec3 k=mix(col,col2,clamp(q.y+.5,0.,1.));float core=smoothstep(w,w*.35,d);float glass=smoothstep(w*2.4,w*1.2,d);float g=.0016/(d*d*spread+.0016)*.30+.012/(d+.03)*.18;g*=smoothstep(0.,.03,edge)*smoothstep(.70*h,.22*h,d);float ms=smoothstep(tip+.03,tip-.10,a);
 if(dir>.5)ms=on*on;vec3 r=k*g*ms+k*glass*.55*m+(k*1.2+vec3(1.4))*core*m+vec3(2.)*core*hot;float off=(1.-m)*glass*.05;o=vec4(r+vec3(off),clamp(core*.8*m,0.,1.));}'''
ROOM = GL+'''uniform vec3 la,lb;uniform vec2 pa,pb;uniform float hy,haze;void main(){vec2 s=scr();float w=N(s*vec2(9.,7.))*.5+N(s*vec2(31.,23.))*.3+N(s*90.)*.2;vec2 br=abs(fract(vec2(s.x*5.5+step(.5,fract(s.y*8.))*.5,s.y*16.))-.5);float mort=smoothstep(.40,.48,max(br.x*1.02,br.y));float al=.055+.05*w-.045*mort;
 float A=1./(1.+9.*dot(s-pa,s-pa)),C=1./(1.+9.*dot(s-pb,s-pb));vec3 c=(la*A*A+lb*C*C)*al;float f=N(s*1.7+vec2(tm*.12,0))*.6+N(s*3.9-vec2(tm*.10,tm*.05))*.4;c+=(la*A+lb*C)*haze*f*.022;o=vec4(c,1);}'''
# an avenue of upright tubes on both sides, mirrored in the wet floor; no rings
HALL = GL+'''uniform vec2 eye;uniform float z0,ro,kk,wd;uniform vec3 c0,c1,c2;void main(){vec2 s=rot(ro)*scr();vec3 c=vec3(0);for(int i=0;i<16;i++){float id=ceil(z0)+float(i);float z=id-z0+.03;float sc=1.05/z;int m=int(mod(id,3.));vec3 k=m==0?c0:m==1?c1:c2;float fo=exp(-z*.13)*smoothstep(.02,.35,z)*(1.+.6*kk*step(mod(id+floor(tm*2.2),2.),.5));
 for(int j=0;j<2;j++){float sd=float(j)*2.-1.;vec2 a=vec2(sd*wd,-.42)*sc-eye*(sc-.2),t=vec2(sd*(wd+.16),.95)*sc-eye*(sc-.2);vec2 v=t-a;float h=clamp(dot(s-a,v)/dot(v,v),0.,1.);float d=length(s-a-v*h),w=.0085*sc;
 c+=((k+vec3(1.3))*smoothstep(w,w*.35,d)+k*smoothstep(w*2.3,w*1.2,d)*.5+k*.0011*sc/(d*d+.0011*sc)*.33)*fo;
 vec2 r=vec2(sd*(wd-.10),-1.7)*sc-eye*(sc-.2);v=r-a;h=clamp(dot(s-a,v)/dot(v,v),0.,1.);d=length(s-a-v*h)*(1.+.0*h)+ .006*N(vec2(s.y*60.,tm*3.))*sc;c+=(k*.55*smoothstep(w*3.5,0.,d)+k*.0011*sc/(d*d+.0011*sc)*.10)*fo*(1.-h)*(1.-h);}}o=vec4(c,0);}'''
PK, OR, UV, AQ, WH = (1., .10, .30), (1., .33, .06), (.32, .10, 1.), (.05, .75, .80), (1., .72, .55)
mul = lambda c, k: tuple(x*k for x in c)
class S(Glam):
    def __init__(s, *a): super().__init__(*a, tube=TUBE, room=ROOM, hall=HALL)
    @lru_cache(None)
    def pf(s, k):                                                         # fields: the peach, its cleft and leaf; letters; her outline and her drawing
        if k in ('peach', 'leaf'):
            Q = 500; im = Image.new('L', (Q, Q)); d = ImageDraw.Draw(im); T = np.linspace(0, TAU, 300)
            if k == 'peach': r = 205*(1-.17*np.exp(-((T-math.pi/2)/.26)**2)+.13*np.exp(-((T-1.5*math.pi)/.28)**2)); d.polygon([(250+q*math.cos(a), 262-q*math.sin(a)*.96) for q, a in zip(r, T)], fill=255); return s.tex(s.field(np.asarray(im)/255., Q, .5)), (2., 2.)
            c = Image.new('L', (Q, Q)); d = ImageDraw.Draw(c); d.line([(250-46*math.sin(v*2.5), 108+v*250) for v in np.linspace(0, 1, 80)], fill=255, width=3); P = [(1, 1)]; L = [(x, .34*(1-x*x)*z) for z in (1, -1) for x in np.linspace(-1, 1, 50)*z]; A = -.55; L = [(332+82*(x*math.cos(A)-y*math.sin(A)), 58+82*(x*math.sin(A)+y*math.cos(A))) for x, y in L]; d.line(L+L[:1], fill=255, width=3); a = np.pad(np.asarray(c)/255., int(.5*Q)); return s.tex((-distance_transform_edt(a < .5)/Q).astype('f4')), (2., 2.)
        if k.startswith('draw'):                                           # lines found in the photograph
            im = s.img(k[4:], 1500); a = np.asarray(im).astype('f4')/255; al = a[..., 3]; g = (a[..., :3]@np.array([.45, .45, .1], 'f4'))*al+(1-al)*.5; q = gaussian_filter(g, 2.6)-.985*gaussian_filter(g, 5.2); ink = (q < -.004+.0) & (gaussian_filter(al, 5) > .97); ink = gaussian_filter(ink.astype('f4'), 1.6) > .5; ol = (al > .5) & (gaussian_filter((al > .5).astype('f4'), 1.2) < .97)
            from scipy.ndimage import label, find_objects
            lb, m = label(ink, np.ones((3, 3))); sz = np.bincount(lb.ravel()); sz[0] = 0; ink = (sz > 160)[lb]; ink[int(.46*1500):] = False
            from scipy.ndimage import binary_erosion
            d = -distance_transform_edt(~(ink | ol)); d = d.astype('f4')/1500; return s.tex(d), (im.width/im.height, 1.)
        t, a = s.sd(k); return t, (a+1.6, 2.6)
    def tube(s, k, x, y, h, col, col2=None, on=1., w=.0042, iso=0., rt=0., flip=1., dir=1., spread=1., amp=1., cut=-9.): t, z = s.pf(k); t.use(0); s.go('tube', tx=0, c=(x, y), sz=z, h=h, rt=rt, w=w, on=on, iso=iso, dir=dir, flip=flip, col=mul(col, amp), col2=mul(col2 or col, amp), spread=spread, cut=cut)
    def peach(s, x, y, h, on=1., amp=1., rt=0., c=PK, l=AQ, w=.0055): s.tube('peach', x, y, h, c, OR if c == PK else c, on=on, amp=amp, rt=rt, w=w); s.tube('leaf', x, y, h, l, on=ss(.55, 1, on), amp=amp, rt=rt, w=w*.85, dir=0.)
    def outline(s, n, x, y, h, col, iso=0., amp=1., w=.004, on=1.):       # the shape of the photograph as one bent tube
        _, f, asp = s.ph(n); f.use(0); u, v = FACE[n]; s.go('tube', tx=0, c=(x+(.5-u)*asp*h, y+(v-.5)*h), sz=(asp+.5, 1.5), h=h, rt=0., w=w, on=on, iso=iso, dir=1., flip=1., col=mul(col, amp), col2=mul(col, amp), spread=1., cut=-9.)
    def drawn(s, n, x, y, h, col, col2=None, on=1., amp=1., w=.0022): t, z = s.pf('draw'+n); u, v = FACE[n]; t.use(0); s.go('tube', tx=0, c=(x+(.5-u)*z[0]*h, y+(v-.5)*h), sz=z, h=h, rt=0., w=w, on=on, iso=0., dir=1., flip=1., col=mul(col, amp), col2=mul(col2 or col, amp), spread=5., cut=-9.)
    def room(s, la, lb=(0, 0, 0), pa=(0, .1), pb=(0, .1), hz=1.): s.go('room', la=la, lb=lb, pa=pa, pb=pb, hy=-.3, haze=hz)
    def hall(s, z0, eye=(0, 0), ro=0., kk=0., cs=(PK, OR, UV), wd=1.0): s.go('hall', add=True, z0=z0, eye=eye, ro=ro, kk=kk, c0=cs[0], c1=cs[1], c2=cs[2], wd=wd)
    def nher(s, n, x, y, h, A, C, e=1., **k):
        w = .42 if n == 'p10' else 1.                                     # white clothes need far less light
        s.her(n, x, y, h, **{**dict(la=(1, .25), lb=(-1, .25), ra=mul(A, 2.6*e*w), rb=mul(C, 2.6*e*w), key=tuple(.55*e*(a*.45+.62) for a in A), fill=tuple(.42*e*(a*.7+.34) for a in C), expo=.62 if n == 'p10' else 1.3), **k})
SETS = ((PK, OR), (UV, PK), (AQ, UV), (OR, PK))
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 15 or 16 <= n < 24 or 28 <= n < 32; k = math.exp(-v/.14) if on else 0.; r = lambda i, j=0: rnd(i, j)-.5; hum = .93+.07*math.sin(t*47)
    s.begin((.002, .001, .004))
    if n < 4:                                                            # one line of light bends itself into a peach
        q = ss(.25, 3.0, n); z = 1+.10*n/4; a = hum*(1+.5*ss(3., 3.2, n)*math.exp(-(n-3)*1.2)); s.room(mul(PK, 6*q*a), mul(OR, 3*q), (0, .1), (.1, -.1)); s.peach(0, .06, .74*z, on=q, amp=a); s.floor(-.33, tint=(1, .9, .95), refl=.75, base=(.003, .002, .006), amp=.07); return s.end(fade=ss(0, .5, t)*(1-ss(3.93, 4, n)), bloom=.9)
    if n < 8:                                                            # it draws her; on the second half the light finds her
        T = t-4*BAR; q = ss(0, 1.9, n-4); L = eo(t-6*BAR, 5) if n >= 6 else 0; z = 1.62+.07*T/BAR/2; s.room(mul(PK, 5*(q*.5+L)), mul(UV, 9*(.3*q+L)), (.35, .15), (-.4, .1)); s.outline('p12', 0, .10, z, UV, iso=-.05, amp=.8*L, w=.004)
        if L > 0: s.nher('p12', 0, .10, z, PK, UV, e=L*(1+.10*k), sweep=lp(-1.2, 1.4, ss(6.2, 7.8, n)))
        if L < .98: s.drawn('p12', 0, .10, z, PK, OR, on=q, amp=(1-L)*.85*hum)
        s.floor(-.41, tint=(.9, .9, 1), refl=.7, base=(.003, .002, .006)); return s.end(fade=ss(0, .15, T+.02), bloom=.8)
    if n < 12:                                                           # results, written in glass
        i = min(int((n-8)/(4/3)+1e-6), 2); T = t-(8+i*4/3)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; A, C = ((PK, OR), (AQ, UV), (OR, PK))[i]; z = 1.5+.05*T; L = eo(T, 9); s.room(mul(A, 6*L), mul(C, 5*L), (-sd*.4, .15), (sd*.45, .1)); s.outline(ph, sd*.45, .16, z, C, iso=-.03-.02*k, amp=.9*L); s.nher(ph, sd*.45, .16, z, A, C, e=L*(1+.10*k), la=(-sd, .3), lb=(sd, .3), sweep=lp(-1, 1.3, ss(.3, 2, T))); H = .29 if len(big) == 1 else .215
        for j, w in enumerate(big): a = s.sd(w)[1]; h = min(H, .92/a); s.tube(w, -sd*(.80-h*a/2), (.16 if len(big) == 1 else .28-.27*j), h, A, on=ss(.05+.15*j, .55+.15*j, T), amp=hum*(1+.25*k), w=.0045, dir=0.)
        y = -.08 if len(big) == 1 else -.17
        for j, (w, h, c) in enumerate(((l1, .052, (1.6, 1.35, 1.3)), (l2, .040, mul(A, 2.4)))): h = min(h, .93/s.tt(w)[1]); s.type(w, -sd*.80, y-.064*j, h, c, anchor=-sd, wipe=ss(.4+.12*j, .85+.12*j, T)*1.05)
        s.floor(-.40, tint=(.9, .9, 1), refl=.6, base=(.003, .002, .006)); return s.end(bloom=.8)
    if n < 15:                                                           # down the corridor of peaches, one lit place a beat
        T = t-12*BAR; m = (n-12)*4; j = min(int(m+1e-6), 10); q = t-(12*BAR+j*B); w = PLACES[j]; a = s.sd(w)[1]; h = min(1.42/a, .30)*(1+.10*q); A = (PK, OR, UV, AQ)[j % 4]; s.hall(m*1.25, (.05*math.sin(T), .03*math.cos(T*1.3)), .16*math.sin(T*.8), k); s.go('type', tx=0, c=(0, 0), hs=(0, 0), alpha=0.) if False else None
        s.tube(w, 0, .0, h, A, on=ss(-.02, .17, q)*1.0, amp=1.5*hum, w=.006, dir=0.); s.type(w, 0, 0, 1e-4, (0, 0, 0)) if False else None; return s.end(bloom=.9, ca=.004)
    if n < 16:                                                           # tunnel speeds up, and the power goes
        q = n-15; s.hall(15+q*q*q*18, (0, 0), q*q*.8, 0.); s.peach(0, .02, .14+.60*q*q, amp=1.4, rt=0); return s.end(fade=1-ss(.86, .93, q), bloom=.9+q, ca=.004+.02*q*q)
    if n < 24:                                                           # drop: her in the tunnel, light pushed outwards from her on every kick
        g = (b-16); T = u; q = T/BAR; P = ('p12', 'p02', 'p00', 'p09', 'p12', 'p04', 'p11', 'p05')[g]; A, C = SETS[g % 4]; e = back(T/.30); z = (1.42, 1.95, 1.42, 1.95)[g % 4]*lp(1.2, 1., e)+.08*q; x = (0, .30, 0, -.30)[g % 4]; y = (.17, .11, .17, .11)[g % 4]
        s.room(mul(A, 3.5), mul(C, 3.5), (.5, .2), (-.5, .2)); s.hall((n-16)*3.2+60, (x*.5, 0), .14*math.sin(n*1.3), k, (A, C, (UV, AQ, PK, UV)[g % 4]))
        for i in range(4): f = (v/B+i)/4; s.outline(P, x, y, z, (A, C)[(i+bt) % 2], iso=-.012-.20*f, amp=1.4*(1-f)**1.6, w=.0045*(1-.5*f))
        s.her(P, x, y, z, shadow=.0) if False else None; s.nher(P, x, y, z, A, C, e=1.05+.22*k, sweep=lp(-1.1, 1.3, q)); a = 4.585
        if g % 4 in (1, 3):
            for i in range(3): s.tube('LOGO', -x*1.35, .24-.24*i, .19, (A, C, A)[i], amp=(.55+.9*(((bt+i) % 3) == 0)*max(k, .4)), w=.0036, dir=0.)
        else: s.tube('LOGO', 0, -.29, .30*(1+.02*k), A, WH, amp=1.1+.5*k, on=ss(0, .3, T) if g == 0 else 1., w=.0055, dir=0.)
        return s.end(flash=.45*math.exp(-T/.12) if g == 0 else 0., fc=(1.3, .35, .45), bloom=.85+.3*k, ca=.002+.004*k)
    if n < 28:                                                           # break: one tube crosses the dark in front of her
        g = 0 if n < 26 else 1; T = t-(24+2*g)*BAR; p = T/(2*BAR); P = ('p12', 'p09')[g]; sd = 1-2*g; x = lp(-.75, .75, .5-.5*math.cos(p*math.pi))*sd; A, C = ((OR, UV), (PK, AQ))[g]; fx = sd*.10; z = 2.35+.06*T; s.room(mul(A, 3.), (0, 0, 0), (x, .0)); d = x-fx; near = math.exp(-(d/.55)**2); s.nher(P, fx, .05, z, A, C, e=.30+1.0*near, la=(math.copysign(1, d), .15), lb=(-math.copysign(1, d), .4), ra=mul(A, 2.8*near+.4), rb=mul(C, .9), key=tuple(.9*(.5*a+.55)*near+.05 for a in A), fill=tuple(.10*c+.03 for c in C), ky=1.5, sweep=d*.9)
        s.go('bar', add=True, x=x, rt=.12*math.sin(T*.9), col=mul(A, hum)); return s.end(bloom=.9, vig=1.2, fade=min(ss(0, .25, T+.03), 1-ss(1.93, 1.99, p)))
    if n < 32:                                                           # everyone, everything on
        T = t-28*BAR; q = T/(4*BAR); g = b-28; A, C = SETS[g % 4]; s.room(mul(A, 4), mul(C, 4), (.5, .2), (-.5, .2)); s.hall((n-28)*2.4+90, (0, .05), .10*math.sin(n), k, (A, C, UV)); zz = 1+.05*q
        for i, (P, x, h, y) in enumerate((('p11', -.70, 1.06, .16), ('p04', .70, 1.06, .16), ('p02', -.37, 1.16, .185), ('p09', .38, 1.18, .185), ('p12', 0, 1.36, .20))): e = back((T-.08*i)/.36); Y = y-(1-e)*1.1+.006*k; s.outline(P, x*zz, Y, h*zz, (C, A)[(i+bt) % 2], iso=-.010-.016*k, amp=1., w=.0036); s.nher(P, x*zz, Y, h*zz, A, C, e=1.05+.18*k, sweep=lp(-2, 2, (T/BAR/2) % 1))
        s.tube('LOGO', 0, -.285, .285*(1+.03*k), A, WH, on=ss(.1, .45, T), amp=1.2+.5*k, w=.0058, dir=0.); return s.end(flash=.45*math.exp(-T/.12), fc=(1.3, .35, .45), bloom=.85+.3*k)
    q = n-32; T = t-32*BAR; a = hum*(1-.0*q)*(1-ss(.70, .74, q)); s.room(mul(PK, 5*a), mul(OR, 3*a)); s.peach(0, .17, .42, amp=a); s.tube('LOGO', 0, -.19, .24, PK, WH, amp=a*1.1, w=.005, dir=0.); s.floor(-.36, tint=(1, .9, .95), refl=.7, base=(.003, .002, .006), amp=.07); return s.end(flash=.15*math.exp(-T/.12), fc=(1.3, .35, .45), fade=1-ss(.80, .97, q), bloom=.9)
BARS = GL+'''uniform float x,rt;uniform vec3 col;void main(){vec2 q=rot(rt)*(scr()-vec2(x,0));float d=abs(q.x);vec3 c=(col+vec3(1.3))*smoothstep(.0075,.003,d)+col*(smoothstep(.016,.009,d)*.6+.0010/(d*d+.0010)*.4+.02/(d+.05)*.35);o=vec4(c,0);}'''
_i = S.__init__
def init(s, *a): _i(s, *a); p = s.c.program(vertex_shader=VS, fragment_shader=BARS); s.P['bar'] = (p, s.c.vertex_array(p, []))
S.__init__ = init
if __name__ == '__main__': main(S, film)
