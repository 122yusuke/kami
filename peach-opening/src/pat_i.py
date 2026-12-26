"""I  INFERNO: fire, iron and sparks. The flames come from a fluid simulation (firesim.py); the logo is forged in them."""
from club import *
C_=lambda *v: np.array(v,np.float32)
OR=C_(1.,.42,.08); HOT=C_(1.,.72,.30); EM=C_(1.,.16,.03); BLU=C_(.16,.46,1.); sec=lambda b:b*23/60; SO=C_(.020,.012,.010)
@functools.lru_cache(4)
def sim(k): return np.load(f'{WORK}/fire/{k}.npy',mmap_mode='r')
x_=np.linspace(0,1.275,256); s_=lambda a,b: (lambda q:q*q*(3-2*q))(np.clip((x_-a)/(b-a),0,1))
RAMP={'fire':np.stack([s_(.05,.46)*1.25,s_(.20,1.0)**1.25*.88,s_(.62,1.25)**1.6*.55],1).astype(np.float32),'blue':np.stack([s_(.55,1.2)**1.4*.75,s_(.18,1.0)**1.25*.80,s_(.05,.46)*1.25],1).astype(np.float32)}
@njit(fastmath=True,cache=True)
def _ramp(a,L,g,o):
    h,w=a.shape
    for j in range(h):
        for i in range(w):
            v=a[j,i]
            if v<.5: continue
            k=min(int(v),254); f=v-k
            for c in range(3): o[j,i,c]=(L[k,c]*(1-f)+L[k+1,c]*f)*g
def flame(k,f,g=1.,hue='fire',x=0.,y=0.,s=1.,flip=False,heat=1.,mul=None):
    """one simulated frame, blown up to the full picture. s scales about the bottom centre"""
    d=sim(k); n=len(d); f=f%(2*n-2); f=2*n-2-f if f>n-1 else f; i=int(f); q=f-i; a=d[i].astype(np.float32); a=a*(1-q)+d[min(i+1,n-1)].astype(np.float32)*q if q>.01 else a; a=a[:,::-1] if flip else a; z=PW/640*s; a=cv2.copyMakeBorder(a,2,0,0,0,cv2.BORDER_CONSTANT,value=0) if k!='wall' else a; zy=z*(1.25 if k=='wall' else 1.); a=cv2.warpAffine(a,np.float32([[z,0,PW/2-320*z+x*S],[0,zy,PH-len(a)*zy+y*S]]),(PW,PH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101 if k=='wall' else cv2.BORDER_CONSTANT); 
    if k=='wall': a*=np.clip((np.arange(PH)-(PH-len(d[0])*zy+y*S))/(120*S),0,1)[:,None].astype(np.float32)      # nothing above the simulated part
    a=np.clip(a*(1+.14*(cv2.resize(FBM[:540,int(f*3)%900:int(f*3)%900+960],(PW,PH))-.5))*heat*(1 if mul is None else mul),0,254).astype(np.float32); o=np.zeros((PH,PW,3),np.float32); _ramp(a,RAMP[hue],float(g),o); return o
def fade(y0,y1): return smooth((NY*.5+.5-y0)/(y1-y0))[...,None] if 0 else np.clip((np.arange(PH)/PH-y0)/(y1-y0),0,1)[:,None,None].astype(np.float32)
def wallfire(b,g=.8,hue='fire',o=0,top=.0,s=1.12,flip=False,y=0.,heat=.92): return flame('wall',(sec(b)*60+o*97)%410,g,hue,s=max(s,1.02),flip=flip,y=y,heat=1.08*heat,mul=(np.clip(.42+top+.72*(np.arange(PH)/PH),0,1.12)**1.15)[:,None].astype(np.float32))
def embers(b,g=1.,n=240,burst=None,cols=((1.,.55,.16),(1.,.30,.06),(1.,.80,.42)),up=1.): return sparks(sec(b)*up,cols,n,g,burst,.10,.9)
def base(b,g=1.): return flat(SO)+haze(b,.055*g,26)*EM+glow(0,1.05,1.1,OR,.20*g)
def heatwarp(im,b,k=5.):
    """hot air"""
    h=cv2.resize(FBM[:270,int(sec(b)*150)%1400:int(sec(b)*150)%1400+480],(PW,PH)).astype(np.float32)-.5; v=cv2.resize(FBM[400:670,int(sec(b)*110)%1400:int(sec(b)*110)%1400+480],(PW,PH)).astype(np.float32)-.5; X,Y=grid(); return cv2.remap(im.astype(np.float32),X+h*k*S*4,Y+v*k*S*4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
@functools.lru_cache(1)
def tn(): return cv2.resize(FBM[:540,:960],(PW,PH)).astype(np.float32)*.65+cv2.resize(FBM[540:1080,900:1860],(PW,PH),interpolation=cv2.INTER_AREA).astype(np.float32)*.35
def forged(im,m,b,k,cool=0.,hue=0):
    """type burned into the dark: k 0..1 eats in from the noise, the front glows white; the body stays ember-hot"""
    n=tn(); lo,hi=float(np.percentile(n[::16,::16],2)),float(np.percentile(n[::16,::16],98)); n=np.clip((n-lo)/(hi-lo),0,1); q=k*1.25-n; a=m*np.clip(q*14,0,1); e=m*np.exp(-np.clip(q,0,1)*(9 if k<1 else 14))*(q>0); g=.5+.5*np.sin(n*9+b*1.1)
    body=(HOT*(.72+.30*g[...,None])+C_(.14,.20,.26)) if hue==0 else (BLU*.8+.35*g[...,None]); im=im*(1-.80*np.clip(soft(a,30)*1.5,0,1)[...,None]); im=im*(1-a[...,None])+a[...,None]*body*(1-.75*cool); im+=(e*1.1)[...,None]*C_(1.,.85,.55); return im+(soft(a,9)*.40+soft(a,38)*.75)[...,None]*(OR if hue==0 else BLU)*(1-.6*cool)
FXX=dict(bloom=.80,vig=.65,grain=1.1)
def i_spark(b,l,n):
    """a spark, a line of fire, a wall"""
    u=l/n; im=base(b,.3+.7*u); im+=wallfire(b,.9*smooth((l-.5)/1.5),o=0,s=1.05,y=860*(1-smooth((l-.6)/7.4))+60,heat=.55+.40*smooth((l-1)/6)); im+=embers(b,smooth(l/2),int(40+220*u)); capt(im,'FROM JAPAN',W/2,H*.40,smooth((l-1.6)/1.)*(1-smooth((l-7.2)/.6)),46,.6); return im,fx(**FXX)
NM=('THAILAND','SINGAPORE','HONG KONG','TAIWAN','PHILIPPINES')
def i_names(b,l,n):
    i=min(int(l/1.6),4); q=l-i*1.6; t=text(NM[i],300,900,125,-.02); m=mask(t,W/2,H*.47,1560*S/t.shape[1]*(1+.04*q)); im=base(b)+wallfire(b,.80,o=1,s=1.05,flip=i%2,y=260); im=forged(im,m,b,ease(q/.8,2)); im+=embers(b,1.,200); return im,fx(**FXX,shake=4*punch(b,8),split=4*np.exp(-q*5))
def i_star(who,side,num=None,sub=None,hue='fire',logo_=False,h=1580,o=0):
    """lit by the wall of flame behind her"""
    def f(b,l,n):
        u=l/n; X=W/2+side*300; c1,c2=(OR,HOT) if hue=='fire' else (BLU,C_(.6,.85,1.)); im=(base(b) if hue=='fire' else flat(SO[::-1])+haze(b,.06,26)*BLU+glow(0,1.05,1.1,BLU,.2)); fl=wallfire(b,.70+.22*punch(b,4),hue,o,.02,1.22,side<0,200,.80); im+=fl*.60+frost(fl,1.4)*.40
        if logo_: m=lmask(W/2,H*.38,1780*(1+.02*u)); im=forged(im,m,b,ease(l/.9,2),0.,0 if hue=='fire' else 1)
        e=ease(l/.6,4); c,a=fig(who,'full',h*(1.01+.045*u+.010*punch(b,6)),X+side*(1-e)*220,44-16*u); im*=1-.50*np.clip(soft(a,36)-a[...,0],0,1)[...,None]; im=over(im,c,a)+rim(a,c1,-11,3,12,1.25)+rim(a,c1,11,3,12,1.25)+rim(a,c2,0,8,7,.35)
        if num: t=text(num,300,900,125,-.03); m=mask(t,W/2-side*430,H*.41,(620 if len(num)<5 else 760)*S/t.shape[1]); im=forged(im*(1-.5*soft(m,60)[...,None]),m,b,ease((l-.15)/.7,2))
        for i,s in enumerate(sub or ()): t=mask(text(s,36 if i==0 else 25,700,125,.12),W/2-side*430,H*.41+170+i*56); im*=1-.85*np.clip(soft(t,26)*2.2,0,1)[...,None]; capt(im,s,W/2-side*430,H*.41+170+i*56,smooth((l-.7-.3*i)/.3),36 if i==0 else 25,.12)
        im+=embers(b,.9,220,cols=((1.,.55,.16),(1.,.30,.06),(1.,.80,.42)) if hue=='fire' else ((.3,.6,1.),(.15,.35,1.),(.8,.9,1.)))*(1-.85*np.clip(soft(a,14),0,1))[...,None]; return im,fx(**FXX,shake=5*punch(b,8),split=8*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def iron(b,l,ry,dist,cy=-.03,hue='fire',heat=0.): c,a=metal(rx=.05*np.sin(b*.3)-.02,ry=ry,dist=dist,cx=-.12*np.sin(ry),cy=cy,L=b*.7,kind=5,t=b); c=c if hue=='fire' else c[...,::-1]*C_(.8,1.,1.05); return c*(1.05+.1*punch(b,5))+a*heat*(HOT*.9+.1),a
def i_rush(b,l,n):
    """the iron heats up"""
    u=l/n; fl=wallfire(b*(1+.3*u),.62+.2*u,o=2,top=.1*u,s=1.05+.4*u,y=330-120*u,heat=.84); im=base(b)+fl; c,a=iron(b,l,.6-1.1*u,5.9-1.9*u*u,heat=.25*u**5); im*=1-.80*soft(cv2.dilate(a[...,0],np.ones((15,15))),20)[...,None]; im=over(im,c*(.55+.3*u),a)+(soft(a,30)*.5*u**3)[...,None]*OR; im+=(rim(a,HOT,0,7,6,.8)+rim(a,HOT,0,-7,6,.8)); im+=embers(b,1.,int(200+300*u),up=1+u); return heatwarp(im,b,2+3*u),fx(bloom=.8+.25*u,vig=.65,grain=1.1,shake=3+10*u,split=2+8*u,zb=.10*u*u)
def i_void(b,l,n): return (flat(SO*.5)+embers(b,.9*(1-smooth((l-1.5)/.4)),70,up=.6)),fx(bloom=.8,vig=.7,grain=1.1)
def i_drop(sd=1,hue='fire',dist=5.2,o=3):
    """detonation, and the logo burning in the middle of it"""
    def f(b,l,n):
        t=sec(l)*60; im=base(b)+wallfire(b,.70+.25*punch(b,4),hue,o,.0,1.1,sd<0,430,.9) if hue=='fire' else flat(SO[::-1])+haze(b,.06,26)*BLU+wallfire(b,.75+.25*punch(b,4),hue,o,.0,1.1,sd<0,430,.9)
        if t<165: im=im*(1-.6*np.exp(-t/60))+flame('burst',min(t*2.2,168),1.15*np.exp(-t/55),hue,s=1.5,y=190)
        ry=sd*.24*np.sin(b*.39); im=im+flame('logo',(sec(b)*60*1.1+o*50)%410,.95,hue,s=1.06,y=-40); c,a=iron(b,l,ry,dist-1.0*(1-ease(l,4))-.10*punch(b,6),hue=hue,heat=.55*np.exp(-l*1.6)); im*=1-.62*soft(cv2.dilate(a[...,0],np.ones((9,9))),9)[...,None]; im=over(im,c*.92,a); c1=OR if hue=='fire' else BLU; im+=rim(a,c1,0,-8,7,1.0+.5*punch(b,4)); im+=flame('logo',(sec(b)*60*1.1+o*50+130)%410,.42,hue,s=1.06,y=10)*np.clip((NY+.02)/.16,0,1)[...,None]; im+=embers(b,1.,340,sec(l)+.03 if l<3 else None,((1.,.55,.16),(1.,.30,.06),(1.,.80,.42)) if hue=='fire' else ((.3,.6,1.),(.15,.35,1.),(.8,.9,1.))); return heatwarp(im,b,1.6),fx(**FXX,shake=22*np.exp(-l*3)+7*punch(b,8),split=14*np.exp(-l*4)+2,flash=.35*np.exp(-l*7),cold=int(hue!='fire'),zb=.09*np.exp(-l*5))
    return f
def i_live(k,cx,cy,z,hue='fire',o=0):
    def f(b,l,n):                                          # light and sparks only: no flames over a person
        im=photo_(k,cx,cy,z+.012*punch(b,8),l/n,1.05,1.18); im=screen(im,leak(b,OR if hue=='fire' else BLU,EM if hue=='fire' else BLU,.34+.12*punch(b,4),o)); im=screen(im,glow(0,.75,.75,OR,.30+.12*punch(b,4))); im+=embers(b,1.,300); return im,fx(bloom=.7,vig=.75,grain=1.1,shake=6*punch(b,8),split=9*np.exp(-l*5),zb=.05*np.exp(-l*6))
    return f
def i_genre(b,l,n):
    G=('BIGROOM TECHNO','HARD TECHNO','HARDSTYLE'); i=min(int(l/1.34),2); q=l-i*1.34; t=text(G[i],300,900,125,-.02); m=mask(t,W/2,H*.46,1740*S/t.shape[1]*(1+.04*q)); im=base(b)+wallfire(b,.85,o=4+i,s=1.1,flip=i%2,y=300,heat=.84); im=forged(im,m,b,ease(q/.55,2)); im+=embers(b,1.,260); return heatwarp(im,b,1.2),fx(**FXX,shake=7*punch(b,8),split=8*np.exp(-q*5),zb=.05*np.exp(-q*6))
def i_break(b,l,n):
    """after the fire: blue flame on black glass, the iron at rest"""
    u=l/n; im=flat(C_(.006,.010,.020))+haze(b,.05,18)*BLU+glow(0,.1,.9,BLU,.12); im+=flame('logo',(sec(b)*60*.7)%410,.95*smooth(l/2),'blue',s=.80,y=-300); c,a=iron(b,l,.34-.55*u,6.4-.7*u,-.115,'blue'); im*=1-.4*soft(a,20)[...,None]; im=over(im,c*.95,a)+rim(a,BLU,0,-7,7,1.1); hy=int(PH*.64); f=im[max(2*hy-PH,0):hy][::-1]; h=len(f); X,Y=grid(); X,Y=X[:h],Y[:h]; d=Y/h; r=(8*np.sin(Y/S*.10*(1.6-d)+b*1.1)+5*np.sin(Y/S*.23+X/S*.004-b*1.6))*S*(.2+d); im[hy:hy+h]=cv2.remap(f,X+r,Y+r*.4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)*np.linspace(.60,.08,h)[:,None,None].astype(np.float32); im+=embers(b,.9,150,cols=((.3,.6,1.),(.15,.35,1.),(.8,.9,1.)),up=.5); capt(im,'TO THE WORLD',W/2,H-90,smooth((l-3)/.8)*(1-smooth((l-7.3)/.5)),38,.6); return im,fx(bloom=.85,vig=.65,grain=1.,zb=.06*smooth((l-6)/2),split=2+6*smooth((l-6)/2))
def i_final(b,l,n):
    k=1-smooth((l-6)/1.5); g=np.exp(-l*.16); t=sec(l)*60; im=base(b,g)+wallfire(b,.85,o=6,s=1.05,y=330,heat=.86*g**.7)+flame('logo',(sec(b)*60)%410,.95*g,s=1.06,y=-60)
    if t<165: im=im*(1-.6*np.exp(-t/60))+flame('burst',min(t*2.2,168),1.15*np.exp(-t/55),s=1.5,y=190,flip=True)
    c,a=iron(b,l,.20*np.sin(l*.3)*np.exp(-l*.2),5.2-1.*(1-ease(l,4)),-.05,heat=.8*np.exp(-l*.6)); im*=1-.62*soft(cv2.dilate(a[...,0],np.ones((9,9))),9)[...,None]; im=over(im,c*.92,a)+rim(a,OR,0,-8,7,1.1*g); m=mask(text('BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',28,700,125,.22),W/2,H*.76); im*=1-.7*soft(m,22)[...,None]; capt(im,'BIGROOM TECHNO   HARD TECHNO   HARDSTYLE',W/2,H*.76,smooth((l-2)/.8),28,.22); im+=embers(b,1.,340,sec(l)+.03 if l<3 else None); return im*k,fx(**FXX,shake=24*np.exp(-l*3),split=14*np.exp(-l*4)+1,flash=.35*np.exp(-l*6),zb=.10*np.exp(-l*5))
SHOTS=[(0,8,i_spark),(8,16,i_names),(16,20,i_star('A10',1,'No.1',('FEMALE DJ IN JAPAN','FRESH TOP20 DJANES AWARD 2022'))),(20,24,i_star('A13',-1,'No.16',('DJANEMAG ASIA TOP50 2023',),o=2)),(24,30,i_rush),(30,32,i_void),(32,40,i_drop()),
 (40,44,i_star('A13',0,logo_=True,o=1)),(44,46,i_live('L1',.52,.36,1.02)),(46,48,i_live('L2',.5,.30,1.02,o=2)),(48,52,i_star('A01',0,logo_=True,o=3)),(52,56,i_genre),(56,60,i_star('A03',1,o=4)),(60,64,i_star('A10',-1,o=5)),(64,72,i_break),
 (72,76,i_drop(-1,'blue',5.1,1)),(76,78,i_star('A05',1,hue='blue')),(78,80,i_star('A12',-1,hue='blue',o=2)),(80,82,i_live('L4',.55,.42,1.02,o=1)),(82,84,i_live('L2',.5,.45,1.05,o=4)),(84,88,i_star('A13',0,logo_=True,h=1660,o=6)),(88,96,i_final)]
