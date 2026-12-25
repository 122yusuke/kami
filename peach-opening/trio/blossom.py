"""BLOSSOM: a storm of peach petals keeps turning into her and her name, 144 BPM. python3 blossom.py <assets> <out>"""
from kit import *
B, BAR = 60/144, 240/144; NP = 300000; AIR = 5000
V = '''#version 330
in vec4 a0,a1,b0,b1,sd;uniform mat4 VP;uniform vec3 eye,wind;uniform float tm,p,H,kk,spread,dur,drift,px;out vec3 col;out vec2 rs;out float fs,al;
vec3 curl(vec3 q){return vec3(sin(q.y*2.1+q.z*1.3+tm*.7)+sin(q.z*3.7-tm),sin(q.z*1.9+q.x*2.3+tm*.6)+sin(q.x*4.1+tm*.9),sin(q.x*1.7+q.y*2.9-tm*.8));}
void main(){float d=mix(b1.a,sd.x,.45)*spread;float e=clamp((p-d)/dur,0.,1.);float m=e*e*(3.-2.*e);float w=sin(3.14159*m);
 vec3 q=mix(a0.xyz,b0.xyz,m);q+=wind*w*(.35+.9*sd.y)+curl(q*1.6+sd.xyz*2.)*w*.20;
 q+=vec3(sin(tm*1.9+sd.x*40.),cos(tm*1.6+sd.y*40.),sin(tm*1.3+sd.z*40.))*min(mix(a0.w,b0.w,m)*.22,.0028);                          // every petal trembles
 vec3 o=normalize(q+vec3(1e-4));q+=o*kk*(.008+.055*pow(sd.z,5.))+vec3(0,0,-kk*.25*pow(sd.w,6.));
 float f=drift*sd.w;q+=vec3(f*f*(1.2*sd.x+.3)+sin(tm*2.+sd.y*9.)*.05*f,-f*f*1.1+.25*f*sd.z,0.);
 vec4 c=VP*vec4(q,1);gl_Position=c;float s=mix(a0.w,b0.w,m)*(1.+1.6*w*sd.z);gl_PointSize=clamp(s*H*1.25/c.w,1.,H*.12);
 rs=vec2(sd.x*6.283+tm*(sd.y-.5)*(1.+7.*w),mix(.62+.38*sd.z,abs(cos(tm*5.*sd.y+sd.x*6.)),min(w*1.3+min(f,1.),1.)*.8));col=mix(a1.rgb,b1.rgb,m)*(.90+.2*sd.y)*(1.+.25*kk);fs=gl_PointSize;al=1.;}'''
F = '''#version 330
in vec3 col;in vec2 rs;in float fs,al;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float c=cos(rs.x),s=sin(rs.x);p=mat2(c,s,-s,c)*p;p.x/=max(rs.y,.25);float y=p.y*.5+.5;
 float w=.92*pow(max(y,0.),.62)*sqrt(max(1.-y*y*.93,0.))*1.25;w-=smoothstep(.80,1.,y)*max(0.,.26-abs(p.x))*1.7;float d=w-abs(p.x);float a=fs<4.?1.-smoothstep(.75,1.05,length(gl_PointCoord*2.-1.)):smoothstep(-1.5/fs,2.5/fs,d);if(a<.02||y<0.)discard;
 vec3 k=col*(fs<4.?1.:mix(.72,1.12,y)+.10*(1.-smoothstep(0.,.12,abs(p.x))));o=vec4(k,a*al);}'''
BG = '''#version 330
uniform vec2 res,mp;uniform vec3 c0,c1;uniform float moon,tm;out vec4 o;float H(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float N(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(H(i),H(i+vec2(1,0)),f.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),f.x),f.y);}
void main(){vec2 s=(gl_FragCoord.xy-.5*res)/res.y;vec3 c=mix(c0,c1,smoothstep(-.6,.6,-s.y+.25*N(s*2.+tm*.05)));float d=length(s-mp);float n=N(s*7.+3.)*.6+N(s*17.)*.4;c+=moon*(vec3(1.,.86,.78)*(.80+.25*n)*smoothstep(.262,.258,d)*.85+vec3(.6,.25,.35)*.28*exp(-max(d-.26,0.)*4.5));o=vec4(c+(H(gl_FragCoord.xy+fract(tm)*77.)-.5)*.014,1);}'''
TX = '''#version 330
uniform vec2 res,c,hs;uniform vec3 col;uniform float alpha;uniform sampler2D tx;out vec4 o;void main(){vec2 s=(gl_FragCoord.xy-.5*res)/res.y;vec2 u=(s-c)/hs*vec2(.5,-.5)+.5;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)discard;o=vec4(col,texture(tx,u).r*alpha);}'''
PO = '''#version 330
uniform sampler2D a;uniform vec2 res;uniform float fade,flash;out vec4 o;void main(){vec2 u=gl_FragCoord.xy/res;vec3 c=texture(a,u).rgb,b=vec3(0);for(int i=2;i<7;i++){vec3 q=textureLod(a,u,float(i)).rgb;b+=q*q;}c+=b*.085*vec3(1.,.8,.95);c*=1.-.30*dot(u-.5,u-.5)*2.;c=mix(c,vec3(1.,.72,.78),flash);o=vec4(c*fade,1);}'''
R = np.random.default_rng(5)
def look(e, t, roll=0.):
    f = np.array(t, 'f8')-e; f /= np.linalg.norm(f); r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r); c, s = math.cos(roll), math.sin(roll); R = np.stack([c*r+s*u, -s*r+c*u, f]); m = np.eye(4); m[:3, :3] = R; m[:3, 3] = -R@np.array(e); return m
def pal(l):                                                               # luminance -> petal colours
    K = np.array([(.20, .05, .16), (.62, .10, .28), (.95, .36, .48), (1., .68, .68), (1., .92, .88)]); x = np.clip(l, 0, .999)*4; i = x.astype(int); f = (x-i)[:, None]; return K[i]*(1-f)+K[np.minimum(i+1, 4)]*f
class S(Base):
    def __init__(s, *a):
        super().__init__(*a); c = s.c; c.enable(moderngl.PROGRAM_POINT_SIZE); P = lambda v, f: c.program(vertex_shader=v, fragment_shader=f); s.p, s.bg, s.tp, s.po = P(V, F), P(VS, BG), P(VS, TX), P(VS, PO); s.seed = c.buffer(R.random((NP, 4)).astype('f4').tobytes()); s.sets = {}; s.hd = c.texture((s.W, s.H), 4, dtype='f2'); s.f1 = c.framebuffer([s.hd]); s.out = c.simple_framebuffer((s.W, s.H), 3); s.bv, s.tv, s.pv = (c.vertex_array(p, []) for p in (s.bg, s.tp, s.po))
        s.big = np.zeros((60, 4), 'f4')
    # a set: n petals as (x y z size | r g b order)
    def photo(s, n, name, x, y, h, mixp=.38, sz=1.12, flip=False, zsc=.035, ymin=-.56):
        im = s.img(name); a = np.asarray(im).astype('f4')/255; H, W = a.shape[:2]; u, v = FACE[name]; al = a[..., 3]; l = a[..., :3]@np.array([.3, .55, .15], 'f4'); yy, xx = np.mgrid[0:H, 0:W]; Y = y-(yy/H-v)*h; X = x+(xx/W-u)*h*W/H*(-1 if flip else 1)
        r = np.hypot((xx-u*W)/H, (yy-v*H)/H); face = np.exp(-(r/.11)**2); w = al*(al > .5)*((.10+l**.8)*(1-face)+.75*face)*(1+18.*face)*np.clip((Y-ymin)/.10 if ymin > -.5 else 1., 0, 1)**1.5*(Y < .56)*(np.abs(X) < 1.0); q = np.cumsum(w.ravel()); i = np.searchsorted(q, R.random(n)*q[-1]); yi, xi = np.unravel_index(np.minimum(i, w.size-1), w.shape); c = a[yi, xi, :3]; L = l[yi, xi]; k = pal(np.clip(L*1.10, 0, 1)); f = face[yi, xi][:, None]; m = mixp*(1-.6*f); col = (c*(1-m)+k*m)**1.35*.96
        area = (w > 0).sum()*(h/H)**2; s0 = 2.7*math.sqrt(area/n)*sz; P = np.stack([X[yi, xi], Y[yi, xi], -zsc*f[:, 0]], 1); P[:, :2] *= 1+P[:, 2:]/1.25; P[:, :2] += R.normal(size=(n, 2))*s0*.07*(1-.85*f); return np.concatenate([P, (1.55*s0/np.sqrt(1+13*f))*(.75+.5*R.random((n, 1))), col*1.04, np.clip((P[:, :1]+.9)/1.8, 0, 1)], 1)
    def mask(s, n, im, x, y, h, c0=(1., .94, .92), c1=(1., .50, .60), sz=1., depth=.05):
        a = np.asarray(im).astype('f4')/255; H, W = a.shape; q = np.cumsum((a > .5).ravel()); i = np.searchsorted(q, R.random(n)*q[-1]+.5); yi, xi = np.unravel_index(np.minimum(i, a.size-1), a.shape); g = R.random((n, 1))*.55+.45*(yi/H)[:, None]; s0 = 2.3*math.sqrt(q[-1]*(h/H)**2/n)*sz; P = np.stack([x+(xi/W-.5)*h*W/H, y-(yi/H-.5)*h, (R.random(n)-.5)*depth], 1); return np.concatenate([P, s0*(.7+.6*R.random((n, 1))), np.array(c0)*(1-g)+np.array(c1)*g, np.clip((P[:, :1]+.9)/1.8, 0, 1)], 1)
    def air(s, n, size=.012):                                             # petals loose in the air
        P = (R.random((n, 3))-.5)*(2.6, 1.7, 1.6); return np.concatenate([P, size*(.6+.9*R.random((n, 1))), pal(.35+.6*R.random(n)), R.random((n, 1))], 1)
    def tree(s, n):
        seg = []
        def grow(p, d, L, w, o, k):
            for _ in range(5): q = p+d*L/5; seg.append((p, q, w, o)); p = q; d = d+R.normal(size=3)*(.13, .13, .16); d[1] += .035; d /= np.linalg.norm(d); o += L*.62; w *= .95
            if k:
                for j in range(3 if k > 3 else 2+(R.random() < .35)): e = d+R.normal(size=3)*(.62, .42, .5); e /= np.linalg.norm(e); grow(p, e, L*(.70+.18*R.random()), w*.62, o, k-1)
            else: tips.append((p, o))
        tips = []; grow(np.array([-.62, -.72, 0]), np.array([.42, .9, 0])/1., .34, .040, 0., 6); A = np.array([x[0] for x in seg]); Bq = np.array([x[1] for x in seg]); w = np.array([x[2] for x in seg]); o = np.array([x[3] for x in seg]); n1 = int(n*.30); pr = np.linalg.norm(Bq-A, axis=1)*(w+.004); i = R.choice(len(seg), n1, p=pr/pr.sum()); f = R.random((n1, 1)); P = A[i]*(1-f)+Bq[i]*f+R.normal(size=(n1, 3))*w[i][:, None]*.38; om = max(o)*1.0; wood = np.concatenate([P, np.clip(w[i][:, None]*.35, .004, .012), np.array((.30, .13, .17))*(.7+.9*R.random((n1, 1))), (o[i]/om*.42)[:, None]], 1)
        n2 = n-n1; T = np.array([x[0] for x in tips]); to = np.array([x[1] for x in tips]); lo = np.flatnonzero(w < .012); T = np.concatenate([T, Bq[lo]]); to = np.concatenate([to, o[lo]]); j = R.integers(0, len(T), n2); P = T[j]+R.normal(size=(n2, 3))*.022; return np.concatenate([wood, np.concatenate([P, .0115*(.6+.8*R.random((n2, 1))), pal(.45+.55*R.random(n2)), np.clip(.45+.50*to[j]/om+.05*R.random(n2), 0, 1)[:, None]], 1)])
    def flow(s, n, k):                                                    # long ribbons of wind
        a = R.random(n); r = R.integers(0, 7, n); P = np.stack([(a-.5)*3.0, .34*np.sin(a*7+r*.9+k*2)+(r-3)*.10+R.normal(size=n)*.018, .5*np.cos(a*5+r+k)], 1); return np.concatenate([P, .012*(.6+.9*R.random((n, 1))), pal(np.clip(.25+.11*r+.2*R.random(n), 0, 1)), a[:, None]], 1)
    def flower(s, n, x, y, r0):                                           # one five-petalled peach blossom, drawn by thousands
        a = R.random(n)*TAU; q = np.sqrt(R.random(n)); f = (np.abs(np.cos(a*2.5))**.45)*(1-.10*np.exp(-(np.mod(a*2.5+math.pi/2, math.pi)-math.pi/2)**2*30)); d = q*f*r0; P = np.stack([x+d*np.sin(a), y+d*np.cos(a), .10*q*q], 1); c = pal(np.clip(.38+.62*q-.10*R.random(n), 0, 1)); m = int(n*.09); b = R.integers(0, 22, m); e = R.random(m); P[:m] = np.stack([x+r0*.42*e*np.sin(b/22*TAU), y+r0*.42*e*np.cos(b/22*TAU), -.1*e], 1); c[:m] = np.where((e > .70)[:, None], (1., .80, .30), (.95, .30, .45)); return np.concatenate([P, r0*.030*(.7+.6*R.random((n, 1))), c, q[:, None]], 1)
    def get(s, k):
        if k not in s.sets:
            global R; R = np.random.default_rng(100+sum(map(ord, 'tree' if k == 'off' else str(k)))); o = k == 'off'; a = BUILD['tree' if o else k](s) if o or k in BUILD else s.word(k); a = a[R.permutation(NP)]; a[:, 3] *= not o; s.sets[k] = s.c.buffer(np.ascontiguousarray(a, 'f4').tobytes()); 
        return s.sets[k]
    def word(s, w): im = s.textim(w); h = min(1.62*im.height/im.width, .42); return np.concatenate([s.mask(NP-AIR, im, 0, .0, h, *(((1., .93, .9), (1., .55, .62)) if w != 'JAPAN' else ((1., .35, .42), (.95, .06, .2)))), s.air(AIR, .010)])
    @lru_cache(64)
    def va(s, a, b): return s.c.vertex_array(s.p, [(s.get(a), '4f 4f', 'a0', 'a1'), (s.get(b), '4f 4f', 'b0', 'b1'), (s.seed, '4f', 'sd')])
    @lru_cache(None)
    def cap(s, w): im = s.textim(w, 'ArchivoExpSemi', 12); return s.tex(np.asarray(im)), im.width/im.height
def cred(i):
    ph, big, _, _ = CRED[i]; sd = (1, -1, 1)[i]
    def f(s):
        n = 38000; L = []; H = .34 if len(big) == 1 else .30
        for j, w in enumerate(big): im = s.textim(w); ww = H*im.width/im.height; L.append(s.mask(n, im, -sd*(.77-ww/2), .13 if len(big) == 1 else .28-.27*j, H, (1., .96, .94), (1., .62, .66)))
        L.append(s.photo(NP-AIR-n*len(big), ph, sd*.55, .06, 1.75)); return np.concatenate(L+[s.air(NP-sum(map(len, L)), .010)])
    return f
def port(n, x, y, h, k=NP-AIR, **q): return lambda s: np.concatenate([s.photo(k, n, x, y, h, **q), s.air(NP-k, .011)])
def logo(h, y=0., k=NP-AIR, **q): return lambda s: np.concatenate([s.mask(k, s.logoim(), 0, y, h, **q), s.air(NP-k, .011)])
def five(s):
    P = [s.photo(42000, 'p10', -.68, .17, 1.2, ymin=-.19), s.photo(42000, 'p02', .68, .17, 1.2, ymin=-.19), s.photo(46000, 'p00', -.35, .16, 1.35, ymin=-.19), s.photo(46000, 'p09', .35, .16, 1.35, ymin=-.19), s.photo(66000, 'p12', 0, .15, 1.6, zsc=.05, ymin=-.19)]
    return np.concatenate(P+[s.mask(NP-3000-242000, s.logoim(), 0, -.345, .25, (1., .98, .96), (1., .72, .74), depth=.02), s.air(3000)])
def ball(s):                                                              # everything gathers into one small peach
    T = np.linspace(0, TAU, 200); r = 270*(1-.16*np.exp(-((T-math.pi/2)/.24)**2)+.13*np.exp(-((T-1.5*math.pi)/.28)**2)); im = Image.new('L', (700, 700)); d = ImageDraw.Draw(im); d.polygon([(350+q*math.cos(a), 400-q*math.sin(a)*.95) for q, a in zip(r, T)], fill=255); d.line([(350-60*math.sin(v*2.6), 130+v*400) for v in np.linspace(0, 1, 60)], fill=0, width=16)
    lf = Image.new('L', (700, 700)); ImageDraw.Draw(lf).polygon([(350+300*x, 350-(105 if j == 0 else -105)*(1-x*x)) for j in (0, 1) for x in (np.linspace(-1, 1, 40) if j == 0 else np.linspace(1, -1, 40))], fill=255); lf = lf.rotate(32)
    return np.concatenate([s.mask(NP-30000, im, 0, -.03, .52, (1., .80, .66), (1., .32, .40), depth=.02), s.mask(30000, lf, .085, .20, .22, (.55, .85, .45), (.16, .50, .30), depth=.02)])
def close(n, x): return lambda s: np.concatenate([s.photo(NP-AIR, n, x, -.02, 2.7, mixp=.30), s.air(AIR, .012)])
BUILD = dict(tree=lambda s: s.tree(NP), her=port('p12', .0, .06, 2.0), logo=logo(.345), c0=cred(0), c1=cred(1), c2=cred(2), flow=lambda s: s.flow(NP, 0), ball=ball, big=logo(.335, c0=(1., 1., .98), c1=(1., .66, .70)), d1=port('p12', .22, .05, 2.1), d2=port('p09', -.22, .05, 2.1), d3=port('p02', .22, .05, 2.0), d4=port('p00', -.2, .06, 2.0), d5=port('p10', .2, .06, 1.9), flower=lambda s: np.concatenate([s.flower(NP-AIR, 0, 0, .44), s.air(AIR)]), q1=close('p12', .22), q2=close('p09', -.22), five=five, end=logo(.33), red=logo(.335, c0=(1., .45, .50), c1=(.92, .05, .20)))
#      bar   set       seconds  wind
TL = [(0, 'off', .1, (0, 0, 0)), (.02, 'tree', 6.2, (0, 0, 0)), (4, 'her', 1.5, (.8, .35, -.3)), (6, 'logo', 1.2, (-.8, .25, -.4)), (8, 'c0', .8, (.7, .2, -.3)), (8+4/3, 'c1', .8, (-.7, .2, -.3)), (8+8/3, 'c2', .8, (.7, -.2, -.3))]
TL += [(12+j*.25, PLACES[j], .22, ((.35, -.35)[j % 2], .12, -.15)) for j in range(11)]
TL += [(15, 'flow', 1.4, (.9, 0, -.3)), (16.5, 'ball', 1.9, (0, .3, .2)), (18, 'big', .42, (0, 0, -.5)), (20, 'd1', .6, (.8, .2, -.4)), (21, 'd2', .6, (-.8, .2, -.4)), (22, 'red', .5, (0, .5, -.4)), (23, 'd3', .6, (.8, -.2, -.4)), (24, 'd4', .6, (-.8, .2, -.4)), (25, 'd5', .6, (.8, .3, -.4)), (26, 'big', .6, (0, -.5, -.3)), (27, 'flower', 1.5, (.3, .5, -.2)), (28, 'q1', 1.7, (.7, .3, -.2)), (29.6, 'q2', 1.5, (-.7, .3, -.2)), (30.5, 'ball', .75, (0, .2, .1)), (31, 'five', .5, (0, .1, -.6)), (34, 'end', .7, (0, .4, -.4))]
def mixc(a, b, x): return tuple(lp(p, q, x) for p, q in zip(a, b))
def film(s, t):
    n = t/BAR; i = max(j for j, x in enumerate(TL) if x[0] <= n+1e-6); b0, k, du, wd = TL[i]; T = t-b0*BAR; prev = TL[i-1][1] if i else k; on = 8 <= n < 17 or 18 <= n < 27 or 31 <= n < 34; h = t % B; kk = (math.exp(-h/.10) if on else 0.)*(.8 if n < 17 else 1.); nx = (TL[i+1][0] if i+1 < len(TL) else 36)*BAR; L = nx-b0*BAR; q = T/L; r = lambda j: rnd(i, j)-.5
    NIGHT, INDI, ROSE, TEAL = (.030, .030, .115), (.085, .045, .20), (.30, .035, .13), (.02, .10, .16)
    c0, c1 = (NIGHT, INDI) if n < 18 else (mixc(NIGHT, ROSE, .75), ROSE) if n < 27 else (NIGHT, TEAL) if n < 31 else ((.24, .05, .17), (.55, .20, .22)); s.f1.use(); s.c.disable(moderngl.BLEND); mo = 1-ss(3.6, 4.6, n) if n < 5 else 0.
    setu(s.bg, res=(s.W, s.H), mp=(.40, .13) if n < 5 else (-.52, .20) if n < 29.6 else (.52, .20), c0=c0, c1=c1, moon=mo*(1. if n < 5 else .55), tm=t); s.bv.render(moderngl.TRIANGLES, vertices=3); s.c.enable(moderngl.BLEND)
    D = 1.25; a = r(1)*.50*(q-.5)*(1.3 if not 12 <= n < 15 else .6); dz = lp(1.02, .93, q); e = [D*math.sin(a)*dz, r(2)*.20*(q-.5), -D*math.cos(a)*dz]; tg = (0, 0, 0); ro = r(3)*.05*(q-.5)
    if n < 4: e = [lp(-.30, .06, ss(0, 4, n)), lp(-.30, .02, ss(0, 3.6, n)), -lp(.72, 1.28, ss(.2, 3.6, n))]; tg = (lp(-.42, 0, ss(0, 3.4, n)), lp(-.34, 0, ss(0, 3.4, n)), 0); ro = 0
    f = 2*1.25; VP = np.array([[f/s.asp, 0, 0, 0], [0, f, 0, 0], [0, 0, 1.002, -.1], [0, 0, 1, 0]])@look(np.array(e), tg, ro); VP[0] += VP[3]*s.jit[0]*2/s.W; VP[1] += VP[3]*s.jit[1]*2/s.H
    tree = k == 'tree'; setu(s.p, VP=tuple(VP.T.ravel()), wind=wd, tm=t, p=T, H=float(s.H), kk=kk, spread=du*(.80 if tree else .45), dur=du*(.20 if tree else .55), drift=max(0., (n-35.0)*BAR*1.15) if n > 35.0 else 0.); s.va(prev, k).render(moderngl.POINTS, vertices=NP)
    if 8 <= n < 12:
        _, _, l1, l2 = CRED[i-4]; sd = (1, -1, 1)[i-4]; one = i-4 == 0
        for j, (w, hh) in enumerate(((l1, .058), (l2, .044))): tx, ar = s.cap(w); tx.use(0); setu(s.tp, res=(s.W, s.H), tx=0, c=(-sd*(.77-hh*ar/2), (-.14 if one else -.20)-.068*j), hs=(hh*ar/2, hh/2), col=(1., .93, .90) if j == 0 else (1., .62, .66), alpha=ss(.45+.12*j, .75+.12*j, T)); s.tv.render(moderngl.TRIANGLES, vertices=3)
    s.hd.build_mipmaps(); s.hd.use(0); s.out.use(); s.c.disable(moderngl.BLEND); fl = .55*math.exp(-T/.10) if k in ('big', 'five') and n < 34 and b0 != 26 else 0.; setu(s.po, a=0, res=(s.W, s.H), fade=ss(0, .5, t)*(1-ss(59.3, 59.9, t)), flash=fl); s.pv.render(moderngl.TRIANGLES, vertices=3); return np.frombuffer(s.out.read(components=3, alignment=1), 'u1').reshape(s.H, s.W, 3)[::-1]
def run(s, t):
    a = np.zeros((s.H, s.W, 3), 'u2')
    for i, j in enumerate(((-.25, -.25), (.25, .25))): s.jit = j; a += film(s, min(max(t+(i-.4)*.006, math.floor(t/B+1e-6)*B), 59.999))
    return (a//2).astype('u1')
if __name__ == '__main__': main(S, run)
