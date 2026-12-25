"""PAPER CUT: a hand-moved paper collage, twelve poses a second, 120 BPM. python3 paper.py <assets> <out>"""
from kit import *
import zlib
from scipy.ndimage import distance_transform_edt as edt
B, BAR = .5, 2.
CREAM, PINK, PEACH, BLUE, YEL, GRN, INK, WHITE = (.97, .92, .83), (1., .40, .52), (1., .66, .48), (.13, .27, .86), (1., .80, .16), (.05, .50, .38), (.10, .07, .13), (1., .985, .95)
FS = '''#version 330
uniform vec2 res,c,hs;uniform float rot,border,h,mode,dots,seed,flip,alpha,cut0,cut1,cuta;uniform vec3 col,edge;uniform vec2 sh;uniform sampler2D tx,sd;out vec4 o;
float H(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float V(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(H(i),H(i+vec2(1,0)),f.x),mix(H(i+vec2(0,1)),H(i+vec2(1,1)),f.x),f.y);}
float F(vec2 p){return V(p)*.5+V(p*2.1)*.27+V(p*4.3)*.15+V(p*9.1)*.08;}
vec3 paper(vec3 k,vec2 p){float f=F(p*vec2(38.,46.)+seed*17.)-.5,g=H(floor(p*res.y*.75)+seed)-.5,b=V(p*3.+seed*5.)-.5;return k*(1.+.13*f+.05*g+.07*b);}
void main(){vec2 s=(gl_FragCoord.xy-.5*res)/res.y;
 if(mode<.5){o=vec4(paper(col,s),1);return;}
 vec2 d=s-c-sh;float cr=cos(rot),sr=sin(rot);vec2 p=mat2(cr,-sr,sr,cr)*d;vec2 q=p;q.x*=flip;vec2 u=vec2(q.x/hs.x,-q.y/hs.y)*.5+.5;
 vec2 uc=clamp(u,0.,1.);float D=texture(sd,uc).r*h-length((u-uc)*2.*hs)+border;D+=(V(p*16.+seed*3.)-.5)*.35*min(border,.012)+(V(p*70.+seed)-.5)*.0016;
 float cc=dot(p,vec2(cos(cuta),sin(cuta)));D=min(D,min(cc-cut0,cut1-cc));
 if(sh!=vec2(0)){float b=length(sh)*.9+.002;o=vec4(.10,.05,.12,.42*smoothstep(-b,b*.7,D)*alpha);return;}
 float px=1./res.y,a=smoothstep(-px*.6,px*.6,D);if(a<=0.)discard;
 vec3 k=col;vec2 pp=p+seed;
 if(mode>1.5){vec4 t=texture(tx,uc);vec3 im=t.rgb/max(t.a,.02);
  if(mode>2.5){float l=dot(im,vec3(.3,.55,.15));mat2 R=mat2(.707,-.707,.707,.707);vec2 g=R*p*dots;float r=length(fract(g)-.5);float w=sqrt(clamp(1.08-pow(l,.75)*1.25,0.,1.))*.72;float e=dots/res.y;im=mix(col,edge,smoothstep(w+e*.6,w-e*.6,r));}
  k=mix(mode>2.5?col:WHITEP,im,smoothstep(.35,.65,t.a));if(mode<=2.5)k=mix(WHITEP,k,1.);}
 k=paper(k,pp);float e=smoothstep(.0045,0.,D);k=mix(k,vec3(1.),e*.45);o=vec4(k,a*alpha);}'''.replace('WHITEP', 'vec3(1.,.985,.95)')
PAD = .08
class S(Base):
    def __init__(s, *a):
        super().__init__(*a); c = s.c; c.enable(moderngl.BLEND); s.p = c.program(vertex_shader=VS, fragment_shader=FS); s.va = c.vertex_array(s.p, []); s.fb = c.simple_framebuffer((s.W, s.H), 3); s.p['tx'].value = 0; s.p['sd'].value = 1; s.black = s.tex(np.zeros((1, 1, 4), 'u1'))
    def field(s, m):                                                     # signed distance in units of the picture height
        a = np.asarray(m.resize((max(round(m.width*700/m.height), 8), 700) if m.height > 700 else m.size)) > 127; return s.tex(((edt(a)-edt(~a))/a.shape[0]).astype('f4'))
    @lru_cache(None)
    def ph(s, n):
        im = s.img(n); q = int(im.height*PAD); b = Image.new('RGBA', (im.width+2*q, im.height+2*q)); b.paste(im, (q, q)); a = np.asarray(b).astype('f4')/255; r = a.copy(); r[..., :3] *= a[..., 3:]; al = b.getchannel('A'); w = np.asarray(al).copy(); w[-q:] = w[-q-3]; return s.tex((r*255).astype('u1')), s.field(Image.fromarray(w)), b.width/b.height
    @lru_cache(None)
    def shape(s, k):
        n = k[0]
        if n == 'poly': w, h, pts = k[1:]; im = Image.new('L', (w, h)); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
        elif n == 'text': t = s.textim(k[1]); im = Image.new('L', (t.width+60, t.height+60)); im.paste(t, (30, 30))
        elif n == 'cap': t = s.textim(k[1], 'ArchivoExpSemi', 12); im = Image.new('L', (t.width+60, t.height+60)); im.paste(t, (30, 30))
        elif n == 'letter':
            a = np.asarray(s.logoim()); X = ((0, 420), (424, 804), (814, 1244), (1256, 1634), (1642, 2072))[k[1]]; im = Image.new('L', (X[1]-X[0]+60, a.shape[0]+60)); im.paste(Image.fromarray(a[:, X[0]:X[1]]), (30, 30))
        elif n in ('peach', 'leaf', 'cleft'):
            im = Image.new('L', (700, 700)); d = ImageDraw.Draw(im)
            if n == 'peach':
                T = np.linspace(0, TAU, 200); r = 270*(1-.16*np.exp(-((T-math.pi/2)/.24)**2)+.13*np.exp(-((T-1.5*math.pi)/.28)**2)); d.polygon([(350+q*math.cos(a), 385-q*math.sin(a)*.95) for q, a in zip(r, T)], fill=255)
            elif n == 'leaf': d.polygon([(350+230*(1-abs(x))**.0*x if 0 else 350+260*x, 350-90*(1-x*x)) for x in np.linspace(-1, 1, 40)]+[(350+260*x, 350+90*(1-x*x)) for x in np.linspace(1, -1, 40)], fill=255)
            else: d.line([(350-60*math.sin(v*2.6), 120+v*400) for v in np.linspace(0, 1, 60)], fill=255, width=22, joint='curve')
        return s.field(im), im.width/im.height
    def bg(s, col, seed=1.): s.p['mode'].value = 0.; setu(s.p, res=(s.W, s.H), col=col, seed=seed); s.black.use(0); s.black.use(1); s.va.render(moderngl.TRIANGLES, vertices=3)
    def el(s, k, x, y, h, col=WHITE, rot=0., border=0., mode=None, edge=INK, dots=70., lift=1., flip=1., seed=None, alpha=1., cut=(-9, 9), cuta=0., face=False, boil=1.):
        i = zlib.crc32(str(k).encode()) % 97 if seed is None else seed; ph = isinstance(k, str); tx, sd, ar = s.ph(k) if ph else (s.black, *s.shape(k))
        rot += boil*(rnd(s.pose, i % 13)-.5)*.014
        if ph:
            h *= 1+2*PAD
            if face: u, v = FACE[k]; u = (u*(ar*(1+2*PAD)-2*PAD)+PAD)/(ar*(1+2*PAD)); v = (v+PAD)/(1+2*PAD); a, b = flip*(u-.5)*h*ar, -(v-.5)*h; x -= a*math.cos(rot)-b*math.sin(rot); y -= a*math.sin(rot)+b*math.cos(rot)
        m = mode if mode is not None else (2. if ph else 1.); tx.use(0); sd.use(1); d = dict(res=(s.W, s.H), c=(x, y), hs=(h*ar/2, h/2), rot=rot, border=border, h=h, mode=m, dots=dots, seed=float(i % 23), flip=flip, alpha=alpha, cut0=cut[0], cut1=cut[1], cuta=cuta, col=col, edge=edge)
        for sh in ((.010*lift, -.016*lift), (0., 0.)): setu(s.p, sh=sh, **d); s.va.render(moderngl.TRIANGLES, vertices=3)
def strip(w, h, sd): r = lambda i: (rnd(i, sd)-.5)*h*.35; return ('poly', w+40, h+40, ((20, 20+max(r(1), 0)), (w+20, 20+max(r(2), 0)), (w+20+min(r(3), 0), h+20), (20, h+20+min(r(4), 0))))
def slap(v, d=.17): k = max(0., 1-v/d); return 1+.55*k*k                        # a hand drops the paper on the table
def fan(s, x, y, cols, rot, n=14, seed=3):
    for i in range(n): a = i/n*TAU+rot; s.el(('poly', 520, 300, ((0, 150), (519, 40), (519, 260))), x+.9*math.cos(a), y+.9*math.sin(a), .98, cols[i % len(cols)], a, lift=.5, seed=seed+i, boil=.4)
def peach(s, x, y, h, rot=0., col=PEACH, lift=1.): c, n = math.cos(rot), math.sin(rot); s.el(('leaf',), x+(h*.17)*c-(h*.42)*n, y+(h*.17)*n+(h*.42)*c, h*.62, GRN, rot+.5, lift=lift, seed=5); s.el(('peach',), x, y, h, col, rot, border=0., lift=lift, seed=6); s.el(('cleft',), x-.02*h*c, y-.02*h*n, h*.86, PINK, rot, lift=.25, seed=7)
def letters(s, t, y, h, cols, bounce=0., gap=1.02, border=.010, each=None, edge=WHITE):
    W = [s.shape(('letter', i))[1]*h*.90 for i in range(5)]; x = -sum(W)*gap/2
    for i, w in enumerate(W):
        v = each(i) if each else 9
        if v >= 0:
            q = dict(rot=(rnd(i, 4)-.5)*.10+bounce*.09*(-1)**(i+int(t/B)), seed=30+i); yy = y+bounce*.03*(-1)**(i+int(t/B)); k = slap(v); s.el(('letter', i), x+w*gap/2, yy, h*k, edge, border=border, lift=1.3*k*k, **q); s.el(('letter', i), x+w*gap/2, yy, h*k, cols[i % len(cols)], lift=.25, **q)
        x += w*gap
def film(s, t):
    s.pose = int(round(t*12)); t = s.pose/12; b = int(t/BAR+1e-6); n = t/BAR; u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; k = max(0., 1-v/.25); s.fb.use(); r = lambda i, j=0: rnd(i, j)-.5
    if n < 4:
        s.bg(CREAM); ST = ((-.45, .30, .46, PINK, -.5), (.55, -.25, .60, BLUE, .5), (-.62, -.34, .40, YEL, .35), (.50, .37, .34, GRN, -.3))
        for i, (x, y, h, c, a) in enumerate(ST):
            q = t-i*2*B
            if q >= 0: s.el(strip(1500, 420, i), x, y, h*slap(q), c, a, lift=1.2*slap(q), seed=i+1)
        if n >= 2:
            for i in range(1): q = t-2*BAR; peach(s, 0, .0, .92*slap(q), .06*math.sin(t*3))
        if n >= 2.5: letters(s, t, -.02, .30, (INK,), each=lambda i: t-2.5*BAR-i*B/1.0 if i < 3 else t-2.5*BAR-i*B)
    elif n < 8:
        g = n >= 6; s.bg(YEL if g else PINK, 2); fan(s, .28 if not g else -.28, -.05, (PEACH, CREAM) if not g else (BLUE, WHITE), t*.35); x = .28 if not g else -.28; q = t-(6 if g else 4)*BAR; e = back(q/.42)
        s.el('p12' if not g else 'p00', x, .06-(1-e)*1.1+.012*k, 2.25, border=.022, rot=(.03 if g else -.03)+.03*(-1)**bt*k, face=True, lift=1.8)
        if not g:
            for i in range(5): peach(s, (-.72, -.42, -.70, -.38, -.62)[i], (.30, .12, -.10, -.33, -.40)[i]*(1 if i != 2 else .8), .24*slap(q-i*B) if q >= i*B else .0001, r(i)*.9, (PEACH, YEL)[i % 2]) if q >= i*B else None
        else:
            for i, (w, y) in enumerate((('PEACH', .2), ('PEACH', -.04), ('PEACH', -.28))):
                if q >= i*2*B: s.el(('letter', 0) if 0 else strip(1500, 330, i+7), .50, y, .27*slap(q-i*2*B), (INK, GRN, PINK)[i], r(i, 2)*.10, seed=i+9); LG(s, .50, y, .175*slap(q-i*2*B), WHITE, r(i, 2)*.10)
    elif n < 12:
        i = min(int((n-8)/(4/3)+1e-6), 2); q = (n-8-i*4/3)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; cb, c1, c2, c3 = ((BLUE, PEACH, YEL, WHITE), (GRN, PINK, CREAM, INK), (PINK, YEL, BLUE, WHITE))[i]; s.bg(cb, 3+i)
        s.el(strip(1500, 900, 20+i), sd*.52, -.02, 1.25*slap(q), c1, sd*.35, seed=20+i, lift=1.4); e = back((q-.1)/.42); s.el(ph, sd*.48+(1-e)*sd*1.2, .08, 2.05, border=.02, rot=sd*.04+.025*(-1)**bt*k, face=True, lift=1.8)
        H = .36 if len(big) == 1 else .30
        for j, w in enumerate(big):
            q2 = q-B*(.5+.5*j)
            if q2 >= 0: f = s.shape(('text', w)); ww = H*1.2*f[1]; y = .13 if len(big) == 1 else .27-.25*j; x = -sd*.80+sd*ww/2*.96; a = r(j, i)*.08; s.el(('text', w), x, y, H*1.2*slap(q2), c2, a, border=.012, lift=1.4, seed=40+j); s.el(('text', w), x, y, H*1.2*slap(q2), INK if c2 != BLUE else WHITE, a, lift=.25, seed=41+j)
        for j, (w, h) in enumerate(((l1, .078), (l2, .062))):
            q2 = q-B*(2+.5*j)
            if q2 >= 0: f = s.shape(('cap', w)); hh = h*1.0; ww = hh*f[1]; y = (-.14 if len(big) == 1 else -.24)-.088*j; x = -sd*.82+sd*(ww/2+.02); a = r(j, i+5)*.03; s.el(('poly', int(ww*1000)+60, int(hh*1000)+20, ((5, 6), (int(ww*1000)+55, 2), (int(ww*1000)+50, int(hh*1000)+16), (3, int(hh*1000)+12))), x, y, (hh*1000+20)/1000, WHITE if j == 0 else INK, a, lift=.8, seed=50+j); s.el(('cap', w), x, y, hh, INK if j == 0 else WHITE, a, lift=.0, seed=52+j)
    elif n < 16:                                                         # luggage labels pile up, one a beat; then the table is shaken
        s.bg(CREAM, 7); m = min(int((t-12*BAR)/B+1e-6), 11); st = max(t-15*BAR, 0); COL = (BLUE, PINK, GRN, INK, YEL, PEACH)
        for j in range(m+1):
            w = PLACES[min(j, 10)]; q = t-12*BAR-j*B; f = s.shape(('text', w)); x, y, a = r(j, 11)*.42, r(j, 12)*.44, r(j, 13)*.55; h = min(1.42/f[1], .36)*(1.12 if j >= 10 else 1.)
            if j >= 10: x, y, a = 0, 0, -.05
            if j == 11: continue
            z = slap(q); fall = st*st*(.9+.7*rnd(j, 15)); y -= fall; a += st*r(j, 16)*1.6; ww = h*f[1]; W_ = int(ww*900)+90; H_ = int(h*900*.86); s.el(('poly', W_, H_, ((50, 4), (W_-6, 8), (W_-10, H_-5), (52, H_-8), (3, H_//2))), x, y, H_/900*z, COL[j % 6], a, seed=60+j, lift=1.3*z); s.el(('text', w), x+.02*math.cos(a), y+.02*math.sin(a), h*z, INK if COL[j % 6] in (YEL, PEACH) else WHITE, a, lift=.2, seed=61+j)
        if st > 0: peach(s, 0, -1.0+1.0*back(st/.9), lp(.7, 1.9, ss(.9, 2, st)**2), st*1.2*(st < 1.0)+1.2*(st >= 1.0)-1.2*ss(1., 1.6, st))
    elif n < 20:
        j = b-16; s.bg((BLUE, GRN, PINK, INK)[j], 8+j); fan(s, 0, 0, ((PINK, BLUE), (YEL, GRN), (CREAM, PINK), (PEACH, INK))[j], t*.5*(1 if j % 2 else -1), 16)
        P = ('p12', 'p05', 'p09', 'p02', 'p10', 'p00', 'p11', 'p12'); m = int((t-16*BAR)/(2*B)+1e-6); q = t-16*BAR-m*2*B; e = back(q/.3); sd = (-1)**m
        s.el(P[m], sd*.03, .09-.9*(1-e), 1.85, border=.022, rot=sd*.05*(1+k), face=True, lift=1.8, flip=1.)
        letters(s, t, -.29, .36, ((WHITE,), (WHITE,), (INK,), (YEL,))[j], bounce=1. if v < .25 else .2, border=.013, edge=(INK, INK, WHITE, PINK)[j], each=(lambda i: t-16*BAR) if j == 0 else None)
    elif n < 22:                                                         # one photograph cut into bands that slide and meet again
        q = n-20; s.bg(YEL, 13); g = int(q*2+1e-6); w = (q*2-g); off = (1-back(w*1.7))*(.55 if g % 2 == 0 else -.55); ph = ('p12', 'p10', 'p00', 'p09')[g]; s.el(strip(1500, 1000, 40+g), .0, 0, 1.3, (PINK, BLUE, GRN, PEACH)[g], .2*(-1)**g, seed=70+g)
        for i in range(5): z = .30-.2*i; s.el(ph, off*(-1)**i+.012*(-1)**(i+bt)*k, .06, 2.4, face=True, cut=(Zc(s, ph, 2.4, .06, z-.1)+.0008 if i < 4 else -9, Zc(s, ph, 2.4, .06, z+.1)-.0008 if i else 9), cuta=math.pi/2, border=.018, lift=1.1, boil=0.)
    elif n < 24:                                                         # contact sheet of five prints
        q = t-22*BAR; s.bg(BLUE, 14); L = (('p09', PINK, INK), ('p05', YEL, INK), ('p12', None, None), ('p10', PEACH, BLUE), ('p02', WHITE, GRN), ('p00', GRN, INK), ('p11', PINK, BLUE), ('p04', CREAM, PINK))
        for i, (ph, c, d) in enumerate(L):
            q2 = q-i*B*.5
            if q2 < 0: continue
            x = -.66+.44*(i % 4); y = .245-.49*(i//4); z = slap(q2); a = r(i, 21)*.07+.03*k*(-1)**(i+bt); s.el(('poly', 420, 460, ((4, 6), (414, 2), (417, 454), (6, 457))), x, y, .465*z, c or PEACH, a, seed=80+i, lift=1.2*z)
            s.el(ph, x, y+.045, 1.12*z, WHITE if c != WHITE else CREAM, a, face=True, mode=3. if c else 2., edge=d or INK, dots=95., border=.010, lift=.7, cut=(Zc(s, ph, 1.12*z, y+.045, y-.225*z), 9), cuta=math.pi/2)
    elif n < 28:                                                         # a slow table: paper petals and one portrait
        q = t-24*BAR; s.bg(PEACH, 15); s.el(('peach',), .32, .02, 1.45, CREAM, .05*math.sin(t*.8), lift=1., seed=6); s.el('p12' if q < 2*BAR else 'p09', .32, .04, 2.05+.05*q, border=.02, rot=-.03+.015*math.sin(t*1.5), face=True, lift=2.)
        for i in range(16): sp = .16+.12*rnd(i, 30); y = .75-((q*sp+rnd(i, 31)*1.5) % 1.5); x = -.85+1.7*rnd(i, 32)+.06*math.sin(t*1.7+i); s.el(('leaf',), x if abs(x-.32) > .33 else x-.72, y, .16+.07*rnd(i, 33), (PINK, WHITE, GRN)[i % 3], t*.9*(1 if i % 2 else -1)+i, seed=i, lift=1.4)
        if q >= 3*BAR: z = (q-3*BAR)/BAR; [s.el(strip(2400, 420, 50+i), 0, lp(-.75, .40-.27*i, back((z-.1-.2*i)/.18)), .42, (PINK, YEL, BLUE, GRN)[i], r(i, 41)*.12, seed=90+i, lift=1.4) for i in range(4) if z >= .1+.2*i]
    elif n < 29.5:
        q = t-28*BAR; s.bg(PINK, 16); fan(s, 0, -.1, (YEL, PINK, CREAM, BLUE), t*.6, 16)
        for i, (ph, x, h, y) in enumerate((('p10', -.68, 1.45, .10), ('p02', .68, 1.50, .10), ('p00', -.36, 1.7, .12), ('p09', .36, 1.7, .12), ('p12', 0, 2.0, .15))): e = back((q-.08*i)/.35); s.el(ph, x, y-(1-e)*1.0+.02*k*(-1)**(i+bt), h, border=.02, rot=r(i, 50)*.10+.03*(-1)**(i+bt)*k, face=True, lift=1.5)
        letters(s, t, -.31, .33, (INK,), bounce=1. if v < .25 else .2, border=.013, each=lambda i: q)
    else:
        q = t-59.; s.bg(CREAM, 17); peach(s, 0, .0, .92*slap(q)); letters(s, t, -.02, .30, (INK,), each=lambda i: q)
        if q > .5: d = (1 if q > .58 else .4); s.el(('poly', 900, 900, ((0, 0), (899, 0), (899, 899), (0, 899))), 0, lp(1.3, 0, d), 2.0, INK, 0., seed=99, lift=2.)
def LG(s, x, y, h, col, rot):
    W = [s.shape(('letter', i))[1]*h*.90 for i in range(5)]; X = -sum(W)*1.02/2
    for i, w in enumerate(W): s.el(('letter', i), x+(X+w*.51)*math.cos(rot), y+(X+w*.51)*math.sin(rot), h, col, rot, lift=.2, seed=30+i, boil=0.); X += w*1.02
def Zc(s, ph, h, fy, y): v = (FACE[ph][1]+PAD)/(1+2*PAD); return y-(fy+(v-.5)*h*(1+2*PAD))     # a horizontal screen line in the photo's own frame
def run(s, t): film(s, t); return np.frombuffer(s.fb.read(components=3, alignment=1), 'u1').reshape(s.H, s.W, 3)[::-1]
if __name__ == '__main__': main(S, run, step=5)
