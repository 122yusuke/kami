"""FIRE: a black room, a name that burns, sparks in the air. 132 BPM, 33 bars. python3 fire.py <assets> <out>"""
from club import *
B, BAR = 60/132, 240/132
FB = 'float fb(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*N(p);p=rot(.6)*p*2.03+vec2(3.1,1.7);a*=.5;}return v;}\n'
RAMP = '''uniform float hue;vec3 ramp(float x){x=max(x,0.);vec3 f=vec3(1.7*smoothstep(.02,.45,x),1.25*pow(smoothstep(.18,.95,x),1.5),.75*pow(smoothstep(.55,1.25,x),2.));vec3 b=vec3(.95*pow(smoothstep(.45,1.2,x),1.8)+.30*smoothstep(.02,.3,x)*smoothstep(.7,.2,x),.70*pow(smoothstep(.25,1.05,x),1.5),1.8*smoothstep(.02,.45,x));return mix(f,b,hue);}
'''
# a bed of flame along the bottom (or either side), licking upwards
FLAME = GL+FB+RAMP+'''uniform float y0,hgt,k,sc,gap,sd;void main(){vec2 s=scr();float y=(s.y-y0)/hgt;if(y>1.6)discard;vec2 p=vec2(s.x*sc+sd,s.y*sc*.62-tm*1.75);vec2 w=vec2(fb(p*1.1+vec2(0,-tm*.5)),fb(p*1.1+vec2(7.3,-tm*.4)))-.5;float n=fb(p*1.35+w*1.5);float t2=N(vec2(s.x*sc*.8+sd*3.,tm*1.3));float x=n*1.55-y*(.80+.5*(1.-t2))+.10;x*=smoothstep(gap*.6,gap+.22,abs(s.x)+.10*(n-.5)+max(0.,y)*.10);x*=smoothstep(-.35,.05,y+.3);x=pow(smoothstep(.10,1.25,x),1.25)*1.12;o=vec4(ramp(x)*k,clamp(x*1.3,0.,1.)*.75*min(k,1.));}'''
# letters on fire: the shape is dragged upwards through turbulence
BURN = GL+FB+RAMP+'''uniform sampler2D tx;uniform vec2 c;uniform float asp,h,k,len,show,core;float F(vec2 s){vec2 q=(s-c)/h;vec2 sz=vec2(asp,1.)+1.6;vec2 u=vec2(q.x,-q.y)/sz+.5;return (u.x<0.||u.x>1.||u.y<0.||u.y>1.)?-.8:texture(tx,u).r;}
void main(){vec2 s=scr();float sh=show*1.5-.25;float X=(s.x-c.x)/(asp*h)+.5+.22*(fb(s*7.)-.5);float vis=smoothstep(X-.02,X+.10,sh);float fr=smoothstep(.12,.0,abs(X-sh+.02))*step(show,.999);if(vis<=0.&&fr<=0.)discard;float A=0.;float dj=H(gl_FragCoord.xy+fract(tm*3.7)*50.);for(int j=0;j<20;j++){float f=(float(j)+dj)/20.;float g=f*len;vec2 p=s-vec2(0,g*h);vec2 q=vec2(s.x*7./h*.34,s.y*3.6/h*.34-tm*2.6);float n=fb(q+f*.3)-.5,n2=fb(q*1.9+5.)-.5;p.x+=(n*.55+n2*.30)*g*h*1.5;p.y+=n2*.25*h*f;float d=F(p);float m=smoothstep(-.03,.07,d+(n+.5)*.03);A=max(A,m*(1.-f)*(.62+.85*(n+.5)));}
 float d=F(s);float body=smoothstep(-.006,.006,d);float cr=fb(s*vec2(9.,9.)/h*.35+vec2(0,-tm*.7));float ed=smoothstep(.055,.0,abs(d-.012));A=pow(A,1.25)*.86;vec3 col=ramp(A)*k*vis;float al=clamp(A*1.4,0.,1.)*vis;vec3 bc=mix(ramp(.28+.55*cr)*.75,ramp(1.15)*1.25,max(ed,smoothstep(.62,.80,cr)*.8));bc=mix(bc,vec3(1.5,1.42,1.32),core);col=mix(col,bc*k,body*vis);al=max(al,body*vis);col+=ramp(1.1)*fr*smoothstep(-.02,.01,d)*2.;o=vec4(col,al);}'''
SMOKE = GL+FB+RAMP+'''uniform float k;uniform vec2 c;void main(){vec2 s=scr();float n=fb(s*2.1+vec2(tm*.05,-tm*.22)+fb(s*2.6-tm*.1)*.9);float g=exp(-dot((s-c)*vec2(.9,1.2),(s-c)*vec2(.9,1.2))*2.2);o=vec4(ramp(.30)*k*g*(.015+.42*n*n*n)+vec3(.002),1);}'''
EMBER = GL+RAMP+'''uniform float k,rate,burst;void main(){vec2 s=scr();vec3 c=vec3(0);for(int l=0;l<5;l++){float f=float(l);float z=5.5+3.8*f;vec2 p=s*z;p.y-=tm*rate*(2.4+.9*f)+burst*z*.8;p.x+=.45*sin(p.y*.55+f*3.+tm*.8)+.2*sin(p.y*1.7);vec2 g=floor(p);float h=H(g+f*13.);if(h<.80)continue;vec2 q=fract(p)-.5-.6*(vec2(H(g+2.),H(g+6.))-.5);float st=1.+2.2*H(g+9.)*rate;float r=.030+.05*h*h;float d=length(q*vec2(1.,1./st));float tw=.55+.45*sin(tm*(9.+20.*h)+h*50.);c+=ramp(.65+.5*h)*(smoothstep(r,r*.2,d)*2.6+(.0012/(d*d+.004))*smoothstep(.5,.15,max(abs(fract(p.x)-.5),abs(fract(p.y)-.5))))*tw;}o=vec4(c*k*smoothstep(.62,-.1,s.y*.8+.0),0);}'''
HEAT = GL+'''uniform sampler2D a;uniform float amt;uniform vec2 fc;uniform float fr;void main(){vec2 u=gl_FragCoord.xy/res;vec2 s=scr();float m=amt*smoothstep(fr,fr+.25,length(s-fc));vec2 w=vec2(N(s*vec2(9.,6.)+vec2(0,-tm*3.)),N(s*vec2(7.,8.)+vec2(5.,-tm*2.6)))-.5;o=vec4(texture(a,u+w*m).rgb,1);}'''
# the picture burns away (or in) along a ragged glowing edge
EAT = GL+FB+RAMP+'''uniform sampler2D a;uniform float p,sd;void main(){vec2 u=gl_FragCoord.xy/res;vec2 s=scr();float n=fb(s*3.2+sd)*.75+.25*fb(s*13.+sd)+.18*(s.y+.5);float x=n-(1.35*p-.12);vec3 c=texture(a,u).rgb*smoothstep(.0,.012,x);c=mix(c,c*.15,smoothstep(.10,.0,x));c+=ramp(1.2)*1.3*smoothstep(.022,.0,abs(x-.008))+ramp(.5)*.45*smoothstep(.09,.0,abs(x));o=vec4(c,1);}'''
FI, HO, WA, BU, VI = (1.35, .30, .04), (1.35, .75, .18), (1.35, 1.2, 1.05), (.10, .30, 1.45), (.75, .15, 1.35)
class S(Club):
    def __init__(s, *a): super().__init__(*a, flame=FLAME, burn=BURN, smoke=SMOKE, ember=EMBER, heat=HEAT, eat=EAT); s.hue = 0.
    def flame(s, y0=-.5, h=.6, k=1., sc=3.2, gap=0., sd=0.): s.go('flame', y0=y0, hgt=h, k=k, sc=sc, gap=gap, sd=sd, hue=s.hue)
    def burn(s, w, x, y, h, k=1., len=.75, show=1., core=0., fit=None, anchor=0.): t, a = s.sd(w); h = min(h, fit/a) if fit else h; t.use(0); s.go('burn', tx=0, c=(x-anchor*h*a/2, y), asp=a, h=h, k=k, len=len, show=show, core=core, hue=s.hue); return h
    def smoke(s, k=1., c=(0, -.2)): s.go('smoke', k=k, c=c, hue=s.hue)
    def ember(s, k=1., rate=1., burst=0.): s.go('ember', add=True, k=k, rate=rate, burst=burst, hue=s.hue)
    def heat(s, amt=.012, fc=(0, .15), fr=.26): s.fx('heat', amt=amt, fc=fc, fr=fr)
    def eat(s, p, sd=0.): s.fx('eat', p=p, sd=sd, hue=s.hue) if p > 0 else None
    def star(s, p, x, y, h, rim=1., **k):
        w = .5 if p == 'p10' else .85 if p == 'p02' else 1.; m = s.hue; A = tuple(lp(a, b, m) for a, b in zip(FI, BU)); C = tuple(lp(a, b, m) for a, b in zip(HO, VI)); s.her(p, x, y, h, **{**dict(la=(1, -.1), lb=(-1, -.1), ra=mul(A, 2.0*rim*w), rb=mul(C, 1.7*rim*w), key=(1.05, .95, .88) if m < .5 else (.92, .95, 1.1), fill=(.46, .27, .20) if m < .5 else (.26, .26, .52), expo=.95*w, sat=.88), **k})
    def wet(s, hy=-.36, refl=.75): s.floor(hy, amp=.045, refl=refl, tint=(1, .95, .95), base=(.001, .001, .001))
def film(s, t):
    s.t = t; n = t/BAR; b = int(n+1e-6); u = t-b*BAR; bt = int(t/B+1e-6); v = t-bt*B; on = 4 <= n < 15 or 16 <= n < 24 or 27 <= n < 32; k = math.exp(-v/.15) if on else 0.; s.hue = 0.; s.begin(); G = dict(bloom=.55, vig=.9)
    if n < 4:                                                            # one spark, a line of fire, and it catches
        p = n/4; s.smoke(.8*ss(1, 4, n)); s.ember(.9*ss(.2, 2.5, n), .5+.5*p); x = lp(-1.0, 1.0, ss(.4, 2.4, n)); s.flame(-.36, lp(.05, .40, ss(1.6, 4, n)), 1.*ss(.9, 1.3, n), 3.2); s.burn('LOGO', 0, .05, .34, .9, .65, show=ss(2.0, 3.9, n)) if n > 2 else None
        s.go('ember', add=True, k=0., rate=1., burst=0., hue=0.); s.wet(); return s.end(**G, fade=ss(0, .3, t))
    if n < 8:                                                            # the name burns on the kick
        T = t-4*BAR; s.smoke(1.1+.4*k); s.flame(-.36, .36+.16*k, .75, 3.0); s.burn('LOGO', 0, .06, .345*(1+.012*k), 1.+.2*k, .62+.42*k); s.ember(1.+.5*k, 1.2); s.wet(); s.heat(.008, (0, 9), .1); s.eat(ss(7.45, 8, n)*1.02, 3.); return s.end(**G)
    if n < 12:                                                           # results
        i = min(int((n-8)/(4/3)+1e-6), 2); T = t-(8+i*4/3)*BAR; TT = 4/3*BAR; ph, big, l1, l2 = CRED[i]; sd = (1, -1, 1)[i]; s.smoke(1.3, (sd*.4, 0)); s.flame(-.56, .27+.08*k, .8, 3.2, sd=i*5.); s.ember(.55, 1.1); s.star(ph, sd*.46, .16, 1.54+.05*T, sweep=lp(-1., 1.3, ss(.3, 2, T)), rim=1.+.3*k); H = .28 if len(big) == 1 else .205
        for j, w in enumerate(big): s.burn(w, -sd*.80, .13 if len(big) == 1 else .27-.265*j, H, 1.05+.15*k, .50+.25*k if j == 0 else .30, show=ss(.0+.1*j, .55+.1*j, T), core=.65, fit=.98, anchor=-sd)
        y = -.09 if len(big) == 1 else -.17
        for j, (w, h, c) in enumerate(((l1, .052, (1.4, 1.32, 1.25)), (l2, .042, mul(HO, 1.15)))): h = s.fit(w, .93, h); s.black(w, -sd*.80, y-.066*j, h, c0=c, anchor=-sd, wipe=ss(.3+.1*j, .7+.1*j, T)*1.05)
        s.eat(ss(TT-.26, TT, T)*1.02, i*3.+1.); return s.end(**G)
    if n < 15:                                                           # a place a beat, white hot
        j = min(int((n-12)*4+1e-6), 10); q = t-(12*BAR+j*B); w = PLACES[j]; s.hue = 1. if j % 4 == 3 else 0.; s.smoke(1.5); s.flame(-.56, .45+.2*math.exp(-q/.12), .9, 2.8, sd=j*4.); s.burn(w, 0, .0, .34*(1+.05*q), 1.15, .55+.45*math.exp(-q/.12), core=.80, fit=1.60); s.ember(1.1, 1.6); return s.end(**G, ca=.002+.008*math.exp(-q/.06))
    if n < 16:                                                           # it is sucked in and goes out
        q = n-15; s.smoke(1.*(1-q)); s.flame(-.5, .5*(1-ss(0, .6, q))+.02, 1-ss(.4, .7, q), 3.); s.burn('LOGO', 0, .05, .345, 1-.75*ss(.1, .7, q), .7*(1-ss(0, .6, q))+.05); s.ember(1-ss(.5, .8, q), .3); return s.end(**G, fade=1-ss(.80, .86, q))
    if n < 24 or 27 <= n < 32:                                           # drops
        second = n >= 27; b0 = 27 if second else 16; g = b-b0; T0 = t-b0*BAR; T = u; q = T/BAR; e = back(T/.28); s.hue = float(g in (4, 5) if not second else g in (2, 3)); fl = dict(flash=.28*math.exp(-T0/.12) if T0 < .8 else 0., fc=(1.3, .75, .4)); kind = 3 if second else (0, 1, 2, 0, 1, 2, 0, 1)[g]; P = ('p12', 'p02', 'p09', 'p05', 'p12', 'p00', 'p11', 'p04')[g]; blow = math.exp(-T/.22)
        s.smoke(1.5+.6*k, (0, 0)); s.ember(.9+.4*k, 1.6, .3*blow)
        if kind == 3:
            s.flame(-.52, .72+.25*k+.3*blow, .9, 2.4, sd=g*3.); zz = 1+.012*T0
            for i, (p, x, h, y) in enumerate((('p10', -.70, 1.06, .16), ('p04', .70, 1.06, .16), ('p02', -.37, 1.16, .185), ('p09', .38, 1.18, .185), ('p12', 0, 1.36, .20))): e3 = back((T0-.06*i)/.34); s.star(p, x*zz, y-(1-e3)*1.1+.006*k, h*zz, rim=1.+.4*k, sweep=lp(-2, 2, q))
            s.burn('LOGO', 0, -.30, .27*(1+.02*k), 1.15+.2*k, .22+.16*k, core=.85, show=ss(0, .3, T0)); return s.end(**G, **fl)
        if kind == 0:                                                    # the burning name behind her, walls of flame at the sides
            s.burn('LOGO', 0, .12, .46*(1+.015*k), .95+.2*k, .75+.4*k); s.flame(-.58, .85+.3*k+.35*blow, .95, 2.3, gap=.40, sd=g*3.); s.star(P, 0, .15, 1.48*lp(1.16, 1, e)+.07*q, rim=1.2+.4*k, sweep=lp(-1.1, 1.3, q))
        elif kind == 1:                                                  # side: the name three times, one alight at a time
            sd = 1 if g < 4 else -1; s.flame(-.55, .55+.2*k+.3*blow, .8, 2.6, sd=g*3.); s.star(P, sd*.42, .12, 1.85*lp(1.14, 1, e)+.08*q, rim=1.2+.4*k, sweep=lp(-1.1, 1.3, q))
            for i in (2, 1, 0): hot = (bt+i) % 3 == 0; s.burn('LOGO', -sd*.41, .25-.265*i, .185, 1.1 if hot else .38, .35+.4*k if hot else .06, core=.6 if hot else 0.)
        else:                                                            # three of her, columns of fire between
            s.flame(-.58, .85+.3*k+.35*blow, .9, 2.5, sd=g*3.)
            for i in range(3): c = (i-1)*.5927; e2 = back((T-.06*i)/.30); s.star((P, 'p12', 'p02')[(i+g//4) % 3], c, .13-(1-e2)*.8, 1.50+.05*q, rim=1.1+.4*k, sweep=lp(-1.1, 1.3, q))
            s.burn('LOGO', 0, -.30, .26*(1+.02*k), 1.15+.2*k, .22+.16*k, core=.85)
        s.eat(ss(BAR-.16, BAR, T)*.55 if g in (3, 7) else 0., g*2.); return s.end(**G, **fl)
    if n < 27:                                                           # break: embers falling quiet, firelight on her
        T = t-24*BAR; p = T/(3*BAR); s.hue = 0.; s.smoke(.6+.6*p, (0, -.4)); s.ember(.8+.5*p, .35+1.4*p*p); fk = .85+.15*math.sin(t*9.)*math.sin(t*5.3); s.star('p12', 0, .06, 2.02+.04*T, rim=.75*fk, key=(.80, .60, .46), fill=(.30, .14, .09), expo=1.0*fk, sweep=lp(-1.3, 1.5, ss(.3, .95, p))); return s.end(**{**G, 'vig': 1.3}, fade=min(ss(0, .3, T+.02), 1-ss(.95, .985, p)))
    q = n-32; T = t-32*BAR; s.smoke(1.2*(1-q)); s.burn('LOGO', 0, .05, .345, 1.2*(1-ss(.60, .92, q)), .9*(1-ss(.1, .8, q))+.05, core=.3*math.exp(-T/.3)); s.ember(1.2*(1-ss(.6, .95, q)), 1.4*(1-q)+.2, .3*math.exp(-T/.2)); s.wet(); return s.end(**G, flash=.10*math.exp(-T/.12), fc=(1.3, .75, .4), fade=1-ss(.84, .97, q))
if __name__ == '__main__': main(S, film)
