"""MIRROR BALL: a thousand small mirrors, spots of light crossing the room and her. 124 BPM, 31 bars. python3 mirror.py <assets> <out>"""
from club import *
B, BAR = 60/124, 240/124
FB = 'float fb(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*N(p);p=p*2.03+vec2(3.1,1.7);a*=.5;}return v;}\n'
ENV = '''uniform vec3 ca,cb;uniform float hit;vec3 env(vec3 d){float a=atan(d.x,d.z);vec3 c=mix(ca,cb,.5+.5*sin(a*2.+tm*.5))*(.05+.10*smoothstep(-.6,.9,d.y));vec3 L[5]=vec3[5](vec3(-.75,.55,.40),vec3(.70,.62,.35),vec3(.1,.95,.3),vec3(-.95,-.10,.3),vec3(.92,-.25,.3));vec3 K[5]=vec3[5](ca*1.6,cb*1.6,vec3(1.5,1.4,1.35),cb*1.1,ca*1.1);for(int i=0;i<5;i++)c+=K[i]*pow(max(dot(d,normalize(L[i])),0.),14.)*1.7*hit;c+=vec3(1.)*pow(N(vec2(a*5.+2.,d.y*6.)),7.)*4.*hit;return c;}
'''
BALL = GL+ENV+'''uniform vec2 c;uniform float r,sp,rows,bright;void main(){vec2 p=(scr()-c)/r;float q=dot(p,p);if(q>1.02)discard;vec3 n=vec3(p,sqrt(max(0.,1.-q)));float la=asin(clamp(n.y,-1.,1.));float R=floor((la/3.14159+.5)*rows);float lc=((R+.5)/rows-.5)*3.14159;float m=max(3.,floor(rows*2.*cos(lc)));float lo=atan(n.x,n.z)+sp;float M=floor(lo/TAU*m);float mc=(M+.5)/m*TAU-sp;vec3 tn=vec3(cos(lc)*sin(mc),sin(lc),cos(lc)*cos(mc));float h=H(vec2(mod(M,m)+3.,R)),h2=H(vec2(R+9.,mod(M,m)));tn=normalize(tn+vec3(h-.5,h2-.5,0.)*.85);vec2 f=vec2(fract(lo/TAU*m)-.5,fract((la/3.14159+.5)*rows)-.5);
 vec3 lf=normalize(n-tn*dot(n,tn));vec3 rd=reflect(vec3(0,0,-1),normalize(tn+.05*(n-tn)));vec3 k=env(rd)*(.45+.8*h)+mix(ca,cb,h2)*(.10+.75*pow(h,3.))*hit*.7+vec3(1.,.95,1.)*pow(H(vec2(R*3.+1.,mod(M,m)+5.)),5.)*.9*hit;float w=max(fwidth(la/3.14159*rows),.001);float e=max(abs(f.x),abs(f.y));k*=mix(1.,.04,smoothstep(.44-w,.49,e)*smoothstep(1.,.25,w));k+=vec3(1.1,1.05,1.)*smoothstep(.985,.999,h*.5+.5*pow(max(rd.y,0.),2.))*3.*hit;k*=(.35+.65*n.z);float a=smoothstep(1.,1.-3./(r*res.y),sqrt(q));o=vec4(k*bright*a,a);}'''
# the light the ball throws: a turning net of soft spots; add = on walls, or multiply the picture
NET = '''uniform vec3 ca,cb;uniform float sp,k;uniform vec2 c;vec3 net(vec2 s){vec3 d=normalize(vec3((s-c)*1.25,.85));vec3 K=vec3(0);for(int j=0;j<2;j++){float J=float(j);float la=asin(d.y)*(9.+4.*J);float R=floor(la);float lo=(atan(d.x,d.z)+sp*(1.-.35*J)*(1.))*(9.+4.*J);float M=floor(lo);float h=H(vec2(M,R+J*31.));vec2 f=vec2(fract(lo)-.5,fract(la)-.5)-.32*(vec2(h,H(vec2(R,M+J)))-.5);f=rot(h*3.)*f;float e=length(max(abs(f)-vec2(.10,.07),0.));K+=mix(ca,cb,step(.5,H(vec2(M+4.,R))))*smoothstep(.12,.02,e)*step(.42,h)*(.35+.65*h)*(1.-.35*J);}return K;}
'''
WALL = GL+FB+NET+'''void main(){vec2 s=scr();float n=fb(s*2.+tm*.05);vec3 b=mix(ca,cb,smoothstep(-.8,.8,s.x+(n-.5)))*(.02+.10*n)*exp(-dot(s,s)*.9);o=vec4((b+net(s)*(.30+.35*n))*k,1);}'''
LIT = GL+NET+'''uniform sampler2D a;uniform float base;void main(){vec2 u=gl_FragCoord.xy/res;vec3 p=texture(a,u).rgb;vec3 l=net(scr()*1.05+.1);o=vec4(p*(base+l*k),1);}'''
RAYS = GL+FB+'''uniform vec2 c;uniform vec3 ca,cb;uniform float sp,k,r;void main(){vec2 q=scr()-c;float d=length(q);if(d<r*.98)discard;float a=atan(q.y,q.x);vec3 K=vec3(0);for(int j=0;j<2;j++){float J=float(j);float m=26.+16.*J;float x=(a+sp*(J<.5?.5:-.35))/TAU*m;float g=floor(x);float h=H(vec2(mod(g,m),J));float f=abs(fract(x)-.5);K+=mix(ca,cb,step(.5,H(vec2(mod(g,m)+3.,J))))*smoothstep(.30,.0,f)*step(.45,h)*h;}float sm=.2+1.4*pow(fb(scr()*2.3+vec2(tm*.1,-tm*.06)),1.5);o=vec4(K*sm*k*exp(-(d-r)*1.7)*.55,0);}'''
# the name, set in mirror tiles
TILE = GL+ENV+'''uniform sampler2D tx;uniform vec2 c;uniform float asp,h,cell,show,bright,tilt;void main(){vec2 s=scr()-c;vec2 g=floor(s/cell);vec2 cc=(g+.5)*cell;vec2 sz=vec2(asp,1.)+1.6;vec2 u0=vec2(s.x,-s.y)/h/sz+.5;if(u0.x<0.||u0.x>1.||u0.y<0.||u0.y>1.)discard;float d=texture(tx,u0).r*h;float al=smoothstep(-.0008,.0008,d);if(al<=0.)discard;float h1=H(g+3.),h2=H(g*1.7+11.);float on=smoothstep(h1*.75+.12*(cc.x/(asp*h)+.5),h1*.75+.12*(cc.x/(asp*h)+.5)+.10,show);if(on<=0.)discard;float fl=(1.-on)*5.;vec2 f=(s-cc)/cell;vec3 n=normalize(vec3((h1-.5)*.50+cc.x*1.1+.45*sin(cc.x*5.+tm*1.6)*tilt+fl,(h2-.5)*.50+cc.y*2.4+.30*sin(tm*1.1+cc.x*3.)*tilt,1.));vec3 rd=reflect(vec3(0,0,-1),n);vec3 k=env(rd)*(.8+.7*h2)+mix(vec3(.75,.72,.78),ca+.35,.35)*(.30+.45*h1);float w=1.5/(cell*res.y);float e=max(abs(f.x),abs(f.y));k*=mix(1.,.10,smoothstep(.46-w,.5,e));k=mix(k,k+vec3(1.1),smoothstep(.0042,.0012,d)*.75);k+=vec3(1.2)*pow(max(0.,sin(tm*(1.+2.*h1)+h2*40.)),40.)*step(.82,h1);o=vec4(k*bright*al*on,al*on);}'''
GLINT = GL+'''uniform vec4 G[12];uniform int nb;void main(){vec2 s=scr();float v=0.;for(int i=0;i<nb;i++){vec2 q=abs(s-G[i].xy);float z=G[i].z;v+=G[i].w*(exp(-q.x/z)*exp(-q.y*q.y*90000.)+exp(-q.y/z*1.3)*exp(-q.x*q.x*90000.)+.4*exp(-dot(q,q)/(z*z)*30.));}o=vec4(vec3(1.1,1.03,1.)*v,0);}'''
PK, BL, SI, RO, AQ, AM = (1.2, .12, .45), (.10, .22, 1.25), (1.0, .95, 1.05), (1.25, .40, .42), (.08, .85, 1.0), (1.25, .62, .16)
PAL = ((PK, BL), (RO, AM), (AQ, BL), (PK, SI))
class S(Club):
    def __init__(s, *a): super().__init__(*a, ball=BALL, wall=WALL, lit=LIT, rays=RAYS, tile=TILE, glint=GLINT)
    def ball(s, x, y, r, A, C, hit=1., rows=26, bright=1.): s.go('ball', c=(x, y), r=r, sp=s.t*.55, rows=float(rows), ca=A, cb=C, hit=hit, bright=bright)
    def wall(s, A, C, k=1., c=(0, .3)): s.go('wall', ca=A, cb=C, k=k, sp=s.t*.42, c=c)
    def lit(s, A, C, k=1.2, base=.75, c=(0, .3)): s.fx('lit', ca=A, cb=C, k=k, base=base, sp=s.t*.42, c=c)
    def rays(s, x, y, r, A, C, k=1.): s.go('rays', add=True, c=(x, y), r=r, ca=A, cb=C, sp=s.t*.9, k=k)
    def tiles(s, w, x, y, h, A, C, show=2., bright=1., cell=None, anchor=0., hit=1., fit=None):
        t, a = s.sd(w); h = min(h, fit/a) if fit else h; t.use(0); s.go('tile', tx=0, c=(x-anchor*h*a/2, y), asp=a, h=h, cell=cell or h*.066, show=show, bright=bright, tilt=1., ca=A, cb=C, hit=hit); return h
    def glints(s, L): L = L[:12]; s.go('glint', add=True, G=L+[(0., 0., 1., 0.)]*(12-len(L)), nb=len(L))
    def ballglints(s, x, y, r, k=1.): s.glints([(x+r*.8*(rnd(i, 1)*2-1)*.8, y+r*(rnd(i, 2)*2-1)*.65, .03+.05*rnd(i, 3), k*max(0, math.sin(s.t*(1.5+2*rnd(i, 4))+i*2.4))**10) for i in range(9)])
    def star(s, p, x, y, h, A, C, rim=1., **k): w = .5 if p == 'p10' else .85 if p == 'p02' else 1.; s.her(p, x, y, h, **{**dict(la=(1, .5), lb=(-1, .5), ra=mul(A, 1.7*rim*w), rb=mul(C, 1.7*rim*w), key=(1.0, .95, .98), fill=(.42, .36, .50), expo=.98*w, sat=.90), **k})
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 15 or 16 <= n < 24 or 26 <= n < 30; k = math.exp(-v/.15) if on else 0.; d = 1 if bt % 2 else -1; s.begin(); G = dict(bloom=.6, vig=.9)
    if n < 4:                                                            # a light finds the ball: close, then further and further back
        p = n/4; e = p*p*(3-2*p); r = math.exp(lp(math.log(.95), math.log(.175), e)); y = lp(-.62, .20, e); x = lp(.50, 0, e); h = ss(.05, 1.6, n); A, C = PAL[0]; s.wall(A, C, .9*ss(1.6, 3.6, n), c=(x, y)); s.rays(x, y, r, A, C, .9*ss(1.8, 3.4, n)); s.rect(x, y+r, r, h) if False else None; s.ball(x, y, r, A, C, hit=h, rows=26); s.ballglints(x, y, r, .8*h); return s.end(**G, fade=ss(0, .4, t))
    if n < 8:                                                            # it comes down over the name, which lights up tile by tile
        T = t-4*BAR; A, C = PAL[0]; y = .27+.008*k; s.wall(A, C, 1.+.5*k, c=(0, y)); s.rays(0, y, .165, A, C, 1.+.7*k); s.ball(0, y, .165, A, C, hit=1.+.35*k); s.ballglints(0, y, .165, 1.); s.tiles('LOGO', 0, -.13, .335*(1+.012*k), A, C, show=ss(0, 2.6, n-4)*1.15, bright=1.+.3*k)
        if n > 6: s.glints([(1.5*(rnd(i, bt//2)-.5), -.13+.26*(rnd(i, bt//2+7)-.5), .07, .8*math.exp(-(t-(bt//2)*2*B)/.25)) for i in range(5)])
        return s.end(**G)
    if n < 12:                                                           # results
        i = min(int((n-8)/(4/3)+1e-6), 2); T = t-(8+i*4/3)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; A, C = PAL[(0, 1, 2)[i]]; e = back(T/.34); s.wall(A, C, 1.1+.4*k, c=(-sd*.5, .4)); s.star(ph, sd*(.46+.5*(1-e)), .16, 1.54+.05*T, A, C, sweep=lp(-1., 1.3, ss(.3, 2, T))); s.lit(A, C, .6+.2*k, .92, c=(-sd*.5, .4)); H = .28 if len(big) == 1 else .205
        for j, w in enumerate(big): s.tiles(w, -sd*.80, .16 if len(big) == 1 else .30-.25*j, H, A, SI, show=ss(-.1+.08*j, .55+.08*j, T)*1.15, bright=1.25+.3*k, cell=.0145, fit=.98, anchor=-sd)
        y = -.07 if len(big) == 1 else -.13
        for j, (w, h, c) in enumerate(((l1, .052, (1.35, 1.3, 1.35)), (l2, .042, mul(tuple(.35+.75*z for z in A), 1.1)))): h = s.fit(w, .93, h); s.black(w, -sd*.80, y-.066*j, h, c0=c, anchor=-sd, wipe=ss(.3+.1*j, .7+.1*j, T)*1.05)
        return s.end(**G)
    if n < 15:                                                           # a place a beat
        j = min(int((n-12)*4+1e-6), 10); q = t-(12*BAR+j*B); w = PLACES[j]; A, C = PAL[j % 4]; sd = 1 if j % 2 else -1; s.wall(A, C, 1.6, c=(sd*.55, .30)); s.rays(sd*.58, .29, .13, A, C, 1.2); s.ball(sd*.58, .29, .13, A, C, hit=1.4, rows=22); s.tiles(w, 0, -.07, .30*(1+.05*q), A, C, show=ss(-.12, .10, q)*1.15, bright=1.5, cell=.0165, fit=1.62); return s.end(**G, ca=.002+.008*math.exp(-q/.06))
    if n < 16:                                                           # the light goes off; the ball turns alone
        q = n-15; A, C = PAL[0]; s.ball(0, .04, lp(.20, .34, q), A, C, hit=.9*(1-ss(.0, .7, q))+.05, rows=26); s.ballglints(0, .04, .3, .7*(1-q)); return s.end(**G, fade=1-ss(.80, .86, q))
    if n < 24 or 26 <= n < 30:                                           # drops
        second = n >= 26; b0 = 26 if second else 16; g = b-b0; T0 = t-b0*BAR; T = u; q = T/BAR; e = back(T/.28); A, C = PAL[g % 4]; fl = dict(flash=.28*math.exp(-T0/.12) if T0 < .8 else 0., fc=(1.2, .95, 1.1)); kind = 3 if second else (0, 1, 2, 0, 1, 2, 0, 1)[g]; P = ('p12', 'p02', 'p09', 'p05', 'p12', 'p00', 'p11', 'p04')[g]
        if kind == 3:
            s.wall(A, C, 1.3+.6*k, c=(0, .42)); s.rays(0, .40, .15, A, C, 1.3+.8*k); s.ball(0, .40, .15, A, C, hit=1.3); zz = 1+.012*T0
            for i, (p, x, h, y) in enumerate((('p10', -.70, 1.02, .09), ('p04', .70, 1.02, .09), ('p02', -.37, 1.12, .11), ('p09', .38, 1.14, .11), ('p12', 0, 1.28, .10))): e3 = back((T0-.06*i)/.34); s.star(p, x*zz, y-(1-e3)*1.1+.006*k, h*zz, A, C, rim=1.+.3*k, la=(1 if x >= 0 else -1, .5), lb=(-1 if x >= 0 else 1, .5), sweep=lp(-2, 2, q))
            s.lit(A, C, .5+.25*k, .92, c=(0, .42)); s.tiles('LOGO', 0, -.30, .27*(1+.02*k), A, C, bright=1.5+.4*k, show=ss(-.05, .3, T0)*1.15); return s.end(**G, **fl)
        if kind == 0:                                                    # her in front of the great ball
            z = lp(1.1, 1., e); s.wall(A, C, 1.2+.5*k, c=(0, .16)); s.rays(0, .16, .47*z, A, C, 1.5+.9*k); s.ball(0, .16, .47*z, A, C, hit=.85+.3*k, rows=34, bright=.8); s.star(P, 0, .13, 1.50*lp(1.16, 1, e)+.06*q, A, C, rim=1.2+.4*k, sweep=lp(-1.1, 1.3, q)); s.lit(A, C, .35+.2*k, .94, c=(0, .16)); s.tiles('LOGO', 0, -.33, .24*(1+.02*k), A, C, bright=1.5+.3*k)
        elif kind == 1:                                                  # a wall made of mirrors, her at the side
            sd = 1 if g < 4 else -1; s.wall(A, C, 1.5+.6*k, c=(-sd*.7, .5)); s.star(P, sd*.42, .13, 1.82*lp(1.14, 1, e)+.07*q, A, C, la=(-sd, .4), lb=(sd, .4), rim=1.2+.4*k, sweep=lp(-1.1, 1.3, q)); s.lit(A, C, .5+.25*k, .92, c=(-sd*.7, .5)); [s.tiles('LOGO', -sd*.41, .29-.27*i, .185, A, C, bright=(2.0 if (bt+i) % 3 == 0 else .6), cell=.0125) for i in range(3)]
        else:                                                            # three of her, a ball over each gap
            s.wall(A, C, 1.2+.5*k, c=(0, .4))
            for x in (-.30, .30): s.rays(x, .34, .085, A, C, .7+.5*k); s.ball(x, .34, .085, A, C, hit=1.4, rows=18)
            for i in range(3): c = (i-1)*.5927; e2 = back((T-.06*i)/.30); s.star((P, 'p12', 'p02')[(i+g//4) % 3], c, .11-(1-e2)*.8, 1.52+.05*q, *PAL[(g+i) % 4], rim=1.1+.4*k, sweep=lp(-1.1, 1.3, q), cut=(c-.40, -9, c+.40, 9))
            s.lit(A, C, .45+.25*k, .92, c=(0, .4)); s.tiles('LOGO', 0, -.30, .26*(1+.02*k), A, C, bright=1.5+.3*k)
        return s.end(**G, **fl)
    if n < 26:                                                           # break: slow silver spots over her
        T = t-24*BAR; p = T/(2*BAR); A, C = PAL[3]; s.wall(PK, SI, .55, c=(-.6, .5)); s.star('p12', .0, .06, 1.95+.05*T, SI, PK, rim=.6, expo=.92, sat=.55, sweep=lp(-1.3, 1.5, ss(.2, .95, p))); s.lit(SI, PK, .55, .72+.2*p, c=(-.6, .5)); return s.end(**{**G, 'vig': 1.2}, fade=min(ss(0, .25, T+.02), 1-ss(.95, .985, p)))
    q = n-30; T = t-30*BAR; A, C = PAL[0]; f = 1-ss(.62, .92, q); s.wall(A, C, 1.2*f, c=(0, .27)); s.rays(0, .27, .165, A, C, 1.2*f); s.ball(0, .27, .165, A, C, hit=1.1*f+.03); s.ballglints(0, .27, .165, f); s.tiles('LOGO', 0, -.13, .335, A, C, bright=1.3*f); return s.end(**G, flash=.10*math.exp(-T/.12), fc=(1.2, .95, 1.1), fade=1-ss(.84, .96, q))
if __name__ == '__main__': main(S, film)
