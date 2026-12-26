"""COVER STAR: a fashion magazine called PEACH comes to life. 136 BPM, 34 bars. python3 cover.py <assets> <out>"""
from glam import *
from sea import look, view, persp, TR
B, BAR = 60/136, 240/136
STU = GL+'''uniform vec3 ca,cb;uniform vec2 sp;uniform float hor,soft;void main(){vec2 s=scr();vec3 c=mix(ca,cb,smoothstep(.0,1.05,length((s-sp)*vec2(.75,1.))));if(hor>-9.){float f=smoothstep(hor+soft,hor-soft,s.y);c*=1.-.28*f+.42*f*exp(-dot(s-vec2(sp.x,hor-.2),s-vec2(sp.x,hor-.2))*5.);}o=vec4(c,1);}'''
PV = '''#version 330
in vec2 p;uniform mat4 VP,M;uniform float ang,curl,wd,leaf;out vec2 u;out vec3 w,nn;void main(){float s=p.x;vec2 q;float a=ang;if(leaf>.5){q=vec2(0);const int K=24;float ds=s*wd/float(K);for(int i=0;i<K;i++){float t=(float(i)+.5)/float(K)*s;a=ang+curl*(t-.35);q+=vec2(cos(a),-sin(a))*ds;}a=ang+curl*(s-.35);}else{q=vec2((s-.5)*wd,0.);a=0.;}vec4 x=M*vec4(q.x,p.y-.5,q.y,1);w=x.xyz;nn=mat3(M)*vec3(-sin(a),0.,-cos(a));u=vec2(s,1.-p.y);gl_Position=VP*x;}'''
PF = GL+'''uniform sampler2D ft,bt;uniform vec3 eye;uniform float two,li,gloss,shad,alpha;in vec2 u;in vec3 w,nn;void main(){if(shad>.5){vec2 q=min(u,1.-u);float a=smoothstep(0.,.32,q.x)*smoothstep(0.,.32,q.y);o=vec4(0,0,0,a*alpha);return;}
 vec3 n=normalize(nn),v=normalize(w-eye);bool bk=dot(n,v)>0.;if(bk)n=-n;vec3 c=(bk&&two>.5)?texture(bt,vec2(1.-u.x,u.y)).rgb:texture(ft,u).rgb;c=pow(c,vec3(2.2));vec3 L=normalize(vec3(-.45,.65,-.85));float d=max(dot(n,L),0.);vec3 r=reflect(v,n);float st=smoothstep(.13,.0,abs(r.x*.8+r.y*.45+.16*sin(tm*.7)-.25))+.5*smoothstep(.05,.0,abs(r.x*.8+r.y*.45-.52));float f=.03+.45*pow(1.-max(dot(-v,n),0.),4.);
 c*=li*(.42+.78*d);c+=gloss*(st*.16+f*.35);if(two>.5){float g=bk?1.-u.x*0.-1.:0.;c*=mix(.45,1.,smoothstep(0.,.14,u.x));}o=vec4(c*alpha,alpha);}'''
SER, SIT, BOD, SAN = 'PlayBold', 'PlayBlackIt', 'BodoniIt', 'ArchivoExpSemi'
#       photo  inner glow          outer               masthead          headline          small print       headline text          x    h
W1, K1 = (.95, .93, .90), (.012, .008, .012)
CO = [('p12', (1., .42, .30), (.70, .05, .07), W1, W1, W1, ('Peach', 'Season'), .02, 1.42),
      ('p02', (.62, .44, .96), (.20, .10, .62), W1, (.98, .86, .30), W1, ('Turn', 'It Up'), .03, 1.36),
      ('p09', (.96, .66, .32), (.70, .24, .04), (.52, .03, .05), W1, K1, ('Number', 'One'), .02, 1.36),
      ('p00', (.92, .20, .18), (.42, .01, .03), W1, (1., .72, .64), W1, ('All Night', 'Long'), .02, 1.38),
      ('p11', (.24, .60, .98), (.02, .18, .62), W1, W1, W1, ('World', 'Tour'), .0, 1.40),
      ('p10', (.30, .52, .55), (.02, .10, .16), (1., .52, .40), W1, W1, ('Cool', 'Down'), .02, 1.36),
      ('p04', (1., .82, .08), (.88, .46, .0), K1, (.78, .02, .06), K1, ('Sweet', '& Loud'), .02, 1.42),
      ('p05', (.20, .16, .20), (.015, .01, .02), (1., .30, .22), W1, (1., .62, .52), ('Lights', 'Off'), .02, 1.34)]
KEYS = dict(la=(-1, .5), lb=(1, .2), ra=(.55, .5, .48), rb=(.35, .3, .3), key=(1.06, 1.02, 1.0), fill=(.78, .74, .76), expo=.92, ky=.5)
class Pg(Glam):                                                           # prints the pages
    def __init__(s, A): super().__init__(1050, 1400, A, stu=STU); s.t = 0.
    def done(s, tex=True): return s.end(raw=1., bloom=0., vig=.25, grain=.012, ca=0.).copy()
    def girl(s, n, x, y, h, **k): s.her(n, x+.03, y-.012, h, shadow=.30); s.her(n, x, y, h, **{**KEYS, **(dict(expo=.72) if n == 'p10' else {}), **k})
    def cover(s, i):
        n, a, b, m, hd, sm, tx, x, h = CO[i]; s.begin(); s.go('stu', ca=a, cb=b, sp=(.05, .12), hor=-99.); s.type('LOGO', 0, .385, .158, m); s.girl(n, x, .17, h)
        for j, w in enumerate(tx): f = min([.125]+[.66/s.tt(q, SIT, 0)[1] for q in tx]); s.type(w, -.345, -.225-.106*j, f, hd, anchor=-1, f=SIT, tr=0)
        s.type('THE OPENING ISSUE', -.345, .478, .017, sm, anchor=-1, f=SAN); s.type('DJ PEACH', .345, .478, .017, sm, anchor=1, f=SAN)
        L = ((('JAPANESE FEMALE', 'DJ RANKING NO.1')), ('ITUNES DANCE ALBUM', 'CHART NO.1 X3'), ('DJANEMAG ASIA', '2023 TOP 50'))[i % 3]
        for j, w in enumerate(L): s.type(w, .345, -.405-.026*j, .021, sm, anchor=1, f=SAN)
        s.type('PEACH SEASON / TURN IT UP / ALL NIGHT LONG', -.345, -.470, .013, sm, anchor=-1, f=SAN); return s.done()
    def photo(s, n, i, x=0., y=.16, h=1.55): c = CO[i]; s.begin(); s.go('stu', ca=c[1], cb=c[2], sp=(.0, .1), hor=-99.); s.girl(n, x, y, h); return s.done()
    def words(s, big, lines, bg, ink, ac, no):
        s.begin(bg); hs = [min(.40 if len(big) == 1 else .29, .66/s.tt(w, SIT, 0)[1]) for w in big]; y = .20+.05*(len(big)-1)
        s.type('PEACH', -.33, .455, .018, ink, anchor=-1); s.type(no, .33, .455, .018, ink, anchor=1)
        for w, f in zip(big, hs): s.type(w, -.335, y-f*.25, f, ac, anchor=-1, f=SIT, tr=0); y -= f*.86
        y = min(y-.02, -.12)
        for j, w in enumerate(lines): f = min(.034, .66/s.tt(w, SAN)[1]); s.type(w, -.33, y-.048*j, f, ink, anchor=-1)
        for j in range(5): s.type('OPENING ISSUE  '*3, 0, -.415-.018*j, .011, tuple(.5*(a+b) for a, b in zip(ink, bg)), f=SAN, cut=(-.33, -9, .33, 9))
        return s.done()
    def place(s, j):
        c = CO[j % 8]; w = PLACES[j]; s.begin(); s.go('stu', ca=c[1], cb=c[2], sp=(0, .1), hor=-99.); s.girl(CO[(j*3+1) % 8][0], .0, .18, 1.62); f = min(.20, .70/s.tt(w, SIT, 0)[1]); s.type(w.title(), 0, -.30, f*(1.0), W1, f=SIT, tr=0); s.type(f'{j+1:02d} / 11', .33, .455, .018, W1, anchor=1); s.type('WORLD TOUR', -.33, .455, .018, W1, anchor=-1); return s.done()
class S(Glam):
    def __init__(s, W, H, A):
        P = Pg(A); s.src = {}; [s.src.__setitem__(f'c{i}', P.cover(i)) for i in range(8)]; [s.src.__setitem__(f'l{j}', P.place(j)) for j in range(11)]
        for j, (ph, big, l1, l2) in enumerate(CRED): i = (2, 4, 1)[j]; s.src[f'p{j}'] = P.photo(ph, i, h=1.7); s.src[f'w{j}'] = P.words([w.title().replace('No.1', 'No. 1').replace('X3', '×3') for w in big], (l1, *l2.split(' / ')) if j != 0 else (l1, l2), (.93, .89, .84), K1, ((.72, .10, .03), (.04, .16, .62), (.42, .10, .62))[j], f'{12+2*j}')
        s.src['blank'] = np.full((8, 6, 3), 236, 'u1'); s.src['w9'] = P.words(('World', 'Tour'), ('THAILAND TO JAPAN', 'ELEVEN PLACES'), (.80, .05, .06), W1, W1, '20'); P.c.release()
        super().__init__(W, H, A, stu=STU); s.T3 = {k: s.tex(a) for k, a in s.src.items()}; s.pp = s.c.program(vertex_shader=PV, fragment_shader=PF); g = np.array([(x/40, y) for x in range(41) for y in (0, 1)], 'f4'); s.pg = s.c.vertex_array(s.pp, [(s.c.buffer(g.tobytes()), '2f', 'p')])
        s.ms = s.c.framebuffer([s.c.renderbuffer((W, H), 4, samples=4, dtype='f2')], s.c.depth_renderbuffer((W, H), samples=4))
    def cam(s, eye, tgt, fov=.36, roll=0.): s.eye = np.array(eye, 'f8'); s.VP = persp(fov, s.asp)@view(look(s.eye, tgt, roll), s.eye)
    def stu(s, a, b, sp=(0, .1), hor=-99., soft=.10): s.go('stu', ca=a, cb=b, sp=sp, hor=hor, soft=soft)
    def pagex(s, ft, M, bt=None, ang=0., curl=0., leaf=0., li=1., gloss=1., shad=0., alpha=1., wd=.75): s.T3[ft].use(0); s.T3[bt or ft].use(1); setu(s.pp, ft=0, bt=1, VP=tuple(s.VP.T.ravel()), M=tuple(M.T.ravel()), eye=tuple(s.eye), ang=ang, curl=curl, leaf=leaf, two=float(bt is not None), li=li, gloss=gloss, shad=shad, alpha=alpha, wd=wd, tm=s.t, res=(s.W, s.H)); s.pg.render(moderngl.TRIANGLE_STRIP)
    def end(s, **k): return super().end(gain=1.30, **k)
    def d3(s): s.ms.use(); s.ms.clear(0, 0, 0, 0, depth=1.); s.c.enable(moderngl.DEPTH_TEST); s.c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
    def d2(s): s.c.disable(moderngl.DEPTH_TEST); s.c.copy_framebuffer(s.fb, s.ms); s.b.build_mipmaps(); s.fa.use(); s.b.use(0); s.go('put', a=0)
    def cov(s, k, x, y, z, h=1., ry=0., rx=0., rz=0., sh=.5, **q):         # one standing cover and its shadow
        M = TR(x, y, z, h, h, ry, rx, rz); 
        if sh: s.ms.depth_mask = False; s.c.depth_func = '<'; s.pagex(k, TR(x+.05*h, y-.06*h, z+.10*h, h*1.22, h*1.22, ry, rx, rz), shad=1., alpha=sh); s.ms.depth_mask = True
        s.pagex(k, M, **q)
    def mag(s, M, L, pos):                                                # an open magazine: L leaves as (front, back), pos how many have turned
        i = int(math.floor(pos)); f = pos-i; s.ms.depth_mask = False; s.pagex('blank', M@TR(.05, -.06, .10, 2.3, 1.2), shad=1., alpha=.55, wd=.75); s.ms.depth_mask = True
        for d in range(5): z = TR(0, 0, .012+.006*d); s.pagex('blank', M@z, bt='blank', leaf=1., ang=.02, curl=.10, wd=.752+.002*d); s.pagex('blank', M@z, bt='blank', leaf=1., ang=math.pi-.02, curl=-.10, wd=.752+.002*d)
        if i-1 >= 0: s.pagex(L[i-1][0], M, bt=L[i-1][1], leaf=1., ang=math.pi-.03, curl=-.13)
        if i+1 < len(L) or f == 0: q = L[i+1 if f > 0 else i] if (i+1 if f > 0 else i) < len(L) else None; q and s.pagex(q[0], M, bt=q[1], leaf=1., ang=.03, curl=.13)
        if f > 0: s.pagex(L[i][0], M, bt=L[i][1], leaf=1., ang=.03+f*(math.pi-.06), curl=.13*math.cos(f*math.pi)+1.5*math.sin(f*math.pi)*(1 if f < .5 else 1))
def live(s, i, T, k, side=0., big=False, tx=True):                        # the cover fills the frame and breathes: name behind her, words in front
    n, a, b, m, hd, sm, w, x, h = CO[i]; q = T/BAR; e = back(T/.30); s.stu(a, b, (side*.6, .12)); s.type('LOGO', -.05*side-.03*q, .20+.10*(1-e), .385*(1+.02*k), m); X = side; H = (1.62 if big else 1.40)*lp(1.10, 1, e)+.06*q; s.her(n, X+.05, .15-.02, H, shadow=.32); s.her(n, X, .16, H, **{**KEYS, **(dict(expo=.72) if n == 'p10' else {})}, sweep=lp(-1.2, 1.4, q))
    if tx:
        sd = -1 if side >= 0 else 1
        f = min([.26]+[.80/s.tt(z, SIT, 0)[1] for z in w])
        for j, z in enumerate(w): g = eo(T-.06-.07*j, 11); s.type(z, sd*(.82+.5*(1-g)), -.13-f*.86*j, f, hd, anchor=sd, f=SIT, tr=0)
        s.type('THE OPENING ISSUE', -.82, .462, .020, sm, anchor=-1); s.type('DJ PEACH', .82, .462, .020, sm, anchor=1)
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 15 or 16 <= n < 24 or 28 <= n < 32; k = math.exp(-v/.12) if on else 0.
    s.begin(); FC = dict(fc=(1., .86, .82))
    if n < 4:                                                            # close over the printed sheet, light sliding across the gloss
        g = int(n+1e-6); q = n-g; A = (((-.16, .400), (.08, .425), .155), ((.10, .24), (-.03, .215), .21), ((.20, .30), (.08, .10), .22), ((0, .0), (0, .0), .60))[g]; c = (0, 2, 1, 0)[g]; x, y = (lp(A[0][j], A[1][j], q) for j in (0, 1)); z = A[2]*(1 if g < 3 else lp(1.7, 1.0, eo(q, 3))); d = z/.36*.86; s.stu((.05, .02, .025), (.004, .002, .004)); s.d3(); s.cam((x-.25*d, y-.35*d, -d), (x, y, 0), roll=(.12, -.10, .08, 0)[g]*(1-q*.5)); s.cov(f'c{c}', 0, 0, 0, gloss=1.8, li=1.0); s.d2(); return s.end(fade=ss(0, .5, t) if g == 0 else 1., bloom=.35, vig=1.)
    if n < 8:                                                            # it stands up and turns; a new cover every two beats
        T = t-4*BAR; j = min(int(T/(2*B)+1e-6), 7); q = T-j*2*B; c = CO[j]; e = back(q/.42); s.stu(c[1], c[2], (0, .1), -.30); s.d3(); s.cam((.9*math.sin(T*.35-.5), .10, -1.95+.02*T), (0, 0, 0)); s.cov(f'c{j}', 0, .0+.012*k, 0, 1.0, ry=(1-e)*3.0*(-1)**j+.20*math.sin(T*.9), rz=.02*math.sin(T*2), sh=.45)
        for sd in (-1, 1): s.cov(f'c{(j+(1 if sd > 0 else 7)) % 8}', sd*(1.02+.8*(1-e)), 0, .65, .92, ry=-sd*.55+.1*math.sin(T), sh=.4)
        s.d2(); return s.end(bloom=.35)
    if n < 15:                                                           # it opens: results, then a page a beat for the places
        L = [('c2', 'p0'), ('w0', 'p1'), ('w1', 'p2'), ('w2', 'l0')]+[(f'l{j}', f'l{j+1}') for j in range(1, 10, 2)]+[('w9', 'w9')]; L[3] = ('w2', 'l0'); T = t-8*BAR
        if n < 12: i = min(int((n-8)/(4/3)+1e-6), 2); q = T-i*4/3*BAR; pos = i+ss(0, .50, q); c = ((.95, .80, .66), (.70, .86, .97), (.84, .76, .96))[i]; w = q; bs = ((.62, .30, .16), (.12, .34, .62), (.34, .22, .60))[i]
        else: m = (n-12)*2; i = min(int(m+1e-6), 5); pos = 3+min(i, 5)+ss(0, .55, (m-i)) ; q = t-12*BAR; c, bs = CO[(i*3) % 8][1:3]; w = (m-i)*2*B
        pos = min(pos, len(L)-.0001); s.stu(c, bs, (0, .1)); s.d3(); fast = n >= 12; s.cam((.35*math.sin(T*.5), -.38+.1*math.sin(T*.4), -(1.95 if not fast else 1.85)+.10*min(w, 1.5)), (0, .0, 0), roll=.05*math.sin(T*.6)); s.mag(TR(0, .0+.006*k, 0), L, pos); s.d2(); return s.end(bloom=.30)
    if n < 16:                                                           # pull back: a wall of covers
        q = n-15; d = lp(1.6, 7.5, ss(0, 1, q)); s.stu((.10, .03, .04), (.01, .004, .008)); s.d3(); s.cam((.0, .0, -d), (0, 0, 0), roll=.30*q*q)
        for y in range(-3, 4):
            for x in range(-6, 7): s.cov(f'c{(x*3+y*5) % 8}', x*.80+(.0 if y % 2 else .4), y*1.05, 0, 1., sh=0., ry=.0, li=1.)
        s.d2(); return s.end(fade=1-ss(.90, .97, q), bloom=.3)
    if n < 24:                                                           # drop: covers alive, one a bar; the last beat of every other bar throws them past
        g = b-16; i = (0, 1, 3, 6, 5, 2, 7, 4)[g]; T = u; live(s, i, T, k, side=(0, .34, -.34, 0, .34, -.34, .30, -.05)[g], big=g % 3 == 1)
        if T < .26 and g: s.d3(); s.cam((0, 0, -2.7), (0, 0, 0)); p = T/.26; s.cov(f'c{(0, 1, 3, 6, 5, 2, 7, 4)[g-1]}', lp(0, (-3.6, 3.6)[g % 2], p**1.5), 0, -.2-.6*p, 1.62, ry=p*1.4*(1, -1)[g % 2], rz=.15*p, sh=.5); s.d2()
        return s.end(flash=.40*math.exp(-T/.12) if g == 0 else 0., bloom=.35, **FC)
    if n < 28:                                                           # break: white studio, one portrait, one line at a time
        g = int((n-24)/2+1e-6); T = t-(24+2*g)*BAR; q = T/(2*BAR); P = ('p12', 'p02')[g]; sd = (1, -1)[g]; s.stu((.90, .80, .76) if g == 0 else (.80, .76, .88), (.50, .32, .30) if g == 0 else (.36, .30, .50), (sd*.3, .15)); z = 2.0+.07*T; s.her(P, sd*.34+.05, .06, z, shadow=.28); s.her(P, sd*.34, .07, z, **{**KEYS, 'expo': .90}, sweep=lp(-1.3, 1.5, ss(.1, .9, q)))
        for j, (w, f) in enumerate((('Hello,', .20), ('Peach.', .30)) if g == 0 else (('Ready', .26), ('or not?', .24))): e = ss(.15+.55*j, .9+.55*j, T); s.type(w, -sd*.80-.0*e, .10-.24*j-.03*(1-e), f, (.45, .03, .05) if g == 0 else (.12, .05, .32), anchor=-sd, f=SIT, tr=0, alpha=e)
        return s.end(bloom=.45, vig=.8, fade=1-ss(1.92, 1.98, q) if g else 1.)
    if n < 32:                                                           # the group cover, with the wall of covers streaming past on alternate bars
        g = b-28; T = t-28*BAR; q = T/BAR
        if g % 2 == 0:
            c = CO[(0, 0, 3)[g]]; s.stu(c[1], c[2], (0, .2)); zz = 1+.03*q; s.type('LOGO', 0, .27, .375*(1+.02*k), W1)
            for i, (P, x, h, y) in enumerate((('p10', -.68, 1.02, .08), ('p04', .68, 1.02, .08), ('p02', -.36, 1.12, .10), ('p09', .37, 1.14, .10), ('p12', 0, 1.32, .12))): e = back((u-.05*i)/.32) if g == 0 else 1.; Y = y-(1-e)*1.1+.006*k; s.her(P, x*zz+.03, Y-.01, h*zz, shadow=.30); s.her(P, x*zz, Y, h*zz, **{**KEYS, **(dict(expo=.72) if P == 'p10' else {})}, sweep=lp(-2, 2, q % 1))
            e = eo(u-.1, 10); s.type('The Opening Issue', 0, -.335-.3*(1-e), .175, W1, f=SIT, tr=0)
        else:
            c = CO[(4, 1)[g//2]]; s.stu(c[1], c[2], (0, 0)); s.d3(); s.cam((.5*math.sin(u), -.35, -2.6), (0, 0, .4), roll=.14*(-1)**(g//2))
            for y in range(-2, 3):
                off = u*(1.9 if y % 2 else -1.9)
                for x in range(-5, 6): s.cov(f'c{(x*3+y*5) % 8}', ((x*.82+off+4.51) % 9.02)-4.51, y*1.07, .012*k*((x+y) % 2)-.15*k*((x+y+bt) % 3 == 0), 1., sh=.25)
            s.d2()
        return s.end(flash=.40*math.exp(-T/.12), bloom=.35, **FC)
    q = n-32; T = t-32*BAR; e = back(T/.40); s.stu((.98, .62, .52), (.70, .12, .13), (0, .1), -.30); s.d3(); s.cam((.25*math.sin(T*.5), .06, -1.55-.03*T), (0, 0, 0)); s.cov('c0', 0, 0, 0, 1.0, ry=(1-e)*2.6+.12*math.sin(T*.8), sh=.5); s.d2(); return s.end(fade=1-ss(1.55, 1.95, q), bloom=.35)
PUT = GL+'uniform sampler2D a;void main(){o=texelFetch(a,ivec2(gl_FragCoord.xy),0);}'
_i = S.__init__
def init(s, *a): _i(s, *a); p = s.c.program(vertex_shader=VS, fragment_shader=PUT); s.P['put'] = (p, s.c.vertex_array(p, []))
S.__init__ = init
if __name__ == '__main__': main(S, film)
