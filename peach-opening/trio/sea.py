"""PEACH SEA: the mark and the artist stand as giants in a shallow sea, dawn to night, 128 BPM. python3 sea.py <assets> <out>"""
from kit import *
B, BAR = 60/128, 240/128
SKY = '''vec3 sky(vec3 d){float h=max(d.y,0.);vec3 c=mix(cH,cT,pow(smoothstep(0.,.62,h),.75));float s=max(dot(d,sun),0.);c+=cS*(pow(s,900.)*3.+pow(s,60.)*.35+pow(s,7.)*.30);
 float n=0.;vec2 p=d.xz/(h+.12)*1.3+vec2(tm*.01,0);float a=.5;for(int i=0;i<4;i++){n+=a*N2(p);p=p*2.1+3.7;a*=.5;}c=mix(c,mix(cH,vec3(1.),.45),smoothstep(.50,.80,n)*.5*smoothstep(.02,.25,h)*day);
 if(day<.6){vec2 g=d.xz/(h+.3)*70.;vec2 i=floor(g);float r=H2(i);c+=step(.985,r)*smoothstep(.25,.0,length(fract(g)-.5))*smoothstep(.05,.3,h)*(1.-day)*1.4;}return c;}'''
COM = '''#version 330
uniform vec3 cH,cT,cS,cW,sun,eye;uniform float tm,day,fogd,mir;
float H2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float N2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(H2(i),H2(i+vec2(1,0)),f.x),mix(H2(i+vec2(0,1)),H2(i+vec2(1,1)),f.x),f.y);}
'''+SKY+'''
vec3 fog(vec3 c,vec3 p){vec3 v=p-eye;float d=length(v);vec3 k=sky(normalize(vec3(v.x,max(v.y,.02)*.3+.02*d,v.z)));return mix(k,c,exp(-pow(d*fogd,1.4)));}
uniform sampler2D sh;uniform mat4 SV;
float shad(vec3 p){vec4 q=SV*vec4(p,1);vec3 u=q.xyz/q.w*.5+.5;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)return 1.;float s=0.;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)s+=step(u.z-.0022,texture(sh,u.xy+vec2(i,j)/1500.).r);return s/9.;}
'''
MV = '#version 330\nin vec3 p,n;uniform mat4 VP,M;out vec3 w,k;void main(){vec4 q=M*vec4(p,1);w=q.xyz;k=mat3(M)*n;gl_Position=VP*q;}'
MF = COM+'''in vec3 w,k;uniform vec3 col;uniform float glow;out vec4 o;void main(){if(w.y*mir<-.02)discard;vec3 n=normalize(k),v=normalize(w-eye);float s=shad(w+n*.02),l=max(dot(n,sun),0.)*s;vec3 r=reflect(v,n);float f=pow(1.-max(dot(-v,n),0.),4.);
 vec3 amb=mix(cW,cT,.5+.5*n.y)*.42+cH*.16;vec3 c=col*(amb+cS*l*.95+cH*.25*max(-n.y,0.));c+=sky(vec3(r.x,abs(r.y),r.z))*(.06+.45*f);c+=col*glow;c=mix(c*.75,c,smoothstep(0.,.25,w.y));o=vec4(fog(c,w),1);}'''
BV = '#version 330\nin vec2 p;uniform mat4 VP,M;uniform float lay;out vec3 w;out vec2 u;void main(){vec4 q=M*vec4(p,lay,1);w=q.xyz;u=p*.5+.5;u.y=1.-u.y;gl_Position=VP*q;}'
BF = COM+'''in vec3 w;in vec2 u;uniform sampler2D tx;uniform vec3 col;uniform float mask,glow,shade;out vec4 o;void main(){vec4 t=texture(tx,u);float a=mask>.5?t.r:t.a;if(a<.5||w.y*mir<-.02)discard;
 vec3 c=mask>.5?col:pow(t.rgb/max(t.a,.01),vec3(2.2));vec3 L=mask>.5?(mix(cW,cT,.5)*.5+cS*.75*shade):(vec3(.72)+cS*.25+cH*.12);c*=L;c+=c*glow;o=vec4(fog(c,w),1);}'''
SF = COM+'''uniform vec2 res;uniform mat3 R;uniform float fov;out vec4 o;void main(){vec2 s=(gl_FragCoord.xy-.5*res)/res.y*2.*fov;vec3 d=normalize(R*vec3(s,1));if(mir<0.)d.y=-d.y;o=vec4(sky(vec3(d.x,abs(d.y),d.z)),1);}'''
WV = '#version 330\nin vec2 p;uniform mat4 VP;uniform vec3 eye;out vec3 w;void main(){w=vec3(p.x*400.+eye.x,0,p.y*400.+eye.z);gl_Position=VP*vec4(w,1);}'
WF = COM+'''in vec3 w;uniform sampler2D rf;uniform vec2 res;uniform vec4 rip;out vec4 o;
float hgt(vec2 p){float a=0.;a+=N2(p*.55+vec2(tm*.25,tm*.1))*.6+N2(p*1.4-vec2(tm*.3,0))*.28+N2(p*3.7+vec2(0,tm*.6))*.10;float r=length(p-rip.xy);a+=rip.w*sin((r-rip.z)*5.)*exp(-pow((r-rip.z)/1.1,2.))*1.6;return a;}
void main(){vec3 v=w-eye;float d=length(v);v/=d;float e=.03+d*.004;float h=hgt(w.xz);vec2 g=vec2(hgt(w.xz+vec2(e,0))-h,hgt(w.xz+vec2(0,e))-h)/e;float k=1./(1.+d*.035);vec3 n=normalize(vec3(-g.x*.16*k,1,-g.y*.16*k));
 vec2 u=gl_FragCoord.xy/res+vec2(n.x*.32,n.z*.42)*(.35+.65*k);vec3 r=textureLod(rf,clamp(u,.002,.998),0.).rgb;float f=.10+.90*pow(1.-max(dot(-v,n),0.),3.2);float s=shad(w+vec3(n.x,0,n.z)*1.2);
 vec3 c=mix(cW*(.55+.45*s),r,clamp(f+.18,0.,1.));vec3 hv=normalize(sun-v);c+=cS*pow(max(dot(n,hv),0.),420.)*2.2*s;o=vec4(fog(c,w),1);}'''
PF = '''#version 330
uniform sampler2D a;uniform vec2 res;uniform float tm,fade,flash,sat;uniform vec3 fc;out vec4 o;float H(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
void main(){vec2 u=gl_FragCoord.xy/res;vec3 c=texture(a,u).rgb;vec3 b=vec3(0);for(int i=2;i<7;i++)b+=textureLod(a,u,float(i)).rgb;c+=max(b/5.-.75,0.)*.35;c*=1.-.22*dot(u-.5,u-.5)*2.;c=mix(c,fc,flash);c=c*(1.+c*.12)/(1.+c*.42)*1.22;c=mix(vec3(dot(c,vec3(.3,.6,.1))),c,sat);c=pow(clamp(c,0.,1.),vec3(1./2.2));c+=(H(gl_FragCoord.xy+fract(tm)*91.)-.5)*.022;o=vec4(c*fade,1);}'''
def look(e, t, roll=0.):
    f = np.array(t, 'f8')-e; f /= np.linalg.norm(f); r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r); u = np.cross(f, r); c, s = math.cos(roll), math.sin(roll); return np.stack([c*r+s*u, -s*r+c*u, f])
def view(R, e): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = -R@np.array(e); return m
def persp(fov, asp, n=.15, f=500.): return np.array([[1/(fov*asp), 0, 0, 0], [0, 1/fov, 0, 0], [0, 0, (f+n)/(f-n), -2*f*n/(f-n)], [0, 0, 1, 0]])
def TR(x, y, z, sx=1., sy=None, ry=0., rx=0., rz=0., sz=None):
    a, b = math.cos(ry), math.sin(ry); Y = np.array([[a, 0, b], [0, 1, 0], [-b, 0, a]]); a, b = math.cos(rx), math.sin(rx); X = np.array([[1, 0, 0], [0, a, -b], [0, b, a]]); a, b = math.cos(rz), math.sin(rz); Z = np.array([[a, -b, 0], [b, a, 0], [0, 0, 1]]); m = np.eye(4); m[:3, :3] = Y@X@Z@np.diag([sx, sy or sx, sz or sx]); m[:3, 3] = (x, y, z); return m
lin = lambda *c: tuple(x**2.2 for x in c)
#        horizon                 zenith                  sunlight               water                day  sun direction   fog
DAWN = (lin(1., .74, .60), lin(.62, .56, .80), (1.25, .72, .46), lin(.42, .30, .45), .9, (.35, .16, .92), .0085)
NOON = (lin(1., .90, .82), lin(.22, .62, .84), (1.5, 1.32, 1.12), lin(.06, .52, .58), 1., (-.55, .62, -.55), .0060)
DUSK = (lin(1., .42, .36), lin(.34, .14, .46), (1.5, .50, .30), lin(.26, .06, .26), .75, (-.42, .12, .90), .0075)
NITE = (lin(.36, .20, .55), lin(.03, .03, .16), (.42, .46, 1.0), lin(.03, .03, .13), .0, (.45, .50, -.74), .0085)
DUSKF = (*DUSK[:2], (1.9, .86, .56), DUSK[3], .75, (-.50, .34, -.80), .0075)
MORN = (lin(1., .80, .68), lin(.36, .58, .86), (1.7, 1.25, .95), lin(.16, .40, .50), 1., (.45, .42, -.78), .006)
def mixl(a, b, x): return tuple(tuple(lp(p, q, x) for p, q in zip(u, v)) if isinstance(u, tuple) else lp(u, v, x) for u, v in zip(a, b))
class S(Base):
    def __init__(s, *a):
        super().__init__(*a); c = s.c; P = lambda v, f: c.program(vertex_shader=v, fragment_shader=f); s.m, s.b, s.k, s.w, s.po = P(MV, MF), P(BV, BF), P(VS, SF), P(WV, WF), P(VS, PF)
        z = np.load(f'{s.A}/logo/logo3d.npz'); V = z['V'].astype('f4'); s.cen = z['C']; s.lh = float(z['h']); s.li = np.floor(V[:, 6]+.5).astype(int) if set(np.unique(np.round(V[:, 6]))) >= set(range(5)) else np.floor(V[:, 7]+.5).astype(int)
        s.L = []
        for i in range(5):
            q = V[s.li == i][:, :6].copy(); q[:, :3] -= [s.cen[i][0], 0, 0]; s.L.append(c.vertex_array(s.m, [(c.buffer(q.astype('f4').tobytes()), '3f 3f', 'p', 'n')]))
        s.y0 = V[:, 1].min(); s.y1 = V[:, 1].max(); q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); s.bq = c.vertex_array(s.b, [(q, '2f', 'p')]); s.wq = c.vertex_array(s.w, [(q, '2f', 'p')]); s.kq = c.vertex_array(s.k, []); s.pq = c.vertex_array(s.po, [])
        T = lambda w, h, n=4: c.texture((w, h), n, dtype='f2'); W, H = s.W, s.H; s.ms = c.framebuffer([c.renderbuffer((W, H), 4, samples=4, dtype='f2')], c.depth_renderbuffer((W, H), samples=4)); s.hd = T(W, H); s.hf = c.framebuffer([s.hd]); s.rt = T(W//2, H//2); s.rf = c.framebuffer([s.rt], c.depth_renderbuffer((W//2, H//2))); s.out = c.simple_framebuffer((W, H), 3); s.sm = c.depth_texture((1536, 1536)); s.sm.compare_func = ''; s.sf = c.framebuffer([], s.sm)
    @lru_cache(None)
    def ph(s, n):
        a = np.asarray(s.img(n, 1400)).astype('f4')/255; a = a.copy(); a[..., :3] *= a[..., 3:]; return s.tex((a*255).astype('u1')), a.shape[1]/a.shape[0]
    @lru_cache(None)
    def tx(s, w, f='ArchivoExpBlack', tr=0): im = s.textim(w, f, tr); return s.tex(np.asarray(im)), im.width/im.height
    def draw(s, items, VP, eye, m, **sc):
        for it in items:
            if it[0] == 'L':
                _, i, M, col, gl = it; setu(s.m, VP=tuple(VP.T.ravel()), M=tuple(M.T.ravel()), eye=tuple(eye), col=col, glow=gl, mir=m, sh=0, **sc); s.L[i].render()
            else:
                _, tx, M, col, gl, mk, lays = it; tx.use(1); setu(s.b, VP=tuple(VP.T.ravel()), M=tuple(M.T.ravel()), eye=tuple(eye), tx=1, sh=0, mask=mk, glow=gl, mir=m, **sc)
                for j in range(lays): f = j == 0; setu(s.b, lay=j*1., col=col if f else tuple(.42*x for x in col), shade=1. if f else .4); s.bq.render(moderngl.TRIANGLE_STRIP)
    def shoot(s, t, eye, tgt, fov, items, lk, rip=(0, 0, 0, 0), roll=0., fade=1., flash=0., fc=(1, .8, .7), focus=None):
        c = s.c; eye = np.array(eye, 'f8'); cH, cT, cS, cW, day, sun, fogd = lk; sun = np.array(sun)/np.linalg.norm(sun); c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.BLEND); f = np.array(focus if focus is not None else tgt, 'f8'); f[1] = 2
        se = f+sun*60; SR = look(se, f); X = 26.; O = np.diag([1/X, 1/X, 1/60, 1.]); O[2, 3] = -1.; SV = O@view(SR, se); cs = dict(cH=cH, cT=cT, cS=cS, cW=cW, day=day, sun=tuple(sun), fogd=fogd, tm=t, SV=tuple(SV.T.ravel()))
        s.sf.use(); s.sf.clear(depth=1.); c.disable(moderngl.CULL_FACE); s.rt.use(0); s.draw(items, SV, se, 1., **cs); s.sm.use(0)
        R = look(eye, tgt, roll); PR = persp(fov, s.asp); PR[0, 2] += s.jit[0]*2/s.W; PR[1, 2] += s.jit[1]*2/s.H; VP = PR@view(R, eye); Mi = np.diag([1., -1, 1, 1])
        for fb, V, m, W, H in ((s.rf, VP@Mi, 1., s.W//2, s.H//2), (s.ms, VP, 1., s.W, s.H)):
            fb.use(); fb.clear(0, 0, 0, 1, depth=1.); c.disable(moderngl.DEPTH_TEST); setu(s.k, res=(W, H), R=tuple(R.ravel()), fov=fov, eye=tuple(eye), mir=1., sh=0, **cs); s.kq.render(moderngl.TRIANGLES, vertices=3); c.enable(moderngl.DEPTH_TEST)
            s.draw(items, V, eye*(1, -1, 1) if fb is s.rf else eye, m, **cs)
        s.rt.use(2); setu(s.w, VP=tuple(VP.T.ravel()), eye=tuple(eye), res=(s.W, s.H), rf=2, sh=0, rip=rip, mir=1., **cs); s.wq.render(moderngl.TRIANGLE_STRIP)
        c.copy_framebuffer(s.hf, s.ms); s.hd.build_mipmaps(); s.out.use(); c.disable(moderngl.DEPTH_TEST); s.hd.use(0); setu(s.po, a=0, res=(s.W, s.H), tm=t, fade=fade, flash=flash, fc=fc, sat=1.12); s.pq.render(moderngl.TRIANGLES, vertices=3)
        return np.frombuffer(s.out.read(components=3, alignment=1), 'u1').reshape(s.H, s.W, 3)[::-1]
    def let(s, i, x, y, z, h, col=(.95, .90, .86), ry=0., rx=0., rz=0., gl=0., d=2.2):   # y is where the foot of the letter stands
        k = h/s.lh; M = TR(x, y, z, k, k, ry, rx, rz, k*d)@TR(0, -s.y0, 0); return ('L', i, M, col, gl)
    def word(s, x, y, z, h, **k):
        q = h/s.lh; per = k.pop('per', None); ry = k.pop('ry', 0.); r = []
        for i in range(5): dx = s.cen[i][0]*q; a = per(i) if per else {}; r.append(s.let(i, x+dx*math.cos(ry)+a.pop('dx', 0), y+a.pop('dy', 0), z-dx*math.sin(ry), h, **{**k, 'ry': ry+a.pop('ry', 0), **a}))
        return r
    def her(s, n, x, z, h, eye, y=0., sink=.30, gl=0., turn=1.):          # she always faces the camera, standing in the water
        t, a = s.ph(n); ry = math.atan2(x-eye[0], z-eye[2])*turn; return ('B', t, TR(x, y+h*(.5-sink), z, h*a/2, h/2, ry), (1, 1, 1), gl, 0., 1)
    def sign(s, w, x, y, z, h, col, ry=0., d=10, f='ArchivoExpBlack', tr=0, anchor=0., gl=0.): t, a = s.tx(w, f, tr); M = TR(x, y+h*.36, z, h*a/2, h/2, ry, sz=h*.022); return ('B', t, M@TR(-anchor, 0, 0) if anchor else M, col, gl, 1., d)
PE, WH, HO, DK, AQ = (1., .36, .20), (.95, .88, .82), (.95, .05, .10), (.05, .02, .07), (.05, .55, .55)
def film(s, t):
    n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 15 or 16 <= n < 24 or 28 <= n < 30; k = math.exp(-v/.12) if on else 0.; rip = lambda x, z, a=.5: (x, z, .5+v*16, a*math.exp(-v/.22) if on else 0.)
    if n < 4:                                                            # dawn: a low flight over the water, five shapes on the horizon
        p = n/4; e = (lp(-6, 0, p), lp(.5, 2.2, ss(0, 1, p)), lp(-34, -15, p)); I = s.word(0, lp(-6.4, 0, ss(.12, .95, p)), 4, 6.2, col=WH, per=lambda i: dict(dy=-1.6*(1-ss(.2+.12*i, .55+.12*i, p))*(i+1))); return s.shoot(t, e, (0, lp(1.6, 3., p), 6), .52, I, DAWN, fade=ss(0, 1.2, t))
    if n < 8:
        q = (n-4)/4; a = lp(-.75, .55, q); e = (17*math.sin(a), 1.2+1.4*q, 4-17*math.cos(a)); rise = lambda i: back((t-4*BAR-i*B)/.7)
        I = s.word(0, 0, 7, 6.2, col=WH, per=lambda i: dict(dy=.35*k*((i+bt) % 2)))+[s.her('p12', 0, 1.2, 10.5, e, y=-9*(1-back((n-5)/.6)) if n > 5 else -20, sink=.36)]
        return s.shoot(t, e, (0, 3.6, 4), .50, I, mixl(DAWN, NOON, ss(.55, 1, q)), rip(0, 1.2))
    if n < 12:                                                           # noon: the results, as signs planted in the sea
        i = min(int((n-8)/(4/3)+1e-6), 2); q = (n-8-i*4/3); ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; T = q*BAR; e = (sd*lp(-2.6, -.6, q/1.33), 2.2, -11.5+.8*q); c = ((HO, DK), (PE, HO), (AQ, DK))[i]; I = [s.her(ph, sd*5.0, .6, 9.6, e, y=-9*(1-back(T/.5)), sink=.42)]; H = 2.7 if len(big) == 1 else 2.25
        for j, w in enumerate(big): a = s.tx(w)[1]; hw = H*a/2; y = (2.3 if len(big) == 1 else 3.55-1.95*j)-6*(1-back((T-.25-.2*j)/.45)); I.append(s.sign(w, -sd*(7.4-hw), y, 1.2, H, c[0], ry=-sd*.12))
        for j, (w, h) in enumerate(((l1, .62), (l2, .50))): a = s.tx(w, 'ArchivoExpSemi', 12)[1]; h = min(h, 9.0/a); I.append(s.sign(w, -sd*(7.4-h*a/2), (1.45 if len(big) == 1 else 1.0)-.66*j-4*(1-back((T-.6-.15*j)/.45)), .6, h, c[1], ry=-sd*.12, d=4, f='ArchivoExpSemi', tr=12))
        return s.shoot(t, e, (sd*lp(-.5, .2, q/1.33), 2.75, 2), .47, I, NOON, rip(sd*4.6, 0, .35))
    if n < 15:                                                           # one place a beat, flying down the avenue
        m0 = (n-12)*4; f = m0-int(m0+1e-6); m = int(m0+1e-6)+max(f, 0)**5 if m0 < 10 else 10+(m0-10)*.10; z = m*11.; I = []
        for j in range(max(int(m)-1, 0), min(int(m)+5, 12)):
            w = PLACES[min(j, 10)]
            if j == 11: continue
            a = s.tx(w)[1]; h = min(12.5/a, 3.2)*(1.25 if j == 10 else 1); up = back((m-j+1.15)/.9); I.append(s.sign(w, (1.6 if j % 2 else -1.6)*(j != 10), 1.0+(j % 3)*.4-5*(1-up), j*11.+10, h, (HO, WH, AQ, PE, DK)[j % 5] if j < 10 else HO, ry=(-.16 if j % 2 else .16)*(j != 10)))
        zz = z+1.1*(m0-int(m0+1e-6))*(m0 < 10); e = (1.3*math.sin(m*1.57), 2.9+.5*math.sin(m), zz+.8); p = (n-12)/3; return s.shoot(t, e, (e[0]*.5, 2.6, zz+12), .56, I, mixl(NOON, DUSK, ss(.2, 1, p)), roll=.05*math.sin(m*1.57+.7), focus=(0, 0, zz+18))
    if n < 16:                                                           # looking up as one letter falls towards us
        p = u/BAR; e = (0, .6, -12.5); I = [s.let(2, 0, 0, 0, 8.5, col=WH, rx=-1.25*ss(.25, 1, p)**2.2, d=2.5)]; return s.shoot(t, e, (0, 4.2, 0), .56, I, DUSKF, fade=1-ss(.93, .985, p))
    if n < 20:                                                           # drop: the giants at sunset
        q = n-16; T = q*BAR; a = lp(.62, -.62, q/4); r = lp(19, 16, q/4); e = (r*math.sin(a), 1.0+2.4*q/4, 1-r*math.cos(a)); g = int(q); P = ('p12', 'p09', 'p02', 'p12')[g]; dp = -11*(1-back((q-g)*BAR/.38)) if g or 1 else 0
        I = s.word(0, 0, 0, 4.2, col=(WH, PE, WH, HO)[g], per=lambda i: dict(dy=-6*(1-back((T-.05*i)/.4))+1.1*k*((i+bt) % 2), rz=.06*k*(-1)**(i+bt)))+[s.her(P, 0, 4.2, 17.5, e, y=dp*1.4, sink=.36)]
        return s.shoot(t, e, (0, 5.0, 2), .58, I, DUSKF, rip(0, 0, .9), flash=.75*math.exp(-T/.13), fc=(1.1, .6, .42))
    if n < 22:                                                           # a corridor of letters, she waits at the far end
        q = n-20; T = q*BAR; z = 17.*q; I = []
        for j in range(int(z//6), int(z//6)+9): sd = -1 if j % 2 else 1; hp = .9*k*((j+bt) % 2); I.append(s.let(j % 5, sd*8.2, hp-7*(1-back((z+42-j*6)/9)), j*6.+3, 7.2, col=(HO, WH, PE)[j % 3], ry=sd*.62, d=2.6))
        e = (.8*math.sin(T*1.4), 2.3, z-3); I.append(s.her('p09' if q < 1 else 'p00', 0, z+8.5-1.5*(q % 1), 9.0, e, sink=.40, y=-8*(1-back((q % 1)*BAR/.35)))); return s.shoot(t, e, (0, 3.1, z+12), .60, I, DUSKF, roll=.07*math.sin(T*1.4), focus=(0, 0, z+14))
    if n < 24:                                                           # she turns up in the middle, the letters circle her
        q = n-22; T = q*BAR; g = int(q); e = (0, 2.2+1.6*q, -16.5+1.2*q); I = [s.her(('p12', 'p10')[g], 0, 1, 15.5, e, y=-12*(1-back((q-g)*BAR/.38)), sink=.40)]
        for j in range(10): a = j/10*TAU-T*.42; I.append(s.let(j % 5, 9.5*math.sin(a), 1.3*k*((j+bt) % 2), 9.5*math.cos(a)*.95+2, 3.0 if math.cos(a) < 0 else 4.4, col=(WH, HO)[j//5], ry=a+math.pi if math.cos(a) < 0 else a*0, d=2.5))
        return s.shoot(t, e, (0, 4.4, 0), .56, I, mixl(DUSKF, (*NITE[:5], DUSKF[5], NITE[6]), ss(1.0, 2, q)), rip(0, 1, .9))
    if n < 28:                                                           # night: still water, close to her
        q = n-24; g = 0 if q < 2 else 1; w = q-2*g; sd = 1-2*g; e = (sd*lp(-2.3, -1.2, w/2), 2.5, lp(-7.6, -6.6, w/2)); p = ss(3, 4, q); I = [s.her(('p12', 'p09')[g], sd*1.7, 0, 9.8, e, sink=.50, gl=.05)]+s.word(-sd*3, -.4-5*p, 17, 7.5, col=(.55, .5, .8), gl=.35)
        return s.shoot(t, (e[0], e[1]+5*p*p, e[2]-6*p*p), (sd*lp(.1, .5, w/2), 2.55+1.*p, 2), .47, I, NITE, rip(sd*1.7, 0, 0.), fade=1-ss(3.94, 3.99, q))
    if n < 30:                                                           # sunrise at once: all five
        q = n-28; T = q*BAR; e = (lp(-4.5, 4.5, ss(0, 2, q)), 1.5+.5*q, lp(-17, -13.5, q/2)); I = s.word(0, 0, -2.6, 2.7, col=HO, per=lambda i: dict(dy=-4*(1-back((T-.04*i)/.35))+.7*k*((i+bt) % 2)))
        for j, (P, x, z, h) in enumerate((('p10', -8.6, 5, 14.0), ('p02', 8.6, 5, 14.0), ('p00', -4.7, 3.4, 15.0), ('p09', 4.7, 3.4, 15.0), ('p12', 0, 1.8, 16.5))): I.append(s.her(P, x, z, h, e, y=-12*(1-back((T-.07*j)/.45))+.12*k, sink=.32))
        return s.shoot(t, e, (0, 4.7, 0), .56, I, MORN, rip(0, -2, .8), flash=.75*math.exp(-T/.13), fc=(1.1, .78, .62))
    q = n-30; I = s.word(0, -7.5*ss(1.15, 1.95, q), 4, 6.2, col=WH); return s.shoot(t, (0, 2.2-.6*q, -13-5*q), (0, 3., 6), .50, I, mixl(MORN, (*DAWN[:5], MORN[5], DAWN[6]), ss(0, 1.4, q)), rip=(0, 4, q*BAR*9+.5, .6*math.exp(-q)), fade=1-ss(1.45, 1.95, q))
def run(s, t):
    a = np.zeros((s.H, s.W, 3), 'u2')
    for i, j in enumerate(((-.33, -.17), (0., .33), (.33, -.0))): s.jit = j; a += film(s, min(max(t+(i-.6)*.0055, math.floor(t/B+1e-6)*B), 59.999))
    return (a//3).astype('u1')
if __name__ == '__main__': main(S, run)
