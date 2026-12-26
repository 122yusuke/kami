"""RIOT: black, white and one red; a room whose walls are screens. 172 BPM, 43 bars. python3 riot.py <assets> <out>"""
from club import *
B, BAR = 60/172, 240/172
# inside a long box: every wall is an LED screen
ROOM = GL+'''uniform sampler2D tx;uniform mat3 R;uniform vec3 eye,ink,bg;uniform float asp,mode,sc,sp,led,kk,fov,far;uniform vec2 hs;
float art(vec2 p,float w){float row=floor(p.y);vec2 q=vec2(p.x+sp*(mod(row,2.)*2.-1.),fract(p.y));
 if(mode<.5){float X=mod(q.x,asp*1.12)/asp;return X>1.?0.:texture(tx,vec2(X,(.92-q.y)/.84)).r*step(.08,q.y)*step(q.y,.92);}
 if(mode<1.5)return step(.5,fract(p.x*.45+p.y*.45+sp));
 if(mode<2.5){vec2 c=floor(p*vec2(1.2,2.4));return step(.62,H(c+floor(sp*2.)));}
 return smoothstep(.06,.03,abs(fract(p.x*.5+sp*.5)-.5));}
void main(){vec2 s=scr();vec3 d=normalize(R*vec3(s*2.*fov,1.));vec3 inv=1./d;vec3 a=(vec3(-hs,-1e3)-eye)*inv,b=(vec3(hs,1e3)-eye)*inv;vec3 m=max(a,b);float t=min(m.x,m.y);vec3 p=eye+d*t;float bk=(eye.z+far-eye.z)/d.z;vec2 uv;float w=0.;if(bk>0.&&bk<t){t=bk;p=eye+d*t;uv=p.xy;w=2.;}else if(m.x<m.y){uv=vec2(p.z*sign(d.x),p.y);w=1.;}else uv=vec2(p.x,p.z);
 vec2 g=uv*sc;vec2 px=uv*led;vec2 c=(floor(px)+.5)/led*sc;float fw=length(fwidth(px));float near=smoothstep(.75,.25,fw);float v=mix(art(g,w),art(c,w),near);vec2 f=fract(px)-.5;float dot_=mix(.62,smoothstep(.46,.30,length(f))*1.35,near);
 vec3 k=mix(bg,ink,v)*dot_;float edge=min(abs(abs(p.x)-hs.x),abs(abs(p.y)-hs.y));if(w<1.5){float e2=(m.x<m.y)?hs.y-abs(p.y):hs.x-abs(p.x);k*=smoothstep(.0,.03,e2);k+=ink*.9*smoothstep(.028,.0,abs(e2-.012));}
 float fog=exp(-t*.16);if(w<.5&&d.y<0.)k*=.55;o=vec4(k*fog*(1.+.35*kk),1);}'''
LED = GL+'''uniform sampler2D a;uniform float cell,mixv,gain,soft;uniform vec3 lo,hi;uniform vec4 box;void main(){vec2 s=scr();vec4 c0=texelFetch(a,ivec2(gl_FragCoord.xy),0);if(s.x<box.x||s.x>box.z||s.y<box.y||s.y>box.w){o=c0;return;}vec2 p=gl_FragCoord.xy/res.y/cell;vec2 c=(floor(p)+.5)*cell*res.y/res;vec3 v=textureLod(a,c,log2(cell*res.y*.7)).rgb;float l=dot(v,vec3(.3,.6,.1))*gain;l=smoothstep(soft,1.,l);vec2 f=fract(p)-.5;float r=.12+.38*sqrt(clamp(l,0.,1.));float d=smoothstep(r,r-.14,length(f));o=vec4(mix(c0.rgb,(mix(lo,hi,l)*(.35+1.1*l)*d),mixv),1);}'''
CUT = GL+'''uniform sampler2D a;uniform float amt,seed,rows,inv,split,keep;uniform vec2 fc;void main(){vec2 u=gl_FragCoord.xy/res;float y=floor(u.y*rows);float w=H(vec2(y,seed));float off=(H(vec2(y+7.,seed*1.7))-.5)*step(.45,w)*amt;vec2 s=scr();vec2 fq=s-fc;off*=1.-keep*smoothstep(.42,.24,length(fq*vec2(1.,.95)));u.x=fract(u.x+off);vec3 c=vec3(texture(a,u+vec2(split,0)).r,texture(a,u).g,texture(a,u-vec2(split,0)).b);o=vec4(mix(c,max(1.-c,0.),inv),1);}'''
RECT = GL+'uniform vec4 box;uniform vec3 col;uniform float alpha,sk;void main(){vec2 s=scr();s.x-=s.y*sk;if(s.x<box.x||s.x>box.z||s.y<box.y||s.y>box.w)discard;o=vec4(col*alpha,alpha);}'
RED, WH, BK = (1.35, .035, .02), (1.25, 1.25, 1.25), (.004, .004, .005)
BW = dict(sat=0., expo=1.05, key=(1.05, 1.05, 1.05), fill=(.30, .30, .30), ky=1.3, la=(1, .3), lb=(-1, .3))
class S(Club):
    def __init__(s, *a): super().__init__(*a, room=ROOM, led=LED, cut=CUT, rect=RECT)
    def rect(s, x0, y0, x1, y1, c, a=1., sk=0.): s.go('rect', box=(x0, y0, x1, y1), col=c, alpha=a, sk=sk)
    def room(s, z, mode=0, ink=RED, bg=BK, sc=1.6, sp=0., x=0., y=0., yaw=0., pitch=0., roll=0., k=0., word='LOGO', fov=.62, hs=(1.0, .62), far=9.):
        im = 'LOGO' if word == 'LOGO' else word; t, a = (s.tt('LOGO') if im == 'LOGO' else s.tt(im, 'ArchivoExpBlack', 0)); t.use(0); cy, sy = math.cos(yaw), math.sin(yaw); cp, sp_ = math.cos(pitch), math.sin(pitch); cr, sr = math.cos(roll), math.sin(roll); R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])@np.array([[1, 0, 0], [0, cp, -sp_], [0, sp_, cp]])@np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
        s.go('room', tx=0, R=tuple(R.T.ravel()), eye=(x, y, z), ink=ink, bg=bg, asp=a, mode=float(mode), sc=sc, sp=sp, led=34., kk=k, fov=fov, hs=hs, far=far)
    def bw(s, n, x, y, h, rim=RED, k=0., **q): w = .55 if n == 'p10' else .8 if n == 'p02' else 1.; s.her(n, x, y, h, **{**BW, 'expo': 1.05*w, 'ra': mul(rim, 1.7*w+k), 'rb': mul(rim, 1.0*w+k), **q})
    def big(s, w, x, y, W, H, c, **k): s.black(w, x, y, s.fit(w, W, H), c0=c, **k)
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; st = int(u/(B/4)+1e-6) % 16
    on = 6 <= n < 19 or 20 <= n < 32 or 36 <= n < 42; hits = [h*B/4 for h in ((0, 10) if on else ())]; k = max([math.exp(-(u-h)/.11) for h in hits if u >= h-1e-6] or [0.]); sn = max([math.exp(-(u-h*B/4)/.10) for h in (4, 12) if on and u >= h*B/4-1e-6] or [0.]); s.begin(BK); G = dict(bloom=.45, vig=.8, thr=.9)
    if n < 6:                                                            # rows of the screen wake up and she is on it
        q = n/6; s.bw('p12', 0, .06, lp(2.5, 2.15, q), expo=.95, ra=(.3, .3, .3), rb=(.2, .2, .2)); cell = lp(.060, .0125, ss(.08, .9, q)); s.fx('led', cell=cell, mixv=1., gain=1.5, soft=.03, lo=(.25, .0, .0), hi=WH if n >= 3 else RED, box=(-9, lp(.5, -.5, ss(.02, .36, q)), 9, .5)); y = lp(.5, -.5, ss(.02, .36, q)); s.rect(-9, -9, 9, y, BK); s.rect(-9, y, 9, y+.006, WH, .8 if y > -.5 else 0.); a = .22 if n >= 4 else 0.
        if n >= 4: s.fx('cut', amt=.12*math.exp(-(u % (2*B))/.10), seed=bt//2, rows=26., inv=0., split=.004*math.exp(-(u % (2*B))/.10), keep=1., fc=(0, .05))
        return s.end(**G, fade=ss(0, .2, t)*(1-ss(5.9, 5.97, n)))
    if n < 10:                                                           # the name as wide as the wall, scrolled past in bands
        T = t-6*BAR; g = b-6; bg, fg = (BK, WH) if g % 2 == 0 else (RED, BK); s.rect(-9, -9, 9, 9, bg)
        for i in range(-1, 5): d = 1 if i % 2 else -1; W = .235*s.tt('LOGO')[1]*1.06; off = (T*.62*d) % W; [s.black('LOGO', -W*1.5+off+j*W, .375-.25*i, .205*(1+.0*k), c0=fg if i != 1 or g % 2 else RED) for j in range(4)]
        if g >= 1: e = back((t-7*BAR)/.28); s.bw('p12', 0, .13-(1-e)*.9, 1.62+.03*T, k=.5*k, rim=WH if g % 2 else RED, sweep=9.)
        s.fx('cut', amt=.10*sn, seed=bt, rows=18., inv=0., split=.004*sn, keep=1., fc=(0, .13)); return s.end(**G)
    if n < 16:                                                           # results
        i = min(int((n-10)/2+1e-6), 2); T = t-(10+2*i)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; bg, c, c2 = ((BK, RED, WH), (WH, BK, RED), (RED, WH, BK))[i]; s.rect(-9, -9, 9, 9, mul(bg, .9)); e = eo(T, 12); s.rect(sd*.18 if sd > 0 else -9, -9, 9 if sd > 0 else -.18, 9, (RED, RED, BK)[i], sk=.18); s.bw(ph, sd*(.47+.6*(1-e)), .15, 1.62+.04*T, rim=(WH, BK, RED)[i], k=.3*k); H = .36 if len(big) == 1 else .27
        for j, w in enumerate(big): f = eo(T-.04-.10*j, 14); s.black(w, -sd*(.84+1.2*(1-f)), (.14 if len(big) == 1 else .29-.30*j)+.004*k, s.fit(w, 1.02, H*1.4), c0=c, anchor=-sd)
        y = -.12 if len(big) == 1 else -.22
        for j, (w, h, q) in enumerate(((l1, .054, c2), (l2, .042, c2))): h = s.fit(w, .90, h); s.black(w, -sd*.84, y-.066*j, h, c0=(WH, BK, WH)[i], anchor=-sd, wipe=ss(.22+.08*j, .5+.08*j, T)*1.05)
        s.fx('cut', amt=.16*math.exp(-T/.09)+.05*sn, seed=bt, rows=22., inv=0., split=.003*sn, keep=1., fc=(sd*.47, .13)); return s.end(**G)
    if n < 19:                                                           # places, wall to wall
        m = (n-16)*4; j = min(int(m+1e-6), 10); q = t-(16*BAR+j*B); w = PLACES[j]; bg, c = ((BK, WH), (BK, RED))[(j//2) % 2] if j < 10 else (RED, WH); s.rect(-9, -9, 9, 9, bg); f = eo(q, 16); h = s.fit(w, 1.72, .60); r = int(1.1/(h*.80))+1
        for i in range(-r, r+1): a = 1. if i == 0 else .16; s.black(w, (1-f)*.5*(-1)**i, i*h*.80, h, c0=c, alpha=a)
        s.fx('cut', amt=.20*math.exp(-q/.05), seed=j, rows=14., inv=0., split=.004*math.exp(-q/.06), keep=0.); return s.end(**G)
    if n < 20:                                                           # all of it switches off, one strip left
        q = n-19; h = lp(.5, .002, ss(0, .45, q)); s.rect(-9, -h, 9, h, WH, 1.-.0*q); s.rect(-lp(9, .0, ss(.45, .8, q)), -.0, 0, 0, BK); s.black('LOGO', 0, 0, .33, c0=BK, cut=(-9, -h, 9, h)); w = lp(1., 0., ss(.5, .8, q)); s.rect(-9, -9, -w, 9, BK); s.rect(w, -9, 9, 9, BK); return s.end(**G, gain=.8, fade=1-ss(.82, .86, q))
    if n < 32 or 36 <= n < 42:                                           # drops
        second = n >= 36; g = b-36 if second else b-20; g2 = g//2 if not second else g//2; T = t-(36 if second else 20)*BAR; TT = u+(g % 2)*BAR; q = TT/(2*BAR); e = back(TT/.26); d = 1 if g2 % 2 else -1
        if second:                                                       # all five in the room
            m = (0, 1, 3)[g2]; s.room(T*3.0, m, (RED, WH, RED)[g2], sp=T*(.8 if m == 0 else 1.6), k=k, sc=1.5 if m == 0 else 2.2, roll=.05*math.sin(T*1.1)); zz = 1+.012*T
            for i, (P, x, h, y) in enumerate((('p10', -.70, 1.06, .16), ('p04', .70, 1.06, .16), ('p02', -.37, 1.16, .185), ('p09', .38, 1.18, .185), ('p12', 0, 1.36, .20))): e3 = back((T-.06*i)/.32); s.bw(P, x*zz, y-(1-e3)*1.1+.008*k, h*zz, rim=RED if g2 != 1 else WH, k=.4*k, la=(1 if x >= 0 else -1, .4), lb=(-1 if x >= 0 else 1, .4))
            s.black('LOGO', 0, -.285, .28*(1+.03*k), c0=WH if g2 != 1 else RED, alpha=ss(.03, .1, T)); s.fx('cut', amt=.10*sn, seed=bt, rows=20., inv=0., split=.004*sn, keep=1., fc=(0, .13)); return s.end(**G, flash=.25*math.exp(-T/.10), fc=(1.2, .9, .9))
        kd = (0, 1, 2, 0, 3, 1)[g2]; P = ('p12', 'p02', 'p09', 'p00', 'p05', 'p11')[g2]
        if kd == 0:                                                      # the room, her in the middle of it
            m = (0, 0, 0, 2)[g2 % 4]; s.room(T*3.4, m, RED if g2 == 0 else WH, sp=T*.9, k=k, sc=1.6 if m == 0 else 1.8, yaw=.16*math.sin(T*.9), roll=.10*math.sin(T*.7)); s.bw(P, 0, .15+.006*k, 1.52*lp(1.2, 1, e)+.08*q, rim=RED, k=.6*k); s.black('LOGO', 0, -.30, .29*(1+.03*k), c0=WH if g2 == 0 else RED)
        elif kd == 1:                                                    # columns of the name running up and down beside her
            s.rect(-9, -9, 9, 9, RED if g2 == 1 else BK); W = .30*s.tt('LOGO')[1]*1.06
            for i in range(6):
                dd = 1 if i % 2 else -1; off = (TT*.85*dd+.05*k*dd) % W; [s.black('LOGO', -.76+.305*i, -W*1.5+off+j*W, .27, rot=math.pi/2, c0=(BK if g2 == 1 else (WH if i % 2 else RED))) for j in range(4)]
            s.bw(P, .0, .12, 1.9*lp(1.15, 1, e)+.08*q, rim=WH if g2 == 1 else RED, k=.5*k)
        elif kd == 2:                                                    # split screen; halves slide on every bar
            off = (1-eo(u, 12))*.5
            s.rect(-9, -9, 0, 9, WH); s.bw(P, -.445, .12-off, 1.75+.05*q, rim=RED, cut=(-9, -9, 0, 9)); s.rect(0, -9, 9, 9, RED); s.bw('p12' if g % 2 else 'p00', .445, .12+off, 1.75+.05*q, rim=WH, cut=(0, -9, 9, 9)); s.rect(-9, -.36+.0, 9, -.13, BK, sk=0.); W = .19*s.tt('LOGO')[1]*1.10; o2 = (TT*.9) % W; [s.black('LOGO', -W*1.5+o2+j*W, -.245, .165, c0=WH) for j in range(5)]
        else:                                                            # a wall of her on LED, her in front of it
            s.bw(P, -.05, .02, 3.2, rim=WH, expo=.95); s.fx('led', cell=.020, mixv=1., gain=1.4, soft=.05, lo=(.3, .0, .0), hi=RED, box=(-9, -9, 9, 9)); s.bw(P, .0, .15, 1.55*lp(1.18, 1, e)+.08*q, rim=WH, k=.5*k); s.black('LOGO', 0, -.30, .29*(1+.03*k), c0=WH)
        s.fx('cut', amt=(.12 if kd != 2 else .03)*sn+.25*math.exp(-TT/.05)*(g2 > 0), seed=bt, rows=20., inv=0., split=.004*sn, keep=1., fc=(0, .13) if kd != 2 else (9., 9.)); return s.end(**G, flash=.25*math.exp(-T/.10) if T < .8 else 0., fc=(1.2, .9, .9))
    if n < 36:                                                           # break: one screen in the dark, coming closer
        T = t-32*BAR; q = T/(4*BAR); s.bw('p12', 0, .07, lp(1.75, 2.2, q), rim=(.35, .35, .35), expo=1.05); s.fx('led', cell=.0085, mixv=1-ss(.45, .72, q), gain=1.6, soft=.02, lo=(.2, 0, 0), hi=mul(WH, .9), box=(-9, -9, 9, 9)); return s.end(**{**G, 'vig': 1.6}, fade=min(ss(0, .2, T+.02), 1-ss(.95, .985, q)))
    q = n-42; T = t-42*BAR; s.rect(-9, -9, 9, 9, RED); s.black('LOGO', 0, 0, .36*(1+.03*math.exp(-T/.1)), c0=WH); s.fx('cut', amt=.25*math.exp(-T/.07)+.5*ss(.62, .72, q), seed=int(T*18), rows=16., inv=0., split=.002, keep=0.); return s.end(**G, fade=1-ss(.70, .74, q))
if __name__ == '__main__': main(S, film)
