"""BLACK PRISM: black glass breaks, white light goes in and colour comes out. 148 BPM, 37 bars. python3 prism.py <assets> <out>"""
from club import *
B, BAR = 60/148, 240/148
SPEC = '''vec3 spec(float x){x=clamp(x,0.,1.);vec3 c=mix(vec3(1.2,.06,.03),vec3(1.15,.45,.03),smoothstep(0.,.2,x));c=mix(c,vec3(.95,.90,.08),smoothstep(.2,.36,x));c=mix(c,vec3(.06,.85,.30),smoothstep(.36,.52,x));c=mix(c,vec3(.03,.45,1.25),smoothstep(.52,.72,x));return mix(c,vec3(.45,.10,1.2),smoothstep(.72,1.,x));}
vec3 iri(float x){vec3 c=.5+.5*cos(TAU*(x+vec3(.02,.36,.72)));return mix(vec3(dot(c,vec3(.33))),c,.72)*vec3(1.05,.85,1.2);}
'''
DARK = GL+SPEC+'''uniform float amt,ph;uniform vec2 dr;void main(){vec2 s=scr();vec3 c=vec3(.004,.004,.008);float a=dot(s,vec2(.82,-.57));float w=pow(N(vec2(a*3.1+ph*.10,ph*.17)),4.)+.6*pow(N(vec2(a*8.+4.-ph*.13,ph*.11)),5.);c+=mix(vec3(.45,.55,.85),iri(a*.5+ph*.03),.45)*w*amt*.11*(1.1-abs(s.y));
 for(int i=0;i<2;i++){float z=9.+9.*float(i);vec2 p=rot(.4*float(i))*s*z+vec2(ph*.10,ph*(.16+.1*float(i)));vec2 g=floor(p),f=fract(p)-.5;float h=H(g+float(i)*5.);if(h>.80){vec2 q=rot(h*40.+ph*(h-.8)*7.)*(f-.5*(vec2(H(g+2.),H(g+5.))-.5));float d=max(abs(q.x)*1.6+q.y*.8,-q.y);float gl=pow(.5+.5*sin(ph*2.*h+h*70.),7.);c+=smoothstep(.10*h,.07*h,d)*(.03+.55*gl)*mix(vec3(.8,.9,1.1),iri(h*9.),.4)*amt*.35;}}o=vec4(c*exp(-dot(s-dr,s-dr)*.6),1);}'''
# the frame seen in broken glass: amt moves the pieces, gap opens black seams, bright edges split into colour
SHARD = GL+SPEC+'''uniform sampler2D a;uniform float amt,gap,seed,den,edge,boom,keep,fw;uniform vec2 ctr,face;float fd(vec2 p){vec2 q=p-face;return length(vec2(max(abs(q.x)-fw,0.),q.y));}vec2 J(vec2 i){return vec2(H(i+seed),H(i*1.7+seed+3.));}
void main(){vec2 s=scr();vec2 v=s-ctr;float R=length(v);vec2 s1=ctr+v/(1.+boom*(.5+R));vec2 p=s1*den;vec2 I=floor(p),F=fract(p);vec2 mi=vec2(0),mr=vec2(0);float md=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y);vec2 r=g+J(I+g)-F;float d=dot(r,r);if(d<md){md=d;mr=r;mi=g;}}
 float e=9.;vec2 en=vec2(0);for(int y=-2;y<3;y++)for(int x=-2;x<3;x++){vec2 g=mi+vec2(x,y);vec2 r=g+J(I+g)-F;if(dot(mr-r,mr-r)>1e-5){vec2 nn=normalize(r-mr);float d=dot(.5*(mr+r),nn);if(d<e){e=d;en=nn;}}}
 vec2 id=I+mi;vec2 cc=(id+J(id))/den;float fk=1.-keep*(1.-smoothstep(.20,.42,min(fd(s1),fd(cc))));float h1=H(id+seed*2.),h2=H(id*2.3+seed),h3=H(id*3.1+seed);vec2 c=(id+J(id))/den;float ww=1.;vec2 q=s1-c;q=rot((h1-.5)*amt*fk*1.4)*q*(1.-amt*fk*.28*(h3-.3));vec2 of=(vec2(h1,h2)-.5)*amt*fk*.34;vec2 uv=(c+q+of)*res.y/res+.5;vec2 k=en*(.004+.020*amt)*smoothstep(.16,.0,e)*fk+(vec2(h2,h3)-.5)*.010*amt;
 vec3 col=vec3(texture(a,uv-k).r,texture(a,uv).g,texture(a,uv+k).b);float li=.75+.5*h2*min(amt*2.,1.);float tl=pow(max(0.,1.-abs(fract(h3+tm*.25+s.x*.3)-.5)*9.),2.);col=col*mix(1.,li,min(amt*3.,1.))+vec3(.5,.55,.65)*tl*.22*min(amt*3.,1.);
 float g=mix(-.02,gap*(.6+.8*h1),smoothstep(.0,.5,fk));float in_=smoothstep(g,g+.012,e);float ed=smoothstep(g+.055,g,e)*step(g,e+.02);float hl=pow(abs(dot(en,normalize(vec2(.6,.8)))),4.);col=col*in_+mix(vec3(.85,.92,1.05),iri(h2+dot(s,en)*1.4+tm*.1),.55)*ed*fk*edge*(.06+1.1*hl);o=vec4(col,1);}'''
GLASS = GL+SPEC+'''uniform sampler2D a,tx;uniform float asp,h,bev,bright,alpha,ph,body;uniform vec2 c;float F(vec2 s){vec2 q=(s-c)/h;vec2 sz=vec2(asp,1.)+1.6;vec2 u=vec2(q.x,-q.y)/sz+.5;return (u.x<0.||u.x>1.||u.y<0.||u.y>1.)?-.5:texture(tx,u).r*h;}
void main(){vec2 s=scr();float d=F(s);if(d<-.002)discard;float e=.0018;vec2 g=vec2(F(s+vec2(e,0))-F(s-vec2(e,0)),F(s+vec2(0,e))-F(s-vec2(0,e)))/(2.*e);float b=clamp(d/bev,0.,1.);float sl=(1.-b)>0.02?1.:0.;vec2 n=-g*sl;vec2 px=res.y/res;vec3 r;for(int i=0;i<3;i++){float f=.05+.028*float(i);vec2 uv=(s-n*f)*px+.5;r[i]=textureLod(a,uv,1.2)[i];}
 float L=dot(n,normalize(vec2(-.5,.85)));vec3 col=r*(body+.5*sl)+vec3(.95,.98,1.05)*pow(max(L,0.),5.)*.95+vec3(.07,.08,.11)*(1.-sl);float x=fract(dot(s,vec2(.9,.5))*1.5+atan(n.y,n.x)*.35+ph);col+=iri(x)*sl*.46*(.35+max(-L,0.)+.4*abs(n.x));float rd=smoothstep(.0045,.0,abs(d-bev))*.7+smoothstep(.0030,.0,d)*.9;col+=vec3(.9,.95,1.)*rd*.75;float sw=exp(-pow((s.x+s.y*.5-c.x-(fract(ph*.8)*3.-1.5))*7.,2.));col+=vec3(1.)*sw*.35;float al=smoothstep(-.001,.001,d)*alpha;o=vec4(col*bright*al,al);}'''
BEAM = GL+SPEC+'''uniform vec2 p0;uniform float on,out_,ang,sp,col0;void main(){vec2 s=scr();vec3 c=vec3(0);vec2 d0=normalize(vec2(1.,.16));vec2 q=s-p0;float t=dot(q,d0),d=abs(q.x*d0.y-q.y*d0.x);float hz=.7+.5*N(s*5.+vec2(tm*.4,0));if(t<0.&&t>-2.4*on)c+=vec3(1.05,1.1,1.2)*(smoothstep(.0055,.001,d)*1.4+.00006/(d*d+.00006)*.6+.012/(d+.05)*.18*hz*exp(-d*5.)*smoothstep(0.,.35,-t));
 float a=atan(q.y,q.x)-ang;float r=length(q);if(r<2.4*out_&&abs(a)<sp){float x=a/sp*.5+.5;float ed=smoothstep(0.,.06,x)*smoothstep(1.,.94,x);c+=spec(1.-x)*ed*hz*(.62*exp(-r*.7)+.12)*smoothstep(0.,.10,r)*(.85+.3*N(vec2(x*60.,tm)));}o=vec4(c*col0,0);}'''
W0, CY, MG, VI = (.92, .96, 1.05), (.10, .75, 1.), (1., .10, .55), (.38, .16, 1.)
class S(Club):
    def __init__(s, *a): super().__init__(*a, dark=DARK, shard=SHARD, glass=GLASS, beam=BEAM)
    def dark(s, amt=1., dr=(0, 0)): s.go('dark', amt=amt, ph=s.t, dr=dr)
    def shard(s, amt, gap=.0, seed=1., den=4.5, edge=.6, boom=0., ctr=(0, 0), face=(9, 9), fw=0.): s.fx('shard', amt=amt, gap=gap, seed=seed, den=den, edge=edge, boom=boom, ctr=ctr, face=face, fw=fw, keep=1.)
    def glass(s, w, x, y, h, bright=1., alpha=1., bev=None, body=.55, fit=None, anchor=0.):
        t, a = s.sd(w); h = min(h, fit/a) if fit else h; s.c.copy_framebuffer(s.fb, s.fa); s.b.build_mipmaps(); s.fa.use(); s.b.use(0); t.use(1); s.go('glass', a=0, tx=1, asp=a, h=h, bev=bev or h*.095, bright=bright, alpha=alpha, ph=s.t*.22, body=body, c=(x-anchor*h*a/2, y)); return h
    def beam(s, x, y, on=1., out=1., ang=-.12, sp=.30, k=1.): s.go('beam', add=True, p0=(x, y), on=on, out_=out, ang=ang, sp=sp, col0=k)
    def pher(s, n, x, y, h, A=CY, C=MG, rim=1., **k): w = .5 if n == 'p10' else .85 if n == 'p02' else 1.; s.her(n, x, y, h, **{**dict(la=(1, .35), lb=(-1, .35), ra=mul(A, 2.0*rim*w), rb=mul(C, 2.0*rim*w), key=(.86, .92, 1.), fill=(.26, .27, .36), expo=.92*w, sat=.72), **k})
PAL = ((CY, MG), (VI, CY), (MG, VI), (CY, VI))
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 17 or 18 <= n < 26 or 29 <= n < 36; k = math.exp(-v/.12) if on else 0.; s.begin(); G = dict(bloom=.6, vig=.9)
    if n < 4:                                                            # black; white light finds glass
        q = n/4; s.dark(.5+.6*q); s.glass('LOGO', 0, .0, .26, bright=.16+.55*ss(.45, .7, q), body=.9); i = ss(.10, .46, q); o_ = ss(.47, .80, q); x = -.58
        if i > 0: s.beam(x if i >= .99 else lp(-2.2, x, i), (.04 if i >= .99 else .04-.16*(x-lp(-2.2, x, i))), on=1., out=0., k=1.)
        if o_ > 0: s.beam(.55, -.0, on=0., out=o_, ang=-.10, sp=.62, k=1.7)
        return s.end(**G, fade=ss(0, .4, t))
    if n < 8:                                                            # it sings on every kick, then breaks
        T = t-4*BAR; s.dark(1.5+1.2*k); s.beam(-.58, .04, out=0.); s.beam(.55, 0, on=0., ang=-.10+.12*math.sin(T*1.3), sp=.62+.12*k, k=1.5+.8*k); s.glass('LOGO', 0, 0, .26*(1+.02*k), bright=.9+.35*k); a = ss(6.0, 6.05, n)*.16+ss(7, 7.05, n)*.22
        if a > 0: s.shard(a*(1+.35*k), gap=.012+.03*ss(7, 7.05, n), seed=5., edge=.7, boom=2.2*ss(7.55, 8, n)**2)
        return s.end(**G, fade=1.)
    if n < 10:                                                           # the pieces come back together as her
        T = t-8*BAR; e = 1-ss(0, .9, n-8); z = 1.55+.05*T; s.dark(1.8, (0, .1)); s.glass('LOGO', 0, .19, .46, bright=.45+.25*k); s.pher('p12', 0, .15, z, rim=1.+.3*k, alpha=ss(8.12, 8.5, n), sweep=lp(-1.2, 1.4, ss(8.6, 9.9, n))); s.shard(1.4*e+.06*k*(n > 9), gap=.10*e+.0, seed=5., edge=.8*min(e*3+.3*k, 1.), boom=1.6*e*e*(n < 8.12)+.55*e*e*(1-ss(8.12, 8.7, n))*(n >= 8.12), face=(0, .13) if n > 8.12 else (9, 9)) if e > .001 or k > .05 else None; return s.end(**G)
    if n < 14:                                                           # results
        i = min(int((n-10)/(4/3)+1e-6), 2); T = t-(10+i*4/3)*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; A, C = PAL[i]; s.dark(1.8, (sd*.3, 0)); z = 1.56+.05*T; s.pher(ph, sd*.46, .17, z, A, C, la=(-sd, .4), lb=(sd, .4), rim=1.+.25*k, sweep=lp(-1., 1.3, ss(.3, 2, T))); H = .30 if len(big) == 1 else .225
        for j, w in enumerate(big): s.glass(w, -sd*.82, .15 if len(big) == 1 else .28-.26*j, H, fit=1.0, anchor=-sd, bright=1.05+.25*k, alpha=ss(.02+.06*j, .12+.06*j, T), bev=.020)
        y = -.09 if len(big) == 1 else -.17
        for j, (w, h, c) in enumerate(((l1, .052, (1.2, 1.25, 1.35)), (l2, .040, mul(A, 1.5)))): h = min(h, .93/s.tt(w)[1]); s.type(w, -sd*.82, y-.064*j, h, c, anchor=-sd, wipe=ss(.28+.1*j, .65+.1*j, T)*1.05)
        e = 1-ss(0, .34, T); s.shard(.9*e, gap=.07*e, seed=11.+i, edge=.9*min(3*e, 1), den=4., boom=.25*e*e, face=(sd*.46, .15)) if e > 0 else None; return s.end(**G)
    if n < 17:                                                           # places in glass, each breaking into the next
        j = min(int((n-14)*4+1e-6), 10); q = t-(14*BAR+j*B); w = PLACES[j]; s.dark(2.2); s.beam(.0, 0, on=0., ang=.35*(-1)**j, sp=.50, k=.9); s.beam(0, 0, on=0., ang=-2.7*(-1)**j, sp=.38, k=.6); s.glass(w, 0, 0, .46*(1+.05*q), fit=1.50, bright=1.15, bev=.024); e = 1-ss(0, .13, q); f = ss(.30, .405, q)*(j < 10); s.shard(.75*e+.30*f, gap=.05*e+.03*f, seed=20.+j+(f > 0), edge=.8, den=5., boom=.5*f) if e+f > 0 else None; return s.end(**G)
    if n < 18:                                                           # cracks run through black glass, silence
        q = n-17; s.dark(2.5*(1-q)); s.glass('LOGO', 0, 0, .26*(1+.5*q*q), bright=1.); s.shard(.10+.7*q*q, gap=.01+.12*q*q, seed=31., edge=.9, den=lp(3.2, 7, q*0), boom=-.25*q); return s.end(**G, fade=1-ss(.80, .86, q))
    if n < 26 or 29 <= n < 36:                                           # drops
        second = n >= 29; g = b-(29 if second else 18); T0 = t-(29 if second else 18)*BAR; T = u; q = T/BAR; e = back(T/.28); A, C = PAL[g % 4]; s.dark(2.6+2.5*k, (0, .1)); d = 1 if bt % 2 else -1; fl = dict(flash=.20*math.exp(-T0/.11) if T0 < .8 else 0., fc=(.95, 1., 1.2))
        s.beam(-.2, -.05, on=0., ang=.55*d*eo(v, 12)+.05, sp=.30+.12*k, k=.8+.7*k); s.beam(.2, -.05, on=0., ang=math.pi-.55*d*eo(v, 12)-.05 if d > 0 else -math.pi+.55*eo(v, 12)+.4, sp=.25, k=.6+.5*k)
        if second:
            zz = 1+.012*T0
            for i, (P, x, h, y) in enumerate((('p10', -.70, 1.06, .16), ('p04', .70, 1.06, .16), ('p02', -.37, 1.16, .185), ('p09', .38, 1.18, .185), ('p12', 0, 1.36, .20))): s.pher(P, x*zz, y+.006*k, h*zz, A, C, rim=1.+.4*k, la=(1 if x >= 0 else -1, .4), lb=(-1 if x >= 0 else 1, .4), sweep=lp(-2, 2, q))
            s.glass('LOGO', 0, -.285, .28*(1+.025*k), bright=1.2+.4*k, bev=.022); E = 1-ss(0, .5, T0); w = math.exp(-T/.10)*(g > 0); s.shard(1.3*E+.35*w, gap=.10*E+.035*w, seed=40.+g, edge=.9*min(3*E+2*w, 1), boom=.35*E*E, face=(0, .17), fw=.85) if E+w > .01 else None; return s.end(**G, **fl)
        P = ('p12', 'p02', 'p09', 'p05', 'p12', 'p00', 'p11', 'p04')[g]; kd = g % 4
        if kd in (0, 3): s.glass('LOGO', 0, .17, .46*(1+.02*k), bright=.75+.45*k, bev=.030); z = 1.48*lp(1.15, 1, e)+.07*q; s.pher(P, 0, .15, z, A, C, rim=1.1+.4*k, sweep=lp(-1.1, 1.3, q))
        elif kd == 1:
            sd = 1 if g < 4 else -1; z = 1.95*lp(1.12, 1, e)+.08*q; [s.glass('LOGO', -sd*.40, .27-.27*i, .19, bright=.5+(1.*k+.5)*((bt+i) % 3 == 0), bev=.016) for i in range(3)]; s.pher(P, sd*.40, .11, z, A, C, rim=1.1+.4*k, sweep=lp(-1.1, 1.3, q))
        else:                                                            # a face in every pane
            for i in range(3): c = (i-1)*.5927; s.pher((P, 'p12', 'p02')[(i+g//4) % 3], c, .12, 1.72+.06*q, *PAL[(g+i) % 4], cut=(c-.292, -9, c+.292, 9), rim=1.1+.4*k, sweep=lp(-1.1, 1.3, q))
            s.glass('LOGO', 0, -.29, .26*(1+.025*k), bright=1.2+.4*k, bev=.020)
        e2 = math.exp(-T/.13); s.shard((1.1 if g else .8)*e2+(.10*k if kd != 2 else 0.), gap=.09*e2+(.004*k if kd != 2 else -.02*(e2 < .05)), seed=50.+g, edge=.9*min(2.5*e2+.6*k, 1), den=(4.2, 3.4, 4.8)[g % 3], boom=.30*e2*e2, face=(0, .12) if kd == 2 else ((sd*.40, .09) if kd == 1 else (0, .13)), fw=.80 if kd == 2 else 0.) ; return s.end(**G, **fl)
    if n < 29:                                                           # break: floating among still pieces, they close around her
        T = t-26*BAR; q = T/(3*BAR); e = 1-ss(.35, .85, q); s.dark(1.2, (0, .1)); s.pher('p12', 0, .06, 2.05+.05*T, CY, VI, rim=.7, key=(.75, .82, .95), sweep=lp(-1.3, 1.5, ss(.5, .95, q))); s.shard(.10+.42*e+.02*math.sin(T*1.2), gap=.012+.055*e, seed=77., edge=.8, den=3.6, boom=.0, face=(0, .03)); return s.end(**{**G, 'vig': 1.3}, fade=min(ss(0, .3, T+.02), 1-ss(.95, .985, q)))
    q = n-36; T = t-36*BAR; s.dark(1.6*(1-q)); s.beam(-.58, .04, out=0., k=1-ss(.6, .8, q)); s.beam(.55, 0, on=0., ang=-.10, sp=.66, k=1.7*(1-ss(.6, .85, q))); s.glass('LOGO', 0, 0, .26, bright=1.2*(1-ss(.65, .9, q))); return s.end(**G, flash=.07*math.exp(-T/.11), fc=(.95, 1., 1.2), fade=1-ss(.80, .95, q))
if __name__ == '__main__': main(S, film)
