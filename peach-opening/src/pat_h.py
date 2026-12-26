"""H  WAREHOUSE: raw concrete, wet floor, white tubes, one red. Everything is hung in the hall or stands in it."""
from club import *
C_=lambda *v: np.array(v,np.float32)
WT=C_(.92,.96,1.); RD=C_(1.,.05,.04); WM=C_(1.,.62,.36); sec=lambda b:b*24/60
def gates(b,z0,c,I,n=7,w=4.2,h=5.4,gap=5.,ph=0.,sp=1.,base=.10):
    """portals of three tubes; a pulse of light runs through them away from the camera"""
    o=[]; k0=int(np.ceil((z0+1.2)/gap))
    for i in range(n):
        k=k0+i; z=k*gap; q=((k*.25-b*sp+ph)%1.); g=I*(base+(1-base)*np.exp(-q*3.2))*smooth((z-z0-.8)/2.); g*=np.exp(-i*.06); cc=c(k) if callable(c) else c
        for s in((-w,.15,-w,h),(w,.15,w,h),(-w+.15,h,w-.15,h)): o.append((s[0],s[1],z,s[2],s[3],z,*(cc*g)))
    return o
def bars(b,z0,c,I,n=9,seed=0,gap=7.):
    """a tube on the inner face of every column"""
    o=[]; k0=int(np.ceil((z0+1.)/gap))
    for i in range(n):
        for s in(-1,1):
            k=k0+i; r=np.random.default_rng(abs(k*7+s*3+int(b)*13+seed)).random(); g=I*(.16+.84*(r>.45)*np.exp(-(b%1)*1.6)); o.append((s*4.70,.3,k*gap,s*4.70,5.9,k*gap,*(c*g)))
    return o
def roof(b,z0,c,I,n=8,gap=4.):
    """chevrons on the ceiling"""
    o=[]; k0=int(np.ceil(z0/gap))
    for i in range(n):
        k=k0+i; q=(k*.25-b*.5)%1.; g=I*(.12+.88*np.exp(-q*2.6)); o+= [(-3.6,6.1,k*gap,0,6.1,k*gap+2.4,*(c*g)),(3.6,6.1,k*gap,0,6.1,k*gap+2.4,*(c*g))]
    return o
FXX=dict(bloom=.80,vig=.65,grain=1.25)
@functools.lru_cache(24)
def tphoto(k,cx,cy,mode,w=960,h=600):
    s=still(k); sh,sw=s.shape[:2]; q=max(w/sw,h/sh)*1.03; o=cv2.warpAffine(s,np.float32([[q,0,w/2-np.clip(cx*sw,w/2/q,sw-w/2/q)*q],[0,q,h/2-np.clip(cy*sh,h/2/q,sh-h/2/q)*q]]),(w,h),flags=cv2.INTER_AREA if q<1 else cv2.INTER_CUBIC); return duo(o,LUTS[mode],False).astype(np.float32) if mode!='full' else full(o,1.05,1.15)
@functools.lru_cache(24)
def tword(s,w=1500,h=420,sub=None):
    m=text(s,300,900,125,-.02); q=min(w*.94/m.shape[1],h*(.80 if not sub else .55)/m.shape[0]); a=cv2.warpAffine(m,np.float32([[q,0,w/2-m.shape[1]*q/2],[0,q,h*(.5 if not sub else .38)-m.shape[0]*q/2]]),(w,h),flags=cv2.INTER_AREA)
    if sub: m=text(sub,100,800,125,.08); q=min(w*.9/m.shape[1],h*.13/m.shape[0]); a=np.maximum(a,cv2.warpAffine(m,np.float32([[q,0,w/2-m.shape[1]*q/2],[0,q,h*.84-m.shape[0]*q/2]]),(w,h),flags=cv2.INTER_AREA))
    return a
def lit(a,c): return (a[...,None]*(c*.5+.55)+cv2.GaussianBlur(a,(0,0),16)[...,None]*c*.7).astype(np.float32)
def h_wake(b,l,n):
    """the hall wakes up tube by tube"""
    z=-6+l*1.3; o=[]
    for i in range(9):
        on=smooth((l-.35-i*.72)/.10)*(1. if l-.35-i*.72>.6 else .55+.45*np.cos((l-.35-i*.72)*14)); zc=(i+0)*5.
        for s in((-4.2,.15,-4.2,5.4),(4.2,.15,4.2,5.4),(-4.05,5.4,4.05,5.4)): o.append((s[0],s[1],zc,s[2],s[3],zc,*(WT*max(on,0.)*.72)))
    im=hall(Eye((.6*np.sin(l*.3),1.7,z),.04*np.sin(l*.3),.02),o,.024,.004); capt(im,'FROM JAPAN',W/2,H*.50,smooth((l-2)/.8)*(1-smooth((l-7.2)/.6)),46,.6); return im,fx(**FXX)
NM=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES')
def h_names(b,l,n):
    """light-box letters hanging in the aisle, one country after another"""
    v=8.; z=60+l*v; cam=Eye((.8*np.sin(b*.4),1.9,z),.05*np.sin(b*.35),.03,.03*np.sin(b*.4)); im=hall(cam,gates(b,z,WT,.62,6,base=.16)+[(-2.8,2.0,60+8.5+i*1.6*v+4.,2.8,2.0,60+8.5+i*1.6*v+4.,*(RD*.22)) for i in range(5)],.022)
    for i in reversed(range(5)): zp=60+8.5+i*1.6*v+4.; d=zp-z; im=panel(im,cam,lit(tword(NM[i]),RD if i%2 else WT),0,2.75,zp,7.0,1.96,1.25*smooth((26-d)/9)*smooth((d-.4)/1.2),True,.35) if d>.4 else im
    return im,fx(**FXX,shake=4*punch(b,8),split=3)
def h_star(who,side,z0,num=None,sub=None,c1=WT,c2=RD,logo_=False,h=1580,mode='full',rise=0.):
    """in the aisle, hard light from both sides"""
    def f(b,l,n):
        u=l/n; X=W/2+side*300; z=z0+l*1.2; cam=Eye((side*-.9,1.8,z),-.05*side,.05,.02*side,1.05); im=hall(cam,gates(b,z+2,(lambda k: c2 if k%3==0 else c1),.80,5,base=.50)+bars(b,z+3,c1,.35,4),.030,.012,.5); im=frost(im,3.6)*.62+im*.38
        if logo_: m=lmask(W/2,H*.38,1780*(1+.02*u)); k=ease(l/.5,3); im=im*(1-m[...,None]*.92*k)+m[...,None]*k*(c2*.95+.02)*(.80+.30*punch(b,4)); im+=(soft(m,40)*.45*k)[...,None]*c2
        e=ease(l/.6,4); c,a=fig(who,mode,h*(1.01+.045*u+.010*punch(b,6)),X+side*(1-e)*220,44-16*u); on=smooth((l-rise)/.2) if rise else 1.; im*=1-.45*np.clip(soft(a,34)-a[...,0],0,1)[...,None]; im=over(im,c*(.04+.96*on),a)+rim(a,c1,-11,2,11,1.15)+rim(a,c2,11,2,12,1.15)
        if num: m=text(num,300,900,125,-.03); m=mask(m,W/2-side*430,H*.40,(620 if len(num)<5 else 760)*S/m.shape[1]); k=smooth((l-.15)/.12); im=im*(1-.45*soft(m,50)[...,None]*k); im=im*(1-m[...,None]*k)+m[...,None]*k*.96; im+=(soft(m,26)*.30*k)[...,None]*c1
        for i,s in enumerate(sub or ()): capt(im,s,W/2-side*430,H*.40+170+i*56,smooth((l-.6-.3*i)/.3),36 if i==0 else 25,.12)
        return im,fx(**FXX,shake=5*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def h_rush(b,l,n):
    u=l/n; z=200+9*l+4.6*l*l; cam=Eye((.5*np.sin(l*1.1),1.9+.4*np.sin(l*.8),z),.03*np.sin(l),0,.10*np.sin(l*.9)*(1+2*u),.95-.28*u); im=hall(cam,gates(b,z,lambda k:WT*(1-u)+RD*u,.75+.25*u,8,sp=1.,base=.25),.026+.012*u); return im,fx(bloom=.8+.2*u,vig=.65,grain=1.25,shake=3+10*u,split=2+9*u,zb=.03+.12*u*u)
def h_void(b,l,n):
    """one tube left, dying"""
    k=np.exp(-l*1.5)*(.8+.2*np.cos(l*11))*(1-smooth((l-1.6)/.2)); im=hall(Eye((0,1.8,400+l*.4),0,.03),[(-1.6,3.0,409,1.6,3.0,409,*(WT*.55*max(k,0)))],.03,.0015); return im,fx(bloom=.7,vig=.8,grain=1.3)
def h_drop(z0,c1=WT,c2=RD,sd=1,dist=5.2):
    """full power"""
    def f(b,l,n):
        z=z0+l*5.; cam=Eye((sd*1.*np.sin(l*.35),1.9,z),-.05*sd*np.sin(l*.35),.05,.05*sd*np.sin(b*.39)); im=hall(cam,gates(b,z+1,(lambda k: c2 if k%2 else c1),1.0,6,base=.18)+roof(b,z+2,c1,.5,4),.034,.014); ry=sd*.30*np.sin(b*.39); c,a=metal(rx=.05*np.sin(b*.3)-.02,ry=ry,dist=dist-1.0*(1-ease(l,4))-.10*punch(b,6),cx=-.12*np.sin(ry),cy=-.03,L=b*.45,kind=4,t=b); im*=1-.60*soft(a,34)[...,None]; im=over(im,c*1.12,a)+rim(a,c2,0,9,8,.8+.6*punch(b,4)); return im,fx(**FXX,shake=20*np.exp(-l*3)+7*punch(b,8),split=14*np.exp(-l*4)+2,flash=.40*np.exp(-l*7),cold=1,zb=.09*np.exp(-l*5))
    return f
def h_screens(ks,z0,v=1.35,gap=2.):
    """tour photographs on hanging screens, a slow walk up to each (flying through them flickers)"""
    def f(b,l,n):
        i=min(int(l/gap),len(ks)-1); q=l-i*gap; k,cx,cy,m=ks[i]; zp=z0+40.*i+20.; z=zp-7.9+v*q; cam=Eye((.5*np.sin(b*.5),2.5,z),.03*np.sin(b*.5),.03,.04*np.sin(b*.45))
        o=[(s*x,.15,Z,s*x,5.4,Z,*(WT*.62)) for Z,x in((zp-1.2,4.4),(zp+6,4.4)) for s in(-1,1)]+[(-4.25,5.4,zp-1.2,4.25,5.4,zp-1.2,*(WT*.62))]+[(s*3.85,1.0,zp+.1,s*3.85,5.1,zp+.1,*(RD*.55)) for s in(-1,1)]; im=hall(cam,o,.024)
        im=panel(im,cam,tphoto(k,cx,cy,m),0,3.0,zp,7.0,4.375,.92,False,.32)
        return im,fx(**FXX,shake=6*punch(b,8),split=3+6*np.exp(-l*5),zb=.02+.05*np.exp(-l*6))
    return f
def wall(b,m,c,x=0.,n=84,bg=.05,seed=0):
    """a wall of upright tubes; a picture appears because only the right lengths are lit"""
    w=W/n; im=flat(C_(.012,.012,.014)); q=cv2.resize(m,(n,54),interpolation=cv2.INTER_AREA); q=np.clip(q*1.25,0,1); r=np.random.default_rng(int(b*2)+seed).random(n); g=np.maximum(q,bg+.16*(r>.72)[None]*np.exp(-((b*2)%1)*2.)); g=cv2.resize(g,(PW,PH),interpolation=cv2.INTER_NEAREST); g=cv2.GaussianBlur(g,(0,0),sigmaX=.01+.1*S,sigmaY=5*S); X=((np.arange(PW)/S/w)%1.-.5)*w; t=np.exp(-(X/3.6)**4)[None,:]+.16*np.exp(-np.abs(X)/7.)[None,:]; o=(g*t)[...,None].astype(np.float32); cap_=((np.arange(PH)/S)%360<5)[:,None,None]; return im+o*(c*.55+.50)*(1-.8*cap_)+(soft(g,16)*.22)[...,None]*c
def h_genre(b,l,n):
    G=(('BIGROOM','TECHNO'),('HARD','TECHNO'),('HARD','STYLE')); i=min(int(l/1.34),2); q=l-i*1.34; m=np.zeros((PH,PW),np.float32)
    for j,s in enumerate(G[i]): t=text(s,300,900,125,-.02); m=np.maximum(m,cv2.warpAffine(t,np.float32([[1760*S*(1+.03*q)/t.shape[1],0,PW/2-880*S*(1+.03*q)],[0,440*S/t.shape[0],PH*(.27+.46*j)-220*S]]),(PW,PH)))
    a=np.clip(m*1.,0,1); im=wall(b,a,RD if i==1 else WT,n=120,bg=.03,seed=i); im=im+a[...,None]*(RD if i==1 else WT)*.28; return im,fx(**FXX,shake=6*punch(b,8),split=7*np.exp(-q*5),zb=.05*np.exp(-q*6))
def h_wall(who,c1=WT,c2=RD,h=1640):
    """the wall of tubes writes PEACH behind her"""
    def f(b,l,n):
        u=l/n; k=ease(l/.7,3); m=lmask(W/2,H*.40,1840); m=m*(np.abs(NX)<k*1.9); im=wall(b,m,c1,n=120)+(m*.20)[...,None]*c1; c,a=fig(who,'full',h*(1.01+.045*u+.010*punch(b,6)),W/2,44-16*u); im*=1-.55*np.clip(soft(a,34)-a[...,0],0,1)[...,None]; im=over(im,c,a)+rim(a,c1,-11,2,11,1.1)+rim(a,c2,11,2,12,1.2); return im,fx(**FXX,shake=5*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def h_break(b,l,n):
    """fog and one row of warm light; she waits in the aisle"""
    u=l/n; z=900+l*1.1; cam=Eye((0,1.7,z),.0,.03); o=gates(0,z+6,WM,.42*smooth(l/2),6,base=1.)+[(-3.4+i*1.36,.2,z+17,-3.4+i*1.36,5.6,z+17,*(WT*.75*smooth((l-1.2-i*.35)/.3))) for i in range(6)]; im=hall(cam,o,.050,.008); c,a=fig('A03','full',1440*(1+.06*u),W/2,120-30*u); on=smooth((l-3.4)/2.); im=over(im,c*(.015+.965*on),a)+rim(a,WT,-9,-4,10,1.1*smooth((l-1)/2))+rim(a,WM,9,-4,10,1.1*smooth((l-1)/2)); capt(im,'TO THE WORLD',W/2,H-86,smooth((l-3.6)/.8)*(1-smooth((l-7.4)/.5)),38,.6); return im,fx(bloom=.9,vig=.65,grain=1.2,zb=.06*smooth((l-6)/2),split=2+6*smooth((l-6)/2))
def h_final(b,l,n):
    k=1-smooth((l-6)/1.5); g=np.exp(-l*.20); z=1500+l*1.6; im=hall(Eye((0,2.,z),0,.03),gates(b,z+1,lambda q: RD if q%2 else WT,.95*g*k,7,base=.45),.034*k,.010*k); ry=.22*np.sin(l*.3)*np.exp(-l*.2); c,a=metal(rx=-.02,ry=ry,dist=5.2-1.*(1-ease(l,4)),cx=-.12*np.sin(ry),cy=-.05,L=b*.35,kind=4,t=b); im*=1-.60*soft(a,40)[...,None]; im=over(im,c*1.12,a)+rim(a,RD,0,9,8,.9*g); m=mask(text('BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',28,700,125,.22),W/2,H*.78); im*=1-.7*soft(m,22)[...,None]; capt(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.78,smooth((l-2)/.8),28,.22); return im*k,fx(**FXX,shake=22*np.exp(-l*3),split=14*np.exp(-l*4)+1,flash=.40*np.exp(-l*6),cold=1,zb=.10*np.exp(-l*5))
A1,A2,A4=('L1',.52,.42),('L2',.5,.36),('L4',.55,.45)
SHOTS=[(0,8,h_wake),(8,16,h_names),(16,20,h_star('A10',1,140,'No.1',('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'),rise=.4)),(20,24,h_star('A13',-1,160,'No.16',('DJANEMAG ASIA TOP50 2023',),rise=.35)),(24,30,h_rush),(30,32,h_void),(32,40,h_drop(500)),
 (40,44,h_wall('A13')),(44,48,h_star('A01',1,600,logo_=True)),(48,52,h_screens(((*A1,'full'),(*A2,'mono')),700)),(52,56,h_genre),(56,60,h_star('A03',-1,640,logo_=True)),(60,64,h_screens(((*A4,'full'),(*A1,'mono')),800)),(64,72,h_break),
 (72,76,h_drop(1100,RD,WT,-1,5.1)),(76,80,h_wall('A10',RD,WT)),(80,84,h_screens(((*A2,'full'),(*A4,'full')),1200)),(84,86,h_star('A05',1,1300,c1=RD,c2=WT)),(86,88,h_star('A13',-1,1320,c1=RD,c2=WT,h=1660)),(88,96,h_final)]
